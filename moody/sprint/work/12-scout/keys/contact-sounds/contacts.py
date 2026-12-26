# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Contacts read from a rigid body's recorded places, one place a frame."""

import numpy as np

GRAVITY = 9.81


def contacts(places, fps: int, floor: float = 0.55, wait: int = 3) -> list[tuple[float, float]]:
    """Every hit as (seconds from the first place, strength in m/s).

    A hit is where the velocity changes by more than gravity explains. It falls
    between two places, so its change is shared by two steps: their sum is the
    strength, and the second step's share says how far into the frame it came.
    `floor` is the weakest hit kept, `wait` the frames before another may follow.
    """
    p = np.asarray(places, float)
    jump = np.diff(p, 2, axis=0) * fps
    jump[:, 2] += GRAVITY / fps
    jump = np.vstack([jump, np.zeros(3)])
    size = np.linalg.norm(jump, axis=1)
    found, last = [], -wait - 1
    for i in range(len(size) - 1):
        if size[i] > floor and i - last > wait:
            both = float(np.linalg.norm(jump[i] + jump[i + 1]))
            share = min(1.0, float(size[i + 1]) / both) if both else 0.0
            found.append(((i + 1 + share) / fps, max(both, float(size[i]))))
            last = i
    return found
