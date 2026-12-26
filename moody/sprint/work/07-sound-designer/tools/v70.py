# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V70's final sound: a child counting sheep, and the fourth sheep that would not jump.

    /opt/moody-tools/bin/python v70.py VOICE.wav BED.wav DRAFT.mp4 OUT.mp4

The maker's bed (`motion/V70/bed.py`) holds the music box and the landings, keyed to the drawing, so it stays.
This mix puts it in a bedroom and adds what it lacks, in the film's own seconds: the sheep's voices (one asking
when the fourth looks, the flock complaining as it piles up, a small one as it sits down by the bed), crickets
once the night comes in, the child's breathing with the `z`s, and a last music-box chord, so that the sound does
not stop before the picture does.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import synth
from mix import duck, finish, load, under
from pedalboard import HighpassFilter, LowpassFilter
from story import crickets
from synth import RATE, hz
from v55 import noise

LENGTH = 20.2


def baa(pitch: float, length: float, pan: float) -> np.ndarray:
    """A sheep: a sung open vowel with a fast, deep shake in it."""
    sung = synth.voice([(0.0, length, pitch, "a")], length)
    t = synth.seconds(length)[: len(sung)]
    shake = 1 - 0.45 * (0.5 + 0.5 * np.sin(2 * np.pi * 9 * t))
    sung = sung[:, 0] if sung.ndim == 2 else sung
    sung = sung * shake * np.minimum(1, t / 0.04) * np.minimum(1, (length - t) / 0.08)
    return synth.stereo(synth.filtered(sung / max(np.abs(sung).max(), 1e-9), HighpassFilter(250), LowpassFilter(3200)), pan)


def main() -> None:
    """Mix the voice, the maker's bed, and this seat's additions onto the picture."""
    voice, bed, video, out = (Path(a).resolve() for a in sys.argv[1:5])
    spoken, music, marks = (np.zeros((round(LENGTH * RATE), 2)) for _ in range(3))
    synth.place(spoken, synth.filtered(load(voice), HighpassFilter(75)), 0)
    spoken *= 0.6 / np.abs(spoken).max()
    synth.place(music, synth.room(load(bed), 0.4, 0.14), 0)

    synth.place(marks, baa(hz("E4"), 0.45, 0.1), 3.2, 0.14)
    for at, note, pan in ((5.5, "C4", -0.6), (7.4, "G3", -0.4), (9.3, "D4", -0.7)):
        synth.place(marks, baa(hz(note), 0.5, pan), at, 0.13)
    synth.place(marks, baa(hz("G4"), 0.3, 0.2), 11.55, 0.1)
    synth.place(marks, baa(hz("C4"), 0.65, 0.0), 18.65, 0.12)
    synth.place(marks, crickets(LENGTH - 14.5) * np.minimum(1, synth.seconds(LENGTH - 14.5) / 2.0)[:, None], 14.5, 0.04)
    for at in (15.6, 17.9):
        t = synth.seconds(1.5)
        synth.place(marks, noise(1.5, 250, 1400, 70) * (np.sin(np.pi * t / 1.5) ** 2)[:, None], at, 0.05)
    for i, note in enumerate(("C4", "G4", "E5", "C6")):
        synth.place(marks, synth.bell(hz(note), 1.4, -0.4 + 0.27 * i), 18.9 + 0.12 * i, 0.14)

    key = video.parent / "key.wav"
    synth.write(key, spoken)
    music = under(duck(music, key, video.parent, 0.03, 3), spoken, 11)
    effects = under(synth.room(marks, 0.4, 0.14), spoken, 10)
    finish(video, out, spoken, music + effects, 0.3)


if __name__ == "__main__":
    main()
