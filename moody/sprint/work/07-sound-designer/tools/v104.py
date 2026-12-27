# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V104's sound: the maker's waltz and voice, with recorded footfalls and bells where the draft had noise and sines.

    /opt/moody-tools/bin/python v104.py <empty work folder>

The footfalls are taken from the picture's own walk (`stage.html`): a foot lands when the walk's phase, 9.2 radians
a second, passes a multiple of pi. The man treads a low woodblock and the woman a high one, the viewer's three steps
aside are on a low conga, the bells are a recorded glockenspiel as each distance and the shared height are marked,
and a woodblock taps when the hands meet again.
"""

from __future__ import annotations

import importlib
import sys
from pathlib import Path

import numpy as np
import soundfile

from finalmix import RATE, deliver, fit, open_film, speak
from struck import strike

COMMIT = "55c510fa"
WALK = 9.2


def falls(first: float, last: float, origin: float = 0.0, offset: float = 0.0) -> list[float]:
    """The seconds between `first` and `last` at which a foot of this walk lands."""
    found = (origin + (k * np.pi - offset) / WALK for k in range(200))
    return [at for at in found if first + 0.05 < at < last - 0.05]


def main(work: Path) -> None:
    """Write `V104.mp4`, with `voice.wav` and `bed.wav` for `scorecheck.py`."""
    work = work.resolve()
    home = open_film(work, "06-demo-maker", "V104", COMMIT, ["src/room"])
    sys.path.insert(0, str(home / "src/room"))
    film = importlib.import_module("film")
    band = importlib.import_module("band")
    t = film.T
    count = round(t["end"] * RATE)
    film.music(work)
    music = soundfile.read(work / "music.wav")[0]
    voice = fit(speak(work, film.LINES, "af_heart", 1.08), count)

    effects = np.zeros((count, 2))
    his = strike(band, "low woodblock", 0.6, 0.14)
    hers = strike(band, "high woodblock", 0.62, 0.12)
    walks = [(falls(t["swap"], t["swapped"], t["swap"]), falls(t["swap"], t["swapped"], t["swap"], 1.4))]
    walks += [(falls(a, b), falls(a, b)[1::2]) for a, b in ((t["meet"], t["meet"] + 1.3), (t["back"], t["back"] + 1.6))]
    for woman, man in walks:
        for at in woman:
            band.place(effects, hers, at, -21)
        for at in man:
            band.place(effects, his, at + 0.02, -18)
    mine = strike(band, "low conga", 0.8, 0.3)
    for at in (t["aside"] + 0.1, t["aside"] + 0.75, t["aside"] + 1.4):
        band.place(effects, mine, at, -9)

    bells = band.Band(bpm=60, seed=104, room=0.3, loose=0.0)
    # 1x and 2x are written when their lines have finished drawing
    bells.play("celesta", [(t["far"] + 0.1, 1.2, "E5", 0.5), (t["far"] + 0.7, 1.4, "A5", 0.65),
                           (t["same"] + 0.1, 1.2, "C6", 0.55), (t["same"] + 0.4, 1.6, "C6", 0.6),
                           (t["home"], 1.4, "G5", 0.45)])
    effects += bells.render(t["end"]) * 10 ** (-7 / 20)
    band.place(effects, strike(band, "high woodblock", 1.0, 0.1), t["shake"] + 0.8, -19)

    bed = fit(music, count) * 0.6 + effects
    deliver(work, "V104", voice, bed)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
