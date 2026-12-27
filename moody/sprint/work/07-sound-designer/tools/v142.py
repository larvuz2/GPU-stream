# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V142's sound: the maker's notes and line, a knock on wood for every turn, and the first laugh heard again.

    /opt/moody-tools/bin/python v142.py <empty work folder>

The maker's `film.py` writes their music and effects, all soundfont recordings, and their lines are spoken as their
film speaks them. Added: a low woodblock each time the picture or the sign turns, which is also the neck's knock; the
opening's muted-trumpet laugh once more from the cook at the bakery, in the gap before the hats come off, so the two
are one voice; and a tick of claves as the nail gives way. After the kitchen goes dark nothing but the line sounds
until the king appears.
"""

from __future__ import annotations

import importlib
import runpy
import sys
from pathlib import Path

import numpy as np
import soundfile

import makeroom
from finalmix import RATE, deliver, fit, open_film, speak
from struck import strike

SEAT = "06-demo-maker"
COMMIT = "5d7e7222"
SECONDS = 29.6
TURNS = (12.3, 13.7, 14.8, 22.45, 24.65, 26.4, 28.1)
"""When the picture, then the sign, starts to turn, as in the maker's `stage.html`."""
LAUGH = 0.88
"""The seconds of the opening's laugh that the cook gives again."""
COOK_LAUGHS = 21.65


def main(work: Path) -> None:
    """Write `V142.mp4`, with `voice.wav` and `bed.wav` for `scorecheck.py`."""
    work = work.resolve()
    home = open_film(work, SEAT, "V142", COMMIT, ["src/king"])
    film = runpy.run_path(str(home / "src/king/film.py"), run_name="film")
    film["main"](work)
    band = importlib.import_module("band")

    count = round(SECONDS * RATE)
    voice = fit(speak(work, film["LINES"], "am_michael", 1.05), count)
    clock = np.arange(count) / RATE
    effects = fit(soundfile.read(work / "effects.wav", always_2d=True)[0], count)
    music = fit(soundfile.read(work / "music.wav", always_2d=True)[0], count)
    laugh = effects[: round(LAUGH * RATE)].copy()
    laugh[-RATE // 10 :] *= np.linspace(1, 0, RATE // 10)[:, None]
    bed = music + effects
    # the rim click that puts the light out rings until 2.35 s
    bed *= np.interp(clock, (2.35, 2.45, 2.75, 2.85), (1.0, 0.0, 0.0, 1.0))[:, None]
    band.place(bed, laugh, COOK_LAUGHS)
    knock = strike(band, "low woodblock", 0.55, 0.3)
    creak = strike(band, "low woodblock", 1.2, 0.05)
    for at in TURNS:
        for i in range(3):
            band.place(bed, creak, at + 0.05 * i, -19 - i)
        band.place(bed, knock, at + 0.4, -10)
    band.place(bed, strike(band, "claves", 1.3, 0.1), 9.5, -16)
    makeroom.TARGET, makeroom.CEILING = -13.0, 0.72
    deliver(work, "V142", voice, bed)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
