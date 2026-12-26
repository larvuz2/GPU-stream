# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Draw the hand-lettered words of the film as gray pictures that the painter reads: width, height, then one byte a pixel."""

import struct
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

WORDS = ["6 trillion miles", "Sirius 9", "Vega 25", "Arcturus 37", "Altair 17", "Pollux 34", "Capella 42", "Aldebaran 65", "moody.tools", "in one year"]
face = subprocess.run(["fc-match", "-f", "%{file}", "Caveat Brush"], capture_output=True, text=True, check=True).stdout
font = ImageFont.truetype(face, 130)
out = b""
for word in WORDS:
    picture = Image.new("L", (int(font.getlength(word)) + 40, 180), 0)
    ImageDraw.Draw(picture).text((20, 88), word, font=font, fill=255, anchor="lm")
    out += struct.pack("ii", *picture.size) + picture.tobytes()
Path(sys.argv[1]).write_bytes(out)
