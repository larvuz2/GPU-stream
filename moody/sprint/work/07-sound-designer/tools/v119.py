# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V119's sound: the maker's minuet and lines, with recordings for every synthesized effect of the draft.

    /opt/moody-tools/bin/python v119.py <empty work folder>

The maker's `music` is run as they wrote it and their lines are spoken again; their `effects`, made from noise and
sine waves, is left out. Each effect sits on the maker's own second: a swoosh for the lamp's walk and the waste
pushed off, a woodblock for each piece that lands, and a triangle for each shadow that arrives.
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

COMMIT = "0aef3108"


def effects(band, film, count: int) -> np.ndarray:
    """The recordings, each on the maker's second."""
    total = np.zeros((count, 2))
    swoosh = band.hit("perc_swoosh", 0.8, 1.0)
    for at in (0.4, film.WALK + 0.2, film.WALK + 1.1, 16.3, 18.6):
        # the draft's swishes swell to the middle of their second, and so does a recorded one
        band.place(total, swoosh, max(0.0, at + 0.5 - np.abs(swoosh).max(1).argmax() / RATE), -21)
    knock = strike(band, "low woodblock", 0.7, 0.2)
    for at in (17.4, 17.55, 17.75, 19.8):
        band.place(total, knock, at, -18)
    for at, pitch in ((8.2, 1.0), (film.BOTH, 0.75), (film.BOTH + 0.15, 1.12)):
        band.place(total, strike(band, "triangle", pitch, 0.7), at, -22)
    return total


def main(work: Path) -> None:
    """Write `V119.mp4`, with `voice.wav` and `bed.wav` for `scorecheck.py`."""
    work = work.resolve()
    home = open_film(work, "06-demo-maker", "V119", COMMIT, ["src/shadows"])
    band = importlib.import_module("band")
    spec = importlib.util.spec_from_file_location("v119_film", home / "src/shadows/film.py")
    film = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(film)
    count = round(film.END * RATE)
    film.music(work)
    music = fit(soundfile.read(work / "music.wav", always_2d=True)[0], count)
    voice = fit(speak(work, film.LINES, "af_heart", 1.1), count)
    # the strikes come out of the AAC encoder above the usual ceiling
    makeroom.CEILING = 0.72
    # the second swoosh of the walk meets "a quarter round"
    deliver(work, "V119", voice, music * 0.45 + effects(band, film, count), dips=((7.0, -5.0),))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
