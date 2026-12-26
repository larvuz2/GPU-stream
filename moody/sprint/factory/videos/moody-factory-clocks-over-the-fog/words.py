# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Draw the words on the phone's tab as a gray picture that the painter reads: width, height, then one byte a pixel."""

import struct
import subprocess
import sys
from pathlib import Path

from PIL import Image, ImageDraw, ImageFont

FACE = subprocess.run(["fc-match", "-f", "%{file}", "Archivo Black"], capture_output=True, text=True, check=True).stdout
font = ImageFont.truetype(FACE, 64)
picture = Image.new("L", (560, 112), 0)
ImageDraw.Draw(picture).text((280, 54), "Saved at home", font=font, fill=255, anchor="mm")
Path(sys.argv[1]).write_bytes(struct.pack("ii", *picture.size) + picture.tobytes())
