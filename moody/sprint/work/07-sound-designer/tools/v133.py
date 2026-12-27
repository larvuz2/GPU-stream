# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V133's sound: the maker's score and lines, with recordings for the sea and everything on the beach.

    /opt/moody-tools/bin/python v133.py <empty work folder>

The maker's `speak` and `music` are run as they wrote them; their `things`, made from noise and partials, is left
out. Every sound keeps the maker's second. The sea is the soundfont's shore, gone while the water is out and back
with it. The drain's gurgle is a run of tabla bass strokes that come slower and lower; the pop is a bongo, the chain
a triangle, the boats a woodblock, the fish a conga, the bites a cabasa, the crab claves, and the steps a soft tom.
"""

from __future__ import annotations

import importlib.util
import os
import sys
from pathlib import Path

import numpy as np

import makeroom
from finalmix import RATE, deliver, fit, open_film
from shore import surf
from struck import strike
from v129 import trimmed

COMMIT = "16b1bfb5"
SECONDS = 30.0


def beach(band) -> np.ndarray:
    """The recordings, each on the second of the maker's sound it stands for."""
    count = round(SECONDS * RATE)
    clock = np.arange(count) / RATE
    near = np.interp(clock, [0, 4, 8, 12, 17, 21, SECONDS], [1, 1, 0.06, 0.06, 0.4, 0.9, 0.9])
    drain = np.clip(np.minimum((clock - 3.15) / 0.9, (7.4 - clock) / 0.9), 0, 1)
    wave = 0.35 + 0.65 * np.sin(np.pi * clock / 3.1) ** 4
    total = surf(band, SECONDS, 133) * (wave * near * 0.022 + drain * 0.022)[:, None]
    place = band.place
    clink = strike(band, "triangle", 1.9, 0.12)
    for at in (0.55, 1.15, 2.05, 2.4, 2.75):
        place(total, clink, at, -24)
    place(total, strike(band, "high bongo", 1.25, 0.25), 3.0, -9)
    # the gurgle that slows: each stroke later after the last, and lower
    at, gap, stroke = 3.3, 0.13, 0
    while at < 7.2:
        name = f"tabla_ghe{1 + stroke % 4}"
        place(total, band.hit(name, 1.5 - 0.17 * (at - 3.3), min(gap * 1.5, 0.45)), at, -17)
        at, gap, stroke = at + gap, gap * 1.11, stroke + 1
    for when in (5.6, 6.0):
        place(total, strike(band, "low woodblock", 0.6, 0.3), when, -15)
    slap = strike(band, "low conga", 1.3, 0.12)
    for when in (6.05, 7.25, 8.45, 9.65):
        place(total, slap, when, -19)
    place(total, band.hit("drum_bass_soft", 1.1, 0.4), 9.8, -10)
    bite = strike(band, "cabasa", 0.8, 0.08)
    for when in (12.3, 13.7, 15.1):
        for k in range(3):
            place(total, bite, when + 0.09 * k, -22)
    foot = strike(band, "claves", 2.0, 0.05)
    for on, off in ((13.0, 15.2), (16.4, 19.3)):
        for when in np.arange(on, off, 0.13):
            place(total, foot, when, -31)
    step = band.hit("drum_tom_lo_soft", 1.2, 0.2)
    for when in (11.0, 11.55, 12.1, 19.7, 20.15):
        place(total, step, when, -23)
    return total


def main(work: Path) -> None:
    """Write `V133.mp4`, with `voice.wav` and `bed.wav` for `scorecheck.py`."""
    work = work.resolve()
    home = open_film(work, "03-shader-artist", "V133", COMMIT, ["v133"])
    os.environ["SPRINT_CLONE"] = "/tmp/sprint"
    spec = importlib.util.spec_from_file_location("v133_make", home / "v133/make.py")
    make = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(make)

    count = round(SECONDS * RATE)
    line = make.speak(work)
    scale = 0.6 / np.abs(line).max()
    voice = fit(np.stack([line, line], axis=1) * scale, count)
    music = fit(make.music(work), count)
    # `make.music` has put the maker's copy of `band.py` on the path
    band = importlib.import_module("band")
    # the maker lays the score 0.55 under the voice; `room` in `deliver` does the ducking
    bed = music * 0.55 * scale + beach(band)
    makeroom.CEILING = 0.72
    deliver(work, "V133", trimmed(voice), bed, dips=((29.45, -5.0),))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
