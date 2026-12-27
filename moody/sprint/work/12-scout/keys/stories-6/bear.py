# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Draw the whole photo of the bravest man in the village, whose crop shows him nose to nose with a bear.

`python3 bear.py <out.png>`: a stand-in drawing, 2000x1500, for the trial of LightCraft's crop.
"""

import sys

from PIL import Image, ImageDraw, ImageFilter

W, H = 2000, 1500
im = Image.new("RGB", (W, H), (150, 200, 225))
d = ImageDraw.Draw(im)
d.rectangle((0, 1050, W, H), fill=(120, 165, 90))
for x in range(0, W, 180):  # the real wood behind
    d.polygon([(x, 1060), (x + 90, 420), (x + 180, 1060)], fill=(60, 105, 75))


def bear(cx, cy, s, fur, snout, real):
    """One bear's head at `cx`, `cy`, `s` pixels in radius; the painted one roars, the real one is curious."""
    for k in (-1, 1):
        d.ellipse(
            (
                cx + k * s * 0.75 - s * 0.32,
                cy - s * 1.1,
                cx + k * s * 0.75 + s * 0.32,
                cy - s * 0.46,
            ),
            fill=fur,
        )
    d.ellipse((cx - s, cy - s * 0.9, cx + s, cy + s * 0.9), fill=fur)
    d.ellipse((cx - s * 0.5, cy - s * 0.05, cx + s * 0.5, cy + s * 0.75), fill=snout)
    d.ellipse((cx - s * 0.18, cy, cx + s * 0.18, cy + s * 0.22), fill=(20, 16, 14))
    for k in (-1, 1):
        r = s * (0.13 if real else 0.09)
        d.ellipse(
            (
                cx + k * s * 0.4 - r,
                cy - s * 0.3 - r,
                cx + k * s * 0.4 + r,
                cy - s * 0.3 + r,
            ),
            fill=(20, 16, 14),
        )
    if real:
        d.arc(
            (cx - s * 0.25, cy + s * 0.2, cx + s * 0.25, cy + s * 0.55),
            20,
            160,
            fill=(20, 16, 14),
            width=8,
        )
    else:
        d.ellipse(
            (cx - s * 0.33, cy + s * 0.27, cx + s * 0.33, cy + s * 0.72),
            fill=(120, 20, 20),
        )
        for k in (-1, 1):
            d.polygon(
                [
                    (cx + k * s * 0.24, cy + s * 0.3),
                    (cx + k * s * 0.1, cy + s * 0.3),
                    (cx + k * s * 0.17, cy + s * 0.5),
                ],
                fill=(250, 245, 230),
            )


# the real bear looks over the cloth; its claws hold the upper edge
bear(1330, 235, 150, (96, 62, 38), (190, 150, 110), True)
# the painted cloth, on two poles
d.rectangle((560, 330, 1640, 1130), fill=(108, 128, 92))
for x in range(560, 1640, 120):
    d.polygon([(x, 800), (x + 60, 420), (x + 120, 800)], fill=(70, 92, 68))
d.rectangle((560, 800, 1640, 1130), fill=(132, 120, 80))
bear(1290, 700, 260, (120, 74, 44), (205, 165, 120), False)
d.ellipse((1090, 900, 1500, 1330), fill=(120, 74, 44))
d.rectangle((560, 1130, 1640, H), fill=(120, 165, 90))
for x in (545, 1640):
    d.rectangle((x, 290, x + 18, 1240), fill=(110, 80, 50))
for x in (1235, 1390):
    for k in range(3):
        d.ellipse((x + k * 24, 312, x + 22 + k * 24, 362), fill=(96, 62, 38))
# the man, jaw out, on a fruit crate
d.rectangle((760, 1180, 1010, 1330), fill=(190, 140, 80))
d.line((760, 1255, 1010, 1255), fill=(120, 80, 40), width=8)
d.rectangle((800, 800, 970, 1180), fill=(180, 50, 45))
d.ellipse((790, 590, 980, 810), fill=(240, 195, 160))
d.polygon([(970, 690), (1025, 715), (970, 735)], fill=(240, 195, 160))
d.rectangle((785, 560, 985, 640), fill=(50, 40, 40))
d.line((905, 750, 1010, 742), fill=(50, 40, 40), width=22)
d.ellipse((925, 675, 943, 693), fill=(20, 16, 14))
# whoever holds the pole at the left, bored, with a sandwich
d.rectangle((300, 860, 440, 1240), fill=(70, 100, 160))
d.ellipse((290, 660, 450, 850), fill=(235, 190, 150))
d.line((430, 940, 552, 900), fill=(70, 100, 160), width=44)
d.polygon([(250, 900), (340, 870), (330, 940)], fill=(235, 210, 150))
im.filter(ImageFilter.GaussianBlur(1)).save(sys.argv[1])
