# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V60's final sound: a robot in the rain who lends its umbrella to a soaked bird.

    /opt/moody-tools/bin/python v60.py DRAFT.mp4 OUT.mp4

Every time is the maker's (`v60/make.py`). The rain carries the story: drops tap on the umbrella close and
bright while it shelters the robot, and move up and dull once the arm has carried it away and the rain lands on
the robot's own shell instead. The music is V55's plucked walking line, the same robot, slower and in a minor
color until the sneeze; it stops for the choice, the arm climbs on a ratchet, and the tune turns major and doubles
once the bird is dry.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import synth
from mix import finish
from synth import RATE, hz
from v55 import flap, noise, swept

LENGTH = 19.0


def drop(pitch: float, pan: float) -> np.ndarray:
    """One drop on a stretched canopy: a short damped note with no ring."""
    t = synth.seconds(0.05)
    return synth.stereo(synth.sine(pitch * (1 - 0.2 * t / 0.05), t) * np.exp(-t / 0.008) * np.minimum(1, t / 0.001), pan)


def ting(pitch: float, pan: float) -> np.ndarray:
    """One drop on the robot's metal shell."""
    return synth.bell(pitch, 0.18, pan) * np.exp(-synth.seconds(0.18) / 0.04)[:, None]


def main() -> None:
    """Build the sound and put it on the draft's picture."""
    video, out = (Path(a).resolve() for a in sys.argv[1:3])
    size = round(LENGTH * RATE)
    music, sounds = np.zeros((size, 2)), np.zeros((size, 2))
    t = synth.seconds(LENGTH)

    walk = ("G3", "A#3", "D4", "A#3", "A3", "C4", "D#4", "C4")
    for i, at in enumerate(np.arange(0.0, 8.2, 0.55)):
        synth.place(music, synth.pluck(hz(walk[i % 8]), 1.1, -0.25, 100 + i % 8), float(at), 0.3 if at < 5.4 else 0.2)
    tune = ("G4", "B4", "D5", "G5", "E5", "D5", "E5", "G5", "B5", "G5", "D5", "G5")
    for i, at in enumerate(np.arange(11.95, 17.9, 0.3)):
        synth.place(music, synth.pluck(hz(tune[i % 12]), 1.0, 0.3 * (-1) ** i, 160 + i % 12), float(at), 0.3)
        if i % 2 == 0:
            synth.place(music, synth.pluck(hz(tune[i % 12]) / 4, 0.8, 0.0, 180 + i % 12), float(at), 0.3)
    for i, note in enumerate(("G2", "D3", "B3", "G4")):
        synth.place(music, synth.pluck(hz(note), 1.2, -0.3 + 0.2 * i, 200 + i), 18.0 + 0.035 * i, 0.4)

    level = np.interp(t, [0, 11, 11.4, 13, 13.4, LENGTH], [1, 1, 0.65, 0.85, 1, 0.75])
    sounds += noise(LENGTH, 600, 6000, 1) * (level * (0.85 + 0.15 * np.sin(1.7 * t)))[:, None] * 0.075
    sounds += noise(LENGTH, 90, 450, 2) * level[:, None] * 0.05
    rng = np.random.default_rng(60)
    for at in np.sort(rng.uniform(0, 9.2, 100)):
        synth.place(sounds, drop(float(rng.uniform(380, 760)), float(rng.uniform(-0.35, 0.35))), float(at),
                    float(rng.uniform(0.08, 0.2)))
    for at in np.sort(rng.uniform(10.2, LENGTH - 0.3, 50)):
        synth.place(sounds, ting(float(rng.uniform(1900, 3100)), float(rng.uniform(-0.3, 0.3))), float(at),
                    float(rng.uniform(0.05, 0.12)))

    rolling = np.interp(t, [0, 1.8, 2.7, LENGTH], [1, 0.8, 0, 0])
    sounds += noise(LENGTH, 800, 3000, 3) * (rolling * (0.4 + 0.6 * np.sin(15 * t) ** 4))[:, None] * 0.2
    sounds += synth.stereo(synth.sine(95 + 45 * rolling, t) * rolling) * 0.05
    synth.place(sounds, swept(620, 330, 0.2), 2.6, 0.14)
    for at in (3.35, 3.55):
        synth.place(sounds, swept(2300, 1700, 0.14, 0.3), at, 0.17)
    synth.place(sounds, swept(900, 1500, 0.14, 0.3), 4.48, 0.1)
    sneeze = synth.seconds(0.18)
    synth.place(sounds, noise(0.18, 1500, 6500, 4) * np.exp(-sneeze * 22)[:, None], 4.66, 0.55)
    synth.place(sounds, swept(2800, 1600, 0.1, 0.3), 4.66, 0.2)
    for at, pitch, pan in ((5.45, 520, -0.2), (6.4, 700, 0.3), (7.4, 520, -0.2), (8.15, 700, 0.3)):
        synth.place(sounds, swept(pitch, pitch * 1.12, 0.16, pan), at, 0.14)
        synth.place(sounds, synth.tick(int(at * 10)), at, 0.3)
    for i, at in enumerate(np.concatenate([np.arange(8.75, 9.5, 0.085), np.arange(9.8, 10.65, 0.085)])):
        synth.place(sounds, synth.pluck(330.0 + 38 * i, 0.09, 0.15, 220 + i), float(at), 0.3)
    synth.place(sounds, swept(220, 520, 0.75), 8.75, 0.09)
    synth.place(sounds, swept(440, 880, 0.85), 9.8, 0.09)
    synth.place(sounds, synth.bell(hz("C6"), 1.2, 0.2), 10.75, 0.4)
    for i, at in enumerate(np.arange(0, 0.55, 0.07)):
        synth.place(sounds, flap(10 + i), 11.1 + float(at), 0.8)
    for at in (12.0, 12.2, 13.0):
        synth.place(sounds, swept(2600, 3900, 0.09, 0.25), at, 0.2)
    for start, length, gain in ((13.05, 0.8, 0.6), (14.2, 0.9, 0.45), (15.95, 0.8, 0.5)):
        for i, at in enumerate(np.arange(0, length, 0.085)):
            synth.place(sounds, flap(30 + i), start + float(at), gain)
    synth.place(sounds, swept(300, 900, 0.14, -0.3), 14.18, 0.25)
    splash = synth.seconds(0.3)
    synth.place(sounds, noise(0.3, 1200, 5000, 5, -0.3) * np.exp(-splash * 14)[:, None], 14.2, 0.3)
    synth.place(sounds, swept(700, 260, 0.14), 15.2, 0.3)
    synth.place(sounds, synth.boom(150, 0.2), 15.2, 0.2)
    synth.place(sounds, synth.bell(hz("E6"), 1.2), 15.55, 0.4)
    synth.place(sounds, swept(2600, 3900, 0.09, 0.25), 17.3, 0.2)
    synth.place(sounds, synth.bell(hz("G6"), 1.2), 17.6, 0.3)

    finish(video, out, np.zeros_like(music), synth.room(music, 0.45, 0.16) + synth.room(sounds, 0.3, 0.08), 0.25)


if __name__ == "__main__":
    main()
