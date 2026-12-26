# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Contacts on V28's run from places, against contacts from geometry: a marble's surface meeting a part or a marble."""

import sys
import json
import numpy as np
import bpy
import run
from contacts import contacts

parts = run.build()
sc = bpy.context.scene
solids = [o for o in sc.objects if o.type == "MESH" and o.rigid_body and o.rigid_body.type == "PASSIVE" and not o.name.startswith("guard")]
tracks, rose = run.simulate(parts)
P = np.array([[list(m.translation) for m in t] for t in tracks])
bpy.context.view_layer.update()


def gap_box(o, pts):
    inv = np.array(o.matrix_world.inverted())
    q = pts @ inv[:3, :3].T + inv[:3, 3]
    v = np.array([x.co for x in o.data.vertices])
    h = v.max(0)
    d = np.maximum(np.abs(q) - h, 0)
    return np.linalg.norm(d, axis=1) - run.RADIUS


tot = [0, 0, 0, 0]
weak = []
json.dump({"P": P.tolist()}, open(sys.argv[-1], "w"))
rel = [round(a * 30) for a in run.RELEASES]
for k in range(5):
    begin = []
    others = [(o.name, gap_box(o, P[k])) for o in solids if o.name != "stopper"] + [
        (f"m{j}", np.linalg.norm(P[k] - P[j], axis=1) - 2 * run.RADIUS) for j in range(5) if j != k
    ]
    for name, g in others:
        for i in range(rel[k] + 3, len(g)):
            if g[i] < 0.012 and g[i - 3 : i].max() > 0.03 and (not begin or all(abs(i - b) > 3 or n != name for b, n in begin)):
                begin.append((i, name))
    found = [(t, s) for t, s in contacts(P[k][rel[k] :], 30)]
    found = [(t + rel[k] / 30, s) for t, s in found if t > 0.1]
    used = set()
    miss = []
    for i, n in begin:
        near = [j for j, (t, s) in enumerate(found) if abs(t * 30 - i) <= 3]
        if near:
            used.add(min(near, key=lambda j: abs(found[j][0] * 30 - i)))
        else:
            miss.append((i, n))
    extra = [(round(t, 2), round(s, 2), P[k][int(t * 30)].round(2).tolist()[::2]) for j, (t, s) in enumerate(found) if j not in used]
    print("RESULT marble", k, "geometry", len(begin), "found", len(found), "missed", miss, "| not in geometry", extra)
