# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Renders a Level Sequence through the Movie Render Queue, inside the Unreal Editor that has it open.

The editor's side of `selkies-modal-unreal-render` (`render.py`), which sends
`start` through the editor's Remote Control API, as the Blender bridge sends its
imports (`send_to_unreal.py`). Rendering in the editor that is already open,
rather than in a second Unreal process, keeps the machine's memory and GPU to
the one editor, and it renders what the person sees, unsaved changes included.

Two presets, one job each:

- `glimpse`: a look at the motion and the framing, in seconds rather than
  minutes. 960x540, one spatial and one temporal sample, the game's own
  quality settings rather than the cinematic ones, and the heavier passes
  turned down by console variables, written as JPEG frames.
- `final`: the render itself. 1920x1080, eight temporal samples (Epic's
  guidance for anti-aliasing and motion blur in the Movie Render Queue), the
  cinematic quality settings, written as PNG frames.
- `still`: one frame for key art. 3840x2160, eight spatial samples (a still has
  no motion to blur), the cinematic quality settings, as PNG.

A job may render a single frame of the sequence (`frame`), through the output
setting's custom playback range: a still, and each of the look variants.

The job is added to the editor's own queue, the queue's other jobs set aside
while it runs and restored after, and rendered with the in-editor executor
(`MoviePipelinePIEExecutor`), which plays the sequence in its level.

Playing the level runs the game, and Play In Editor asks, in a modal dialog,
whether to play when a loaded Blueprint failed to compile (a team's Blueprint
that needs a plugin this machine lacks, a branch mid-change); off screen
nobody answers it, and the editor waits. The engine skips that question for a
Blueprint whose status is not "error" (`ResolveDirtyBlueprints`), and after a
person answers "play anyway" it stops asking about those Blueprints, which play
as they are. `play_past_blueprint_errors` gives that answer for them: the
Blueprints in error are marked compiled until Play In Editor has begun, then
marked in error again, and are named in the answer so the person hears which
ones fail. `moody_unreal.playtest` plays the level the same way. `start`
returns at once with the shot's length; the render runs on the editor's frames,
and when the executor finishes, the marker file `start` was given is written
with whether it succeeded and how long it took, which is what `render.py` waits
for. The executor and its callback are kept in `RUNNING` while it runs, so
neither is collected before it reports.
"""

from __future__ import annotations

import json
import os
import time

import unreal

# What `render.py` reads in the editor's log as this module's answer
RESULT_PREFIX = "MOODY_RENDER "
PRESETS = {
    "glimpse": {
        "resolution": (960, 540),
        "spatial": 1,
        "temporal": 1,
        "png": False,
        "cinematic": False,
        "cvars": {
            "r.MotionBlurQuality": 0,
            "r.DepthOfFieldQuality": 0,
            "sg.ShadowQuality": 1,
            "sg.GlobalIlluminationQuality": 1,
            "sg.ReflectionQuality": 1,
            "sg.PostProcessQuality": 1,
            "sg.EffectsQuality": 1,
        },
    },
    "final": {"resolution": (1920, 1080), "spatial": 1, "temporal": 8, "png": True, "cinematic": True, "cvars": {}},
    "still": {"resolution": (3840, 2160), "spatial": 8, "temporal": 1, "png": True, "cinematic": True, "cvars": {}},
}
# The render in progress: its executor, its callback, and the queue's jobs it set aside
RUNNING: dict[str, object] = {}
# How long Blueprints marked compiled wait for Play In Editor to begin before they are marked in error again
PLAY_WAIT_SECONDS = 120.0


def play_past_blueprint_errors() -> list[str]:
    """Answer Play In Editor's question about Blueprints with errors before it is asked, as "play anyway".

    Every loaded Blueprint whose status is error is marked compiled until Play In Editor has begun
    (or `PLAY_WAIT_SECONDS` have passed), then marked in error again.

    Returns:
        The paths of the Blueprints that failed to compile, for the caller to name.
    """
    failing = [
        blueprint for blueprint in unreal.ObjectIterator(unreal.Blueprint)
        if blueprint.get_editor_property("status") == unreal.BlueprintStatus.BS_ERROR
    ]
    if not failing:
        return []
    for blueprint in failing:
        blueprint.set_editor_property("status", unreal.BlueprintStatus.BS_UP_TO_DATE)
    level = unreal.get_editor_subsystem(unreal.LevelEditorSubsystem)
    asked = time.monotonic()
    handle: list[object] = []

    def restore(delta: float) -> None:
        if not level.is_in_play_in_editor() and time.monotonic() - asked < PLAY_WAIT_SECONDS:
            return
        unreal.unregister_slate_post_tick_callback(handle[0])
        for blueprint in failing:
            try:
                blueprint.set_editor_property("status", unreal.BlueprintStatus.BS_ERROR)
            except Exception:  # a Blueprint collected meanwhile has nothing to mark
                pass

    handle.append(unreal.register_slate_post_tick_callback(restore))
    return [blueprint.get_path_name() for blueprint in failing]


def level_of_editor() -> str:
    """The level open in the editor, as the object path a job names its map by."""
    world = unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()
    return world.get_path_name()


def frames_within(sequence: unreal.LevelSequence, frame: int | None, span: list[int] | None) -> tuple[int, int]:
    """The frames to render, first and the one after the last, in the sequence's own numbering.

    One `frame` alone, else `span` (`[first, after]`) kept to the sequence's playback range, else
    the whole range: a range edited elsewhere (Unreal MCP, a person in Sequencer) is rendered alone.

    Raises:
        ValueError: `span` lies outside the playback range, or is empty.
    """
    if frame is not None:
        return frame, frame + 1
    first, after = sequence.get_playback_start(), sequence.get_playback_end()
    if span is None:
        return first, after
    start, end = max(first, int(span[0])), min(after, int(span[1]))
    if start >= end:
        raise ValueError(f"frames {span[0]} to {int(span[1]) - 1} are outside {sequence.get_name()}'s playback range, {first} to {after - 1}")
    return start, end


def shot_length(sequence: unreal.LevelSequence) -> tuple[int, float]:
    """The sequence's playback range in frames of its display rate, and that rate in frames per second."""
    rate = sequence.get_display_rate()
    return sequence.get_playback_end() - sequence.get_playback_start(), rate.numerator / rate.denominator


def configure(job: unreal.MoviePipelineExecutorJob, folder: str, preset: dict, frames: tuple[int, int] | None = None) -> list[str]:
    """Give a job its preset's settings, and the frames to render where not all; returns the console variables the engine did not take, by name."""
    config = job.get_configuration()
    output = config.find_or_add_setting_by_class(unreal.MoviePipelineOutputSetting)
    if frames is not None:
        output.use_custom_playback_range = True
        output.custom_start_frame, output.custom_end_frame = frames
    output.output_directory = unreal.DirectoryPath(folder)
    output.output_resolution = unreal.IntPoint(*preset["resolution"])
    output.file_name_format = "{frame_number}"
    output.override_existing_output = True
    config.find_or_add_setting_by_class(unreal.MoviePipelineDeferredPassBase)
    config.find_or_add_setting_by_class(
        unreal.MoviePipelineImageSequenceOutput_PNG if preset["png"] else unreal.MoviePipelineImageSequenceOutput_JPG
    )
    samples = config.find_or_add_setting_by_class(unreal.MoviePipelineAntiAliasingSetting)
    samples.spatial_sample_count = preset["spatial"]
    samples.temporal_sample_count = preset["temporal"]
    game = config.find_or_add_setting_by_class(unreal.MoviePipelineGameOverrideSetting)
    game.cinematic_quality_settings = preset["cinematic"]
    refused = []
    if preset["cvars"]:
        variables = config.find_or_add_setting_by_class(unreal.MoviePipelineConsoleVariableSetting)
        for name, value in preset["cvars"].items():
            try:
                variables.add_or_update_console_variable(name, float(value))
            except Exception:  # an engine without this way of setting one renders without it
                refused.append(name)
    return refused


def start(
    sequence_path: str, level_path: str, folder: str, preset_name: str, marker: str, frame: int | None = None, span: list[int] | None = None
) -> dict:
    """Start rendering a Level Sequence with a preset into `folder`; returns the shot's length and what was set.

    `frame` renders one frame, `span` a range of them (`frames_within`), and neither the whole shot.

    Raises:
        ValueError: the asset is not a Level Sequence, or the preset is unknown.
        RuntimeError: the editor is rendering already.
    """
    preset = PRESETS[preset_name]
    sequence = unreal.load_asset(sequence_path)
    if not isinstance(sequence, unreal.LevelSequence):
        raise ValueError(f"{sequence_path} is not a Level Sequence")
    subsystem = unreal.get_editor_subsystem(unreal.MoviePipelineQueueSubsystem)
    if subsystem.is_rendering():
        raise RuntimeError("The editor is rendering already; wait for that render to end.")
    level = level_path or level_of_editor()
    whole, fps = shot_length(sequence)
    chosen = frames_within(sequence, frame, span)
    frames = chosen[1] - chosen[0]
    queue = subsystem.get_queue()
    set_aside = [job for job in queue.get_jobs() if job.is_enabled()]
    for job in set_aside:
        job.set_is_enabled(False)
    job = queue.allocate_new_job(unreal.MoviePipelineExecutorJob)
    job.job_name = f"moody-{preset_name}"
    job.sequence = unreal.SoftObjectPath(sequence.get_path_name())
    job.map = unreal.SoftObjectPath(level)
    refused = configure(job, folder, preset, None if frames == whole else chosen)
    os.makedirs(folder, exist_ok=True)
    if os.path.exists(marker):
        os.remove(marker)
    began = time.monotonic()

    def finished(executor: unreal.MoviePipelineExecutorBase, success: bool) -> None:
        queue.delete_job(job)
        for other in set_aside:
            other.set_is_enabled(True)
        RUNNING.clear()
        with open(f"{marker}.part", "w") as written:
            json.dump({"success": bool(success), "seconds": round(time.monotonic() - began, 1)}, written)
        os.replace(f"{marker}.part", marker)

    failing = play_past_blueprint_errors()
    executor = subsystem.render_queue_with_executor(unreal.MoviePipelinePIEExecutor)
    executor.on_executor_finished_delegate.add_callable_unique(finished)
    RUNNING.update(executor=executor, finished=finished)
    return {
        "frames": frames, "fps": fps, "level": level, "sequence": sequence.get_path_name(), "unset": refused,
        "blueprints_with_errors": failing,
    }


def run(
    sequence_path: str, level_path: str, folder: str, preset_name: str, marker: str, frame: int | None = None, span: list[int] | None = None
) -> None:
    """`start`, its answer or its failure printed after `RESULT_PREFIX` for the caller to read in the log."""
    try:
        answer = start(sequence_path, level_path, folder, preset_name, marker, frame, span)
    except Exception as error:  # every failure is the caller's to report, in the editor's words
        answer = {"error": f"{type(error).__name__}: {error}"}
    print(RESULT_PREFIX + json.dumps(answer))
