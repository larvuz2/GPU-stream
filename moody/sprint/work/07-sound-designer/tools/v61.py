# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V61's final sound: the maker's voice, night wind, music box, and bus, balanced for a voice in a small room.

    /opt/moody-tools/bin/python v61.py VOICE.wav BED.wav DRAFT.mp4 OUT.mp4

`BED.wav` is what `motion/V61/bed.py` synthesizes: its sounds are already on the picture's times, so they are
kept, and only their balance changes: they give way under each word, stand a set margin under the voice, and get
a short shared room that joins the two.
"""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

import numpy as np
import synth
from mix import duck, finish, load, under
from synth import RATE

LENGTH = 24.8


def main() -> None:
    """Mix the voice and the maker's bed onto the draft's picture."""
    voice, bed, video, out = (Path(a).resolve() for a in sys.argv[1:5])
    spoken, rest = (np.zeros((round(LENGTH * RATE), 2)) for _ in range(2))
    synth.place(spoken, synth.filtered(load(voice), synth.HighpassFilter(75)), 0)
    spoken *= 0.6 / np.abs(spoken).max()
    synth.place(rest, load(bed), 0)
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        synth.write(work / "key.wav", spoken)
        rest = under(duck(synth.room(rest, 0.45, 0.12), work / "key.wav", work, 0.03, 2.5), spoken, 11)
    finish(video, out, spoken, rest, fade=0.3)


if __name__ == "__main__":
    main()
