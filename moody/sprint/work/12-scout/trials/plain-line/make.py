# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Lays four films with three last lines each out for twelve readers.

`python3 make.py FROM TO`: FROM holds V114, V115, V116, and V121 as `.mp4`. TO gets a folder for each reader, `r1` to `r12`,
with three pictures for each of its four films: two of one still a second, up to the invitation, and one of the ending in
ten stills. The film's own caption of the line is under the same plain panel in all three versions, with the version's words
on it, so that only the words differ; the film's own address stays as it is. `readers.json` says who gets what, in which
order: every version of a film has four readers and stands once in each place of the order.
"""

import collections
import concurrent.futures
import json
import pathlib
import random
import shutil
import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont

HERE = pathlib.Path(__file__).parent
# start of the line, moment its caption leaves, end; the panel's box
FILMS = {
    "V114": (24.9, 99.0, 29.6, (130, 245, 950, 660)),
    "V115": (23.0, 27.0, 29.6, (130, 240, 950, 455)),
    "V116": (14.8, 99.0, 22.1, (100, 235, 980, 575)),
    "V121": (22.6, 99.0, 27.6, (130, 245, 950, 455)),
}


def ffmpeg(*arguments: str) -> bytes:
    """What ffmpeg writes to its output."""
    return subprocess.run(["ffmpeg", "-v", "error", *arguments], check=True, capture_output=True).stdout


def panel(box: tuple[int, int, int, int], words: str) -> Image.Image:
    """The words in the largest size that fits the box."""
    width, height = box[2] - box[0], box[3] - box[1]
    picture = Image.new("RGB", (width, height), (250, 244, 228))
    pen = ImageDraw.Draw(picture)
    for size in range(64, 20, -2):
        font, rows = ImageFont.truetype("DejaVuSans-Bold.ttf", size), [""]
        for word in words.split():
            longer = f"{rows[-1]} {word}".strip()
            if pen.textlength(longer, font) <= width - 50:
                rows[-1] = longer
            else:
                rows.append(word)
        if len(rows) * size * 1.25 <= height - 20:
            break
    pen.multiline_text((width / 2, height / 2), "\n".join(rows), (25, 25, 40), font, "mm", size * 0.2, "center")
    return picture


def draw(src: pathlib.Path, out: pathlib.Path, film: str, lines: dict[str, str]) -> None:
    """Writes a film's two pictures of stills and its three endings."""
    start, leaves, end, box = FILMS[film]
    source = str(src / f"{film}.mp4")
    ffmpeg("-y", "-t", str(start - 0.2), "-i", source, "-vf", "fps=1,scale=300:-1,tile=6x2:padding=6", "-q:v", "3", str(out / f"{film}-%d.jpg"))
    sheets = {version: Image.new("RGB", (5 * 306, 2 * 539)) for version in lines}
    for n in range(10):
        at = start + 0.3 + (end - start - 0.5) * n / 9
        raw = ffmpeg("-ss", f"{at:.2f}", "-i", source, "-frames:v", "1", "-f", "image2pipe", "-c:v", "ppm", "-")
        still = Image.frombytes("RGB", (1080, 1920), raw[-1080 * 1920 * 3 :])
        for version, sheet in sheets.items():
            picture = still.copy()
            if at < leaves:
                picture.paste(panel(box, lines[version]), box[:2])
            sheet.paste(picture.resize((300, 533), Image.LANCZOS), (n % 5 * 306, n // 5 * 539))
    for version, sheet in sheets.items():
        sheet.save(out / f"{film}-end-{version}.jpg", quality=92)


def balanced() -> list[list[tuple[str, str]]]:
    """Twelve readers, each with four (film, version) pairs in the order shown."""
    films, dice = list(FILMS), random.Random(33)
    readers = [
        [(films[(place + block) % 4], "ABC"[(k + place + block * ((place + block) % 4)) % 3]) for place in range(4)]
        for block in range(4)
        for k in range(3)
    ]
    seen = collections.Counter((pair, place) for order in readers for place, pair in enumerate(order))
    assert len(seen) == 48 and set(seen.values()) == {1}
    dice.shuffle(readers)
    return readers


def main() -> None:
    """Writes the pictures, the readers' folders, and the plan."""
    src, out = map(pathlib.Path, sys.argv[1:3])
    out.mkdir(parents=True, exist_ok=True)
    lines = json.loads((HERE / "lines.json").read_text())
    with concurrent.futures.ThreadPoolExecutor() as pool:
        list(pool.map(lambda film: draw(src, out, film, lines[film]), FILMS))
    plan = []
    for number, order in enumerate(balanced(), 1):
        folder = out / f"r{number}"
        folder.mkdir(exist_ok=True)
        for place, (film, version) in enumerate(order, 1):
            for part, name in enumerate((f"{film}-1", f"{film}-2", f"{film}-end-{version}"), 1):
                shutil.copy(out / f"{name}.jpg", folder / f"{place}-{part}.jpg")
        voices = [f"Video {place}: \"{lines[film][version]} Open moody.tools.\"" for place, (film, version) in enumerate(order, 1)]
        (folder / "voices.txt").write_text("\n".join(voices) + "\n")
        plan.append([{"film": film, "version": version} for film, version in order])
    (HERE / "readers.json").write_text(json.dumps(plan) + "\n")


main()
