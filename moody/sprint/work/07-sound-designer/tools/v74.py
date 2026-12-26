# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V74's final sound: the bed the picture was cut to, and the small noises of a paw, a fish, and a cat.

    /opt/moody-tools/bin/python v74.py DRAFT.mp4 OUT.mp4

No voice. The bed (`media/V74-bed.flac`) keeps the sea, the padding paw, and each push's slide and slop. Added on
the maker's times (`v74/make.py`): bubbles when the fish starts and while it swims alone, a claw's scratch where
each push leaves its mark, two bird chirps in each of the four short days, a soft landing and a brush of fur as
the cat climbs up, sits, and wraps its tail, and a purr from the moment its eyes close.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import synth
from mix import finish, load
from synth import RATE, hz
from v55 import noise, swept

LENGTH = 20.0
BED = Path(__file__).resolve().parent.parent / "media" / "V74-bed.flac"


def brush(length: float, low: float, high: float, seed: int, pan: float) -> np.ndarray:
    """Fur or a claw over wood: noise that swells and dies over the move."""
    return noise(length, low, high, seed, pan) * (np.sin(np.pi * synth.seconds(length) / length) ** 2)[:, None]


def main() -> None:
    """Lay the effects over the bed and put both on the picture."""
    video, out = (Path(a).resolve() for a in sys.argv[1:3])
    music, marks = (np.zeros((round(LENGTH * RATE), 2)) for _ in range(2))
    synth.place(music, load(BED), 0.0)

    def bubbles(at: float, count: int, level: float) -> None:
        for i in range(count):
            synth.place(marks, swept(380 + 90 * i, 900 + 130 * i, 0.055, 0.15), at + 0.09 * i, level)

    bubbles(0.55, 4, 0.14)
    bubbles(1.45, 3, 0.1)
    for at in (4.6, 5.25, 8.4):
        bubbles(at, 2, 0.09)
    bubbles(17.4, 3, 0.07)

    # Each push ends with the claws drawn back over the wood.
    for i, at in enumerate((3.45, 9.85, 11.85, 13.15, 15.1)):
        for claw in range(3):
            synth.place(marks, brush(0.22, 1800, 6500, 900 + 3 * i + claw, -0.45), at + 0.018 * claw, 0.16)

    for i, at in enumerate((6.2, 10.3, 12.08, 13.4)):
        synth.place(marks, swept(2600, 3500, 0.07, 0.4), at, 0.09)
        synth.place(marks, swept(3100, 2500, 0.09, 0.4), at + 0.11 + 0.01 * i, 0.07)

    # The cat: up over the edge, down on the table, the tail round the bowl.
    synth.place(marks, brush(1.0, 300, 2400, 930, -0.5), 14.85, 0.2)
    synth.place(marks, synth.boom(95, 0.3, 931), 16.3, 0.35)
    synth.place(marks, brush(1.5, 600, 3500, 932, 0.1), 16.0, 0.13)
    synth.place(marks, synth.bell(hz("B4"), 1.8, -0.3), 16.7, 0.14)
    t = synth.seconds(LENGTH - 16.6)
    breath = 0.6 + 0.4 * np.sin(2 * np.pi * t / 1.7 - np.pi / 2)
    throb = (0.5 + 0.5 * np.sin(2 * np.pi * 26 * t)) ** 2
    purr = noise(LENGTH - 16.6, 60, 320, 933, -0.3) + synth.stereo(synth.sine(52, t), -0.3) * 0.25
    synth.place(marks, purr * (throb * breath * np.minimum(1, t / 0.6))[:, None], 16.6, 0.22)

    rest = music + synth.room(marks, 0.45, 0.14)
    finish(video, out, np.zeros_like(rest), rest, 0.3)


if __name__ == "__main__":
    main()
