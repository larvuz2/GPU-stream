# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V154's sound: the maker's pit band and lines, with a recorded tear, sea, wood, and comb teeth.

    /opt/moody-tools/bin/python v154.py <empty work folder>

The maker's `speak` and `music` are run as they stand; their tear, surf, and knocks, made of noise and sines, are
replaced by CC0 recordings. The band stops dead at the tear and comes back when the two combs make the new sea
(`STOPPED`), and it holds its breath around the toe on the boards (`BARE`), which is the punch line and is laid over
the finished balance so that no line lowers it. The comb teeth are a zipper played fast: a dry rasp.
"""

from __future__ import annotations

import importlib
import importlib.util
import os
import sys
from pathlib import Path

import makeroom
import numpy as np
from finalmix import RATE, deliver, fit, open_film
from foley import Foley

SEAT = "03-shader-artist"
COMMIT = "26422e26"
SECONDS = 28.0
STOPPED = (0.76, 9.5)
BARE = (21.95, 22.85)
TOE = 22.3
# the end of "apart" and of "moody dot tools" are soft, and the sea and music box would stand too close to them
SOFT = ((16.0, -5.0), (27.0, -2.0))


def silence(music: np.ndarray) -> np.ndarray:
    """The band's music, stopped dead at the tear and held back around the toe."""
    clock = np.arange(len(music)) / RATE
    times = (STOPPED[0], STOPPED[0] + 0.03, STOPPED[1], STOPPED[1] + 0.02,
             BARE[0], BARE[0] + 0.15, BARE[1], BARE[1] + 0.1)
    gains = (1.0, 0.0, 0.0, 1.0, 1.0, 0.0, 0.0, 1.0)
    return music * np.interp(clock, times, gains)[:, None]


def things(band, sounds: Foley) -> np.ndarray:
    """Every sound that is not a note or the toe."""
    total = np.zeros((round(SECONDS * RATE), 2))

    def place(name: str, at: float, gain: float, pitch: float = 1.0, seconds: float | None = None,
              low: float = 0.0) -> None:
        band.place(total, sounds(name, pitch, seconds, low=low), at, gain)

    for at in (0.05, 0.3, 0.55):  # the crank of the cloth sea
        place("rpg-audio/creak1", at, -22, 1.6, 0.2)
    place("opengameart/zipper-1", 0.75, -7, 1.35, 0.7)  # the tear
    place("opengameart/paper-2", 0.78, -9, 0.75)
    place("rpg-audio/cloth1", 1.5, -13, 0.7)  # the cloth falls
    place("impact-sounds/impactWood_medium_000", 2.55, -18, 0.6, low=1200)
    place("rpg-audio/cloth4", 2.3, -20, 1.3)  # the comb leaves his hair
    place("rpg-audio/metalClick", 3.55, -15, 0.9, 0.2)  # the lamp
    place("rpg-audio/creak2", 5.35, -19, 1.1, 0.55)  # the boards, as they turn to the director
    place("rpg-audio/cloth2", 6.5, -20, 1.1)  # the second comb changes hands
    place("impact-sounds/impactWood_light_000", 7.9, -20, 1.4, 0.12)
    place("opengameart/zipper-1", 8.75, -17, 2.6, 0.55)  # comb over comb
    place("opengameart/zipper-1", 14.2, -22, 2.0, 0.4)
    for at, wave, gain in ((10.6, 4, -20), (13.4, 3, -19), (15.6, 2, -23), (17.3, 4, -22)):
        place(f"opengameart/ocean_wave-{wave}", at, gain, 0.9, 2.8, low=3000)
    place("rpg-audio/metalClick", 20.8, -16, 0.8, 0.2)  # lights up
    for at in (23.6, 24.3, 25.0):  # one hair, combed
        place("opengameart/zipper-1", at, -28, 3.2, 0.18)
    place("impact-sounds/impactWood_medium_000", 26.68, -12, 0.85)  # the hat lady's shoe
    return total


def main(work: Path) -> None:
    """Write `V154.mp4`, with `voice.wav` and `bed.wav` for `scorecheck.py`."""
    work = work.resolve()
    home = open_film(work, SEAT, "V154", COMMIT, ["v154"])
    os.environ["SPRINT_CLONE"] = "/tmp/sprint"  # read by the maker's module as it loads
    spec = importlib.util.spec_from_file_location("v154_make", home / "v154/make.py")
    maker = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(maker)

    band = importlib.import_module("band")
    count = round(SECONDS * RATE)
    spoken = maker.speak(work)
    voice = fit(np.stack([spoken, spoken], axis=1), count) * 0.6 / np.abs(spoken).max()
    music = silence(fit(maker.music(work), count))
    sounds = Foley(work)
    makeroom.OVER.append((TOE, sounds("impact-sounds/impactWood_medium_000", 1.1, 0.35) * 0.45))
    deliver(work, "V154", voice, music + things(band, sounds), SOFT)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
