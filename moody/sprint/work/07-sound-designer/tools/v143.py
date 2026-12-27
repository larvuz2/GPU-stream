# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V143's sound: the maker's chase and lines, a recorded shutter and crickets, and one rising note for each photo.

    /opt/moody-tools/bin/python v143.py <empty work folder>

The maker's `music` is run as it stands; their effects, made of sines and noise, are replaced. The shutter, the
dusk's crickets, the firefly's wings, the prints landing, and the pencil strokes of the teeth are CC0 recordings. The
thirty-six photos climb three octaves of celesta, a semitone each. Music and crickets stop before the blend mode
changes, so that half a second is silent, and a harp and celesta chord answers on the change. The music also leaves
the teeth alone.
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
from foley import Foley

SEAT = "06-demo-maker"
COMMIT = "dbf23698"
SECONDS = 29.6
HUSH = (14.05, 14.6)
"""The silence before Lighten."""
TEETH = (20.35, 22.05)
NAMES = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")


def things(sounds: Foley) -> np.ndarray:
    """Every sound that is not a note."""
    total = np.zeros((round(SECONDS * RATE), 2))

    def place(sound: np.ndarray, at: float, gain: float) -> None:
        start = round(at * RATE)
        sound = sound[: len(total) - start]
        total[start : start + len(sound)] += sound * 10 ** (gain / 20)

    night = sounds("opengameart/crickets-1")
    night = np.tile(night, (int(SECONDS * RATE / len(night)) + 1, 1))[: len(total)]
    total += night * 10 ** (-30 / 20)
    shutter = sounds("opengameart/camera-2")
    for at in (0.87, 3.22, 4.92, 22.05):
        place(shutter, at, -7)
    wings = sounds("opengameart/wing_flap-1", 1.6, 0.35)
    for at in (0.7, 3.05, 4.75):
        place(wings, at, -18)
    card = sounds("casino-audio/card-place-1", 1.2, 0.12)
    for at in prints():
        place(card, at, -21)
    pencil = [sounds(f"opengameart/pencil-{n}", 1.3, 0.22) for n in (1, 2)]
    for i in range(5):
        place(pencil[i % 2], 20.4 + i * 0.34, -12)
    return total


def prints() -> list[float]:
    """When each of the 36 photos lands on the pile, from the picture's `pile`; the first three are there at once."""
    return [5.8, 5.9, 6.0] + [5.8 + 3.4 * ((i + 1) / 33) ** (1 / 1.4) for i in range(33)]


def notes(band_module) -> np.ndarray:
    """The climb of the pile, and the chord on the change."""
    band = band_module.Band(bpm=60, seed=1143, room=0.3, loose=0.0)
    climb = [f"{NAMES[n % 12]}{4 + n // 12}" for n in range(36)]
    band.play("celesta", [(at, 0.3, note, 0.35 + 0.006 * i) for i, (at, note) in enumerate(zip(prints(), climb))], gain=-5)
    band.play("harp", [(14.6 + 0.03 * i, 2.0, note, 0.55) for i, note in enumerate(("D3", "A3", "D4", "F#4", "A4"))], gain=-4)
    band.play("celesta", [(14.6, 1.8, ["D5", "A5", "D6"], 0.55)], gain=-4)
    return band.render(SECONDS)


def main(work: Path) -> None:
    """Write `V143.mp4`, with `voice.wav` and `bed.wav` for `scorecheck.py`."""
    work = work.resolve()
    home = open_film(work, SEAT, "V143", COMMIT, ["src/firefly"])
    film = runpy.run_path(str(home / "src/firefly/film.py"), run_name="film")
    film["music"](work)
    band = importlib.import_module("band")
    count = round(SECONDS * RATE)
    clock = np.arange(count) / RATE
    voice = fit(speak(work, film["LINES"], "af_heart", 1.08), count)
    music = fit(soundfile.read(work / "music.wav", always_2d=True)[0], count)
    music *= np.interp(clock, (TEETH[0] - 0.25, TEETH[0], TEETH[1], TEETH[1] + 0.25), (1.0, 0.0, 0.0, 1.0))[:, None]
    bed = music + things(Foley(work))
    bed *= np.interp(clock, (HUSH[0] - 0.3, HUSH[0], HUSH[1] - 0.01, HUSH[1]), (1.0, 0.0, 0.0, 1.0))[:, None]
    # no note sounds in the hush, so they are laid after it, where its curve cannot touch the chord that ends it
    makeroom.ENCODER = ["-aac_coder", "fast"]
    deliver(work, "V143", voice, bed + fit(notes(band), count))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
