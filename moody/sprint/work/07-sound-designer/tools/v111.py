# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V111's sound: the maker's sneaking tune and voice, with recorded strikes where the draft had noise and sines.

    /opt/moody-tools/bin/python v111.py <empty work folder>

The seconds come from the picture (`stage.html`). A cabasa beats with the wings, claves snap as the beak comes away
empty and a conga takes the landing, woodblocks knock as each disc turns away and a celesta answers as each turns
back, and the feet fall on woodblocks where the hop and the walk touch down. The maker's quiet from 11.6 s, where the
square is gone, is left quiet: nothing is added until the app's window slides in at 12.5 s.
"""

from __future__ import annotations

import importlib
import sys
from pathlib import Path

import numpy as np
import soundfile

from finalmix import RATE, deliver, fit, open_film, speak
from struck import strike

COMMIT = "dbccf42f"


def main(work: Path) -> None:
    """Write `V111.mp4`, with `voice.wav` and `bed.wav` for `scorecheck.py`."""
    work = work.resolve()
    home = open_film(work, "06-demo-maker", "V111", COMMIT, ["src/square"])
    sys.path.insert(0, str(home / "src/square"))
    film = importlib.import_module("film")
    band = importlib.import_module("band")
    t = film.T
    count = round(t["end"] * RATE)
    film.music(work)
    music = soundfile.read(work / "music.wav")[0]
    voice = fit(speak(work, film.LINES, "af_heart", 1.08), count)

    effects = np.zeros((count, 2))

    def put(sound: np.ndarray, at: float, gain: float) -> None:
        band.place(effects, sound, at, gain)

    wing = strike(band, "cabasa", 0.55, 0.14)
    for at in np.arange(0.05, t["yank"], 2 * np.pi / 26):
        put(wing, float(at), -19)
    put(strike(band, "claves", 1.0, 0.12), t["yank"], -12)
    put(strike(band, "shaker", 0.5, 0.45), t["yank"] + 0.05, -16)
    thud = strike(band, "low conga", 0.75, 0.35)
    put(thud, t["yank"] + 0.78, -12)
    foot = strike(band, "low woodblock", 0.75, 0.1)
    for quarter in range(1, 5):
        put(foot, t["hop"] + quarter * (t["away"] - t["hop"]) / 4, -20)
    for disc in range(4):
        put(strike(band, "high woodblock", 0.9 - 0.11 * disc, 0.18), t["away"] + disc * 0.3 + 0.35, -13)
    slide = strike(band, "shaker", 0.45, 0.5)
    put(slide, t["window"], -18)
    put(slide, t["back"] - 0.45, -20)

    bells = band.Band(bpm=60, seed=111, room=0.3, loose=0.0)
    bells.play("celesta", [(t["back"] + disc * 0.3 + 0.35, 1.2, note, 0.5 + 0.05 * disc)
                           for disc, note in enumerate(["D5", "F5", "A5", "D6"])])
    effects += bells.render(t["end"]) * 10 ** (-7 / 20)

    # the glad hops land each time |sin(7 (t - back))| passes zero, once it has grown in and before it dies at 19.5 s
    for k in range(3, 8):
        put(foot, t["back"] + k * np.pi / 7, -20)
    for at in np.arange(t["walk"], t["walk"] + 0.8, 2 * np.pi / 30):
        put(wing, float(at), -17)
    step = strike(band, "high woodblock", 0.7, 0.09)
    for k in range(10):
        put(step, t["walk"] + 0.8 + 0.4 * k, -17)

    deliver(work, "V111", voice, fit(music, count) * 0.6 + effects)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
