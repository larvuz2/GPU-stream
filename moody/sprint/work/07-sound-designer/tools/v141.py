# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V141's sound: the maker's waltz and line, with recorded objects that tell what happens before anyone speaks.

    /opt/moody-tools/bin/python v141.py <empty work folder>

The maker's `score` is run with its band, stopped before it ducks and sums, and without its swooshes and electronic
samples. Each effect sits on a second of the maker's list. Water is the soundfont's shore swelled once, with a soft
cymbal where something hits it; wood on stone is a low woodblock; the goose is two short notes of a muted trumpet, no
goose being recorded here; and the chair that takes his weight creaks as a few low woodblock strokes drawing apart,
with the music turned down around it.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import numpy as np

import makeroom
from finalmix import RATE, deliver, fetch_at, fit, open_film
from shore import surf
from struck import strike
from v129 import trimmed

COMMIT = "dd53889b"
SECONDS = 29.5


def water(band, seconds: float, seed: int) -> np.ndarray:
    """One swell of the shore, up and away over `seconds`, peaking at 1."""
    sound = surf(band, seconds, seed)
    sound = sound * np.sin(np.pi * np.linspace(0, 1, len(sound)) ** 0.6)[:, None] ** 2
    return sound / np.abs(sound).max()


def things(band) -> np.ndarray:
    """The recordings, each on the second of what it is seen to be."""
    total = np.zeros((round(SECONDS * RATE), 2))
    place = band.place
    crash = band.hit("drum_splash_soft", 0.55, 0.9)
    place(total, crash, 0.02, -15)
    place(total, water(band, 1.0, 1411), 0.0, -12)
    wood = strike(band, "low woodblock", 0.55, 0.35)
    for at, gain in ((2.1, -9), (12.3, -13), (12.65, -15), (13.0, -14), (26.3, -16), (27.0, -15), (28.0, -18)):
        place(total, wood, at, gain)
    place(total, band.hit("drum_tom_lo_soft", 0.9, 0.4), 4.4, -9)
    step = band.hit("drum_tom_mid_soft", 1.2, 0.2)
    for at in (6.3, 7.9):
        place(total, step, at, -16)
    honks = band.Band(bpm=60, seed=1412, room=0.25, loose=0.2)
    honks.play("muted trumpet", [(0.0, 0.14, "A#3", 0.8), (0.2, 0.24, "G#3", 0.85)])
    honk = honks.render(0.8)
    honk = honk / np.abs(honk).max()
    place(total, honk, 9.3, -13)
    place(total, honk, 11.2, -15)
    flap = strike(band, "cabasa", 0.6, 0.1)
    for i in range(6):
        place(total, flap, 11.35 + 0.11 * i, -20 - i)
    place(total, strike(band, "claves", 1.2, 0.1), 10.8, -18)
    place(total, water(band, 2.4, 1413), 15.2, -8)
    place(total, crash, 15.9, -16)
    for i in range(3):
        place(total, flap, 17.55 + 0.22 * i, -18)
    for i in range(4):
        place(total, strike(band, "cabasa", 0.45, 0.14), 18.35 + 0.16 * i, -19)
    creak = strike(band, "low woodblock", 1.1, 0.06)
    for at, gain in ((19.6, -16), (19.63, -17), (19.67, -16), (19.72, -18), (19.79, -19), (19.9, -17), (19.94, -19), (20.0, -21)):
        place(total, creak, at, gain)
    place(total, strike(band, "claves", 0.7, 0.15), 21.2, -17)
    place(total, wood, 23.7, -18)
    return total


def main(work: Path) -> None:
    """Write `V141.mp4`, with `voice.wav` and `bed.wav` for `scorecheck.py`."""
    work = work.resolve()
    home = open_film(work, "05-film-maker", "V141", COMMIT, ["v141", "v25"])
    (work / "read_aloud.py").write_bytes(fetch_at("origin/claude/sprint-12-scout", "moody/sprint/work/12-scout/tools/read_aloud.py"))
    source = (home / "v141/make.py").read_text(encoding="utf-8")
    start, end = source.index("    knocks = [("), source.index('    (work / "script.txt")')
    source = source[:start] + source[end:]
    ducked = "    music *= duck[:, None]\n"
    assert ducked in source
    (home / "v141/score.py").write_text(source.replace(ducked, "    return music, voices\n"), encoding="utf-8")
    spec = importlib.util.spec_from_file_location("v141_make", home / "v141/score.py")
    make = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(make)
    music, voices = make.score(work / "track.wav", work, work / "moody/sprint/factory/tools", work / "read_aloud.py")
    band = importlib.import_module("band")

    count = round(SECONDS * RATE)
    voice = np.zeros((count, 2))
    for speech, at in voices:
        band.place(voice, speech, at)
    scale = 0.6 / np.abs(voice).max()
    music = fit(music, count) * scale
    clock = np.arange(count) / RATE
    # room for the creak, the first quiet sound of the film
    music *= 10 ** (np.interp(clock, (19.2, 19.55, 20.2, 20.6), (0.0, -10.0, -10.0, 0.0)) / 20)[:, None]
    makeroom.CEILING = 0.72
    deliver(work, "V141", trimmed(voice * scale), music + things(band) * 0.7)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
