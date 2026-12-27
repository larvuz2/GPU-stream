# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V152's sound: the maker's march and lines, a bear who hums on a bassoon, and recorded wood, paper, and cloth.

    /opt/moody-tools/bin/python v152.py <empty work folder>

The maker's `music` is run as it stands; their effects, made of sines and noise, are replaced by CC0 recordings. The
bear's hum is two low notes of a bassoon and a cello together, heard as the last edge reaches the top and again just
before the bear walks into the room, so that it is known before it is seen. The three edges land on wood, then paper,
then cloth, each lower than the last as grandpa shrinks. The frame comes back with a knock on the wall and the noses
meet with a very soft one. A clarinet carries the two stretches where the second photo stands still.
"""

from __future__ import annotations

import importlib
import runpy
import sys
from pathlib import Path

import numpy as np
import soundfile

from finalmix import RATE, deliver, fit, open_film, speak
from foley import Foley

SEAT = "06-demo-maker"
COMMIT = "f3408f7f"
SECONDS = 29.8
HUMS = (18.9, 23.75)


def things(sounds: Foley) -> np.ndarray:
    """Every sound that is not a note."""
    total = np.zeros((round(SECONDS * RATE), 2))

    def place(sound: np.ndarray, at: float, gain: float) -> None:
        start = round(at * RATE)
        sound = sound[: len(total) - start]
        total[start : start + len(sound)] += sound * 10 ** (gain / 20)

    wood = "impact-sounds/impactWood_medium_000"
    place(sounds(wood, 0.8), 0.9, -15)  # the frame and grandpa arrive
    edges = ((6.0, wood, 1.0), (9.0, "rpg-audio/bookPlace1", 0.85), (12.0, "rpg-audio/cloth1", 0.7))
    for at, landing, pitch in edges:
        place(sounds("rpg-audio/cloth2", 0.8), at, -20)
        place(sounds(landing, pitch), at + 0.8, -8)
    place(sounds("impact-sounds/impactWood_heavy_000", 0.9), 14.72, -8)
    tick = sounds("rpg-audio/metalClick", 1.5, 0.05)
    for i in range(24):  # the drag
        place(tick, 16.7 + i * 0.1, -27)
    place(sounds("impact-sounds/impactWood_heavy_001", 0.75), 22.9, -7)
    for i, at in enumerate((24.95, 25.5, 26.05, 26.55)):
        place(sounds(f"impact-sounds/footstep_wood_00{i}", 0.7), at, -10)
    place(sounds("impact-sounds/impactSoft_heavy_000", 0.8), 26.95, -7)
    place(sounds(wood, 1.2, 0.15, low=1500), 27.4, -22)  # nose to nose
    return total


def notes(band_module) -> np.ndarray:
    """The bear's two hums, and the clarinet over the still photo."""
    band = band_module.Band(bpm=60, seed=1152, room=0.3, loose=0.3)
    hum = [(at + offset, length, note, 0.6) for at in HUMS for offset, length, note in ((0.0, 0.3, "E2"), (0.34, 0.6, "G2"))]
    band.play("bassoon", hum, gain=-1)
    band.play("cello", hum, gain=-4)
    phrases = ((8.3, "E4"), (8.75, "G4"), (9.2, "D4"), (13.2, "D4"), (13.65, "F4"), (14.1, "B3"))
    band.play("clarinet", [(at, 0.45, note, 0.38) for at, note in phrases], gain=-8, pan=-0.25)
    return band.render(SECONDS)


def main(work: Path) -> None:
    """Write `V152.mp4`, with `voice.wav` and `bed.wav` for `scorecheck.py`."""
    work = work.resolve()
    home = open_film(work, SEAT, "V152", COMMIT, ["src/bear"])
    film = runpy.run_path(str(home / "src/bear/film.py"), run_name="film")
    film["music"](work)
    band = importlib.import_module("band")
    count = round(SECONDS * RATE)
    voice = fit(speak(work, film["LINES"], "af_heart", 1.08), count)
    music = fit(soundfile.read(work / "music.wav", always_2d=True)[0], count)
    deliver(work, "V152", voice, music + fit(notes(band), count) + things(Foley(work)))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
