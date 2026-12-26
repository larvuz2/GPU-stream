# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V28's virtual camera: what it sees of the plate, frame by frame.

It moves across the finished still, so `render.py` draws only the tiles it will
see and `make.py` crops to it. It follows the leading marble close up, then the
gold one. Its foot stays above the sign until the red marble lands there, so
the ending is not given away. Coordinates are those of a 1350x2400 plate.
"""

import numpy as np

FPS, FRAMES = 30, 660
UNIT, MIDDLE = 2400 / 11.25, 5.175
SIGN_TOP, LANDS = 2.55, 9.25
# (seconds, value) of the zoom.
ZOOM = [(0.0, 1.9), (0.4, 1.9), (3.0, 1.75), (13.0, 1.75), (15.0, 1.65), (18.0, 1.55), (19.2, 1.35), (22.0, 1.39)]


def ease(t: np.ndarray, start: float, end: float) -> np.ndarray:
    """A smooth step from 0 at `start` to 1 at `end`."""
    s = np.clip((t - start) / (end - start), 0.0, 1.0)
    return s * s * (3 - 2 * s)


def path(marbles: list) -> list:
    """The crop (left, top, right, bottom) of every frame, from each frame's marble positions."""
    t = np.arange(FRAMES) / FPS
    p = np.array(marbles)
    lead, gold = p[:, 0], p[:, 4]
    turn = ease(t, 12.4, 14.2)
    x = lead[:, 0] * (1 - turn) + gold[:, 0] * turn
    z = lead[:, 2] * (1 - turn) + gold[:, 2] * turn + 0.6
    last = ease(t, 17.8, 19.4)
    x, z = x * (1 - last), z * (1 - last) + 3.75 * last
    weights = np.exp(-0.5 * (np.arange(-30, 31) / 11.0) ** 2)
    weights /= weights.sum()
    x, z = (np.convolve(np.pad(v, 30, "edge"), weights, "valid") for v in (x, z))
    times, zooms = zip(*ZOOM)
    zoom = np.interp(t, times, zooms)
    floor = (SIGN_TOP + 1200 / zoom / UNIT) * (1 - ease(t, LANDS, LANDS + 1.2))
    z = np.maximum(z, floor)
    w, h = 1350 / zoom, 2400 / zoom
    left = np.clip(675 + x * UNIT - w / 2, 0, 1350 - w)
    top = np.clip(1200 - (z - MIDDLE) * UNIT - h / 2, 0, 2400 - h)
    return [tuple(map(float, box)) for box in zip(left, top, left + w, top + h)]
