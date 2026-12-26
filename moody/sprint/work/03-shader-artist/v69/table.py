# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V69's clock and camera, shared by the shader and the words.

`FOLDS` are the fold times of the Sound designer's bed (`V69-bed.json`), except that the count holds after the
folds a line is about (14, 23, and 27), so those and the folds around them have their own times.
`KEYS` holds the camera: seconds and the meters that span 700 px. The camera follows the stack's top until
about 12.5 s, then falls behind, and only pulls all the way back after the last fold.
"""

from __future__ import annotations

import math


FOLDS = (
    0.1, 0.554, 1.008, 1.462, 1.916, 2.371, 2.825, 3.279, 3.733, 4.187, 4.641, 5.095, 5.549, 6.003,
    7.25, 7.85, 8.17, 8.49, 8.81, 9.13, 9.45, 9.77, 10.091, 11.05, 11.45, 11.75, 12.15,
    12.95, 13.4, 13.6, 13.75, 13.9, 14.048, 14.372, 14.684, 14.982, 15.267, 15.54, 15.799,
    16.046, 16.279, 16.5,
)
KEYS = (
    (0.0, 0.022), (2.7, 0.022), (4.3, 0.15), (6.1, 2.1), (7.6, 14.0), (9.1, 220.0), (10.3, 1150.0),
    (11.2, 3500.0), (12.1, 17000.0), (13.6, 70000.0), (15.2, 4.0e5), (16.6, 4.0e6), (17.8, 4.8e8),
    (99.0, 4.8e8),
)
# Steps of the smoothing: the camera's scale at t is the mean of the straight segments around t.
SPREAD = (-0.3, -0.2, -0.1, 0.0, 0.1, 0.2, 0.3)


def straight(t: float) -> float:
    """log10 of the camera's span at `t`, along straight segments between the keys."""
    for (a, p), (b, q) in zip(KEYS, KEYS[1:]):
        if t <= b:
            u = max((t - a) / (b - a), 0.0)
            return math.log10(p) + (math.log10(q) - math.log10(p)) * u
    return math.log10(KEYS[-1][1])


def view(t: float) -> float:
    """log10 of the meters that span 700 px at `t`."""
    return sum(straight(t + step) for step in SPREAD) / len(SPREAD)


def glsl() -> str:
    """The same as GLSL: `FOLD` and `viewAt(t)`."""
    folds = ", ".join(f"{f:.3f}" for f in FOLDS)
    keys = ", ".join(f"vec2({t:.2f}, {math.log10(v):.5f})" for t, v in KEYS)
    steps = " + ".join(f"straight(t + ({s:.2f}))" for s in SPREAD)
    n = len(KEYS)
    return f"""const float FOLD[42] = float[42]({folds});
const vec2 KEY[{n}] = vec2[{n}]({keys});
float straight(float t) {{
    for (int i = 0; i < {n - 1}; i++) {{
        if (t <= KEY[i + 1].x) return mix(KEY[i].y, KEY[i + 1].y, max((t - KEY[i].x) / (KEY[i + 1].x - KEY[i].x), 0.0));
    }}
    return KEY[{n - 1}].y;
}}
float viewAt(float t) {{ return ({steps}) / {len(SPREAD)}.0; }}
"""
