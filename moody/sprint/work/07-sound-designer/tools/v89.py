# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V89's sound: the maker's night walk and voice, with the electronic triangle struck on a recorded one instead.

    /opt/moody-tools/bin/python v89.py <empty work folder>

The voice is spoken as the maker's `remake.sh` speaks it, and their `bed.py` then writes the music on its word times.
Changed here: the two electronic triangles are a recorded triangle, a low drum lands with the rocket at 1.5 s, which
the passed picture does and the draft had no sound for, and the music is held under the voice by `makeroom.room`. The
sum goes to `makeroom` over a silent bed, so that it only masters it and joins it to the untouched picture. Needs
`factory/tools/setup.sh`'s packages.
"""

from __future__ import annotations

import importlib
import runpy
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile

from makeroom import main as master
from makeroom import room
from struck import strike
from v90 import fetch, unpack

SEAT = "04-motion-designer"
SECONDS = 28.5
LANDING = 1.5


def main(work: Path) -> None:
    """Write `V89.mp4`, with `voice.wav` and `bed.wav` for `scorecheck.py`."""
    work = work.resolve()
    seat = f"moody/sprint/work/{SEAT}"
    unpack(f"sprint-{SEAT}", [f"{seat}/motion/V89", f"{seat}/band.py", f"{seat}/read_aloud.py"], work)
    (work / "film.mp4").write_bytes(fetch(f"sprint-{SEAT}", f"{seat}/media/V89.mp4"))
    home = work / seat
    subprocess.run([sys.executable, home / "read_aloud.py", "script.txt", "--out", "voice", "--voice", "bf_emma",
                    "--speed", "1.15", "--gap", "0.14"], cwd=home / "motion/V89", check=True, stdout=subprocess.DEVNULL)
    # bed.py pads the voice file it is given, so the take is read before it runs
    said, said_rate = soundfile.read(home / "motion/V89/voice.wav")
    sys.path.insert(0, str(home))
    band = importlib.import_module("band")
    hit, triangle = band.hit, strike(band, "triangle", seconds=0.8)
    band.hit = lambda name, pitch=1.0, seconds=None: triangle if name == "elec_triangle" else hit(name, pitch, seconds)
    try:
        runpy.run_path(str(home / "motion/V89/bed.py"), run_name="__main__")
    finally:
        band.hit = hit

    rate = band.RATE
    count = round(SECONDS * rate)
    voice, bed = np.zeros((count, 2)), np.zeros((count, 2))
    spoken = np.interp(np.arange(round(len(said) * rate / said_rate)) / rate, np.arange(len(said)) / said_rate, said)
    spoken = 0.6 * spoken[:count] / np.abs(spoken).max()
    voice[: len(spoken)] = spoken[:, None]
    music = soundfile.read(home / "motion/V89/bed.wav", always_2d=True)[0][:count]
    bed[: len(music)] = music
    soundfile.write(work / "draft_bed.wav", bed, rate, subtype="FLOAT")
    band.place(bed, strike(band, "low tom", 0.8, 0.6), LANDING, -14)
    bed = room(bed, voice)
    soundfile.write(work / "sum.wav", bed + voice, rate, subtype="FLOAT")
    soundfile.write(work / "silent.wav", np.zeros_like(bed), rate, subtype="FLOAT")
    soundfile.write(work / "voice.wav", voice, rate, subtype="FLOAT")
    soundfile.write(work / "bed.wav", bed, rate, subtype="FLOAT")
    master(str(work / "film.mp4"), str(work / "silent.wav"), str(work / "sum.wav"), str(work / "V89.mp4"))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
