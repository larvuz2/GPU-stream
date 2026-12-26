# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""One second of V28 twice, 810x1440 from the plate: whole frames of the region, and a plate with the moving rectangles.

    trial.py OUT whole|tiles FIRST LAST

Tiles are given to Blender a hundredth of a pixel inside their edges, so rounding never moves one.
"""

import json
import sys
import time
from pathlib import Path
import bpy
import run
import render as R

out, kind, first, last = Path(sys.argv[1]), sys.argv[2], int(sys.argv[3]), int(sys.argv[4])
out.mkdir(exist_ok=True)
REGION = (270, 900, 1080, 2340)
parts = run.build()
tracks, rose = run.simulate(parts)
sc = bpy.context.scene
stop = parts["stopper"]
bpy.ops.rigidbody.world_remove()
for o in [*parts["marbles"], stop]:
    o.animation_data_clear()
for o in list(sc.objects):
    if o.name.startswith("guard"):
        bpy.data.objects.remove(o)
R.dress(parts)
sc.render.threads = 4
stop.location.z = run.TITLE_TOP - 0.4


def draw(p, b):
    s = sc.render
    s.use_border = s.use_crop_to_border = True
    s.border_min_x, s.border_max_x = (b[0] + 0.01) / R.WIDTH, (b[2] + 0.01) / R.WIDTH
    s.border_min_y, s.border_max_y = 1 - (b[3] - 0.01) / R.HEIGHT, 1 - (b[1] - 0.01) / R.HEIGHT
    s.filepath = str(p)
    a = time.time()
    bpy.ops.render.render(write_still=True)
    return time.time() - a


rep = {}
if kind == "tiles":
    for m in parts["marbles"]:
        m.hide_render = True
    rep["plate"] = draw(out / "plate.png", REGION)
    for m in parts["marbles"]:
        m.hide_render = False
rep["frames"] = {}
for f in range(first, last + 1):
    for m, t in zip(parts["marbles"], tracks):
        m.matrix_world = t[f - 1]
    bs = [REGION]
    if kind == "tiles":
        bs = []
        for t in tracks:
            x, y = R.pixel(*t[f - 1].translation)
            b = (max(REGION[0], int(x) - 75), max(REGION[1], int(y) - 70), min(REGION[2], int(x) + 110), min(REGION[3], int(y) + 110))
            if b[2] - b[0] > 8 and b[3] - b[1] > 8:
                bs.append(b)
        bs = R.merge(bs)
    rep["frames"][f] = {"boxes": bs, "seconds": [draw(out / f"{f:04d}_{i}.png", b) for i, b in enumerate(bs)]}
    (out / f"{kind}.json").write_text(json.dumps(rep))
