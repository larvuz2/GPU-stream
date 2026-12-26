# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The race of V78, computed once and written as constant tables the shader reads.

Every drop is a position and a radius at ten samples a second, in the pixels of a 1080x1920 frame with y
down. Each is stepped between waypoints that fall on the turns of the Sound designer's bed: a drop's speed
is eased from one waypoint to the next, so it sticks and slips as water on glass does, and its radius is
where its water goes: the fat one loses it to its track, ours gains what it swallows. It is staged, not a
fluid solver.
"""

from __future__ import annotations

SECONDS, STEP = 18.0, 0.1
SAMPLES = int(SECONDS / STEP) + 1
FINISH = 1400.0

# (time, x, y, radius)
OURS = (
    (0.0, 430, 560, 34), (1.6, 432, 574, 34), (2.5, 434, 590, 35), (2.8, 436, 604, 55), (3.6, 430, 618, 50),
    (4.6, 434, 628, 50), (5.4, 426, 668, 51), (6.4, 428, 674, 51), (7.0, 440, 712, 52), (8.4, 437, 718, 52),
    (9.0, 448, 752, 53), (10.5, 450, 760, 53), (11.2, 500, 790, 54), (12.2, 665, 850, 55), (13.0, 694, 960, 56),
    (14.0, 708, 1150, 57), (14.35, 704, 1225, 57), (15.0, 700, 1372, 58), (18.0, 700, 1374, 58),
)
FAT = (
    (0.0, 705, 650, 84), (3.9, 708, 668, 85), (4.3, 712, 700, 85), (5.0, 682, 820, 76), (5.7, 690, 850, 74),
    (6.5, 718, 990, 64), (7.3, 712, 1010, 62), (8.2, 704, 1110, 52), (9.3, 742, 1150, 46), (10.5, 838, 1205, 38),
    (18.0, 842, 1212, 36),
)
# The neighbor that runs into ours at the swallow, and is gone into it.
NEIGHBOR = (
    (0.0, 462, 400, 40), (1.5, 465, 408, 40), (2.1, 458, 470, 41), (2.5, 446, 552, 42), (2.8, 436, 604, 0),
    (18.0, 436, 604, 0),
)


# How far right of its waypoints each lane stands, which keeps every drop and its track off the child's face.
OURS_SHIFT, FAT_SHIFT = 235, 175

# The drops are drawn larger than the waypoints' radii, for a phone.
GROWN = 1.3


def sample(path: tuple[tuple[float, float, float, float], ...], t: float) -> tuple[float, float, float]:
    """Position and radius at `t`, eased between the two waypoints around it."""
    for (t0, x0, y0, r0), (t1, x1, y1, r1) in zip(path, path[1:]):
        if t <= t1:
            u = (t - t0) / (t1 - t0)
            u = 0.4 * u + 0.6 * u * u * (3 - 2 * u)
            return x0 + (x1 - x0) * u, y0 + (y1 - y0) * u, r0 + (r1 - r0) * u
    return path[-1][1], path[-1][2], path[-1][3]


def glsl() -> str:
    """The three drops' tables, one after another, as GLSL constants."""
    lines = [f"const int SAMPLES = {SAMPLES};", f"const float FINISH = {FINISH};"]
    rows = [
        "vec3({:.1f},{:.1f},{:.1f})".format(x + shift, y, r * GROWN)
        for path, shift in ((OURS, OURS_SHIFT), (FAT, FAT_SHIFT), (NEIGHBOR, OURS_SHIFT))
        for x, y, r in (sample(path, i * STEP) for i in range(SAMPLES))
    ]
    lines.append(f"const vec3 PATH[{len(rows)}] = vec3[]({','.join(rows)});")
    return "\n".join(lines) + "\n"
