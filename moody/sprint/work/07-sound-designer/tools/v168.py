# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V168's sound: the maker's players and voice, a real trumpet, and a room that falls almost silent.

    SPRINT_CLONE=/tmp/sprint /opt/moody-tools/bin/python v168.py <empty work folder>

Loud, louder, loudest, then a hole: the policeman's line moves from the flute to a trumpet, a snare joins the drum,
and from his climb over the sill (`QUIET`) everything sinks until the candlestick can be heard going back. Glass,
steps, sleepers, handcuffs, and the morning's bird are recordings. Needs what `v160.py` needs, and `band.py`'s
instruments.
"""

from __future__ import annotations

import importlib
import sys
from pathlib import Path

import makeroom
import numpy as np
from finalmix import RATE, deliver, fit
from foley import Foley
from kept import parts
from v139 import lay

SEAT = "05-film-maker"
COMMIT = "d19321f4"
SECONDS = 30.0
TIPS = (7.55, 8.25, 8.95, 14.2, 14.9, 15.6, 18.35, 18.85)
QUIET = (10.2, 20.6)
TRUMPET = (5.9, 7.5)


def rescore(instrument: str, notes: list) -> list[tuple[str, list]]:
    """The flute's notes of the third disaster, an octave down on a trumpet; every other note as it was."""
    loud = [n for n in notes if instrument == "flute" and TRUMPET[0] <= n[0] < TRUMPET[1]]
    if not loud:
        return [(instrument, notes)]
    brass = [(at, seconds, what[:-1] + str(int(what[-1]) - 1), min(1.0, strength + 0.25))
             for at, seconds, what, strength in loud]
    return [(instrument, [n for n in notes if n not in loud]), ("trumpet", brass)]


def snare() -> np.ndarray:
    """A roll on an orchestra's snare under the father's drum, growing into the trumpet."""
    band = importlib.import_module("band").Band(bpm=60, seed=1680, loose=0.3, room=0.3)
    band.drums([(4.6 + 0.0875 * k, "snare", 0.35 + 0.012 * k) for k in range(32)], kit="orchestra")
    return fit(band.render(SECONDS), round(SECONDS * RATE))


def things(sounds: Foley) -> np.ndarray:
    """Every recorded sound."""
    total = np.zeros((round(SECONDS * RATE), 2))

    def place(name: str, at: float, gain: float, pitch: float = 1.0, seconds: float | None = None,
              low: float = 0.0) -> None:
        lay(total, sounds(name, pitch, seconds, low=low), at, gain)

    place("impact-sounds/impactGlass_medium_001", 2.15, -9, 0.8, 0.6, low=7000)  # the pane cracks
    place("impact-sounds/impactGlass_light_002", 2.24, -14, 0.9, 0.5, low=7000)
    place("rpg-audio/cloth3", 1.15, -17, 1.3, 0.35, low=4000)  # a nightcap blows away
    for at in TIPS:  # tip: one soft toe on wood
        place("impact-sounds/impactWood_light_001", at, -17 if at < 10 else -22, 1.5, 0.08, low=2500)
    place("rpg-audio/creak1", 9.75, -22, 1.2, 0.5, low=3000)  # over the sill
    place("impact-sounds/footstep_carpet_002", 10.35, -24, 0.8, 0.2, low=2000)
    for at in (10.65, 13.75):  # the parents sleep
        place("freesound/snore-1", at, -31, 0.9, 1.4, low=1800)
    place("impact-sounds/impactMetal_light_002", 13.28, -22, 0.8, 0.45, low=5000)  # the candlestick, back
    place("rpg-audio/metalClick", 12.05, -28, 0.8, 0.25, low=4000)  # and lifted out of his hand to go
    place("opengameart/bird-1", 21.2, -26, 1.0, 1.2, low=6000)  # morning
    for at in (23.05, 23.18):  # handcuffs
        place("opengameart/chain-1", at, -13, 1.3, 0.3, low=7000)
    for at, gain in ((23.45, -21), (23.9, -24)):  # everybody says shh
        place("opengameart/breath-3", at, gain, 1.6, 0.45, low=6000)
    return total


def main(work: Path) -> None:
    """Write `V168.mp4`, with `voice.wav` and `bed.wav` for `scorecheck.py`."""
    work = work.resolve()
    notes, voice = parts(work, SEAT, "V168", COMMIT, rescore)
    drum = snare()
    notes = notes * (0.45 / np.abs(notes).max()) + drum * (0.16 / np.abs(drum).max())
    clock = np.arange(len(notes)) / RATE
    # each disaster louder than the last, then the hole
    notes *= np.interp(clock, (0, 3.1, 3.2, 4.5, 4.6, 5.9, 6.0, 7.3, 7.5, *QUIET, 21.4, 24.6, 24.9, 30),
                       (0.8, 0.8, 0.7, 0.7, 0.95, 0.95, 1.2, 1.2, 0.5, 0.22, 0.3, 0.7, 0.65, 1.8, 1.8))[:, None]
    makeroom.TARGET = -13.4
    deliver(work, "V168", voice, notes + things(Foley(work)))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
