# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V113's sound: the maker's voice, a picnic for flute, viola, and harp, and recorded strikes for the effects.

    /opt/moody-tools/bin/python v113.py <empty work folder>

The voice is spoken by the maker's `speak`. A harp goes round under the tree, a flute chirps where the draft's
birds did, and the paw's brushing is a brush on a drum. While the Moon bites the Sun the harp stops, and a low
viola and cello hold a fifth over a soft timpani stroke, where the draft had two sine tones. The harp comes back
for the sleeve, and the flute carries the invitation home. There are no leaves or birds of a real place: no
recording of them is at hand.
"""

from __future__ import annotations

import importlib
import importlib.util
import os
import sys
from pathlib import Path

import numpy as np

from finalmix import RATE, deliver, fit, open_film
from struck import strike

COMMIT = "dc95cbeb"
SECONDS = 30.0


def picnic(band) -> np.ndarray:
    """The score, its notes written in seconds."""
    players = band.Band(bpm=60, seed=113, room=0.4)
    rounds = [["G3", "B3", "D4", "G4", "B4", "D4"], ["E3", "G3", "B3", "E4", "G4", "B3"],
              ["C3", "E3", "G3", "C4", "E4", "G3"], ["D3", "F#3", "A3", "D4", "F#4", "A3"]]
    harp = []
    for first, last in ((0.1, 9.5), (13.8, 17.0), (23.8, 28.0)):
        for k in range(int((last - first) / 0.3)):
            at = first + k * 0.3
            harp.append((at, 0.9, rounds[int(at / 1.8) % 4][k % 6], 0.42 if k % 6 == 0 else 0.3))
    # down the beam with the sheet, then the chord it lands on
    fall = ["D6", "B5", "A5", "G5", "E5", "D5", "B4", "A4", "G4", "E4"]
    harp += [(11.0 + i * 0.25, 0.8, note, 0.34) for i, note in enumerate(fall)]
    harp += [(13.5, 2.0, ["G3", "D4", "G4", "B4"], 0.45), (28.2, 1.7, ["G3", "D4", "G4", "B4", "D5"], 0.45)]
    players.play("harp", harp, gain=-2, pan=-0.2)
    low = [(3.4, 2.2, "G3", 0.3), (9.6, 3.8, "D3", 0.3), (17.2, 3.0, "E3", 0.4), (20.2, 3.4, "C3", 0.42), (28.2, 1.7, "B3", 0.3)]
    players.play("viola", low, gain=-3, swell=0.3)
    players.play("cello", [(17.2, 3.0, "B2", 0.35), (20.2, 3.4, "G2", 0.4)], gain=-3, swell=0.3)
    chirps = []
    for at, pitch in ((0.05, "D6"), (0.3, "B5"), (5.9, "E6"), (8.9, "C6"), (16.5, "D6")):
        chirps += [(at, 0.07, pitch, 0.4), (at + 0.09, 0.1, band.number(pitch) + 4, 0.35)]
    tune = [(24.5, 0.6, "D5", 0.4), (25.1, 0.6, "G5", 0.4), (25.7, 1.0, "B5", 0.4), (26.8, 0.5, "A5", 0.35),
            (27.6, 2.2, "G5", 0.4)]
    players.play("flute", chirps + tune, gain=-4, pan=0.25)
    players.play("timpani", [(17.2, 2.5, "E2", 0.35)], gain=-4)
    return players.render(SECONDS)


def main(work: Path) -> None:
    """Write `V113.mp4`, with `voice.wav` and `bed.wav` for `scorecheck.py`."""
    work = work.resolve()
    home = open_film(work, "03-shader-artist", "V113", COMMIT, ["v113"])
    band = importlib.import_module("band")
    os.environ["SPRINT_CLONE"] = "/tmp/sprint"
    spec = importlib.util.spec_from_file_location("v113_make", home / "v113/make.py")
    make = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(make)
    count = round(SECONDS * RATE)
    said = make.speak(work)[0]
    voice = fit(np.repeat(said[:, None], 2, axis=1) * 0.6 / np.abs(said).max(), count)

    effects = np.zeros((count, 2))

    def put(sound: np.ndarray, at: float, gain: float) -> None:
        band.place(effects, sound, at, gain)

    brushes = band.Band(bpm=60, seed=4, room=0.2, loose=0.0)
    brushes.drums([(at + i * 0.13, "brush", 0.7 - 0.12 * i) for at in (0.75, 2.45) for i in range(3)], kit="brush", lay=0)
    effects += fit(brushes.render(SECONDS), count) * 0.4
    rush = band.hit("perc_swoosh", 1.0, 0.7)
    for at in (9.6, 16.4):
        put(rush, at - np.argmax(np.abs(rush).max(1)) / RATE, -15)
    for at, pitch, gain in ((13.5, 1.0, -17), (13.65, 1.5, -19), (27.7, 1.2, -19)):
        put(strike(band, "triangle", pitch, 1.0), at, gain)

    deliver(work, "V113", voice, fit(picnic(band), count) * 0.45 + effects, dips=((29.4, -6.0),))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
