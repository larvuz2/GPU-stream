# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Put the two seconds together: whole frames, and the plate with its rectangles; then compare them."""

import json
import sys
import numpy as np
from pathlib import Path
from PIL import Image

S = Path(sys.argv[1])
L, T = 270, 900
W, H = 810, 1440


def feather(b):
    w, h = b[2] - b[0], b[3] - b[1]
    e = 10
    x = np.minimum(np.arange(w) if b[0] > L else e, np.arange(w)[::-1] if b[2] < L + W else e)
    y = np.minimum(np.arange(h) if b[1] > T else e, np.arange(h)[::-1] if b[3] < T + H else e)
    x = np.broadcast_to(x, (w,))
    y = np.broadcast_to(y, (h,))
    return Image.fromarray((np.outer(np.minimum(y, e) / e, np.minimum(x, e) / e) * 255).astype(np.uint8))


r = json.load(open(S / "tiles/tiles.json"))["frames"]
plate = Image.open(S / "tiles/plate.png").convert("RGB")
(S / "pw").mkdir(exist_ok=True)
(S / "pt").mkdir(exist_ok=True)
err = []
for n, (f, v) in enumerate(sorted(r.items(), key=lambda k: int(k[0]))):
    im = plate.copy()
    for i, b in enumerate(v["boxes"]):
        im.paste(Image.open(S / f"tiles/{int(f):04d}_{i}.png").convert("RGB"), (b[0] - L, b[1] - T), feather(b))
    im.save(S / f"pt/{n:03d}.png")
    wh = Image.open(S / f"whole/{int(f):04d}_0.png").convert("RGB")
    wh.save(S / f"pw/{n:03d}.png")
    e = np.abs(np.asarray(im).astype(float) - np.asarray(wh)).max(2)
    err.append((e.mean(), np.percentile(e, 99.9), e.max(), (e > 12).sum()))
print("mean %.2f p99.9 %.1f max %.0f, pixels over 12: %.0f a frame" % tuple(np.array(err).max(0)[:3].tolist() + [np.array(err)[:, 3].mean()]))
