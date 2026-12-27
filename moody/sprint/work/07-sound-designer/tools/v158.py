# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V158's sound: the maker's plucks and marimba, silence for the stare, a recorded snap, and a night of breath.

    /opt/moody-tools/bin/python v158.py <empty work folder>

After one pluck that opens the film there is nothing beside the line while she stares (until `STARE`). The long strip
snaps short with a recorded zipper and latch. At night the maker's tune is left out: there is breath, a few crickets
far off, one small creak as the bean takes her finger, and one note to end on. Needs fluidsynth and the FluidR3
soundfont.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import makeroom
import numpy as np
from finalmix import RATE, deliver, fit, open_film, speak
from foley import Foley
from v139 import lay, stretch

SEAT = "06-demo-maker"
COMMIT = "da4749c4"
SECONDS = 30.0
STARE = 4.2
SNAP = 7.75
NIGHT = 21.6
HOLD = 23.5
"""When the small bean takes her finger."""


def music(maker, work: Path) -> np.ndarray:
    """The maker's daytime notes, from the end of the stare to the night, and one last note."""
    opening = [(0.02, 50, 70, 0.3)]
    waiting = [(STARE + 0.2 + i * 0.9, (50, 57, 53, 57)[i % 4], 56, 0.3) for i in range(3)]
    round_ = [(8.3 + i * 0.27, (62, 66, 69, 74, 69, 66)[i % 6] + (2 if i % 12 >= 6 else 0), 66, 0.22) for i in range(24)]
    careful = [(14.9 + i * 0.62, (55, 59, 62, 64, 66)[i], 68, 0.3) for i in range(5)] + [(17.95, 67, 62, 0.4), (18.35, 69, 62, 0.4)]
    joined = [(18.6 + i * 0.2, (62, 66, 69, 74, 78, 81, 86)[i], 74, 0.5) for i in range(7)] + [(20.35, 81, 60, 0.8), (20.95, 78, 56, 0.6)]
    last = [(29.2, 74, 48, 0.7)]
    return (maker.play(work, "pizz", 45, opening + waiting + careful) + maker.play(work, "marimba", 12, round_ + joined)
            + maker.play(work, "celesta", 8, last))


def things(maker, work: Path, sounds: Foley) -> np.ndarray:
    """The maker's pot and touch on their woodblock, and every recorded sound."""
    taps = [(16.2 + i * 0.19, 61, 54 + i * 4, 0.08) for i in range(8)] + [(13.35, 77, 50, 0.1), (19.6, 81, 100, 0.6)]
    total = maker.play(work, "taps", 0, taps, channel=9)
    total *= 0.3 / np.abs(total).max()
    for k in range(5):  # her finger on the playhead
        lay(total, sounds("ui-audio/rollover1", 0.7 + 0.04 * k), 4.3 + 0.6 * k, -20)
    lay(total, sounds("ui-audio/mouseclick1"), SNAP - 0.05, -10)
    lay(total, sounds("opengameart/zipper-1", 2.6, 0.22), SNAP, -9)
    lay(total, sounds("rpg-audio/metalLatch", 1.3, 0.2), SNAP + 0.2, -16)
    breath = sounds("opengameart/breath-1", 0.8, 2.0, low=2500)
    for at in (NIGHT + 0.2, NIGHT + 3.4, NIGHT + 6.4):
        lay(total, breath, at, -26)
    stretch(total, sounds("opengameart/crickets-1", low=6000), NIGHT, SECONDS, -35)
    lay(total, sounds("rpg-audio/creak1", 1.5, 0.45), HOLD, -15)
    return total


def main(work: Path) -> None:
    """Write `V158.mp4`, with `voice.wav` and `bed.wav` for `scorecheck.py`."""
    work = work.resolve()
    home = open_film(work, SEAT, "V158", COMMIT, ["src/beans"])
    spec = importlib.util.spec_from_file_location("v158_film", home / "src/beans/film.py")
    maker = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(maker)

    length = round(SECONDS * RATE)
    notes = music(maker, work)
    voice = fit(speak(work, maker.LINES, "bf_emma", 1.05), length)
    bed = notes * 0.3 / np.abs(notes).max() + things(maker, work, Foley(work))
    makeroom.CEILING = 0.66
    deliver(work, "V158", voice, bed)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
