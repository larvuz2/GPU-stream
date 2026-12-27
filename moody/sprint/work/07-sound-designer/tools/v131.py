# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V131's sound: the maker's score and lines, with recordings for every effect they made from noise.

    /opt/moody-tools/bin/python v131.py <empty work folder>

The maker's `music` is run as they wrote it and their lines are spoken again. Each effect sits on the maker's own
second: a door, a snap for the shutter, a woodblock tick as the slider goes, a cabasa for the paper that rustles
(no paper was recorded here), claves for the switch, and hands clapping. The switch and the first claps are the
joke and fall before the last line, so they are laid over the balance with a triangle.
"""

from __future__ import annotations

import importlib
import importlib.util
import sys
from pathlib import Path

import numpy as np
import soundfile

import makeroom
from finalmix import RATE, deliver, fit, open_film, speak
from struck import strike
from v129 import trimmed

COMMIT = "95f837be"


def effects(band, times: dict, count: int) -> tuple[np.ndarray, np.ndarray]:
    """The recordings on the maker's seconds: what goes under the voice, and the light coming on, which does not."""
    total = np.zeros((count, 2))
    place = band.place
    place(total, band.hit("perc_door", 1.0, 1.3), 0.05, -14)
    for at, gain in ((4.3, -13), (4.42, -17)):
        place(total, band.hit("perc_snap", 1.4, 0.12), at, gain)
    tick = strike(band, "high woodblock", 1.6, 0.07)
    for start, seconds, steps in ((times["drag"], 4.8, 20), (times["shadow"], 1.3, 8), (times["down"], 0.8, 8),
                                  (times["again"], 1.0, 8)):
        for i in range(steps):
            place(total, tick, start + seconds * i / steps, -27)
    paper = strike(band, "cabasa", 1.0, 0.12)
    for i in range(9):
        place(total, paper, times["rustle"] + i * 0.09, -23 - 2 * (i % 3))
    clap = strike(band, "clap", 1.0, 0.25)
    chance = np.random.default_rng(131)
    for _ in range(26):
        place(total, clap, times["lamp"] + 0.35 + chance.random() * 1.2, -20 - 6 * chance.random())
    lamp = np.zeros((RATE, 2))
    place(lamp, strike(band, "claves", 0.8, 0.15), 0.0, -9)
    place(lamp, strike(band, "triangle", 1.0, 0.8), 0.02, -15)
    for i in range(4):
        place(lamp, clap, 0.08 + 0.055 * i, -14)
    return total, lamp


def main(work: Path) -> None:
    """Write `V131.mp4`, with `voice.wav` and `bed.wav` for `scorecheck.py`."""
    work = work.resolve()
    home = open_film(work, "06-demo-maker", "V131", COMMIT, ["src/nobody"])
    band = importlib.import_module("band")
    spec = importlib.util.spec_from_file_location("v131_film", home / "src/nobody/film.py")
    film = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(film)
    count = round(film.T["end"] * RATE)
    film.music(work)
    music = fit(soundfile.read(work / "music.wav", always_2d=True)[0], count)
    voice = fit(speak(work, film.LINES, "af_heart", 1.05), count)
    under, lamp = effects(band, film.T, count)
    makeroom.OVER = [(film.T["lamp"] - 0.03, lamp)]
    makeroom.CEILING = 0.72
    deliver(work, "V131", trimmed(voice), music * 0.6 + under, dips=((22.5, -5.0),))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
