# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Run one of the mappings on a picture, a video, or a sound, with the same knobs on both sides.

    moody-sound apply                                  the mappings that can be run, a line each
    moody-sound apply MAP                              one of them, with its knobs
    moody-sound apply MAP IN OUT [--KNOB VALUE ...] [--with SECOND]
    moody-sound apply MAP IN OUT --both [OTHER]        the sound and the picture, by the same knobs

MAP is a mapping's number or its name (`21` or `comb`); `moody-sound
maps 21` says what it is for. What IN is decides the side: a WAV or another
sound takes the sound side, a picture or a video the picture side. OUT's
ending says what to write; a video keeps its own sound.

`--both` does the two at once. The other side's input is OTHER, or for a
video its own sound, or else a test signal (a 500 Hz tone in steps, a card of
stripes, a gray ramp, and colors). Its result is written beside OUT under the
same name, as `.wav` or `.png`.

A length along a row is in pixels, and a pixel stands for
`--samples-per-pixel` samples (6, so a 16-pixel stripe is a 500 Hz tone at
48 kHz). A length in time is in seconds on both sides. Mappings that add or
scale light work in linear light and are written as sRGB. A mapping that acts
across frames needs a video.

Where a mapping takes a second input (`sum`, `mix`, `duck`, `null`), `--with`
names it: the same kind as IN, fitted to its size. With `--both` it is given
for IN's side, and the other side uses its own test signal as the second.
"""

from __future__ import annotations

import argparse
from collections.abc import Callable, Iterator
from fractions import Fraction
from itertools import chain
from pathlib import Path
from typing import Any

import numpy as np

from moody_sound import kit, media
from moody_sound.cli import Wrong
from moody_sound.operations import OPERATIONS, Operation, operation
from moody_sound.operations.core import STEP, Asked

ABOUT = "run a mapping on a picture, a video, or a sound, or on both by the same knobs"
KNOBS = sorted({name for made in OPERATIONS.values() for name in made.knobs})


def register(parser: argparse.ArgumentParser) -> None:
    """Adds the parameters, each knob of each mapping among them."""
    parser.add_argument("map", nargs="?", help="a mapping's number or name")
    parser.add_argument("input", nargs="?", metavar="IN", help="a sound, a picture, or a video")
    parser.add_argument("output", nargs="?", metavar="OUT", help="what to write")
    parser.add_argument("--with", dest="second", metavar="SECOND", help="the second input, for a mapping that takes two")
    parser.add_argument("--both", nargs="?", const="", metavar="OTHER", help="do the other side too, on OTHER or on a test signal")
    parser.add_argument("--samples-per-pixel", type=float, default=STEP, metavar="N", help=f"how many samples a pixel stands for ({STEP:g})")
    for name in KNOBS:
        parser.add_argument(f"--{name}", dest=f"knob_{name}", default=None, help=argparse.SUPPRESS)


def described(made: Operation) -> str:
    """One mapping with its knobs."""
    sides = "a sound, a picture, or a video" if made.picture else "a sound or a video"
    lines = [f"{made.number} {made.name}: {made.about}.", f"On {sides}{'; needs --with' if made.second else ''}{'; in linear light' if made.light else ''}."]
    for name, knob in made.knobs.items():
        shown = knob.default if isinstance(knob.default, str) else f"{knob.default:g}"
        lines.append(f"  --{name:10s} {shown} {knob.unit}".rstrip() + f"  {knob.about}")
    return "\n".join(lines)


def by_slug(word: str) -> Operation | None:
    """An operation by the name its mapping has in the atlas, where the atlas is on this machine."""
    try:
        return next((operation(str(row["id"])) for row in kit.mappings() if row["slug"] == word), None)
    except Wrong:
        return None


def decibels(x: np.ndarray) -> str:
    """A sound's loudness by its average power, and its largest sample."""
    power = float(np.sqrt(np.mean(np.square(x)))) if x.size else 0.0
    most = float(np.abs(x).max()) if x.size else 0.0
    return f"RMS {20 * np.log10(max(power, 1e-9)):.1f} dB, peak {20 * np.log10(max(most, 1e-9)):.1f} dB"


def test_sound(seconds: float = 2.0) -> np.ndarray:
    """A 500 Hz tone, half a second each at four levels, a little louder on the left."""
    at = np.arange(round(seconds * media.RATE)) / media.RATE
    level = np.array([0.05, 0.25, 0.5, 0.9])[np.minimum((at / seconds * 4).astype(int), 3)]
    return np.stack([level * np.sin(2 * np.pi * 500 * at), 0.6 * level * np.sin(2 * np.pi * 500 * at)])


def test_card(width: int = 960, height: int = 540) -> np.ndarray:
    """Stripes of 16 pixels, a gray ramp with a white disc on black, and six colors, one above another."""
    down, along = np.mgrid[:height, :width]
    stripes = 0.5 + 0.5 * np.cos(2 * np.pi * along / 16)
    disc = (np.hypot(along - width * 0.8, down - height / 2) < height / 12).astype(float)
    ramp = np.where(along < width * 0.6, along / (width * 0.6), disc)
    third = np.minimum(down * 3 // height, 2)
    card = np.repeat(np.choose(third, [stripes, ramp, stripes])[..., None], 3, axis=2)
    colors = np.array([(0.9, 0.2, 0.2), (0.9, 0.7, 0.2), (0.2, 0.8, 0.3), (0.2, 0.7, 0.9), (0.3, 0.3, 0.9), (0.8, 0.3, 0.8)])
    return np.where((third == 2)[..., None], colors[along * 6 // width], card).astype(np.float32)


def on_sound(made: Operation, knobs: dict[str, Any], x: np.ndarray, rate: int, other: np.ndarray | None, step: float) -> tuple[np.ndarray, int]:
    """The sound side: what came out, and its rate."""
    if other is not None:
        other = np.pad(other[:, : x.shape[1]], ((0, 0), (0, max(0, x.shape[1] - other.shape[1])))).astype(np.float64)
    asked = Asked(knobs, step=step, rate=float(rate), length=x.shape[1], other=other)
    out = np.asarray(made.sound(x.astype(np.float64), asked))
    return out, round(asked.made_rate or rate)


def on_frames(made: Operation, knobs: dict[str, Any], codes: Iterator[np.ndarray], fps: float, other: Callable[[int], np.ndarray] | None, still: bool) -> Iterator[np.ndarray]:
    """The picture side over a run of frames of codes from 0 to 1, giving codes again."""
    enter, leave = (media.to_light, media.to_code) if made.light else (np.asarray, np.asarray)
    lit = (lambda index: enter(other(index))) if other else None
    asked = Asked(knobs, rate=fps, other=lit)
    if made.picture is None:
        assert made.frames is not None
        if still:
            raise Wrong(f"{made.number} {made.name} acts over time, from frame to frame: give it a video")
        yield from (leave(np.asarray(frame, np.float32)) for frame in made.frames((enter(frame) for frame in codes), asked))
        return
    for index, frame in enumerate(codes):
        asked.index = index
        yield leave(np.asarray(made.picture(enter(frame), asked), np.float32))


def second_pictures(path: Path, size: tuple[int, int], fps: Fraction) -> Callable[[int], np.ndarray]:
    """The second input's frames by number, at the first's size: a picture's always the same, a video's held after its last."""
    if media.kind_of(path) == "picture":
        import cv2

        card = cv2.resize(media.read_picture(path), size, interpolation=cv2.INTER_AREA)
        return lambda index: card
    frames = media.frames_of(media.open_video(path, fps), size)
    last: list[np.ndarray] = []
    seen = -1

    def at(index: int) -> np.ndarray:
        nonlocal seen
        while seen < index:
            seen += 1
            frame = next(frames, None)
            if frame is not None:
                last[:] = [frame.astype(np.float32) / 255]
        return last[0]

    return at


def draw(made: Operation, knobs: dict[str, Any], given: np.ndarray | Path, output: Path, second: Path | None, sound: Path | None = None) -> str:
    """Runs the picture side on a card or a file and writes it; says what was done."""
    if isinstance(given, np.ndarray) or media.kind_of(given) == "picture":
        picture = given if isinstance(given, np.ndarray) else media.read_picture(given)
        size = (picture.shape[1], picture.shape[0])
        other = second_pictures(second, size, Fraction(1)) if second else (lambda index: np.roll(picture, size[0] // 3, axis=1)) if made.second else None
        out = next(on_frames(made, knobs, iter([picture]), 1.0, other, still=True))
        media.write_picture(output, out)
        return f"{output}  {out.shape[1]}x{out.shape[0]}, average code {picture.mean():.3f} to {np.clip(out, 0, 1).mean():.3f}"
    video = media.open_video(given)
    other = second_pictures(second, (video.width, video.height), video.fps) if second else None
    if made.second and other is None:
        raise Wrong(f"{made.number} {made.name} needs a second input: --with FILE")
    frames = on_frames(made, knobs, (frame.astype(np.float32) / 255 for frame in media.frames_of(video)), float(video.fps), other, still=False)
    first = next(frames)
    count = 0
    with media.VideoWriter(output, (first.shape[1], first.shape[0]), video.fps, sound or (video.path if video.sound else None)) as writer:
        for frame in chain([first], frames):
            writer.write(media.bytes_of(frame))
            count += 1
    return f"{output}  {first.shape[1]}x{first.shape[0]}, {count} frames at {float(video.fps):g} fps"


def play(made: Operation, knobs: dict[str, Any], given: np.ndarray | Path, output: Path, second: Path | None, step: float) -> str:
    """Runs the sound side on a test tone or a file and writes it, or its picture; says what was done."""
    x, rate = (given, media.RATE) if isinstance(given, np.ndarray) else media.native_sound(given)
    other = media.sound_to_measure(second, rate, x.shape[0]) if second else shifted_test(x) if made.second else None
    out, made_rate = on_sound(made, knobs, x, rate, other, step)
    if out.ndim == 3:
        output = output.with_suffix(".png")
        media.write_picture(output, out)
        return f"{output}  {out.shape[1]}x{out.shape[0]}"
    media.write_sound(output, out, made_rate)
    return f"{output}  {out.shape[1] / made_rate:.2f} s at {made_rate} Hz, {decibels(x)} to {decibels(out)}"


def shifted_test(x: np.ndarray) -> np.ndarray:
    """A second input made from the first: the same, a third of its length around."""
    return np.roll(x, x.shape[1] // 3, axis=1)


def run(args: argparse.Namespace) -> int:
    """Lists, describes, or runs."""
    if args.map is None:
        print("usage: moody-sound apply MAP IN OUT [--KNOB VALUE ...]   (moody-sound apply MAP for its knobs)")
        for made in OPERATIONS.values():
            print(f"  {made.number:2d} {made.name:14s} {made.about}")
        return 0
    made = operation(args.map) or by_slug(args.map)
    if made is None:
        raise Wrong(f"no mapping {args.map} can be run; `moody-sound apply` lists those that can")
    if args.input is None:
        print(described(made))
        return 0
    if args.output is None:
        raise Wrong("give OUT, the file to write")
    knobs = made.asked({name: value for name in KNOBS if (value := getattr(args, f"knob_{name}")) is not None})
    source, output = media.a_file(args.input), Path(args.output)
    second = media.a_file(args.second) if args.second else None
    if second and not made.second:
        raise Wrong(f"{made.number} {made.name} takes one input, not two")
    kind = media.kind_of(source)
    if kind == "sound":
        if made.second and second is None:
            raise Wrong(f"{made.number} {made.name} needs a second input: --with FILE")
        print(play(made, knobs, source, output, second, args.samples_per_pixel))
        if args.both is not None:
            if made.picture is None and not args.both:
                raise Wrong(f"{made.number} {made.name} acts from frame to frame: name a video after --both")
            other = media.a_file(args.both) if args.both else test_card()
            ending = ".mp4" if args.both and media.kind_of(args.both) == "video" else ".png"
            print(draw(made, knobs, other, output.with_suffix(ending), None))
        return 0
    if made.second and second is None:
        raise Wrong(f"{made.number} {made.name} needs a second input: --with FILE")
    sound = None
    if args.both is not None:
        beside = output.with_suffix(".wav")
        own = kind == "video" and not args.both and media.open_video(source).sound
        other = media.a_file(args.both) if args.both else source if own else test_sound()
        print(play(made, knobs, other, beside, None, args.samples_per_pixel))
        sound = beside if kind == "video" and beside.is_file() else None
    print(draw(made, knobs, source, output, second, sound))
    return 0
