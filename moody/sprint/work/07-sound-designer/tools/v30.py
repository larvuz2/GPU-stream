# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V30's final sound: each thing the pancake film shows is heard on its picture, over the kitchen marimba.

    /opt/moody-tools/bin/python v30.py DRAFT.mp4 OUT.mp4

The times are the film maker's (`v30/make.py`, listed in their handoff), in seconds. The marimba and bass are
`tracks.kitchen`'s; its own knife, pot, spoon, and ding are left out, since none of them is on this picture. The
music stops for the last pancake's flight, so the whistle up and down has the air to itself, and returns after the
splat as a held chord that lasts to the final frame.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import synth
from mix import finish
from pedalboard import HighpassFilter, LowpassFilter
from synth import RATE, hz
from tracks import kitchen

LENGTH = 18.0
FLIPS, LANDINGS = (0.0, 2.0, 4.3, 10.4), (1.25, 3.45, 5.2)
FALL, SPLAT = 12.9, 14.2


def noise(length: float, low: float, high: float, seed: int) -> np.ndarray:
    """Noise between two frequencies, in stereo."""
    raw = np.random.default_rng(seed).standard_normal(round(length * RATE))
    return synth.stereo(synth.filtered(raw, HighpassFilter(low), LowpassFilter(high)))


def glide(start: float, end: float, length: float) -> np.ndarray:
    """A whistle sliding from one pitch to another."""
    t = synth.seconds(length)
    tone = synth.sine(start * (end / start) ** (t / length) * (1 + 0.012 * np.sin(2 * np.pi * 7 * t)), t)
    return synth.stereo(tone * synth.envelope(length, 0.04, 0.08))


def thud(pitch: float, seed: int) -> np.ndarray:
    """Dough meeting a pan or a plate: a falling low note and a soft slap."""
    t = synth.seconds(0.22)
    body = synth.stereo(synth.sine(pitch * (1 + np.exp(-t / 0.02)), t) * np.exp(-t / 0.06))
    return body + noise(0.22, 300, 2500, seed) * np.exp(-t / 0.018)[:, None] * 0.5


def effects() -> np.ndarray:
    """Every event of the picture on one bus."""
    bus = np.zeros((round(LENGTH * RATE), 2))
    for i, at in enumerate(FLIPS):
        synth.place(bus, noise(0.4, 600, 4000, 40 + i) * np.sin(np.pi * synth.seconds(0.4) / 0.4)[:, None] ** 2, at, 0.25)
        synth.place(bus, glide(330, 700, 0.35), at, 0.12)
    for i, at in enumerate(LANDINGS):
        synth.place(bus, thud(110 + 12 * i, 50 + i), at, 0.7)
    crackle = np.random.default_rng(31)
    for at in np.sort(crackle.uniform(0.0, 4.3, 190)):
        synth.place(bus, noise(0.008, 2500, 9000, int(at * 1000)), float(at), float(crackle.uniform(0.02, 0.09)))
    synth.place(bus, synth.bell(hz("E6"), 0.4), 6.3, 0.22)
    pour = synth.seconds(2.4)
    synth.place(bus, noise(2.4, 150, 900, 32) * ((0.6 + 0.4 * np.sin(2 * np.pi * 9 * pour)) * synth.envelope(2.4, 0.15, 0.4))[:, None], 6.9, 0.22)
    for i, at in enumerate((7.05, 7.4, 7.7, 8.05, 8.35, 8.7, 9.0)):
        synth.place(bus, glide(420 - 25 * i, 210 - 12 * i, 0.12), at, 0.16)
    synth.place(bus, glide(400, 1500, FALL - 10.55), 10.55, 0.09)
    for i, at in enumerate((11.55, 11.95, 12.3)):
        synth.place(bus, synth.bell(hz("B6" if i % 2 else "A6"), 0.25), at, 0.2)
    synth.place(bus, glide(1500, 180, SPLAT - FALL), FALL, 0.2)
    synth.place(bus, thud(65, 33), SPLAT, 1.0)
    splash = synth.seconds(0.6)
    synth.place(bus, noise(0.6, 200, 3000, 34) * np.exp(-splash / 0.11)[:, None], SPLAT, 0.55)
    # The syrup pours onto the bare cake, then the butter drops and bounces.
    for i, at in enumerate(np.arange(14.35, 14.9, 0.11)):
        synth.place(bus, glide(280 + 40 * i, 440 + 50 * i, 0.11), float(at), 0.13)
    synth.place(bus, glide(900, 350, 0.25), 14.9, 0.08)
    synth.place(bus, thud(190, 35), 15.15, 0.5)
    synth.place(bus, thud(240, 36), 15.35, 0.2)
    for at, pitch in ((15.45, 1900), (15.63, 2300)):
        synth.place(bus, glide(pitch, pitch * 1.25, 0.09), at, 0.14)
    synth.place(bus, synth.bell(hz("G5"), 0.9), 16.2, 0.22)
    return bus


def music() -> np.ndarray:
    """The marimba and bass until the fall, then the closing chord."""
    parts = kitchen().parts
    bus = np.zeros((round(LENGTH * RATE), 2))
    cut = round(FALL * RATE)
    bus[:cut] = (parts["marimba"] + parts["bass"])[:cut]
    bus[cut - RATE // 2 : cut] *= np.linspace(1, 0.15, RATE // 2)[:, None]
    for at, note in ((15.5, "C5"), (15.75, "E5"), (16.0, "G5"), (16.5, "C6")):
        synth.place(bus, synth.bell(hz(note), LENGTH - at), at, 0.2)
    for note in ("C3", "G3", "E4", "C5"):
        synth.place(bus, synth.pad(hz(note), LENGTH - 15.5, 0.05, 0.1, 1800), 15.5, 0.11)
    return bus


def main() -> None:
    """Sound the kitchen onto the draft's picture."""
    video, out = (Path(a).resolve() for a in sys.argv[1:3])
    bus = 0.8 * music() + synth.room(effects(), 0.2, 0.08)
    finish(video, out, np.zeros_like(bus), bus, 0.1)


if __name__ == "__main__":
    main()
