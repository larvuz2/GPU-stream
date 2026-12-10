# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""One frame of a video taken whole, for a reference: which frame stands for its end or its opening, and how it is read.

A chunk of a film continues from the last frame of the chunk before, kept in
the library and handed to the next generation as a reference (`video_frame`).
The literal last frame is the wrong one where a take fades out: it is black,
or a dim picture halfway into the black, and the next chunk would start from
the dark. So the frame is chosen from how bright each frame is
(`lit_frame`): walking back from the end, past the black and near-black frames
(the black test `thumbs.opening_frame` draws a library tile by, one source of
truth, `thumbs.BLACK_LEVEL`), and past the frames that are mid-fade, each
much darker (under `FADE_RATIO`) than the brightest of the
`FADE_WINDOW_SECONDS` before it, to the last frame of the picture fully lit.
A fade starts gently, so the walk then goes back over each frame that is
still darker by more than `FADE_STEP` than the one before it. The opening is
the mirror: forward past a fade in. A cut to a darker shot that holds for
longer than the window is the picture, not a fade, and is kept. A time asked
for takes the frame at that time as it is.

Two readings of the file do it, both by ffmpeg. The first measures each
frame's mean brightness over the `SCAN_SECONDS` at the end (or the opening),
every frame, scaled to `MEASURE_WIDTH` so measuring costs little beside
decoding. The second takes the chosen frame at the source's full size, as a
PNG for the library (a reference for a generation, not a thumbnail), and
beside it the small JPEG `look` hands the model (`looking.look_arguments`),
from one decode. It seeks to half a frame before the chosen time, since a
seek keeps the first frame at or after the time it is given, and the time a
measurement prints is rounded.

The file is one a model generated or a person uploaded, so it is parsed as
`look` and the thumbnails parse one (`looking.py`, `thumbs.py`): in a
directory made for it, by a child that is not the worker's user, with an
empty environment, reading files and nothing over the network, for
`FRAME_SECONDS` at most each reading, a frame of more than
`thumbs.MAX_PIXELS` declined before it is decoded, and nothing written past
`reading.OUTPUT_BYTES` (`reading.limited`). What the file is too large to be
read for is the caller's to hold, since it fetches it.

Two failures are told apart, as the thumbnails tell them: `NoFrame` is the
file's own verdict (not a video, black throughout, shorter than the time
asked, too slow to read), in words for the model; `thumbs.Unavailable` is the
machine's (no ffmpeg, no account to run it as).
"""

from __future__ import annotations

import re
import statistics
from dataclasses import dataclass
from pathlib import Path

from looking import LOOK_BYTES, SOURCE, NoPicture, holding, length, look_arguments, run, unprivileged
from reading import limited
from thumbs import BLACK_LEVEL, MAX_PIXELS, Unavailable, ffmpeg

# How much of a video's end (or opening) is measured: every take a generation makes, whole
SCAN_SECONDS = 60
# How far back a frame is compared, and how much darker than the brightest there it is mid-fade
FADE_WINDOW_SECONDS = 0.5
FADE_RATIO = 0.9
# How much darker than the frame before it a frame at a fade's gentle start is
FADE_STEP = 0.01
# How long each reading of the file may take
FRAME_SECONDS = 60
# The width a frame is scaled to before it is measured
MEASURE_WIDTH = 160
# What the readings write in the file's directory
LEVELS, FRAME, LOOK = "levels.txt", "frame.png", "look.jpg"
# What the frames' places are called, by which end of the video is walked from
ENDS = ("last", "first")


class NoFrame(Exception):
    """Why no frame can be taken of a file, in words for the model: the file's own verdict."""


@dataclass(frozen=True)
class Frame:
    """A frame taken: where in the video it is, why that one, and its pictures."""

    seconds: float
    """Where the frame is, from the video's start, in seconds."""
    length: float
    """How long the video plays, in seconds, or zero where that is not known."""
    why: str
    """Why this frame, in words for the model: "the last 0.8 s fade to black"."""
    picture: bytes
    """The frame at the source's full size, as a PNG."""
    look: bytes
    """The small JPEG `look` hands the model of the frame."""


def measured(text: str) -> list[tuple[float, float]]:
    """Each measured frame's time, from where the reading started, and its mean brightness (0 to 255), in order."""
    return [
        (float(seconds), float(level))
        for seconds, level in re.findall(r"pts_time:([0-9.eE+-]+)\s+lavfi\.signalstats\.YAVG=([0-9.]+)", text)
    ]


def lit_frame(levels: list[float], seconds_apart: float) -> tuple[int, int, int] | None:
    """Walking back from the last of `levels`, the last frame that shows the picture fully lit.

    `levels` are the frames' mean brightness in the order the walk goes
    against (time order, for the end), `seconds_apart` how far apart two
    frames are. The rule is the module's: past the black frames, then past
    every frame much darker than the brightest of the window before it, then
    back over a fade's gentle start; a walk that found no fade does not take
    that last step, so a picture that merely moves is never walked back over.

    Returns:
        The frame's index, and how many frames after it fade and are black; nothing where every frame
        is black.
    """
    lit = [index for index, level in enumerate(levels) if level >= BLACK_LEVEL]
    if not lit:
        return None
    last_lit = index = lit[-1]
    window = max(1, round(FADE_WINDOW_SECONDS / seconds_apart))
    while index > 0 and levels[index] < FADE_RATIO * max(levels[max(0, index - window) : index]):
        index -= 1
    if index < last_lit:
        while index > 0 and levels[index - 1] > levels[index] * (1 + FADE_STEP):
            index -= 1
    return index, last_lit - index, len(levels) - 1 - last_lit


def why(end: str, fading: float, black: float) -> str:
    """Why the frame at `end` was taken, from how many seconds past it fade and are black."""
    span = f"{end} {fading + black:.1f} s"
    if end == "last":
        if fading and black:
            return f"the {span} fade to black"
        if fading:
            return f"the {span} fade toward black"
        return f"the {span} are black" if black else "it ends fully lit, so its very last frame"
    if fading and black:
        return f"the {span} fade in from black"
    if fading:
        return f"the {span} fade in"
    return f"the {span} are black" if black else "it opens fully lit, so its very first frame"


def chosen(times: list[float], levels: list[float], end: str) -> tuple[float, str]:
    """The time of the frame that stands for a video's `end` among the measured ones, and why that one.

    Raises:
        NoFrame: Every frame measured is black.
    """
    seconds_apart = statistics.median(b - a for a, b in zip(times, times[1:])) if len(times) > 1 else 1.0
    walked = levels if end == "last" else levels[::-1]
    found = lit_frame(walked, seconds_apart)
    if found is None:
        raise NoFrame("black")
    index, fading, black = found
    place = index if end == "last" else len(levels) - 1 - index
    return times[place], why(end, fading * seconds_apart, black * seconds_apart)


def measure_command(start: float, end: str) -> list[str]:
    """The reading that writes each frame's mean brightness to `LEVELS`, over the `SCAN_SECONDS` at `end`, from `start`."""
    window = ["-t", str(SCAN_SECONDS)] if end == "first" else (["-ss", f"{start:.3f}"] if start > 0 else [])
    stats = f"scale={MEASURE_WIDTH}:-2,signalstats,metadata=print:key=lavfi.signalstats.YAVG:file={LEVELS}"
    return limited(
        [ffmpeg(), "-nostdin", "-loglevel", "error", "-protocol_whitelist", "file", "-max_pixels", str(MAX_PIXELS), *window,
         "-i", SOURCE, "-an", "-map", "0:v:0", "-vf", stats, "-f", "null", "-"]
    )


def take_command(seconds: float) -> list[str]:
    """The reading that writes the frame at `seconds` as `FRAME`, at full size, and as `LOOK`, from one decode."""
    return limited(
        [ffmpeg(), "-nostdin", "-loglevel", "error", "-protocol_whitelist", "file", "-y", "-max_pixels", str(MAX_PIXELS),
         "-ss", f"{max(seconds, 0.0):.4f}", "-i", SOURCE, "-an",
         "-map", "0:v:0", "-frames:v", "1", "-update", "1", "-pix_fmt", "rgb24", FRAME,
         "-map", "0:v:0", *look_arguments("image", 0.0), LOOK]
    )


def written(folder: Path, name: str) -> bytes | None:
    """What a reading wrote to `name` in `folder`, or nothing where it wrote no file there."""
    path = folder / name
    return path.read_bytes() if path.is_file() and not path.is_symlink() and path.stat().st_size else None


def take(data: bytes, at: str | float) -> Frame:
    """The frame of a video that `at` names: `last`, `first`, or a time in seconds from its start.

    Raises:
        NoFrame: The file is not a video ffmpeg reads, is black throughout what was measured, is
            shorter than the time asked, declares more than `thumbs.MAX_PIXELS`, or took longer than
            `FRAME_SECONDS` to read.
        Unavailable: This machine has no ffmpeg, or no account to run it as.
    """
    try:
        unprivileged()
    except NoPicture as reason:
        raise Unavailable(str(reason)) from None
    ffmpeg()
    with holding(data) as folder:
        try:
            played = length(folder)
            if isinstance(at, str):
                start = max(played - SCAN_SECONDS, 0.0) if at == "last" else 0.0
                ran = run(folder, measure_command(start, at), FRAME_SECONDS)
                stats = folder / LEVELS
                frames = measured(stats.read_text(errors="replace")) if stats.is_file() and not stats.is_symlink() else []
                if not frames:
                    said = ran.stderr.strip()[-300:] or "it has no frames"
                    raise NoFrame(f"It could not be read as a video: {said}")
                times = [start + seconds for seconds, _ in frames]
                try:
                    seconds, reason = chosen(times, [level for _, level in frames], at)
                except NoFrame:
                    scanned = "throughout" if start == 0 and (played == 0 or played <= SCAN_SECONDS) else (
                        f"over the {SCAN_SECONDS} s at its {'end' if at == 'last' else 'opening'}")
                    raise NoFrame(
                        f"It is black {scanned}: every frame is darker than a picture, so no frame of it is kept. "
                        "Give at a time in seconds to take the frame there as it is."
                    ) from None
                seek = seconds - (statistics.median(b - a for a, b in zip(times, times[1:])) / 2 if len(times) > 1 else 0.0)
            else:
                if played and at >= played:
                    raise NoFrame(f"It plays for {played:.2f} s, so it has no frame at {at:g} s.")
                seconds, reason, seek = float(at), f"the frame at {at:g} s, as it is", float(at)
            ran = run(folder, take_command(seek), FRAME_SECONDS)
        except NoPicture as reason_given:
            raise NoFrame(f"Reading it failed: {reason_given}.") from None
        picture, look = written(folder, FRAME), written(folder, LOOK)
        if ran.returncode != 0 or picture is None or look is None:
            said = ran.stderr.strip()[-300:] or f"it has no frame at {seconds:g} s"
            raise NoFrame(f"No frame could be taken of it: {said}")
        if len(look) > LOOK_BYTES:
            raise NoFrame("Its frame came out too large to hand over.")
        return Frame(seconds=round(seconds, 3), length=round(played, 3), why=reason, picture=picture, look=look)
