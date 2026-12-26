# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Time whole frames against the plate's tiles on the same frames, all in one process, four threads."""

import json
import sys
import time
from pathlib import Path
import bpy
import run
import render as R

out = Path(sys.argv[1])
out.mkdir(exist_ok=True)
frames = [int(a) for a in sys.argv[2:]]
t0 = time.time()
parts = run.build()
tracks, rose = run.simulate(parts)
sim = time.time() - t0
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
h = lambda f: run.TITLE_TOP - 0.4 + min(1.0, max(0, f - rose) / 8) * (run.rest_z(0.75) - run.TITLE_TOP + 0.4)


def place(f):
    for m, t in zip(parts["marbles"], tracks):
        m.matrix_world = t[f - 1]
    stop.location.z = h(f)


def boxes(f):
    b = []
    for t in tracks:
        x, y = R.pixel(*t[f - 1].translation)
        b.append((max(0, int(x) - 75), max(0, int(y) - 70), min(R.WIDTH, int(x) + 110), min(R.HEIGHT, int(y) + 110)))
    x, y = R.pixel(0.75, 0, h(f))
    if rose and f >= rose:
        b.append((int(x) - 60, int(y) - 80, int(x) + 100, int(y) + 80))
    return R.merge([c for c in b if c[2] - c[0] > 8 and c[3] - c[1] > 8])


def timed(p, box=None):
    a = time.time()
    R.draw(p, box)
    return time.time() - a


rep = {"sim": sim, "rose": rose, "frames": []}
place(1)
for o in [*parts["marbles"], stop]:
    o.hide_render = True
rep["plate_first"] = timed(out / "plate.png")
rep["plate_again"] = timed(out / "plate.png")
for o in [*parts["marbles"], stop]:
    o.hide_render = False
for f in frames:
    place(f)
    bs = boxes(f)
    r = {"frame": f, "boxes": bs, "share": sum((b[2] - b[0]) * (b[3] - b[1]) for b in bs) / (R.WIDTH * R.HEIGHT)}
    r["tiles"] = [timed(out / f"t{f}_{i}.png", b) for i, b in enumerate(bs)]
    r["whole"] = timed(out / f"w{f}.png")
    sc.render.resolution_percentage = 80
    r["whole1080"] = timed(out / f"s{f}.png")
    sc.render.resolution_percentage = 100
    rep["frames"].append(r)
    print(json.dumps(r), flush=True)
(out / "report.json").write_text(json.dumps(rep))
print({k: v for k, v in rep.items() if k != "frames"})
