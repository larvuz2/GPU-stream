# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V121's sound: the maker's score and voice, with the baggage hall around them.

    /opt/moody-tools/bin/python v121.py <empty work folder>

The maker's `score` is run as they wrote it, with their lines caught as they are placed and kept apart from the music.
Added, as their handoff asked: a belt that rumbles until the lamps have gone out and stops at 15.2 s, a two-note
chime on a vibraphone when the plane is down, and a bongo where their one electronic sample was. The belt is a low
recorded tom struck unevenly and filtered to its lowest part.
"""

from __future__ import annotations

import importlib
import importlib.util
import sys
from pathlib import Path

import numpy as np
import soundfile
from scipy.signal import butter, sosfilt

from finalmix import RATE, deliver, fetch_at, fit, open_film
from struck import strike

COMMIT = "ae8c5293"
SECONDS = 27.6
STOP = 15.2


def belt(band, count: int) -> np.ndarray:
    """The rumble, from the case's landing to `STOP`, peaking at 1."""
    rolling = np.zeros((count, 2))
    roller = strike(band, "low tom", 0.45, 0.5)
    chance = np.random.default_rng(121)
    at = 1.0
    while at < STOP - 0.2:
        band.place(rolling, roller, at, chance.uniform(-7.0, 0.0))
        at += chance.uniform(0.09, 0.15)
    rolling = sosfilt(butter(4, 170, "lowpass", fs=RATE, output="sos"), rolling, axis=0)
    clock = np.arange(count) / RATE
    rolling *= np.interp(clock, (1.0, 1.8, STOP - 0.08, STOP), (0.0, 1.0, 1.0, 0.0))[:, None]
    return rolling / np.abs(rolling).max()


def main(work: Path) -> None:
    """Write `V121.mp4`, with `voice.wav` and `bed.wav` for `scorecheck.py`."""
    work = work.resolve()
    home = open_film(work, "05-film-maker", "V121", COMMIT, ["v121", "v25"])
    (work / "read_aloud.py").write_bytes(fetch_at("origin/claude/sprint-12-scout", "moody/sprint/work/12-scout/tools/read_aloud.py"))
    band = importlib.import_module("band")
    spec = importlib.util.spec_from_file_location("v121_make", home / "v121/make.py")
    make = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(make)

    count = round(SECONDS * RATE)
    voice = np.zeros((count, 2))
    hit, place = band.hit, band.place
    blup = strike(band, "high bongo", 1.3, 0.2)

    def recorded(name: str, pitch: float = 1.0, seconds: float | None = None) -> np.ndarray:
        """`band.hit`, with the electronic sample struck instead."""
        return blup if name == "elec_blup" else hit(name, pitch, seconds)

    def apart(total: np.ndarray, sound: np.ndarray, at: float, gain: float | None = None) -> None:
        """`band.place`, keeping the lines, which carry no gain, out of the music."""
        if gain is None:
            place(voice, sound, at)
        else:
            place(total, sound, at, gain)

    band.hit, band.place = recorded, apart
    try:
        make.score(work / "music.wav", work, work / "moody/sprint/factory/tools", work / "read_aloud.py")
    finally:
        band.hit, band.place = hit, place
    bed = fit(soundfile.read(work / "music.wav", always_2d=True)[0], count)
    band.place(bed, belt(band, count), 0.0, -17.0)
    band.place(bed, strike(band, "low woodblock", 0.55, 0.2), STOP, -18.0)
    chime = band.Band(bpm=60, seed=121, room=0.6, loose=0.0)
    chime.play("vibraphone", [(16.0, 0.6, "E5", 0.6), (16.5, 1.4, "C5", 0.55)])
    bed += fit(chime.render(SECONDS), count) * 0.5
    # the maker's voice peaks at 0.75; both come down together, so that their balance stays
    deliver(work, "V121", voice * 0.8, bed * 0.8)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
