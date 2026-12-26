# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V05's final sound: the maker's notes, one for each tower of a street, in a room over held chords.

    /opt/moody-tools/bin/python v05.py DRAFT.mp4 OUT.mp4

The draft's sound carries the arithmetic, so it is kept: its notes are the remainders the picture draws. Added are
a reverb, a chord every four bars of its pulse in A minor until the number changes at `CHANGE` and in C after it,
a click and a climbing string for each floor of the two towers, a pass-by as the city lies down and stands up,
clicks while the number rolls, a rise and a hit on the change, and bells on the end card. Much of this is low,
so the whole is then voiced for a phone speaker (`for_a_phone`).
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import synth
from mix import finish, load
from pedalboard import HighpassFilter, LowpassFilter, PitchShift
from synth import RATE, hz

LENGTH, CHANGE, END = 23.0, 14.2, 20.2
# The two towers built by hand, as `v05.glsl` times them: (first floor's second, seconds for all, floors).
TOWERS = ((5.0, 1.2, 18), (6.9, 0.9, 12))
# The city lies flat for the towers from the first of these seconds and stands again from the second.
FLAT, ROLL = (3.2, 8.1), 13.4
CHORDS = ((0.0, ("A2", "E3", "C4")), (3.25, ("F2", "C3", "A3")), (6.5, ("D2", "A2", "F3")), (9.75, ("E2", "B2", "G#3")),
          (11.95, ("A2", "E3", "B3")),
          (CHANGE, ("C3", "G3", "E4")), (17.2, ("F2", "C3", "A3")), (END, ("C3", "G3", "E4", "D5")))


def for_a_phone(sound: np.ndarray) -> np.ndarray:
    """The sound with part of its lows moved up to where a phone speaker reaches.

    The draft's notes and the chords sit largely below 300 Hz, which a phone drops. That band is added again an
    octave up, so the same notes and chords are heard there, and part of the band under 200 Hz is taken out.
    """
    low = synth.filtered(sound, LowpassFilter(200), LowpassFilter(200))
    band = synth.filtered(sound, LowpassFilter(320), LowpassFilter(320))
    above = synth.filtered(synth.filtered(band, PitchShift(12)), HighpassFilter(220), HighpassFilter(220), LowpassFilter(2500))
    return sound - 0.5 * low + 1.1 * above


def main() -> None:
    """Put the draft's notes, the chords, and the change's effects back on its picture."""
    video, out = (Path(a).resolve() for a in sys.argv[1:3])
    size = round(LENGTH * RATE)
    notes, pads, effects = (np.zeros((size, 2)) for _ in range(3))
    synth.place(notes, load(video), 0)
    for (start, chord), end in zip(CHORDS, [*(at for at, _ in CHORDS[1:]), LENGTH]):
        for note in chord:
            synth.place(pads, synth.pad(hz(note), end - start + 0.4, 0.3, 0.6, 1500), start, 0.07)
    for at, span, floors in TOWERS:
        for i in range(floors):
            step = at + span * (i + 0.5) / floors
            synth.place(effects, synth.tick(40 + i), step, 0.3)
            synth.place(effects, synth.pluck(220 * 2 ** (i / 12), 0.5, -0.2, 700 + i), step, 0.14)
        synth.place(effects, synth.bell(hz("A5"), 1.4), at + span, 0.14)
    for at in FLAT:
        synth.place(effects, synth.whoosh(0.9, 31), at, 0.35)
    for i in range(12):
        # The number rolls with a smoothstep, so its clicks crowd the middle.
        share = np.interp((i + 0.5) / 12, *(lambda x: (x * x * (3 - 2 * x), x))(np.linspace(0, 1, 101)))
        synth.place(effects, synth.tick(80 + i), ROLL + (CHANGE - ROLL) * float(share), 0.35)
    synth.place(effects, synth.rise(220, 1.5), CHANGE - 1.5, 0.35)
    synth.place(effects, synth.boom(60, 1.6, 5), CHANGE, 0.55)
    for i, note in enumerate(("E5", "G5", "C6")):
        synth.place(effects, synth.bell(hz(note), 2.2), END + 0.25 * i, 0.16)
    rest = synth.room(notes, 0.6, 0.18) + pads + synth.room(effects, 0.7, 0.15)
    rest = for_a_phone(rest)
    finish(video, out, np.zeros_like(rest), rest, 0.2)


if __name__ == "__main__":
    main()
