#!/usr/bin/env python3
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Moody's Blender tools, for the files and scripts of this machine's project.

    selkies-modal-blender-tool run SCRIPT [--file IN.blend] [--save OUT.blend] [--within SECONDS] [--glimpse]
    selkies-modal-blender-tool convert IN OUT... [--cameras] [--lights] [--glimpse]
    selkies-modal-blender-tool render FILE [--frame N | --from F --to L | --animation] [--good | --final] [--within SECONDS] [--format png|png16|exr]
    selkies-modal-blender-tool turntable FILE TARGET... [--seconds S] [--good | --final] [--within SECONDS]
    selkies-modal-blender-tool orbit FILE [--target NAME]... [--seconds S] [--elevation DEGREES] [--good | --final] [--within SECONDS]
    selkies-modal-blender-tool cameras FILE
    selkies-modal-blender-tool sheet FILE [--count N]
    selkies-modal-blender-tool looks FILE [--frame N] [--looks NAME,...] [--exposures STOPS,...] [--temperatures KELVIN,...]
    selkies-modal-blender-tool health FILE
    selkies-modal-blender-tool angles FILE [--target NAME]...
    selkies-modal-blender-tool light FILE [--save OUT.blend]

Every tool that renders also takes `--camera NAME`, `--name NAME` (what the
result is called, as a file name: lowercase, hyphens), `--clay`,
`--hide PREFIX...`, `--show COLLECTION...`, `--samples N`, `--engine`,
`--exposure STOPS`, `--view NAME`, `--sun-elevation DEGREES`, `--fit` (a
camera for a file that has none and light for one that has none of its own, in
this render only; `light_kit.py`), and `--whole` (a lens widened just enough to
keep the subject in the picture, in this render only; `framing.py`).

`run` executes a Python script in a Blender without a window, on an empty scene
or on `--file`, and saves the scene (`script_kit.py`): the slow operators are
done through the data API with the same result (`fast_ops.py`), the script's
own render is held, what it saves or exports stays in the project folder, a
line of progress comes every few seconds, and at `--within` seconds
(`RUN_SECONDS` unless given) it is stopped, what it made is saved, and the
report says which step took the time. `convert` moves a model between `.blend`,
GLB, glTF, FBX, OBJ, STL, and USD and reports what each file holds
(`convert_kit.py`); a GLB or glTF leaves the scene's cameras and lights out
unless `--cameras` or `--lights` asks. With `--glimpse` either one goes on to the picture: a still
from the file's camera, or `SHEET_FRAMES` frames across the range on one sheet
where something in it moves. Neither needs a saved file or a window, so both run
on a machine with no GPU and no display.

Each runs its part in a Blender without a window on the file as it was last
saved (`moody_blender.py`), so the Blender on the Screen stays free and the
file is never written, and finishes here: frames encoded into a video,
pictures laid out on a sheet (`render_kit.py`), brightness read, the full
render's time estimated. Everything goes under `renders/` in the project
folder (`selkies-modal-project`), where the agent's `preview` shows it and
`library_keep` keeps it. A tool that did its work prints one line of JSON
last, what was made and where; one that refused says why in a sentence on
standard error and prints nothing.

Every tool renders with Cycles unless told `--engine BLENDER_EEVEE`, whatever
engine the file names: a new file names EEVEE, which a machine with no
display draws without its GPU. `health` notes a file that names another.

A tool makes a **glimpse** unless told `--final`: the same picture small and
quick (`GLIMPSE_SIDE`, at most 16 samples, denoised), to be shown and judged
before anything is rendered in full. The full render is the same command with
`--final`: the file's own size and samples. Between the two, `--good` makes a
clip fit to deliver and post within `--within` seconds (`GOOD_SECONDS` unless
given): up to 960 pixels on its long side, its real length at the file's rate,
few samples and the denoiser, as many frames rendered as fit and the ones
between made from their depth and motion (`moody_blender.smoothed`,
`between.py`). `renders/<name>-good.mp4`, and the report says `size`,
`samples`, `rendered`, `filled`, `fps`, and `seconds_long`.

What a camera cuts off is in `cut_off`, one sentence, on a still or on most
frames of a clip: the subject is everything but wide flat ground.

- `render`: the frame the file was saved on, `--frame N`, or a clip of
  `--from F --to L` (both included) or of the scene's whole range
  (`--animation`). A clip's glimpse refines within a time budget (`--within`,
  `WITHIN_SECONDS` unless given): a few frames across the range first, then
  the frames between, and so on while the next pass still fits, so a heavy
  scene gives a flipbook of evenly spaced frames in the same time a light one
  gives every frame. `every` in the report says which it was. A clip that
  has every frame carries the sound of the file's sound strips (`sound`).
- `turntable`: the named objects or collections turning once in front of the
  file's own camera and lights. `orbit`: a camera the tool brings, circling
  what was named, or everything, fitted to its bounds. Neither is saved into
  the file, and `--final` renders the same turn in full.
- `cameras`: one glimpse from every camera of the file, on one labeled sheet.
- `sheet`: `--count` frames evenly spaced over the scene's range, on one
  sheet: a whole animation at a look, for a fraction of its glimpse.
- `looks`: one glimpse saved under several view settings, side by side. The
  frame is rendered once into OpenEXR and each look is a save of it, so four
  looks cost one render. `--looks` names moods of `MOODS` or looks of
  Blender's own; `--exposures` and `--temperatures` vary one setting. Each
  look reports its brightness and the settings to write into the file once
  one is chosen.
- `angles`: one object or scene from three sides on one sheet, the flat ground
  left out of the framing: where holes, slabs, floating and sunken parts show.
- `light`: the light a glimpse lends a file that has none of its own, written
  into a copy of it (the one tool here that saves a file).
- A moving scene's glimpse after `run` or `convert` is a short clip (`video`)
  and a sheet of four of its frames (`picture`), in one Blender.
- `health`: what would spoil a render or an export, as `renders/<file>-health.md`.

A glimpse reports `final_render_minutes`, for the person. It ends with a frame
of the full render cut short after a second of sampling, on this machine: a
frame of the full render is taken to be that one plus the samples it did not
get to, each at the time the ones it took did, and what happens once (Blender
starting, the scene being built) is added (`final_seconds`).

A clip keeps its frames in `renders/<name>-glimpse/` or `renders/<name>-final/`
and a still keeps none. A full render of a clip that was stopped takes up
where it left off: a frame already there is not rendered again as long as
the file and the command are the ones that made it
(`fresh`). A clip's frames are also compared with their neighbors, and one
unlike both, where those two are alike, is named in `odd_frames`: a flash, a
missing object, a frame that failed.

A full render takes as long as it takes, so it is run as a session job
(`selkies-modal-job start render -- selkies-modal-blender-tool render ... --final`),
which the session counts as use while it runs; a glimpse and a good clip are
waited for. A full clip run outside a job (`SELKIES_MODAL_JOB` unset) stops
after its first frame where it would outlast `HELD_SECONDS`, says the minutes
and the job's command, and keeps what it rendered for the job.

Exit status: 0 done, 1 refused (no such file, camera, or object, in the
tool's words, or a script of `run` that raised), 3 Blender ended without doing
it, 5 ffmpeg failed, 124 a script stopped at its time.
"""

from __future__ import annotations

import argparse
import collections
import json
import math
import os
import re
import shlex
import shutil
import signal
import statistics
import subprocess
import sys
import tempfile
import threading
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = ["/usr/local/share/selkies-modal", str(HERE.parent)]

from render_kit import RESULT_PREFIX, contact_sheet, encode, fail, renders, side_by_side, slug  # noqa: E402

# How a .blend starts: as Blender writes it, or compressed (Zstandard, and gzip before Blender 3.0)
BLEND_STARTS = (b"BLENDER", b"\x28\xb5\x2f\xfd", b"\x1f\x8b")
# The variables of the environment a person's script is run without
SECRET_NAME = re.compile(r"TOKEN|SECRET|KEY|PASSWORD|CREDENTIAL|AUTH", re.IGNORECASE)
# The part that runs in Blender: where the image puts it, else beside this file
INSIDE = next((path for path in (Path("/usr/local/share/selkies-modal/blender/moody_blender.py"), HERE / "moody_blender.py") if path.exists()), None)
# What `convert` reads and writes, as `convert_kit.FORMATS` in Blender has them
FORMATS = (".blend", ".glb", ".gltf", ".fbx", ".obj", ".stl", ".usd", ".usda", ".usdc", ".usdz")
# A glimpse's long side in pixels: a still's, and a frame's of a clip or a sheet
GLIMPSE_SIDE = {"still": 640, "clip": 480, "sheet": 320}
# How long a clip's glimpse may keep refining, and a good clip may take for its frames, in seconds, unless told
WITHIN_SECONDS, GOOD_SECONDS = 90.0, 110.0
# The mean brightness, of 1, under which a picture is called black
DARK = 0.02
# How long `run` gives a script unless told, in seconds, and how much longer before Blender is ended where it will not stop
RUN_SECONDS = 60.0
HUNG_SECONDS = 90.0
# How often a quiet Blender is said to be still working, in seconds
QUIET_SECONDS = 10.0
# The frames on the sheet that shows a moving scene
SHEET_FRAMES = 4
# How long a moving scene's first look may render its clip, in seconds, and the samples a frame of it takes
CLIP_SECONDS = 26.0
CLIP_SAMPLES = 2
# The sides `angles` looks from
ANGLES, ANGLE_SIDE = 3, 560
# A frame is odd where it differs from both neighbors by more than this many times what they differ from
# each other, plus this much of 255, on small gray copies
ODD_TIMES, ODD_LEVELS = 1.25, 1.0
# The moods `looks` knows by name: what each changes from the file's own view settings
MOODS = {
    "as it is": {},
    "punchy": {"look": "AgX - Punchy"},
    "soft": {"look": "AgX - Medium Low Contrast"},
    "contrast": {"look": "AgX - High Contrast"},
    "noir": {"look": "AgX - Greyscale"},
    "warm": {"use_white_balance": True, "white_balance_temperature": 8500.0},
    "cool": {"use_white_balance": True, "white_balance_temperature": 5000.0},
}
DEFAULT_MOODS = ("as it is", "punchy", "warm", "cool")


def said_when_quiet(heard: list[float], done: threading.Event, began: float) -> None:
    """Print that Blender is still working whenever it has said nothing for `QUIET_SECONDS`, until `done`."""
    while not done.wait(1.0):
        now = time.monotonic()
        if now - heard[0] >= QUIET_SECONDS:
            heard[0] = now
            print(f"Blender is still working, {now - began:.0f} s.", file=sys.stderr, flush=True)


def blender(file: Path | None, tool: str, arguments: dict, limit: float | None = None) -> tuple[dict, float]:
    """Run one of `moody_blender.TOOLS` on a file, or on none, in a Blender without a window; its answer, and how long Blender took.

    Each frame's and each script's line of progress is passed on to standard error as it comes, with a line of this
    process's own while Blender says nothing, so a caller and a job's log show how far it is. With a `limit` in
    seconds, a Blender still running at it is ended.

    Raises:
        SystemExit: 1 where the tool refused or the machine has no Blender, 3 where Blender ended without an answer.
    """
    opened = [str(file)] if file else ["--factory-startup"]
    command = ["blender", "-b", *opened, "--python-exit-code", "1", "--python", str(INSIDE), "--", json.dumps({"tool": tool, "arguments": arguments})]
    began = time.monotonic()
    try:
        process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace", env=scrubbed() if tool == "run" else None)
    except FileNotFoundError:
        fail(1, "This machine has no Blender.")
    answer, said = None, collections.deque(maxlen=40)
    heard, done = [began], threading.Event()
    threading.Thread(target=said_when_quiet, args=(heard, done, began), daemon=True).start()
    ender = threading.Timer(limit, process.kill) if limit else None
    if ender:
        ender.daemon = True
        ender.start()
    for line in process.stdout:
        if line.startswith(RESULT_PREFIX):
            answer = json.loads(line[len(RESULT_PREFIX):])
        elif line.startswith(("FRAME ", "PROGRESS ")):
            heard[0] = time.monotonic()
            print(line.split(" ", 1)[1].rstrip(), file=sys.stderr, flush=True)
        else:
            said.append(line.rstrip())
    status = process.wait()
    done.set()
    if ender:
        ender.cancel()
    if answer is None:
        if limit and time.monotonic() - began >= limit:
            fail(124, f"Ended after {limit:.0f} s: one step of the script never gave Blender back, and nothing was saved. Find that step and do it with bpy.data or bmesh.")
        # A script that raised: the line of its traceback that names the error, before Blender's own about the script;
        # else what Blender itself reported as an error, as for a file it could not read
        raised = [line for line in said if re.match(r"\w+(\.\w+)*(Error|Exception)\b", line)] or [
            line.split("ERROR ", 1)[1] for line in said if "| ERROR " in line
        ]
        fail(3, f"Blender ended with status {status} and no answer: {(raised or list(said) or ['it said nothing'])[-1][:400]}")
    if "error" in answer:
        fail(1, answer["error"])
    return answer, time.monotonic() - began


def scrubbed() -> dict[str, str]:
    """The environment a script runs in: this one without its keys and tokens, since the script may be anyone's."""
    return {name: value for name, value in os.environ.items() if not SECRET_NAME.search(name)}


def unsaved(file: Path) -> str:
    """A warning where the Blender on the Screen holds changes to this file that it has not saved, else nothing.

    The tools render the file from disk, so such changes would be missing from the picture without a
    word. Blender is asked through the session's bridge (`run-python.sh`) and given two seconds; a
    machine with no Blender open, or one busy rendering, is not waited for.
    """
    bridge = shutil.which("selkies-modal-blender")
    if bridge is None:
        return ""
    ask = "import bpy, json\nprint(json.dumps([bpy.data.filepath, bpy.data.is_dirty]))\n"
    try:
        asked = subprocess.run([bridge, "2"], input=ask, capture_output=True, text=True, timeout=10)
        path, dirty = json.loads(asked.stdout.strip().splitlines()[-1])
    except (OSError, subprocess.TimeoutExpired, ValueError, IndexError):
        return ""
    if dirty and path and Path(path).resolve() == file.resolve():
        return "The Blender on the Screen has changes to this file that are not saved, and this render is of the file as saved: save there, then render again."
    return ""


def brightness(picture: Path) -> dict:
    """How bright a picture came out: the mean of its pixels' brightest channel, of 1, and the share at each limit."""
    from PIL import Image, ImageChops

    with Image.open(picture) as opened:
        red, green, blue = opened.convert("RGB").split()
    levels = ImageChops.lighter(ImageChops.lighter(red, green), blue).histogram()
    total = sum(levels)
    return {
        "mean": round(sum(level * count for level, count in enumerate(levels)) / total / 255, 3),
        "clipped": round(sum(levels[250:]) / total, 3),
        "black": round(sum(levels[:6]) / total, 3),
    }


def odd_frames(shots: list[dict]) -> list:
    """The frames of a clip unlike both their neighbors, where those two are alike: a flash, a missing object, a failed frame.

    Frames are compared as small gray copies by their mean difference, of 255. Through steady motion a
    frame's two neighbors are further apart than either is from it (0.24 to 0.76 of their distance, over
    two test clips), so a frame further from both than `ODD_TIMES` their distance, plus `ODD_LEVELS` for
    the noise of two renders of one view, is odd; three small objects missing for a frame of a moving
    shot read 1.75 times. A cut is not odd: the frame after it is like the one that follows. Returns the
    frames' own labels.
    """
    from PIL import Image, ImageChops, ImageStat

    small = []
    for shot in shots:
        with Image.open(shot["file"]) as opened:
            small.append(opened.convert("L").resize((64, 36)))

    def apart(one: int, other: int) -> float:
        return ImageStat.Stat(ImageChops.difference(small[one], small[other])).mean[0]

    odd = []
    for index in range(1, len(small) - 1):
        limit = ODD_TIMES * apart(index - 1, index + 1) + ODD_LEVELS
        if apart(index - 1, index) > limit and apart(index, index + 1) > limit:
            odd.append(shots[index]["label"])
    return odd


def final_seconds(report: dict, count: int, start_seconds: float) -> float:
    """Roughly how long the full render would take on this machine, in seconds, from a glimpse's own report.

    A frame is the one the glimpse cut short at the full size (`moody_blender.timed_frame`) plus the samples
    it did not take, at what its own cost; `count` such frames are added to `start_seconds`, Blender's start,
    and to what the first shot spent before its first sample beyond what that frame did: building the scene,
    which is done once. What adaptive sampling saves is not in it, so a picture that converges early is done
    sooner. Where no sample was timed (EEVEE counts none), a shot is scaled whole by the full render's
    pixels and samples over the glimpse's.
    """
    full, shots, timed = report["full"], report["shots"], report.get("timed", {})
    if "sample_seconds" in timed:
        once = start_seconds + max(0.0, shots[0]["before"] - timed["before"])
        return once + count * (timed["seconds"] + max(0, full["samples"] - timed["samples"]) * timed["sample_seconds"])
    work = (full["size"][0] * full["size"][1] * full["samples"]) / (report["size"][0] * report["size"][1] * report["samples"])
    return start_seconds + count * statistics.fmean(shot["seconds"] for shot in shots) * work


def fresh(folder: Path, file: Path, command: dict) -> bool:
    """Whether a full render's folder was started by this same file and command, so its frames can be kept.

    The folder is emptied and marked for this render where it was not. The mark is the file's size and
    time of writing and what was asked for.
    """
    mark = folder / ".moody-render.json"
    made_by = json.dumps({"size": file.stat().st_size, "written": file.stat().st_mtime_ns, **command}, sort_keys=True)
    if mark.exists() and mark.read_text() == made_by:
        return True
    shutil.rmtree(folder, ignore_errors=True)
    folder.mkdir(parents=True)
    mark.write_text(made_by)
    return False


def asked_of(options: argparse.Namespace) -> dict:
    """What every tool that renders passes on to Blender, from the command line."""
    return {
        "camera": options.camera, "clay": options.clay, "hide": options.hide, "show": options.show, "samples": options.samples,
        "engine": options.engine, "exposure": options.exposure, "view": options.view, "sun_elevation": options.sun_elevation,
        "fit": options.fit, "whole": options.whole,
    }


def shot_or_clip(file: Path, options: argparse.Namespace, name: str, asked: dict, clip: bool) -> dict:
    """Render a still or a clip, as a glimpse or in full, and report it (`render`, `turntable`, and `orbit` end here).

    A clip's frames stay in a folder named for it; a still's one frame is rendered into a folder of its own
    that goes with the run, so a still never takes a clip's frames of the same name with it.
    """
    preset = preset_of(options)
    asked = {**asked_of(options), **asked, "final": options.final, "good": options.good, "side": GLIMPSE_SIDE["clip" if clip else "still"]}
    if not clip:
        with tempfile.TemporaryDirectory() as scratch:
            return made_in(Path(scratch), file, options, name, asked, clip)
    folder = renders() / f"{name}-{preset}"
    if options.final:
        asked["resume"] = fresh(folder, file, asked)
        if not os.environ.get("SELKIES_MODAL_JOB"):
            asked["held"] = as_a_job(name)
            signal.signal(signal.SIGTERM, lambda *_: ended(folder, asked["held"]))
    else:
        shutil.rmtree(folder, ignore_errors=True)
        asked["budget"] = options.within or (GOOD_SECONDS if options.good else WITHIN_SECONDS)
    return made_in(folder, file, options, name, asked, clip)


def ended(folder: Path, job: str) -> None:
    """A full clip stopped from outside, as by a command's time limit: say what is saved and how to go on from it."""
    saved = len(list(folder.glob("frame_*.png")))
    fail(124, f"Stopped with {saved} frames saved in {folder}. This goes on from them, as a job: `{job}`")


def preset_of(options: argparse.Namespace) -> str:
    """Which of the three qualities was asked for: `glimpse`, `good`, or `final`."""
    return "final" if options.final else "good" if options.good else "glimpse"


def as_a_job(name: str) -> str:
    """The command that runs this same one as a session job, the file named by its whole path so it runs from anywhere."""
    words = sys.argv[1:]
    file = parsed(words).file
    words = [str(Path(file).absolute()) if word == file else word for word in words]
    return f"selkies-modal-job start {slug(name)}-final -- selkies-modal-blender-tool {shlex.join(words)}"


def made_in(folder: Path, file: Path, options: argparse.Namespace, name: str, asked: dict, clip: bool) -> dict:
    """Render what `shot_or_clip` set up into `folder`, and finish it: a still copied out with its brightness read, a clip encoded and its frames compared."""
    preset = preset_of(options)
    asked["folder"] = str(folder)
    warning = unsaved(file)
    report, seconds = blender(file, "render", asked)
    shots = report.pop("shots")
    common = {
        "preset": preset, "camera": report["camera"], "engine": report["engine"], "device": report["device"],
        "samples": report["samples"], "size": report["size"], "render_seconds": round(seconds, 1),
    }
    start = seconds - sum(shot["seconds"] for shot in shots) - report.get("timed", {}).get("seconds", 0.0)
    if not clip:
        made = Path(shots[0]["file"])
        picture = renders() / f"{name}-{preset}{made.suffix}"
        shutil.copyfile(made, picture)
        result = {"picture": str(picture), **common, "frame": shots[0]["label"]}
        if picture.suffix == ".png":
            result["brightness"] = brightness(picture)
            if result["brightness"]["mean"] < DARK:
                warning = warning or "The picture is all but black: no light reaches what the camera sees, the exposure is far too low, or the camera is inside something."
    else:
        # A full render that took up where a stopped one left off rendered only some of its frames in this run
        frames = [{"label": int(path.stem.split("_")[-1]), "file": str(path)} for path in sorted(folder.glob("frame_*.png"))]
        video = renders() / f"{name}-{preset}.mp4"
        # The rate at which the frames there are last as long as the range does
        fps = report["fps"] * len(frames) / report["of"]
        encode(folder, fps, video, preset, report.get("sound"))
        result = {
            "video": str(video), **common, "frames": len(frames), "of_frames": report["of"], "every": report["every"], "fps": round(fps, 3),
            "seconds_long": round(report["of"] / report["fps"], 2), "frames_folder": str(folder), "odd_frames": odd_frames(frames),
        }
        if report["every"] > 1:
            result["note"] = f"A flipbook of one frame in {report['every']}: all of them did not fit in {asked['budget']:g} s. --within gives it longer, --from and --to a part of it."
        elif "held" in report:
            result["note"] = f"{report['rendered']} frames were rendered, each held in place of its neighbors: none could be made between them, since {report['held']}."
        if frames and all(brightness(Path(shot["file"]))["mean"] < DARK for shot in frames[:: max(1, len(frames) // 5)]):
            warning = warning or "The frames are black: no light reaches what the camera sees, or the exposure is far too low."
    if preset == "glimpse" and shots and asked.get("timed", True):
        estimate = final_seconds({**report, "shots": shots}, report["of"] if clip else 1, start)
        result["final_render_minutes"] = max(1, math.ceil(estimate / 60))
        result["final_render_seconds"] = round(estimate)
        result["final"] = report["full"]
    for key in ("rendered", "filled", "cut_off", "widened", "fitted", "fitted_to", "radius", "camera_distance", "simulation", "sound", "gpu_peak", "timed"):
        if key in report:
            result[key] = report[key]
    if warning:
        result["warning"] = warning
    return result


def sheet_of(file: Path, options: argparse.Namespace, name: str, asked: dict, columns: int) -> dict:
    """Render several small pictures (every camera, or frames across the range) and lay them out on one labeled sheet."""
    folder = renders() / name
    shutil.rmtree(folder, ignore_errors=True)
    warning = unsaved(file)
    report, seconds = blender(file, "render", {**asked_of(options), "side": GLIMPSE_SIDE["sheet"], **asked, "folder": str(folder)})
    shots = report["shots"]
    entries = [{"name": str(shot["label"]), "picture": shot["file"]} for shot in shots]
    sheet = contact_sheet(entries, renders() / f"{name}.png", cell=tuple(report["size"]), columns=columns)
    result = {
        "picture": str(sheet), "pictures": entries, "engine": report["engine"], "device": report["device"],
        "samples": report["samples"], "size": report["size"], "render_seconds": round(seconds, 1),
    }
    for key in ("cut_off", "widened", "fitted", "simulation"):
        if key in report:
            result[key] = report[key]
    if warning:
        result["warning"] = warning
    return result


def glimpsed(file: Path, moving: bool) -> dict:
    """The picture that follows a script or a conversion: a clip where something moves, with a sheet of its frames, else one still.

    Its camera and light are fitted where the file has none, and no frame of the full render is timed,
    which would cost seconds the person is waiting through.
    """
    options = parsed(["render", str(file), "--fit"])
    stem = slug(file.stem)
    if moving:
        return first_look(file, options, f"{stem}-glimpse")
    return shot_or_clip(file, options, stem, {"kind": "frames", "timed": False}, False)


def first_look(file: Path, options: argparse.Namespace, name: str) -> dict:
    """A short clip of a moving scene in one Blender, for the person, and a sheet of its frames, for the agent's own eyes.

    The clip has few samples and the denoiser, and as many frames, evenly spaced, as render in `CLIP_SECONDS`.
    """
    folder = renders() / name
    shutil.rmtree(folder, ignore_errors=True)
    asked = {**asked_of(options), "kind": "frames", "timed": False, "samples": CLIP_SAMPLES, "clip_budget": CLIP_SECONDS,
             "side": GLIMPSE_SIDE["still"], "folder": str(folder)}
    report, seconds = blender(file, "render", asked)
    shots, fps = report["shots"], report["clip_fps"]
    video = renders() / f"{name}.mp4"
    encode(folder, fps, video, "glimpse")
    picked = sorted({round((len(shots) - 1) * step / (SHEET_FRAMES - 1)) for step in range(SHEET_FRAMES)})
    entries = [{"name": str(shots[index]["label"]), "picture": shots[index]["file"]} for index in picked]
    sheet = contact_sheet(entries, renders() / f"{name}.png", cell=tuple(report["size"]), columns=2)
    result = {
        "video": str(video), "picture": str(sheet), "engine": report["engine"], "samples": report["samples"], "size": report["size"],
        "frames": len(shots), "fps": round(fps, 2), "seconds_long": round(len(shots) / fps, 1), "render_seconds": round(seconds, 1),
        "brightness": brightness(Path(entries[0]["picture"])),
    }
    for key in ("cut_off", "fitted", "simulation"):
        if key in report:
            result[key] = report[key]
    return result


def script_run(options: argparse.Namespace) -> tuple[dict, int]:
    """Run a script (`script_kit.run`), glimpse what it made where asked, and give the report and the exit status."""
    script = Path(options.script).absolute()
    if not script.is_file():
        fail(1, f"No script is at {script}.")
    source = Path(options.input).absolute() if options.input else None
    if source and not source.is_file():
        fail(1, f"No file is at {source}.")
    project = renders().parent
    default = project / f"{slug(script.stem)}.blend"
    if source and default == source:
        default = default.with_name(f"{default.stem}-edited.blend")
    asked = {
        "script": str(script), "source": str(source) if source else "", "project": str(project), "save": options.save or "",
        "default": str(default), "within": options.within, "slow": options.slow,
    }
    report, seconds = blender(None, "run", asked, limit=options.within + HUNG_SECONDS)
    report["total_seconds"] = round(seconds, 1)
    if options.glimpse and report["objects"]:
        moving = report["animated"] > 0 and report["frames"][1] > report["frames"][0]
        report["glimpse"] = glimpsed(Path(report["saved"]), moving)
    return report, 1 if "script_error" in report else 124 if "stopped" in report else 0


def converted(options: argparse.Namespace) -> dict:
    """Convert a model (`convert_kit.convert`), adding the `.blend` a conversion to another format always comes with."""
    source = Path(options.source).absolute()
    if not source.is_file():
        fail(1, f"No file is at {source}.")
    outputs = [Path(name).absolute() for name in options.outputs]
    unknown = [path.name for path in (source, *outputs) if path.suffix.lower() not in FORMATS]
    if unknown:
        fail(1, f"Not a format this converts: {', '.join(unknown)}. It takes {', '.join(FORMATS)}.")
    if source.suffix.lower() != ".blend" and not any(path.suffix.lower() == ".blend" for path in outputs):
        # Beside the source, under a name that replaces nothing already there
        beside = source.with_suffix(".blend")
        outputs.append(beside.with_name(f"{source.stem}-converted.blend") if beside.exists() else beside)
    asked = {"source": str(source), "outputs": [str(path) for path in outputs], "cameras": options.cameras, "lights": options.lights}
    report, seconds = blender(None, "convert", asked)
    report["seconds"] = round(seconds, 1)
    if options.glimpse:
        shown = next((path for path in outputs if path.suffix.lower() == ".blend"), source)
        held = report["source"]
        report["glimpse"] = glimpsed(shown, held["animated"] > 0 and held["frames"][1] > held["frames"][0])
    return report


def lit(options: argparse.Namespace) -> dict:
    """Write the light a first look lends into the file, beside it under another name unless `--save` says where."""
    file = Path(options.file).absolute()
    if not file.is_file():
        fail(1, f"No file is at {file}.")
    save = Path(options.save).absolute() if options.save else file.with_name(f"{file.stem}-lit.blend")
    report, _ = blender(file, "light", {"save": str(save)})
    return report


def variants(options: argparse.Namespace) -> list[dict]:
    """The looks asked for, each a label and the view settings it changes: moods by name, Blender's looks, exposures, temperatures."""
    chosen = []
    for name in [part.strip() for part in (options.looks or "").split(",") if part.strip()]:
        chosen.append({"label": name, "set": MOODS[name] if name in MOODS else {"look": name}})
    for stops in [float(part) for part in (options.exposures or "").split(",") if part.strip()]:
        chosen.append({"label": f"{stops:+g} stops", "set": {"exposure": stops}})
    for kelvin in [float(part) for part in (options.temperatures or "").split(",") if part.strip()]:
        chosen.append({"label": f"{kelvin:g} K", "set": {"use_white_balance": True, "white_balance_temperature": kelvin}})
    return chosen or [{"label": name, "set": MOODS[name]} for name in DEFAULT_MOODS]


def worded(words: list[str]) -> list[str]:
    """The command's words with `--exposures` joined to its value, which argparse takes for an option where it starts with a minus (`-1,1`)."""
    joined: list[str] = []
    for word in words:
        if joined and joined[-1] == "--exposures":
            joined[-1] += f"={word}"
        else:
            joined.append(word)
    return joined


def parsed(words: list[str]) -> argparse.Namespace:
    """The command line's words as options, with every default."""
    parser = argparse.ArgumentParser(description="Moody's Blender tools, for a saved .blend of this machine's project.")
    commands = parser.add_subparsers(dest="command", required=True)
    picture = argparse.ArgumentParser(add_help=False)
    picture.add_argument("file", help="the saved .blend")
    picture.add_argument("--camera", help="the camera to render from (default: the file's)")
    picture.add_argument("--name", default="", help="what the result is called under renders/ (default: the file's name)")
    picture.add_argument("--clay", action="store_true", help="every surface in one matte gray, glass left out")
    picture.add_argument("--hide", nargs="*", default=[], metavar="PREFIX", help="leave out objects whose name starts with one of these")
    picture.add_argument("--show", nargs="*", default=[], metavar="COLLECTION", help="render these collections though the file hides them")
    picture.add_argument("--samples", type=int, help="the full render's samples (default: the file's, 128 at most)")
    picture.add_argument("--engine", default="CYCLES", choices=["CYCLES", "BLENDER_EEVEE", "BLENDER_WORKBENCH"])
    picture.add_argument("--exposure", type=float, help="in stops, in place of the file's")
    picture.add_argument("--view", help="the view transform, in place of the file's")
    picture.add_argument("--sun-elevation", type=float, help="degrees, for the world's Sky Texture, in place of the file's")
    picture.add_argument("--fit", action="store_true", help="bring a camera and a light where the file has none")
    picture.add_argument("--whole", action="store_true", help="widen the lens just enough to keep the subject in the picture")
    moving = argparse.ArgumentParser(add_help=False)
    quality = moving.add_mutually_exclusive_group()
    quality.add_argument("--good", action="store_true", help="a clip fit to deliver, in about two minutes")
    quality.add_argument("--final", action="store_true", help="the full render, not a glimpse")
    moving.add_argument("--within", type=float, help="how long a clip's glimpse may keep refining, or a good clip's frames may take, in seconds")

    still = commands.add_parser("render", parents=[picture, moving])
    still.add_argument("--frame", type=int, help="the frame of a still (default: the one the file was saved on)")
    still.add_argument("--from", dest="first", type=int, help="the first frame of a clip")
    still.add_argument("--to", dest="last", type=int, help="the last frame of a clip, included")
    still.add_argument("--animation", action="store_true", help="a clip of the scene's whole range")
    still.add_argument("--format", default="png", choices=["png", "png16", "exr"], help="a full still's file: 8-bit PNG, 16-bit PNG, or OpenEXR")
    turn = commands.add_parser("turntable", parents=[picture, moving])
    turn.add_argument("target", nargs="+", help="the objects or collections that turn")
    turn.add_argument("--seconds", type=float, default=4.0, help="how long the turn lasts")
    circle = commands.add_parser("orbit", parents=[picture, moving])
    circle.add_argument("--target", action="append", default=[], help="an object or a collection to circle (default: everything)")
    circle.add_argument("--seconds", type=float, default=4.0, help="how long the circle lasts")
    circle.add_argument("--elevation", type=float, default=15.0, help="how high the camera looks from, in degrees")
    commands.add_parser("cameras", parents=[picture])
    across = commands.add_parser("sheet", parents=[picture])
    across.add_argument("--count", type=int, default=12, help="how many frames, evenly spaced over the scene's range")
    moods = commands.add_parser("looks", parents=[picture])
    moods.add_argument("--frame", type=int)
    moods.add_argument("--looks", help=f"moods ({', '.join(MOODS)}) or looks of Blender's own, separated by commas")
    moods.add_argument("--exposures", help="exposures in stops, separated by commas")
    moods.add_argument("--temperatures", help="white balance temperatures in kelvin, separated by commas")
    commands.add_parser("health").add_argument("file", help="the saved .blend")
    around = commands.add_parser("angles", parents=[picture])
    around.add_argument("--target", action="append", default=[], metavar="NAME", help="what to look round (default: everything but flat ground)")
    lighting = commands.add_parser("light")
    lighting.add_argument("file", help="the saved .blend")
    lighting.add_argument("--save", help="where the lit file goes (default: beside it, as `<name>-lit.blend`)")
    scripted = commands.add_parser("run", description=(
        "Run a script in a Blender with no window and save the scene. The script is run as it is, so take no line out of it: "
        "its own render call is held (the report gives the command that renders), and what it saves or exports stays in the project folder."
    ))
    scripted.add_argument("script", help="the Python script to run in Blender")
    scripted.add_argument("--file", dest="input", help="the .blend to run it on (default: an empty scene)")
    scripted.add_argument("--save", help="the .blend to save (default: what the script saves, else the script's name)")
    scripted.add_argument("--within", type=float, default=RUN_SECONDS, help="how long the script may run, in seconds")
    scripted.add_argument("--glimpse", action="store_true", help="then a picture, or a sheet of frames of a moving scene")
    scripted.add_argument("--slow", action="store_true", help="leave every operator as it is, to compare")
    moved = commands.add_parser("convert")
    moved.add_argument("source", help="the model to read: .blend, .glb, .gltf, .fbx, .obj, .stl, or .usd")
    moved.add_argument("outputs", nargs="+", help="the files to write, each in the format of its suffix")
    moved.add_argument("--cameras", action="store_true", help="write the scene's cameras into a GLB or glTF")
    moved.add_argument("--lights", action="store_true", help="write the scene's lights into a GLB or glTF")
    moved.add_argument("--glimpse", action="store_true", help="then a picture")
    return parser.parse_args(worded(words))


def main() -> int:
    """Run the tool asked for and print what it made."""
    options = parsed(sys.argv[1:])
    if INSIDE is None:
        fail(1, "The part of this tool that runs in Blender (moody_blender.py) is not on this machine.")
    if options.command == "run":
        report, status = script_run(options)
        print(json.dumps(report))
        return status
    if options.command == "light":
        print(json.dumps(lit(options)))
        return
    if options.command == "convert":
        print(json.dumps(converted(options)))
        return 0

    file = Path(options.file).absolute()
    if not file.is_file():
        fail(1, f"No file is at {file}. Save the scene first; a path is relative to the folder the command runs in.")
    with file.open("rb") as opened:
        if not opened.read(7).startswith(BLEND_STARTS):
            fail(1, f"{file.name} is not a .blend: import it into Blender and save it as one, then render that.")
    stem = slug(getattr(options, "name", "") or file.stem)

    if options.command == "render":
        clip = options.animation or options.first is not None or options.last is not None
        if options.good and options.frame is not None:
            fail(1, "--good makes a clip: a still is quick in full, so ask for it with --final.")
        clip = clip or options.good
        if clip and options.frame is not None:
            fail(1, "--frame is a still, and --from, --to, and --animation are a clip: ask for one.")
        asked: dict = {"kind": "frames", "image_format": options.format if options.final and not clip else "png"}
        if clip:
            asked["range"] = [options.first, options.last]
        elif options.frame is not None:
            asked["frames"] = [options.frame]
        name = stem if options.name or not options.camera else f"{stem}-{slug(options.camera)}"
        result = shot_or_clip(file, options, name, asked, clip)
    elif options.command in ("turntable", "orbit"):
        asked = {"kind": "turn", "target": options.target, "seconds": options.seconds, "orbit": options.command == "orbit"}
        if options.command == "orbit":
            asked["elevation"] = options.elevation
        result = shot_or_clip(file, options, stem if options.name else f"{stem}-{options.command}", asked, True)
    elif options.command == "angles":
        options.fit = True
        asked = {"kind": "turn", "orbit": True, "target": options.target, "count": ANGLES, "elevation": 18.0, "samples": options.samples or 8}
        result = sheet_of(file, options, f"{stem}-angles", {**asked, "side": ANGLE_SIDE}, ANGLES)
    elif options.command == "cameras":
        result = sheet_of(file, options, f"{stem}-cameras", {"kind": "cameras"}, 3)
    elif options.command == "sheet":
        if options.count < 1:
            fail(1, "--count is how many frames the sheet shows: 1 at least.")
        result = sheet_of(file, options, f"{stem}-sheet", {"kind": "frames", "spread": options.count}, 4)
    elif options.command == "looks":
        folder = renders() / f"{stem}-looks"
        shutil.rmtree(folder, ignore_errors=True)
        asked = {**asked_of(options), "side": GLIMPSE_SIDE["still"], "folder": str(folder), "frame": options.frame, "variants": variants(options)}
        warning = unsaved(file)
        report, seconds = blender(file, "looks", asked)
        made = [(look["label"], Path(look["picture"])) for look in report["looks"] if "picture" in look]
        if not made:
            fail(1, f"None of the looks could be set in this file: {report['looks']}")
        sheet = side_by_side(made, renders() / f"{stem}-looks.png", scale=1.0)
        for look in report["looks"]:
            if "picture" in look:
                look["brightness"] = brightness(Path(look["picture"]))
        result = {
            "picture": str(sheet), "looks": report["looks"], "own": report["own"], "camera": report["camera"], "frame": report["frame"],
            "size": report["size"], "render_seconds": round(seconds, 1), **{key: report[key] for key in ("simulation",) if key in report},
        }
        if warning:
            result["warning"] = warning
    else:
        report, seconds = blender(file, "health", {})
        lines = [f"# Health of {file.name}", ""] + report.pop("lines")
        written = renders() / f"{stem}-health.md"
        written.write_text("\n".join(lines) + "\n")
        result = {"report": str(written), **report, "seconds": round(seconds, 1)}
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
