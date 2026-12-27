# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V165's sound: one wet click for every dab, only the room at the counter, and nothing while she looks.

    SPRINT_CLONE=/tmp/sprint /opt/moody-tools/bin/python v165.py <empty work folder>

The clock and the lines are read from the maker's `film.py`. Their tiptoe of bassoon and pizzicato is played by
`band.py`, with the timing of hands, and stops dead at the counter (`T["born"]`). Each dab is the same recorded drip,
played faster and so brighter the less there is left of him. From `LOOK` until she beams there is no sound at all.
Then the celesta opens it all again. Needs what `v160.py` needs, and `band.py`'s instruments.
"""

from __future__ import annotations

import importlib
import importlib.util
import sys
from pathlib import Path

import makeroom
import numpy as np
from finalmix import RATE, deliver, fit, open_film, speak
from foley import Foley
from v139 import lay, stretch

SEAT = "06-demo-maker"
COMMIT = "0aa1b2d5"
SECONDS = 30.0
LOOK = 17.75


def music(band_module, clock: dict[str, float]) -> np.ndarray:
    """The score, in seconds of the film."""
    band = band_module.Band(bpm=60, seed=165, font="fluid", room=0.3)
    parts: dict[str, list] = {}

    def note(instrument: str, at: float, seconds: float, what, strength: float) -> None:
        parts.setdefault(instrument, []).append((at, seconds, what, strength))

    low, pluck = (38, 45, 41, 44), (62, 65, 69, 68)
    for i in range(int((SECONDS - 1.4) / 0.5)):
        at = i * 0.5
        if clock["born"] - 0.1 <= at < clock["beam"]:
            continue
        lean = 0.06 if i % 4 == 0 else -0.03 * (i % 3)
        note("bassoon", at, 0.3, low[i % 4], 0.42 + lean)
        if not (clock["dab"] <= at < clock["born"] and i % 2):  # thinner under the brush
            note("pizzicato", at + 0.25, 0.2, pluck[i % 4], 0.32 + lean)
    for i, key in enumerate((74, 78, 81, 86)):  # she beams
        note("celesta", clock["beam"] + 0.12 * i, 0.9, key, 0.55)
    note("strings", clock["beam"], 2.0, [50, 57, 66], 0.3)
    for i, key in enumerate((62, 66, 69, 74, 78)):  # off it flies
        note("harp", clock["fly"] + 0.08 * i, 1.2, key, 0.45)
    for i in range(12):  # he draws his freckles back
        note("marimba", clock["fly"] + 1.52 + i * 0.52, 0.25, 72 + (i % 5) * 2, 0.34)
    note("celesta", 28.6, 1.3, [74, 81, 86], 0.4)
    note("bassoon", 28.6, 1.0, 38, 0.45)
    note("pizzicato", 28.62, 0.6, [50, 57, 62], 0.45)
    for instrument, notes in parts.items():
        band.play(instrument, notes, swell=0.25 if instrument == "strings" else 0.0)
    return band.render(SECONDS)


def things(sounds: Foley, clock: dict[str, float]) -> np.ndarray:
    """Every recorded sound but the dabs."""
    total = np.zeros((round(SECONDS * RATE), 2))
    lay(total, sounds("ui-audio/switch2", 1.0, 0.2), clock["flash"], -12)  # the camera
    lay(total, sounds("opengameart/paper-1", 1.0, 0.45, low=6000), clock["print"], -14)
    lay(total, sounds("impact-sounds/impactSoft_heavy_000", 1.4, 0.2, low=2000), clock["thumb"] + 0.45, -14)
    room = sounds("opengameart/wind-1", low=500)  # the hall at the counter
    stretch(total, room, clock["born"], LOOK, -27)
    lay(total, sounds("opengameart/paper-3", 1.0, 0.45, low=6000), 14.15, -16)  # she holds up the photo
    lay(total, sounds("impact-sounds/impactWood_light_000", 0.9, 0.3, low=3000), clock["dummy"], -13)  # the dummy
    ticks = np.arange(len(total)) / RATE
    total *= np.interp(ticks, (LOOK - 0.15, LOOK, clock["beam"] - 0.01, clock["beam"]), (1, 0, 0, 1))[:, None]
    return total


def dabs(sounds: Foley, clock: dict[str, float]) -> list[tuple[float, np.ndarray]]:
    """The same wet click for each dab, a step brighter every time."""
    steps = (0, 0.55, 1.02, 1.42, 1.76, 2.05, 2.3, 2.52, 2.72, 2.9)
    times = [clock["dab"], *(clock["freckles"] + s for s in steps), clock["scar"], clock["nose"], clock["mouth"]]
    return [(at, sounds("freesound/drip-1", 1.0 + 0.07 * i, 0.12) * 0.13) for i, at in enumerate(times)]


def main(work: Path) -> None:
    """Write `V165.mp4`, with `voice.wav` and `bed.wav` for `scorecheck.py`."""
    work = work.resolve()
    home = open_film(work, SEAT, "V165", COMMIT, ["src/passport"])
    spec = importlib.util.spec_from_file_location("v165_film", home / "src/passport/film.py")
    maker = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(maker)
    length = round(SECONDS * RATE)
    voice = fit(speak(work, maker.LINES, "bf_emma", 1.05), length)
    sounds = Foley(work)
    notes = fit(music(importlib.import_module("band"), maker.T), length)
    ticks = np.arange(length) / RATE
    born, beam = maker.T["born"], maker.T["beam"]
    notes *= np.interp(ticks, (born - 0.08, born, beam - 0.02, beam), (1, 0, 0, 1))[:, None]
    makeroom.OVER = dabs(sounds, maker.T)
    deliver(work, "V165", voice, notes * 0.45 / np.abs(notes).max() + things(sounds, maker.T),
            ((28.6, -4.0), (29.1, -3.0)))  # the last chord on the address


if __name__ == "__main__":
    main(Path(sys.argv[1]))
