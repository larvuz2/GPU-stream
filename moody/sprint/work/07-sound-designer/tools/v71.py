# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V71's final sound: a portrait creeps out for the cake next door while the guard's light comes and goes.

    /opt/moody-tools/bin/python v71.py DRAFT.mp4 OUT.mp4

No voice, so the sound tells it, on the times `v71/make.py` draws by. Her theme is a tiptoeing plucked bass under a
sly high line, and it stops dead each time the light snaps back: a rush, then a held sour pair of bells while she
poses. The guard is a low horn, the cake is three wet bites with a rising greed, and the fork he hangs for her is
the first warm thing in the film, which ends on the home chord. A clock and the hum of an empty room run under all
of it, so a silence still sounds like a museum at night.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import synth
from mix import finish
from synth import RATE, hz
from v55 import noise, swept

LENGTH = 21.0


def click(seed: int) -> np.ndarray:
    """A flashlight's switch: a tick and its small metal body."""
    out = synth.tick(seed).copy()
    ring = synth.stereo(synth.sine(2300, synth.seconds(0.05)) * np.exp(-synth.seconds(0.05) / 0.01)) * 0.3
    out[: len(ring)] += ring[: len(out)]
    return out


def wet(length: float, low: float, high: float, decay: float, seed: int) -> np.ndarray:
    """A soft wet burst: cream, icing, or a mouthful."""
    t = synth.seconds(length)
    return noise(length, low, high, seed) * (np.exp(-t / decay) * np.minimum(1, t / 0.006))[:, None]


def main() -> None:
    """Build the music and the effects, and put both on the picture."""
    video, out = (Path(a).resolve() for a in sys.argv[1:3])
    music, marks = (np.zeros((round(LENGTH * RATE), 2)) for _ in range(2))

    def tiptoe(start: float, notes: str, step: float, level: float) -> None:
        for i, note in enumerate(notes.split()):
            at = start + i * step
            synth.place(music, synth.pluck(hz(note), 0.45, -0.15, 10 + i), at, level)
            synth.place(music, synth.pluck(hz(note) * 4, 0.3, 0.3, 40 + i), at + step / 2, level * 0.28)

    def snapped(at: float, seed: int) -> None:
        synth.place(marks, swept(500, 1700, 0.22, -0.3), at - 0.02, 0.2)
        synth.place(marks, synth.whoosh(0.35, seed), at - 0.05, 0.35)
        synth.place(marks, synth.boom(110, 0.35, seed), at + 0.22, 0.55)
        for note, pan in (("E5", -0.3), ("F5", 0.3)):
            synth.place(music, synth.bell(hz(note), 1.6, pan), at + 0.24, 0.13)

    # The reach: she is already at it in the first frame.
    tiptoe(0.0, "D2 E2 F2 G2 A2 A#2", 0.23, 0.6)
    synth.place(marks, swept(330, 560, 1.3, -0.2), 0.0, 0.1)
    synth.place(marks, click(1), 1.3, 0.8)
    snapped(1.6, 2)
    # His stare: three low notes under the clock.
    for at, note in ((2.3, "D2"), (2.75, "C#2"), (3.2, "D2")):
        synth.place(music, synth.pluck(hz(note), 0.9, 0.0, 60), at, 0.45)
    # The second sneak, the finger in the icing, the lick.
    tiptoe(3.75, "D2 E2 F2 G2 A2 A#2 C3 C#3", 0.23, 0.55)
    synth.place(marks, wet(0.3, 500, 2600, 0.09, 3), 5.1, 0.35)
    synth.place(marks, swept(600, 1150, 0.22, 0.3), 5.1, 0.2)
    synth.place(marks, wet(0.12, 700, 3500, 0.025, 4), 5.6, 0.35)
    for note, pan in (("G5", -0.2), ("A#5", 0.2)):
        synth.place(marks, synth.bell(hz(note), 0.9, pan), 5.74, 0.16)
    synth.place(marks, click(5), 5.83, 0.8)
    snapped(6.05, 6)
    # Caught: the guard looks, and looks.
    for at, note in ((6.6, "D2"), (7.3, "D#2"), (8.0, "D2")):
        synth.place(music, synth.horn(hz(note), 0.65, 0.12), at, 0.11)
    # The lunge and three bites.
    tiptoe(8.75, "A2 C3 D3 F3 A3 C4", 0.17, 0.6)
    synth.place(marks, synth.rise(hz("D3"), 1.1, 7), 8.85, 0.16)
    synth.place(marks, synth.whoosh(0.6, 8), 9.15, 0.55)
    for i, at in enumerate((10.0, 10.55, 11.1)):
        synth.place(marks, wet(0.35, 250, 3800, 0.08, 20 + i), at, 0.65)
        synth.place(marks, synth.boom(85, 0.25, 23 + i), at, 0.5)
        for k in range(4):
            synth.place(marks, wet(0.05, 2000, 7000, 0.01, 30 + 4 * i + k), at + 0.05 + 0.045 * k, 0.3 - 0.05 * k)
        synth.place(music, synth.pluck(hz(("D3", "F3", "A3")[i]), 0.6, 0.2, 70 + i), at, 0.45)
    synth.place(marks, click(9), 11.4, 0.8)
    snapped(11.6, 10)
    # A mouthful chewed when she dares, the light off to the crumbs and back.
    for i, at in enumerate((12.0, 12.28, 14.7, 14.98)):
        synth.place(marks, wet(0.14, 250, 1300, 0.04, 40 + i), at, 0.3)
    synth.place(marks, swept(260, 420, 0.6, 0.4), 13.2, 0.1)
    for note in ("D3", "D#3"):
        synth.place(music, synth.pluck(hz(note), 1.4, 0.25, 80), 13.85, 0.3)
    synth.place(marks, swept(420, 260, 0.6, -0.2), 14.8, 0.08)
    # The fork: out of the box, up the wall, hung. The music turns warm.
    synth.place(marks, synth.bell(hz("E6"), 0.8, 0.2), 15.55, 0.2)
    for i, note in enumerate(("F3", "A3", "C4", "F4", "A4")):
        synth.place(music, synth.pluck(hz(note), 1.2, -0.3 + 0.15 * i, 90 + i), 15.95 + 0.2 * i, 0.4)
    for note in ("F2", "C3", "A3"):
        synth.place(music, synth.pad(hz(note), 2.8, 0.8, 0.6, 1300), 16.0, 0.12)
    synth.place(marks, synth.tick(11), 16.95, 0.8)
    synth.place(marks, synth.bell(hz("C7"), 1.0, -0.2), 16.97, 0.16)
    synth.place(marks, synth.boom(100, 0.3, 12), 18.1, 0.35)
    synth.place(marks, swept(330, 520, 0.55, -0.2), 18.75, 0.1)
    synth.place(marks, synth.bell(hz("A6"), 1.2, -0.3), 19.3, 0.22)
    for i, note in enumerate(("C4", "E4", "G4", "C5")):
        synth.place(music, synth.pluck(hz(note), 1.2, -0.3 + 0.2 * i, 100 + i), 19.45 + 0.14 * i, 0.45)
    synth.place(marks, click(13), 20.05, 0.7)
    for i, note in enumerate(("C3", "G3", "E4", "C5")):
        synth.place(music, synth.bell(hz(note), 1.0, -0.3 + 0.2 * i), 20.3 + 0.03 * i, 0.22)

    # The room: its hum, and a clock that does not care.
    marks += noise(LENGTH, 90, 450, 14) * 0.012
    for i, at in enumerate(np.arange(0.5, LENGTH - 0.3, 1.0)):
        t = synth.seconds(0.05)
        tock = synth.sine(1800 if i % 2 else 1450, t) * np.exp(-t / 0.008)
        synth.place(marks, synth.stereo(tock, -0.5), float(at), 0.07)

    rest = synth.room(music, 0.5, 0.18) + synth.room(marks, 0.55, 0.16)
    finish(video, out, np.zeros_like(rest), rest, 0.15)


if __name__ == "__main__":
    main()
