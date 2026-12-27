# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V110's sound: the maker's score and lines, with a recorded shore for the sea of noise.

    /opt/moody-tools/bin/python v110.py <empty work folder>

The maker's `score` is run as they wrote it, with their lines caught as they are placed and kept apart from the
music, so that `room` can hold the music under them. The sea keeps their swell and their silences, so it is gone
while the room is quiet and only the few celesta notes remain. The two electronic samples are a bongo, for the
noises swelling, and a triangle, when the address comes on.
"""

from __future__ import annotations

import importlib
import importlib.util
import sys
from pathlib import Path

import numpy as np
import soundfile

from finalmix import RATE, deliver, fetch_at, fit, open_film
from shore import surf
from struck import strike
from v129 import trimmed

COMMIT = "9482a5fa"
SECONDS = 28.0
NOISE_SEA = "music += low / np.abs(low).max() * (swell * there * 0.22)[:, None]"
RECORDED_SEA = "music += surf * np.sqrt(np.mean((low / np.abs(low).max() * 0.22) ** 2)) * (swell * there)[:, None]"


def main(work: Path) -> None:
    """Write `V110.mp4`, with `voice.wav` and `bed.wav` for `scorecheck.py`."""
    work = work.resolve()
    home = open_film(work, "05-film-maker", "V110", COMMIT, ["v110", "v25"])
    (work / "read_aloud.py").write_bytes(fetch_at("origin/claude/sprint-12-scout", "moody/sprint/work/12-scout/tools/read_aloud.py"))
    band = importlib.import_module("band")
    spec = importlib.util.spec_from_file_location("v110_make", home / "v110/make.py")
    make = importlib.util.module_from_spec(spec)
    source = (home / "v110/make.py").read_text(encoding="utf-8")
    assert NOISE_SEA in source
    exec(compile(source.replace(NOISE_SEA, RECORDED_SEA), str(home / "v110/make.py"), "exec"), make.__dict__)
    make.surf = surf(band, SECONDS)

    count = round(SECONDS * RATE)
    voice = np.zeros((count, 2))
    hit, place = band.hit, band.place
    swaps = {"elec_blup": strike(band, "low bongo", 0.9, 0.3), "elec_ping": strike(band, "triangle", 1.2, 0.5)}

    def recorded(name: str, pitch: float = 1.0, seconds: float | None = None) -> np.ndarray:
        """`band.hit`, with the electronic samples struck instead."""
        return swaps[name] if name in swaps else hit(name, pitch, seconds)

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
    # the maker's voice peaks at 0.75; both come down together, so that their balance stays
    deliver(work, "V110", trimmed(voice * 0.8), bed * 0.8)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
