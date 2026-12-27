# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V144's sound: the maker's score and line, with recorded wind, chisel, stone, thread, and a bird.

    /opt/moody-tools/bin/python v144.py <empty work folder>

The maker's `score` is run as far as its effects, so their notes and seconds stay and their electronic swooshes and
snaps are never made. CC0 recordings take their place, each on the second of what is seen. The bell that says the
button holds is the turn: only a low wind is laid under it.
"""

from __future__ import annotations

import importlib
import importlib.util
import inspect
import subprocess
import sys
from pathlib import Path

import makeroom
import numpy as np
from finalmix import RATE, deliver, fetch_at, fit, open_film
from foley import Foley

SEAT = "05-film-maker"
COMMIT = "c1757358"
SECONDS = 29.0
STORY = 5.0
"""How far the wordless story is raised, in dB, so that it is not faint beside the line that ends the film."""


def score(maker, work: Path) -> np.ndarray:
    """The maker's music alone."""
    source = inspect.getsource(maker.score)
    source = source[: source.index("    hits = [")] + "    return music\n"
    space = dict(maker.__dict__)
    exec(source, space)
    return space["score"](None, work, work / "moody/sprint/factory/tools", None)


def speak(work: Path, maker) -> np.ndarray:
    """The maker's line at its second, read as their `score` reads it, peaking at 0.6."""
    (work / "script.txt").write_text(maker.WORDS + "\n", encoding="utf-8")
    subprocess.run([sys.executable, work / "read_aloud.py", "script.txt", "--out", "voice", "--speed", "1.05"],
                   cwd=work, check=True, stdout=subprocess.DEVNULL)
    band = importlib.import_module("band")
    spoken = band.read(work / "voice.wav")
    total = np.zeros((round(SECONDS * RATE), 2))
    band.place(total, spoken * 0.6 / np.abs(spoken).max(), maker.SPOKEN_AT)
    return total


def things(band, sounds: Foley) -> np.ndarray:
    """Every sound that is not a note, in film seconds."""
    total = np.zeros((round(SECONDS * RATE), 2))

    def place(name: str, at: float, gain: float, pitch: float = 1.0, seconds: float | None = None,
              low: float = 0.0) -> None:
        band.place(total, sounds(name, pitch, seconds, low=low), at, gain)

    stone = "impact-sounds/impactMining_000"
    soft = "impact-sounds/impactSoft_heavy_000"
    # each gust takes the coat: the first, the warning, the three blind blows, and the one the button withstands
    for at, seconds, gain, wind in ((0.0, 1.2, -13, 1), (2.35, 1.0, -19, 2), (6.6, 1.3, -15, 1), (12.1, 1.3, -15, 3),
                                    (15.0, 0.9, -17, 2), (19.4, 1.6, -19, 1), (24.6, 3.6, -26, 3)):
        place(f"opengameart/wind-{wind}", at, gain, 1.0, seconds, low=2500)
        if gain > -18:
            place("rpg-audio/cloth1", at + 0.15, gain - 4, 0.9, 0.5)
    place("opengameart/ground_slam-1", 0.7, -12, 1.2, 0.9, low=3000)  # the arm lands
    for start, stop in ((3.65, 4.6), (10.0, 10.5), (21.05, 22.1)):  # the chisel
        for k in range(int((stop - start) / 0.14)):
            place(stone, start + 0.14 * k, -21 - k % 3, 1.6 + 0.15 * ((k * 7) % 5), 0.1)
    for at, gain in ((7.5, -13), (13.05, -14), (15.7, -15)):  # each blind blow cracks
        place(stone, at, gain, 1.2, 0.2)
        place("impact-sounds/impactWood_medium_000", at, gain - 4, 1.3, 0.12)
    for at, gain in ((7.95, -15), (13.55, -17)):  # and a piece lands
        place(soft, at, gain, 1.0)
        place(stone, at, gain - 6, 0.7, 0.2, low=2000)
    place("rpg-audio/cloth2", 17.05, -20, 1.4, 0.3)  # the thread
    place("rpg-audio/cloth4", 17.55, -20, 1.5, 0.3)
    place("rpg-audio/cloth2", 18.1, -20, 1.6, 0.3)
    place("opengameart/ground_slam-2", 22.2, -13, 1.0, 1.0, low=2000)  # the giant
    place(soft, 26.55, -21, 0.8)  # he sits
    place("opengameart/wing_flap-1", 26.55, -21, 1.0, 0.5)  # the pigeon comes down
    return total


def main(work: Path) -> None:
    """Write `V144.mp4`, with `voice.wav` and `bed.wav` for `scorecheck.py`."""
    work = work.resolve()
    home = open_film(work, SEAT, "V144", COMMIT, ["v144", "v25"])
    (work / "read_aloud.py").write_bytes(
        fetch_at("origin/claude/sprint-12-scout", "moody/sprint/work/12-scout/tools/read_aloud.py"))
    spec = importlib.util.spec_from_file_location("v144_make", home / "v144/make.py")
    maker = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(maker)

    music = score(maker, work)
    band = importlib.import_module("band")
    voice = speak(work, maker)
    bed = fit(music, round(SECONDS * RATE)) * 0.8 + things(band, Foley(work))
    clock = np.arange(len(bed)) / RATE
    bed *= 10 ** (np.interp(clock, (maker.SPOKEN_AT - 0.6, maker.SPOKEN_AT - 0.2), (STORY, 0.0)) / 20)[:, None]
    makeroom.TARGET, makeroom.CEILING = -13.0, 0.72
    deliver(work, "V144", voice, bed)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
