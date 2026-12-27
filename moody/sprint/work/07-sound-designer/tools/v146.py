# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V146's sound: the maker's voice and band, with a recorded snore, boots that get nowhere, and a real thump.

    SPRINT_CLONE=/tmp/sprint /opt/moody-tools/bin/python v146.py <empty work folder>

The maker's `speak` and `music` are run as they stand; everything `things` made from noise is a recording here. The
boots of the porter who is stuck scrape on his side of the picture (`BOOTS`, in the shader's story seconds, as the
maker's own are), come forward between the words, and change sides with the weight. Nose to nose (`NOSE`) there is
only the snore. Needs what
`v160.py` needs, and `band.py`'s instruments.
"""

from __future__ import annotations

import importlib.util
import os
import sys
from pathlib import Path

import makeroom
import numpy as np
from finalmix import RATE, deliver, fit, open_film
from foley import Foley
from scipy.ndimage import maximum_filter1d, uniform_filter1d
from v139 import lay

SEAT = "03-shader-artist"
COMMIT = "29709a84"
SECONDS = 30.0
NOSE = (16.1, 17.75)
ADDRESS = 28.72
# when a porter's boots spin, and where he is: Red on the left, Blue on the right
# the breaths in turn, each a recording and where its snore starts; snore-1 is all thump, which no phone plays
SNORES = (("freesound/snore-2", 1.5), ("freesound/snore-2", 0.0), ("freesound/snore-3", 0.75))
BOOTS = ((4.3, 11.0, -1), (11.6, 14.0, 1), (14.7, 15.8, -1), (16.1, 17.0, 1))
THUDS = (10.9, 14.0, 15.9)
# `room` holds every effect under the voice, pauses of a breath too, so the boots are laid over it once more there
BETWEEN_WORDS = -10.0


def things(sounds: Foley, at_film) -> tuple[np.ndarray, np.ndarray]:
    """`(every recorded sound, the boots alone)`."""
    total = np.zeros((round(SECONDS * RATE), 2))
    boots = np.zeros_like(total)

    def place(name: str, at: float, gain: float, pitch: float = 1.0, seconds: float | None = None,
              low: float = 0.0, side: float = 0.0, start: float = 0.0, track: np.ndarray = total) -> None:
        sound = sounds(name, pitch, seconds, start, low) * np.array([1 - 0.7 * max(side, 0), 1 - 0.7 * max(-side, 0)])
        lay(track, sound, at, gain)

    for k in range(1, 11):  # one snore to each breath of the shader's, and the bubble's pop
        breath = (k - 0.35) / 0.42
        if breath < 22.2 and not 19.5 < breath < 21.6:
            if not NOSE[0] - 0.6 < at_film(breath) < NOSE[1]:
                name, start = SNORES[k % 3]
                place(name, at_film(breath), -23, 0.8, 1.5, low=3000, start=start)
            pop = at_film(breath + 0.86 / 0.42)
            if pop < 19 and not NOSE[0] < pop < NOSE[1]:
                place("opengameart/pop-2", pop, -25, 0.9, 0.2)
    name, start = SNORES[0]  # nose to nose, one breath fills the pause
    place(name, NOSE[0], -9, 0.85, NOSE[1] - NOSE[0], low=3000, start=start)
    for number, (on, off, side) in enumerate(BOOTS):
        for k, story in enumerate(np.arange(on + 0.08, off - 0.05, 1 / 6)):
            at = at_film(story)
            if NOSE[0] <= at < NOSE[1]:
                continue
            place(f"impact-sounds/footstep_concrete_00{(k + number) % 4}", at, -9 - 2 * (k % 2), 0.85, 0.12,
                  low=3500, side=side, track=boots)
            place(f"impact-sounds/footstep_grass_00{k % 5}", at + 0.02, -15, 0.8, 0.14, low=5000, side=side, track=boots)
    for story in THUDS:  # the weight goes over
        place("impact-sounds/impactSoft_heavy_001", at_film(story), -11, 0.75, 0.5, low=2000)
        place("rpg-audio/creak2", at_film(story), -22, 0.9, 0.5, low=3000)  # the plank
    for name, gain, pitch in (("impactSoft_heavy_000", -6, 0.6), ("impactPlank_medium_000", -13, 0.7)):
        place(f"impact-sounds/{name}", at_film(21.2), gain, pitch, 0.9, low=2500)  # the hippo lands
    for story in (22.35, 23.25, 23.75, 24.15):  # the fingers slide in turns
        place("rpg-audio/cloth4", at_film(story), -23, 1.3, 0.3, low=3500)
    return total + boots, boots


def between(voice: np.ndarray) -> np.ndarray:
    """1 where nobody speaks and 0 where somebody does, one value a sample, turning over 60 ms."""
    said = maximum_filter1d((maximum_filter1d(np.abs(voice).max(1), RATE // 50) > 0.02).astype(float), RATE // 10)
    return (1 - uniform_filter1d(said, round(0.06 * RATE)))[:, None]


def main(work: Path) -> None:
    """Write `V146.mp4`, with `voice.wav` and `bed.wav` for `scorecheck.py`."""
    work = work.resolve()
    os.environ.setdefault("SPRINT_CLONE", "/tmp/sprint")
    home = open_film(work, SEAT, "V146", COMMIT, ["v146"])
    spec = importlib.util.spec_from_file_location("v146_film", home / "v146/make.py")
    maker = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(maker)

    length = round(SECONDS * RATE)
    # the address starts a little early, so that the closing fade does not take its last sound
    maker.LINES = (*maker.LINES[:-1], (ADDRESS, *maker.LINES[-1][1:]))
    said = maker.speak(work)[:length]
    voice = fit(np.stack([said, said], axis=1) * 0.6 / np.abs(said).max(), length)
    sys.path.insert(0, str(work))
    notes = fit(maker.music(work), length)
    notes *= 0.4 / np.abs(notes).max()
    clock = np.arange(length) / RATE
    notes *= np.interp(clock, (NOSE[0] - 0.15, NOSE[0], NOSE[1] - 0.1, NOSE[1]), (1, 0, 0, 1))[:, None]
    effects, boots = things(Foley(work), maker.at_film)
    makeroom.OVER.append((0.0, boots * between(voice) * 10 ** (BETWEEN_WORDS / 20)))
    deliver(work, "V146", voice, notes + effects)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
