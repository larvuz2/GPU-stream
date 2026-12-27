# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V137's sound: the maker's waltz and lines, with recorded water, china, pot, and coin.

    /opt/moody-tools/bin/python v137.py <empty work folder>

The maker's `speak` and `music` are run as they stand; their `things`, made of noise and partials, is replaced by CC0
recordings at the same seconds. The jug pours from 4 to 10 s, and again, softly, while the water rises in the cut.
The music fades out before the coin reaches his hand, the recorded coin is laid over the balance so that neither the
line beside it nor the ducking can hide it, and the music box comes back for the last two notes.
"""

from __future__ import annotations

import importlib.util
import os
import sys
from pathlib import Path

import numpy as np

import makeroom
from finalmix import RATE, deliver, fit, open_film
from foley import Foley

SEAT = "03-shader-artist"
COMMIT = "9c924c97"
SECONDS = 29.0
COIN = 27.78
"""When the coin is in his hand, as the maker's chime has it."""


def things(water: Foley) -> np.ndarray:
    """The water, the china, and the pot."""
    total = np.zeros((round(SECONDS * RATE), 2))

    def place(sound: np.ndarray, at: float, gain: float) -> None:
        start = round(at * RATE)
        sound = sound[: len(total) - start]
        total[start : start + len(sound)] += sound * 10 ** (gain / 20)

    def stream(on: float, off: float, gain: float, name: str = "opengameart/water_flow-2", pitch: float = 1.0) -> None:
        sound = water(name, pitch, off - on, start=0.3)
        clock = np.arange(len(sound)) / RATE
        sound *= np.clip(np.minimum(clock / 0.15, (clock[-1] - clock) / 0.3), 0, 1)[:, None]
        place(sound, on, gain)

    stream(4.0, 10.1, -12)
    place(water("opengameart/splash-4"), 4.0, -12)
    stream(13.1, 14.4, -19, pitch=0.9)
    # the baster draws the water up, then squirts it into the flowerpot
    for at, name in ((17.7, "opengameart/bubbles-1"), (18.5, "opengameart/bubbles-2"), (19.3, "opengameart/bubbles-3")):
        place(water(name, 0.8, 0.8), at, -14)
    stream(20.6, 21.5, -15, "opengameart/water_flow-3", 1.3)
    stream(23.45, 23.95, -13, pitch=1.2)
    stream(25.05, 25.6, -13, pitch=0.8)
    clink = water("freesound/porcelain-1")
    for at in (1.5, 3.4, 10.8, 22.4, 24.0, 25.4):
        place(clink, at, -13)
    place(water("rpg-audio/metalPot1", 0.7), 26.35, -9)
    return total


def main(work: Path) -> None:
    """Write `V137.mp4`, with `voice.wav` and `bed.wav` for `scorecheck.py`."""
    work = work.resolve()
    home = open_film(work, SEAT, "V137", COMMIT, ["v137"])
    os.environ["SPRINT_CLONE"] = "/tmp/sprint"
    spec = importlib.util.spec_from_file_location("v137_make", home / "v137/make.py")
    maker = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(maker)

    count = round(SECONDS * RATE)
    voice = maker.speak(work)[:count]
    voice = np.repeat(voice[:, None] * 0.6 / np.abs(voice).max(), 2, axis=1)
    music = fit(maker.music(work), count)
    clock = np.arange(count) / RATE
    music *= np.interp(clock, (26.6, 27.1, 28.15, 28.2), (1.0, 0.0, 0.0, 1.0))[:, None]
    sounds = Foley(work)
    coin = sounds("rpg-audio/handleCoins2", 1.0, 0.3)
    makeroom.OVER.append((COIN, 0.4 * coin))
    deliver(work, "V137", voice, fit(0.55 * music + things(sounds), count))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
