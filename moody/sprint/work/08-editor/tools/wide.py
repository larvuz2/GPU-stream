# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Set the launch film in a 16:9 frame for a place that is wide, card E25.

    /opt/moody-tools/bin/python moody/sprint/work/08-editor/tools/wide.py [--sheet sheet.jpg]

The frame is the Launch lead's (`L23-wide.md`): the upright film of `launch.py`, unchanged, on the left, and
beside it one line for each of its four parts, lit while that part plays, with the address under them. The
ending shows all four again, so there all four are lit. Nothing is rendered again and the sound is the film's
own, copied.

The film's note about the chat is too small to read at this size, so it is written again under the lines while
the chat is on screen.

Reads ``L19-launch.mp4`` from this seat's ``media`` and writes ``L19-wide.mp4`` and ``L19-wide.json`` beside it.
Exits with an error at 12 MB or more.
"""

from __future__ import annotations

import argparse
import json
import subprocess
import sys
import tempfile
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

from launch import BOLD, BRAND, ENDING, FONT, INK, LENGTH, MOST_BYTES, NOTE, OUT, PARTS

WIDTH, HEIGHT = 1920, 1080
FILM_WIDTH, FILM_LEFT = 608, 150
LEFT, FIRST, STEP = 920, 250, 130
DIM, LIT = (112, 109, 124), (255, 255, 255)
LINES = ("Pick the look first", "Blender, in a browser tab", "A floor plan you keep as DXF", "Drawn in code")
ADDRESS = "Open moody.tools"


def side(lit: set[int], note: bool, out: Path) -> None:
    """Draw the frame around the film with the lines numbered in `lit` shown as playing."""
    frame = Image.new("RGB", (WIDTH, HEIGHT), INK)
    draw = ImageDraw.Draw(frame)
    line, ask = ImageFont.truetype(BOLD, 58), ImageFont.truetype(BOLD, 52)
    for number, text in enumerate(LINES):
        y = FIRST + STEP * number
        if number in lit:
            draw.rounded_rectangle((LEFT - 52, y - 34, LEFT - 38, y + 34), 7, fill=BRAND)
        draw.text((LEFT, y), text, font=line, fill=LIT if number in lit else DIM, anchor="lm")
    y = FIRST + STEP * len(LINES) + 40
    wide = draw.textlength(ADDRESS, font=ask)
    draw.rounded_rectangle((LEFT - 4, y - 52, LEFT + wide + 88, y + 52), 52, fill=BRAND)
    draw.text((LEFT + 42, y), ADDRESS, font=ask, fill=INK, anchor="lm")
    if note:
        draw.text((LEFT, HEIGHT - 70), NOTE, font=ImageFont.truetype(FONT, 28), fill=(154, 152, 166), anchor="lm")
    frame.save(out)


def spans() -> list[tuple[float, float, set[int], bool]]:
    """Each stretch of the film with one look for the frame: start, end, lit lines, and whether the chat shows."""
    found, at = [], 0.0
    for number, part in enumerate(PARTS):
        if part.chat:
            found.append((at, at + part.chat, {number}, True))
        if part.seconds - part.chat > 0.01:
            found.append((at + part.chat, at + part.seconds, {number}, False))
        at += part.seconds
    return [*found, (ENDING, LENGTH, set(range(len(LINES))), False)]


def main() -> None:
    """Make the wide film and its `.json`, and check its size."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("--sheet", type=Path, help="also write a frame every three seconds as one picture")
    arguments = parser.parse_args()
    source, out = OUT / "L19-launch.mp4", OUT / "L19-wide.mp4"
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        inputs, graph = ["-i", str(source)], [f"color=c=black:s={WIDTH}x{HEIGHT}:r=30:d={LENGTH}[l0]"]
        for number, (start, end, lit, note) in enumerate(spans()):
            drawn = work / f"side{number}.png"
            side(lit, note, drawn)
            inputs += ["-i", str(drawn)]
            graph.append(f"[l{number}][{number + 1}:v]overlay=enable='gte(t,{start:.3f})*lt(t,{end + 0.001:.3f})'[l{number + 1}]")
        graph.append(f"[0:v]scale={FILM_WIDTH}:{HEIGHT}:flags=lanczos,setsar=1[film]")
        graph.append(f"[l{len(spans())}][film]overlay={FILM_LEFT}:0:shortest=1,format=yuv420p[v]")
        most = int(MOST_BYTES * 8 * 0.95 / LENGTH) - 192_000
        subprocess.run(
            ["ffmpeg", "-v", "error", "-y", *inputs, "-filter_complex", ";".join(graph), "-map", "[v]", "-map", "0:a",
             "-c:v", "libx264", "-preset", "slow", "-crf", "20", "-maxrate", str(most), "-bufsize", str(2 * most),
             "-c:a", "copy", "-movflags", "+faststart", str(out)],
            check=True,
        )  # fmt: skip
    facts = json.loads((OUT / "L19-launch.json").read_text(encoding="utf-8"))
    facts.update(
        title="Moody, four things it does (16:9)",
        style="the upright launch film in a 16:9 frame, one line beside it for each part",
        remake="/opt/moody-tools/bin/python moody/sprint/work/08-editor/tools/wide.py",
    )
    facts["claims"] += [{"text": line, "source": "The part of the film it names, and that part's claims above"} for line in LINES]
    (OUT / "L19-wide.json").write_text(json.dumps(facts, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    size = out.stat().st_size
    print(f"{size} bytes")
    if size >= MOST_BYTES:
        sys.exit("12 MB or more")
    if arguments.sheet:
        subprocess.run(
            ["ffmpeg", "-v", "error", "-y", "-i", str(out), "-vf", "fps=1/3,scale=480:270,tile=3x6", "-frames:v", "1", str(arguments.sheet)],
            check=True,
        )


if __name__ == "__main__":
    main()
