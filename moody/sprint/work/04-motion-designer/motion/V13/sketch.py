# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Draw V13's island sketch, one picture per state, beside this file."""

import math
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

INK, ACCENT, SHEET, PAPER = (31, 36, 48), (228, 87, 46), (251, 248, 241), (243, 238, 227)
WATER, LAND = (206, 210, 208), (226, 220, 200)
SIZE = (900, 760)
FELL = "/usr/share/fonts/truetype/imfellenglish/IMFeENrm28P.ttf"
BLACK = "/usr/share/fonts/truetype/archivo-black/ArchivoBlack-Regular.ttf"


def bank(y, phase):
    """The wavy edge of a river bank across the panel at height `y`."""
    return [(x, y + 14 * math.sin(x / 90 + phase)) for x in range(0, SIZE[0] + 1, 10)]


def sketch(turn, words):
    """The panel with the island; `turn` paints a country's bank and flag, `words` captions the island."""
    w, h = SIZE
    art = Image.new("RGB", SIZE, SHEET)
    d = ImageDraw.Draw(art)
    top, bottom = bank(200, 0.4), bank(580, 2.1)
    d.polygon(top + bottom[::-1], fill=WATER)
    for name, edge, far in (("FRANCE", top, 0), ("SPAIN", bottom, h)):
        held = turn == name
        d.polygon(edge + [(w, far), (0, far)], fill=ACCENT if held else LAND)
        d.line(edge, fill=INK, width=8)
        d.text((w / 2, 95 if far == 0 else 660), name, font=ImageFont.truetype(BLACK, 84), fill=SHEET if held else INK, anchor="mm")
    for row, x in enumerate((90, 700, 150, 640, 80, 760)):
        y = 260 + row * 52
        d.arc((x, y, x + 60, y + 24), 200, 340, fill=INK, width=4)
    d.ellipse((170, 335, 730, 495), fill=PAPER, outline=INK, width=8)
    for x, y in ((250, 420), (300, 455), (640, 430), (590, 462)):
        d.line((x, y, x, y - 34), fill=INK, width=7)
        d.ellipse((x - 27, y - 80, x + 27, y - 26), fill=(120, 132, 100), outline=INK, width=5)
    if turn:
        d.line((450, 440, 450, 255), fill=INK, width=10)
        d.polygon([(455, 255), (655, 295), (455, 345)], fill=ACCENT, outline=INK, width=6)
    if words:
        d.multiline_text((450, 532), words, font=ImageFont.truetype(FELL, 58), fill=INK, anchor="mm", align="center")
    d.text((w - 24, h - 20), "sketch, not to scale", font=ImageFont.truetype(FELL, 30), fill=SHEET if turn == "SPAIN" else INK, anchor="rs")
    mask = Image.new("L", SIZE, 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, w - 1, h - 1), 34, fill=255)
    card = art.convert("RGBA")
    card.putalpha(mask)
    ImageDraw.Draw(card).rounded_rectangle((3, 3, w - 4, h - 4), 34, outline=INK, width=6)
    return card


if __name__ == "__main__":
    here = Path(__file__).parent
    for name, turn, words in (
        ("spain", "SPAIN", ""),
        ("france", "FRANCE", ""),
        ("peace", "", "peace signed here"),
        ("share", "", "shared by both"),
    ):
        sketch(turn, words).save(here / f"isle-{name}.png")
