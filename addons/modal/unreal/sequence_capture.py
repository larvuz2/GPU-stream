# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Renders a Level Sequence in the editor's own world, frame by frame, with a scene capture: no game runs.

The editor's side of every glimpse (`render.py`): the shots Moody's tools build
(`moody_unreal.py`), a sequence of the team's, and each look's frame. The Movie
Render Queue (`sequence_render.py`) renders by playing the level (Play In
Editor), which runs the game: its game mode, its Blueprints, its menus. A
project whose Blueprints do not compile here (a plugin this machine lacks, a
branch mid-change) stops Play In Editor with a dialog that nobody can answer
off screen, and a render waits behind it for nothing. A glimpse needs none of
the game. It evaluates the sequence in the editor's world, as Sequencer does
while the person scrubs, and photographs each frame from the sequence's camera
with a scene capture, which renders the world apart from the editor's
viewports, so the person's view is left alone.

The sequence is opened in Sequencer (the one the person had open is opened
again after), and the frames are taken on the editor's own ticks (a Slate
post-tick callback), since Sequencer applies a frame's animation on the tick
after it is set. One tick takes one frame: copy the camera's place and lens to
the capture for the frame set on the tick before, capture it, write the PNG,
and set the next. The camera is
the one the sequence's camera cut names at that frame, as Sequencer spawned it.
`start` returns at once and writes the marker file it was given when the last
frame is written, as `sequence_render.start` does, so `render.py` waits for
either the same way.

A scene capture adapts no exposure the way the game's camera does (measured
13 against 139 in mean brightness on the Third Person template), so the capture
keeps its rendering state from one frame to the next and its auto exposure is
made to adapt at once (`EXPOSURE`); the frames of the first `WARM_UP` ticks are
thrown away while it settles.
"""

from __future__ import annotations

import json
import math
import os
import time

import unreal
from sequence_render import frames_within

RESULT_PREFIX = "MOODY_RENDER "
# How many ticks the capture renders the first frame before keeping any, while its exposure settles
WARM_UP = 8
# The capture's post-process: auto exposure that adapts at once, from the frame's own histogram
EXPOSURE = {"auto_exposure_speed_up": 100.0, "auto_exposure_speed_down": 100.0}
# How long a capture may run before it gives up, in seconds
LIMIT_SECONDS = 15 * 60
# The capture in progress
RUNNING: dict[str, object] = {}


def editor_world() -> unreal.World:
    """The editor's world, where Sequencer spawns the sequence's actors."""
    return unreal.get_editor_subsystem(unreal.UnrealEditorSubsystem).get_editor_world()


def camera_cuts(sequence: unreal.LevelSequence) -> list[tuple[int, int, unreal.MovieSceneObjectBindingID]]:
    """The sequence's camera cuts: each one's first frame, the frame after its last, and its camera's binding."""
    cuts = []
    for track in sequence.find_tracks_by_type(unreal.MovieSceneCameraCutTrack):
        for section in track.get_sections():
            cuts.append((section.get_start_frame(), section.get_end_frame(), section.get_camera_binding_id()))
    return sorted(cuts, key=lambda cut: cut[0])


def camera_at(cuts: list[tuple[int, int, unreal.MovieSceneObjectBindingID]], frame: int) -> unreal.Actor | None:
    """The camera the cut at `frame` names, as Sequencer has it in the world now."""
    chosen = None
    for first, after, binding in cuts:
        if first <= frame < after or chosen is None:
            chosen = binding
        if first <= frame < after:
            break
    if chosen is None:
        return None
    bound = unreal.LevelSequenceEditorBlueprintLibrary.get_bound_objects(chosen)
    return next((thing for thing in bound if isinstance(thing, unreal.Actor)), None)


def lens_of(camera: unreal.Actor) -> tuple[float, unreal.PostProcessSettings | None, float]:
    """A camera's horizontal field of view in degrees, its post-process settings, and their weight."""
    component = camera.get_component_by_class(unreal.CineCameraComponent) or camera.get_component_by_class(unreal.CameraComponent)
    if component is None:
        return 60.0, None, 0.0
    if isinstance(component, unreal.CineCameraComponent):
        focal = component.get_editor_property("current_focal_length")
        width = component.get_editor_property("filmback").get_editor_property("sensor_width")
        fov = math.degrees(2 * math.atan(width / (2 * focal))) if focal > 0 else component.get_editor_property("field_of_view")
    else:
        fov = component.get_editor_property("field_of_view")
    return fov, component.get_editor_property("post_process_settings"), component.get_editor_property("post_process_blend_weight")


def start(
    sequence_path: str, folder: str, width: int, height: int, marker: str, frame: int | None = None, span: list[int] | None = None
) -> dict:
    """Start capturing a Level Sequence's frames into `folder`; returns the shot's length.

    `frame` captures that one frame alone (a look's), `span` a range of them (`frames_within`). The
    frames are PNGs numbered from 0000.

    Raises:
        ValueError: the asset is not a Level Sequence, or it has no camera cut.
        RuntimeError: a capture runs already.
    """
    sequence = unreal.load_asset(sequence_path)
    if not isinstance(sequence, unreal.LevelSequence):
        raise ValueError(f"{sequence_path} is not a Level Sequence")
    if RUNNING:
        raise RuntimeError("A capture runs already; wait for it to end.")
    cuts = camera_cuts(sequence)
    if not cuts:
        raise ValueError(f"{sequence_path} has no camera cut, so there is no camera to see it from")
    rate = sequence.get_display_rate()
    fps = rate.numerator / rate.denominator
    frames = list(range(*frames_within(sequence, frame, span)))
    os.makedirs(folder, exist_ok=True)
    if os.path.exists(marker):
        os.remove(marker)

    library = unreal.LevelSequenceEditorBlueprintLibrary
    before = library.get_current_level_sequence()
    library.open_level_sequence(sequence)
    world = editor_world()
    actors = unreal.get_editor_subsystem(unreal.EditorActorSubsystem)
    capture = actors.spawn_actor_from_class(unreal.SceneCapture2D, unreal.Vector(0, 0, 0), unreal.Rotator(0, 0, 0), transient=True)
    component = capture.get_editor_property("capture_component2d")
    target = unreal.RenderingLibrary.create_render_target2d(world, width, height, unreal.TextureRenderTargetFormat.RTF_RGBA8)
    component.set_editor_property("texture_target", target)
    component.set_editor_property("capture_source", unreal.SceneCaptureSource.SCS_FINAL_COLOR_LDR)
    component.set_editor_property("capture_every_frame", False)
    component.set_editor_property("capture_on_movement", False)
    component.set_editor_property("always_persist_rendering_state", True)
    # `pending`: the frame set on the tick before, to capture on this one; `index`: frames written
    state = {"index": 0, "pending": None, "warm": 0, "began": time.monotonic(), "error": ""}

    def finish(success: bool) -> None:
        """Stop ticking, put the editor back as it was, and write the marker."""
        unreal.unregister_slate_post_tick_callback(RUNNING["handle"])
        RUNNING.clear()
        try:
            actors.destroy_actor(capture)
            library.close_level_sequence()
            if before is not None:
                library.open_level_sequence(before)
        except Exception as error:  # the frames are written; say what could not be put back
            state["error"] = state["error"] or f"{type(error).__name__}: {error}"
        with open(f"{marker}.part", "w") as written:
            json.dump(
                {"success": success, "seconds": round(time.monotonic() - state["began"], 1), "frames": state["index"], "error": state["error"]},
                written,
            )
        os.replace(f"{marker}.part", marker)

    def tick(delta: float) -> None:
        try:
            if time.monotonic() - state["began"] > LIMIT_SECONDS:
                state["error"] = f"The capture did not finish within {LIMIT_SECONDS // 60} minutes."
                finish(False)
                return
            pending = state["pending"]
            if pending is not None:
                current = frames[pending]
                camera = camera_at(cuts, current)
                if camera is None:
                    state["error"] = f"No camera at frame {current}: the camera cut names nothing Sequencer spawned."
                    finish(False)
                    return
                fov, settings, weight = lens_of(camera)
                capture.set_actor_location_and_rotation(camera.get_actor_location(), camera.get_actor_rotation(), False, True)
                component.set_editor_property("fov_angle", fov)
                if settings is not None:
                    for field, value in EXPOSURE.items():
                        settings.set_editor_property(f"override_{field}", True)
                        settings.set_editor_property(field, value)
                    component.set_editor_property("post_process_settings", settings)
                    component.set_editor_property("post_process_blend_weight", max(weight, 1.0))
                component.capture_scene()
                if state["warm"] < WARM_UP:
                    state["warm"] += 1
                    return
                unreal.RenderingLibrary.export_render_target(world, target, folder, f"{state['index']:04d}.png")
                state["index"] += 1
                if state["index"] >= len(frames):
                    finish(True)
                    return
            state["pending"] = state["index"]
            library.set_current_time(frames[state["index"]])
        except Exception as error:
            state["error"] = f"{type(error).__name__}: {error}"
            finish(False)

    RUNNING["handle"] = unreal.register_slate_post_tick_callback(tick)
    return {"frames": len(frames), "fps": fps, "level": world.get_path_name(), "sequence": sequence.get_path_name(), "method": "capture"}


def run(
    sequence_path: str, folder: str, width: int, height: int, marker: str, frame: int | None = None, span: list[int] | None = None
) -> None:
    """`start`, its answer or its failure printed after `RESULT_PREFIX` for the caller to read in the log."""
    try:
        answer = start(sequence_path, folder, width, height, marker, frame, span)
    except Exception as error:  # every failure is the caller's to report, in the editor's words
        answer = {"error": f"{type(error).__name__}: {error}"}
    print(RESULT_PREFIX + json.dumps(answer))
