# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V105's final sound: the maker's score and voice, with one synthesized object replaced and two places cleared.

    /opt/moody-tools/bin/python v105.py <empty work folder>

The score is the maker's, built apart by `apart.py`, except that its one electronic blip is a soft tom, since
nothing in a film may sound computerized. The music gives way a little more under the end of the invitation and
under the address, where the voice stood less than 6 dB over it. The snaps keep their level: they are the event,
and one that meets a word is meant to be heard. `makeroom` gets the finished sum over a silent bed, so that it
only masters it and joins it to the untouched picture. Needs what `drawnbeds.py` needs.
"""

from __future__ import annotations

import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile

from apart import CLONE
from apart import main as apart
from makeroom import main as master


def main(work: Path) -> None:
    """Write `V105.mp4`, with `voice.wav` and `bed.wav` for `scorecheck.py`."""
    work = work.resolve()
    apart("V105", work)
    bed, rate = soundfile.read(work / "bed.wav", always_2d=True)
    voice = soundfile.read(work / "voice.wav", always_2d=True)[0]
    clock = np.arange(len(bed)) / rate
    for start, end, level in ((23.4, 24.1, -3.0), (25.3, 26.1, -5.0)):
        bed *= 10 ** (np.interp(clock, (start - 0.15, start, end, end + 0.2), (0.0, level, level, 0.0)) / 20)[:, None]
    film = work / "film.mp4"
    film.write_bytes(subprocess.run(["git", "-C", CLONE, "show", "origin/claude/sprint-05-film-maker:moody/sprint/work/05-film-maker/media/V105.mp4"],
                                    check=True, capture_output=True).stdout)
    soundfile.write(work / "bed.wav", bed, rate, subtype="FLOAT")
    soundfile.write(work / "sum.wav", bed + voice, rate, subtype="FLOAT")
    soundfile.write(work / "silent.wav", np.zeros_like(bed), rate, subtype="FLOAT")
    master(str(film), str(work / "silent.wav"), str(work / "sum.wav"), str(work / "V105.mp4"))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
