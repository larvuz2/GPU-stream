# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V162's sound: the maker's players and voice, with a recorded stick on stone behind a recorded pair of shoes.

    SPRINT_CLONE=/tmp/sprint /opt/moody-tools/bin/python v162.py <empty work folder>

The film lives by her stick (`TAPS`, the maker's), which always comes a little after his own step (`HIS`, from the
walk cycles in `steps.cpp`) and is never louder than it. The players step back for every strike. In the row at the
end each of the seven walks its own way (`ROW`). Needs what `v160.py` needs, and `band.py`'s instruments.
"""

from __future__ import annotations

import sys
from pathlib import Path

import makeroom
import numpy as np
from finalmix import RATE, deliver
from foley import Foley
from kept import parts
from v139 import lay, stretch

SEAT = "05-film-maker"
COMMIT = "3c633eb3"
SECONDS = 30.0
TAPS = (0.55, 1.55, 2.45, 5.0, 6.1, 6.6, 7.1, 7.6, 8.3, 8.55, 8.8, 9.05, 9.3, 9.55, 9.8, 10.05, 10.3, 10.55,
        11.3, 12.2, 13.1, 14.9, 15.6, 24.3, 24.9)
# his footfalls: the stroll, tiptoe (two a second), the run, and two steps up to his door
HIS = (0.02, 0.28, *(5.85 + 0.5 * k for k in range(5)), *(8.1 + np.pi / 13 * k for k in range(11)))
# who joins the row, when they arrive, and the shoe: a recording, its pitch, and where it is low-passed
ROW = (
    (24.9, "impact-sounds/footstep_carpet_001", 0.8, 2500),  # the old man's slippers
    (25.4, "impact-sounds/footstep_wood_001", 1.35, 4000),  # clogs
    (25.9, "impact-sounds/footstep_grass_002", 1.1, 3500),
    (26.4, "impact-sounds/footstep_snow_000", 1.3, 4000),
    (26.9, "rpg-audio/footstep05", 0.65, 2000),  # the policeman's boots
)


def things(sounds: Foley) -> np.ndarray:
    """Every recorded sound that is not an instrument."""
    total = np.zeros((round(SECONDS * RATE), 2))

    def place(name: str, at: float, gain: float, pitch: float = 1.0, seconds: float | None = None,
              low: float = 0.0) -> None:
        lay(total, sounds(name, pitch, seconds, low=low), at, gain)

    wind = sounds("opengameart/wind-1", low=900)
    stretch(total, wind, 0.0, 13.6, -30)
    stretch(total, wind, 17.6, 30.0, -31)
    for k, at in enumerate(HIS):
        running = 8.0 < at < 10.6
        gain = -11 if at < 1 else -15 if at < 8 else -12  # tiptoe is quiet, a run is not
        place(f"impact-sounds/footstep_concrete_00{k % 4}", at, gain, 0.9 if running else 0.8, 0.14, low=1400)
    for k, at in enumerate(TAPS):  # her stick: a small knock of wood, always under his shoe
        # (alone in the dark at his door, 11 to 14 s, nothing of his is there to outdo)
        gain = -12 if at < 5.5 else -15 if at < 11 else -10 if at < 14 else -14
        place(f"impact-sounds/impactWood_light_00{(0, 2)[k % 2]}", at, gain, 2.1, 0.09, low=7000)
    place("opengameart/breath-2", 1.02, -24, 0.8, 0.5, low=2500)  # a far lantern goes out
    place("rpg-audio/cloth2", 3.0, -22, 1.1, 0.4, low=3500)  # the shoe goes up
    place("rpg-audio/doorClose_2", 10.72, -13, 0.85, 0.7, low=2500)  # his back hits the door
    place("rpg-audio/metalClick", 19.35, -24, 0.7, 0.3, low=4000)  # her dead lantern
    place("opengameart/breath-2", 19.45, -28, 0.6, 0.6, low=1800)  # its last thread of smoke
    for at in (23.95, 24.15):  # she hops in
        place("impact-sounds/footstep_concrete_001", at, -22, 1.3, 0.1, low=2500)
    for at, name, pitch, low in ROW:
        for back in (0.55, 0.3, 0.05):
            place(name, at - back, -17, pitch, 0.22, low)
    for k in range(7):  # and they all set off, each in their own time
        name, pitch, low = ROW[k % len(ROW)][1:]
        place(name, 28.05 + 0.23 * k, -21, pitch, 0.2, low)
    return total


def main(work: Path) -> None:
    """Write `V162.mp4`, with `voice.wav` and `bed.wav` for `scorecheck.py`."""
    work = work.resolve()
    notes, voice = parts(work, SEAT, "V162", COMMIT)
    clock = np.arange(len(notes)) / RATE
    back = np.ones(len(notes))
    for at in TAPS:  # the players leave room for the knock
        back = np.minimum(back, np.interp(clock, (at - 0.06, at, at + 0.1, at + 0.22), (1, 0.4, 0.4, 1)))
    notes *= 0.3 / np.abs(notes).max() * back[:, None]
    makeroom.TARGET = -13.4
    deliver(work, "V162", voice, notes + things(Foley(work)))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
