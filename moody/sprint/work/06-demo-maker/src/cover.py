# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Cuts V40's cover from a frame of the visualizer: a square around its shape, with the piece's name.

    /opt/moody-tools/bin/python -I cover.py <frame> <out.jpg>
"""

import subprocess
import sys

from PIL import Image, ImageDraw, ImageFont


def main() -> None:
    """Writes the cover."""
    frame, out = sys.argv[1:3]
    # The shape's center is at (512, 600) of the 1080x1920 frame.
    cover = Image.open(frame).convert("RGB").crop((12, 120, 1012, 1120))
    path = subprocess.run(["fc-match", "-f", "%{file}", "Archivo Black"], capture_output=True, text=True, check=True).stdout
    ImageDraw.Draw(cover).text((500, 915), "WEIGHT", font=ImageFont.truetype(path, 92), fill=(255, 255, 255), anchor="mm")
    cover.save(out, quality=92)


if __name__ == "__main__":
    main()
