# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V55's final sound: a robot waiting at a red light in the snow, scored for plucked strings and small noises.

    /opt/moody-tools/bin/python v55.py DRAFT.mp4 OUT.mp4

Every time is the maker's (`v55/make.py`). The plucked walking line is the robot's patience: it plays while it
waits, stops when it creeps toward the line, and returns doubled and quick when the light turns green. Around it:
wind all the way, snow under the wheels only while they turn, the brake, the signal's tick, two servo turns of the
head, the bird's chirps and wingbeats on the side it sits, a sigh, the green chime, the hop, and the wink.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import synth
from mix import finish
from pedalboard import HighpassFilter, LowpassFilter
from synth import RATE, hz

LENGTH = 19.5
GREEN = 13.6


def noise(length: float, low: float, high: float, seed: int, pan: float = 0.0) -> np.ndarray:
    """Noise between two frequencies, placed at `pan`."""
    raw = np.random.default_rng(seed).standard_normal(round(length * RATE))
    return synth.stereo(synth.filtered(raw, HighpassFilter(low), LowpassFilter(high)), pan)


def swept(start: float, end: float, length: float, pan: float = 0.0) -> np.ndarray:
    """A sine sliding between two pitches under a half-sine swell, with a little second harmonic."""
    t = synth.seconds(length)
    pitch = start + (end - start) * t / length
    return synth.stereo((synth.sine(pitch, t) + 0.2 * synth.sine(2 * pitch, t)) * np.sin(np.pi * t / length), pan)


def flap(seed: int) -> np.ndarray:
    """One wingbeat: a soft short puff of air."""
    t = synth.seconds(0.05)
    return noise(0.05, 400, 2500, seed, -0.35) * (np.sin(np.pi * t / 0.05) ** 2)[:, None]


def main() -> None:
    """Build the sound and put it on the draft's picture."""
    video, out = (Path(a).resolve() for a in sys.argv[1:3])
    size = round(LENGTH * RATE)
    music, sounds = np.zeros((size, 2)), np.zeros((size, 2))
    t = synth.seconds(LENGTH)

    walk = ("G3", "B3", "D4", "B3", "A3", "C4", "D4", "E4")
    for i, at in enumerate(np.arange(0.0, 10.2, 0.5)):
        synth.place(music, synth.pluck(hz(walk[i % 8]), 1.1, -0.25, 100 + i % 8), float(at), 0.34)
        if i % 4 == 2:
            high = walk[(i + 2) % 8]
            synth.place(music, synth.pluck(hz(high) * 2, 0.8, 0.3, 120 + i % 8), float(at) + 0.25, 0.18)
    for i, (note, at) in enumerate(zip(("D3", "D#3", "E3"), (10.5, 10.95, 11.4))):
        synth.place(music, synth.pluck(hz(note), 0.6, 0.0, 140 + i), at, 0.45 + 0.05 * i)
    tune = ("G4", "B4", "D5", "G5", "E5", "D5", "E5", "G5", "B5", "G5", "D5", "G5")
    for i, at in enumerate(np.arange(14.3, 18.0, 0.3)):
        synth.place(music, synth.pluck(hz(tune[i % 12]), 1.0, 0.3 * (-1) ** i, 160 + i), float(at), 0.34)
        if i % 2 == 0:
            synth.place(music, synth.pluck(hz(tune[i % 12]) / 4, 0.8, 0.0, 180 + i), float(at), 0.34)
            synth.place(music, synth.kick(0.3), float(at), 0.12)
    for i, note in enumerate(("G2", "D3", "B3", "G4")):
        synth.place(music, synth.pluck(hz(note), 1.4, -0.3 + 0.2 * i, 200 + i), 18.1 + 0.035 * i, 0.4)

    wind = noise(LENGTH, 120, 700, 1) * (0.7 + 0.3 * np.sin(0.9 * t))[:, None]
    sounds += wind * 0.09
    driving = np.interp(t, [0, 1.3, 1.8, 10.4, 10.7, 11.4, 12.1, 12.5, 12.9, 13.95, 14.3, 17.0, 18.0, LENGTH],
                        [1, 1, 0, 0, 0.5, 0, 0, 0.5, 0, 0, 1, 0.8, 0.2, 0.2])
    crunch = noise(LENGTH, 900, 3800, 2) * (driving * (0.35 + 0.65 * np.abs(np.sin(34 * t)) ** 4))[:, None]
    motor = synth.stereo(synth.sine(95 + 45 * driving, t) * driving)
    sounds += crunch * 0.22 + motor * 0.05
    brake = synth.seconds(0.45)
    synth.place(sounds, noise(0.45, 500, 3500, 3) * np.exp(-brake * 9)[:, None], 1.5, 0.55)
    synth.place(sounds, swept(700, 320, 0.22), 1.55, 0.14)
    for i, at in enumerate(np.arange(2.4, GREEN - 0.1, 1.0)):
        synth.place(sounds, synth.tick(40 + i % 2), float(at), 0.5)
        synth.place(sounds, synth.bell(1250, 0.12, 0.35), float(at), 0.14)
    for start, end, at, pan in ((520, 430, 3.8, -0.3), (430, 560, 5.1, 0.3)):
        synth.place(sounds, swept(start, end, 0.22, pan), at, 0.14)
    for i, at in enumerate((6.5, 6.75, 7.45, 7.6, 8.45)):
        synth.place(sounds, swept(2600, 3800 + 150 * (i % 2), 0.09, -0.25), at, 0.2)
    for i, at in enumerate(np.arange(0, 0.8, 0.09)):
        synth.place(sounds, flap(10 + i), 6.2 + float(at), 0.45)
    for i, at in enumerate(np.arange(0, 1.55, 0.09)):
        synth.place(sounds, flap(30 + i), 8.75 + float(at), 0.65 * (1 - float(at) / 2))
    synth.place(sounds, swept(360, 250, 0.3), 12.1, 0.14)
    sigh = synth.seconds(0.7)
    synth.place(sounds, noise(0.7, 400, 2000, 4) * (np.sin(np.pi * sigh / 0.7) ** 2)[:, None], 12.75, 0.3)
    synth.place(sounds, synth.bell(hz("A5"), 1.4, 0.3), GREEN, 0.55)
    synth.place(sounds, synth.bell(hz("E6"), 1.6, 0.3), GREEN + 0.14, 0.5)
    synth.place(sounds, swept(330, 990, 0.3), 14.0, 0.22)
    shake = synth.seconds(0.5)
    shaken = noise(0.5, 1500, 7000, 5) * (np.exp(-shake * 8) * (0.4 + 0.6 * np.abs(np.sin(60 * shake))))[:, None]
    synth.place(sounds, shaken, 14.02, 0.4)
    synth.place(sounds, swept(600, 900, 0.12), 17.45, 0.14)
    synth.place(sounds, synth.bell(hz("G6"), 1.2), 18.05, 0.28)

    finish(video, out, np.zeros_like(music), synth.room(music, 0.45, 0.16) + synth.room(sounds, 0.3, 0.08), 0.3)


if __name__ == "__main__":
    main()
