# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V147's sound: the maker's score and line, with a real hill, stone, ribbon, and grain.

    /opt/moody-tools/bin/python v147.py <empty work folder>

The maker's `score` is run as far as its effects, so their notes and seconds stay. Changed here: every note between
`QUIET` and the choice is left out but the one bell, since the stone staying put is the turn of the story; the
swooshes and snaps are replaced by CC0 recordings. The stone's hops and the two far falls stay small, the landing
on the crest is heavy, the ribbon is cloth, and the grain is the loud answer: a slab, a ground slam, and food being
chopped and chewed, over the maker's orchestra.
"""

from __future__ import annotations

import importlib
import importlib.util
import inspect
import sys
from pathlib import Path

import makeroom
import numpy as np
from finalmix import RATE, deliver, fetch_at, fit, open_film
from foley import Foley
from v149 import speak

SEAT = "05-film-maker"
COMMIT = "4bb4d5b5"
SECONDS = 30.0
QUIET = (16.45, 18.8)
GRAIN = 21.7


def score(maker, work: Path) -> np.ndarray:
    """The maker's music alone, without what would fill the quiet."""
    source = inspect.getsource(maker.score)
    source = source[: source.index("    hits = [")] + "    return music\n"
    play = "    for instrument, notes in parts.items():\n"
    empty = ("    parts = {i: [n for n in notes if i == 'tubular bells' or not QUIET[0] <= n[0] < QUIET[1]]\n"
             "             for i, notes in parts.items()}\n")
    assert play in source
    space = dict(maker.__dict__, QUIET=QUIET)
    exec(source.replace(play, empty + play), space)
    return space["score"](None, work, work / "moody/sprint/factory/tools", None)


def things(band, sounds: Foley) -> np.ndarray:
    """Every sound that is not a note, in film seconds."""
    total = np.zeros((round(SECONDS * RATE), 2))

    def place(name: str, at: float, gain: float, pitch: float = 1.0, seconds: float | None = None,
              low: float = 0.0) -> None:
        band.place(total, sounds(name, pitch, seconds, low=low), at, gain)

    stone = "impact-sounds/impactMining_000"
    soft = "impact-sounds/impactSoft_heavy_000"
    for k in range(1, 5):  # the stone hops away down the hill, smaller each time
        place(soft, k * 0.604, -13 - 3 * k, 0.75, low=1600 - 250 * k)
    place(soft, 3.1, -13, 0.9)  # the sack
    # the three pushes: a foot in the grass and the stone grinding a little further
    for first, last, step in ((3.85, 6.3, 0.62), (8.0, 10.0, 0.58), (11.8, 14.0, 0.54)):
        for i, at in enumerate(np.arange(first, last, step)):
            place(f"impact-sounds/footstep_grass_00{i % 5}", at, -19, 0.85)
            place(stone, at + 0.12, -23, 0.5, 0.3, low=900)
    for at, gain in ((6.5, -17), (10.2, -17)):  # off it goes
        place("opengameart/whoosh-1", at, gain, 0.8, 0.7)
    for at in (7.5, 11.2):  # and lands, far below
        place(soft, at, -21, 0.6, low=500)
    place("rpg-audio/cloth3", 12.45, -18, 0.9, 0.5)  # the slip
    place("opengameart/ground_slam-1", 14.8, -10, 1.0, 1.0, low=2500)
    place("impact-sounds/impactWood_heavy_000", 14.8, -16, 0.7)
    place("rpg-audio/cloth1", 15.32, -17, 1.2, 0.45)  # the ribbon
    place("rpg-audio/cloth2", 19.9, -19, 1.1, 0.5)  # the bow comes undone
    place("impact-sounds/impactWood_light_000", 21.1, -18, 1.3, 0.12)  # the flick
    place("rpg-audio/bookPlace1", 24.55, -20, 0.8, 0.25, low=2500)  # the loaf changes hands
    for k in range(5):  # teeth in a crust
        place(f"opengameart/eat-{1 + k % 5}", 26.8 + 0.62 * k, -27, 1.0, 0.3)
    return total


def grain(band, sounds: Foley) -> np.ndarray:
    """The stone reaching the grain, from `GRAIN` seconds on: laid over the finished balance, so nothing lowers it."""
    total = np.zeros((round(1.5 * RATE), 2))
    band.place(total, sounds("opengameart/ground_slam-1", 1.1, 1.3), 0.0, -5)
    band.place(total, sounds("impact-sounds/impactMining_000", 0.55), 0.0, -9)
    for i in range(14):  # grain cracking under it
        crack = sounds(f"opengameart/chop_food-{1 + i % 3}", 1.2 + 0.1 * (i % 3), 0.11)
        band.place(total, crack, 0.04 + 0.075 * i, -11 - 0.6 * i)
    return total


def main(work: Path) -> None:
    """Write `V147.mp4`, with `voice.wav` and `bed.wav` for `scorecheck.py`."""
    work = work.resolve()
    home = open_film(work, SEAT, "V147", COMMIT, ["v147", "v25"])
    (work / "read_aloud.py").write_bytes(
        fetch_at("origin/claude/sprint-12-scout", "moody/sprint/work/12-scout/tools/read_aloud.py"))
    spec = importlib.util.spec_from_file_location("v147_make", home / "v147/make.py")
    maker = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(maker)

    music = score(maker, work)
    band = importlib.import_module("band")
    count = round(SECONDS * RATE)
    voice = speak(work, maker)
    sounds = Foley(work)
    makeroom.BETWEEN = 5.5  # the story sits lower than the grain
    makeroom.TARGET = -12.6  # what the limiter takes from the grain and the line
    makeroom.OVER.append((GRAIN, grain(band, sounds)))
    deliver(work, "V147", voice, fit(music, count) + things(band, sounds))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
