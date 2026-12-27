# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V128's sound: the maker's score and voice, with a recorded sea and no electronic sample.

    /opt/moody-tools/bin/python v128.py <empty work folder> [commit]

The maker's `score` is run as they wrote it, with their lines caught as they are placed and kept apart from the
music. Its surf is filtered noise; here the soundfont's recorded shore goes where the noise was, so that their swell,
their level, and their duck still shape it. Their two electronic samples are a bell (the bottle at the heel) and a
bongo (the heap's rattle). Give the commit the picture passed at.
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
from v129 import trimmed

COMMIT = "9e0a5f9b"
SECONDS = 30.0


def main(work: Path, commit: str = COMMIT) -> None:
    """Write `V128.mp4`, with `voice.wav` and `bed.wav` for `scorecheck.py`."""
    work = work.resolve()
    home = open_film(work, "05-film-maker", "V128", commit, ["v128", "v25"])
    (work / "read_aloud.py").write_bytes(fetch_at("origin/claude/sprint-12-scout", "moody/sprint/work/12-scout/tools/read_aloud.py"))
    band = importlib.import_module("band")
    spec = importlib.util.spec_from_file_location("v128_make", home / "v128/make.py")
    make = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(make)

    count = round(SECONDS * RATE)
    band.INSTRUMENTS["seashore"] = 122
    shore = band.Band(bpm=60, seed=128, room=0.3)
    shore.play("seashore", [(0.0, 11.0, "C4", 0.5), (10.0, 11.0, "C4", 0.45), (20.0, 11.0, "C4", 0.5)])
    sea = fit(shore.render(SECONDS), count)

    voice = np.zeros((count, 2))
    hit, place = band.hit, band.place
    blup = strike(band, "high bongo", 1.3, 0.2)

    def recorded(name: str, pitch: float = 1.0, seconds: float | None = None) -> np.ndarray:
        """`band.hit`, with the electronic samples struck instead; a ping's bell keeps its pitch and length."""
        if name == "elec_blup":
            return blup
        if name == "elec_ping":
            return hit("perc_bell", pitch, seconds)
        return hit(name, pitch, seconds)

    def apart(total: np.ndarray, sound: np.ndarray, at: float, gain: float | None = None) -> None:
        """`band.place`, keeping the lines, which carry no gain, out of the music."""
        if gain is None:
            place(voice, sound, at)
        else:
            place(total, sound, at, gain)

    band.hit, band.place = recorded, apart
    # `lfilter` is only the maker's surf
    make.lfilter = lambda *args, **kwargs: sea.copy()
    try:
        make.score(work / "music.wav", work, work / "moody/sprint/factory/tools", work / "read_aloud.py")
    finally:
        band.hit, band.place = hit, place
    bed = fit(soundfile.read(work / "music.wav", always_2d=True)[0], count)
    # the voice's peaks are held so that the master can reach -14 LUFS; both come down together
    deliver(work, "V128", trimmed(voice * 0.8), bed * 0.8)


if __name__ == "__main__":
    main(Path(sys.argv[1]), *sys.argv[2:])
