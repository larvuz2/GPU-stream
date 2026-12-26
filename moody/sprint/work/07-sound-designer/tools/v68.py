# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V68's final sound: a paper boat, a whirlpool in the gutter, a twig, and a tram's wave.

    /opt/moody-tools/bin/python v68.py DRAFT.mp4 OUT.mp4

The music is on recorded instruments: a pizzicato walk while the boat sails, a cello that climbs for as long as the
twig holds, a harp falling into the eye, and a warm clarinet once the boat is down on calm water. The rain, the
water, and the creaks are effects made from noise, and the snap is a struck sample. Times are the picture's, from
the film maker's handoff. There is no voice.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import synth
from bandbeds import band, players, run
from mix import finish
from morebeds import noise, swell
from v55 import swept

LENGTH = 16.0


def music() -> np.ndarray:
    """The players, on the picture's seconds."""
    b = players(68, 0.3)
    b.play("pizzicato", run(0.0, 0.33, 0.3, "C3 G3 E3 G3 D3 A3 F3 A3 E3 B3 G3 B3", 0.4), pan=-0.2)
    b.play("flute", [(0.2, 0.6, "G5", 0.3), (2.0, 0.34, "E5", 0.4), (2.34, 0.34, "G5", 0.4), (2.68, 0.9, "C6", 0.45),
                     (3.7, 0.3, "B5", 0.35), (4.02, 0.8, "A5", 0.4)], pan=0.2, swell=0.3)
    b.play("bassoon", [(1.35, 0.3, "G3", 0.6), (1.7, 0.45, "C3", 0.55)], pan=0.2)
    for i, note in enumerate("A2 A#2 B2 C3 C#3".split()):
        b.play("cello", [(4.9 + 0.54 * i, 0.56, note, 0.4 + 0.09 * i)], swell=0.4, pan=-0.3)
    b.play("tremolo strings", [(5.6, 2.0, ["E3", "F3"], 0.45)], swell=0.6, gain=-4)
    b.play("timpani", [(4.86, 0.5, "A2", 0.6), (7.6, 0.6, "D2", 0.75)], gain=-4)
    b.play("harp", run(7.75, 0.16, 0.5, "C6 A5 F5 D#5 C5 A4 F#4 D#4 C4 A3 F#3 D#3", 0.55, -0.015), pan=0.2)
    b.play("french horn", [(8.6, 1.5, ["D3", "A3"], 0.6)], swell=0.6, gain=-4)
    b.play("strings", [(10.05, 1.0, ["F3", "A3", "C4", "F4"], 0.7)], swell=0.3, gain=-3)
    b.play("upright bass", [(10.75, 0.8, "C2", 0.6)])
    b.play("clarinet", [(11.2, 0.55, "E4", 0.4), (11.75, 0.55, "G4", 0.4), (12.3, 0.9, "C5", 0.45), (13.2, 0.6, "D5", 0.4),
                        (13.8, 0.6, "B4", 0.35), (14.4, 1.4, "C5", 0.45)], swell=0.3)
    b.play("nylon guitar", [(11.2, 1.0, ["C3", "G3", "E4"], 0.45), (12.3, 0.9, ["F3", "A3", "C4"], 0.4),
                            (13.2, 1.2, ["G2", "D3", "B3"], 0.4), (14.4, 1.5, ["C3", "G3", "E4", "C5"], 0.55)])
    return b.render(LENGTH)


def effects() -> np.ndarray:
    """Rain, the drain, and everything that happens to the boat."""
    out = np.zeros((round(LENGTH * synth.RATE), 2))
    t = synth.seconds(LENGTH)
    near = np.interp(t, (0, 4.5, 7.6, 9.5, 10.6, 13, LENGTH), (0.5, 0.45, 0.6, 1.0, 0.45, 0.12, 0.08))
    synth.place(out, noise(LENGTH, 900, 7000, 681), 0.0, 0.035)
    synth.place(out, noise(LENGTH, 90, 500, 682) * (near * (0.6 + 0.4 * np.sin(2 * np.pi * 3.1 * t)))[:, None], 0.0, 0.16)
    random = np.random.default_rng(683)
    for at in np.arange(0.05, 11.0, 0.23):
        low = random.uniform(180, 420)
        synth.place(out, swept(low, low * 1.9, 0.07, 0.2), float(at + random.uniform(0, 0.1)), 0.05 if at < 7.6 else 0.09)
    synth.place(out, swept(520, 70, 0.45, 0.15), 1.35, 0.3)
    for i, at in enumerate((5.6, 6.5, 7.0, 7.3)):
        ticks = noise(0.22, 250, 1400, 690 + i) * (np.sign(np.sin(2 * np.pi * 38 * synth.seconds(0.22))) > 0)[:, None]
        synth.place(out, ticks * swell(0.22), at, 0.3)
    band.place(out, band.hit("perc_snap", 0.8, 0.3), 4.84, -14)
    band.place(out, band.hit("perc_snap", 1.0, 0.4), 7.57, -6)
    for at in (7.6, 8.5, 9.0):
        band.place(out, band.hit("perc_bell", 1.0, 0.7), at, -20)
        band.place(out, band.hit("perc_bell", 1.0, 0.7), at + 0.16, -22)
    synth.place(out, noise(1.9, 250, 4000, 700) * swell(1.9), 9.05, 0.3)
    band.place(out, band.hit("perc_swash", 0.6, 1.2), 10.0, -7)
    band.place(out, band.hit("perc_impact1", 1.3, 0.3), 10.73, -16)
    return out


def main() -> None:
    """Put both on the picture."""
    video, out = (Path(a).resolve() for a in sys.argv[1:3])
    played, heard = music(), effects()
    silent = np.zeros_like(heard)
    finish(video, out, silent, played + heard)


if __name__ == "__main__":
    main()
