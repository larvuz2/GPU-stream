#!/usr/bin/env python3
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Renders a Level Sequence of the open Unreal project into a video in the project folder.

    selkies-modal-unreal-render SEQUENCE [--final] [--level LEVEL] [--name NAME] [--from FRAME] [--to FRAME]

A glimpse by default: the sequence rendered small and with the cheapest
settings (`sequence_render.PRESETS`), so its motion and framing can be judged
before anything is rendered for real; `--final` renders it at 1920x1080 with
the cinematic settings. SEQUENCE is the asset's path in the project, such as
`/Game/Cinematics/SEQ_Arrival`; LEVEL is the level it plays in, the one open in
the editor unless given. `--from` and `--to` render those frames alone, both
included, in the sequence's own numbering, so a shot changed in part (a camera
key moved through Unreal MCP, a section retimed) is seen again without waiting
for all of it.

The render runs in the Unreal Editor that has the project open, started
through its Remote Control API on loopback, as the Blender bridge's imports
are (`send_to_unreal.py`), in one of two ways, each answering at once with the
shot's length and writing a marker file when it ends, which this command waits
for:

- A glimpse is captured in the editor's own world (`sequence_capture.start`),
  frame by frame from the sequence's camera, so no game runs: a project whose
  Blueprints do not compile on this machine is glimpsed all the same.
- A final render and a still go through the Movie Render Queue
  (`sequence_render.start`), which plays the level (Play In Editor) for its
  quality, and so runs the game. Blueprints that do not compile are played past
  as a person's "play anyway" would (`sequence_render.play_past_blueprint_errors`)
  and named in the report. Where anything else stops the editor in a dialog,
  which nobody can answer off screen, the editor stops answering; that is
  noticed within `STALL_SECONDS` of no progress and said, rather than waited out.
  An editor that does not answer is read by its log (`readiness.activity`): one
  still building what the shot needs is waited for, saying so; one silent or
  crashed ends the render with that, and so does finding no editor at all.

Its frames are then made into an H.264 MP4 with ffmpeg, at `renders/<name>-glimpse.mp4` (or `-final`)
in the project folder (`selkies-modal-project`), where the agent's `preview`
shows it and `library_keep` keeps it. The frames stay beside it, in a folder of
the same name.

A glimpse also says roughly how long the final render of the same shot would
take, in minutes, for the person. Its time per frame is read from its frames'
own timestamps, first to last, which leaves out the capture's warm-up before
the first frame; that is scaled by what a final frame was measured to cost
against a captured one, and the final render's fixed start and its encoding are
added (`FINAL_PER_GLIMPSE_FRAME`, `FINAL_FIXED_SECONDS`). Measured on a T4 with
the Third Person template's mannequin jogging on the stage for 96 frames
(2026-12-01): a captured glimpse frame took 0.179 s and a final one 0.856 s,
4.8 times as long, and the final render spent 9 s before its first frame and
encoding. An estimate from one scene: a captured frame's time follows the
editor's frame rate more than the scene's weight, so a heavy scene's final
render runs longer than said.

A final render takes as long as it takes, so it is run as a session job
(`selkies-modal-job start render -- selkies-modal-unreal-render ... --final`),
which the session counts as use while it runs; a glimpse is waited for.

Exit status: 0 rendered, 1 the editor did not take the job (not running, its
Remote Control off, or the job refused, with the editor's words), 3 the render
ended without succeeding, 4 it did not end in time, 5 ffmpeg failed.
"""

from __future__ import annotations

import argparse
import json
import math
import shutil
import subprocess
import sys
import time
from pathlib import Path

sys.path[:0] = ["/usr/local/share/selkies-modal/unreal", str(Path(__file__).resolve().parent)]

from editor import EditorError, Ran, answers, readiness, run  # noqa: E402

RESULT_PREFIX = "MOODY_RENDER "
# How long each kind of render is waited for before it is called stuck
WAIT_SECONDS = {"glimpse": 15 * 60, "still": 30 * 60, "final": 6 * 60 * 60}
# A render with no new frame for this long is checked: an editor that no longer answers is read by its log
STALL_SECONDS = 45
# The size a glimpse is captured at, which `sequence_capture` takes for each frame
GLIMPSE_SIZE = (960, 540)
# The mean brightness, of 255, under which every sampled frame of a render is called black (`unlit`)
DARK_BRIGHTNESS = 4.0
# What a final frame costs against a glimpse frame, and the final render's time before its first frame and
# after its last (encoding), as measured on a T4 (the module docblock)
FINAL_PER_GLIMPSE_FRAME = 4.8
FINAL_FIXED_SECONDS = 9.0
ENCODE = {
    "glimpse": ["-preset", "veryfast", "-crf", "28"],
    "final": ["-preset", "medium", "-crf", "18"],
}


def project_folder() -> Path:
    """The session's project folder, where renders are written."""
    finder = shutil.which("selkies-modal-project")
    if finder is not None:
        return Path(subprocess.run([finder], check=True, capture_output=True, text=True).stdout.strip())
    return Path.home() / "workspace" / "projects" / "default"


def fail(status: int, message: str) -> None:
    """Say why the render did not happen and end with `status`."""
    print(message, file=sys.stderr)
    sys.exit(status)


def answer_of(ran: Ran) -> dict:
    """What `sequence_render.run` printed after its prefix.

    Raises:
        SystemExit: 1 where the editor's Python raised or the job was refused.
    """
    for line in ran.lines:
        if line.startswith(RESULT_PREFIX):
            answer = json.loads(line[len(RESULT_PREFIX):])
            if "error" in answer:
                fail(1, f"The Unreal Editor did not start the render: {answer['error']}")
            return answer
    fail(1, f"The Unreal Editor did not start the render: {ran.traceback.splitlines()[-1] if ran.traceback else 'it said nothing'}")
    return {}


def wait_for(marker: Path, frames_folder: Path, total: int, limit: float) -> dict:
    """The job's end as its marker says it, saying how far it is every half minute.

    A render that writes no frame for `STALL_SECONDS` is asked after: the editor is pinged, and one
    that does not answer is read by its log (`readiness.activity`): still building, it is waited for; silent, the
    render ends with what that may be (a modal dialog most often, Play In Editor's about Blueprint errors).

    Raises:
        SystemExit: 4 where it did not end within `limit` seconds, or the editor stopped answering.
    """
    began = time.monotonic()
    said = began
    done, progressed = 0, began
    while time.monotonic() - began < limit:
        if marker.exists():
            return json.loads(marker.read_text())
        now = sum(1 for path in frames_folder.iterdir() if path.is_file()) if frames_folder.exists() else 0
        if now != done:
            done, progressed = now, time.monotonic()
        if time.monotonic() - progressed >= STALL_SECONDS:
            doing = {"activity": "idle"} if answers() else readiness.activity()
            if doing["activity"] == "busy":
                print(doing["sentence"], file=sys.stderr, flush=True)
            elif doing["activity"] == "crashed":
                fail(4, f"The render stopped: {doing['sentence']}")
            elif doing["activity"] == "not_open":
                fail(4, "The render stopped: no Unreal Editor runs on this machine any more, and its log names no crash. "
                        "Open the project again (selkies-modal-unreal-open) and render again.")
            elif doing["activity"] != "idle":
                fail(4, f"The Unreal Editor stopped answering during the render. {doing['sentence']} A glimpse runs no game and "
                        "works all the same; the full render plays the level, so a dialog it raised has to be answered or fixed "
                        "first.")
            progressed = time.monotonic()
        if time.monotonic() - said >= 30:
            print(f"{done} of {total} frames", file=sys.stderr, flush=True)
            said = time.monotonic()
        time.sleep(1)
    fail(4, f"The render did not end within {round(limit / 60)} minutes; it may still be running in the editor.")
    return {}


def encode(frames_folder: Path, fps: float, video: Path, preset: str) -> None:
    """Make the frames an H.264 MP4 that plays in any browser.

    Raises:
        SystemExit: 5 where ffmpeg fails or there are no frames.
    """
    images = sorted(path for path in frames_folder.iterdir() if path.suffix.lower() in (".jpg", ".jpeg", ".png"))
    if not images:
        fail(5, f"The render wrote no frames into {frames_folder}.")
    command = [
        "ffmpeg", "-y", "-loglevel", "error", "-framerate", f"{fps:g}", "-pattern_type", "glob",
        "-i", str(frames_folder / f"*{images[0].suffix}"), "-c:v", "libx264", *ENCODE[preset],
        "-pix_fmt", "yuv420p", "-vf", "scale=trunc(iw/2)*2:trunc(ih/2)*2", "-movflags", "+faststart", str(video),
    ]
    finished = subprocess.run(command, capture_output=True, text=True)
    if finished.returncode != 0:
        fail(5, f"ffmpeg could not make the video: {finished.stderr.strip()[-300:]}")


def unlit(frames_folder: Path, sample: int = 5) -> str:
    """Why the frames would show nothing, where they are all but black; nothing where they show something.

    A level with no light (one just made, a level the person is building) renders black from any
    camera, and a black video looks like a broken render; this says what it is instead.
    """
    try:
        from PIL import Image, ImageStat
    except ImportError:
        return ""
    images = sorted(path for path in frames_folder.iterdir() if path.suffix.lower() in (".png", ".jpg", ".jpeg"))
    if not images:
        return ""
    picked = images[:: max(1, len(images) // sample)][:sample]
    brightness = []
    for path in picked:
        with Image.open(path) as frame:
            brightness.append(ImageStat.Stat(frame.convert("L")).mean[0])
    if max(brightness) >= DARK_BRIGHTNESS:
        return ""
    return (
        "The frames are black: the level open in the editor has no light, or the camera faces into a wall. Open a lit "
        "level (or add a light) and render again."
    )


def final_minutes(frames_folder: Path, frames: int, seconds: float) -> int:
    """Roughly how long the final render of a shot would take, in whole minutes, from its glimpse's frames.

    The glimpse's time per frame is its frames' first-to-last span over their count, or, with a single
    frame, the whole render's time.
    """
    times = sorted(path.stat().st_mtime for path in frames_folder.iterdir() if path.is_file())
    per_frame = (times[-1] - times[0]) / (len(times) - 1) if len(times) > 1 else seconds
    return max(1, math.ceil((FINAL_FIXED_SECONDS + frames * per_frame * FINAL_PER_GLIMPSE_FRAME) / 60))


def render_sequence(
    sequence: str, preset: str = "glimpse", name: str = "", level: str = "", frame: int | None = None, span: list[int] | None = None
) -> dict:
    """Render a Level Sequence in the open editor and return the report `main` prints.

    `preset` is one of `sequence_render.PRESETS`; `frame`, a frame of the sequence's own numbering,
    renders that one frame alone, which a still and the look variants do, and `span`
    (`[first, after]`) a range of frames. A render of one frame is
    kept as a picture (`renders/<name>-<preset>.png` or `.jpeg`) rather than made into a video.

    Raises:
        SystemExit: with the statuses the module docblock lists.
    """
    name = name or sequence.rstrip("/").split("/")[-1].split(".")[0]
    renders = project_folder() / "renders"
    frames_folder = renders / f"{name}-{preset}"
    marker = renders / f".{name}-{preset}.done"
    shutil.rmtree(frames_folder, ignore_errors=True)
    frames_folder.mkdir(parents=True)
    if preset == "glimpse":
        width, height = GLIMPSE_SIZE
        command = (
            "import sequence_capture\n"
            f"sequence_capture.run({sequence!r}, {str(frames_folder)!r}, {width}, {height}, {str(marker)!r}, {frame!r}, {span!r})\n"
        )
    else:
        command = (
            "import sequence_render\n"
            f"sequence_render.run({sequence!r}, {level!r}, {str(frames_folder)!r}, {preset!r}, {str(marker)!r}, {frame!r}, {span!r})\n"
        )
    began = time.monotonic()
    try:
        shot = answer_of(run(command))
    except EditorError as error:
        fail(1, str(error))
    total = 1 if frame is not None else shot["frames"]
    failing = shot.get("blueprints_with_errors") or []
    if failing:
        print(f"Playing past {len(failing)} Blueprint(s) that do not compile: {', '.join(failing[:5])}", file=sys.stderr, flush=True)
    print(f"Rendering {total} frame{'s' if total != 1 else ''} at {shot['fps']:g} fps ({preset}) from {shot['sequence']} in {shot['level']}", file=sys.stderr, flush=True)
    ended = wait_for(marker, frames_folder, total, WAIT_SECONDS.get(preset, WAIT_SECONDS["final"]))
    if not ended.get("success"):
        fail(3, f"The render ended without succeeding after {ended.get('seconds')} s: {ended.get('error') or 'the editor`s Output Log says why'}.")
    seconds = round(time.monotonic() - began, 1)
    if frame is not None:
        images = sorted(path for path in frames_folder.iterdir() if path.suffix.lower() in (".jpg", ".jpeg", ".png"))
        if not images:
            fail(5, f"The render wrote no frame into {frames_folder}.")
        picture = renders / f"{name}-{preset}{images[-1].suffix.lower()}"
        shutil.copyfile(images[-1], picture)
        return {"picture": str(picture), "preset": preset, "frame": frame, "render_seconds": seconds, "blueprints_with_errors": failing}
    video = renders / f"{name}-{preset}.mp4"
    encode(frames_folder, shot["fps"], video, "final" if preset == "final" else "glimpse")
    report = {
        "video": str(video),
        "preset": preset,
        "frames": shot["frames"],
        "fps": shot["fps"],
        "seconds_long": round(shot["frames"] / shot["fps"], 2),
        "render_seconds": round(time.monotonic() - began, 1),
        "blueprints_with_errors": failing,
        "method": shot.get("method", "queue"),
    }
    if preset == "glimpse":
        report["final_render_minutes"] = final_minutes(frames_folder, shot["frames"], ended.get("seconds", seconds))
    warning = unlit(frames_folder)
    if warning:
        report["warning"] = warning
    return report


def main() -> int:
    """Render, encode, and report."""
    parser = argparse.ArgumentParser(description="Render a Level Sequence of the open Unreal project into a video.")
    parser.add_argument("sequence", help="the Level Sequence's path in the project, like /Game/Cinematics/SEQ_Arrival")
    parser.add_argument("--final", action="store_true", help="the full render, not a glimpse")
    parser.add_argument("--level", default="", help="the level it plays in (default: the one open in the editor)")
    parser.add_argument("--name", default="", help="the video's name (default: the sequence's)")
    parser.add_argument("--from", dest="first", type=int, help="the first frame to render, in the sequence's own numbering")
    parser.add_argument("--to", dest="last", type=int, help="the last frame to render, included")
    options = parser.parse_args()
    span = None
    if options.first is not None or options.last is not None:
        span = [options.first if options.first is not None else -(10**9), (options.last + 1) if options.last is not None else 10**9]
    report = render_sequence(options.sequence, "final" if options.final else "glimpse", options.name, options.level, span=span)
    print(json.dumps(report))
    return 0


if __name__ == "__main__":
    sys.exit(main())
