# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V117's sound: the maker's lines, with new music and recorded strikes for every synthesized sound of the draft.

    /opt/moody-tools/bin/python v117.py <empty work folder>

The maker's `speak` is run as they wrote it; their air, drips, swishes, and chimes are left out. A clarinet asks
and answers over a jazz guitar and an upright bass: it wonders while the card is tipped, rises as the word reads
right on the clear bag, sinks as the card is turned over, and plays the invitation out. A drip is a high bongo, the
shaken card a shaker, the bag and each turn a swoosh, and each chime a triangle.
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
from v129 import trimmed

COMMIT = "d824c424"
SECONDS = 30.0


def music(band) -> np.ndarray:
    """The score, in seconds, as it follows the picture."""
    b = band.Band(bpm=60, seed=117, room=0.3)
    clarinet, guitar, bass = [], [], []
    # the backward word: a small start, then the question of up and down
    clarinet += [(0.05, 0.22, "G4", 0.5), (0.3, 0.22, "B4", 0.5), (0.55, 0.9, "F4", 0.55), (3.4, 0.4, "E4", 0.4),
                 (4.4, 0.4, "G4", 0.45), (5.0, 0.4, "A4", 0.45), (5.6, 1.4, "B4", 0.5)]
    for i, root in enumerate(("C3", "A2", "F2", "G2", "C3", "A2", "F2", "G2")):
        bass.append((0.1 + i * 0.95, 0.5, root, 0.5))
        guitar.append((0.58 + i * 0.95, 0.3, (["E3", "G3"], ["C3", "E3"], ["A3", "C4"], ["B3", "D4"])[i % 4], 0.35))
    # the clear sheet goes up, and the word reads right
    bass += [(7.9, 2.6, "G2", 0.45)]
    guitar += [(8.6, 0.5, "D3", 0.35), (9.3, 0.5, "F3", 0.38), (10.0, 0.8, "A3", 0.4)]
    clarinet += [(11.0, 0.3, "C5", 0.5), (11.35, 0.3, "E5", 0.5), (11.7, 0.5, "G5", 0.55), (12.3, 1.2, "C5", 0.5)]
    guitar += [(11.0, 1.2, ["C3", "G3", "E4"], 0.45), (12.3, 1.4, ["F3", "A3", "E4"], 0.45)]
    bass += [(11.0, 1.2, "C3", 0.5), (12.3, 1.4, "F2", 0.5)]
    # front and back, told plainly
    for i, root in enumerate(("C3", "G2", "A2", "E2", "F2", "G2")):
        bass.append((13.9 + i * 1.0, 0.7, root, 0.42))
    clarinet += [(14.0, 0.8, "E4", 0.35), (15.0, 0.8, "D4", 0.35), (17.0, 0.5, "A4", 0.4), (17.6, 0.5, "G4", 0.4),
                 (18.2, 1.4, "E4", 0.4)]
    guitar += [(16.0 + i * 1.0, 0.8, (["C3", "E3"], ["B2", "D3"])[i % 2], 0.3) for i in range(4)]
    # bottom over top: a climb, and the drop at upside down
    clarinet += [(20.6 + 0.2 * i, 0.2, note, 0.4 + 0.03 * i) for i, note in enumerate(("C4", "D4", "E4", "G4", "A4", "C5"))]
    clarinet += [(22.0, 0.25, "D5", 0.55), (22.3, 0.9, "F#4", 0.5)]
    bass += [(20.6, 1.2, "G2", 0.45), (22.3, 0.9, "D2", 0.55)]
    # try it yourself
    for i in range(10):
        bass.append((23.3 + i * 0.52, 0.4, ("C3", "E3", "F3", "G3")[i % 4], 0.45))
        guitar.append((23.56 + i * 0.52, 0.22, (["E3", "G3"], ["G3", "C4"], ["A3", "C4"], ["B3", "D4"])[i % 4], 0.34))
    clarinet += [(23.3, 0.5, "G4", 0.4), (24.34, 0.5, "A4", 0.4), (25.38, 0.5, "B4", 0.4), (26.42, 1.6, "C5", 0.45)]
    guitar += [(28.65, 1.35, ["C3", "G3", "C4", "E4"], 0.45)]
    bass += [(28.65, 1.35, "C2", 0.5)]
    b.play("clarinet", clarinet, pan=-0.25, gain=-3)
    b.play("jazz guitar", guitar, pan=0.25, gain=-2)
    b.play("upright bass", bass)
    return fit(b.render(SECONDS), round(SECONDS * RATE))


def main(work: Path) -> None:
    """Write `V117.mp4`, with `voice.wav` and `bed.wav` for `scorecheck.py`."""
    work = work.resolve()
    home = open_film(work, "03-shader-artist", "V117", COMMIT, ["v117"])
    band = importlib.import_module("band")
    os.environ["SPRINT_CLONE"] = "/tmp/sprint"
    spec = importlib.util.spec_from_file_location("v117_make", home / "v117/make.py")
    make = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(make)

    count = round(SECONDS * RATE)
    line = make.speak(work)[0]
    voice = fit(np.stack([line, line], axis=1) * 0.6 / np.abs(line).max(), count)
    bed = music(band) * 0.5

    drip = strike(band, "high bongo", 1.9, 0.12)
    for at in (0.05, 6.9, 15.6, 22.9, 28.3, 29.4):
        band.place(bed, drip, at, -22)
    shake = strike(band, "shaker", 1.0, 0.15)
    for at in (0.3, 2.2, 2.45, 2.7):
        band.place(bed, shake, at - 0.04, -20)
    for at, pitch, seconds, gain in ((8.1, 1.4, 0.4, -20), (15.8, 1.0, 0.4, -20), (18.0, 0.7, 0.9, -22),
                                     (21.6, 0.75, 0.8, -21), (23.8, 1.4, 0.4, -21), (25.8, 0.9, 0.6, -22),
                                     (27.6, 0.9, 0.6, -22)):
        swoosh = band.hit("perc_swoosh", pitch, seconds)
        # the draft's swishes are centered on their seconds, and a recorded one swells to its middle
        band.place(bed, swoosh, at - np.abs(swoosh).max(1).argmax() / RATE, gain)
    for at, pitch in ((11.0, 0.84), (12.3, 1.25), (28.2, 1.0)):
        band.place(bed, strike(band, "triangle", pitch, 1.0), at, -20)

    deliver(work, "V117", trimmed(voice), bed, dips=((11.45, -6.0),))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
