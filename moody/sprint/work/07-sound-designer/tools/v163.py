# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V163's sound: how loud a thing is. A call cut off in a fist, a whisper that travels, and a hello with nothing under it.

    SPRINT_CLONE=/tmp/sprint /opt/moody-tools/bin/python v163.py <empty work folder>

The maker's `speak` and `music` are run as they stand, and their hiss and noise give way to recordings. Ben's call is
the lights' own bells, struck loud on recorded xylophone and trumpet, and it stops dead as she closes her hand
(`CAUGHT`), with no music until she has put it out. The whisper is recorded breaths that cross from left to right as
the lights do. From her "hello?" until after his answer (`ALONE`) nothing sounds but the two voices. Needs what
`v160.py` needs.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import makeroom
import numpy as np
from finalmix import RATE, deliver, fit, open_film
from foley import Foley
from v139 import lay

SEAT = "03-shader-artist"
COMMIT = "5deb594a"
SECONDS = 30.0
CALL = 4.35
CAUGHT = 5.13
OUT = 6.12
ALONE = (19.1, 22.75)


def call(band_module) -> np.ndarray:
    """The shout across the room, peaking at 1, silent from the moment she has it."""
    band = band_module.Band(bpm=60, seed=1630, loose=0.2, room=0.6)
    notes = ("C5", "E5", "G5", "A5", "C6", "D6", "E6")
    step = (CAUGHT - CALL) / len(notes)
    band.play("xylophone", [(CALL + step * i, 0.3, note, 0.95) for i, note in enumerate(notes)])
    band.play("trumpet", [(CALL, CAUGHT - CALL, "G4", 0.85)], gain=-6)
    sound = band.render(SECONDS)
    sound[round(CAUGHT * RATE) :] = 0
    return sound / np.abs(sound).max()


def things(sounds: Foley) -> np.ndarray:
    """Every recorded sound."""
    total = np.zeros((round(SECONDS * RATE), 2))
    for k in range(3):  # the broom, until the finger stops it
        lay(total, sounds("rpg-audio/cloth2", 0.8, 0.35, low=3500), 0.05 + 0.4 * k, -18)
    shush = sounds("opengameart/breath-1", 1.6, 0.7)
    for at in (1.2, 5.3):
        lay(total, shush, at, -13)
    lay(total, sounds("impact-sounds/impactSoft_heavy_000", 1.1, 0.25, low=1800), CAUGHT, -9)  # caught
    lay(total, sounds("opengameart/breath-1", 2.4, 0.2, low=3000), OUT, -16)  # and out
    breath = sounds("opengameart/breath-1", 1.2, 0.7, low=6000)
    for start, stop in ((9.0, 11.7), (11.9, 14.7), (14.85, 16.6)):
        count = int((stop - start) / 0.45)
        for k in range(count):
            right = k / max(count - 1, 1)
            side = np.array([np.cos(right * np.pi / 2), np.sin(right * np.pi / 2)])
            lay(total, breath * side, start + 0.45 * k, -17)
    lay(total, sounds("rpg-audio/cloth1", 0.7, 0.6, low=2000), 17.5, -23)  # her hand comes up to the stone
    return total


def main(work: Path) -> None:
    """Write `V163.mp4`, with `voice.wav` and `bed.wav` for `scorecheck.py`."""
    work = work.resolve()
    home = open_film(work, SEAT, "V163", COMMIT, ["v163"])
    spec = importlib.util.spec_from_file_location("v163_film", home / "v163/make.py")
    maker = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(maker)

    length = round(SECONDS * RATE)
    said = maker.speak(work)[:length]
    voice = fit(np.stack([said, said], axis=1) * 0.6 / np.abs(said).max(), length)
    notes = fit(maker.music(work), length)  # puts `band` on the path
    notes *= 0.45 / np.abs(notes).max()
    clock = np.arange(length) / RATE
    held = np.interp(clock, (CALL - 0.3, CALL, OUT + 0.2, OUT + 0.9), (1, 0, 0, 1))
    alone = np.interp(clock, (ALONE[0] - 0.3, ALONE[0], ALONE[1], ALONE[1] + 0.4), (1, 0, 0, 1))
    bed = (notes * held[:, None] + things(Foley(work))) * alone[:, None]
    # the call is meant to be loud, so `room` must not lower it under the narrator
    makeroom.OVER = [(0.0, fit(call(importlib.import_module("band")), length) * 0.4)]
    deliver(work, "V163", voice, bed, ((27.9, -8.0), (28.65, -7.0), (29.35, -7.0)))  # music box strikes on the last lines


if __name__ == "__main__":
    main(Path(sys.argv[1]))
