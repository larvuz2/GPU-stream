# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""One picture laid over another where an alpha says, a frame at a time, into a lossless master.

    cutroom composite ORIGINAL OTHER ALPHA RATE TAGS SOUND OUT.mkv [START FRAMES]

- `ORIGINAL`: the footage that stays wherever the alpha is 0, exactly.
- `OTHER`: what is laid over it: a video read frame by frame, or a PNG,
  which is RGB and becomes YUV by the footage's matrix (BT.709 where `TAGS`
  say `colorspace=bt709`, else BT.601), or its colors shift.
- `ALPHA`: a gray PNG (a feathered mask, 0 where the original stays), a PNG
  with transparency (a card, its own alpha), or a folder of PNGs, one per
  frame in name order, the last held. Its size is the output's.
- `RATE`: the frame rate as a fraction (`24000/1001`); `TAGS`: the source's
  color tags as `setparams` takes them, named on the output, which changes
  no pixel.
- `SOUND`: a sound file muxed in as it is, or `-` for the picture alone,
  for a stretch that is spliced afterwards.
- `START`: the frame `OTHER` first shows on; `FRAMES`: how many frames it
  fades in over (0, the default, shows it whole from `START`).

The chroma planes take the alpha averaged to their size. Writes OUT as FFV1
and prints nothing; the exit status is the encoder's. The output ends with
the shorter of ORIGINAL and OTHER (a PNG lasts as long as ORIGINAL). Every
path is relative to the project folder.

Refused, ending with an error: an odd size or a full range (`range=pc` in
TAGS), which the pipe would convert in silence. This command carries 8-bit
4:2:0 limited-range frames of even size; for anything else, copy its source
(the path the refusal names) into your work folder, change its pipes'
`-pix_fmt`, the bytes of a frame, and the array type, and run the copy with
`python3`: it imports nothing of the Cut Room's.
"""

from __future__ import annotations

import argparse
import glob
import subprocess
import sys
from pathlib import Path
from typing import Iterator

import cv2
import numpy as np


def alpha_files(alpha: str) -> list[str]:
    """The alpha pictures: a folder's PNGs in name order, else the one file given."""
    return sorted(glob.glob(alpha + "/*.png")) or [alpha]


def alpha_of(files: list[str], n: int) -> np.ndarray:
    """Frame `n`'s alpha from 0 to 1, the last picture held: a gray picture's level, or a picture's own alpha."""
    a = cv2.imread(files[min(n, len(files) - 1)], cv2.IMREAD_UNCHANGED).astype(np.float32) / 255
    return a[..., 3] if a.ndim == 3 else a


def frames(path: str, width: int, height: int, matrix: str) -> Iterator[np.ndarray]:
    """Each frame of a file as 8-bit 4:2:0 planes at the given size; a PNG repeats, turned to YUV by `matrix`."""
    still = path.endswith(".png")
    scale = f"scale={width}:{height}:flags=lanczos" + f":out_color_matrix={matrix}:out_range=tv" * still
    p = subprocess.Popen(
        ["ffmpeg", "-v", "error", *["-loop", "1"] * still, "-i", path, "-vf", scale, "-fps_mode", "passthrough",
         "-f", "rawvideo", "-pix_fmt", "yuv420p", "-"],
        stdout=subprocess.PIPE,
    )
    assert p.stdout is not None
    size = width * height * 3 // 2
    try:
        while len(b := p.stdout.read(size)) == size:
            yield np.frombuffer(b, np.uint8)
    finally:
        p.kill()


def opacity(n: int, start: int, ramp: int) -> float:
    """How much of `OTHER` frame `n` shows: none before `start`, then rising by 1/`ramp` a frame, or whole at once."""
    if n < start:
        return 0.0
    return min(1.0, (n - start + 1) / ramp) if ramp else 1.0


def composite(orig: str, other: str, alpha: str, rate: str, tags: str, sound: str, out: str,
              start: int = 0, ramp: int = 0) -> int:
    """Write the composite into `out` and return the encoder's exit status.

    An alpha that is no picture, an odd size, or a full range ends the script.
    """
    files = alpha_files(alpha)
    if cv2.imread(files[0], cv2.IMREAD_UNCHANGED) is None:
        sys.exit(f"no picture to read as alpha at {alpha} in {Path.cwd()}: give a PNG, or a folder of PNGs")
    height, width = alpha_of(files, 0).shape
    if width % 2 or height % 2 or "range=pc" in tags:
        sys.exit(f"composite carries 8-bit 4:2:0 limited-range frames of even size: for anything else copy "
                 f"{Path(__file__).resolve()} into your work folder and change its pipes")
    matrix = "bt709" if "colorspace=bt709" in tags else "bt601"
    track = [] if sound == "-" else ["-i", sound, "-map", "0:v", "-map", "1:a", "-c:a", "copy"]
    enc = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-s", f"{width}x{height}",
         "-r", rate, "-i", "-", *track, "-vf", f"setparams={tags}", "-c:v", "ffv1", "-level", "3", out],
        stdin=subprocess.PIPE,
    )
    assert enc.stdin is not None
    pairs = zip(frames(orig, width, height, matrix), frames(other, width, height, matrix))
    for n, (o, g) in enumerate(pairs):
        a = alpha_of(files, n) * opacity(n, start, ramp)
        half = cv2.resize(a, (width // 2, height // 2), interpolation=cv2.INTER_AREA).ravel()
        al = np.concatenate([a.ravel(), half, half])
        enc.stdin.write(np.where(al > 0, np.rint(o + al * (g.astype(np.float32) - o)), o).astype(np.uint8).tobytes())
    enc.stdin.close()
    return enc.wait()


def a_file(path: str) -> str:
    """An argument naming a file to read: one that is not there is refused with the folder it was looked for in."""
    if not Path(path).is_file():
        raise argparse.ArgumentTypeError(f"no file {path} in {Path.cwd()}, the folder paths are read from")
    return path


def main() -> None:
    """Read the arguments and composite."""
    ap = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    ap.add_argument("original", type=a_file)
    ap.add_argument("other", type=a_file)
    ap.add_argument("alpha", help="a PNG, or a folder of PNGs, one per frame")
    ap.add_argument("rate", help="the frame rate as a fraction: 24000/1001")
    ap.add_argument("tags", help="the source's color tags, as setparams takes them")
    ap.add_argument("sound", type=lambda s: s if s == "-" else a_file(s),
                    help="a sound file to mux in, or - for the picture alone")
    ap.add_argument("out", help="the master to write, .mkv")
    ap.add_argument("start", nargs="?", type=int, default=0, help="the frame OTHER first shows on")
    ap.add_argument("frames", nargs="?", type=int, default=0, help="frames it fades in over")
    a = ap.parse_args()
    sys.exit(composite(a.original, a.other, a.alpha, a.rate, a.tags, a.sound, a.out, a.start, a.frames))


if __name__ == "__main__":
    main()
