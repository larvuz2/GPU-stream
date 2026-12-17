# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""A picture assembled shot by shot from several inputs, frame by frame, into a lossless master.

    cutroom splice SPEC.json OUT.mkv

SPEC is JSON: `width`, `height`, `rate` (a fraction, `24000/1001`), `tags`
(the source's color tags as `setparams` takes them,
`color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv`), and
`shots`, in order, each one

    {"input": "work/NAME/run1.mp4", "first": 0, "last": 65, "offset": 1, "hold": true}

`first` and `last` are the output's frame numbers the shot fills, read from
the same frame numbers of `input` (scaled to the size as they are read).
`offset` reads that many frames later in the input, negative earlier, which
puts a run that `cutroom offsets` read late or early back in step. `hold`
repeats the input's last frame where it is one frame short. Every path is
relative to the project folder, the spec's inputs too.

Writes OUT as FFV1 with the tags named by `setparams`, which changes no
pixel, and no sound: the final encode lays the sound. One frame is held at a
time. Prints nothing; the exit status is the encoder's.

Refused, ending with an error: an input shorter than its shot (one frame
short is allowed with `hold`), which leaves OUT unfinished, and a size that
is odd or a range that is full (`range=pc`), which the pipe would convert in
silence.
This command carries 8-bit 4:2:0 limited-range frames of even size; for
anything else, copy its source (the path the refusal names) into your work
folder, change its pipes' `-pix_fmt`, the bytes of a frame, and the array
type, and run the copy with `python3`: it imports nothing of the Cut Room's.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
from pathlib import Path
from typing import Any, Iterator


def frames(path: str, width: int, height: int) -> Iterator[bytes]:
    """Each frame of a file as raw 8-bit 4:2:0 bytes at the given size; the decoder is ended when the caller stops."""
    p = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-i", path, "-vf", f"scale={width}:{height}:flags=lanczos", "-fps_mode",
         "passthrough", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-"],
        stdout=subprocess.PIPE,
    )
    assert p.stdout is not None
    size = width * height * 3 // 2
    try:
        while len(b := p.stdout.read(size)) == size:
            yield b
    finally:
        p.kill()


def splice(spec: dict[str, Any], out: str) -> int:
    """Write the spec's shots into `out` and return the encoder's exit status; a short input ends the script."""
    width, height, rate, tags = spec["width"], spec["height"], spec["rate"], spec["tags"]
    if width % 2 or height % 2 or "range=pc" in tags:
        sys.exit(f"splice carries 8-bit 4:2:0 limited-range frames of even size: for anything else copy "
                 f"{Path(__file__).resolve()} into your work folder and change its pipes")
    for shot in spec["shots"]:
        if not Path(shot["input"]).is_file():
            sys.exit(f"no file {shot['input']} in {Path.cwd()}, the folder a spec's inputs are read from")
    enc = subprocess.Popen(
        ["ffmpeg", "-v", "error", "-y", "-f", "rawvideo", "-pix_fmt", "yuv420p", "-s", f"{width}x{height}",
         "-r", rate, "-i", "-", "-vf", f"setparams={tags}", "-c:v", "ffv1", "-level", "3", out],
        stdin=subprocess.PIPE,
    )
    assert enc.stdin is not None
    for shot in spec["shots"]:
        lo, hi = shot["first"] + shot.get("offset", 0), shot["last"] + shot.get("offset", 0)
        n, last = 0, b""
        for k, b in zip(range(hi + 1), frames(shot["input"], width, height)):
            if k >= lo:
                enc.stdin.write(b)
                n, last = n + 1, b
        short = hi - lo + 1 - n
        if short and not (shot.get("hold") and short == 1 and last):
            enc.kill()
            sys.exit(f"{shot['input']} is {short} frames short for frames {shot['first']}-{shot['last']}: "
                     "the output is not whole")
        enc.stdin.write(last * short)
    enc.stdin.close()
    return enc.wait()


def a_file(path: str) -> str:
    """An argument naming a file to read: one that is not there is refused with the folder it was looked for in."""
    if not Path(path).is_file():
        raise argparse.ArgumentTypeError(f"no file {path} in {Path.cwd()}, the folder paths are read from")
    return path


def main() -> None:
    """Read the spec and splice."""
    ap = argparse.ArgumentParser(description=(__doc__ or "").splitlines()[0])
    ap.add_argument("spec", type=a_file, help="the JSON spec")
    ap.add_argument("out", help="the master to write, .mkv")
    a = ap.parse_args()
    sys.exit(splice(json.loads(Path(a.spec).read_text(encoding="utf-8")), a.out))


if __name__ == "__main__":
    main()
