# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V157's sound: the maker's score and line, a sigh of the strings at each gift, and recorded wind, cloth, and wings.

    /opt/moody-tools/bin/python v157.py <empty work folder>

The maker's `score` is run as far as its effects, so their electronic swooshes and snaps are never made, and their
climbing strings before the catch are left out. The film has no words until the invitation, so the sound tells it:
the high strings sigh as each balloon is given away, everything stops before he jumps (`HUSH`), and the catch is the
next thing heard. CC0 recordings stand where something is seen.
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
COMMIT = "35ffc372"
SECONDS = 29.0
HUSH = (20.95, 21.93)
"""From where the music and wind die away to the hand on her shoe."""

GIFTS = (7.45, 11.05, 14.45)
SIGHS = (("B5", "A5"), ("A5", "G5"), ("G5", "F#5"))
"""A falling pair for each gift, each one a step lower than the last."""


def score(maker, work: Path) -> np.ndarray:
    """The maker's music with the sighs, without their effects and their run up to the catch."""
    source = inspect.getsource(maker.score)
    run_up = '    run("strings", 21.1, 0.17, "D4 E4 F#4 G4 A4", 0.42)\n'
    loop = "    for instrument, notes in parts.items():\n"
    assert run_up in source and loop in source
    sighs = "".join(f'    note("slow strings", {at}, 0.55, ["{high}", "D5"], 0.5)\n'
                    f'    note("slow strings", {at + 0.55}, 0.8, ["{low}", "B4"], 0.34)\n'
                    for at, (high, low) in zip(GIFTS, SIGHS))
    source = source.replace(run_up, "").replace(loop, sighs + loop)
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


def hushed(sound: np.ndarray) -> np.ndarray:
    """`sound` faded out before the jump and back with the catch."""
    clock = np.arange(len(sound)) / RATE
    times = (HUSH[0], HUSH[0] + 0.3, HUSH[1], HUSH[1] + 0.02)
    return sound * np.interp(clock, times, (1.0, 0.0, 0.0, 1.0))[:, None]


def things(band, sounds: Foley) -> tuple[np.ndarray, np.ndarray]:
    """The wind, which the hush takes too, and every other sound that is not a note, both in film seconds."""
    air, total = (np.zeros((round(SECONDS * RATE), 2)) for _ in range(2))

    def place(name: str, at: float, gain: float, pitch: float = 1.0, seconds: float | None = None,
              low: float = 0.0, start: float = 0.0, into: np.ndarray = total) -> None:
        band.place(into, sounds(name, pitch, seconds, start, low), at, gain)

    # high up there is wind, and it thins with every floor
    for at, seconds, gain in ((0.0, 4.4, -18), (4.9, 1.0, -30), (5.9, 2.6, -21), (8.6, 2.6, -23), (12.3, 2.6, -26),
                              (19.9, 1.6, -25)):
        place("opengameart/wind-1", at, gain, 1.0, seconds, low=1800, into=air)
    for at in (0.5, 1.9):  # the stork passes under him
        place("opengameart/wing_flap-1", at, -18, 1.0, 0.7)
    for at, land in zip(GIFTS, (8.45, 12.15, 15.55)):
        place("rpg-audio/cloth1", at, -20, 1.3, 0.35)  # the string changes hands
        place("rpg-audio/cloth3", at + 0.5, -23, 0.7, 0.6, low=3000)  # down a floor
        place("impact-sounds/impactSoft_medium_000", land, -22, 0.8, 0.25)
    place("impact-sounds/impactSoft_heavy_000", 19.1, -14, 0.9)  # on the ground
    place("impact-sounds/footstep_concrete_000", 19.12, -18, 0.8)
    place("opengameart/dishes-1", 19.95, -25, 1.2, 0.35)  # her cup leaves the table
    place("rpg-audio/cloth2", 20.0, -18, 0.9, 0.6)  # and she rises
    place("rpg-audio/cloth4", 21.5, -19, 1.2, 0.3)  # he jumps
    place("impact-sounds/impactSoft_medium_001", 21.95, -9, 1.3, 0.2)  # his hand on her shoe
    place("rpg-audio/cloth1", 21.96, -15, 1.5, 0.25)
    place("opengameart/wing_flap-1", 26.45, -20, 1.0, 0.8)  # the stork is back
    place("impact-sounds/impactWood_light_000", 27.35, -20, 1.7, 0.08)  # the pretzel
    return air, total


def main(work: Path) -> None:
    """Write `V157.mp4`, with `voice.wav` and `bed.wav` for `scorecheck.py`."""
    work = work.resolve()
    home = open_film(work, SEAT, "V157", COMMIT, ["v157", "v25"])
    (work / "read_aloud.py").write_bytes(
        fetch_at("origin/claude/sprint-12-scout", "moody/sprint/work/12-scout/tools/read_aloud.py"))
    spec = importlib.util.spec_from_file_location("v157_make", home / "v157/make.py")
    maker = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(maker)

    music = score(maker, work)
    band = importlib.import_module("band")
    voice = speak(work, maker)
    air, objects = things(band, Foley(work))
    bed = hushed(fit(music, round(SECONDS * RATE)) * 0.8 + air) + objects
    makeroom.TARGET, makeroom.CEILING = -13.6, 0.74
    deliver(work, "V157", voice, bed)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
