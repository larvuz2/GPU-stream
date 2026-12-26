# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V49's final sound: the maker's storm in a bottle, with weight under each strike and a low figure that drives it.

    /opt/moody-tools/bin/python v49.py DRAFT.mp4 OUT.mp4

The draft's sound is timed to the picture (the music box, the switch, thunder, the cork, the fish), so it is kept.
Added, on the maker's times (`v49/make.py`): a drum under each of `STRIKES`, a low plucked figure while the sea is
up, a soft chord before the lamp goes out and after it returns, and a small room.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import synth
from mix import finish, load
from synth import RATE, hz

LENGTH = 20.0
POP, BACK = 14.3, 15.7
STRIKES = (4.9, 6.3, 7.4, 9.0, 10.3, 11.6, 12.4, 13.5, POP)


def main() -> None:
    """Put the draft's sound and the additions on its picture."""
    video, out = (Path(a).resolve() for a in sys.argv[1:3])
    size = round(LENGTH * RATE)
    drawn, drums, music = (np.zeros((size, 2)) for _ in range(3))
    synth.place(drawn, load(video), 0)
    for i, at in enumerate(STRIKES[:-1]):
        synth.place(drums, synth.boom(46 + 5 * (i % 3), 1.8, 20 + i), at + 0.04, 0.22 + 0.02 * i)
    for i, at in enumerate(np.arange(5.0, POP - 0.1, 0.25)):
        note = ("E2", "E2", "G2", "E2", "A#2", "E2", "A2", "F2")[i % 8]
        synth.place(music, synth.pluck(hz(note), 0.8, 0.2 * (-1) ** i, 60 + i % 8), float(at), 0.1 + 0.22 * (at - 5) / 9)
    for start, held in ((0.0, 3.0), (BACK, LENGTH - BACK)):
        for note in ("E3", "B3", "G#4"):
            synth.place(music, synth.pad(hz(note), held, 0.4, 0.5, 1200), start, 0.05)
    finish(video, out, np.zeros_like(drawn), drawn + synth.room(drums, 0.6, 0.2) + synth.room(music, 0.5, 0.15), 0.25)


if __name__ == "__main__":
    main()
