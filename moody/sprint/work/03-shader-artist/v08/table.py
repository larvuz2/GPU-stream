# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V08's descent: the camera's depth in meters at each time, shared by the shader and the words.

`KEYS` holds (seconds, meters, meters per second). Between two keys the depth follows the cubic that
meets both depths and both speeds, so the camera slows beside each subject without stopping and
rushes across the empty water between them.
"""

from __future__ import annotations

KEYS = (
    (0.0, 130.0, 25.0), (2.4, 205.0, 40.0), (4.6, 295.0, 60.0),
    (5.4, 975.0, 40.0), (8.0, 1030.0, 18.0),
    (9.2, 1980.0, 18.0), (11.0, 2025.0, 18.0),
    (12.2, 3785.0, 18.0), (14.4, 3830.0, 18.0),
    (15.25, 5975.0, 45.0), (16.25, 6035.0, 45.0),
    (17.0, 8318.0, 18.0), (19.0, 8360.0, 18.0),
    (20.6, 10815.0, 12.0), (22.0, 10822.0, 0.0), (40.0, 10822.0, 0.0),
)


def depth(t: float) -> float:
    """The camera's depth at `t` seconds."""
    for (a, p, m), (b, q, n) in zip(KEYS, KEYS[1:]):
        if t <= b:
            h, u = b - a, max((t - a) / (b - a), 0.0)
            return (
                (2 * u**3 - 3 * u**2 + 1) * p + (u**3 - 2 * u**2 + u) * h * m
                + (-2 * u**3 + 3 * u**2) * q + (u**3 - u**2) * h * n
            )
    return KEYS[-1][1]


def glsl() -> str:
    """The same curve as GLSL: `depthAt(t)`."""
    count = len(KEYS)
    rows = ", ".join(f"vec3({a:.2f}, {p:.1f}, {m:.1f})" for a, p, m in KEYS)
    return f"""const vec3 KEYS[{count}] = vec3[{count}]({rows});
float depthAt(float t) {{
    for (int i = 0; i < {count - 1}; i++) {{
        vec3 a = KEYS[i], b = KEYS[i + 1];
        if (t <= b.x) {{
            float h = b.x - a.x, u = max((t - a.x) / h, 0.0), v = u * u, w = v * u;
            return (2.0 * w - 3.0 * v + 1.0) * a.y + (w - 2.0 * v + u) * h * a.z + (3.0 * v - 2.0 * w) * b.y + (w - v) * h * b.z;
        }}
    }}
    return KEYS[{count - 1}].y;
}}
"""
