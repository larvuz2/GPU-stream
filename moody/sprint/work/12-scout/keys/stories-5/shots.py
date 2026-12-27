# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Draw 36 dusk photos of one meadow, each with one stroke of light, that together are a girl with a camera.

`python3 shots.py <folder> <grain>`: the grain is the noise of each photo, of 255.
"""

import json
import math
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw, ImageFilter

out = Path(sys.argv[1])
W, H = 720, 900
rng = np.random.default_rng(3)
y = np.linspace(0, 1, H)[:, None]
base = np.zeros((H, W, 3), float)
top = np.array([14, 20, 46])
low = np.array([52, 44, 74])
base[:] = (top + (low - top) * y)[:, None, :].repeat(W, 1)
im = Image.fromarray(base.astype("uint8"))
d = ImageDraw.Draw(im)
d.polygon(
    [(0, H), (0, 760), (200, 735), (450, 765), (W, 740), (W, H)], fill=(10, 16, 18)
)
for x in range(0, W, 7):
    h = rng.integers(20, 60)
    d.line(
        [(x, H - 120), (x + rng.integers(-8, 8), H - 130 - h)],
        fill=(10, 16, 18),
        width=3,
    )


def arc(cx, cy, rx, ry, a, b, n=40):
    return [
        (
            cx + rx * math.cos(math.radians(a + (b - a) * i / n)),
            cy + ry * math.sin(math.radians(a + (b - a) * i / n)),
        )
        for i in range(n + 1)
    ]


paths = [
    arc(360, 330, 170, 190, -215, 35, 60),  # hair
    [(222, 430), (190, 470), (180, 520)],
    [(498, 430), (530, 470), (540, 520)],  # plaits
    arc(360, 350, 140, 150, 20, 160, 40),  # chin
    [(270, 330), (450, 330), (450, 430), (270, 430), (270, 330)],  # camera
    arc(360, 380, 36, 36, 0, 360, 36),
    arc(360, 380, 16, 16, 0, 360, 18),
    [(300, 330), (310, 308), (345, 308), (352, 330)],
    arc(360, 452, 40, 22, 20, 160, 16),  # smile
    [(270, 505), (230, 620), (490, 620), (450, 505)],  # dress
    [(245, 560), (225, 470), (272, 410)],
    [(475, 560), (495, 470), (448, 410)],
]  # arms
pts = []


def walk(p, step=6):
    r = [p[0]]
    for a, b in zip(p, p[1:]):
        n = max(1, int(math.dist(a, b) / step))
        r += [
            (a[0] + (b[0] - a[0]) * i / n, a[1] + (b[1] - a[1]) * i / n)
            for i in range(1, n + 1)
        ]
    return r


segs = []
L = 16
for p in paths:
    q = walk(p)
    segs += [q[i : i + L + 1] for i in range(0, len(q) - 1, L)]
print(len(segs), "photos")
for i, s in enumerate(segs):
    g = Image.new("RGB", (W, H))
    gd = ImageDraw.Draw(g)
    gd.line(s, fill=(150, 190, 60), width=14, joint="curve")
    g = g.filter(ImageFilter.GaussianBlur(9))
    c = Image.new("RGB", (W, H))
    cd = ImageDraw.Draw(c)
    cd.line(s, fill=(240, 255, 150), width=4, joint="curve")
    c = c.filter(ImageFilter.GaussianBlur(1))
    a = (
        np.asarray(im, float)
        + np.asarray(g, float)
        + np.asarray(c, float)
        + rng.normal(0, float(sys.argv[2]), (H, W, 3))
    )
    Image.fromarray(a.clip(0, 255).astype("uint8")).save(out / f"p{i}.png")
(out / "n.json").write_text(json.dumps(len(segs)))
