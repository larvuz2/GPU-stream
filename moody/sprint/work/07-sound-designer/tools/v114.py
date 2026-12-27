# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V114's sound: the maker's score and voice, with a recorded crow and one electronic sample struck on a drum.

    /opt/moody-tools/bin/python v114.py <empty work folder>

The maker's `score` is run as they wrote it, so their notes and seconds stay. Its voice is the only thing it places
without a gain, so those calls are caught and kept apart from the music. The electronic blup of the taken worm is a
high bongo instead, and a crow caws as his arms spring up and as one lands in the frost, which their handoff asked
for. The music is then held under the voice by `makeroom.room` and `deliver` joins it to the passed picture.
"""

from __future__ import annotations

import importlib
import importlib.util
import sys
from pathlib import Path

import numpy as np
import soundfile

from finalmix import RATE, deliver, fetch_at, fit, open_film
from struck import strike

COMMIT = "a1c65bd3"
SECONDS = 29.6
CAWS = ((3.0, 1.0, -13.0), (4.6, 1.12, -14.0), (6.0, 0.92, -15.0))
"""Each caw's second, its pitch, and its gain in dB."""


def main(work: Path) -> None:
    """Write `V114.mp4`, with `voice.wav` and `bed.wav` for `scorecheck.py`."""
    work = work.resolve()
    home = open_film(work, "05-film-maker", "V114", COMMIT, ["v114", "v25"])
    (work / "read_aloud.py").write_bytes(fetch_at("origin/claude/sprint-12-scout", "moody/sprint/work/12-scout/tools/read_aloud.py"))
    band = importlib.import_module("band")
    spec = importlib.util.spec_from_file_location("v114_make", home / "v114/make.py")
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
    for at, pitch, gain in CAWS:
        band.place(bed, band.hit("misc_crow", pitch, 0.7), at, gain)
    # the maker's voice peaks at 0.75; both come down together, so that their balance stays
    deliver(work, "V114", voice * 0.8, bed * 0.8)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
