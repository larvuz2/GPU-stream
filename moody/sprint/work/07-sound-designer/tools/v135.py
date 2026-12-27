# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V135's sound: the maker's score and lines, with recordings for the steps, the gasps, and the mirror.

    /opt/moody-tools/bin/python v135.py <empty work folder>

The maker's `speak` and `music` are run as they wrote them; their `things`, made from noise and partials, is left
out. A step is a soft tom, each small "oh" the soundfont's sung vowels stepping up, and the mirror meets its stool
with a low woodblock. The three falling tuba notes and the three plucked ones are the joke and fall where the last
lines are said, so they are taken out of the maker's score and laid over the balance, where nothing turns them down.
"""

from __future__ import annotations

import importlib
import importlib.util
import os
import sys
from pathlib import Path

import numpy as np
import soundfile

import makeroom
from finalmix import RATE, deliver, fit, open_film
from struck import strike
from v129 import trimmed

COMMIT = "d4fdef39"
SECONDS = 30.0


def things(band) -> np.ndarray:
    """The recordings, each on the second of the maker's sound it stands for."""
    total = np.zeros((round(SECONDS * RATE), 2))
    step = band.hit("drum_tom_lo_soft", 1.3, 0.2)
    for i in range(6):
        for at in (2.45 + 1.45 * i, 2.85 + 1.45 * i):
            band.place(total, step, at, -18)
    for i, (at, notes) in enumerate(((6.0, ("A3", "C#4")), (8.8, ("E3", "G3")), (11.4, ("D4", "F#4")))):
        oh = band.Band(bpm=60, seed=1350 + i, room=0.4)
        oh.play("voice oohs", [(0.0, 0.14, notes[0], 0.5), (0.12, 0.3, notes[1], 0.6)])
        band.place(total, band.level(oh.render(1.2), -30), at)
    band.place(total, strike(band, "low woodblock", 0.55, 0.4), 19.6, -12)
    band.place(total, band.hit("drum_tom_mid_soft", 0.8, 0.4), 19.6, -16)
    return total


def joke(band) -> np.ndarray:
    """His three falling tuba notes and her three plucked ones, on the maker's seconds, peaking at 1."""
    two = band.Band(bpm=60, seed=1359, loose=0.3, room=0.4)
    two.play("tuba", [(21.15, 0.22, "G2", 0.6), (21.38, 0.22, "F#2", 0.6), (21.61, 0.6, "F2", 0.6)], pan=0.3)
    two.play("pizzicato", [(23.0, 0.2, "C4", 0.8), (23.12, 0.2, "G4", 0.8), (23.24, 0.4, "C5", 0.8)])
    sound = fit(two.render(SECONDS), round(SECONDS * RATE))
    sound /= np.abs(sound).max()
    # the plucks fall under the invitation
    sound[round(22.8 * RATE) :] *= 0.55
    return sound


def main(work: Path) -> None:
    """Write `V135.mp4`, with `voice.wav` and `bed.wav` for `scorecheck.py`."""
    work = work.resolve()
    home = open_film(work, "03-shader-artist", "V135", COMMIT, ["v135"])
    os.environ["SPRINT_CLONE"] = "/tmp/sprint"
    source = (home / "v135/make.py").read_text(encoding="utf-8")
    moved = [line for line in source.splitlines(keepends=True) if "(21.15, 0.22" in line or "(23.0, 0.2, \"C4\"" in line]
    assert len(moved) == 2, moved
    for line in moved:
        source = source.replace(line, "")
    (home / "v135/score.py").write_text(source, encoding="utf-8")
    spec = importlib.util.spec_from_file_location("v135_make", home / "v135/score.py")
    make = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(make)

    count = round(SECONDS * RATE)
    line = make.speak(work)
    scale = 0.6 / np.abs(line).max()
    voice = fit(np.stack([line, line], axis=1) * scale, count)
    music = fit(make.music(work), count)
    # `make.music` has put the maker's copy of `band.py` on the path
    band = importlib.import_module("band")
    # the maker lays the score 0.55 under the voice; `room` in `deliver` does the ducking
    bed = music * 0.55 * scale + things(band) * 0.6
    over = joke(band) * 0.11
    makeroom.OVER = [(0.0, over)]
    makeroom.CEILING = 0.72
    makeroom.TARGET = -13.3
    deliver(work, "V135", trimmed(voice), bed, dips=((23.55, -4.0),))
    soundfile.write(work / "over.wav", over, RATE, subtype="FLOAT")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
