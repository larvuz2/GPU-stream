# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V33's final sound: the maker's brush, strings, wind, wings, and seal in a room, over a low string.

    /opt/moody-tools/bin/python v33.py DRAFT.mp4 OUT.mp4

The draft's sound follows the brush's speed, so it is kept. Added are a reverb and, on the maker's own bass notes, a
plucked string two octaves down that grows as the mountain does, and an open chord under the end card.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import synth
from mix import finish, load
from synth import RATE, hz

LENGTH = 22.0
ROOTS = ((0.0, "D2"), (3.75, "C2"), (7.5, "A#1"), (11.2, "D2"), (13.4, "G2"), (16.0, "D2"), (19.1, "D2"))


def main() -> None:
    """Put the draft's sound, roomier, and the low string back on its picture."""
    video, out = (Path(a).resolve() for a in sys.argv[1:3])
    size = round(LENGTH * RATE)
    drawn, low = np.zeros((size, 2)), np.zeros((size, 2))
    synth.place(drawn, load(video), 0)
    for i, (at, note) in enumerate(ROOTS):
        synth.place(low, synth.pluck(hz(note), 4.0, 0.0, 400 + i), at, 0.16 + 0.025 * i)
    for note in ("D3", "A3", "F#4"):
        synth.place(low, synth.pad(hz(note), LENGTH - 19.1, 0.4, 0.6, 1300), 19.1, 0.06)
    rest = synth.room(drawn, 0.65, 0.16) + synth.room(low, 0.7, 0.2)
    finish(video, out, np.zeros_like(rest), rest, 0.3)


if __name__ == "__main__":
    main()
