# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Edit several clips into one by an editor's notes, with a quick glimpse of each change and the full render on a yes.

    cutroom edit                              lists the edits there are
    cutroom edit NAME [show] [--json]         the edit as a table, or its timeline file
    cutroom edit NAME add FILE... [--in S] [--out S] [--at N] [--note TEXT]
    cutroom edit NAME add CHUNK --shots [--expect 0,4,9.5] [--chunk LABEL] [--scene 0.3]
    cutroom edit NAME trim|extend N [--head S] [--tail S]
    cutroom edit NAME roll N S | slip N S | split N AT | move N TO | remove WHICH
    cutroom edit NAME replace N FILE [--in S] [--out S] [--note TEXT]
        [--keep-dialogue] [--dialogue FILE] [--effects FILE] [--music FILE]
        [--expect-shot SHOT --expect TOKEN]
    cutroom edit NAME take N K
    cutroom edit NAME stems WHICH|--chunk LABEL [--dialogue FILE] [--effects FILE]
        [--music FILE] [--offset S] [--dialogue-volume V] [--effects-volume V]
        [--music-volume V] [--remove dialogue|effects|music|all]
    cutroom edit NAME lane footage|dialogue|effects|music [--volume V] [--mute|--unmute]
    cutroom edit NAME at TIME | shot N [--pad S]
    cutroom edit NAME dialogue-input SHOT FILE [--at TIME]
    cutroom edit NAME dialogue-replace SHOT VIDEO AUDIO --expect TOKEN
    cutroom edit NAME set WHICH [--speed X] [--reverse|--forward] [--flip h|v|hv|none]
        [--fit|--fill] [--zoom Z] [--push P] [--x X] [--y Y] [--brightness B]
        [--contrast C] [--saturation S] [--warmth W] [--volume V] [--hold-head S] [--hold-tail S]
        [--dissolve S] [--text TEXT] [--text-at top|center|bottom] [--note TEXT]
    cutroom edit NAME sound FILE --as music|voice|sfx [--clip N] [--offset S] [--from S]
        [--volume V] [--fade-in S] [--fade-out S]
    cutroom edit NAME sound LETTER [--remove] [the same options]
    cutroom edit NAME fade [--in S] [--out S] | size WxH|9:16|16:9|21:9 | undo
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

A movie is made of generated chunks, each one video with several shots cut
inside it. `add --shots` adds a chunk as a clip for each shot, cut where its
picture changes (`sheet.scene_cuts`) and where the shots were planned to
start (`shot_bounds`), each clip labeled with its shot and its chunk. A
clip can carry stems, sound separated from its source and aligned to it, in
place of its own sound: a dialogue, an effects, and a music stem, each with
its level, cut by the clip's in and out as the picture is, so they move,
trim, split, and swap with it and spend none of the 26 laid sounds. Each
sound lane (the footage's own sound, the dialogue, the effects, the music)
is leveled or muted for the whole edit (`lane`), and the music dips under
the dialogue lane, stems and laid voices alike. `at TIME` says which shot
plays at a time and `shot N` cuts that shot out, exact to the frame, with
the frames around it, for a video model to make again; `replace` then puts
the new take in the shot's place and keeps the old one, so `take N K`
brings back any take, and `undo` walks back across both. After every
command the edit is written out as `edits/NAME/timeline.json` for a page to
draw (`timeline_json`), with whether the render on disk is current, and each
stretch of sound on it with its own bars: the loudest moment of each tenth of
a second of the stretch's own file as it plays there (`lane_bars`), so a lane
draws its own waveform rather than the mix's. Measuring the fifteen files of
a seven-shot edit takes about a second, so the bars are kept beside the edit
(`bars.json`) under what they were measured from and only a stretch that
changed is measured again.

Rendering is in pieces, so a note re-renders only what it touched. A piece is
one clip, or the dissolve between two, cut to an exact number of frames and
written as Matroska with H.264 picture and four tracks of 16-bit PCM sound
of exactly that many frames' length, one a lane (`Cutter`). Its file name is a hash of everything that makes it (the
tier, the size and rate, the source with its size and modification time,
every treatment, its stems with theirs, the frames it covers, the edit's fade where the clip is
first or last, and `PIECES`, a number that moves when the way a piece is made does), so a piece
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
last step mixes the joined lanes with the laid sounds, each lane at its
level (music pushed down while the dialogue speaks), fades it with the edit, brings it to -14 LUFS with one
gain measured in a sound-only pass, and encodes it to AAC once.

There are two tiers of the same pieces: the glimpse, at 640 on the long side
and as clean as the full render, since it is what the person is shown, encoded
as every glimpse here is (`common.GLIMPSE_ENCODER`) and written beside the full render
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
import subprocess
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
from sheet import FLASH, labeled_grid, scene_cuts

EDITS = Path("edits")
PIECES = 4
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
    "push": 1.0,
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
    "shot": "",
    "chunk": "",
    "stems": {},
    "takes": [],
    "take": 0,
}
COLOR = ("brightness", "contrast", "saturation", "warmth")
TREATMENTS = (
    "flip",
    "speed",
    "reverse",
    "frame",
    "zoom",
    "push",
    "x",
    "y",
    *COLOR,
    "volume",
    "hold",
    "dissolve",
    "text",
)
PICTURE_KEYS = ("flip", "speed", "reverse", "frame", "zoom", "push", "x", "y", *COLOR, "hold")
MADE_BY = (
    "source",
    "in",
    "out",
    *(key for key in TREATMENTS if key != "dissolve"),
    "text_at",
)
STEMS = ("dialogue", "effects", "music")
TRACKS = {"footage": "a", "dialogue": "d", "effects": "e", "music": "m"}
# How many bars a second of a stretch of sound is measured in for the timeline, and the rate its sound is read at,
# which is all a peak needs (`peaks`)
BARS_PER_SECOND = 10
BAR_RATE = 8000
PEAK_KEY = "lavfi.astats.Overall.Peak_level"
LANES = tuple(TRACKS)
KIND_LANE = {"voice": "dialogue", "sfx": "effects", "music": "music"}
SNAP = 0.4
ASPECTS = {
    "9:16": (1080, 1920),
    "16:9": (1920, 1080),
    "21:9": (1920, 822),
    "1:1": (1080, 1080),
    "4:5": (1080, 1350),
}
FLIPS = {"": [], "h": ["hflip"], "v": ["vflip"], "hv": ["hflip", "vflip"]}
LIMITS = {
    "speed": (0.25, 4),
    "zoom": (1, 4),
    "push": (0.5, 2),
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


class Told(NamedTuple):
    """What a changing verb says: its sentence, and a report printed as JSON after the table."""

    sentence: str
    report: dict[str, Any]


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
    for name_, level in lanes_of(edit).items():
        if level["muted"]:
            head += f", {name_} muted"
        elif level["volume"] != 1:
            head += f", {name_} at {num(level['volume'])}"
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
        if clip["shot"] or clip["chunk"]:
            what.append(" of ".join(filter(None, (clip["shot"], clip["chunk"]))))
        if clip["note"]:
            what.append(clip["note"])
        if len(takes_of(clip)) > 1:
            what.append(f"take {clip['take']} of 0-{len(takes_of(clip)) - 1}")
        if clip["stems"]:
            what.append(f"stems {'+'.join(sorted(clip['stems']))}")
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


def now() -> str:
    """The time a take is made, in UTC, as `2026-12-14T09:30:00Z`."""
    return time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())


def upgraded(edit: Edit) -> Edit:
    """An edit read from its file with every field this version keeps, its clips' and its put-aside takes', so one written before stems, takes, or a push reads as one with none."""
    for clip in edit["clips"]:
        for key, value in CLIP.items():
            clip.setdefault(key, copy.deepcopy(value))
        for record in clip["takes"]:
            if "source" in record:
                for key in PICTURE_KEYS:
                    record.setdefault(key, copy.deepcopy(CLIP[key]))
    edit.setdefault("lanes", {})
    return edit


def lanes_of(edit: Edit) -> dict[str, dict[str, Any]]:
    """Each sound lane's level for the whole edit and whether it is muted; a lane never set is at 1 and heard."""
    kept = edit.get("lanes", {})
    return {
        lane: {"volume": 1.0, "muted": False, **kept.get(lane, {})} for lane in LANES
    }


def lane_gain(edit: Edit, lane: str) -> float:
    """The gain a lane is mixed at: its level, or 0 where it is muted."""
    level = lanes_of(edit)[lane]
    return 0.0 if level["muted"] else float(level["volume"])


MATERIAL = ("source", "in", "out", "stems", *PICTURE_KEYS)


def takes_of(clip: dict[str, Any]) -> list[dict[str, Any]]:
    """A clip's takes as records; a clip never given a second take has one, made when it was added."""
    return clip["takes"] or [{"note": "", "when": ""}]


def material(clip: dict[str, Any], k: int) -> dict[str, Any]:
    """What take `k` of a clip is cut from: its source, in, out, stems, and the treatments of its picture.

    The active take's material is the clip's own fields, and nowhere else,
    so a trim or a slip of the clip is a trim or a slip of that take; a
    take put aside keeps its material in its record until it is chosen
    again (`take`).
    """
    if k == clip["take"]:
        return {key: copy.deepcopy(clip[key]) for key in MATERIAL}
    record = takes_of(clip)[k]
    return {key: copy.deepcopy(record[key]) for key in MATERIAL}


def put_aside(clip: dict[str, Any]) -> list[dict[str, Any]]:
    """A clip's take records with the active take's material written into its record, for the moment another take becomes active."""
    records = copy.deepcopy(takes_of(clip))
    records[clip["take"]].update(material(clip, clip["take"]))
    return records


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
        "lanes": {},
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


def add(edit: Edit, a: argparse.Namespace) -> str | Told:
    """Append clips, or insert them before clip `--at`; with `--shots`, one chunk as a clip for each of its shots (`add_shots`)."""
    at = len(edit["clips"]) if a.at is None else a.at - 1
    if not 0 <= at <= len(edit["clips"]):
        raise Refusal(
            f"There is no clip {a.at} to add before; the edit has {len(edit['clips'])}."
        )
    if a.shots:
        return add_shots(edit, a, at)
    if a.expect is not None or a.chunk is not None:
        raise Refusal("--expect and --chunk go with --shots.")
    if len(a.files) > 1 and (a.cut_in is not None or a.cut_out is not None):
        raise Refusal("--in and --out go with one file at a time.")
    for offset, path in enumerate(a.files):
        clip = new_clip(path, a.cut_in, a.cut_out)
        clip.update(
            id=fresh_id(edit), note=a.note or "", takes=[{"note": "", "when": now()}]
        )
        take_rate(edit, path)
        edit["clips"].insert(at + offset, clip)
    added = list(range(at, at + len(a.files)))
    if len(added) == 1:
        return said(edit, at, "is in")
    return (
        f"{numbers(added)} ({', '.join(a.files)}) are in; the edit is {length(edit)}."
    )


def moment(text: str) -> float:
    """A time as a person writes it: `43`, `0:43`, `0:43.2`, or `1:02:10` (hours, minutes, seconds); `ValueError` for anything else."""
    parts = text.strip().split(":")
    if len(parts) > 3 or not all(parts):
        raise ValueError(text)
    seconds = 0.0
    for place, part in enumerate(parts):
        value = finite(part)
        if value < 0 or (place and value >= 60):
            raise ValueError(text)
        seconds = seconds * 60 + value
    return seconds


def shot_bounds(
    cuts: list[float], planned: list[float] | None, total: int, rate: Fraction
) -> dict[str, Any]:
    """Where a chunk of `total` frames at `rate` is cut into shots: the boundaries as frames, each said planned, found, or both.

    With a plan, each planned boundary (a shot's start after the first)
    takes the nearest cut found within `SNAP` seconds, the closest pairs
    first, so two planned boundaries never share one cut; a planned
    boundary with none near is kept where it was planned and said
    unconfirmed, since a model that blends two shots leaves no cut to
    find, and a cut found that matches no plan is listed and not used.
    Without a plan, every cut found is a boundary. A cut found closer than
    `FLASH` seconds to either end of the chunk would make a shot of a few
    frames, and is listed and not used. Every second is put on the frame
    grid by rounding, which is exact for `showinfo`'s seconds.
    """
    edge = max(1, round(FLASH * rate))
    inside = [cut for cut in cuts if edge <= round(cut * rate) <= total - edge]
    ignored = [cut for cut in cuts if cut not in inside]
    found: list[dict[str, Any]] = []
    unplanned: list[float] = []
    if planned is None:
        found = [
            {
                "frame": round(cut * rate),
                "planned": None,
                "detected": cut,
                "confirmed": True,
            }
            for cut in inside
        ]
    else:
        wanted = sorted(t for t in planned if t > 0)
        pairs = sorted(
            (abs(cut - want), i, j)
            for i, want in enumerate(wanted)
            for j, cut in enumerate(inside)
            if abs(cut - want) <= SNAP + 1e-6
        )
        match: dict[int, int] = {}
        for _, i, j in pairs:
            if i not in match and j not in match.values():
                match[i] = j
        for i, want in enumerate(wanted):
            cut = inside[match[i]] if i in match else None
            found.append(
                {
                    "frame": round((want if cut is None else cut) * rate),
                    "planned": want,
                    "detected": cut,
                    "confirmed": cut is not None,
                }
            )
        unplanned = [cut for j, cut in enumerate(inside) if j not in match.values()]
    bounds: list[dict[str, Any]] = []
    for bound in sorted(found, key=lambda b: (b["frame"], not b["confirmed"])):
        if 0 < bound["frame"] < total and (
            not bounds or bound["frame"] > bounds[-1]["frame"]
        ):
            bounds.append({"at": round(float(bound["frame"] / rate), 4), **bound})
    return {"boundaries": bounds, "unplanned": unplanned, "edges": ignored}


def next_label(edit: Edit, key: str, letter: str) -> int:
    """The number after the highest `s07`-style label of `key` the edit's clips carry."""
    numbers_ = [
        int(found.group(1))
        for clip in edit["clips"]
        if (found := re.fullmatch(rf"{letter}(\d+)", clip[key]))
    ]
    return max(numbers_, default=0) + 1


def add_shots(edit: Edit, a: argparse.Namespace, at: int) -> Told:
    """Add one generated chunk as a clip for each of its shots, cut where its picture changes (`shot_bounds`, `sheet.scene_cuts`).

    Every clip of the chunk shares its source and keeps its shot's label
    (`s01`, numbered on from the edit's highest) and the chunk's (`--chunk`,
    else `c01` on), so a shot is found by either, and stems separated
    from the chunk are given to all its shots at once (`stems --chunk`).

    Two dark shots of one place change the picture less than the threshold
    asks. So where a planned start has no cut near, a change half as strong
    within `SNAP` seconds of it is the cut: kept where it was planned, the
    clip would end or begin on frames of the shot beside it.
    """
    if len(a.files) != 1 or a.cut_in is not None or a.cut_out is not None:
        raise Refusal(
            "--shots takes one chunk, whole: one file, without --in or --out."
        )
    path = a.files[0]
    info = source(path)
    if info is None:
        raise Refusal(f"{path} is not here; give its path from the project folder.")
    if info.kind != "video":
        raise Refusal(f"{path} is not a video, so it has no shots to find.")
    chunk = a.chunk or f"c{next_label(edit, 'chunk', 'c'):02d}"
    if any(clip["chunk"] == chunk for clip in edit["clips"]):
        raise Refusal(
            f"Chunk {chunk} is in the edit already; name this one otherwise (--chunk)."
        )
    planned = None
    if a.expect is not None:
        try:
            planned = [moment(part) for part in a.expect.split(",") if part.strip()]
        except ValueError:
            raise Refusal(
                f"{a.expect!r} is not a list of shot starts in seconds, such as 0,4,9.5."
            ) from None
        late = [t for t in planned if t >= info.length]
        if late:
            raise Refusal(
                f"{path} is {num(info.length)} s long, so no shot starts at {num(late[0])} s."
            )
    take_rate(edit, path)
    rate = Fraction(info.rate)
    total = round(info.length * rate)
    found = scene_cuts(path, a.scene)
    report = shot_bounds(found.cuts, planned, total, rate)
    if missed := [bound["planned"] for bound in report["boundaries"] if not bound["confirmed"]]:
        faint = scene_cuts(path, a.scene / 2).cuts
        nearest = {min(faint, key=lambda cut: abs(cut - at)) for at in missed} if faint else set()
        near = {cut for cut in nearest if any(abs(cut - at) <= SNAP for at in missed)}
        report = shot_bounds(sorted({*found.cuts, *near}), planned, total, rate)
    starts = [0, *(bound["frame"] for bound in report["boundaries"])]
    first_shot = next_label(edit, "shot", "s")
    ids = []
    for number, (start, end) in enumerate(zip(starts, [*starts[1:], None])):
        clip = new_clip(
            path, float(start / rate), None if end is None else float(end / rate)
        )
        clip.update(
            id=fresh_id(edit),
            note=a.note or "",
            shot=f"s{first_shot + number:02d}",
            chunk=chunk,
            takes=[{"note": "", "when": now()}],
        )
        edit["clips"].insert(at + number, clip)
        ids.append(clip["id"])
    unconfirmed = [b for b in report["boundaries"] if not b["confirmed"]]
    sentence = (
        f"Chunk {chunk} ({path}) is in as {numbers(list(range(at, at + len(ids))))}, "
        f"one a shot, {len(report['boundaries'])} cuts"
    )
    if planned is not None:
        sentence += f", {len(unconfirmed)} of them as planned with no cut found near"
    sentence += f"; the edit is {length(edit)}."
    return Told(
        sentence,
        {
            "edit": "",
            "chunk": chunk,
            "source": path,
            "fps": rate_text(info.rate),
            "frames": total,
            "clips": ids,
            "shots": [edit["clips"][at + n]["shot"] for n in range(len(ids))],
            **report,
            "flashes": found.flashes,
        },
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
    on when the parts are moved apart. A push goes on across the cut: the
    second part starts at the size the first ends on.
    """
    index = pick(edit, a.n)
    clip, rate = edit["clips"][index], rate_of(edit)
    head, count, tail = frames(clip, rate)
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
    if clip["push"] != 1:
        reached = grown(clip["push"], (head + at) / (head + count + tail - 1))
        if clip["push"] > 1:
            second.update(zoom=clip["zoom"] * reached, push=clip["push"] / reached)
            clip["push"] = reached
        else:
            second["push"] = 1 / reached
            clip.update(zoom=clip["zoom"] * reached, push=clip["push"] * reached)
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
    """Put a new take in a clip's place for the same length, keeping the take it had and what was not chosen for the old picture.

    The new picture starts from its file's beginning unless `--in` says
    otherwise, and the edit keeps its frame rate unless the picture is the
    first video it holds (`take_rate`). The take that was active is put
    aside whole (`put_aside`), its treatments with it, so `take N K`
    brings it back as it was. The new take carries no stems unless
    `--dialogue`, `--effects`, or `--music` gives them, or
    `--keep-dialogue` keeps the old take's dialogue stem, moved so that
    what was heard at the slot's start still is: a redo of a shot whose
    line was right keeps the line, and the picture's own sound, which is
    then replaced by the stems, is no longer heard.
    """
    if a.expect_shot is not None or a.expect is not None:
        index = next((i for i, clip in enumerate(edit["clips"]) if clip["id"] == a.expect_shot), None)
        if index is None or clip_token(edit, index) != a.expect:
            raise Refusal("The target shot changed while the take was made. Review the current shot before replacing it.")
    else:
        index = pick(edit, a.n)
    old = edit["clips"][index]
    if a.keep_dialogue and a.dialogue is not None:
        raise Refusal("Keep the old dialogue or give a new one, not both.")
    if a.keep_dialogue and "dialogue" not in old["stems"]:
        raise Refusal(
            f"Clip {a.n} has no dialogue stem to keep; give the new take's with --dialogue FILE."
        )
    want = screen(old)
    clip = new_clip(a.file, a.cut_in, a.cut_out)
    if a.cut_out is None:
        info = source(a.file)
        assert info is not None
        clip["out"] = min(info.length, clip["in"] + want)
    for key in ("id", "dissolve", "text", "text_at", "note", "volume", "shot", "chunk"):
        clip[key] = old[key]
    if a.keep_dialogue:
        kept = copy.deepcopy(old["stems"]["dialogue"])
        kept["offset"] = kept["offset"] + old["in"] - clip["in"]
        clip["stems"] = {"dialogue": kept}
    clip["stems"].update(given_stems(a, a.file))
    records = put_aside(old)
    records.append({"note": a.note or "", "when": now()})
    clip.update(takes=records, take=len(records) - 1)
    take_rate(edit, a.file)
    edit["clips"][index] = clip
    dropped = describe(old, index == 0, PICTURE_KEYS)
    sentence = f"takes {a.file} as take {clip['take']}, {old['source']} kept as take {old['take']}"
    if dropped:
        sentence += f", dropping {', '.join(dropped)}"
    if clip["stems"]:
        sentence += f", with {' and '.join(sorted(clip['stems']))} stems in place of its own sound"
    if a.cut_out is None and screen(clip) < want - 1e-6:
        short = num(want - screen(clip))
        sentence += (
            f", {short} s shorter since the new take runs out, so the clips after it "
            f"move {short} s earlier (set {a.n} --hold-tail {short} keeps the slot)"
        )
    return said(edit, index, sentence)


def clip_token(edit: Edit, index: int, *, require_media: bool = False) -> str:
    """Identify one version of a take, including the media files from which it renders."""
    clip = edit["clips"][index]
    paths = [clip["source"], *(stem["source"] for stem in clip["stems"].values())]
    versions = {}
    for path in paths:
        try:
            versions[path] = stamped(path)
        except OSError:
            if require_media:
                raise Refusal("A source or stem of the shot is missing; restore it before repairing the dialogue.") from None
            versions[path] = None
    stamp = json.dumps([edit["fps"], clip, versions], sort_keys=True).encode()
    return hashlib.sha256(stamp).hexdigest()


def dialogue_slot(edit: Edit, shot: str) -> tuple[int, Source, int, str]:
    """Find a dialogue repair slot and fingerprint its current take and source files.

    The token travels with the footage while it is processed. A change to
    the target during processing invalidates the replacement. Changes to
    other shots can land independently.
    """
    index = next((i for i, clip in enumerate(edit["clips"]) if clip["id"] == shot), None)
    if index is None:
        raise Refusal(f"There is no shot {shot} in this edit.")
    clip = edit["clips"][index]
    info = usable(edit, index)
    if info.kind != "video" or clip["reverse"] or clip["speed"] != 1 or any(clip["hold"]):
        raise Refusal("Dialogue repair needs a video shot playing forward at normal speed without holds.")
    if info.sound and not clip["stems"] and clip["volume"] and lane_gain(edit, "footage"):
        raise Refusal("Separate and attach dialogue and effects stems first so the replacement can preserve the effects.")
    return index, info, timeline(edit).counts[index], clip_token(edit, index, require_media=True)


def dialogue_input(edit: Edit, a: argparse.Namespace) -> dict[str, Any]:
    """Export only the target shot's picture, on the edit's frame grid, and return its compare-and-swap token."""
    index, info, count, token = dialogue_slot(edit, a.shot)
    if a.at is not None and shot_at(edit, argparse.Namespace(time=a.at))["shot"]["id"] != a.shot:
        raise Refusal("The shot at that time changed. Check the timeline before repairing the dialogue.")
    clip = edit["clips"][index]
    reach = clip["out"] - clip["in"]
    late = float(1 / Fraction(info.rate)) + 0.001
    filters = (
        f"setpts='PTS-STARTPTS*lt(STARTPTS*TB,{late:.6f})',fps={edit['fps']}:start_time=0,"
        f"tpad=stop_mode=clone:stop={count},trim=end_frame={count}"
    )
    Path(a.file).parent.mkdir(parents=True, exist_ok=True)
    run([
        tool("ffmpeg"), "-nostdin", "-v", "error", "-xerror", "-n",
        "-ss", f"{clip['in']:.6f}", "-t", f"{reach:.6f}", "-i", clip["source"],
        "-map", "0:V:0", "-an", "-vf", filters, *FULL_ENCODER, "-movflags", "+faststart", a.file,
    ], capture=True)
    media = dialogue_picture(a.file)
    if media[0] != count or media[1] != rate_of(edit):
        raise Refusal("The exported shot did not fill its exact slot.")
    return {"shot": a.shot, "frames": count, "fps": edit["fps"], "token": token}


def dialogue_picture(path: str) -> tuple[int, Fraction, tuple[int, int]]:
    """Measure every decoded frame and verify its presentation time against the video's frame grid."""
    done = run([
        tool("ffprobe"), "-v", "error", "-select_streams", "V:0", "-show_frames",
        "-show_entries", "stream=avg_frame_rate,time_base,width,height:stream_side_data=rotation:frame=best_effort_timestamp",
        "-of", "json", str(Path(path).resolve()),
    ], check=False, capture=True)
    try:
        if done.returncode or done.stderr:
            raise ValueError("decode")
        report = json.loads(done.stdout)
        (stream,) = report["streams"]
        rate, tick = Fraction(stream["avg_frame_rate"]), Fraction(stream["time_base"])
        timestamps = [int(frame["best_effort_timestamp"]) for frame in report["frames"]]
        dimensions = int(stream["width"]), int(stream["height"])
        if not timestamps or rate <= 0 or tick <= 0 or min(dimensions) <= 0:
            raise ValueError("stream metadata")
    except (KeyError, TypeError, ValueError, ZeroDivisionError):
        raise Refusal("The dialogue repair video could not be decoded and measured.") from None
    if (abs(timestamps[0] * tick) > tick
            or any(abs((pts - timestamps[0]) * tick - frame / rate) > tick for frame, pts in enumerate(timestamps))):
        raise Refusal("The dialogue repair video has uneven frame timing.")
    if any(item.get("rotation", 0) for item in stream.get("side_data_list", [])):
        raise Refusal("The dialogue repair video has a display rotation.")
    return len(timestamps), rate, dimensions


def dialogue_replace(edit: Edit, a: argparse.Namespace) -> Told:
    """Install a validated, same-length take under the edit lock, keeping treatments and rebasing untouched stems."""
    index, info, count, token = dialogue_slot(edit, a.shot)
    if token != a.expect:
        raise Refusal(f"Shot {a.shot} changed while lip sync ran. Review the current shot before applying a new repair.")
    old = edit["clips"][index]
    rate = rate_of(edit)
    width, height = reversed(info.size) if turned(old["source"]) else info.size
    if dialogue_picture(a.file) != (count, rate, (width, height)):
        raise Refusal("The lip-sync video changed the shot's frame count, frame rate, or dimensions.")
    if abs(sound_length(a.audio) - samples(count, rate) / RATE) > 1 / RATE:
        raise Refusal("The new dialogue stem does not fill the shot's audio slot.")
    before = timeline(edit)
    clip = copy.deepcopy(old)
    clip.update(source=a.file, out=float(count / rate), **{"in": 0.0})
    for stem in clip["stems"].values():
        stem["offset"] += old["in"]
    gain = old["stems"].get("dialogue", {}).get("volume", 1.0)
    clip["stems"]["dialogue"] = {"source": a.audio, "offset": 0.0, "volume": gain}
    records = put_aside(old)
    records.append({"note": "Dialogue repair", "when": now()})
    clip.update(takes=records, take=len(records) - 1)
    edit["clips"][index] = clip
    after = timeline(edit)
    if before != after:
        raise Refusal("The replacement would move a cut on the timeline.")
    return Told(
        said(edit, index, f"takes {a.file} as take {clip['take']}, with take {old['take']} kept"),
        {"shot": clip["id"], "n": index + 1, "take": clip["take"], "previous_take": old["take"],
         "start": after.starts[index], "frames": count, "fps": edit["fps"], "kept_stems": sorted(set(old["stems"]) - {"dialogue"})},
    )


def take(edit: Edit, a: argparse.Namespace) -> str:
    """Make take K of clip N the active one, in the same slot: as long as the clip is now, so nothing after it moves.

    The take comes back with its source, in, stems, and treatments; its
    out is set to fill the slot (its in, for a take played backward), so a
    take that the slot outgrew is as long as the others were trimmed to.
    One whose source runs out first is shorter, and the sentence says so.
    """
    index = pick(edit, a.n)
    clip = edit["clips"][index]
    records = takes_of(clip)
    if not 0 <= a.k < len(records):
        raise Refusal(
            f"Clip {a.n} has takes 0 to {len(records) - 1}, not {a.k}."
            if len(records) > 1
            else f"Clip {a.n} has one take, take 0; replace it to make another."
        )
    if a.k == clip["take"]:
        raise Refusal(f"Take {a.k} is the one clip {a.n} plays already.")
    want = screen(clip)
    records = put_aside(clip)
    chosen = records[a.k]
    for key in MATERIAL:
        clip[key] = chosen.pop(key)
    clip.update(takes=records, take=a.k)
    info = known(edit, index)
    reach = (want - sum(clip["hold"])) * clip["speed"]
    if info.kind == "video" and reach > 0:
        if clip["reverse"]:
            clip["in"] = max(0.0, clip["out"] - reach)
        else:
            clip["out"] = min(info.length, clip["in"] + reach)
    elif reach > 0:
        clip["out"] = clip["in"] + reach
    sentence = f"plays take {a.k} ({clip['source']}) again"
    if screen(clip) < want - 1e-6:
        sentence += f", {num(want - screen(clip))} s shorter since that take runs out"
    return said(edit, index, sentence)


def given_stems(a: argparse.Namespace, against: str) -> dict[str, dict[str, Any]]:
    """The stems an option names (`--dialogue FILE`, `--effects FILE`, `--music FILE`), each at full volume and the `--offset` given.

    A stem is a sound file aligned to the clip's source, so the clip's in
    and out cut it as they cut the picture: WAV or MP3, at any rate, which
    the render takes to 48 kHz. One a few milliseconds longer or shorter
    than its source is cut or padded with silence at the clip's frames;
    one much shorter is refused, since its lines would not be the
    picture's.
    """
    info = source(against)
    stems: dict[str, dict[str, Any]] = {}
    offset = a.offset if getattr(a, "offset", None) is not None else 0.0
    for lane in STEMS:
        path = getattr(a, lane, None)
        if path is None:
            continue
        own = sound_length(path)
        if (
            info is not None
            and info.kind == "video"
            and own + 0.5 < info.length + offset
        ):
            raise Refusal(
                f"The {lane} stem {path} is {num(own)} s long and {against} {num(info.length)} s; "
                "a stem is separated from the whole chunk, so its lines would not be its picture's."
            )
        stems[lane] = {"source": path, "volume": 1.0, "offset": offset}
    return stems


def stems(edit: Edit, a: argparse.Namespace) -> str:
    """Give clips separated sound, or set or take off a stem, on the clips WHICH names or on every shot of a chunk.

    A clip with stems plays them in place of its own sound, each on its
    lane (`TRACKS`), so a dialogue stem pushes the music down as a laid
    voice does, and each lane is leveled for the whole edit (`lane`).
    Stems ride on the clip: a trim, a split, a move, or a slip takes them
    with the picture, and they spend none of the 26 sounds. Given to a
    chunk, they go on every take of its shots cut from the chunk's file,
    the active one or one put aside, since a stem only fits the file it
    was separated from; a redo of a shot keeps its own.
    """
    if (a.which is None) == (a.chunk is None):
        raise Refusal(
            "Name the clips: a number or range (stems 3 --dialogue FILE) or a chunk (stems --chunk c02 ...)."
        )
    told = [lane for lane in STEMS if getattr(a, lane) is not None]
    told += [lane for lane in STEMS if getattr(a, f"{lane}_volume") is not None]
    if not told and a.remove is None:
        raise Refusal(
            "Say what to set: --dialogue FILE, --effects FILE, --music FILE, a --*-volume, or --remove."
        )
    for lane in STEMS:
        value = getattr(a, f"{lane}_volume")
        if value is not None and not 0 <= value <= 4:
            raise Refusal(f"--{lane}-volume goes from 0 to 4, not {num(value)}.")
    if a.chunk is not None:
        chosen = [i for i, clip in enumerate(edit["clips"]) if clip["chunk"] == a.chunk]
        if not chosen:
            chunks = sorted({clip["chunk"] for clip in edit["clips"] if clip["chunk"]})
            raise Refusal(
                f"There is no chunk {a.chunk}; the edit has {', '.join(chunks) or 'none'}."
            )
        file = material(edit["clips"][chosen[0]], 0)["source"]
    else:
        chosen = which(edit, a.which)
        file = edit["clips"][chosen[0]]["source"]
    new = given_stems(a, file)
    skipped = []
    for index in chosen:
        clip = edit["clips"][index]
        ks = range(len(takes_of(clip))) if a.chunk is not None else [clip["take"]]
        if a.chunk is not None and material(clip, clip["take"])["source"] != file:
            skipped.append(index)
        for k in ks:
            if a.chunk is not None and material(clip, k)["source"] != file:
                continue
            held_stems = (
                clip["stems"] if k == clip["take"] else takes_of(clip)[k]["stems"]
            )
            if a.chunk is None and new and clip["source"] != file:
                raise Refusal(
                    f"Clips {a.which} are cut from more than one file; give stems to one file's clips at a time."
                )
            if a.remove in ("all", *STEMS):
                for lane in STEMS if a.remove == "all" else (a.remove,):
                    held_stems.pop(lane, None)
            for lane, stem in new.items():
                held_stems[lane] = copy.deepcopy(stem)
            for lane in STEMS:
                value = getattr(a, f"{lane}_volume")
                if value is not None:
                    if lane not in held_stems:
                        raise Refusal(f"Clip {index + 1} has no {lane} stem to level.")
                    held_stems[lane]["volume"] = value
    done = [i for i in chosen if i not in skipped]
    carried = sorted(edit["clips"][done[0]]["stems"]) if done else []
    sentence = f"{numbers(done)} now carry {' and '.join(carried) or 'no'} stems"
    if carried:
        sentence += " in place of their own sound"
    if skipped:
        one = len(skipped) == 1
        sentence += (
            f"; {numbers(skipped).lower()} {'plays' if one else 'play'} a take from another file "
            f"and {'keeps its' if one else 'keep their'} own, the stems going on "
            f"{'its' if one else 'their'} takes from this one"
        )
    return f"{sentence}; the edit is {length(edit)}."


def lane(edit: Edit, a: argparse.Namespace) -> str:
    """Level or mute one sound lane for the whole edit: the footage's own sound, the dialogue, the effects, or the music.

    A lane holds the stems of its name and the laid sounds of its kind
    (`KIND_LANE`); its level multiplies theirs at the last mix, so no
    piece is made again for it.
    """
    if a.volume is None and a.muted is None:
        raise Refusal(
            f"Say what to do with the {a.name} lane: --volume V, --mute, or --unmute."
        )
    if a.volume is not None and not 0 <= a.volume <= 4:
        raise Refusal(f"--volume goes from 0 to 4, not {num(a.volume)}.")
    level = edit.setdefault("lanes", {}).setdefault(
        a.name, {"volume": 1.0, "muted": False}
    )
    if a.volume is not None:
        level["volume"] = a.volume
    if a.muted is not None:
        level["muted"] = a.muted
    state = "muted" if level["muted"] else f"at {num(level['volume'])}"
    return f"The {a.name} lane is {state}; the edit is {length(edit)}."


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
    """Set the edit's size, as `WxH` or a shape `ASPECTS` names (`9:16`, `16:9`, `21:9`); every clip is framed to it again.

    Both sides are even, as 4:2:0 H.264 needs. A 21:9 frame is 1920x822:
    21:9 to within a tenth of a percent at the width of the 16:9 frame,
    where 1920x816, the nearest with both sides multiples of 16, is 40:17.
    """
    if a.size in ASPECTS:
        edit["size"] = list(ASPECTS[a.size])
    else:
        found = re.fullmatch(r"(\d+)x(\d+)", a.size.lower())
        if not found or min(int(found.group(1)), int(found.group(2))) < 16:
            names = ", ".join(ASPECTS)
            raise Refusal(
                f"{a.size!r} is not a size such as 1920x1080, or a shape: {names}."
            )
        edit["size"] = [int(found.group(1)) // 2 * 2, int(found.group(2)) // 2 * 2]
    width, height = edit["size"]
    return (
        f"The edit is now {width}x{height} ({aspect(width, height)}), every clip framed to it; "
        f"it is {length(edit)}."
    )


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


def eased(count: int) -> str:
    """The expression of a move's progress at input frame `in`, counted from 1: 0 to 1 over `count` frames, eased in and out, never at rest mid-way."""
    p = f"((in-1)/{max(1, count - 1)})"
    return f"(0.75*(0.5-0.5*cos(PI*{p}))+0.25*{p})"


def enlarged(z: str, left: str, top: str, interpolation: str) -> str:
    """The `perspective` filter that shows a part of the picture over the whole frame: `1/z` of its sides, its corner at `left`, `top`.

    Each is an expression of the frame number, the corner in fractions of
    the picture's sides, so the part moves between pixels as smoothly as on
    them, where a crop would step from one to the next.
    """
    x0, x1 = f"W*({left})", f"W*({left}+1/{z})"
    y0, y1 = f"H*({top})", f"H*({top}+1/{z})"
    return (
        f"perspective=x0={x0}:y0={y0}:x1={x1}:y1={y0}:x2={x0}:y2={y1}:x3={x1}:y3={y1}"
        f":interpolation={interpolation}:eval=frame"
    )


def pushed(clip: dict[str, Any], count: int) -> list[str]:
    """The filter that moves a clip's picture closer or farther over its `count` frames, none where it stands still.

    A push is how many times larger the picture ends than it starts, around
    the point the zoom is placed by (`framing`): above 1 it grows from the
    clip's framing, and below 1 it shrinks to it, so neither ever shows past
    the picture's edge. It is a move of the picture and not of a camera, with
    nothing behind sliding against what is in front. The frames held at a
    clip's ends move with the rest, so a still picture can be pushed too.
    """
    if clip["push"] == 1:
        return []
    start, end = push_ends(clip["push"])
    z = f"({start:g}+{end - start:g}*{eased(count)})"
    return [enlarged(z, *(f"{clip[side]:g}*(1-1/{z})" for side in ("x", "y")), "cubic")]


def push_ends(push: float) -> tuple[float, float]:
    """How many times larger than its framing a pushed clip is shown at its first frame and at its last."""
    return (1.0, push) if push > 1 else (1 / push, 1.0)


def grown(push: float, at: float) -> float:
    """How many times larger than its framing a pushed clip is shown at `at` of its frames, 0 to 1, as `eased` moves it."""
    start, end = push_ends(push)
    return start + (end - start) * (0.75 * (0.5 - 0.5 * math.cos(math.pi * at)) + 0.25 * at)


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


def stamped(path: str) -> Any:
    """What says which version of a file a piece was made from: its size and modification time, or `black`; `OSError` where it is gone."""
    if path == "black":
        return "black"
    stat = Path(path).stat()
    return [stat.st_size, stat.st_mtime_ns]


def silence(count: int) -> str:
    """A filter source of `count` samples of stereo silence."""
    return f"anullsrc=r={RATE}:cl=stereo,atrim=end_sample={count}"


def text_name(text: str) -> str:
    """The name of the file a clip's text is kept in beside the pieces, from a hash of the text."""
    return f"text-{hashlib.sha1(text.encode()).hexdigest()[:12]}.txt"


def samples(count: int, rate: Fraction) -> int:
    """The sound samples `count` frames last."""
    return round(count * RATE / rate)


def samples_of(seconds: float) -> int:
    """The sound samples `seconds` last."""
    return round(seconds * RATE)


class Cutter:
    """The commands that make one edit's pieces at one tier, and the names those pieces are kept under.

    A piece's sound is four tracks of the same length, one a lane
    (`TRACKS`): the footage's own sound, and the dialogue, effects, and
    music stems. Joined by copy they stay four, so the last mix levels
    each lane, and keys the music's dip on the dialogue, without making a
    piece again; a clip without stems has its own sound on the first and
    silence on the rest.
    """

    def __init__(self, edit: Edit, folder: Path, name: str) -> None:
        self.edit = edit
        self.folder = folder / "pieces"
        self.tier = tier(edit, name)
        self.rate = rate_of(edit)

    def key(self, piece: tuple[Part, ...]) -> str:
        """A piece's file stem: the tier and a hash of everything that makes the piece.

        A push is hashed only where a clip has one, so a piece made before
        there were any keeps its name.
        """
        clips = self.edit["clips"]
        fade_in, fade_out = fades(self.edit)
        made = []
        for index, start, end in piece:
            clip = clips[index]
            fields = {k: clip[k] for k in MADE_BY if k != "push" or clip[k] != 1}
            stamp = [stamped(clip["source"])]
            for lane_, stem in sorted(clip["stems"].items()):
                stamp.append([lane_, stem, stamped(stem["source"])])
            drawn = [
                fade_in if index == 0 else 0.0,
                fade_out if index == len(clips) - 1 else 0.0,
            ]
            # The zero is a field no piece varies, kept because every piece already made is named by a hash over it
            made.append([fields, stamp, start, end, drawn, 0])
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
        steps += ["setpts=PTS-STARTPTS", *pushed(clip, whole)]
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
        steps += [
            f"trim=start_frame={start}:end_frame={end}",
            "setpts=PTS-STARTPTS",
            TAGGED,
        ]
        chains = [f"{source_pad}{','.join(steps)}[v{tag}]"]
        if not sound:
            return inputs, chains
        first, last = samples(start, rate), samples(end, rate)
        heard: dict[str, str] = {}
        if info.sound and not clip["stems"]:
            heard["footage"] = self.heard(f"[{slot}:a]", clip, part, clip["volume"])
        for lane_, stem in sorted(clip["stems"].items()):
            begin = clip["in"] + stem["offset"]
            heard[lane_] = self.heard(
                f"[{slot + inputs.count('-i')}:a]",
                clip,
                part,
                clip["volume"] * stem["volume"],
                samples_of(max(0.0, -begin)),
            )
            inputs += [
                "-ss",
                f"{max(0.0, begin):.6f}",
                "-t",
                f"{reach + min(0.0, begin):.6f}",
                "-i",
                stem["source"],
            ]
        for lane_, track in TRACKS.items():
            chains.append(f"{heard.get(lane_, silence(last - first))}[{track}{tag}]")
        return inputs, chains

    def heard(
        self, pad: str, clip: dict[str, Any], part: Part, gain: float, lead: int = 0
    ) -> str:
        """The chain that plays a clip's sound from `pad` as its picture plays: sped, reversed, held, faded at its ends, and cut to the part.

        `pad` is the clip's own sound or a stem, read from the clip's in;
        `lead` is the samples of silence before a stem that starts after
        the clip's in. The sound is padded or cut to exactly the frames the
        picture moves, so a stem a few milliseconds longer or shorter than
        its source neither drifts nor fails.
        """
        _, start, end = part
        rate = self.rate
        head, count, tail = frames(clip, rate)
        moved = samples(count, rate)
        steps = [
            f"{pad}aresample={RATE}:async=1:first_pts=0",
            "aformat=channel_layouts=stereo",
            *([f"adelay=delays={lead}S:all=1"] if lead else []),
            *tempo(clip["speed"]),
            *(["areverse"] if clip["reverse"] else []),
            f"apad=whole_len={moved}",
            f"atrim=end_sample={moved}",
            "afade=t=in:d=0.03",
            f"afade=t=out:st={max(0.0, moved / RATE - 0.03):.6f}:d=0.03",
        ]
        if head:
            steps.append(f"adelay=delays={samples(head, rate)}S:all=1")
        steps += [
            f"volume={gain:g}",
            f"apad=whole_len={samples(head + count + tail, rate)}",
            f"atrim=start_sample={samples(start, rate)}:end_sample={samples(end, rate)}",
            "asetpts=PTS-STARTPTS",
        ]
        return f"{steps[0]},{','.join(steps[1:])}"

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
            # Some FFmpeg versions drop the nominal rate through the treatment chain.
            chains.append(
                f"[v0]fps={self.rate}[fixed0];[v1]fps={self.rate}[fixed1];"
                f"[fixed0][fixed1]xfade=transition=fade:duration={float(count / self.rate):.6f}:offset=0,"
                f"tpad=stop_mode=clone:stop=1,trim=end_frame={count}[v]"
            )
            length_ = samples(count, self.rate)
            for track in TRACKS.values():
                chains.append(
                    f"[{track}0][{track}1]acrossfade=ns={length_},apad=whole_len={length_},"
                    f"atrim=end_sample={length_}[{track}]"
                )
        tracks = [arg for track in TRACKS.values() for arg in ("-map", f"[{track}]")]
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
            *tracks,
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
    """The last mix of clips `first` to `last`: the laid sounds' inputs, the chains, the stretch's length, and whether anything sounds.

    The joined pieces bring a track for each lane (`TRACKS`): the
    footage's own sound, and the dialogue, effects, and music stems. Each
    laid sound joins the lane of its kind (`KIND_LANE`), faded into its
    own end or the edit's, whichever is first, cut where the stretch ends,
    and delayed to its time in the stretch; one that started before the
    stretch is cut to it. Each lane is then leveled for the whole edit
    (`lane_gain`), and the music lane is pushed down by the dialogue lane,
    stems and laid voices alike, as it is leveled, so a muted dialogue
    pushes nothing down. The mix runs until every input ends, which is the
    stretch's length, since the pieces' sound is exactly that long and no
    laid sound runs past it; `amix` told to end with its first input
    instead ends where that input's frames happen to arrive, which the
    copied picture read from the same file moves, short of the picture.
    """
    line, rate = timeline(edit), rate_of(edit)
    begin = line.starts[first] / rate
    total = float((line.starts[last] + line.counts[last]) / rate - begin)
    inputs: list[str] = []
    chains: list[str] = []
    pads = {lane_: [f"[0:a:{n}]"] for n, lane_ in enumerate(TRACKS)}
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
        pads[KIND_LANE[sound["as"]]].append(f"[s{slot}]")
    clips = edit["clips"][first : last + 1]
    spoken = len(pads["dialogue"]) > 1 or any("dialogue" in c["stems"] for c in clips)
    scored = len(pads["music"]) > 1 or any("music" in c["stems"] for c in clips)
    for lane_, lane_pads in pads.items():
        mixed = (
            f"amix=inputs={len(lane_pads)}:normalize=0"
            if len(lane_pads) > 1
            else "acopy"
        )
        chains.append(
            f"{''.join(lane_pads)}{mixed},volume={lane_gain(edit, lane_):g}[{lane_}]"
        )
    mixed_lanes = [f"[{lane_}]" for lane_ in TRACKS]
    if spoken and scored:
        chains.append("[dialogue]asplit[spoken][key];[key]apad[keyed]")
        chains.append(f"[music][keyed]{DUCK}[ducked]")
        mixed_lanes = ["[footage]", "[spoken]", "[effects]", "[ducked]"]
    faded = []
    fade_in, fade_out = fades(edit)
    if first == 0 and fade_in:
        faded.append(f"afade=t=in:d={fade_in:g}")
    if last == len(edit["clips"]) - 1 and fade_out:
        faded.append(f"afade=t=out:st={max(0.0, total - fade_out):.6f}:d={fade_out:g}")
    mixed = f"amix=inputs={len(mixed_lanes)}:normalize=0"
    chains.append(f"{''.join(mixed_lanes)}{','.join([mixed, *faded])}[mix]")
    sounds = (
        any(len(lane_pads) > 1 for lane_pads in pads.values())
        or any(clip["stems"] for clip in clips)
        or any(known(edit, index).sound for index in range(first, last + 1))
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
    if (first, last) == (0, len(edit["clips"]) - 1):
        made_as(folder, edit, "glimpse")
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
    made_as(folder, edit, "full")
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
    """Make the glimpse current, then one picture of every clip's first and last frame in rows of four, each labeled with its clip's number and second."""
    glimpse(edit, folder, None, estimate=False)
    line, rate, video = timeline(edit), rate_of(edit), str(glimpse_of(rendered(folder)))
    frames = []
    for number, (start, count) in enumerate(zip(line.starts, line.counts), start=1):
        for frame in (start, start + count - 1):
            at = math.floor(float(frame / rate) * 1000) / 1000
            frames.append((video, at, f"{number}  {at:g}"))
    labeled_grid(frames, folder / "frames.jpg", 320)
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


def aspect(width: int, height: int) -> str:
    """A frame's shape by name: the `ASPECTS` name within 2 % of it, else its ratio in lowest terms.

    2560x1080, sold as 21:9 though it is 64:27, is named 21:9 with
    1920x822, the even size closest to 21:9 at 1920 wide.
    """
    for name, (w, h) in ASPECTS.items():
        if abs(width * h / (height * w) - 1) < 0.02:
            return name
    common = math.gcd(width, height)
    return f"{width // common}:{height // common}"


def fingerprint(edit: Edit, name: str) -> str | None:
    """What a render of the whole edit at tier `name` is made of, as a hash: its pieces' names, its laid sounds' files, its lanes, and its fades; nothing where a file is gone."""
    if not edit["clips"]:
        return None
    cutter = Cutter(edit, Path("."), name)
    try:
        pieces = [cutter.key(piece) for piece in plan(edit, 0, len(edit["clips"]) - 1)]
        laid_ = [[sound, stamped(sound["source"])] for sound in edit["sounds"]]
    except OSError:
        return None
    whole = [pieces, laid_, lanes_of(edit), fades(edit)]
    return hashlib.sha1(json.dumps(whole, sort_keys=True).encode()).hexdigest()


def made_as(folder: Path, edit: Edit, name: str) -> None:
    """Keep what the whole edit's render at tier `name` was made of (`fingerprint`), so the timeline can say whether it is current."""
    path = folder / "made.json"
    kept = load_json(path) if path.exists() else {}
    kept[name] = fingerprint(edit, name)
    store(path, kept)


def shot_entry(edit: Edit, index: int, line: Timeline) -> dict[str, Any]:
    """One clip as the timeline file and `at` describe it: where it plays in frames, what it is cut from in seconds, its takes, and its stems."""
    clip = edit["clips"][index]
    try:
        info = source(clip["source"])
    except Refusal:
        info = None
    room: list[float | None] = [None, None]
    if info is not None:
        room = [None if h is None else round(h, 3) for h in handles(clip, info)]
    return {
        "id": clip["id"],
        "n": index + 1,
        "label": clip["shot"],
        "chunk": clip["chunk"],
        "start": line.starts[index],
        "frames": line.counts[index],
        "source": clip["source"],
        "in": round(clip["in"], 4),
        "out": round(clip["out"], 4),
        "handles": room,
        "dissolve": line.mixes[index],
        "text": clip["text"],
        "note": clip["note"],
        "takes": [
            {
                "k": k,
                "note": record["note"],
                "when": record["when"],
                "source": material(clip, k)["source"],
            }
            for k, record in enumerate(takes_of(clip))
        ],
        "active": clip["take"],
        "stems": {lane_: lane_ in clip["stems"] for lane_ in STEMS},
    }


class Heard(NamedTuple):
    """The stretch of a file a stretch of sound on the timeline plays: from `begin` for `seconds`, as `count` bars, backward where `reverse`; silent `before` and `after` bars where the clip holds."""

    path: str
    begin: float
    seconds: float
    count: int
    reverse: bool = False
    before: int = 0
    after: int = 0


def peaks(heard: Heard) -> list[int]:
    """The loudest moment of each of `heard.count` equal stretches of what `heard` plays, from 0, silence, to 100, full scale.

    FFmpeg's `astats` prints each stretch's peak over its channels, read at
    `BAR_RATE`; the list is padded with silence or cut to its count, so a
    file a little shorter than its stretch still fills it. A file with no
    sound, or one that is gone, is all silence.
    """
    samples = max(1, math.ceil(heard.seconds * BAR_RATE / max(1, heard.count)))
    chain = f"aresample={BAR_RATE},asetnsamples=n={samples}:p=0,astats=metadata=1:reset=1,ametadata=mode=print:key={PEAK_KEY}:file=-"
    done = subprocess.run(
        [tool("ffmpeg"), "-nostdin", "-v", "error", "-ss", f"{heard.begin:.6f}", "-t", f"{heard.seconds:.6f}", "-i", heard.path,
         "-map", "0:a:0", "-af", chain, "-f", "null", "-"],
        capture_output=True, text=True, check=False,
    )
    bars = []
    for row in done.stdout.splitlines():
        _, found, level = row.partition(f"{PEAK_KEY}=")
        if not found:
            continue
        try:
            decibels = float(level)
        except ValueError:
            continue
        # A silent stretch's peak is minus infinity, which the power turns into nothing; `nan` is no measurement
        bars.append(0 if math.isnan(decibels) else round(100 * min(1.0, 10 ** (decibels / 20))))
    bars = (bars + [0] * heard.count)[: heard.count]
    if heard.reverse:
        bars.reverse()
    return [0] * heard.before + bars + [0] * heard.after


def lane_bars(folder: Path, wanted: list[Heard | None]) -> list[list[int] | None]:
    """The bars of each stretch `wanted` names (`peaks`), measured at once where `bars.json` does not keep them already.

    A stretch is kept under its file's version (`stamped`) and where and how
    it plays, so a note that changes one shot's stems measures that shot's
    alone; what no stretch names any more is dropped from the file.
    """
    kept_path = folder / "bars.json"
    try:
        kept = load_json(kept_path) if kept_path.exists() else {}
    except ValueError:
        kept = {}
    keys: list[str | None] = []
    for heard in wanted:
        try:
            keys.append(None if heard is None else hashlib.sha1(json.dumps([*heard, stamped(heard.path)]).encode()).hexdigest())
        except OSError:
            keys.append(None)
    missing = {key: heard for key, heard in zip(keys, wanted) if key is not None and heard is not None and key not in kept}
    with ThreadPoolExecutor() as pool:
        measured = dict(zip(missing, pool.map(peaks, missing.values())))
    fresh = {key: kept.get(key, measured.get(key)) for key in keys if key is not None}
    if fresh != kept:
        store(kept_path, fresh)
    return [None if key is None else fresh[key] for key in keys]


def bar_count(seconds: float) -> int:
    """How many bars `seconds` of sound is drawn in."""
    return round(seconds * BARS_PER_SECOND)


def clip_heard(clip: dict[str, Any], path: str, offset: float) -> Heard:
    """What a clip plays of a file whose sound starts `offset` seconds into the clip's source: from the clip's in to its out, silent through its holds."""
    begin = clip["in"] + offset
    played = clip["out"] - clip["in"] + min(0.0, begin)
    head, tail = (bar_count(held) for held in clip["hold"])
    return Heard(path, max(0.0, begin), played, bar_count(moving(clip)), clip["reverse"], head, tail)


def audio_entries(edit: Edit, line: Timeline, folder: Path) -> list[dict[str, Any]]:
    """Every stretch of sound on the timeline, in frames, in its lane, with its own bars: each clip's stems or its own sound, then the laid sounds.

    A clip's stretch is silent through its holds and plays its file from the
    clip's in (a stem's from its offset past it), backward where the clip
    is; a laid sound plays its file from its `from`, less what falls before
    the edit's start. `bars` is `BARS_PER_SECOND` numbers a second of the
    stretch on screen, each its loudest moment from 0 to 100 (`peaks`).
    """
    rate = rate_of(edit)
    found: list[dict[str, Any]] = []
    wanted: list[Heard | None] = []
    for index, clip in enumerate(edit["clips"]):
        at = {
            "start": line.starts[index],
            "frames": line.counts[index],
            "shot": clip["id"],
        }
        for lane_, stem in sorted(clip["stems"].items()):
            found.append(
                {"lane": lane_, **at, "volume": clip["volume"] * stem["volume"]}
            )
            wanted.append(clip_heard(clip, stem["source"], stem["offset"]))
        try:
            own = not clip["stems"] and bool(
                (info := source(clip["source"])) and info.sound
            )
        except Refusal:
            own = False
        if own:
            found.append({"lane": "footage", **at, "volume": clip["volume"]})
            wanted.append(clip_heard(clip, clip["source"], 0.0))
    for letter, sound in enumerate(edit["sounds"]):
        try:
            start, heard_for = audible(edit, sound, line)
            early = max(0.0, -sound_start(edit, sound, line))
            wanted.append(Heard(sound["source"], sound["from"] + early, heard_for, bar_count(heard_for)))
        except Refusal:
            start, heard_for = max(0.0, sound_start(edit, sound, line)), 0.0
            wanted.append(None)
        found.append(
            {
                "lane": KIND_LANE[sound["as"]],
                "start": round(start * rate),
                "frames": round(heard_for * rate),
                "shot": sound["clip"],
                "volume": sound["volume"],
                "sound": chr(ord("A") + letter),
                "source": sound["source"],
            }
        )
    for entry, bars in zip(found, lane_bars(folder, wanted)):
        if bars:
            entry["bars"] = bars
    return found


def timeline_json(edit: Edit, folder: Path) -> dict[str, Any]:
    """The edit as a page draws it: `schema` 1, screen positions in frames, source positions in seconds, and whether the renders are current.

    It is derived from `edit.json`, which stays the edit's only truth,
    and written beside it after every command (`publish`). `current` says
    whether the full render on disk was made from the edit as it now
    stands (`fingerprint`), so a page can tell a stale movie; `history` is
    how many changes `undo` can take back.
    """
    line, rate = timeline(edit), rate_of(edit)
    width, height = edit["size"]
    kept = load_json(folder / "made.json") if (folder / "made.json").exists() else {}
    out, small = rendered(folder), glimpse_of(rendered(folder))
    current = {
        name: path.exists()
        and kept.get(name) is not None
        and kept.get(name) == fingerprint(edit, name)
        for name, path in (("full", out), ("glimpse", small))
    }
    return {
        "schema": 1,
        "edit": folder.name,
        "render": str(out),
        "rendered": out.exists(),
        "current": current["full"],
        "glimpse": str(small),
        "glimpse_current": current["glimpse"],
        "fps": edit["fps"],
        "size": [width, height],
        "aspect": aspect(width, height),
        "seconds": round(float(line.total / rate), 3),
        "frames": line.total,
        "fade": list(fades(edit)),
        "shots": [shot_entry(edit, index, line) for index in range(len(edit["clips"]))],
        "audio": audio_entries(edit, line, folder),
        "lanes": lanes_of(edit),
        "history": len(list((folder / "history").glob("*.json"))),
    }


def publish(folder: Path, edit: Edit) -> dict[str, Any]:
    """Write `timeline.json` for the edit as it stands, whole or not at all, and return it."""
    found = timeline_json(edit, folder)
    store(folder / "timeline.json", found)
    return found


def shot_at(edit: Edit, a: argparse.Namespace) -> dict[str, Any]:
    """The clip that plays at a time in the edit, and its neighbors: the frame at the time belongs to the clip whose start is the last at or before it.

    A time on a cut is the later clip's first frame, and in a dissolve
    the clip dissolving in, since it starts there.
    """
    line, rate = timeline(edit), rate_of(edit)
    frame = math.floor(a.time * rate + 1e-6)
    if not edit["clips"] or frame >= line.total:
        raise Refusal(
            f"The edit is {length(edit)} long, so nothing plays at {clock(a.time)}."
        )
    index = max(i for i, start in enumerate(line.starts) if start <= frame)
    shot = shot_entry(edit, index, line)
    shot["seconds"] = [
        round(float(shot["start"] / rate), 3),
        round(float((shot["start"] + shot["frames"]) / rate), 3),
    ]
    shot["stems"] = copy.deepcopy(edit["clips"][index]["stems"])
    ids = [clip["id"] for clip in edit["clips"]]
    return {
        "at": round(a.time, 3),
        "frame": frame,
        "shot": shot,
        "previous": ids[index - 1] if index else None,
        "next": ids[index + 1] if index + 1 < len(ids) else None,
    }


def played(clip: dict[str, Any], info: Source) -> tuple[int, int]:
    """The source frames a clip shows first and last, as it plays: the first at or after its in, and the last before its out."""
    rate = Fraction(info.rate)
    low = math.ceil(clip["in"] * rate - 1e-6)
    high = max(low, math.ceil(clip["out"] * rate - 1e-6) - 1)
    return (high, low) if clip["reverse"] else (low, high)


def read_from(frame: int, rate: Fraction) -> tuple[list[str], float]:
    """The seek that reads a source from frame `frame`, and the second, after it, the frame's trim starts at.

    The seek lands a second early and the trim takes the first frame at
    or after half a frame before the one asked, so the frame is the one
    asked whichever way the container rounded its time.
    """
    exact = float(frame / rate)
    coarse = max(0.0, exact - 1)
    return ["-ss", f"{coarse:.6f}"], max(0.0, exact - coarse - float(1 / rate) / 2)


def grab(path: str, frame: int, info: Source, out: Path) -> str:
    """Write one frame of a source, at its own size, as an RGB PNG read by its own matrix; a picture is its one frame."""
    seek: list[str] = []
    picked = "trim=end_frame=1"
    if info.kind == "video":
        seek, start = read_from(frame, Fraction(info.rate))
        picked = f"trim=start={start:.6f},trim=end_frame=1"
    run(
        [tool("ffmpeg"), "-y", "-v", "error", *seek, "-i", path]
        + ["-vf", f"{picked},scale=in_color_matrix={info.matrix},format=rgb24"]
        + ["-frames:v", "1", str(out)],
        capture=True,
    )
    return str(out)


def last_lit(path: str, low: int, high: int, info: Source) -> int:
    """The last frame from `low` to `high` that is not black, looked for in the last two seconds; `high` where all of them are.

    A generated shot often fades out, and a frame of black is no
    reference for the next shot. Black is a mean under 24 of 255 in a
    16 by 16 gray: video black is 16.
    """
    rate = Fraction(info.rate)
    first = max(low, high - math.ceil(2 * rate) + 1)
    seek, start = read_from(first, rate)
    count = high - first + 1
    done = subprocess.run(
        [tool("ffmpeg"), "-v", "error", *seek, "-i", path]
        + [
            "-vf",
            f"trim=start={start:.6f},setpts=PTS-STARTPTS,trim=end_frame={count},scale=16:16,format=gray",
        ]
        # CFR output can duplicate a frame after the seek, putting the anchor into the next shot.
        + ["-fps_mode", "passthrough", "-frames:v", str(count), "-f", "rawvideo", "-"],
        capture_output=True,
        check=False,
    )
    pixels = done.stdout
    means = [sum(pixels[i : i + 256]) / 256 for i in range(0, len(pixels) - 255, 256)]
    lit = [n for n, mean in enumerate(means) if mean >= 24]
    return first + lit[-1] if lit else high


def cut_out(edit: Edit, folder: Path, a: argparse.Namespace) -> dict[str, Any]:
    """Write what a video model needs to make clip N again, under `shots/<id>/`, exact to the frame.

    `clip.mp4` is the clip's stretch of its source, from the first frame
    it shows to the last, with `--pad` seconds more on each side where the
    source has them (the pad used is said), at the source's size and
    rate, picture and sound; a dialogue stem is cut beside it as
    `dialogue.wav`. `first.png` and `last.png` are the clip's first frame
    and its last that is not black (`last_lit`), and `previous.png` and
    `next.png` the neighbors' frames at the cuts, all as they play (a
    clip played backward shows its source's last frame first), at their
    sources' own size, with none of the edit's treatments: those stay
    the edit's, put on whatever take comes back.
    """
    index = pick(edit, a.n)
    clip = edit["clips"][index]
    info = usable(edit, index)
    if info.kind != "video":
        raise Refusal(
            f"Clip {a.n} is {'black' if info.kind == 'black' else 'a picture'}; there is no shot to make again."
        )
    if a.pad < 0:
        raise Refusal(f"--pad is seconds, not {num(a.pad)}.")
    rate = Fraction(info.rate)
    shown_first, shown_last = played(clip, info)
    low, high = sorted((shown_first, shown_last))
    whole = math.floor(info.length * rate + 1e-6)
    pad = round(a.pad * rate)
    head, tail = min(pad, low), max(0, min(pad, whole - 1 - high))
    start, count = low - head, high + tail - low + head + 1
    out = folder / "shots" / clip["id"]
    out.mkdir(parents=True, exist_ok=True)
    seek, trimmed = read_from(start, rate)
    span = float(count / rate)
    graph = (
        f"[0:v]trim=start={trimmed:.6f},setpts=PTS-STARTPTS,trim=end_frame={count}[v]"
    )
    maps = ["-map", "[v]"]
    if info.sound:
        exact = float(start / rate) - float(seek[1])
        graph += f";[0:a]atrim=start={exact:.6f},asetpts=PTS-STARTPTS,atrim=duration={span:.6f}[a]"
        maps += ["-map", "[a]", "-c:a", "aac", "-b:a", "256k"]
    run(
        [
            tool("ffmpeg"),
            "-y",
            "-v",
            "error",
            *seek,
            "-i",
            clip["source"],
            "-filter_complex",
            graph,
        ]
        + [*maps, *FULL_ENCODER, "-movflags", "+faststart", str(out / "clip.mp4")],
        capture=True,
    )
    found: dict[str, Any] = {
        "edit": folder.name,
        "shot": clip["id"],
        "n": index + 1,
        "label": clip["shot"],
        "chunk": clip["chunk"],
        "folder": str(out),
        "clip": str(out / "clip.mp4"),
        "first": grab(clip["source"], shown_first, info, out / "first.png"),
        "last": grab(
            clip["source"],
            shown_last
            if clip["reverse"]
            else last_lit(clip["source"], low, high, info),
            info,
            out / "last.png",
        ),
        "previous": None,
        "next": None,
        "dialogue": None,
        "seconds": round(float(timeline(edit).counts[index] / rate_of(edit)), 4),
        "source_seconds": round(float((high - low + 1) / rate), 4),
        "starts_at": round(float(head / rate), 4),
        "pad": [round(float(head / rate), 4), round(float(tail / rate), 4)],
        "frames": count,
        "fps": rate_text(info.rate),
        "size": list(info.size),
        "token": clip_token(edit, index),
    }
    for side, other in (("previous", index - 1), ("next", index + 1)):
        if not 0 <= other < len(edit["clips"]):
            continue
        neighbor = usable(edit, other)
        if neighbor.kind == "black":
            continue
        frame = (
            played(edit["clips"][other], neighbor)[0 if side == "next" else 1]
            if neighbor.kind == "video"
            else 0
        )
        found[side] = grab(
            edit["clips"][other]["source"], frame, neighbor, out / f"{side}.png"
        )
    spoken = clip["stems"].get("dialogue")
    if spoken:
        begin = float(start / rate) + spoken["offset"]
        run(
            [
                tool("ffmpeg"),
                "-y",
                "-v",
                "error",
                "-ss",
                f"{max(0.0, begin):.6f}",
                "-i",
                spoken["source"],
            ]
            + [
                "-af",
                f"adelay=delays={samples_of(max(0.0, -begin))}S:all=1,apad,atrim=duration={span:.6f}",
            ]
            + ["-ar", str(RATE), "-c:a", "pcm_s16le", str(out / "dialogue.wav")],
            capture=True,
        )
        found["dialogue"] = str(out / "dialogue.wav")
    return found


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
    v.add_argument(
        "--shots", action="store_true", help="one chunk, a clip for each of its shots"
    )
    v.add_argument("--expect", help="with --shots: the planned shot starts, 0,4,9.5")
    v.add_argument("--chunk", help="with --shots: the chunk's label")
    v.add_argument(
        "--scene",
        type=finite,
        default=0.3,
        help="with --shots: the scene score of a cut",
    )
    v = verbs.add_parser("show", help="the table")
    v.add_argument("--json", action="store_true", help="the timeline file instead")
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
        "replace",
        help="a new take in the same place for the same length, the old one kept",
    )
    v.add_argument("n", type=int)
    v.add_argument("file")
    v.add_argument("--in", dest="cut_in", type=finite)
    v.add_argument("--out", dest="cut_out", type=finite)
    v.add_argument("--note", help="the new take's note")
    v.add_argument("--keep-dialogue", action="store_true")
    v.add_argument("--expect-shot", help="replace this shot id if its take still matches --expect")
    v.add_argument("--expect", help="the take token returned when the shot was exported")
    for name in STEMS:
        v.add_argument(f"--{name}", metavar="FILE")
    v = verbs.add_parser("take", help="make take K of clip N the one it plays")
    v.add_argument("n", type=int)
    v.add_argument("k", type=int)
    v = verbs.add_parser(
        "stems", help="separated sound on clips, or on a chunk's shots"
    )
    v.add_argument("which", nargs="?")
    v.add_argument("--chunk")
    for name in STEMS:
        v.add_argument(f"--{name}", metavar="FILE")
        v.add_argument(f"--{name}-volume", type=finite)
    v.add_argument("--offset", type=finite, help="stem seconds less source seconds")
    v.add_argument("--remove", choices=[*STEMS, "all"])
    v = verbs.add_parser("lane", help="level or mute a sound lane for the whole edit")
    v.add_argument("name", choices=list(LANES))
    v.add_argument("--volume", type=finite)
    v.add_argument("--mute", dest="muted", action="store_true", default=None)
    v.add_argument("--unmute", dest="muted", action="store_false")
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
    v = verbs.add_parser("size", help="the edit's size, WxH, or 9:16, 16:9, or 21:9")
    v.add_argument("size")
    v = verbs.add_parser(
        "at", help="the shot that plays at a time, 43, 0:43, or 0:43.2"
    )
    v.add_argument("time", type=moment)
    v = verbs.add_parser("shot", help="cut out clip N and its frames to make it again")
    v.add_argument("n", type=int)
    v.add_argument("--pad", type=finite, default=0.0)
    v = verbs.add_parser("dialogue-input", help="export a shot's picture and the token for a dialogue repair")
    v.add_argument("shot")
    v.add_argument("file")
    v.add_argument("--at", type=moment)
    v = verbs.add_parser("dialogue-replace", help="install a dialogue repair as a reversible take")
    v.add_argument("shot")
    v.add_argument("file")
    v.add_argument("audio")
    v.add_argument("--expect", required=True)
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
    "dialogue-replace": dialogue_replace,
    "take": take,
    "stems": stems,
    "lane": lane,
    "set": set_clips,
    "sound": lay,
    "fade": fade,
    "size": size,
}


def change(edit: Edit, a: argparse.Namespace) -> str | Told:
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
        edit = upgraded(load_json(stored))
        probe_sources(edit)
    if a.verb in CHANGES:
        work = copy.deepcopy(edit) if edit is not None else start_edit(a.files[0])
        told = change(work, a)
        if edit is not None:
            remember(folder, edit)
        write(folder, work)
        publish(folder, work)
        print(told.sentence if isinstance(told, Told) else told)
        print(table(work, name))
        if isinstance(told, Told):
            print(json.dumps({**told.report, "edit": name}))
        return
    assert edit is not None
    if a.verb == "show":
        if a.json:
            print(json.dumps(publish(folder, edit)))
        else:
            print(table(edit, name))
    elif a.verb == "undo":
        edit = upgraded(undo(folder))
        publish(folder, edit)
        print(f"The last change is taken back; the edit is {length(edit)}.")
        print(table(edit, name))
    elif a.verb == "at":
        print(json.dumps({"edit": name, **shot_at(edit, a)}))
    elif a.verb == "dialogue-input":
        print(json.dumps({"edit": name, **dialogue_input(edit, a)}))
    else:
        done = {
            "glimpse": lambda: glimpse(edit, folder, a.clips),
            "render": lambda: render(edit, folder),
            "sheet": lambda: sheet(edit, folder),
            "still": lambda: still(edit, folder, a),
            "shot": lambda: cut_out(edit, folder, a),
        }[a.verb]()
        publish(folder, edit)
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
        if a.verb in ("show", "at"):
            act(name, a)
        else:
            with held(EDITS / name):
                act(name, a)
    except Refusal as refusal:
        print(refusal, file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
