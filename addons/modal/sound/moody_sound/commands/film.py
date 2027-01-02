# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Film a page frame by frame, over a film where it has no ground of its own, with its sound.

    moody-sound film page.html out.mp4 --over film.mp4 --sound score.wav
    moody-sound film page.html out.mp4 --sound song.wav --size 1080x1920
    moody-sound film page.html still.png --over film.mp4 --at 2.5,8

Each frame is drawn for its own second and taken when it is whole, so nothing
is dropped or late however slowly the page draws. The page is driven by what it
offers: `window.seek(second)`, which a page of the Score Room's `stage.export`
has, `window.frame(n, fps)`, or its kit's scene as `window.sm`.

- A page's button to start its sound, `id="play"`, is left out of the picture.
- With `--over` the picture has the film's size, rate, and length, and the film
  shows wherever the page paints no ground.
- Without `--sound` a film keeps its own. `--sound` replaces it.
- Without `--over` a page is filmed for its `window.seconds`, else for the
  length of `--sound`, at 1280x720 and 30 frames a second.
- `--at` writes one picture for each second, still-2.50.png and still-8.00.png:
  look at some before the whole.
"""

from __future__ import annotations

import argparse
from contextlib import closing
from fractions import Fraction
from itertools import chain, repeat
from pathlib import Path

import numpy as np

from moody_sound import media, page
from moody_sound.cli import Wrong

ABOUT = "film a page frame by frame, over a film where it has no ground of its own, with its sound"


def size_of(text: str) -> tuple[int, int]:
    """A size written as 1280x720, made even."""
    width, _, height = text.lower().partition("x")
    if not (width.isdigit() and height.isdigit() and int(width) >= 16 and int(height) >= 16):
        raise argparse.ArgumentTypeError(f"{text} is no size; write it as 1280x720")
    return int(width) // 2 * 2, int(height) // 2 * 2


def seconds_of(text: str) -> list[float]:
    """Seconds written as 2.5,8."""
    try:
        return [max(0.0, float(part)) for part in text.split(",")]
    except ValueError:
        raise argparse.ArgumentTypeError(f"{text} is no list of seconds; write it as 2.5,8") from None


def register(parser: argparse.ArgumentParser) -> None:
    """Adds the parameters."""
    parser.add_argument("page", type=Path, metavar="PAGE", help="the page, which finds the files beside it")
    parser.add_argument("out", type=Path, metavar="OUT", help="the film to write (.mp4), or with --at the pictures (.png)")
    parser.add_argument("--over", type=Path, metavar="FILM", help="the film that shows through the page")
    parser.add_argument("--sound", type=Path, metavar="SOUND", help="the sound laid under it")
    parser.add_argument("--seconds", type=float, help="how long, from the start, where not all of it")
    parser.add_argument("--fps", type=Fraction, help="frames a second (the film's, else 30)")
    parser.add_argument("--size", type=size_of, metavar="WxH", help="the picture's size (the film's, else 1280x720)")
    parser.add_argument("--at", type=seconds_of, metavar="S,S", help="only the pictures at these seconds")


def laid(over: np.ndarray, under: np.ndarray | None) -> np.ndarray:
    """A page's picture, by its alpha, over a frame of the film or over black."""
    alpha = over[..., 3:].astype(np.uint32)
    ground = 0 if under is None else under.astype(np.uint32) * (255 - alpha)
    return ((over[..., :3].astype(np.uint32) * alpha + ground + 127) // 255).astype(np.uint8)


def stills(args: argparse.Namespace, film: media.Video | None, size: tuple[int, int], fps: Fraction) -> None:
    """Writes the pictures at the seconds asked for."""
    with closing(page.drawn(args.page, size, fps, [round(at * fps) for at in args.at])) as frames:
        next(frames)
        for at, over in zip(args.at, frames, strict=True):
            under = next(media.frames_of(film, size, start=min(round(at * fps), film.frames - 1)), None) if film else None
            path = args.out.with_name(f"{args.out.stem}-{at:.2f}.png")
            media.write_picture(path, laid(over, under).astype(np.float32) / 255)
            print(path)


def run(args: argparse.Namespace) -> int:
    """Draws the frames and writes them."""
    media.a_file(args.page)
    film = media.open_video(args.over, args.fps) if args.over else None
    fps = film.fps if film else args.fps or Fraction(30)
    size = args.size or (size_of(f"{film.width}x{film.height}") if film else (1280, 720))
    if args.out.suffix.lower() != (".png" if args.at else ".mp4"):
        raise Wrong("with --at, which writes pictures, OUT is a .png" if args.at else "OUT is an .mp4; for pictures give --at")
    if args.at:
        stills(args, film, size, fps)
        return 0
    sound = media.a_file(args.sound) if args.sound else film.path if film and film.sound else None
    least = [args.seconds, film.seconds if film else None]
    seconds = min((length for length in least if length), default=None)
    other = float(media.probe(sound)["format"]["duration"]) if sound else None
    with closing(page.drawn(args.page, size, fps, None if seconds is None else range(max(1, round(seconds * fps))), other)) as frames:
        count = next(frames)
        # A film's last frame stays where it has one fewer than its length says.
        below = None
        under = chain(media.frames_of(film, size) if film else [], repeat(None))
        with media.VideoWriter(args.out, size, fps, sound, count / float(fps)) as out:
            for over, found in zip(frames, under, strict=False):
                below = below if found is None else found
                out.write(laid(over, below))
    what = [f"{count} frames", f"{count / float(fps):.2f} s at {float(fps):g} fps", f"{size[0]}x{size[1]}"]
    what += [f"over {film.path}"] if film else []
    print(f"{args.out}: {', '.join(what)}, {f'with the sound of {sound}' if sound else 'silent'}")
    return 0
