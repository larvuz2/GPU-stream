# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Draw V14's color words, each printed in an ink that is not the color it names."""

from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

BLACK = "/usr/share/fonts/truetype/archivo-black/ArchivoBlack-Regular.ttf"
INKS = {"red": (255, 75, 75), "blue": (74, 140, 255), "green": (63, 203, 107), "yellow": (255, 210, 63)}

if __name__ == "__main__":
    here = Path(__file__).parent
    for word, ink in (("BLUE", "red"), ("YELLOW", "green"), ("RED", "blue")):
        font = ImageFont.truetype(BLACK, 250)
        # Trimmed to its letters, so each word can be laid as wide as the safe area.
        left, top, right, bottom = font.getbbox(word)
        art = Image.new("RGBA", (int(right - left) + 20, int(bottom - top) + 20))
        ImageDraw.Draw(art).text((10 - left, 10 - top), word, font=font, fill=INKS[ink])
        art.save(here / f"word-{word.lower()}.png")
