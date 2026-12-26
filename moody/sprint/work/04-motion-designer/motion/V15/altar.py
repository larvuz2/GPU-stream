# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Draw V15's diagram of the open altarpiece, its lower left panel missing."""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

INK, RED, GOLD, FIELD = (38, 30, 24), (196, 40, 32), (178, 143, 78), (232, 222, 200)
BLACK = "/usr/share/fonts/truetype/archivo-black/ArchivoBlack-Regular.ttf"
UPPER = (100, 190, 150, 190, 150, 190, 100)
LOWER = (190, 190, 330, 190, 190)


def row(d, widths, top, heights, missing=None):
    """A centered register of framed panels; the panel at index `missing` is left empty and marked."""
    x = (1200 - sum(widths) - 8 * (len(widths) - 1)) // 2
    for index, (width, height) in enumerate(zip(widths, heights)):
        y = top + max(heights) - height
        if index == missing:
            d.rectangle((x, y, x + width, y + height), fill=INK)
            for step in range(0, 2 * (width + height), 44):
                d.line((x + max(0, step - height), y + min(step, height), x + min(step, width), y + max(0, step - width)), fill=RED, width=4)
            d.rectangle((x, y, x + width, y + height), outline=RED, width=14)
            d.text((x + width / 2, y + height / 2), "?", font=ImageFont.truetype(BLACK, 170), fill=FIELD, anchor="mm", stroke_width=6, stroke_fill=INK)
        else:
            d.rectangle((x, y, x + width, y + height), fill=GOLD, outline=INK, width=8)
            d.ellipse((x + width * 0.3, y + height * 0.14, x + width * 0.7, y + height * 0.14 + width * 0.4), fill=INK)
            d.polygon([(x + width * 0.5, y + height * 0.3), (x + width * 0.82, y + height - 20), (x + width * 0.18, y + height - 20)], fill=INK)
        x += width + 8


if __name__ == "__main__":
    art = Image.new("RGB", (1200, 940), FIELD)
    draw = ImageDraw.Draw(art)
    row(draw, UPPER, 40, (400, 330, 360, 420, 360, 330, 400))
    row(draw, LOWER, 490, (370,) * 5, missing=0)
    draw.text((600, 900), "diagram: the altarpiece, open", font=ImageFont.truetype(BLACK, 34), fill=INK, anchor="mm")
    art.save(Path(__file__).parent / "altar.png")
