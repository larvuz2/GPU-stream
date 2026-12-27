# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Lays four films with three endings each out for twelve readers.

`python3 make.py FROM TO`: FROM holds V87, V91, V92, and V94 as `.mp4`. TO gets, for each film, two pictures of the stills
before its invitation, one a second, and one picture of the ending in ten stills: `-end-A` as the film is, `-end-B` with the
film's own address card moved under the line, where it stays to the end. C has the pictures of B and other spoken words.
`readers.json` says which reader gets which version of which film, in which order: every version of a film has four readers
and stands once in each place of the order.
"""

import collections
import concurrent.futures
import json
import pathlib
import random
import subprocess
import sys

from PIL import Image

HERE = pathlib.Path(__file__).parent
# start of the line, moment the address joins it in B, last moment the line stands, end; address card (box, moment); its new top
FILMS = {
    "V87": (22.0, 24.0, 25.6, 28.0, (200, 245, 880, 425), 27.0, 565),
    "V91": (22.8, 24.0, 25.2, 28.7, (294, 1380, 737, 1466), 27.4, 1556),
    "V92": (20.5, 22.6, 24.7, 27.4, (230, 1475, 780, 1575), 27.0, 1560),
    "V94": (21.6, 23.2, 24.8, 26.7, (170, 295, 860, 422), 26.2, 478),
}


def frame(src: pathlib.Path, film: str, at: float) -> Image.Image:
    """The film's picture at a moment."""
    raw = subprocess.run(
        ["ffmpeg", "-v", "error", "-ss", f"{at:.2f}", "-i", str(src / f"{film}.mp4"), "-frames:v", "1", "-f", "image2pipe", "-c:v", "ppm", "-"],
        check=True, capture_output=True,
    ).stdout
    return Image.frombytes("RGB", (1080, 1920), raw[-1080 * 1920 * 3 :])


def card(src: pathlib.Path, film: str) -> tuple[Image.Image, Image.Image]:
    """The film's own address card and the mask that cuts it out: the bright part of its box, or the whole of a filled tag."""
    box, at = FILMS[film][4:6]
    tag = frame(src, film, at).crop(box)
    if film == "V92":
        mask = Image.eval(tag.getchannel("G"), lambda g: 255 if g > 150 else 0)
        blue = Image.eval(tag.getchannel("B"), lambda b: 255 if b < 130 else 0)
        return tag, Image.composite(mask, Image.new("L", tag.size), blue)
    if film == "V91":
        return tag, Image.new("L", tag.size, 255)
    light = Image.eval(tag.convert("L"), lambda v: 255 if v > 105 else 0)
    mask = Image.new("L", tag.size)
    mask.paste(255, light.getbbox())
    return tag, mask


def endings(src: pathlib.Path, out: pathlib.Path, film: str) -> None:
    """Draws both endings, ten stills each at the same moments."""
    start, joins, stands, end, box, _, top = FILMS[film]
    tag, mask = card(src, film)
    sheets = {name: Image.new("RGB", (5 * 306, 2 * 539)) for name in "AB"}
    for n in range(10):
        at = start + 0.3 + (end - start - 0.4) * n / 9
        for name, sheet in sheets.items():
            picture = frame(src, film, min(at, stands) if name == "B" else at)
            if name == "B" and at >= joins:
                picture.paste(tag, (box[0], top), mask)
            sheet.paste(picture.resize((300, 533), Image.LANCZOS), (n % 5 * 306, n // 5 * 539))
    for name, sheet in sheets.items():
        sheet.save(out / f"{film}-end-{name}.jpg", quality=92)


def balanced() -> list[list[tuple[str, int]]]:
    """Twelve readers, each with four (film, version) pairs in the order shown."""
    films, dice = list(FILMS), random.Random(29)
    readers = [
        [(films[(place + block) % 4], (k + place + block * ((place + block) % 4)) % 3) for place in range(4)]
        for block in range(4)
        for k in range(3)
    ]
    seen = collections.Counter((pair, place) for order in readers for place, pair in enumerate(order))
    assert len(seen) == 48 and set(seen.values()) == {1}
    dice.shuffle(readers)
    return readers


def draw(src: pathlib.Path, out: pathlib.Path, film: str) -> None:
    """Writes a film's two pictures of stills and its two endings."""
    subprocess.run(
        ["ffmpeg", "-v", "error", "-y", "-t", str(FILMS[film][0] - 0.2), "-i", str(src / f"{film}.mp4"), "-vf",
         "fps=1,scale=300:-1,tile=6x2:padding=6", "-q:v", "3", str(out / f"{film}-%d.jpg")],
        check=True,
    )
    endings(src, out, film)


def main() -> None:
    """Writes the pictures and the plan."""
    src, out = map(pathlib.Path, sys.argv[1:3])
    out.mkdir(parents=True, exist_ok=True)
    with concurrent.futures.ThreadPoolExecutor() as pool:
        list(pool.map(lambda film: draw(src, out, film), FILMS))
    lines = json.loads((HERE / "lines.json").read_text())
    plan = [
        [
            {"film": film, "version": "ABC"[v], "end": f"{film}-end-{'ABB'[v]}.jpg",
             "voice": lines[film]["joined"] if v == 2 else f"{lines[film]['line']} Open moody.tools."}
            for film, v in order
        ]
        for order in balanced()
    ]
    (HERE / "readers.json").write_text(json.dumps(plan, indent=1) + "\n")


main()
