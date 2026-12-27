# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V155's sound: the maker's music and copies, with a recorded pencil, fingers on cloth, and two felt brims.

    /opt/moody-tools/bin/python v155.py <empty work folder>

The maker's `music` is played as it stands, and their woodblock for each copy and arrival. Their pencil of filtered
noise gives way to a recorded one. Each round of tapping is six fingers on cloth that never quite land together, and
the hats meet with one dull bump. Once they are inside (`INDOORS`) the music is heard through the wall, and it comes
clear as he opens the window. Needs fluidsynth and the FluidR3 soundfont.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import numpy as np
from finalmix import RATE, deliver, fit, open_film, speak
from foley import Foley
from scipy.signal import butter, sosfiltfilt
from v139 import lay

SEAT = "06-demo-maker"
COMMIT = "5ef765f8"
SECONDS = 30.0
INDOORS = (20.9, 23.8)
"""From the last of them through the door to the window opening."""
ROUNDS = (10.68, 11.18, 11.68, 12.08, 12.48)
BUMP = 17.55


def indoors(music: np.ndarray) -> np.ndarray:
    """`music` muffled while it is behind the wall."""
    wall = sosfiltfilt(butter(2, 600, "lowpass", fs=RATE, output="sos"), music, axis=0)
    clock = np.arange(len(music)) / RATE
    times = (INDOORS[0], INDOORS[0] + 0.6, INDOORS[1], INDOORS[1] + 0.35)
    mix = np.interp(clock, times, (0.0, 1.0, 1.0, 0.0))[:, None]
    return music * (1 - mix) + wall * mix


def things(sounds: Foley) -> np.ndarray:
    """Every sound that the soundfont does not play."""
    total = np.zeros((round(SECONDS * RATE), 2))
    lay(total, sounds("opengameart/pencil-1", 1.0, 2.3), 0.0, -14)
    for n, at in enumerate(ROUNDS):
        for finger, late in enumerate((0.0, 0.035, 0.05, 0.085, 0.1, 0.14)):
            tap = sounds("impact-sounds/impactSoft_medium_000", 1.5 + 0.07 * ((finger + n) % 6), 0.07, low=3000)
            lay(total, tap, at + late, -18 - (finger * 5 + n) % 4)
    lay(total, sounds("impact-sounds/impactSoft_heavy_000", 0.9, 0.3, low=900), BUMP, -5)
    lay(total, sounds("rpg-audio/cloth1", 0.8, 0.3, low=2000), BUMP, -14)
    lay(total, sounds("rpg-audio/cloth3", 1.3, 0.4), 13.15, -20)  # the hats lift
    lay(total, sounds("rpg-audio/doorOpen_1", 1.0, 0.7), 20.65, -18)
    lay(total, sounds("rpg-audio/metalLatch", 1.0, 0.4), INDOORS[1] - 0.1, -17)  # the window
    lay(total, sounds("rpg-audio/cloth2", 1.3, 0.3), 26.3, -20)  # he tips his hat
    return total


def main(work: Path) -> None:
    """Write `V155.mp4`, with `voice.wav` and `bed.wav` for `scorecheck.py`."""
    work = work.resolve()
    home = open_film(work, SEAT, "V155", COMMIT, ["src/littleman"])
    spec = importlib.util.spec_from_file_location("v155_film", home / "src/littleman/film.py")
    maker = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(maker)

    length = round(SECONDS * RATE)
    music = maker.music(work)
    knocks = maker.play(work, "knocks", [(9, 0, [(at, key, 0.2, force) for at, key, force in maker.KNOCKS
                                                 if at not in ROUNDS and at != BUMP])])
    voice = fit(speak(work, maker.LINES, "bm_george", 1.05), length)
    bed = indoors(music * 0.35 / np.abs(music).max()) + knocks * 0.3 / np.abs(knocks).max() + things(Foley(work))
    deliver(work, "V155", voice, bed)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
