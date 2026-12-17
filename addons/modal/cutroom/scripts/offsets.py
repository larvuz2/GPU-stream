# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Both files' cuts, and per shot how many frames late a run is against its source.

    cutroom offsets SOURCE RUN [X:Y:W:H]

Reads the Y plane of both files at 160x90 (never through `gray`, which
converts by the tags on FFmpeg 8), finds each one's cuts, and for every frame
of RUN the frame of SOURCE it matches best within six either way. `X:Y:W:H` is
a region to read instead of the whole frame, as fractions of its width and
height: one the change must not touch, or one where something moves.

A cut is a mean change from the frame before above 2 levels and three times
the median change of the 8 frames on each side. A file given as both prints
that file's cuts.

Prints a line with both files' frame counts and cuts, then a line per shot of
SOURCE, here for a run with frame 128 repeated:

    source 182 frames, cuts [66, 129]; run 183 frames, cuts [66, 130]
    frames 0-65: late by {0: 66}  at -1: diff 7.07  at +0: diff 5.89  at +1: diff 7.03
    frames 66-128: late by {0: 62, 1: 1}  at -1: diff 4.26  at +0: diff 1.73  at +1: diff 4.28
      from frame 66: 0, from frame 128: 1
    frames 129-182: late by {1: 54}  at -1: diff 5.47  at +0: diff 5.13  at +1: diff 4.35

`late by` counts the frames of the shot by how many frames late RUN is: a
negative number is early, and the number is the `offset` `cutroom splice`
takes to put the run back in step. `still` counts frames where nothing moves,
so no shift can be told. A shot that reads +6 or -6 is at the edge of the
search and may be further off. `at -1`, `at +0`, `at +1` are the shot's mean
difference (of 255) against the source at those shifts, its first and last
three frames left out. Where the shift changes inside a shot, an indented line
says from which frame. Every frame read is held (58 KB each): give it a window
and its run, not a whole film. Ends with an error where either file gives no
frames.
"""

from __future__ import annotations

import argparse
import collections
import itertools
import subprocess
import sys
from pathlib import Path
from typing import Iterator

import numpy as np

FAR = 6
"""Frames searched either way: a shot that reads +FAR or -FAR may be further off."""
SIZE = (160, 90)
"""The size every frame is read at, wide by high."""


def frames(path: str, box: str) -> Iterator[np.ndarray]:
    """Each frame's Y plane at `SIZE`, as float32, cropped to `box` first where one is given."""
    crop = "crop=iw*{2}:ih*{3}:iw*{0}:ih*{1},".format(*box.split(":")) if box else ""
    width, height = SIZE
    luma = width * height
    p = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-i", path, "-vf", f"{crop}scale={width}:{height}:flags=area",
         "-fps_mode", "passthrough", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-"],
        stdout=subprocess.PIPE,
    )
    assert p.stdout is not None
    while len(b := p.stdout.read(luma * 3 // 2)) == luma * 3 // 2:
        yield np.frombuffer(b, np.uint8)[:luma].astype(np.float32)


def cuts(f: list[np.ndarray]) -> list[int]:
    """The frames a new shot starts on: a change three times the local median, and above 2 levels."""
    d = np.array([0.0] + [np.abs(y - x).mean() for x, y in zip(f, f[1:])])
    return [i for i in range(1, len(d)) if d[i] > 2 and d[i] > 3 * np.median(d[max(1, i - 8) : i + 9])]


def shot(src: list[np.ndarray], run: list[np.ndarray], a: int, b: int) -> list[str]:
    """The lines printed for the source's shot of frames `a` to `b - 1`.

    Each frame of the run is matched to the source frame within `FAR` that
    differs least, shift 0 tried first so a tie is no shift; a frame where no
    shift differs from another by 0.1 is `still`.
    """
    per: list[int | str] = []
    mad: dict[int, list[float]] = {k: [] for k in (-1, 0, 1)}
    near = sorted(range(-FAR, FAR + 1), key=abs)
    for j in range(a, min(b, len(run))):
        diff = {k: np.abs(run[j] - src[j - k]).mean() for k in near if 0 <= j - k < len(src)}
        still = max(diff.values()) - min(diff.values()) < 0.1
        per.append("still" if still else min(diff, key=diff.__getitem__))
        for k in mad:
            mad[k] += [diff[k]] if k in diff and a + 3 <= j < b - 3 else []
    summary = "  ".join(f"at {k:+d}: diff {np.mean(v):.2f}" for k, v in mad.items() if v)
    late = dict(collections.Counter(per)) or "nothing, the run ends before this shot"
    lines = [f"frames {a}-{b - 1}: late by {late}  {summary}"]
    spans = [(k, len(list(g))) for k, g in itertools.groupby(per)]
    if 1 < len(spans) <= 8:
        first = itertools.accumulate([a] + [n for _, n in spans])
        lines.append("  " + ", ".join(f"from frame {f}: {k}" for f, (k, _) in zip(first, spans)))
    return lines


def a_file(path: str) -> str:
    """An argument naming a file to read: one that is not there is refused with the folder it was looked for in."""
    if not Path(path).is_file():
        raise argparse.ArgumentTypeError(f"no file {path} in {Path.cwd()}, the folder paths are read from")
    return path


def main() -> None:
    """Read both files and print their cuts and each shot's offsets."""
    ap = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    ap.add_argument("source", type=a_file)
    ap.add_argument("run", type=a_file)
    ap.add_argument("box", nargs="?", default="", help="a region to read, as fractions: X:Y:W:H")
    a = ap.parse_args()
    src, run = (list(frames(path, a.box)) for path in (a.source, a.run))
    if not src or not run:
        sys.exit(f"source {len(src)} frames, run {len(run)} frames: nothing to compare")
    print(f"source {len(src)} frames, cuts {cuts(src)}; run {len(run)} frames, cuts {cuts(run)}")
    bounds = [0] + cuts(src) + [len(run)]
    for first, end in zip(bounds, bounds[1:]):
        print("\n".join(shot(src, run, first, end)))


if __name__ == "__main__":
    main()
