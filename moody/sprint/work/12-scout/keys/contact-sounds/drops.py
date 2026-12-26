# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Do contacts read from the keys come at the right frame? Balls dropped from known heights, against the time physics gives."""

import bpy
import math
import run

FPS = 30
bpy.ops.wm.read_factory_settings(use_empty=True)
sc = bpy.context.scene
sc.render.fps = FPS
bpy.ops.rigidbody.world_add()
w = sc.rigidbody_world
w.substeps_per_frame = w.solver_iterations = 40
f = run.cube("floor", (0, 0, -0.05), (20, 2, 0.1), bevel=0)
run.body(f, "PASSIVE", "BOX", 0.5, 0.5)
drops = [0.3, 0.7, 1.3, 2.1, 3.2, 4.5]
r = 0.17
bs = []
for i, h in enumerate(drops):
    b = run.sphere(f"b{i}", (i - 3, 0, r + h), r)
    run.body(b, "ACTIVE", "SPHERE", 0.5, 0.6)
    b.rigid_body.linear_damping = 0
    bs.append(b)
tr = [[] for _ in bs]
for n in range(1, 61):
    sc.frame_set(n)
    for t, b in zip(tr, bs):
        t.append(tuple(b.matrix_world.translation))


def contacts(p, floor=0.55, wait=3):
    """(seconds, strength in m/s): where the speed jumps by more than gravity explains; a hit falls across two steps, so both are added."""
    g = 9.81 / FPS
    j = (
        [(0, 0, 0)]
        + [tuple((p[i + 1][k] - 2 * p[i][k] + p[i - 1][k]) * FPS + (g if k == 2 else 0) for k in range(3)) for i in range(1, len(p) - 1)]
        + [(0, 0, 0)]
    )
    out, last = [], -9
    for i in range(1, len(j) - 1):
        if math.hypot(*j[i]) > floor and i - last > wait:
            both = tuple(x + y for x, y in zip(j[i], j[i + 1]))
            size = math.hypot(*j[i]), math.hypot(*both)
            share = size[1] and min(1, math.hypot(*j[i + 1]) / size[1])
            out.append((round((i + share) / FPS, 3), round(max(size), 2)))
            last = i
    return out


for h, t in zip(drops, tr):
    v = math.sqrt(2 * 9.81 * h)
    c = contacts(t)
    true = math.sqrt(2 * h / 9.81)
    print(
        "RESULT drop %.1f true %.3f s at %.2f m/s | found" % (h, true, v),
        c,
        "| off %+.1f ms" % (1000 * (c[0][0] - true)),
        "| z",
        [round(q[2] - r, 2) for q in t[int(true * 30) - 1 : int(true * 30) + 9]],
    )
