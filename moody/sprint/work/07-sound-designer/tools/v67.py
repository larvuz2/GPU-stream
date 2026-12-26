# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V67's final sound: a clay snail, a strawberry out of reach, and the big one it brings down.

    /opt/moody-tools/bin/python v67.py DRAFT.mp4 OUT.mp4

Every time is the maker's (`v67/make.py`); the voices of the snail and the plant are those of the bed made before
the picture (`v67bed.py`). There are no words until the end, so the tune follows the snail: a tiptoe while it
crawls, one note that stretches with its neck and snaps back with a squeak, a plucked step higher for each step up
the stem, creaks as the stem gives, and silence from the tune while the fruit is in the air, so that the landing is
the loudest thing in the film.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import synth
from mix import finish
from morebeds import noise
from synth import RATE, hz
from v55 import swept
from v67bed import squeak, squelch

LENGTH = 16.0


def thud(sounds: np.ndarray, at: float, gain: float, pitch: float) -> None:
    """Something soft and heavy landing."""
    synth.place(sounds, synth.boom(pitch, 0.6, int(at * 100)), at, gain)
    synth.place(sounds, squelch(int(at * 100)), at, gain)


def main() -> None:
    """Build the sound and put it on the draft's picture."""
    video, out = (Path(a).resolve() for a in sys.argv[1:3])
    music, sounds = (np.zeros((round(LENGTH * RATE), 2)) for _ in range(2))
    sounds += noise(LENGTH, 250, 1200, 670) * 0.008
    for at in (0.3, 1.7, 3.35, 6.3, 11.5, 14.2):
        for i, offset in enumerate((0.0, 0.11, 0.24)):
            synth.place(sounds, swept(3300 + 150 * i, 4200, 0.07, 0.6 if at % 2 > 1 else -0.6), at + offset, 0.04)

    walk = ("C3", "E3", "G3", "E3", "A2", "C3", "E3", "C3")
    for i, at in enumerate(np.arange(0.0, 8.8, 0.42)):
        synth.place(music, synth.pluck(hz(walk[i % 8]), 0.7, -0.2, 900 + i % 8), float(at), 0.4)
        if i % 2:
            synth.place(music, synth.pluck(hz(walk[i % 8]) * 4, 0.5, 0.3, 910 + i % 8), float(at), 0.16)
    for start, end in ((0.0, 1.0), (2.9, 3.65), (4.45, 6.7)):
        for at in np.arange(start + 0.1, end, 0.24):
            synth.place(sounds, squelch(int(at * 100)), float(at), 0.22)

    synth.place(sounds, squeak(280, 620, 0.45), 1.15, 0.2)
    synth.place(sounds, squeak(520, 880, 0.4), 1.95, 0.22)
    synth.place(sounds, squeak(700, 160, 0.25), 2.42, 0.24)
    thud(sounds, 2.6, 0.45, 110)
    for i, (at, note) in enumerate(((2.7, "G4"), (2.95, "D#4"))):
        synth.place(music, synth.pluck(hz(note), 0.8, -0.2, 920 + i), at, 0.4)
    synth.place(music, synth.bell(hz("G6"), 1.2, 0.2), 3.1, 0.25)
    synth.place(sounds, squeak(300, 700, 0.2), 3.68, 0.18)
    synth.place(sounds, synth.whoosh(0.55, 671), 3.75, 0.25)
    for i, note in enumerate(("G4", "A4", "B4", "D5", "E5", "G5", "A5")):
        synth.place(music, synth.pluck(hz(note), 0.7, -0.3 + 0.1 * i, 930 + i), 4.6 + 0.3 * i, 0.4)
    for i, at in enumerate((5.95, 6.3, 6.6, 6.85)):
        synth.place(sounds, squeak(190 - 10 * i, 120 - 8 * i, 0.22), at, 0.2)
    for i in range(5):
        bite = noise(0.05, 1200, 7000, 672 + i) * np.exp(-synth.seconds(0.05) / 0.016)[:, None]
        synth.place(sounds, bite, 7.42 + 0.025 * i, 0.5 - 0.07 * i)
    for i, (at, note) in enumerate(((7.6, "C6"), (7.72, "E6"))):
        synth.place(music, synth.bell(hz(note), 0.6), at, 0.22)
    synth.place(sounds, swept(900, 180, 0.3), 7.98, 0.24)
    thud(sounds, 8.24, 0.4, 130)
    synth.place(sounds, squeak(180, 420, 0.22), 8.3, 0.22)
    for i, note in enumerate(("E5", "G5", "C6")):
        synth.place(music, synth.pluck(hz(note), 0.6, 0.0, 940 + i), 8.5 + 0.15 * i, 0.34)

    synth.place(sounds, squeak(130, 420, 0.6), 8.85, 0.24)
    t = synth.seconds(1.1)
    twang = synth.pluck(98, 1.1, 0.0, 950) * (1 + 0.8 * np.sin(2 * np.pi * 15 * t))[:, None]
    synth.place(sounds, twang, 9.45, 0.55)
    synth.place(sounds, swept(500, 2400, 0.55, -0.2), 9.46, 0.2)
    synth.place(sounds, swept(2300, 350, 0.7), 10.0, 0.18)
    thud(sounds, 10.7, 1.0, 55)
    thud(sounds, 10.74, 0.5, 90)
    synth.place(sounds, noise(0.45, 200, 3000, 677) * np.exp(-synth.seconds(0.45) / 0.11)[:, None], 10.72, 0.35)
    thud(sounds, 11.04, 0.3, 120)
    for i, at in enumerate((11.2, 11.5)):
        synth.place(sounds, synth.tick(678 + i), at, 0.8)
    synth.place(sounds, squeak(500, 1150, 0.25), 11.8, 0.2)

    warm = ("C5", "E5", "G5", "C6", "A5", "G5", "E5", "G5", "C6", "E6", "C6", "G5")
    for i, at in enumerate(np.arange(12.4, 15.2, 0.24)):
        synth.place(music, synth.pluck(hz(warm[i % 12]), 0.9, 0.25 * (-1) ** i, 960 + i % 12), float(at), 0.34)
        if i % 2 == 0:
            synth.place(music, synth.pluck(hz(warm[i % 12]) / 4, 0.8, 0.0, 975), float(at), 0.34)
    for i, note in enumerate(("C3", "G3", "E4", "C5")):
        synth.place(music, synth.pluck(hz(note), 0.9, -0.3 + 0.2 * i, 980 + i), 15.2 + 0.04 * i, 0.45)

    finish(video, out, np.zeros_like(music), synth.room(music, 0.4, 0.14) + synth.room(sounds, 0.3, 0.08), 0.2)


if __name__ == "__main__":
    main()
