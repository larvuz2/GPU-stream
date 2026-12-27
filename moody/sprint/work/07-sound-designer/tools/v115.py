# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V115's sound: the maker's trot and voice, with recorded strikes for the sine clicks and bells.

    /opt/moody-tools/bin/python v115.py <empty work folder>

The maker's `music` is run as they wrote it and their lines are spoken again. Each held picture of the slow part
clicks on a woodblock, and each bell of the draft is a triangle, pitched as high or low as theirs stood to the rest.
"""

from __future__ import annotations

import importlib
import importlib.util
import sys
from pathlib import Path

import numpy as np
import soundfile

from finalmix import RATE, deliver, fit, open_film, speak
from struck import strike

COMMIT = "a43f0662"


def main(work: Path) -> None:
    """Write `V115.mp4`, with `voice.wav` and `bed.wav` for `scorecheck.py`."""
    work = work.resolve()
    home = open_film(work, "06-demo-maker", "V115", COMMIT, ["src/wheel"])
    band = importlib.import_module("band")
    spec = importlib.util.spec_from_file_location("v115_film", home / "src/wheel/film.py")
    film = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(film)
    count = round(film.T["end"] * RATE)
    film.music(work)
    music = fit(soundfile.read(work / "music.wav", always_2d=True)[0], count)
    voice = fit(speak(work, film.LINES, "af_heart", 1.1), count)

    effects = np.zeros((count, 2))
    click = strike(band, "high woodblock", 1.0, 0.1)
    for i in range(int((film.T["full"] - film.T["slow"]) * film.FPS / film.HOLD)):
        band.place(effects, click, film.T["slow"] + i * film.HOLD / film.FPS, -18)
    bells = ((film.T["back"], 0.8), (film.T["paint"], 1.3), (film.T["still"], 1.0), (film.T["forward"], 1.2),
             (25.75, 0.9), (film.T["tip"] + 0.2, 1.5))
    for at, pitch in bells:
        band.place(effects, strike(band, "triangle", pitch, 1.0), at, -18)

    deliver(work, "V115", voice, music * 0.45 + effects)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
