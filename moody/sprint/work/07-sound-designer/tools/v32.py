# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V32's final sound: a night train whose wheels carry the beat, a fox, and a child who runs to stay level with it.

    /opt/moody-tools/bin/python v32.py DRAFT.mp4 OUT.mp4

Every time is the maker's (`v32/make.py`). The wheels clack in pairs and are the pulse: a patient tune sits on them,
quickens when the child sees the fox, and turns into feet and a running line. The train draws away after the throw,
so that the fox's two yips and the far horn have the night to themselves, and the slow tune comes back at the end.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import synth
from mix import finish
from synth import RATE, hz
from v55 import noise, swept

LENGTH = 19.5
SPOT, RUN, END, THROW, CATCH = 4.5, 4.95, 11.3, 12.15, 13.35


def clack(seed: int) -> np.ndarray:
    """One wheel over a rail joint: a low knock with a short metal edge."""
    t = synth.seconds(0.12)
    body = synth.sine(92, t) * np.exp(-t / 0.03)
    return synth.stereo(body * 0.7) + noise(0.12, 300, 1800, seed) * np.exp(-t / 0.014)[:, None]


def horn(length: float) -> np.ndarray:
    """The engine's three-note horn."""
    return sum(synth.horn(hz(note), length, 0.08) for note in ("D#4", "F#4", "A#4")) / 3


def main() -> None:
    """Build the sound and put it on the draft's picture."""
    video, out = (Path(a).resolve() for a in sys.argv[1:3])
    size = round(LENGTH * RATE)
    music, sounds = np.zeros((size, 2)), np.zeros((size, 2))
    t = synth.seconds(LENGTH)

    near = np.interp(t, [0, 4.4, 5.0, 11.3, 12.5, 13.6, 14.6, LENGTH], [1, 1, 0.7, 0.75, 0.55, 0.45, 0.08, 0.04])
    sounds += (noise(LENGTH, 80, 600, 1) * 0.3 + noise(LENGTH, 900, 3000, 2) * 0.04) * near[:, None]
    at = 0.05
    while at < 14.0:
        loud = float(np.interp(at, [0, 11, 14], [1, 0.7, 0.15]))
        for i, offset in enumerate((0.0, 0.13)):
            synth.place(sounds, clack(10 + i), at + offset, 0.45 * loud)
        at += 0.735 if at < 9.8 else 1.1
    synth.place(sounds, horn(1.1), 0.0, 0.3)
    synth.place(sounds, synth.room(horn(1.4), 0.9, 0.6), 13.9, 0.09)

    slow = ("E4", "G4", "B4", "A4", "G4", "E4", "D4", "E4")
    for i, when in enumerate(np.arange(0.05 + 0.735, SPOT - 0.1, 0.735)):
        synth.place(music, synth.pluck(hz(slow[i % 8]), 1.4, 0.25 * (-1) ** i, 100 + i % 8), float(when), 0.38)
    synth.place(music, synth.bell(hz("B5"), 1.2, 0.3), SPOT, 0.35)
    synth.place(music, synth.bell(hz("E6"), 1.4, 0.3), SPOT + 0.1, 0.3)
    run = ("G4", "B4", "D5", "E5", "D5", "B4", "E5", "G5")
    lifted = ("A4", "C#5", "E5", "F#5", "E5", "C#5", "F#5", "A5")
    for i, when in enumerate(np.arange(RUN, END - 0.1, 0.245)):
        line = lifted if when > 8.5 else run
        synth.place(music, synth.pluck(hz(line[i % 8]), 0.7, 0.25 * (-1) ** i, 120 + i % 8), float(when), 0.3)
        if i % 4 == 0:
            synth.place(music, synth.pluck(hz(line[i % 8]) / 4, 0.9, 0.0, 130 + i % 8), float(when), 0.4)
    for i, when in enumerate(np.arange(RUN + 0.1, END, 0.209)):
        synth.place(sounds, noise(0.06, 100, 900, 30 + i % 4) * np.exp(-synth.seconds(0.06) * 60)[:, None], float(when), 0.5)
    for when in (6.3, 7.0, 7.75, 8.5, 9.2, 9.95, 10.7):
        synth.place(sounds, swept(500, 900, 0.1, 0.4), when, 0.08)
    for when in np.arange(RUN + 0.6, END - 0.4, 0.419):
        synth.place(sounds, swept(150, 90, 0.08, -0.35), float(when), 0.2)
    synth.place(sounds, swept(600, 260, 0.5, 0.2), END, 0.18)
    air = synth.seconds(0.6)
    for when, gain, pan, seed in ((THROW, 0.55, 0.3, 40), (THROW + 0.55, 0.4, -0.1, 41)):
        synth.place(sounds, noise(0.6, 700, 3500, seed, pan) * (np.sin(np.pi * air / 0.6) ** 2)[:, None], when, gain)
    for i, note in enumerate(("C5", "E5", "G5", "C6")):
        synth.place(music, synth.pluck(hz(note), 1.8, -0.3 + 0.2 * i, 140 + i), CATCH + 0.09 * i, 0.4)
    for when in (13.9, 14.25):
        synth.place(sounds, swept(700, 1300, 0.12, -0.3), when, 0.22)
    for i, when in enumerate(np.arange(15.0, 19.0, 0.55)):
        synth.place(music, synth.pluck(hz(slow[i % 8]) * 2, 1.8, 0.25 * (-1) ** i, 150 + i % 8), float(when), 0.34)
        if i % 2 == 0:
            synth.place(music, synth.pluck(hz(slow[i % 8]) / 2, 1.8, 0.0, 160 + i % 8), float(when), 0.36)

    finish(video, out, np.zeros_like(music), synth.room(music, 0.5, 0.18) + synth.room(sounds, 0.35, 0.08), 0.2)


if __name__ == "__main__":
    main()
