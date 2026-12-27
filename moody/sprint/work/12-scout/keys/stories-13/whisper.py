# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Follow a whisper round a circular wall, seen from above: `python3 whisper.py`.

Straight rays that bounce like light off a mirror, no loss, no height, and no wave effects, in a room 34 m across. The
mouth is 0.3 m from the wall. Prints how much of the sound passes within one arm's length of the listener across the
room, of somebody in the middle, and how that changes when the mouth faces the middle.
"""

import numpy as np

R, REACH, SOUND, RAYS = 17.0, 0.6, 343.0, 40000


def near(face: float, spread: float, ear: tuple, length: float) -> tuple:
    """Share of the rays that pass within `REACH` of `ear` along `length` meters, and the first one's meters."""
    at = np.tile([-(R - 0.3), 0.0], (RAYS, 1))
    turn = np.radians(face + spread * np.linspace(-1, 1, RAYS))
    way = np.stack([np.cos(turn), np.sin(turn)], 1)
    ear, gone = np.array(ear), np.zeros(RAYS)
    first = np.full(RAYS, np.inf)
    while (gone < length).any():
        b = (at * way).sum(1)
        step = -b + np.sqrt(np.maximum(b * b - (at * at).sum(1) + R * R, 0))
        along = np.clip(((ear - at) * way).sum(1), 0, step)
        miss = np.linalg.norm(at + along[:, None] * way - ear, axis=1)
        hit = (miss < REACH) & (gone + along < length) & np.isinf(first)
        first[hit] = (gone + along)[hit]
        at = at + step[:, None] * way
        normal = at / R
        way = way - 2 * (way * normal).sum(1)[:, None] * normal
        gone += step
    return np.isfinite(first).mean(), first.min()


if __name__ == "__main__":
    ears = {"child across, at the wall": (R - 0.3, 0.0), "in the middle": (0.0, 0.0)}
    for name, face in (("along the wall", 90), ("at the middle", 0)):
        for who, ear in ears.items():
            share, first = near(face, 30, ear, 1.5 * np.pi * R)
            when = f", first after {first / SOUND:.2f} s" if share else ""
            print(f"mouth {name}: {who}, {100 * share:.0f} of 100 rays{when}")
