# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V126's sound: the maker's voice and score, with recorded strikes for every synthesized sound of the draft.

    /opt/moody-tools/bin/python v126.py <empty work folder>

The maker's `speak` and `music` are run as they wrote them; their `things`, made from noise and sine waves, is left
out with its hiss. Her steps are a low woodblock on the maker's own times, her stumble a low tom, each lid a muted
triangle, the door opening the recorded door of Sonic Pi and shutting a tom, and the switch a rim click. The voice
and the score keep the maker's balance.
"""

from __future__ import annotations

import importlib
import importlib.util
import os
import sys
from pathlib import Path

import numpy as np

import makeroom
from finalmix import RATE, deliver, fit, open_film
from struck import strike
from v129 import trimmed

COMMIT = "7e8ae751"
SECONDS = 29.2
WALKS = ((0.3, 5.2), (6.35, 6.95), (8.1, 12.4), (13.3, 14.0))
# each lid's second and how loud the maker made it
LIDS = ((2.0, 0.7), (3.75, 0.6), (4.65, 1.0), (6.3, 1.3), (18.0, 0.8), (20.3, 0.7), (21.2, 0.6), (21.8, 0.5), (22.3, 0.5), (24.7, 0.4))


def things(band) -> np.ndarray:
    """Her steps, her stumble, the lids, the door, and the switch, each a recording."""
    total = np.zeros((round(SECONDS * RATE), 2))
    step = strike(band, "low woodblock", 0.6, 0.08)
    for start, end in WALKS:
        for index, at in enumerate(np.arange(start, end, np.pi / 6.4)):
            band.place(total, step, at, -24 - 2 * (index % 2))
    band.place(total, band.hit("drum_tom_lo_soft", 0.8, 0.5), 6.0, -16)
    lid = strike(band, "triangle", 0.8, 0.25)
    for at, loud in LIDS:
        band.place(total, lid, at, -24 + 20 * np.log10(loud))
    band.place(total, band.hit("perc_door", 0.8, 0.7), 13.05, -18)
    band.place(total, band.hit("drum_tom_mid_soft", 0.7, 0.3), 14.33, -18)
    switch = strike(band, "rim", 1.4, 0.08)
    for at in (14.5, 16.35):
        band.place(total, switch, at, -20)
    return total


def main(work: Path) -> None:
    """Write `V126.mp4`, with `voice.wav` and `bed.wav` for `scorecheck.py`."""
    work = work.resolve()
    home = open_film(work, "03-shader-artist", "V126", COMMIT, ["v126"])
    band = importlib.import_module("band")
    os.environ["SPRINT_CLONE"] = "/tmp/sprint"
    spec = importlib.util.spec_from_file_location("v126_make", home / "v126/make.py")
    make = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(make)

    count = round(SECONDS * RATE)
    line = make.speak(work)
    scale = 0.6 / np.abs(line).max()
    voice = fit(np.stack([line, line], axis=1) * scale, count)
    # the maker lays the score 0.55 under the voice; `room` in `deliver` does the ducking
    bed = fit(make.music(work), count) * 0.55 * scale + things(band)
    # the maker's level is met only with a little more gain ahead of the limiter
    makeroom.TARGET = -13.3
    deliver(work, "V126", trimmed(voice), bed)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
