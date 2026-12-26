# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V05's final sound: the maker's notes, one for each tower of a street, in a room over held chords.

    /opt/moody-tools/bin/python v05.py DRAFT.mp4 OUT.mp4

The draft's sound carries the arithmetic, so it is kept: its notes are the remainders the picture draws. Added are
a reverb, a chord every four bars of its pulse in A minor until the number changes at `CHANGE` and in C after it,
a rise and a hit on that change, and bells on the end card.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import synth
from mix import finish, load
from synth import RATE, hz

LENGTH, CHANGE, END = 22.0, 13.0, 19.1
CHORDS = ((0.0, ("A2", "E3", "C4")), (3.25, ("F2", "C3", "A3")), (6.5, ("D2", "A2", "F3")), (9.75, ("E2", "B2", "G#3")),
          (CHANGE, ("C3", "G3", "E4")), (16.0, ("F2", "C3", "A3")), (END, ("C3", "G3", "E4", "D5")))


def main() -> None:
    """Put the draft's notes, the chords, and the change's effects back on its picture."""
    video, out = (Path(a).resolve() for a in sys.argv[1:3])
    size = round(LENGTH * RATE)
    notes, pads, effects = (np.zeros((size, 2)) for _ in range(3))
    synth.place(notes, load(video), 0)
    for (start, chord), end in zip(CHORDS, [*(at for at, _ in CHORDS[1:]), LENGTH]):
        for note in chord:
            synth.place(pads, synth.pad(hz(note), end - start + 0.4, 0.3, 0.6, 1500), start, 0.07)
    synth.place(effects, synth.rise(220, 1.5), CHANGE - 1.5, 0.35)
    synth.place(effects, synth.boom(60, 1.6, 5), CHANGE, 0.55)
    for i, note in enumerate(("E5", "G5", "C6")):
        synth.place(effects, synth.bell(hz(note), 2.2), END + 0.25 * i, 0.16)
    rest = synth.room(notes, 0.6, 0.18) + pads + synth.room(effects, 0.7, 0.15)
    finish(video, out, np.zeros_like(rest), rest, 0.2)


if __name__ == "__main__":
    main()
