# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V160's sound: the maker's voice and lullaby, with recorded paper, sea, clock, and breaths in place of noise.

    SPRINT_CLONE=/tmp/sprint /opt/moody-tools/bin/python v160.py <empty work folder>

The maker's `speak` and `music` are run as they stand. The wave is made of paper, so it rustles first, with the
music held back (`RUSTLE`), and the sea comes in under it only as it rises. For the hug (`HUG`) everything stops,
and one soft touch of cloth is all there is.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import numpy as np
from finalmix import RATE, deliver, fit, open_film
from foley import Foley
from v139 import lay, stretch

SEAT = "03-shader-artist"
COMMIT = "10b675d4"
SECONDS = 30.0
RUSTLE = (10.9, 12.8)
HUG = (19.45, 20.55)


def things(sounds: Foley) -> np.ndarray:
    """Every recorded sound that is not an instrument."""
    total = np.zeros((round(SECONDS * RATE), 2))

    def place(name: str, at: float, gain: float, pitch: float = 1.0, seconds: float | None = None,
              low: float = 0.0) -> None:
        lay(total, sounds(name, pitch, seconds, low=low), at, gain)

    for k in range(10):  # she runs with the cake
        place(f"impact-sounds/footstep_grass_00{k % 5}", 0.1 + 0.3 * k, -23, 1.25, 0.2, low=3500)
    for at in (3.55, 12.55, 19.0):  # a candle goes out
        place("opengameart/breath-1", at, -15, 1.7, 0.3, low=4000)
    for k in range(5):  # Grandma's alarm clock
        place("opengameart/clock_tick-1", 7.3 + 0.35 * k, -14, 1.0, 0.2)
    place("rpg-audio/cloth2", 8.9, -15, 1.0, 0.6, low=4000)  # she takes hold of the paper
    place("opengameart/paper-1", 10.3, -12, 0.9, 0.5, low=6000)  # a first tug
    for k in range(9):  # the rustle grows with the wave
        place(f"opengameart/paper-{1 + k % 5}", RUSTLE[0] + 0.45 * k, -17 + min(k, 6), 0.75, 0.6, low=6000)
    sea = sounds("opengameart/ocean_wave-2", 0.9, low=3500)
    swell = np.zeros_like(total)
    stretch(swell, sea, RUSTLE[1] - 0.6, 15.7, -9)
    clock = np.arange(len(total)) / RATE
    total += swell * np.interp(clock, (RUSTLE[1] - 0.6, 14.8, 15.55, 15.7), (0.05, 1, 1, 0))[:, None]
    place("impact-sounds/impactSoft_heavy_000", 15.6, -10, 0.7, 0.6, low=1500)  # the wave flops down
    place("opengameart/paper-3", 15.6, -10, 0.7, 0.8, low=5000)
    place("impact-sounds/footstep_snow_000", 17.25, -14, 1.0, 0.4, low=4000)  # one step, over the seam
    place("impact-sounds/impactWood_light_000", 17.9, -17, 0.9, 0.3, low=3000)  # the cake on the table
    for k in range(4):  # the two neighbors cross over
        place(f"impact-sounds/footstep_snow_00{k}", 22.65 + 0.4 * k, -22, 1.1, 0.25, low=3000)
    for k, at in enumerate((24.3, 24.8, 25.3)):  # the map opens flat again
        place(f"opengameart/paper-{2 + k}", at, -16, 0.8, 0.7, low=5000)
    total *= np.interp(clock, (HUG[0] - 0.1, HUG[0], HUG[1] - 0.05, HUG[1]), (1, 0, 0, 1))[:, None]
    place("rpg-audio/cloth1", 19.55, -19, 0.8, 0.5, low=2500)  # the hug
    return total


def main(work: Path) -> None:
    """Write `V160.mp4`, with `voice.wav` and `bed.wav` for `scorecheck.py`."""
    work = work.resolve()
    home = open_film(work, SEAT, "V160", COMMIT, ["v160"])
    spec = importlib.util.spec_from_file_location("v160_film", home / "v160/make.py")
    maker = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(maker)

    length = round(SECONDS * RATE)
    said = maker.speak(work)[:length]
    voice = fit(np.stack([said, said], axis=1) * 0.6 / np.abs(said).max(), length)
    notes = fit(maker.music(work), length)
    notes *= 0.45 / np.abs(notes).max()
    clock = np.arange(length) / RATE
    held = np.interp(clock, (RUSTLE[0] - 0.3, RUSTLE[0], RUSTLE[1] - 0.4, RUSTLE[1] + 0.6), (1, 0.3, 0.3, 1))
    held *= np.interp(clock, (HUG[0] - 0.3, HUG[0], HUG[1] - 0.05, HUG[1] + 0.2), (1, 0, 0, 1))
    deliver(work, "V160", voice, notes * held[:, None] + things(Foley(work)), ((29.2, -7.0),))  # a music box note on the address


if __name__ == "__main__":
    main(Path(sys.argv[1]))
