# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V139's sound: the maker's waltz and lines, with a recorded sea, wind, canvas, rope, splash, and a cork for the boot.

    SPRINT_CLONE=/tmp/sprint /opt/moody-tools/bin/python v139.py <empty work folder>

The maker's `speak` and `music` are run as they stand; their wind, sea, crack, splash, and bubbles, made of noise and
sines, are replaced by CC0 recordings. While the camera goes down the mountain (`DEEP`) the music falls back and only
muffled water is left beside the line. The boot comes up with a cork's pop, for which the music steps aside; the pop
is laid over the finished balance so that nothing lowers it.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import makeroom
import numpy as np
from finalmix import RATE, deliver, fit, open_film
from foley import Foley

SEAT = "03-shader-artist"
COMMIT = "e196bbb9"
SECONDS = 30.0
DEEP = (18.4, 21.5)
BOOT = 27.5


def lay(total: np.ndarray, sound: np.ndarray, at: float, gain: float) -> None:
    """Add `sound` to `total` at `at` seconds, turned by `gain` dB."""
    start = round(at * RATE)
    part = sound[: len(total) - start]
    total[start : start + len(part)] += part * 10 ** (gain / 20)


def stretch(total: np.ndarray, sound: np.ndarray, start: float, stop: float, gain: float) -> None:
    """Carry a recording from `start` to `stop`, each take fading into the next."""
    fade = min(len(sound) // 3, RATE // 2)
    take = sound.copy()
    take[:fade] *= np.linspace(0, 1, fade)[:, None]
    take[-fade:] *= np.linspace(1, 0, fade)[:, None]
    piece = np.zeros((round((stop - start) * RATE), 2))
    for first in range(0, len(piece), len(take) - fade):
        part = take[: len(piece) - first]
        piece[first : first + len(part)] += part
    piece[-fade:] *= np.linspace(1, 0, fade)[:, None]
    lay(total, piece, start, gain)


def things(sounds: Foley) -> np.ndarray:
    """Every sound that is not a note or the pop."""
    total = np.zeros((round(SECONDS * RATE), 2))

    def place(name: str, at: float, gain: float, pitch: float = 1.0, seconds: float | None = None,
              low: float = 0.0) -> None:
        lay(total, sounds(name, pitch, seconds, low=low), at, gain)

    sea = sounds("opengameart/ocean_wave-1", low=4000)
    under = sounds("opengameart/water_flow-1", 0.6, low=600)
    # above the water, then below it with the boot, then above again, then down the mountain
    for start, stop in ((0.0, 7.2), (10.6, DEEP[0] + 0.4), (DEEP[1], SECONDS)):
        stretch(total, sea, start, stop, -23)
    stretch(total, sounds("opengameart/wind-1", low=2500), 0.0, 6.8, -23)
    for start, stop in ((7.0, 10.8), (DEEP[0], DEEP[1] + 0.2)):
        stretch(total, under, start, stop, -21)
    place("opengameart/whip-1", 0.4, -21, 0.6, low=3000)  # the sail cracks full
    place("rpg-audio/cloth3", 0.4, -13, 0.7, 0.9)
    for at in (0.9, 2.5, 4.4):
        place("rpg-audio/creak1", at, -22, 0.8, 1.2)  # the sail and mast strain
    for at in (6.05, 6.3):
        place("impact-sounds/footstep_wood_000", at, -12)  # he stamps
    place("opengameart/whoosh-1", 6.35, -19, 1.2, 0.5)
    place("opengameart/splash-1", 7.0, -13, 0.9, 1.3)
    place("opengameart/bubbles-1", 7.3, -20, 0.9, 2.0, low=3000)
    for k, at in enumerate((11.4, 11.9, 12.4, 12.9)):  # hauling the sail up
        place("rpg-audio/cloth2" if k % 2 else "rpg-audio/cloth4", at, -18, 0.9, 0.45)
    place("rpg-audio/creak2", 11.6, -20, 1.0, 1.4)
    place("opengameart/whoosh-1", 14.1, -17, 0.8, 0.6)  # the rope is thrown
    place("impact-sounds/impactSoft_medium_000", 15.25, -13)  # it catches
    place("impact-sounds/impactGlass_light_000", 15.27, -24, 0.7)
    place("rpg-audio/creak3", 16.3, -12, 0.8, 1.1)  # drawn taut
    place("opengameart/applause-1", 24.1, -31, 1.0, 3.0, low=3500)  # the captains, far off
    place("opengameart/splash-1", BOOT + 0.06, -24, 1.4, 0.6)
    return total


def main(work: Path) -> None:
    """Write `V139.mp4`, with `voice.wav` and `bed.wav` for `scorecheck.py`."""
    work = work.resolve()
    home = open_film(work, SEAT, "V139", COMMIT, ["v139"])
    spec = importlib.util.spec_from_file_location("v139_make", home / "v139/make.py")
    maker = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(maker)

    length = round(SECONDS * RATE)
    music = fit(maker.music(work), length)
    spoken = maker.speak(work)
    voice = fit(np.stack([spoken, spoken], axis=1) * 0.6 / np.abs(spoken).max(), length)
    clock = np.arange(length) / RATE
    fall = np.interp(clock, (DEEP[0] - 0.6, DEEP[0] + 0.4, DEEP[1] - 0.2, DEEP[1]), (0.0, -9.0, -9.0, 0.0))
    fall += np.interp(clock, (BOOT - 0.3, BOOT - 0.05, BOOT + 0.45, BOOT + 0.8), (0.0, -16.0, -16.0, 0.0))
    foley = Foley(work)
    bed = music * 0.4 * 10 ** (fall / 20)[:, None] + things(foley)
    pop = foley("opengameart/pop-1", 0.8, 0.4)
    makeroom.OVER.append((BOOT, pop * 0.4))
    makeroom.TARGET, makeroom.CEILING = -13.8, 0.74
    deliver(work, "V139", voice, bed)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
