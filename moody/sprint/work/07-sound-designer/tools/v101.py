# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V101's sound: the maker's tune, objects, and voice, mixed again so the voice stands clear.

    /opt/moody-tools/bin/python v101.py <empty work folder>

Every sound of the maker's `bed.py` is a recording already, so their notes and seconds stay. The voice is spoken as
their `remake.sh` speaks it, `bed.py` writes the music on its word times, the music is held under the voice by
`makeroom.room`, and `deliver` masters it and joins it to the passed picture.
"""

from __future__ import annotations

import runpy
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile

from finalmix import RATE, deliver, fit, open_film

COMMIT = "602f89be"
SECONDS = 27.0
DIPS = ((6.5, -5.0), (20.5, -3.0))
"""The half seconds where a marimba note and a snap pass the slow hold, and how far they are turned down, in dB."""


def main(work: Path) -> None:
    """Write `V101.mp4`, with `voice.wav` and `bed.wav` for `scorecheck.py`."""
    work = work.resolve()
    home = open_film(work, "04-motion-designer", "V101", COMMIT, ["motion/V101", "band.py", "read_aloud.py"])
    card = home / "motion/V101"
    subprocess.run([sys.executable, home / "read_aloud.py", "script.txt", "--out", "voice", "--voice", "af_heart",
                    "--speed", "1.08", "--gap", "0.14"], cwd=card, check=True, stdout=subprocess.DEVNULL)
    # bed.py pads the voice file it is given, so the take is read before it runs
    said, said_rate = soundfile.read(card / "voice.wav")
    sys.path.insert(0, str(home))
    runpy.run_path(str(card / "bed.py"), run_name="__main__")

    count = round(SECONDS * RATE)
    spoken = np.interp(np.arange(round(len(said) * RATE / said_rate)) / RATE, np.arange(len(said)) / said_rate, said)
    voice = fit(np.repeat(0.6 * spoken[:, None] / np.abs(spoken).max(), 2, axis=1), count)
    bed = fit(soundfile.read(card / "bed.wav", always_2d=True)[0], count)
    deliver(work, "V101", voice, bed, DIPS)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
