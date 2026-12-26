# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V52's final sound: the draft's string, alone, in a small room.

    /opt/moody-tools/bin/python v52.py DRAFT.mp4 OUT.mp4

The video is about what one string sounds like, so nothing is added that could be taken for part of it: no music and
no effects, only a short reverb and the master.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import synth
from mix import finish, load
from synth import RATE

LENGTH = 21.5


def main() -> None:
    """Put the draft's string back on its picture."""
    video, out = (Path(a).resolve() for a in sys.argv[1:3])
    string = np.zeros((round(LENGTH * RATE), 2))
    synth.place(string, load(video), 0)
    rest = synth.room(string, 0.35, 0.1)
    finish(video, out, np.zeros_like(rest), rest, 0.3)


if __name__ == "__main__":
    main()
