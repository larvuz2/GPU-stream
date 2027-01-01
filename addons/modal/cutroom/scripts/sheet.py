# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Map a piece of footage before cutting it: contact sheets to look at, its scene cuts, its black, and its level.

    cutroom sheet VIDEO [--out sheets/NAME] [--every 1] [--start S --end E] [--tile 8x8] [--width 320]
    cutroom sheet VIDEO --at 2.3,3.3,4.85,5.25 [--out sheets/NAME] [--width 480]

An agent cannot watch a video, so this turns one into what it can read.

- **Contact sheets.** One frame every `--every` seconds, each with its time
  in the source burned into its corner, tiled into pictures of `--tile`
  frames (`sheet_01.jpg`, ...). One frame a second maps a whole video; half a
  second between `--start` and `--end` reads one stretch closely.
- **Check frames.** `--at` takes the frames at chosen seconds instead, each
  labeled, on one picture (`frames.jpg`): the way to look at a title's
  timing or a finished cut's first frame.
- **Scene cuts.** The seconds at which the picture changes by more than
  `--scene` (0.3), as FFmpeg's scene score measures it (`scene_cuts`, which
  `cutroom edit add --shots` splits a generated chunk by as well). A cut made
  on one of these is never in the middle of a shot. That score counts levels
  of brightness, so a cut between two dark shots hardly has one; those are
  found again with the shadows lifted (`dark_cuts`). A flash (lightning, a
  muzzle, one white frame a video model leaves) scores as two cuts a few
  frames apart, into it and out of it; those are kept out of `scene_cuts`
  and listed under `flashes` (`settled`).
- **Black.** Stretches of black longer than 0.2 s: fades to skip.
- **Level.** The sound's mean and peak volume and its integrated loudness.
  A recording with no voice reads low and flat, and a speech model invents
  words on silence, so the level is read before a transcript is believed.
  A video with no sound at all, as every generated clip is, has `sound`
  null and is not read for one: FFmpeg refuses a pass that has no stream
  to read.

Everything measured is printed as one JSON object and kept as
`footage.json` beside the sheets. The sheets are for `preview` with `look`,
which hands their pictures to the agent.

The filters are the ones the workflow this engine comes from ran by hand:
`fps`, `scale`, `drawtext`, and `tile` for a sheet, `select='gt(scene,0.3)'`
with `showinfo` for the cuts.

Where a sheet cannot be made, the command ends with status 1 and one line
naming the file, the pass that failed, and FFmpeg's own last words, or the
signal that ended it (`failure`): never a dump of FFmpeg's log, and never a
status with nothing said.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import signal
import subprocess
import sys
from pathlib import Path
from typing import Any, NamedTuple, Sequence

from check import integrated_lufs
from common import font_file, run, save_json, tool

FLASH = 0.3
SAME = 12
SIDE = 0.1
LIFT = "format=gray,lutyuv=y='255*pow(val/255,0.5)'"
DARK = 80
DARK_SHARE = 1 / 3


class Cuts(NamedTuple):
    """A video's scene cuts in seconds, and the runs of cuts too close together to be shots, each as the seconds it held."""

    cuts: list[float]
    flashes: list[list[float]]


def parse_tile(value: str) -> tuple[int, int]:
    """A `--tile` argument, `COLUMNSxROWS`."""
    try:
        columns, rows = (int(x) for x in value.lower().split("x"))
    except ValueError:
        raise argparse.ArgumentTypeError(f"{value!r} is not COLUMNSxROWS") from None
    if columns < 1 or rows < 1:
        raise argparse.ArgumentTypeError(f"{value!r} has no frames")
    return columns, rows


def time_label(start: float, every: float) -> str:
    """The `drawtext` text that shows a frame's second in the source, with a tenth where frames are closer than 1 s.

    Frames are numbered from zero after the seek, so the source's second is
    the frame's own time plus `start`. `drawtext` formats integers only, so a
    tenth is a second integer after a point.
    """
    at = f"t+{start:g}"
    whole = f"%{{eif\\:trunc({at})\\:d}}"
    if every >= 1 and float(start).is_integer():
        return whole
    return f"{whole}.%{{eif\\:mod(trunc(({at})*10)\\,10)\\:d}}"


def sheet_count(seconds: float, every: float, columns: int, rows: int) -> int:
    """How many sheets a stretch of `seconds` fills at one frame every `every` seconds."""
    frames = max(1, math.ceil(seconds / every))
    return math.ceil(frames / (columns * rows))


def scene_times(log: str) -> list[float]:
    """The seconds `showinfo` printed for the frames a scene filter let through."""
    return [round(float(t), 3) for t in re.findall(r"pts_time:\s*(\d+(?:\.\d+)?)", log)]


def scene_cuts(
    video: str, threshold: float = 0.3, start: float = 0.0, end: float | None = None
) -> Cuts:
    """The seconds a video's picture changes by more than `threshold` between `start` and `end`, flashes kept apart (`settled`).

    Each second is that of the first frame of the new picture, as
    `showinfo` prints it for the frames `select='gt(scene,T)'` lets
    through; `showinfo` prints six significant digits, so a caller that
    needs a frame rounds the second to the frame grid of the video.
    """
    log = scene_log(video, f"select='gt(scene,{threshold:g})'", start, end)
    lifted = scene_log(
        video, f"{LIFT},select='gt(scene,{threshold * DARK_SHARE:g})'", start, end
    )
    bright = scene_times(log)
    dark = [t for t in dark_cuts(lifted) if t not in bright]
    found = sorted((round(t + start, 3), t in dark) for t in [*bright, *dark])
    return settled(video, [at for at, _ in found], {at for at, d in found if d})


def scene_log(video: str, chosen: str, start: float, end: float | None) -> str:
    """What `showinfo` prints of the frames the filter `chosen` lets through between two seconds."""
    return ffmpeg_log(
        [*window(start, end), "-i", video, "-an", "-vf", f"{chosen},showinfo"],
        f"cutroom sheet: finding the scene cuts of {video} failed",
    )


def dark_cuts(log: str) -> list[float]:
    """The seconds `showinfo` printed for frames that are dark, of those a scene filter let through with the shadows lifted.

    Two night shots may differ by seven levels of 255, which scores 0.07.
    `LIFT` takes the square root of the brightness, which sets such a cut
    well apart from the motion and the grain around it: on finished films
    darkened to a fifth of their light, with and without grain, motion
    scored 0.09 at most and most cuts more than 0.1, so a dark cut is asked
    for `DARK_SHARE` of the threshold. A frame is dark whose lifted mean is
    under `DARK`, a tenth of full light; a brighter one is judged by the
    plain score alone.
    """
    found = re.findall(r"pts_time:\s*(\d+(?:\.\d+)?).*?mean:\[(\d+)", log)
    return [round(float(t), 3) for t, mean in found if int(mean) < DARK]


def settled(
    video: str, found: list[float], dark: frozenset[float] | set[float] = frozenset()
) -> Cuts:
    """Scene cuts with flashes taken out, and each run of cuts under `FLASH` seconds apart made one.

    FFmpeg's scene score is how much more a frame differs from the one
    before than that one did from its own, so one white frame scores as a
    cut into it and not out of it, and a flash of a few frames as two cuts
    a few frames apart; a cut whose first frames are still settling scores
    the same way. Taken as they are, any of these makes a shot a few frames
    long, or cuts a shot that goes on. So every cut, or run of cuts, is
    looked at from `SIDE` seconds before it to `FLASH` seconds after it:
    where the picture there is alike (`alike`), it was a flash and the shot
    goes on through it; otherwise it is one cut at the run's first second,
    where the picture first changes. A flash, and a run of more than one
    cut, is listed in `flashes`, so whoever cuts on these can look at it.
    The cuts among `dark` are compared with their shadows lifted, since two
    dark pictures are alike in plain levels whatever they show.
    """
    runs: list[list[float]] = []
    for at in found:
        if runs and at - runs[-1][-1] < FLASH:
            runs[-1].append(at)
        else:
            runs.append([at])
    cuts, flashes = [], []
    for run_ in runs:
        flash = alike(
            video,
            max(0.0, run_[0] - SIDE),
            run_[-1] + FLASH,
            lifted=dark.issuperset(run_),
        )
        if not flash:
            cuts.append(run_[0])
        if flash or len(run_) > 1:
            flashes.append(run_)
    return Cuts(cuts, flashes)


def alike(video: str, before: float, after: float, lifted: bool = False) -> bool:
    """Whether a video's frames at two seconds show the same picture: under `SAME` levels of 255 apart on average, as 32 by 18 grays, with their shadows `lifted` or plain.

    Two sides of a flash in one shot differ by the motion of a fraction of
    a second, two shots by their whole picture. A cut that changes only
    the color and keeps the brightness scores low on FFmpeg's scene score
    as well, and is not found at all.
    """
    last = f",{LIFT}" if lifted else ""
    done = subprocess.run(
        [tool("ffmpeg"), "-v", "error"]
        + ["-ss", f"{before:.3f}", "-i", video, "-ss", f"{after:.3f}", "-i", video]
        + ["-filter_complex"]
        + [f"{small('0', 'a')};{small('1', 'b')};[a][b]vstack{last}[v]"]
        + ["-map", "[v]", "-frames:v", "1", "-f", "rawvideo", "-"],
        capture_output=True,
        check=False,
    )
    pixels = done.stdout
    if done.returncode != 0 or len(pixels) != 2 * 32 * 18:
        return False
    half = 32 * 18
    return sum(abs(a - b) for a, b in zip(pixels[:half], pixels[half:])) / half < SAME


def small(slot: str, name: str) -> str:
    """The chain that makes input `slot`'s first frame the 32 by 18 gray `alike` compares, as `[name]`."""
    return f"[{slot}:v]trim=end_frame=1,scale=32:18,format=gray[{name}]"


def black_spans(log: str) -> list[tuple[float, float]]:
    """The (start, end) of each stretch `blackdetect` reported."""
    found = re.findall(
        r"black_start:\s*(\d+(?:\.\d+)?)\s+black_end:\s*(\d+(?:\.\d+)?)", log
    )
    return [(round(float(a), 2), round(float(b), 2)) for a, b in found]


def volume(log: str) -> dict[str, float]:
    """The mean and peak volume `volumedetect` printed, in decibels."""
    out = {}
    for key in ("mean_volume", "max_volume"):
        found = re.search(rf"{key}:\s*(-?\d+(?:\.\d+)?) dB", log)
        if found:
            out[key.replace("_volume", "_db")] = float(found.group(1))
    return out


def failure(what: str, done: subprocess.CompletedProcess[str]) -> str:
    """One line saying why a run of FFmpeg or ffprobe failed: `what` it was doing, then its last two lines, or the signal that ended it.

    FFmpeg closes a failure with a summary such as "Error opening output
    files", so the line before it, which names the cause, is kept too. A
    run ended by a signal (an assertion's SIGABRT, the kernel's SIGKILL)
    says so by name, since what it printed is then cut short.
    """
    said = [line.strip() for line in (done.stderr or "").splitlines() if line.strip()]
    words = "; ".join(said[-2:]) or "it printed nothing"
    if done.returncode < 0:
        number = -done.returncode
        name = {each.value: each.name for each in signal.Signals}.get(
            number, f"signal {number}"
        )
        words = f"ended by {name} ({words})"
    return f"{what}: {words[-300:]}"


def ffmpeg(arguments: list[str], what: str) -> str:
    """Run FFmpeg quietly and return what it printed; the script ends with one line (`failure`) where it fails."""
    done = subprocess.run(
        [tool("ffmpeg"), *arguments],
        capture_output=True,
        text=True,
        errors="replace",
        check=False,
    )
    if done.returncode != 0:
        sys.exit(failure(what, done))
    return done.stderr


def footage(video: str) -> tuple[float, bool]:
    """A video's length in seconds and whether it has sound; the script ends with one line where it is no video to read."""
    if not Path(video).is_file():
        sys.exit(f"cutroom sheet: {video} is not there.")
    done = run(
        [
            tool("ffprobe"),
            "-v",
            "error",
            "-show_entries",
            "format=duration:stream=codec_type",
            "-of",
            "json",
            video,
        ],
        check=False,
        capture=True,
    )
    if done.returncode != 0:
        sys.exit(failure(f"cutroom sheet: {video} cannot be read", done))
    info = json.loads(done.stdout or "{}")
    kinds = {stream.get("codec_type") for stream in info.get("streams", [])}
    length = float(info.get("format", {}).get("duration") or 0)
    if "video" not in kinds:
        sys.exit(f"cutroom sheet: {video} has no picture to make a sheet of.")
    if length <= 0:
        sys.exit(
            f"cutroom sheet: {video} is one picture, not a video; look at it as it is."
        )
    return length, "audio" in kinds


def ffmpeg_log(arguments: list[str], what: str) -> str:
    """What FFmpeg prints while running a pass that writes nothing; the script ends with one line where FFmpeg fails."""
    return ffmpeg(["-hide_banner", "-nostats", *arguments, "-f", "null", "-"], what)


def window(start: float, end: float | None) -> list[str]:
    """The input options that read a source between two of its seconds."""
    return ["-ss", f"{start:.3f}", *(["-to", f"{end:.3f}"] if end is not None else [])]


def labeled(text: str, size: int) -> str:
    """The `drawtext` that writes a frame's label, yellow on black at its top left."""
    return (
        f"drawtext=text='{text}':fontfile='{font_file('sans')}':fontsize={size}"
        ":fontcolor=yellow:box=1:boxcolor=black"
    )


def contact_sheets(
    video: str,
    out: Path,
    start: float,
    end: float,
    every: float,
    tile: tuple[int, int],
    width: int,
) -> list[str]:
    """Write the contact sheets of a stretch and return their paths."""
    columns, rows = tile
    for old in out.glob("sheet_*.jpg"):
        old.unlink()
    label = labeled(time_label(start, every), max(14, width // 11))
    chain = f"fps=1/{every:g},scale={width}:-2,{label},tile={columns}x{rows}"
    ffmpeg(
        ["-y", "-v", "error", *window(start, end), "-i", video]
        + ["-vf", chain, "-q:v", "3", str(out / "sheet_%02d.jpg")],
        f"cutroom sheet: the contact sheet of {video} failed",
    )
    return sorted(str(path) for path in out.glob("sheet_*.jpg"))


def stack_layout(count: int, columns: int) -> str:
    """The `xstack` layout that sets `count` frames of one size in rows of `columns`, left to right."""
    cells = []
    for index in range(count):
        x = "+".join(["w0"] * (index % columns)) or "0"
        y = "+".join(["h0"] * (index // columns)) or "0"
        cells.append(f"{x}_{y}")
    return "|".join(cells)


def check_frames(video: str, out: Path, seconds: list[float], width: int) -> str:
    """Write one picture of the frames at chosen seconds, each labeled with its second, in rows of four."""
    frames = [(video, at, f"{at:g}") for at in seconds]
    return labeled_grid(frames, out / "frames.jpg", width)


def labeled_grid(
    frames: Sequence[tuple[str, float, str]],
    target: Path,
    width: int,
    height: int | None = None,
) -> str:
    """Write one picture of single frames, each with its label, in rows of four, and return its path and grid.

    Each frame is `(file, second, label)`: the frame of a video at that
    second, or a picture at second 0. Without `height` each frame is `width`
    wide at its own shape, which the frames of one video share; with it,
    each is fitted inside `width` by `height` and padded black, so pictures
    of different shapes share a grid and a picture's own bands stay visible.

    One frame is taken from each reading of a file, so what the stream
    turns into after that frame is not the graph's concern (`-reinit_filter
    0`). Left on, a video whose color tags change right after a wanted frame
    has FFmpeg 8 set the graph up again before its first picture is out, and
    the picture encoder is then refused the range it is handed and never
    ends.
    """
    inputs: list[str] = []
    chains = []
    fit = f"scale={width}:-2"
    if height:
        fit = (
            f"scale={width}:{height}:force_original_aspect_ratio=decrease,"
            f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2,setsar=1"
        )
    for index, (path, at, text) in enumerate(frames):
        inputs += ["-ss", f"{at:.3f}", "-reinit_filter", "0", "-i", path]
        label = labeled(text, max(14, width // 17))
        chains.append(f"[{index}:v]trim=end_frame=1,{fit},{label}[f{index}]")
    columns = min(4, len(frames))
    rows = math.ceil(len(frames) / columns)
    pads = "".join(f"[f{index}]" for index in range(len(frames)))
    grid = "[f0]null[v]"
    if len(frames) > 1:
        grid = f"{pads}xstack=inputs={len(frames)}:layout={stack_layout(len(frames), columns)}:fill=black[v]"
    ffmpeg(
        ["-y", "-v", "error", *inputs, "-filter_complex", ";".join([*chains, grid])]
        + ["-map", "[v]", "-frames:v", "1", "-q:v", "3", str(target)],
        f"the sheet {target} failed",
    )
    return f"{target} ({columns}x{rows})"


def main() -> None:
    """Write the sheets or the check frames, measure the footage, and print what was found."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("video")
    ap.add_argument(
        "--out",
        default="",
        help="the folder to write into (default sheets/<the video's name>)",
    )
    ap.add_argument(
        "--every",
        type=float,
        default=1.0,
        help="seconds between frames (0.5 for a close look)",
    )
    ap.add_argument("--start", type=float, default=0.0)
    ap.add_argument("--end", type=float)
    ap.add_argument(
        "--tile",
        type=parse_tile,
        default=(8, 8),
        help="COLUMNSxROWS frames on one sheet",
    )
    ap.add_argument(
        "--width",
        type=int,
        default=0,
        help="a frame's width (default 320, or 480 with --at)",
    )
    ap.add_argument(
        "--scene",
        type=float,
        default=0.3,
        help="how much the picture changes at a scene cut",
    )
    ap.add_argument(
        "--at", default="", help="seconds to take check frames at, such as 2.3,3.3,4.85"
    )
    a = ap.parse_args()
    if a.every <= 0:
        sys.exit("--every has to be above zero")
    out = Path(a.out or f"sheets/{Path(a.video).stem}")
    out.mkdir(parents=True, exist_ok=True)
    if a.at:
        seconds = [float(x) for x in a.at.split(",") if x.strip()]
        print(check_frames(a.video, out, seconds, a.width or 480))
        return
    length, has_sound = footage(a.video)
    end = min(a.end, length) if a.end is not None else length
    found: dict[str, Any] = {
        "video": a.video,
        "duration": round(length, 2),
        "start": a.start,
        "end": round(end, 2),
    }
    found["sheets"] = contact_sheets(
        a.video, out, a.start, end, a.every, a.tile, a.width or 320
    )
    found["every"] = a.every
    span = window(a.start, a.end)
    found["scene_cuts"], found["flashes"] = scene_cuts(a.video, a.scene, a.start, a.end)
    black = ffmpeg_log(
        [*span, "-i", a.video, "-an", "-vf", "blackdetect=d=0.2:pix_th=0.10"],
        f"cutroom sheet: finding the black of {a.video} failed",
    )
    found["black"] = [
        (round(x + a.start, 2), round(y + a.start, 2)) for x, y in black_spans(black)
    ]
    found["sound"] = None
    if has_sound:
        sound = ffmpeg_log(
            [*span, "-i", a.video, "-vn", "-af", "volumedetect,ebur128"],
            f"cutroom sheet: reading the level of {a.video} failed",
        )
        if "mean_volume" in sound:
            found["sound"] = {**volume(sound), "lufs": integrated_lufs(sound)}
    save_json(out / "footage.json", found)
    print(json.dumps(found, indent=1))


if __name__ == "__main__":
    main()
