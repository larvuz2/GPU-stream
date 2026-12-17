# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Two pictures compared plane for plane, frame by frame by index, at the first one's size.

    cutroom same ONE TWO

Reads both files' 8-bit 4:2:0 planes as they are stored, TWO scaled to ONE's
size, and pairs their frames by index: no timestamps, and no conversion by
the files' color tags, which `psnr` makes on FFmpeg 7 and later where two
files' tags differ. Prints one line, here for a final encode against its
lossless master:

    frames 182 and 182, identical 0, mean |diff| 0.159, Y shift -0.015, PSNR 55.00 dB

`identical` counts frame pairs equal in every plane; `mean |diff|` is the
mean absolute difference of all planes (of 255); `Y shift` is how much
brighter TWO's Y plane is on average, which a conversion shows as a few
levels; `PSNR` is over all planes, `inf` where nothing differs.

Exit status 1, saying so, where the two differ in length (after the line) or
nothing was compared. Refused before anything is read, ending with an error
that names what the file is: 10 bits, 4:2:2, a full range (`yuvj420p` or
range `pc`), an odd size, or no picture, which the pipe would convert in
silence. For such a picture, copy this command's source (the path the
refusal names) into your work folder, change its pipe's `-pix_fmt`, the
bytes of a frame, and the array type, and run the copy with `python3`: it
imports nothing of the Cut Room's.
"""

from __future__ import annotations

import argparse
import itertools
import subprocess
import sys
from pathlib import Path
from typing import Iterator

import numpy as np


def size(path: str) -> tuple[int, int]:
    """A file's width and height; the script ends where the pipe would convert its picture without a word."""
    out = subprocess.run(
        ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=width,height,pix_fmt,color_range",
         "-of", "default=nw=1", path],
        capture_output=True, text=True,
    ).stdout
    f = dict(line.split("=", 1) for line in out.split())
    if f.get("pix_fmt") != "yuv420p" or f.get("color_range") == "pc" or int(f["width"]) % 2 or int(f["height"]) % 2:
        sys.exit(f"{path}: {f or 'no picture'}. same reads 8-bit 4:2:0 limited range of even size: for anything "
                 f"else copy {Path(__file__).resolve()} into your work folder and change its pipe")
    return int(f["width"]), int(f["height"])


def frames(path: str, width: int, height: int) -> Iterator[np.ndarray]:
    """Each frame of a file as its 8-bit 4:2:0 planes at the given size, widened to int32 for differences."""
    p = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-i", path, "-vf", f"scale={width}:{height}", "-fps_mode", "passthrough",
         "-f", "rawvideo", "-pix_fmt", "yuv420p", "-"],
        stdout=subprocess.PIPE,
    )
    assert p.stdout is not None
    while len(b := p.stdout.read(width * height * 3 // 2)) == width * height * 3 // 2:
        yield np.frombuffer(b, np.uint8).astype(np.int32)


def compare(one: str, two: str) -> int | str:
    """Print the comparison's line and return the exit status: 0, or why the script fails."""
    (w, h), _ = size(one), size(two)
    n, same, sq, ab, dy = [0, 0], 0, 0.0, 0.0, 0.0
    for a, b in itertools.zip_longest(frames(one, w, h), frames(two, w, h)):
        n[0], n[1] = n[0] + (a is not None), n[1] + (b is not None)
        if a is not None and b is not None:
            d = b - a
            same, sq, ab, dy = same + (not d.any()), sq + (d * d).mean(), ab + np.abs(d).mean(), dy + d[: w * h].mean()
    k = min(n)
    if not k:
        return f"frames {n[0]} and {n[1]}: nothing was compared"
    psnr = "inf" if sq == 0 else f"{10 * np.log10(255**2 * k / sq):.2f}"
    print(f"frames {n[0]} and {n[1]}, identical {same}, mean |diff| {ab / k:.3f}, Y shift {dy / k:+.3f}, PSNR {psnr} dB")
    return "the two differ in length" if n[0] != n[1] else 0


def a_file(path: str) -> str:
    """An argument naming a file to read: one that is not there is refused with the folder it was looked for in."""
    if not Path(path).is_file():
        raise argparse.ArgumentTypeError(f"no file {path} in {Path.cwd()}, the folder paths are read from")
    return path


def main() -> None:
    """Read the arguments and compare."""
    ap = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    ap.add_argument("one", type=a_file, help="the file whose size both are compared at")
    ap.add_argument("two", type=a_file)
    a = ap.parse_args()
    sys.exit(compare(a.one, a.two))


if __name__ == "__main__":
    main()
