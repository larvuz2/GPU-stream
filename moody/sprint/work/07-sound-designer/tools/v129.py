# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V129's sound: the maker's score and voice, with a hush before the knock.

    /opt/moody-tools/bin/python v129.py <empty work folder>

The maker's `score` is run as they wrote it, with their lines caught as they are placed and kept apart from the
music, so that `room` can hold the music under them. The knock comes from the man's own door, so everything before it
is turned down once "Then he went home." has been said, and comes back with the first knock. Their one electronic
sample is a bongo here.
"""

from __future__ import annotations

import importlib
import importlib.util
import sys
from pathlib import Path

import numpy as np
import soundfile
from scipy.ndimage import maximum_filter1d, minimum_filter1d, uniform_filter1d

from finalmix import RATE, deliver, fetch_at, fit, open_film
from struck import strike

COMMIT = "586bc9a3"
SECONDS = 28.8
KNOCK = 22.4
CEILING = 0.34


def trimmed(voice: np.ndarray) -> np.ndarray:
    """The lines with their highest peaks held to `CEILING`, so that the master's one gain can reach -14 LUFS."""
    peak = maximum_filter1d(np.abs(voice).max(1), RATE // 200)
    gain = np.minimum(1.0, CEILING / np.maximum(peak, 1e-9))
    return voice * uniform_filter1d(minimum_filter1d(gain, RATE // 100), RATE // 100)[:, None]


def main(work: Path) -> None:
    """Write `V129.mp4`, with `voice.wav` and `bed.wav` for `scorecheck.py`."""
    work = work.resolve()
    home = open_film(work, "05-film-maker", "V129", COMMIT, ["v129", "v25"])
    (work / "read_aloud.py").write_bytes(fetch_at("origin/claude/sprint-12-scout", "moody/sprint/work/12-scout/tools/read_aloud.py"))
    band = importlib.import_module("band")
    spec = importlib.util.spec_from_file_location("v129_make", home / "v129/make.py")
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
    clock = np.arange(count) / RATE
    hush = np.interp(clock, (21.3, 21.7, KNOCK - 0.03, KNOCK), (0.0, -20.0, -20.0, 0.0))
    bed *= 10 ** (hush / 20)[:, None]
    # the maker's voice peaks at 0.75; both come down together, so that their balance stays
    deliver(work, "V129", trimmed(voice * 0.8), bed * 0.8)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
