# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Edit several clips into one by an editor's notes, with a quick glimpse of each change and the full render on a yes.

    cutroom edit                              lists the edits there are
    cutroom edit NAME [show]                  the edit as a table
    cutroom edit NAME add FILE... [--in S] [--out S] [--at N] [--note TEXT]
    cutroom edit NAME trim|extend N [--head S] [--tail S]
    cutroom edit NAME roll N S | slip N S | split N AT | move N TO | remove WHICH
    cutroom edit NAME replace N FILE [--in S] [--out S]
    cutroom edit NAME set WHICH [--speed X] [--reverse|--forward] [--flip h|v|hv|none]
        [--fit|--fill] [--zoom Z] [--x X] [--y Y] [--brightness B] [--contrast C]
        [--saturation S] [--warmth W] [--volume V] [--hold-head S] [--hold-tail S]
        [--dissolve S] [--text TEXT] [--text-at top|center|bottom] [--note TEXT]
    cutroom edit NAME sound FILE --as music|voice|sfx [--clip N] [--offset S] [--from S]
        [--volume V] [--fade-in S] [--fade-out S]
    cutroom edit NAME sound LETTER [--remove] [the same options]
    cutroom edit NAME fade [--in S] [--out S] | size WxH | undo
    cutroom edit NAME glimpse [--clips A-B] | sheet | still N [--at S] [--last] | render

A director gives notes ("one more second on that", "flip it", "swap these");
the editor turns each into one command here. The edit is a small file,
`edits/NAME/edit.json`: its clips in order, each a stretch of a source with
its treatments, the sounds laid over them, the size, the rate, and the fades.
A source is a video, a still picture (whatever FFmpeg reads with a
still-image reader, `_probe`), or `black`; the rate is that of the first
video the edit takes (`take_rate`), a standard one where that video's varies
(`steady_rate`).
A command that changes it keeps the state before in `edits/NAME/history/`, so
`undo` walks back one change at a time, and prints one sentence saying what
changed and where the clip now sits, then the table. Clip numbers are
positions as the table prints them; times are seconds as seen on screen
unless an option says source seconds. A note the edit cannot take is
refused: one sentence on stderr that says what there is and the ways out,
status 1, and nothing changed. One command works on an edit at a time
(`held`): a second waits up to a minute for the first, so notes sent together
all land and no render has its pieces swept from under it, and is refused
after that, as one sent behind a long render is; `show` only reads, and
answers at once.

Rendering is in pieces, so a note re-renders only what it touched. A piece is
one clip, or the dissolve between two, cut to an exact number of frames and
written as Matroska with H.264 picture and 16-bit PCM sound of exactly that
many frames' length. Its file name is a hash of everything that makes it (the
tier, the size and rate, the source with its size and modification time,
every treatment, the frames it covers, the edit's fade where the clip is
first or last, in the glimpse the clip's number its label shows, and
`PIECES`, a number that moves when the way a piece is made does), so a piece
that is still right is found and kept, and one that is not is made anew. A
piece is written under a temporary name and renamed when FFmpeg ends well, so
a stopped render leaves nothing that looks finished. The edit's fades are
drawn into its first and last clips, so each is held to the time that clip
plays alone (`fades`).

Every piece has one form whatever its source is: 8-bit 4:2:0 in Rec. 709 at
limited range, and tagged so (`framing`, `TAGGED`). The join copies the
picture, so pieces that kept their sources' forms would make a file whose
color tags change from clip to clip: a player reads the first clip's tags for
all of it, and FFmpeg 8 sets a filter graph up again at each change. Every
conversion names its matrix, because FFmpeg's own choice differs between its
versions (`graded`).

The pieces are joined by the concat demuxer with the picture copied: H.264
encoded once is never encoded again, so a join costs no quality and no time.
The sound stays PCM until the last step, because AAC pieces joined by copy
carry each piece's priming and padding into the join, which drifts the sound
against the picture and clicks at every cut; PCM joins sample-exact. The
last step mixes the joined sound with the laid sounds (music pushed down
while a voice speaks), fades it with the edit, brings it to -14 LUFS with one
gain measured in a sound-only pass, and encodes it to AAC once.

There are two tiers of the same pieces: the glimpse, at 640 on the long side
with the clip's number and its second in a corner, encoded as every glimpse
here is (`common.GLIMPSE_ENCODER`) and written beside the full render
(`common.glimpse_of`), and the full render at the edit's size at the quality
`join` uses. The glimpse also times the full render by making two seconds of
one of its pieces (`timed`), so the director knows how long a yes takes
before saying it. A text filter is given its font as a file
(`common.font_file`): by name, a 5 s glimpse piece took 1.3 s to make, and
by file 0.4 s.
"""

from __future__ import annotations

import argparse
import copy
import fcntl
import hashlib
import json
import math
import os
import re
import signal
import sys
import tempfile
import time
from collections.abc import Callable, Iterator
from concurrent.futures import ThreadPoolExecutor
from contextlib import contextmanager
from fractions import Fraction
from functools import lru_cache
from pathlib import Path
from typing import Any, NamedTuple

from check import integrated_lufs, leveled
from common import (
    GLIMPSE_ENCODER,
    MUSIC_GAIN,
    ffprobe,
    first_video,
    font_file,
    glimpse_of,
    load_json,
    run,
    save_json,
    tool,
)
from sheet import check_frames

EDITS = Path("edits")
PIECES = 3
STANDARD_RATES = (24, 25, 30, 50, 60)
RATE = 48000
FONT = "Inter SemiBold"
REVERSE_BYTES = 1.5e9
LEVELS = {"music": MUSIC_GAIN, "voice": 1.0, "sfx": 1.0}
HELD = 60.0
CLIP = {
    "speed": 1.0,
    "reverse": False,
    "flip": "",
    "frame": "fit",
    "zoom": 1.0,
    "x": 0.5,
    "y": 0.5,
    "brightness": 0.0,
    "contrast": 1.0,
    "saturation": 1.0,
    "warmth": 0.0,
    "volume": 1.0,
    "hold": [0.0, 0.0],
    "dissolve": 0.0,
    "text": "",
    "text_at": "bottom",
    "note": "",
}
COLOR = ("brightness", "contrast", "saturation", "warmth")
TREATMENTS = (
    "flip",
    "speed",
    "reverse",
    "frame",
    "zoom",
    "x",
    "y",
    *COLOR,
    "volume",
    "hold",
    "dissolve",
    "text",
)
PICTURE_KEYS = ("flip", "speed", "reverse", "frame", "zoom", "x", "y", *COLOR, "hold")
FLIPS = {"": [], "h": ["hflip"], "v": ["vflip"], "hv": ["hflip", "vflip"]}
LIMITS = {
    "speed": (0.25, 4),
    "zoom": (1, 4),
    "x": (0, 1),
    "y": (0, 1),
    "brightness": (-0.5, 0.5),
    "contrast": (0.5, 2),
    "saturation": (0, 3),
    "warmth": (-1, 1),
    "volume": (0, 4),
}
NEUTRAL_KELVIN = 6500
WARMTH_KELVIN = 3000
REC709 = "out_color_matrix=bt709:out_range=tv"
TAGGED = "setparams=range=tv:colorspace=bt709:color_primaries=bt709:color_trc=bt709"
FULL_ENCODER = [
    "-c:v",
    "libx264",
    "-preset",
    "fast",
    "-crf",
    "14",
    "-pix_fmt",
    "yuv420p",
]
DUCK = "sidechaincompress=threshold=0.015:ratio=5:attack=40:release=450"

Edit = dict[str, Any]
Part = tuple[int, int, int]


class Refusal(Exception):
    """A note the edit cannot take, said in one sentence; the edit stays as it was."""


class Source(NamedTuple):
    """What a clip's source is: `video`, `picture`, or `black`, its length, whether it has sound, its size, its rate, and the color matrix it is read by.

    `matrix` is `auto` where FFmpeg knows the matrix itself: a file that
    names its own, and a picture. A video that names none is read as its
    players read it, by Rec. 709 where it is larger than standard definition
    (1280 wide or more, or taller than 576), and by FFmpeg's own choice,
    Rec. 601, below that.
    """

    kind: str
    length: float
    sound: bool
    size: tuple[int, int]
    rate: str
    matrix: str = "auto"


class Timeline(NamedTuple):
    """Where each clip starts, how many frames it has, and how many it shares with the clip before, in frames."""

    starts: list[int]
    counts: list[int]
    mixes: list[int]
    total: int


class Tier(NamedTuple):
    """A render's size and encoding: `glimpse` or `full`."""

    name: str
    width: int
    height: int
    encoder: list[str]
    bitrate: str


def num(value: float) -> str:
    """A number as a sentence says it: at most two decimals, no trailing zeros."""
    return f"{value:.2f}".rstrip("0").rstrip(".")


def floor2(value: float) -> float:
    """A limit rounded down to hundredths, so saying it never promises more than there is."""
    return math.floor(value * 100 + 1e-6) / 100


def clock(seconds: float) -> str:
    """A time in the edit as `m:ss.s`."""
    tenths = round(seconds * 10)
    return f"{tenths // 600}:{tenths % 600 / 10:04.1f}"


def slug(name: str) -> str:
    """An edit's name as its folder is named, `[a-z0-9-]`."""
    found = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")
    if not found:
        raise Refusal(f"{name!r} has no letters or digits to name an edit by.")
    if found.endswith("-glimpse"):
        raise Refusal(
            f"{found} is the name the glimpse of {found[:-8] or 'an edit'} is written under; name the edit otherwise."
        )
    return found


def rate_text(rate: str) -> str:
    """A frame rate as the edit keeps it: an integer where it is one within 0.01, else the fraction."""
    try:
        value = Fraction(rate)
    except (ValueError, ZeroDivisionError):
        return "30"
    if value <= 0:
        return "30"
    if abs(value - round(value)) < Fraction(1, 100):
        return str(round(value))
    return f"{value.numerator}/{value.denominator}"


def steady_rate(picture: dict[str, Any]) -> str:
    """The frame rate an edit takes from a video: the one it names, or a standard one where its rate varies.

    A video whose rate varies names the rate all its frame times fit
    (`r_frame_rate`), far above what it holds, and an edit at that rate
    would render several frames for each one shot. Its average says what it
    holds, so where the named rate is over a tenth above the average, the
    edit takes the standard rate at or just above the average.
    """
    named = picture.get("r_frame_rate", "30")
    try:
        real = Fraction(named)
        mean = Fraction(picture.get("avg_frame_rate", named))
    except (ValueError, ZeroDivisionError):
        return named
    if mean <= 0 or real <= mean * Fraction(11, 10):
        return named
    above = (rate for rate in STANDARD_RATES if rate >= mean * Fraction(99, 100))
    return str(next(above, round(mean)))


def turned(path: str) -> bool:
    """Whether a video's display matrix turns it a quarter, so it plays as tall as it is stored wide.

    The file is named by its whole path: `ffprobe` reads a name that starts
    with a dash as an option.
    """
    done = run(
        [
            tool("ffprobe"),
            "-v",
            "error",
            "-select_streams",
            "v:0",
            "-show_entries",
            "stream_side_data=rotation:stream_tags=rotate",
            "-of",
            "json",
            str(Path(path).resolve()),
        ],
        capture=True,
    )
    found = re.findall(r'"(?:rotation|rotate)":\s*"?(-?\d+)', done.stdout)
    return any(abs(int(angle)) % 180 == 90 for angle in found)


def source(path: str) -> Source | None:
    """What a source is, or nothing where its file is missing; `black` is a source of its own."""
    if path == "black":
        return Source("black", math.inf, False, (1920, 1080), "30")
    file = Path(path)
    if not file.is_file():
        return None
    stat = file.stat()
    return _probe(path, str(file.resolve()), stat.st_mtime_ns, stat.st_size)


@lru_cache(maxsize=None)
def _probe(path: str, resolved: str, mtime: int, size: int) -> Source:
    """What `ffprobe` says of a file, once for each version of it; the resolved path, time, and size are the key.

    A picture is a file FFmpeg reads with one of its still-image readers
    (`image2`, or a name ending in `_pipe`), whatever its name ends in. The
    cover a sound file carries is no picture to cut (`common.first_video`).
    """
    info = ffprobe(resolved)
    streams = info.get("streams", [])
    picture = first_video(info)
    if picture is None:
        raise Refusal(f"{path} has no picture; lay it as a sound instead.")
    width, height = int(picture.get("width", 0)), int(picture.get("height", 0))
    form = info.get("format", {}).get("format_name", "")
    if form == "image2" or form.endswith("_pipe"):
        return Source("picture", math.inf, False, (width, height), "30")
    sound = any(s.get("codec_type") == "audio" for s in streams)
    length = float(info.get("format", {}).get("duration") or 0)
    if length <= 0:
        raise Refusal(
            f"{path} does not say how long it is, so it cannot be cut; copy it into an .mp4 first "
            f"(ffmpeg -i {path} -c copy NAME.mp4)."
        )
    named = picture.get("color_space", "unknown") != "unknown"
    matrix = "bt709" if not named and (width >= 1280 or height > 576) else "auto"
    return Source("video", length, sound, (width, height), steady_rate(picture), matrix)


def probe_sources(edit: Edit) -> None:
    """Probe the edit's sources and sounds side by side, so a verb waits for the slowest `ffprobe` and not for each in turn.

    A probe that refuses its file is left to whoever asks for that file
    next, since nothing is kept of a probe that did not end well.
    """

    def probed(probe: Callable[[str], object], path: str) -> None:
        """Run one probe, leaving what it refuses to whoever asks next."""
        try:
            probe(path)
        except Refusal:
            pass

    with ThreadPoolExecutor() as pool:
        for path in {clip["source"] for clip in edit["clips"]}:
            pool.submit(probed, source, path)
        for path in {sound["source"] for sound in edit["sounds"]}:
            pool.submit(probed, sound_length, path)


def sound_length(path: str) -> float:
    """A sound file's length in seconds; a missing file, or one with no sound, is refused."""
    file = Path(path)
    if not file.is_file():
        raise Refusal(f"{path} is not here; give its path from the project folder.")
    stat = file.stat()
    return _sound(path, str(file.resolve()), stat.st_mtime_ns, stat.st_size)


@lru_cache(maxsize=None)
def _sound(path: str, resolved: str, mtime: int, size: int) -> float:
    """What `ffprobe` says of a sound file's length, once for each version of it, as `_probe` keeps a source."""
    info = ffprobe(resolved)
    if not any(s.get("codec_type") == "audio" for s in info.get("streams", [])):
        raise Refusal(f"{path} has no sound to lay.")
    return float(info.get("format", {}).get("duration") or 0)


def known(edit: Edit, index: int) -> Source:
    """A clip's source, refusing where its file is missing."""
    path = edit["clips"][index]["source"]
    found = source(path)
    if found is None:
        n = index + 1
        raise Refusal(
            f"Clip {n}'s source, {path}, is missing; put it back, replace it (replace {n} FILE), or take it out (remove {n})."
        )
    return found


def outruns(clip: dict[str, Any], info: Source) -> bool:
    """Whether a clip runs past the end of its source, as one does whose file was replaced by a shorter one."""
    return info.kind == "video" and clip["out"] > info.length + 0.01


def usable(edit: Edit, index: int) -> Source:
    """A clip's source for a render, refusing where its file is missing or has become shorter than the clip.

    A clip that ran past its source would render its last frame frozen for
    the rest, in silence, with nothing said.
    """
    info = known(edit, index)
    clip, n = edit["clips"][index], index + 1
    if outruns(clip, info):
        raise Refusal(
            f"Clip {n}'s source, {clip['source']}, is now {num(info.length)} s long, and the clip runs to "
            f"{num(clip['out'])} s of it; cut it in again (replace {n} {clip['source']}) or take it out (remove {n})."
        )
    return info


def rate_of(edit: Edit) -> Fraction:
    """The edit's frame rate as an exact fraction."""
    return Fraction(edit["fps"])


def moving(clip: dict[str, Any]) -> float:
    """The screen seconds a clip's picture moves, between its holds."""
    return (clip["out"] - clip["in"]) / clip["speed"]


def screen(clip: dict[str, Any]) -> float:
    """A clip's screen length: its holds and its moving part."""
    return clip["hold"][0] + moving(clip) + clip["hold"][1]


def frames(clip: dict[str, Any], rate: Fraction) -> tuple[int, int, int]:
    """A clip's frames: its head hold, its moving part (one at least), and its tail hold."""
    head, tail = clip["hold"]
    return (
        round(head * rate),
        max(1, round(moving(clip) * rate)),
        round(tail * rate),
    )


def timeline(edit: Edit) -> Timeline:
    """Where every clip sits, in frames.

    A dissolve is held to half of either clip it joins, and the first clip has
    none, whatever the edit says, so a clip trimmed under its dissolve still
    renders: `set --dissolve` refuses past that, and a later trim shortens the
    dissolve with the clip.
    """
    rate = rate_of(edit)
    starts, counts, mixes, at = [], [], [], 0
    for index, clip in enumerate(edit["clips"]):
        count = sum(frames(clip, rate))
        mix = 0
        if index:
            mix = min(round(clip["dissolve"] * rate), counts[-1] // 2, count // 2)
        at -= mix
        starts.append(at)
        counts.append(count)
        mixes.append(mix)
        at += count
    return Timeline(starts, counts, mixes, at)


def fades(edit: Edit) -> tuple[float, float]:
    """The edit's fades in and out as they render: each at most as long as its clip, the first or the last, plays alone.

    A fade is drawn into that clip's picture, so one that ran into the
    dissolve beside it, or past the clip, would leave the next clip's
    picture at full light while the sound went on fading.
    """
    if not edit["clips"]:
        return 0.0, 0.0
    line, rate = timeline(edit), rate_of(edit)
    fade_in, fade_out = edit["fade"]
    head = line.counts[0] - (line.mixes[1] if len(line.mixes) > 1 else 0)
    tail = line.counts[-1] - line.mixes[-1]
    return (
        min(float(fade_in), float(head / rate)),
        min(float(fade_out), float(tail / rate)),
    )


def span(edit: Edit, index: int) -> str:
    """Where a clip sits in the edit, `0:07.2 to 0:11.2`."""
    line, rate = timeline(edit), rate_of(edit)
    start = line.starts[index]
    return f"{clock(start / rate)} to {clock((start + line.counts[index]) / rate)}"


def length(edit: Edit) -> str:
    """The edit's length as a clock."""
    return clock(timeline(edit).total / rate_of(edit))


def said(edit: Edit, index: int, what: str) -> str:
    """The sentence a change to one clip prints: the clip, its source, what changed, its place, and the edit's length."""
    clip = edit["clips"][index]
    return f"Clip {index + 1} ({clip['source']}) {what}, now {span(edit, index)}; the edit is {length(edit)}."


def handles(clip: dict[str, Any], info: Source) -> tuple[float | None, float | None]:
    """A clip's head and tail handles in screen seconds; a picture and black have any amount (None)."""
    if info.kind != "video":
        return None, None
    head = max(0.0, clip["in"] / clip["speed"])
    tail = max(0.0, (info.length - clip["out"]) / clip["speed"])
    return (tail, head) if clip["reverse"] else (head, tail)


def pick(edit: Edit, number: int) -> int:
    """A clip number as an index, refusing a number the edit does not have."""
    count = len(edit["clips"])
    if not 1 <= number <= count:
        raise Refusal(f"There is no clip {number}; the edit has {count}.")
    return number - 1


def which(edit: Edit, text: str) -> list[int]:
    """The indexes a `WHICH` names: a number, a range `2-5`, or `all`."""
    if text == "all":
        if not edit["clips"]:
            raise Refusal("The edit has no clips yet.")
        return list(range(len(edit["clips"])))
    found = re.fullmatch(r"(\d+)(?:-(\d+))?", text)
    if not found:
        raise Refusal(f"{text!r} is not a clip number, a range such as 2-5, or all.")
    first = int(found.group(1))
    last = int(found.group(2) or first)
    if last < first:
        raise Refusal(f"The range {text} runs backward; write it {last}-{first}.")
    return [pick(edit, n) for n in range(first, last + 1)]


def numbers(indexes: list[int]) -> str:
    """Clip numbers as a sentence names them: `Clip 3`, `Clips 2 and 3`, or `Clips 2, 3, and 5`."""
    names = [str(i + 1) for i in indexes]
    if len(names) == 1:
        return f"Clip {names[0]}"
    if len(names) == 2:
        return f"Clips {names[0]} and {names[1]}"
    return f"Clips {', '.join(names[:-1])}, and {names[-1]}"


def describe(
    clip: dict[str, Any], first: bool, keys: tuple[str, ...] = ()
) -> list[str]:
    """A clip's treatments that are not the default, in the table's words; `keys` limits them to those."""
    out = []
    for key in keys or TREATMENTS:
        value = clip[key]
        if value == CLIP[key] or (key == "dissolve" and first):
            continue
        if key == "flip":
            out.append("flipped" if value == "h" else f"flipped {value}")
        elif key == "speed":
            out.append(f"{num(value)}x")
        elif key == "reverse":
            out.append("reversed")
        elif key == "hold":
            out += [
                f"hold {side} {num(held)}"
                for side, held in zip(("head", "tail"), value)
                if held
            ]
        elif key == "text":
            where = "" if clip["text_at"] == "bottom" else f" at {clip['text_at']}"
            out.append(f'text "{value}"{where}')
        elif key == "frame":
            out.append(value)
        else:
            out.append(f"{key} {num(value)}")
    return out


def sound_start(edit: Edit, sound: dict[str, Any], line: Timeline) -> float:
    """When a laid sound starts in the edit, in seconds."""
    start = sound["offset"]
    if sound["clip"] is not None:
        ids = [clip["id"] for clip in edit["clips"]]
        start += line.starts[ids.index(sound["clip"])] / rate_of(edit)
    return float(start)


def sounding(edit: Edit, sound: dict[str, Any], line: Timeline) -> tuple[float, float]:
    """When a laid sound starts in the edit, before its start where its offset puts it there, and how long it runs from then to its own end or the edit's."""
    start = sound_start(edit, sound, line)
    end = float(line.total / rate_of(edit))
    own = sound_length(sound["source"]) - sound["from"]
    return start, max(0.0, min(own, end - start))


def audible(edit: Edit, sound: dict[str, Any], line: Timeline) -> tuple[float, float]:
    """When a laid sound is first heard in the edit and for how long: `sounding`, less what falls before the edit's start."""
    start, lasting = sounding(edit, sound, line)
    return max(0.0, start), max(0.0, lasting + min(0.0, start))


def table(edit: Edit, name: str) -> str:
    """The edit as `show` prints it: a line for the edit, a row for each clip, and a row for each laid sound.

    A clip whose file is gone is `missing`, and one whose file no longer
    reads as a source is `unreadable`: the table is how the state of an
    edit is seen, so it shows such a clip and refuses nothing.
    """
    line, rate = timeline(edit), rate_of(edit)
    clips = edit["clips"]
    width, height = edit["size"]
    plural = "clip" if len(clips) == 1 else "clips"
    head = f"{name}: {len(clips)} {plural}, {length(edit)}, {width}x{height} at {edit['fps']} fps"
    fade_in, fade_out = fades(edit)
    if fade_in or fade_out:
        head += f", fades in {num(fade_in)} s and out {num(fade_out)} s"
    out = [head]
    wide = max([29] + [len(clip["source"]) + 2 for clip in clips])
    out.append(
        f"{'#':>2}  {'at':<8}{'length':<8}{'head':<6}{'tail':<6}{'source':<{wide}}{'in':<7}{'out':<7}what"
    )
    for index, clip in enumerate(clips):
        try:
            info, state = source(clip["source"]), "missing"
        except Refusal:
            info, state = None, "unreadable"
        if info is None:
            head = tail = "?"
        else:
            head, tail = (
                "any" if h is None else f"{h:.1f}" for h in handles(clip, info)
            )
        video = info is not None and info.kind == "video"
        cut_in, cut_out = (
            (f"{clip['in']:.1f}", f"{clip['out']:.1f}") if video else ("-", "-")
        )
        what = [state] if info is None else []
        if info is not None and outruns(clip, info):
            what.append(f"source now {num(info.length)} s")
        if clip["note"]:
            what.append(clip["note"])
        mix = line.mixes[index]
        shown = clip
        if mix < round(clip["dissolve"] * rate):
            shown = {**clip, "dissolve": floor2(float(mix / rate))}
        what += describe(shown, index == 0)
        at = clock(line.starts[index] / rate)
        seconds = f"{line.counts[index] / rate:.1f}"
        out.append(
            (
                f"{index + 1:>2}  {at:<8}{seconds:<8}{head:<6}{tail:<6}{clip['source']:<{wide}}{cut_in:<7}{cut_out:<7}"
                + ", ".join(what)
            ).rstrip()
        )
    for index, sound in enumerate(edit["sounds"]):
        letter = chr(ord("A") + index)
        try:
            start, heard = audible(edit, sound, line)
            at, seconds, missing = clock(start), f"{heard:.1f}", ""
        except Refusal:
            at = clock(max(0.0, sound_start(edit, sound, line)))
            seconds, missing = "?", ", missing"
        row = f"{letter:>2}  {at:<8}{seconds:<8}{sound['as']} {sound['source']} at {num(sound['volume'])}, from {sound['from']:.1f}"
        if sound["clip"] is not None:
            ids = [clip["id"] for clip in clips]
            row += f", on clip {ids.index(sound['clip']) + 1}"
        fade_in, fade_out = sound["fade"]
        if fade_in or fade_out:
            row += f", fades {num(fade_in)}/{num(fade_out)}"
        out.append(row + missing)
    return "\n".join(out)


def new_clip(path: str, start: float | None, end: float | None) -> dict[str, Any]:
    """A clip of a source at the defaults, from `start` to `end` source seconds where given, refusing what the source cannot give."""
    info = source(path)
    if info is None:
        raise Refusal(f"{path} is not here; give its path from the project folder.")
    cut_in = start or 0.0
    whole = {"video": info.length, "picture": cut_in + 3.0, "black": cut_in + 1.0}
    cut_out = end if end is not None else whole[info.kind]
    if info.kind == "video" and cut_in >= info.length:
        raise Refusal(
            f"{path} is {num(info.length)} s long, so it cannot start at {num(cut_in)} s."
        )
    if cut_in < 0 or cut_out <= cut_in:
        raise Refusal(
            f"{path} cannot run from {num(cut_in)} to {num(cut_out)} s; --in has to come before --out."
        )
    if info.kind == "video" and cut_out > info.length + 0.01:
        raise Refusal(
            f"{path} is {num(info.length)} s long, so it cannot run to {num(cut_out)} s."
        )
    return {
        "id": "",
        "source": path,
        "in": cut_in,
        "out": min(cut_out, info.length),
        **copy.deepcopy(CLIP),
    }


def fresh_id(edit: Edit) -> str:
    """A clip id the edit has not given before."""
    edit["next"] += 1
    return f"c{edit['next']}"


def start_edit(path: str) -> Edit:
    """A new, empty edit at the size of the clip it starts with, and at 30 frames a second until it holds a video (`take_rate`)."""
    info = source(path)
    if info is None:
        raise Refusal(f"{path} is not here; give its path from the project folder.")
    width, height = info.size
    if info.kind == "video" and turned(path):
        width, height = height, width
    size = [max(2, width // 2 * 2), max(2, height // 2 * 2)]
    return {
        "size": size,
        "fps": "30",
        "next": 0,
        "fade": [0, 0],
        "clips": [],
        "sounds": [],
    }


def take_rate(edit: Edit, path: str) -> None:
    """Give an edit that holds no video the frame rate of the video at `path`, as it comes in.

    An edit opened on a title card or a beat of black would otherwise stay
    at 30 frames a second, and footage shot at 24 would repeat frames to
    fill it. Every length in an edit is kept in seconds, so the clips it
    holds already keep theirs. A clip whose file is gone or unreadable may
    have been a video, so the edit keeps its rate beside one.
    """
    info = source(path)
    if info is None or info.kind != "video":
        return
    for clip in edit["clips"]:
        try:
            held = source(clip["source"])
        except Refusal:
            return
        if held is None or held.kind == "video":
            return
    edit["fps"] = rate_text(info.rate)


def add(edit: Edit, a: argparse.Namespace) -> str:
    """Append clips, or insert them before clip `--at`."""
    if len(a.files) > 1 and (a.cut_in is not None or a.cut_out is not None):
        raise Refusal("--in and --out go with one file at a time.")
    at = len(edit["clips"]) if a.at is None else a.at - 1
    if not 0 <= at <= len(edit["clips"]):
        raise Refusal(
            f"There is no clip {a.at} to add before; the edit has {len(edit['clips'])}."
        )
    for offset, path in enumerate(a.files):
        clip = new_clip(path, a.cut_in, a.cut_out)
        clip.update(id=fresh_id(edit), note=a.note or "")
        take_rate(edit, path)
        edit["clips"].insert(at + offset, clip)
    added = list(range(at, at + len(a.files)))
    if len(added) == 1:
        return said(edit, at, "is in")
    return (
        f"{numbers(added)} ({', '.join(a.files)}) are in; the edit is {length(edit)}."
    )


def lengthen(edit: Edit, index: int, side: str, seconds: float) -> None:
    """Give a clip `seconds` more screen time at one end from its handle, refusing past the handle."""
    clip = edit["clips"][index]
    info = known(edit, index)
    head, tail = handles(clip, info)
    room = head if side == "head" else tail
    if room is not None and seconds > room + 1e-6:
        raise Refusal(short_of(edit, index, side, seconds, room))
    grow = seconds * clip["speed"]
    if info.kind != "video":
        clip["out"] += grow
    elif (side == "head") != clip["reverse"]:
        clip["in"] = max(0.0, clip["in"] - grow)
    else:
        clip["out"] = min(info.length, clip["out"] + grow)


def short_of(edit: Edit, index: int, side: str, asked: float, room: float) -> str:
    """The refusal of an extension past a handle: what was asked, what there is, and the ways out."""
    clip, n = edit["clips"][index], index + 1
    end = 0 if side == "head" else 1
    still = "first" if side == "head" else "last"
    hold = num(clip["hold"][end] + asked - floor2(room))
    slow = floor2((clip["out"] - clip["in"]) / (moving(clip) + asked))
    ways = []
    if floor2(room) > 0:
        ways.append(f"Take the {num(floor2(room))}")
        ways.append(
            f"freeze its {still} frame for the rest (set {n} --hold-{side} {hold})"
        )
        said_room = f"has {num(floor2(room))} s of {side} handle"
    else:
        ways.append(f"Freeze its {still} frame (set {n} --hold-{side} {hold})")
        said_room = f"has no {side} handle"
    if slow >= 0.25:
        ways.append(f"slow it down (set {n} --speed {num(slow)})")
    joined = " or ".join(ways)
    if len(ways) > 2:
        joined = f"{', '.join(ways[:-1])}, or {ways[-1]}"
    return f"Clip {n} {said_room}, not {num(asked)} s. {joined}."


def shorten(edit: Edit, index: int, side: str, seconds: float) -> None:
    """Take `seconds` of screen time off one end of a clip, its hold first, refusing where less than a frame would move."""
    clip, rate = edit["clips"][index], rate_of(edit)
    end = 0 if side == "head" else 1
    held = min(clip["hold"][end], seconds)
    rest = seconds - held
    if moving(clip) - rest < 1 / rate - 1e-9:
        raise Refusal(
            f"Clip {index + 1} is {num(screen(clip))} s, so {num(seconds)} s off its {side} leaves less than a frame; "
            f"take it out instead (remove {index + 1})."
        )
    clip["hold"][end] -= held
    if (side == "head") != clip["reverse"]:
        clip["in"] += rest * clip["speed"]
    else:
        clip["out"] -= rest * clip["speed"]


def sides(a: argparse.Namespace) -> None:
    """Refuse a trim or an extension that names neither end."""
    if a.head is None and a.tail is None:
        raise Refusal(f"Say which end of clip {a.n}: --head S, --tail S, or both.")


def trim(edit: Edit, a: argparse.Namespace) -> str:
    """Take screen seconds off a clip's head or tail."""
    index = pick(edit, a.n)
    sides(a)
    for side in ("head", "tail"):
        seconds = getattr(a, side)
        if seconds is not None:
            if seconds < 0:
                raise Refusal(
                    f"Trim takes time off; to add, extend {a.n} --{side} {num(-seconds)}."
                )
            shorten(edit, index, side, seconds)
    return said(edit, index, f"is {num(screen(edit['clips'][index]))} s")


def extend(edit: Edit, a: argparse.Namespace) -> str:
    """Add screen seconds to a clip's head or tail from its handles."""
    index = pick(edit, a.n)
    sides(a)
    for side in ("head", "tail"):
        seconds = getattr(a, side)
        if seconds is not None:
            if seconds < 0:
                raise Refusal(
                    f"Extend adds time; to take some off, trim {a.n} --{side} {num(-seconds)}."
                )
            lengthen(edit, index, side, seconds)
    return said(edit, index, f"is {num(screen(edit['clips'][index]))} s")


def at_most(limit: float, way: str) -> str:
    """How far a cut can move one way, `can move at most 0.4 s later` or `cannot move later`."""
    if floor2(limit) <= 0:
        return f"cannot move {way}"
    return f"can move at most {num(floor2(limit))} s {way}"


def roll(edit: Edit, a: argparse.Namespace) -> str:
    """Move the cut after a clip later (or earlier when negative), keeping the edit's length."""
    index = pick(edit, a.n)
    if index == len(edit["clips"]) - 1:
        raise Refusal(f"Clip {a.n} is the last; there is no cut after it to roll.")
    later = a.seconds > 0
    grow, shrink = (index, index + 1) if later else (index + 1, index)
    grow_side, shrink_side = ("tail", "head") if later else ("head", "tail")
    seconds = abs(a.seconds)
    room = handles(edit["clips"][grow], known(edit, grow))[
        0 if grow_side == "head" else 1
    ]
    lost = edit["clips"][shrink]
    left = (
        moving(lost)
        + lost["hold"][0 if shrink_side == "head" else 1]
        - 1 / float(rate_of(edit))
    )
    way = "later" if later else "earlier"
    if room is not None and seconds > room + 1e-6 and room <= left:
        raise Refusal(
            f"The cut after clip {a.n} {at_most(room, way)}: clip {grow + 1} has no more {grow_side} handle."
        )
    if seconds > left + 1e-6:
        raise Refusal(
            f"The cut after clip {a.n} {at_most(left, way)}: clip {shrink + 1} would be gone."
        )
    lengthen(edit, grow, grow_side, seconds)
    shorten(edit, shrink, shrink_side, seconds)
    at = clock(timeline(edit).starts[index + 1] / rate_of(edit))
    clips = edit["clips"]
    return (
        f"The cut between clip {a.n} ({clips[index]['source']}) and clip {a.n + 1} ({clips[index + 1]['source']}) "
        f"is {num(seconds)} s {way}, now at {at}; the edit is {length(edit)}."
    )


def slip(edit: Edit, a: argparse.Namespace) -> str:
    """Show a part of the take some source seconds later (or earlier), keeping the clip's place and length."""
    index = pick(edit, a.n)
    clip, info = edit["clips"][index], known(edit, index)
    if info.kind != "video":
        raise Refusal(
            f"Clip {a.n} is {'black' if info.kind == 'black' else 'a picture'}, which has no take to slip."
        )
    later = a.seconds > 0
    room = info.length - clip["out"] if later else clip["in"]
    asked = abs(a.seconds)
    if asked > room + 1e-6:
        end = "tail" if later != clip["reverse"] else "head"
        cut = num((asked - floor2(room)) / clip["speed"])
        where = "after its out" if later else "before its in"
        shorten_ = f"shorten it first (trim {a.n} --{end} {cut})"
        if floor2(room) <= 0:
            raise Refusal(
                f"Clip {a.n} has no take {where}, not {num(asked)} s. {shorten_.capitalize()}."
            )
        raise Refusal(
            f"Clip {a.n} has {num(floor2(room))} s of take {where}, not {num(asked)} s. "
            f"Slip it {num(floor2(room))} s at most, or {shorten_}."
        )
    clip["in"] = max(0.0, clip["in"] + a.seconds)
    clip["out"] = min(info.length, clip["out"] + a.seconds)
    way = "later" if later else "earlier"
    return said(
        edit,
        index,
        f"shows the take {num(asked)} s {way}, {num(clip['in'])} to {num(clip['out'])}",
    )


def split(edit: Edit, a: argparse.Namespace) -> str:
    """Cut a clip in two at a point of its moving part.

    The second part takes a new id, the tail hold, and the sounds laid on
    the clip that start in it, so a line stays over the picture it was laid
    on when the parts are moved apart.
    """
    index = pick(edit, a.n)
    clip, rate = edit["clips"][index], rate_of(edit)
    head, count, _ = frames(clip, rate)
    at = round(a.at * rate) - head
    if not 0 < at < count:
        raise Refusal(
            f"Clip {a.n} moves from {num(head / rate)} to {num((head + count) / rate)} s into it; "
            f"split it there, not at {num(a.at)} s."
        )
    cut = float(at / rate) * clip["speed"]
    second = copy.deepcopy(clip)
    second.update(id=fresh_id(edit), dissolve=0.0, hold=[0.0, clip["hold"][1]])
    clip["hold"] = [clip["hold"][0], 0.0]
    if clip["reverse"]:
        clip["in"] = second["out"] = clip["out"] - cut
    else:
        clip["out"] = second["in"] = clip["in"] + cut
    edit["clips"].insert(index + 1, second)
    first = float((head + at) / rate)
    for sound in edit["sounds"]:
        if sound["clip"] == clip["id"] and sound["offset"] >= first:
            sound.update(clip=second["id"], offset=sound["offset"] - first)
    return (
        f"Clip {a.n} ({clip['source']}) is cut in two at {num(a.at)} s: clip {a.n} is now {span(edit, index)} "
        f"and clip {a.n + 1} {span(edit, index + 1)}; the edit is {length(edit)}."
    )


def move(edit: Edit, a: argparse.Namespace) -> str:
    """Make clip N clip TO."""
    index, to = pick(edit, a.n), pick(edit, a.to)
    edit["clips"].insert(to, edit["clips"].pop(index))
    return said(edit, to, f"was clip {a.n}")


def remove(edit: Edit, a: argparse.Namespace) -> str:
    """Take clips out; a sound laid on one stays where it sounds, laid at the edit's start."""
    gone = which(edit, a.which)
    line = timeline(edit)
    ids = {edit["clips"][index]["id"] for index in gone}
    sources = [edit["clips"][index]["source"] for index in gone]
    kept = []
    for letter, sound in enumerate(edit["sounds"]):
        if sound["clip"] in ids:
            sound["offset"] = sound_start(edit, sound, line)
            sound["clip"] = None
            kept.append(f"sound {chr(ord('A') + letter)} at {clock(sound['offset'])}")
    edit["clips"] = [
        clip for index, clip in enumerate(edit["clips"]) if index not in gone
    ]
    verb = "is" if len(gone) == 1 else "are"
    sentence = f"{numbers(gone)} ({', '.join(sources)}) {verb} out"
    if kept:
        sentence += f", and {', '.join(kept)} stays where it sounds, now laid at the edit's start"
    return f"{sentence}; the edit is {length(edit)}."


def replace(edit: Edit, a: argparse.Namespace) -> str:
    """Put another picture in a clip's place for the same length, keeping what was not chosen for the old picture.

    The new picture starts from its file's beginning unless `--in` says
    otherwise, and the edit keeps its frame rate unless the picture is the
    first video it holds (`take_rate`).
    """
    index = pick(edit, a.n)
    old = edit["clips"][index]
    want = screen(old)
    clip = new_clip(a.file, a.cut_in, a.cut_out)
    if a.cut_out is None:
        info = source(a.file)
        assert info is not None
        clip["out"] = min(info.length, clip["in"] + want)
    for key in ("id", "dissolve", "text", "text_at", "note", "volume"):
        clip[key] = old[key]
    take_rate(edit, a.file)
    edit["clips"][index] = clip
    dropped = describe(old, index == 0, PICTURE_KEYS)
    sentence = f"replaces {old['source']}"
    if dropped:
        sentence += f", dropping {', '.join(dropped)}"
    if a.cut_out is None and screen(clip) < want - 1e-6:
        sentence += (
            f", {num(want - screen(clip))} s shorter since the new take runs out"
        )
    return said(edit, index, sentence)


def set_clips(edit: Edit, a: argparse.Namespace) -> str:
    """Set what the options name on each clip WHICH names and leave the rest.

    A dissolve set over a stretch that starts at clip 1 is set on the
    clips after it, since nothing comes before the first to dissolve from.
    """
    chosen = which(edit, a.which)
    for key, (low, high) in LIMITS.items():
        value = getattr(a, key)
        if value is not None and not low <= value <= high:
            raise Refusal(
                f"--{key} goes from {num(low)} to {num(high)}, not {num(value)}."
            )
    for key in ("hold_head", "hold_tail", "dissolve"):
        value = getattr(a, key)
        if value is not None and value < 0:
            raise Refusal(f"--{key.replace('_', '-')} is seconds, not {num(value)}.")
    told: list[str] = []
    for index in chosen:
        clip = edit["clips"][index]
        told = apply(clip, a)
        if not told:
            raise Refusal("Name something to set, such as --flip h or --speed 0.5.")
        if a.dissolve is not None and index == 0 and len(chosen) > 1:
            clip["dissolve"] = 0.0
        elif a.dissolve is not None:
            dissolvable(edit, index)
    if len(chosen) == 1:
        index = chosen[0]
        if a.speed is not None:
            told.append(f"{num(screen(edit['clips'][index]))} s long")
        return f"Clip {index + 1} ({edit['clips'][index]['source']}): {', '.join(told)}, now {span(edit, index)}; the edit is {length(edit)}."
    return f"{numbers(chosen)}: {', '.join(told)}; the edit is {length(edit)}."


def apply(clip: dict[str, Any], a: argparse.Namespace) -> list[str]:
    """Set the options given on one clip, returning what was set in the table's words."""
    told = []
    for key in LIMITS:
        value = getattr(a, key)
        if value is not None:
            clip[key] = value
            told.append(f"{num(value)}x" if key == "speed" else f"{key} {num(value)}")
    if a.reverse is not None:
        clip["reverse"] = a.reverse
        told.append("reversed" if a.reverse else "forward")
    if a.flip is not None:
        clip["flip"] = "" if a.flip == "none" else a.flip
        told.append(
            "not flipped" if a.flip == "none" else describe(clip, False, ("flip",))[0]
        )
    if a.frame is not None:
        clip["frame"] = a.frame
        told.append(a.frame)
    for end, key in enumerate(("hold_head", "hold_tail")):
        value = getattr(a, key)
        if value is not None:
            clip["hold"][end] = value
            told.append(f"hold {key[5:]} {num(value)}")
    if a.dissolve is not None:
        clip["dissolve"] = a.dissolve
        told.append(f"dissolve {num(a.dissolve)}")
    if a.text is not None:
        clip["text"] = a.text
        told.append(f'text "{a.text}"' if a.text else "no text")
    if a.text_at is not None:
        clip["text_at"] = a.text_at
        told.append(f"text at {a.text_at}")
    if a.note is not None:
        clip["note"] = a.note
        told.append(f'note "{a.note}"' if a.note else "no note")
    return told


def dissolvable(edit: Edit, index: int) -> None:
    """Refuse a dissolve on the first clip or one longer than half of either clip it joins."""
    clips = edit["clips"]
    if index == 0:
        if clips[0]["dissolve"]:
            raise Refusal(
                "Clip 1 is the first; nothing comes before it to dissolve from."
            )
        return
    shorter = min(screen(clips[index - 1]), screen(clips[index]))
    if clips[index]["dissolve"] > shorter / 2 + 1e-6:
        raise Refusal(
            f"Clip {index + 1} can dissolve for {num(floor2(shorter / 2))} s at most, half of the shorter clip it joins."
        )


def heavy(edit: Edit, index: int) -> None:
    """Refuse to play a clip backward whose frames at the edit's size would take over 1.5 GB, since FFmpeg holds them all."""
    width, height = edit["size"]
    count = frames(edit["clips"][index], rate_of(edit))[1]
    weight = count * width * height * 1.5
    if weight > REVERSE_BYTES:
        raise Refusal(
            f"Clip {index + 1} would hold {weight / 1e9:.1f} GB of frames to play backward, more than 1.5; "
            f"split it (split {index + 1} AT) and reverse the parts."
        )


def lay(edit: Edit, a: argparse.Namespace) -> str:
    """Lay a sound, or change or remove one laid before by its letter."""
    letter = re.fullmatch(r"[A-Z]", a.target)
    sounds = edit["sounds"]
    if letter:
        index = ord(a.target) - ord("A")
        if index >= len(sounds):
            raise Refusal(f"There is no sound {a.target}; the edit has {len(sounds)}.")
        sound = sounds[index]
        if a.remove:
            sounds.pop(index)
            after = (
                ""
                if index == len(sounds)
                else ", and the sounds after it move up a letter"
            )
            return f"Sound {a.target} ({sound['source']}) is gone{after}; the edit is {length(edit)}."
    else:
        if a.remove:
            raise Refusal(
                f"Name the sound to remove by its letter, such as sound A --remove, not {a.target}."
            )
        if a.kind is None:
            raise Refusal("Say what the sound is: --as music, --as voice, or --as sfx.")
        if len(sounds) == 26:
            raise Refusal(
                "The edit has 26 sounds, A to Z, and takes no more; remove one first (sound A --remove)."
            )
        sound = {
            "source": a.target,
            "as": a.kind,
            "clip": None,
            "offset": 0.0,
            "from": 0.0,
            "volume": LEVELS[a.kind],
            "fade": [0.0, 0.0],
        }
        sounds.append(sound)
        index = len(sounds) - 1
    if a.kind is not None:
        sound["as"] = a.kind
    if a.clip is not None:
        sound["clip"] = edit["clips"][pick(edit, a.clip)]["id"]
    for key, value in (("offset", a.offset), ("from", a.start), ("volume", a.volume)):
        if value is not None:
            sound[key] = value
    for end, value in enumerate((a.fade_in, a.fade_out)):
        if value is not None:
            sound["fade"][end] = value
    if not 0 <= sound["volume"] <= 4:
        raise Refusal(f"--volume goes from 0 to 4, not {num(sound['volume'])}.")
    if min(sound["fade"]) < 0:
        raise Refusal(f"A fade is seconds, not {num(min(sound['fade']))}.")
    own = sound_length(sound["source"])
    if not 0 <= sound["from"] < own:
        raise Refusal(
            f"{sound['source']} is {num(own)} s long, so it cannot start from {num(sound['from'])} s."
        )
    start, heard = audible(edit, sound, timeline(edit))
    on = ""
    if sound["clip"] is not None:
        ids = [clip["id"] for clip in edit["clips"]]
        on = f" on clip {ids.index(sound['clip']) + 1}"
    return (
        f"Sound {chr(ord('A') + index)} ({sound['source']}, {sound['as']}) starts at {clock(start)}{on} "
        f"and sounds {num(heard)} s; the edit is {length(edit)}."
    )


def fade(edit: Edit, a: argparse.Namespace) -> str:
    """Fade the whole edit in from black and out to black, picture and sound."""
    if not edit["clips"]:
        raise Refusal("The edit has no clips to fade yet.")
    for end, value in enumerate((a.fade_in, a.fade_out)):
        if value is not None:
            if value < 0:
                raise Refusal(f"A fade is seconds, not {num(value)}.")
            edit["fade"][end] = value
    for end, (asked, held_to) in enumerate(zip(edit["fade"], fades(edit))):
        if asked > held_to + 1e-9:
            raise Refusal(
                f"The edit can fade {('in', 'out')[end]} over {num(floor2(held_to))} s at most, the time its "
                f"{('first', 'last')[end]} clip plays alone."
            )
    fade_in, fade_out = edit["fade"]
    return f"The edit fades in over {num(fade_in)} s and out over {num(fade_out)} s; it is {length(edit)}."


def size(edit: Edit, a: argparse.Namespace) -> str:
    """Set the edit's size; every clip is framed to it again."""
    found = re.fullmatch(r"(\d+)x(\d+)", a.size.lower())
    if not found or min(int(found.group(1)), int(found.group(2))) < 16:
        raise Refusal(f"{a.size!r} is not a size such as 1920x1080.")
    edit["size"] = [int(found.group(1)) // 2 * 2, int(found.group(2)) // 2 * 2]
    width, height = edit["size"]
    return f"The edit is now {width}x{height}, every clip framed to it; it is {length(edit)}."


def tier(edit: Edit, name: str) -> Tier:
    """A tier's size and encoding: the glimpse at 640 on the long side, the full render at the edit's size."""
    width, height = edit["size"]
    if name == "glimpse":
        scale = 640 / max(width, height)
        width = max(2, int(width * scale) // 2 * 2)
        height = max(2, int(height * scale) // 2 * 2)
        return Tier(name, width, height, GLIMPSE_ENCODER, "128k")
    return Tier(name, width, height, FULL_ENCODER, "256k")


def plan(edit: Edit, first: int, last: int) -> list[tuple[Part, ...]]:
    """The pieces clips `first` to `last` render as, in order: a clip's body, and two clips' dissolve.

    A part is (clip index, first frame, end frame) of the clip as it plays.
    A dissolve of `d` frames takes the last `d` of the clip before and the
    first `d` of the clip after out of their bodies into a piece of its own.
    The first clip of the stretch keeps its head whole, so a stretch renders
    alone.
    """
    line = timeline(edit)
    pieces: list[tuple[Part, ...]] = []
    for index in range(first, last + 1):
        mix = line.mixes[index] if index > first else 0
        if mix:
            before = line.counts[index - 1]
            pieces.append(((index - 1, before - mix, before), (index, 0, mix)))
        tail = line.mixes[index + 1] if index < last else 0
        if line.counts[index] - tail > mix:
            pieces.append(((index, mix, line.counts[index] - tail),))
    return pieces


def tempo(speed: float) -> list[str]:
    """The `atempo` steps that play sound at `speed` with its pitch kept, chained below 0.5."""
    steps = []
    while speed < 0.5 - 1e-9:
        steps.append("atempo=0.5")
        speed /= 0.5
    if abs(speed - 1) > 1e-9:
        steps.append(f"atempo={speed:.6g}")
    return steps


def framing(
    width: int, height: int, clip: dict[str, Any], matrix: str = "auto"
) -> list[str]:
    """The filters that fit or fill a clip's picture into the frame: scaled, zoomed and cropped around the point `x, y`, graded, and a fitted one padded centered.

    The picture is scaled to a box, the frame times the zoom, keeping its
    shape: inside the box to fit (`decrease`), over all of it to fill
    (`increase`). The scale works the size out from the input's own when
    the graph is set up, so a phone video FFmpeg turns upright on reading
    is framed as it plays, and in whole numbers, each side rounded to an
    even count of pixels away from the box: down to fit, up to fill. A
    filled picture is therefore never narrower or shorter than the frame
    whatever its size, and is cropped to the frame exactly, with nothing
    padded. Worked out in floating point, the size lands a hair under the
    frame for many sources (a 604 by 1284 clip would fill 1918 of 1920),
    and a pad making up the frame would put its odd pixel on the right,
    since 4:2:0 color cannot start at an odd column: a dark band down one
    edge.

    The scale also brings every source to one form, 8-bit 4:2:0 in Rec. 709
    at limited range, reading it by `matrix` (`Source`): pieces that kept
    their sources' forms would change color tags mid-file once joined by
    copy, and a picture's RGB would be converted by a matrix its player does
    not use. The grade comes before the pad, so the bars beside a fitted
    picture stay black whatever its brightness.
    """
    fill = clip["frame"] == "fill"
    rounded = math.ceil if fill else math.floor
    box = [max(2, rounded(side * clip["zoom"] / 2) * 2) for side in (width, height)]
    place = f"{clip['x']:g}", f"{clip['y']:g}"
    steps = [
        f"scale={box[0]}:{box[1]}:force_original_aspect_ratio={'increase' if fill else 'decrease'}"
        f":force_divisible_by=2:in_color_matrix={matrix}:{REC709}",
        "format=yuv420p",
    ]
    if fill:
        return [
            *steps,
            f"crop={width}:{height}:x='(iw-ow)*{place[0]}':y='(ih-oh)*{place[1]}'",
            *graded(clip),
            "setsar=1",
        ]
    return [
        *steps,
        f"crop=w='min(iw,{width})':h='min(ih,{height})':x='(iw-ow)*{place[0]}':y='(ih-oh)*{place[1]}'",
        *graded(clip),
        f"pad={width}:{height}:(ow-iw)/2:(oh-ih)/2",
        "setsar=1",
    ]


def graded(clip: dict[str, Any]) -> list[str]:
    """The filters that give a clip its brightness, contrast, saturation, and warmth, none where all are as shot.

    Warmth moves the picture's white point: 1 is 3000 K warmer than daylight
    and -1 as much cooler. `colortemperature` works on RGB, so the picture is
    taken there and back by the Rec. 709 matrix, said outright: left to
    FFmpeg, each conversion is chosen by rules that differ between its
    versions, and FFmpeg 6 goes there by the matrix the source named and
    comes back by Rec. 601. The RGB is packed (`rgb24`): FFmpeg 8's
    conversion to planar `gbrp` leaves the columns past the last multiple
    of 16 unwritten, a dark band at the right edge of a 1080-wide frame.
    """
    steps = []
    if any(clip[key] != CLIP[key] for key in ("brightness", "contrast", "saturation")):
        steps.append(
            f"eq=brightness={clip['brightness']:g}:contrast={clip['contrast']:g}:saturation={clip['saturation']:g}"
        )
    if clip["warmth"]:
        kelvin = NEUTRAL_KELVIN - WARMTH_KELVIN * clip["warmth"]
        steps += [
            "scale=in_color_matrix=bt709",
            "format=rgb24",
            f"colortemperature=temperature={kelvin:g}",
            f"scale={REC709}",
            "format=yuv420p",
        ]
    return steps


def label(number: int) -> str:
    """The glimpse's label at the bottom left: the clip's number and the seconds into it, with one decimal."""
    return (
        f"drawtext=text='{number}  %{{eif\\:t\\:d}}.%{{eif\\:mod(t*10\\,10)\\:d}}':fontfile='{font_file(FONT)}'"
        ":x=8:y=h-th-8:fontsize=h/16:fontcolor=white:box=1:boxcolor=black@0.5:boxborderw=4"
    )


def text_name(text: str) -> str:
    """The name of the file a clip's text is kept in beside the pieces, from a hash of the text."""
    return f"text-{hashlib.sha1(text.encode()).hexdigest()[:12]}.txt"


def samples(count: int, rate: Fraction) -> int:
    """The sound samples `count` frames last."""
    return round(count * RATE / rate)


class Cutter:
    """The commands that make one edit's pieces at one tier, and the names those pieces are kept under."""

    def __init__(self, edit: Edit, folder: Path, name: str) -> None:
        self.edit = edit
        self.folder = folder / "pieces"
        self.tier = tier(edit, name)
        self.rate = rate_of(edit)

    def key(self, piece: tuple[Part, ...]) -> str:
        """A piece's file stem: the tier and a hash of everything that makes the piece."""
        clips = self.edit["clips"]
        fade_in, fade_out = fades(self.edit)
        made = []
        for index, start, end in piece:
            clip = clips[index]
            fields = {
                k: clip[k]
                for k in ("source", "in", "out", *CLIP)
                if k not in ("dissolve", "note")
            }
            stamp: Any = "black"
            if clip["source"] != "black":
                stat = Path(clip["source"]).stat()
                stamp = [stat.st_size, stat.st_mtime_ns]
            drawn = [
                fade_in if index == 0 else 0.0,
                fade_out if index == len(clips) - 1 else 0.0,
            ]
            number = index + 1 if self.tier.name == "glimpse" else 0
            made.append([fields, stamp, start, end, drawn, number])
        whole = [PIECES, self.tier, self.edit["fps"], made]
        digest = hashlib.sha1(json.dumps(whole, sort_keys=True).encode()).hexdigest()
        return f"{self.tier.name}-{digest[:16]}"

    def path(self, piece: tuple[Part, ...]) -> Path:
        """Where a piece is kept."""
        return self.folder / f"{self.key(piece)}.mkv"

    def text_file(self, text: str) -> Path:
        """The file `drawtext` reads a clip's text from, written once for each text."""
        path = self.folder / text_name(text)
        if not path.exists():
            path.write_text(text, encoding="utf-8")
        return path

    def clip(
        self, part: Part, slot: int, tag: str, sound: bool = True
    ) -> tuple[list[str], list[str]]:
        """The inputs and filter chains that play frames `start` to `end` of one clip into `[vTAG]` and `[aTAG]`.

        The clip is played whole as it is framed, sped, reversed, held, and
        lettered, then cut to the part, so a part's frames are the same
        whichever piece asks for them. `slot` is the number FFmpeg gives the
        clip's input.

        A seek lands between two frames, so the first frame at or after the
        cut-in comes up to a frame late, and is shown at the cut. A picture
        that comes later than that started late in its file: it keeps its
        time, the cut showing its first frame until then (`fps` told the
        start), and sound keeps its time the same way (`aresample` told the
        first sample's), so a file whose sound and picture start apart
        plays here as a player plays it. Each set to zero on its own, half a
        second between them in the file was half a second out of step.
        """
        index, start, end = part
        clip, edit, rate = self.edit["clips"][index], self.edit, self.rate
        info = known(edit, index)
        width, height = self.tier.width, self.tier.height
        head, count, tail = frames(clip, rate)
        whole = head + count + tail
        reach = clip["out"] - clip["in"]
        inputs: list[str] = []
        steps = [*framing(width, height, clip, info.matrix), *FLIPS[clip["flip"]]]
        if info.kind == "black":
            steps.insert(
                0, f"color=c=black:s={width}x{height}:r={edit['fps']}:d={reach:.6f}"
            )
            source_pad = ""
        elif info.kind == "picture":
            inputs = [
                "-loop",
                "1",
                "-framerate",
                edit["fps"],
                "-t",
                f"{reach:.6f}",
                "-i",
                clip["source"],
            ]
            source_pad = f"[{slot}:v]"
        else:
            inputs = [
                "-ss",
                f"{clip['in']:.6f}",
                "-t",
                f"{reach:.6f}",
                "-i",
                clip["source"],
            ]
            source_pad = f"[{slot}:v]"
        late = float(1 / Fraction(info.rate)) + 0.001
        steps += [
            f"setpts='(PTS-STARTPTS*lt(STARTPTS*TB,{late:.6f}))/{clip['speed']:.6g}'",
            f"fps={edit['fps']}:start_time=0",
            f"tpad=stop_mode=clone:stop={count}",
            f"trim=end_frame={count}",
        ]
        if clip["reverse"]:
            steps.append("reverse")
        if head or tail:
            steps.append(
                f"tpad=start_mode=clone:start={head}:stop_mode=clone:stop={tail}"
            )
        steps.append("setpts=PTS-STARTPTS")
        if clip["text"]:
            margin = height // 10
            place = {
                "top": f"{margin}",
                "center": "(h-text_h)/2",
                "bottom": f"h-text_h-{margin}",
            }
            steps.append(
                f"drawtext=textfile={self.text_file(clip['text'])}:expansion=none:fontfile='{font_file(FONT)}'"
                f":fontsize={height // 16}:fontcolor=white:borderw={max(1, height // 270)}:bordercolor=black@0.6"
                f":x=(w-text_w)/2:y={place[clip['text_at']]}"
            )
        fade_in, fade_out = fades(edit)
        if index == 0 and fade_in:
            steps.append(f"fade=t=in:st=0:d={fade_in:g}")
        if index == len(edit["clips"]) - 1 and fade_out:
            steps.append(
                f"fade=t=out:st={max(0.0, float(whole / rate) - fade_out):.6f}:d={fade_out:g}"
            )
        if self.tier.name == "glimpse":
            steps.append(label(index + 1))
        steps += [
            f"trim=start_frame={start}:end_frame={end}",
            "setpts=PTS-STARTPTS",
            TAGGED,
        ]
        chains = [f"{source_pad}{','.join(steps)}[v{tag}]"]
        if not sound:
            return inputs, chains
        first, last = samples(start, rate), samples(end, rate)
        if info.sound:
            moved = samples(count, rate)
            heard = [
                f"[{slot}:a]aresample={RATE}:async=1:first_pts=0",
                "aformat=channel_layouts=stereo",
                *tempo(clip["speed"]),
                *(["areverse"] if clip["reverse"] else []),
                f"apad=whole_len={moved}",
                f"atrim=end_sample={moved}",
                "afade=t=in:d=0.03",
                f"afade=t=out:st={max(0.0, moved / RATE - 0.03):.6f}:d=0.03",
            ]
            if head:
                heard.append(f"adelay=delays={samples(head, rate)}S:all=1")
            heard += [
                f"volume={clip['volume']:g}",
                f"apad=whole_len={samples(whole, rate)}",
                f"atrim=start_sample={first}:end_sample={last}",
                "asetpts=PTS-STARTPTS",
            ]
            chains.append(f"{heard[0]},{','.join(heard[1:])}[a{tag}]")
        else:
            chains.append(
                f"anullsrc=r={RATE}:cl=stereo,atrim=end_sample={last - first}[a{tag}]"
            )
        return inputs, chains

    def command(self, piece: tuple[Part, ...]) -> list[str]:
        """The FFmpeg command that makes a piece, without the file it writes to."""
        inputs: list[str] = []
        chains: list[str] = []
        if len(piece) == 1:
            more, chains = self.clip(piece[0], 0, "")
            inputs += more
        else:
            for tag, part in enumerate(piece):
                more, graph = self.clip(part, inputs.count("-i"), str(tag))
                inputs += more
                chains += graph
            count = piece[0][2] - piece[0][1]
            chains.append(
                f"[v0][v1]xfade=transition=fade:duration={float(count / self.rate):.6f}:offset=0,"
                f"tpad=stop_mode=clone:stop=1,trim=end_frame={count}[v]"
            )
            length_ = samples(count, self.rate)
            chains.append(
                f"[a0][a1]acrossfade=ns={length_},apad=whole_len={length_},atrim=end_sample={length_}[a]"
            )
        return [
            tool("ffmpeg"),
            "-y",
            "-v",
            "error",
            *inputs,
            "-filter_complex",
            ";".join(chains),
            "-map",
            "[v]",
            "-map",
            "[a]",
            *self.tier.encoder,
            "-c:a",
            "pcm_s16le",
            "-ar",
            str(RATE),
            "-ac",
            "2",
            "-f",
            "matroska",
        ]

    def make(self, pieces: list[tuple[Part, ...]]) -> tuple[int, int]:
        """Make the pieces that are missing, a line of progress each, and return how many were made and how many kept."""
        self.folder.mkdir(parents=True, exist_ok=True)
        made = 0
        for number, piece in enumerate(pieces, 1):
            path = self.path(piece)
            clips = " and ".join(str(index + 1) for index, _, _ in piece)
            seconds = (piece[0][2] - piece[0][1]) / self.rate
            what = (
                f"piece {number} of {len(pieces)}: clip {clips}, {float(seconds):.1f} s"
            )
            if path.exists():
                print(f"{what}, kept", flush=True)
            else:
                started = time.monotonic()
                partial = path.with_name(path.name + ".tmp")
                run([*self.command(piece), str(partial)], capture=True)
                os.replace(partial, path)
                made += 1
                print(f"{what}, made in {time.monotonic() - started:.1f} s", flush=True)
        return made, len(pieces) - made

    def sweep(self, keep: set[str]) -> None:
        """Delete this tier's pieces the edit no longer uses, what a stopped render left, and texts no clip shows."""
        texts = {text_name(clip["text"]) for clip in self.edit["clips"] if clip["text"]}
        for path in self.folder.glob("*"):
            stale = path.name.startswith(f"{self.tier.name}-") and path.stem not in keep
            if (
                stale
                or path.name.endswith(".tmp")
                or (path.name.startswith("text-") and path.name not in texts)
            ):
                path.unlink()


def laid(edit: Edit, first: int, last: int) -> tuple[list[str], list[str], float, bool]:
    """The laid sounds that sound in clips `first` to `last`: their inputs, their chains, the stretch's length, and whether anything sounds.

    Each sound is faded into its own end or the edit's, whichever is first,
    cut where the stretch ends, and delayed to its time in the stretch; one
    that started before the stretch is cut to it. Music is pushed down by
    the voices. The mix
    runs until every input ends, which is the stretch's length, since the
    pieces' sound is exactly that long and no laid sound runs past it;
    `amix` told to end with its first input instead ends where that input's
    frames happen to arrive, which the copied picture read from the same
    file moves, short of the picture.
    """
    line, rate = timeline(edit), rate_of(edit)
    begin = line.starts[first] / rate
    total = float((line.starts[last] + line.counts[last]) / rate - begin)
    inputs: list[str] = []
    chains: list[str] = []
    kinds: dict[str, list[str]] = {"music": [], "voice": [], "sfx": []}
    for letter, sound in enumerate(edit["sounds"]):
        if not Path(sound["source"]).is_file():
            raise Refusal(
                f"Sound {chr(ord('A') + letter)}'s source, {sound['source']}, is missing; put it back or remove it "
                f"(sound {chr(ord('A') + letter)} --remove)."
            )
        start, heard = sounding(edit, sound, line)
        at = start - float(begin)
        if heard <= 0 or at >= total or at + heard <= 0:
            continue
        slot = 1 + inputs.count("-i")
        inputs += ["-ss", f"{sound['from']:.6f}", "-i", sound["source"]]
        fade_in, fade_out = sound["fade"]
        steps = [
            f"aresample={RATE}",
            "aformat=channel_layouts=stereo",
            f"volume={sound['volume']:g}",
        ]
        if fade_in:
            steps.append(f"afade=t=in:d={fade_in:g}")
        if fade_out:
            steps.append(
                f"afade=t=out:st={max(0.0, heard - fade_out):.6f}:d={fade_out:g}"
            )
        steps.append(f"atrim=end_sample={round(min(heard, total - at) * RATE)}")
        if at < 0:
            steps += [f"atrim=start_sample={round(-at * RATE)}", "asetpts=PTS-STARTPTS"]
        elif at > 0:
            steps.append(f"adelay=delays={round(at * RATE)}S:all=1")
        chains.append(f"[{slot}:a]{','.join(steps)}[s{slot}]")
        kinds[sound["as"]].append(f"[s{slot}]")
    for kind, pads in kinds.items():
        if len(pads) > 1:
            chains.append(f"{''.join(pads)}amix=inputs={len(pads)}:normalize=0[{kind}]")
            kinds[kind] = [f"[{kind}]"]
    music, voice = kinds["music"], kinds["voice"]
    if music and voice:
        chains.append(f"{voice[0]}asplit[voice][key];[key]apad[keyed]")
        chains.append(f"{music[0]}[keyed]{DUCK}[ducked]")
        music, voice = ["[ducked]"], ["[voice]"]
    pads = ["[0:a]", *music, *voice, *kinds["sfx"]]
    faded = []
    fade_in, fade_out = fades(edit)
    if first == 0 and fade_in:
        faded.append(f"afade=t=in:d={fade_in:g}")
    if last == len(edit["clips"]) - 1 and fade_out:
        faded.append(f"afade=t=out:st={max(0.0, total - fade_out):.6f}:d={fade_out:g}")
    mixed = f"amix=inputs={len(pads)}:normalize=0" if len(pads) > 1 else "acopy"
    chains.append(f"{''.join(pads)}{','.join([mixed, *faded])}[mix]")
    sounds = len(pads) > 1 or any(
        known(edit, index).sound for index in range(first, last + 1)
    )
    return inputs, chains, total, sounds


def assemble(
    cutter: Cutter, pieces: list[tuple[Part, ...]], first: int, last: int, out: Path
) -> float:
    """Join the pieces with the picture copied, mix and level the sound once, and return the stretch's length.

    The loudness is measured in a sound-only pass and brought to -14 LUFS by
    one gain of at most +20 dB, with `alimiter` at -1.5 dB after it. The
    list gives every piece's exact length, so each starts where the frames
    before it end, whatever its container rounds its own length to. The
    list and the file being written sit with the pieces under temporary
    names, so what a stopped join leaves is swept with them.
    """
    edit = cutter.edit
    listing = cutter.folder / f"{out.stem}.txt.tmp"
    lines = []
    for piece in pieces:
        seconds = float((piece[0][2] - piece[0][1]) / cutter.rate)
        lines += [f"file '{cutter.path(piece).name}'", f"duration {seconds:.6f}"]
    listing.write_text("\n".join(lines) + "\n", encoding="utf-8")
    joined = ["-f", "concat", "-safe", "0", "-i", str(listing)]
    inputs, chains, total, sounds = laid(edit, first, last)
    ffmpeg = tool("ffmpeg")
    level = "acopy"
    if sounds:
        graph = ";".join(chains) + ";[mix]ebur128[measured]"
        done = run(
            [
                ffmpeg,
                "-hide_banner",
                "-nostats",
                *joined,
                *inputs,
                "-filter_complex",
                graph,
                "-map",
                "[measured]",
                "-f",
                "null",
                "-",
            ],
            capture=True,
        )
        level = leveled(integrated_lufs(done.stderr), -14.0)
    graph = ";".join(chains) + f";[mix]{level}[ao]"
    partial = cutter.folder / f"{out.name}.tmp"
    run(
        [
            ffmpeg,
            "-y",
            "-v",
            "error",
            *joined,
            *inputs,
            "-filter_complex",
            graph,
            "-map",
            "0:v",
            "-map",
            "[ao]",
            "-c:v",
            "copy",
            "-c:a",
            "aac",
            "-b:a",
            cutter.tier.bitrate,
            "-movflags",
            "+faststart",
            "-f",
            "mp4",
            str(partial),
        ],
        capture=True,
    )
    os.replace(partial, out)
    listing.unlink()
    return total


def rendered(folder: Path) -> Path:
    """Where an edit's full render is written: beside its folder, under its name."""
    return folder.parent / f"{folder.name}.mp4"


def stretch(edit: Edit, text: str | None) -> tuple[int, int]:
    """The first and last clip index a `--clips A-B` names, or the whole edit."""
    if not edit["clips"]:
        raise Refusal("The edit has no clips to render yet.")
    if text is None:
        return 0, len(edit["clips"]) - 1
    chosen = which(edit, text)
    return chosen[0], chosen[-1]


def ready(edit: Edit) -> None:
    """Refuse a render while any clip's source is missing or shorter than the clip."""
    for index in range(len(edit["clips"])):
        usable(edit, index)


def glimpse(
    edit: Edit, folder: Path, clips: str | None, estimate: bool = True
) -> dict[str, Any]:
    """Make the glimpse of the edit or a stretch of it, and time what the full render would take."""
    started = time.monotonic()
    ready(edit)
    first, last = stretch(edit, clips)
    cutter = Cutter(edit, folder, "glimpse")
    pieces = plan(edit, first, last)
    made, reused = cutter.make(pieces)
    out = glimpse_of(rendered(folder))
    joining = time.monotonic()
    seconds = assemble(cutter, pieces, first, last, out)
    joined = time.monotonic() - joining
    took = time.monotonic() - started
    whole = plan(edit, 0, len(edit["clips"]) - 1)
    cutter.sweep({cutter.key(piece) for piece in whole + pieces})
    found = {
        "edit": folder.name,
        "glimpse": str(out),
        "seconds": round(seconds, 2),
        "made": made,
        "reused": reused,
        "took": round(took, 1),
    }
    if estimate:
        seconds = full_estimate(edit, folder, whole, joined)
        found["final_render_seconds"] = round(seconds)
        found["final_render_minutes"] = max(1, math.ceil(seconds / 60))
    return found


def timed(edit: Edit, missing: list[tuple[Part, ...]]) -> tuple[Part, ...]:
    """The missing piece the full render is timed on: the one that reads the most seconds of video.

    A slowed clip is the longest on screen and the quickest to render for
    its length, and a picture or black costs next to nothing, so the longest
    piece would time the render too short: 11 s said for a 45 s edit that
    took 18.7 s, its longest clip at half speed. A clip played backward is
    read whole before its first frame comes out, so two seconds of it would
    cost what all of it does: a piece with none is timed where there is one.
    """

    def read(piece: tuple[Part, ...]) -> float:
        """The seconds of video a piece reads from its sources."""
        return sum(
            (end - start) * edit["clips"][index]["speed"]
            for index, start, end in piece
            if known(edit, index).kind == "video"
        )

    forward = [
        piece
        for piece in missing
        if not any(edit["clips"][index]["reverse"] for index, _, _ in piece)
    ]
    return max(forward or missing, key=read)


def full_estimate(
    edit: Edit, folder: Path, whole: list[tuple[Part, ...]], joined: float
) -> float:
    """The seconds of work the full render would take: its missing pieces, and a join as long as the glimpse's.

    One missing piece (`timed`) is rendered for its first 2 s at the full
    tier into a temporary file, and its rate scales to all the missing
    seconds. The full join copies more bytes than the glimpse's, so on a long
    edit the measure is a few seconds low: 5 s said for a 2:46 edit after one
    note, whose render took 8.5 s.
    """
    full = Cutter(edit, folder, "full")
    missing = [piece for piece in whole if not full.path(piece).exists()]
    if not missing:
        return joined
    piece = timed(edit, missing)
    sample = min(2.0, float((piece[0][2] - piece[0][1]) / full.rate))
    full.folder.mkdir(parents=True, exist_ok=True)
    partial = full.folder / "timing.mkv.tmp"
    started = time.monotonic()
    run([*full.command(piece), "-t", f"{sample:.6f}", str(partial)], capture=True)
    rate = (time.monotonic() - started) / sample
    partial.unlink()
    frames_missing = sum(piece[0][2] - piece[0][1] for piece in missing)
    return rate * float(frames_missing / full.rate) + joined


def render(edit: Edit, folder: Path) -> dict[str, Any]:
    """Make the missing full pieces and assemble the full render."""
    started = time.monotonic()
    ready(edit)
    first, last = stretch(edit, None)
    cutter = Cutter(edit, folder, "full")
    pieces = plan(edit, first, last)
    made, reused = cutter.make(pieces)
    out = rendered(folder)
    seconds = assemble(cutter, pieces, first, last, out)
    cutter.sweep({cutter.key(piece) for piece in pieces})
    width, height = edit["size"]
    return {
        "edit": folder.name,
        "render": str(out),
        "seconds": round(seconds, 2),
        "size": f"{width}x{height}",
        "fps": edit["fps"],
        "made": made,
        "reused": reused,
        "took": round(time.monotonic() - started, 1),
    }


def sheet(edit: Edit, folder: Path) -> dict[str, Any]:
    """Make the glimpse current, then one picture of every clip's first and last frame in rows of four."""
    glimpse(edit, folder, None, estimate=False)
    line, rate = timeline(edit), rate_of(edit)
    seconds = []
    for start, count in zip(line.starts, line.counts):
        for frame in (start, start + count - 1):
            seconds.append(math.floor(float(frame / rate) * 1000) / 1000)
    check_frames(str(glimpse_of(rendered(folder))), folder, seconds, 320)
    return {
        "edit": folder.name,
        "sheet": str(folder / "frames.jpg"),
        "clips": len(edit["clips"]),
    }


def still(edit: Edit, folder: Path, a: argparse.Namespace) -> dict[str, Any]:
    """One frame of a clip as it plays, through its full-tier chain, as a PNG at the edit's size."""
    index = pick(edit, a.n)
    usable(edit, index)
    count = timeline(edit).counts[index]
    frame = count - 1 if a.last else round(a.at * rate_of(edit))
    if not 0 <= frame < count:
        raise Refusal(
            f"Clip {a.n} is {num(count / rate_of(edit))} s, so it has no frame at {num(a.at)} s."
        )
    cutter = Cutter(edit, folder, "full")
    cutter.folder.mkdir(parents=True, exist_ok=True)
    inputs, chains = cutter.clip((index, frame, frame + 1), 0, "", sound=False)
    chains.append("[v]scale=in_color_matrix=bt709,format=rgb24[still]")
    out = folder / "stills" / f"clip-{a.n}-{frame}.png"
    out.parent.mkdir(parents=True, exist_ok=True)
    run(
        [
            tool("ffmpeg"),
            "-y",
            "-v",
            "error",
            *inputs,
            "-filter_complex",
            ";".join(chains),
            "-map",
            "[still]",
            "-frames:v",
            "1",
            str(out),
        ],
        capture=True,
    )
    return {"edit": folder.name, "still": str(out), "clip": a.n, "frame": frame}


def remember(folder: Path, edit: Edit) -> None:
    """Keep the edit's state before a change, numbered, for `undo`."""
    history = folder / "history"
    history.mkdir(parents=True, exist_ok=True)
    numbers_ = [
        int(path.stem) for path in history.glob("*.json") if path.stem.isdigit()
    ]
    store(history / f"{max(numbers_, default=0) + 1:04d}.json", edit)


def store(path: Path, edit: Edit) -> None:
    """Write an edit's state to a file, whole or not at all, so a command stopped as it writes leaves the state before."""
    partial = path.with_name(path.name + ".tmp")
    save_json(partial, edit)
    os.replace(partial, path)


def write(folder: Path, edit: Edit) -> None:
    """Write the edit as it now stands."""
    folder.mkdir(parents=True, exist_ok=True)
    store(folder / "edit.json", edit)


def undo(folder: Path) -> Edit:
    """Restore the state before the last change, refusing when there is none."""
    kept = sorted(
        (path for path in (folder / "history").glob("*.json") if path.stem.isdigit()),
        key=lambda path: int(path.stem),
    )
    if not kept:
        raise Refusal(f"There is nothing to take back in {folder.name}.")
    edit = load_json(kept[-1])
    write(folder, edit)
    kept[-1].unlink()
    return edit


def listing() -> str:
    """The edits in the project folder, each with its clips and length."""
    rows = []
    for path in sorted(EDITS.glob("*/edit.json")):
        edit = load_json(path)
        count = len(edit["clips"])
        rows.append(
            f"{path.parent.name}  {count} clip{'' if count == 1 else 's'}  {length(edit)}"
        )
    return (
        "\n".join(rows)
        or "No edits here yet; start one with: cutroom edit NAME add FILE..."
    )


def finite(text: str) -> float:
    """A number an option takes; `nan` and `inf`, which `float` reads, are no seconds, speed, or level an edit can hold."""
    value = float(text)
    if not math.isfinite(value):
        raise ValueError(text)
    return value


def parser() -> argparse.ArgumentParser:
    """The verbs and their options."""
    ap = argparse.ArgumentParser(
        prog="cutroom edit NAME", description=__doc__.splitlines()[0]
    )
    verbs = ap.add_subparsers(dest="verb", required=True)
    v = verbs.add_parser("add", help="append clips, or insert them before clip --at")
    v.add_argument("files", nargs="+")
    v.add_argument(
        "--in", dest="cut_in", type=finite, help="source seconds, with one file"
    )
    v.add_argument(
        "--out", dest="cut_out", type=finite, help="source seconds, with one file"
    )
    v.add_argument("--at", type=int)
    v.add_argument("--note")
    verbs.add_parser("show", help="the table")
    for name, words in (
        ("trim", "take screen seconds off"),
        ("extend", "add screen seconds from the handles"),
    ):
        v = verbs.add_parser(name, help=words)
        v.add_argument("n", type=int)
        v.add_argument("--head", type=finite)
        v.add_argument("--tail", type=finite)
    v = verbs.add_parser(
        "roll", help="move the cut after clip N later by S (earlier when negative)"
    )
    v.add_argument("n", type=int)
    v.add_argument("seconds", type=finite)
    v = verbs.add_parser(
        "slip", help="show the take S source seconds later (earlier when negative)"
    )
    v.add_argument("n", type=int)
    v.add_argument("seconds", type=finite)
    v = verbs.add_parser("split", help="cut clip N in two at AT screen seconds into it")
    v.add_argument("n", type=int)
    v.add_argument("at", type=finite)
    v = verbs.add_parser("move", help="clip N becomes clip TO")
    v.add_argument("n", type=int)
    v.add_argument("to", type=int)
    v = verbs.add_parser("remove", help="take clips out")
    v.add_argument("which")
    v = verbs.add_parser(
        "replace", help="another picture in the same place for the same length"
    )
    v.add_argument("n", type=int)
    v.add_argument("file")
    v.add_argument("--in", dest="cut_in", type=finite)
    v.add_argument("--out", dest="cut_out", type=finite)
    v = verbs.add_parser("set", help="set what the options name and leave the rest")
    v.add_argument("which")
    for name in (*LIMITS, "hold-head", "hold-tail", "dissolve"):
        v.add_argument(f"--{name}", type=finite)
    v.add_argument("--reverse", action="store_true", default=None)
    v.add_argument("--forward", dest="reverse", action="store_false")
    v.add_argument("--flip", choices=["h", "v", "hv", "none"])
    v.add_argument("--fit", dest="frame", action="store_const", const="fit")
    v.add_argument("--fill", dest="frame", action="store_const", const="fill")
    v.add_argument("--text")
    v.add_argument("--text-at", choices=["top", "center", "bottom"])
    v.add_argument("--note")
    v = verbs.add_parser(
        "sound", help="lay a sound, or change or remove one by its letter"
    )
    v.add_argument("target", help="a sound file, or the letter of a laid sound")
    v.add_argument("--as", dest="kind", choices=list(LEVELS))
    v.add_argument("--clip", type=int)
    v.add_argument("--offset", type=finite)
    v.add_argument("--from", dest="start", type=finite)
    v.add_argument("--volume", type=finite)
    v.add_argument("--fade-in", type=finite)
    v.add_argument("--fade-out", type=finite)
    v.add_argument("--remove", action="store_true")
    v = verbs.add_parser("fade", help="fade the whole edit from and to black")
    v.add_argument("--in", dest="fade_in", type=finite)
    v.add_argument("--out", dest="fade_out", type=finite)
    v = verbs.add_parser("size", help="the edit's size, WxH")
    v.add_argument("size")
    verbs.add_parser("undo", help="take back the last change")
    v = verbs.add_parser(
        "glimpse", help="the small quick render, and how long the full one would take"
    )
    v.add_argument("--clips")
    verbs.add_parser("sheet", help="the first and last frame of every clip")
    v = verbs.add_parser("still", help="one frame of clip N as a PNG")
    v.add_argument("n", type=int)
    v.add_argument("--at", type=finite, default=0.0)
    v.add_argument("--last", action="store_true")
    verbs.add_parser("render", help="the full render")
    return ap


CHANGES = {
    "add": add,
    "trim": trim,
    "extend": extend,
    "roll": roll,
    "slip": slip,
    "split": split,
    "move": move,
    "remove": remove,
    "replace": replace,
    "set": set_clips,
    "sound": lay,
    "fade": fade,
    "size": size,
}


def change(edit: Edit, a: argparse.Namespace) -> str:
    """Carry out one changing verb on an edit and return its sentence, refusing a result too heavy to render.

    Whatever makes a backward clip longer or larger is refused where it is
    asked for (a speed, an extension, a size), not when the render runs out
    of memory.
    """
    sentence = CHANGES[a.verb](edit, a)
    for index, clip in enumerate(edit["clips"]):
        if clip["reverse"]:
            heavy(edit, index)
    return sentence


def act(name: str, a: argparse.Namespace) -> None:
    """Carry out one verb on the edit `name`, printing what it says."""
    folder = EDITS / name
    stored = folder / "edit.json"
    if not stored.exists():
        if a.verb != "add":
            raise Refusal(
                f"There is no edit named {name} here; start one with: cutroom edit {name} add FILE..."
            )
        edit = None
    else:
        edit = load_json(stored)
        probe_sources(edit)
    if a.verb in CHANGES:
        work = copy.deepcopy(edit) if edit is not None else start_edit(a.files[0])
        sentence = change(work, a)
        if edit is not None:
            remember(folder, edit)
        write(folder, work)
        print(sentence)
        print(table(work, name))
        return
    assert edit is not None
    if a.verb == "show":
        print(table(edit, name))
    elif a.verb == "undo":
        edit = undo(folder)
        print(f"The last change is taken back; the edit is {length(edit)}.")
        print(table(edit, name))
    else:
        done = {
            "glimpse": lambda: glimpse(edit, folder, a.clips),
            "render": lambda: render(edit, folder),
            "sheet": lambda: sheet(edit, folder),
            "still": lambda: still(edit, folder, a),
        }[a.verb]()
        print(json.dumps(done))


@contextmanager
def held(folder: Path) -> Iterator[None]:
    """Hold an edit for one command, waiting up to a minute for a command that holds it already.

    Two commands at once on one edit would each read it, and the later write
    would drop the earlier change; a render would sweep away the pieces
    another is still writing. The lock is a file of the machine's temporary
    folder named for the edit's path, so nothing is added to the project
    folder, and it is let go when the command ends, however it ends. A
    command that waited a minute behind a long render is refused, so its
    caller knows what it is waiting for.
    """
    name = hashlib.sha1(str(folder.resolve()).encode()).hexdigest()[:16]
    path = Path(tempfile.gettempdir()) / f"cutroom-edit-{name}.lock"
    with open(path, "w", encoding="utf-8") as lock:
        deadline = time.monotonic() + HELD
        while True:
            try:
                fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
                break
            except BlockingIOError:
                if time.monotonic() > deadline:
                    raise Refusal(
                        f"Another command is still working on {folder.name}, a render or a glimpse; wait for it to "
                        "end and run this again."
                    ) from None
                time.sleep(0.2)
        yield


def stopped(signum: int, _frame: object) -> None:
    """End the command when it is told to stop, as an interrupt ends it.

    Raised while `common.run` waits on FFmpeg, the exit ends that FFmpeg
    too. Left to the default, the command would die at once and its FFmpeg
    render on, holding the cores for a piece nothing keeps.
    """
    sys.exit(128 + signum)


def main() -> None:
    """Read the edit's name and verb, and carry it out, refusing in one sentence what the edit cannot take."""
    signal.signal(signal.SIGTERM, stopped)
    argv = sys.argv[1:]
    try:
        if not argv:
            print(listing())
            return
        if argv[0] in ("-h", "--help"):
            parser().print_help()
            return
        name = slug(argv[0])
        a = parser().parse_args(argv[1:] or ["show"])
        if a.verb == "show":
            act(name, a)
        else:
            with held(EDITS / name):
                act(name, a)
    except Refusal as refusal:
        print(refusal, file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
