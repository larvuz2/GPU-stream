# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V125's sound: the maker's voice and score, and no synthesized creak or twang.

    /opt/moody-tools/bin/python v125.py <empty work folder>

The maker's `speak` and `music` are run as they wrote them; their `things`, made from noise and a falling tone, is
left out. No recording of a rubber band is at hand, and a drum or a string in its place would not be one, so the
pulls and releases are told by the maker's rising harp and falling celesta alone. One plucked C, a step of the
maker's walking bass moved ahead of it, starts the film's sound on its first frame.
"""

from __future__ import annotations

import importlib
import importlib.util
import os
import sys
from pathlib import Path

import numpy as np

from finalmix import RATE, deliver, fit, open_film
from v129 import trimmed

COMMIT = "7e03fc7a"
SECONDS = 29.0


def main(work: Path) -> None:
    """Write `V125.mp4`, with `voice.wav` and `bed.wav` for `scorecheck.py`."""
    work = work.resolve()
    home = open_film(work, "03-shader-artist", "V125", COMMIT, ["v125"])
    os.environ["SPRINT_CLONE"] = "/tmp/sprint"
    spec = importlib.util.spec_from_file_location("v125_make", home / "v125/make.py")
    make = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(make)

    count = round(SECONDS * RATE)
    line = make.speak(work)
    scale = 0.6 / np.abs(line).max()
    voice = fit(np.stack([line, line], axis=1) * scale, count)
    # the maker lays the score 0.55 under the voice; `room` in `deliver` does the ducking
    bed = fit(make.music(work), count) * 0.55 * scale
    band = importlib.import_module("band")
    first = band.Band(bpm=60, seed=125, room=0.45, loose=0.0)
    first.play("pizzicato", [(0.0, 0.4, "C3", 0.6)])
    bed += fit(first.render(SECONDS), count) * 0.55 * scale
    deliver(work, "V125", trimmed(voice), bed)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
