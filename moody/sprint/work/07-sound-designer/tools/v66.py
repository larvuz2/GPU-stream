# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V66's final sound: a shy ghost in an elevator, three riders who scream, and a child who needs its glow.

    /opt/moody-tools/bin/python v66.py DRAFT.mp4 OUT.mp4

Every time is the maker's (`v66/make.py`). There is no voice, so the sound tells the story: a motor that hums
between floors and stops while the doors are open, one bell a floor climbing until the top floor's, a sliding
yelp for each rider with what they drop after it, and a small plucked figure for the ghost that falls in a minor
color after each fright. The lamp dies with the motor, the flashlight only clicks, and the tune that starts when
the child looks up is the ghost's own figure turned major.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import synth
from mix import finish
from pedalboard import LowpassFilter
from synth import RATE, hz
from v55 import noise, swept

LENGTH = 21.0
FLOORS = ((0.0, 2.45, "D5"), (4.75, 7.05, "E5"), (9.35, 11.75, "F#5"), (14.15, 18.55, "A4"))


def thud(sounds: np.ndarray, at: float, gain: float, pitch: float) -> None:
    """Something landing on the car's floor."""
    synth.place(sounds, synth.boom(pitch, 0.35, int(at * 100)), at, gain)
    synth.place(sounds, noise(0.08, 150, 1200, int(at * 100)) * np.exp(-synth.seconds(0.08) / 0.015)[:, None], at, gain)


def main() -> None:
    """Build the sound and put it on the draft's picture."""
    video, out = (Path(a).resolve() for a in sys.argv[1:3])
    size = round(LENGTH * RATE)
    music, sounds = np.zeros((size, 2)), np.zeros((size, 2))
    t = synth.seconds(LENGTH)

    moving = np.interp(t, [0, 2.9, 3.3, 4.5, 4.75, 7.5, 7.9, 9.1, 9.35, 12.2, 12.7, 13.2, 14.15, LENGTH],
                       [0.3, 0.3, 1, 1, 0.3, 0.3, 1, 1, 0.3, 0.3, 1, 0.15, 0.1, 0.1])
    motor = synth.sine(55, t) + 0.5 * synth.sine(110, t) + 0.15 * synth.saw(220, t)
    sounds += synth.filtered(synth.stereo(motor), LowpassFilter(500)) * (0.07 * moving)[:, None]

    for index, (opens, shuts, note) in enumerate(FLOORS):
        synth.place(sounds, synth.bell(hz(note), 1.5), max(opens - 0.05, 0), 0.4)
        for at in (opens, shuts):
            swell = np.sin(np.pi * synth.seconds(0.55) / 0.55)[:, None]
            synth.place(sounds, noise(0.55, 250, 2200, 300 + index) * swell, at, 0.22)
        thud(sounds, shuts + 0.55, 0.3, 75)

    # The three frights, and what each rider drops.
    synth.place(sounds, swept(700, 1750, 0.85, 0.2), 1.05, 0.2)
    synth.place(sounds, noise(0.35, 900, 5000, 310, -0.1) * np.exp(-synth.seconds(0.35) / 0.1)[:, None], 1.7, 0.3)
    thud(sounds, 2.15, 0.35, 160)
    synth.place(sounds, swept(330, 900, 0.9, 0.2), 5.65, 0.26)
    thud(sounds, 6.2, 0.85, 55)
    for at in (6.35, 6.63, 6.92):
        thud(sounds, at, 0.3, 130)
    synth.place(sounds, swept(900, 1300, 0.5, 0.2), 6.25, 0.14)
    synth.place(sounds, swept(450, 1200, 0.3, 0.2), 10.35, 0.2)
    for at in (10.65, 10.71):
        synth.place(sounds, synth.bell(620, 0.6, 0.2) + synth.bell(911, 0.6, 0.2), at, 0.28)
    for i, at in enumerate(np.arange(10.85, 11.75, 0.07)):
        synth.place(sounds, synth.bell(1500.0 + 137 * (i * 5 % 8), 0.25, 0.3) * np.exp(-synth.seconds(0.25) / 0.02)[:, None], float(at), 0.22)

    # The faces it practices in the doors, and the floor counter.
    synth.place(sounds, swept(300, 900, 0.3), 3.55, 0.16)
    synth.place(music, synth.pluck(hz("A#3"), 0.8, 0.0, 400), 3.85, 0.4)
    for i, (at, note) in enumerate(((8.05, "E6"), (8.2, "G6"), (8.35, "C7"))):
        synth.place(music, synth.bell(hz(note), 0.9, -0.2 + 0.2 * i), at, 0.2)
    for at in (4.0, 8.6, 13.3):
        synth.place(sounds, synth.tick(int(at * 10)), at, 0.6)

    # The ghost's figure: hopeful going up, then sunk after a fright.
    for i, (at, note) in enumerate(((0.55, "D4"), (0.8, "F4"), (2.75, "G4"), (3.0, "D#4"), (4.15, "D4"), (4.4, "F4"),
                                    (7.6, "G4"), (7.85, "D#4"), (8.85, "D4"), (9.1, "F4"), (12.05, "F4"), (12.35, "D4"),
                                    (12.65, "A#3"))):
        synth.place(music, synth.pluck(hz(note), 0.8, -0.2, 410 + i), at, 0.42)

    for i, at in enumerate((12.78, 12.9, 13.02)):
        synth.place(sounds, noise(0.04, 2000, 8000, 320 + i), at, 0.18)
    synth.place(sounds, swept(500, 70, 0.5), 13.1, 0.3)
    synth.place(sounds, synth.bell(hz("G6"), 1.6), 13.3, 0.14)
    synth.place(sounds, synth.bell(hz("B6"), 1.6, 0.2), 13.45, 0.1)
    for note in ("D3", "A3"):
        synth.place(music, synth.pad(hz(note), 2.6, 0.8, 0.6, 900), 13.4, 0.1)
    for at in (14.7, 15.2, 15.65):
        synth.place(sounds, synth.tick(int(at * 10)), at, 0.9)
        synth.place(sounds, synth.tick(int(at * 10) + 1), at + 0.09, 0.55)
    synth.place(sounds, swept(600, 1100, 0.25, 0.25), 15.9, 0.14)

    warm = ("C5", "E5", "G5", "C6", "A5", "G5", "E5", "G5", "C6", "E6", "C6", "G5", "A5", "C6")
    for i, at in enumerate(np.arange(16.0, 19.9, 0.28)):
        synth.place(music, synth.pluck(hz(warm[i]), 1.0, 0.25 * (-1) ** i, 430 + i), float(at), 0.34)
        if i % 2 == 0:
            synth.place(music, synth.pluck(hz(warm[i]) / 4, 0.8, 0.0, 450 + i), float(at), 0.34)
    for note in ("C3", "G3", "E4"):
        synth.place(music, synth.pad(hz(note), LENGTH - 16.0, 0.6, 0.8, 1600), 16.0, 0.12)
    for i, note in enumerate(("C5", "E5", "G5", "C6")):
        synth.place(music, synth.bell(hz(note), 1.6, -0.3 + 0.2 * i), 19.95 + 0.05 * i, 0.25)

    finish(video, out, np.zeros_like(music), synth.room(music, 0.45, 0.16) + synth.room(sounds, 0.3, 0.1), 0.25)


if __name__ == "__main__":
    main()
