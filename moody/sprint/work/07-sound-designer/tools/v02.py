# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V02's final sound: the maker's voice on its times, over wind that deepens with the fall and slow chords.

    /opt/moody-tools/bin/python v02.py MAKE.py DRAFT.mp4 OUT.mp4

`MAKE.py` is the maker's `v02/make.py`: its `speak` lays the lines where the film has them and its `band` shapes the
wind. The music follows `LINES` and the shader's times: wide chords over the storm from outside, a bell as Earth
arrives, a rush as the camera goes in at 11 s, a low hit at each layer of cloud while the pitch sinks, two bells
for the two bars of the comparison, and a resolved chord on the end card.
"""

from __future__ import annotations

import importlib.util
import sys
import tempfile
from pathlib import Path

import numpy as np
import synth
from mix import duck, finish, under
from synth import RATE, hz

# Start, end, bass, and chord of each stretch of the film.
SECTIONS = ((0.0, 3.2, "D2", ("A3", "D4", "F4")), (3.2, 6.7, "A#1", ("A#3", "D4", "F4")),
            (6.7, 11.0, "G1", ("A#3", "D4", "G4")), (11.0, 15.1, "F1", ("A3", "C4", "F4")),
            (15.1, 18.4, "D1", ("A3", "D4", "E4")), (18.4, 22.1, "A#0", ("F3", "A#3", "D4")),
            (22.1, 24.6, "A1", ("A3", "C#4", "E4")), (24.6, 27.4, "D2", ("A3", "D4", "F#4", "A4")))


def bed(maker: object, length: int) -> np.ndarray:
    """The wind and the music under the whole film."""
    t = np.arange(length) / RATE
    noise = np.random.default_rng(2).standard_normal(length)
    high, low = maker.band(noise, 300, 2400), maker.band(noise, 40, 260)
    deep = np.clip((t - 11.0) / 12.0, 0, 1)
    swell = 0.7 + 0.3 * np.sin(2 * np.pi * 0.23 * t) * np.sin(2 * np.pi * 0.11 * t + 1)
    wind = swell * (high * (0.2 + 0.4 * np.clip(t / 11, 0, 1)) * (1 - 0.8 * deep) + low * (0.3 + 0.6 * deep))
    music = synth.stereo(wind * 0.12)
    for start, end, root, chord in SECTIONS:
        for note in chord:
            synth.place(music, synth.pad(hz(note), end - start + 0.4, 0.02 if start == 0 else 0.5, 0.6, 1600), start, 0.12)
        synth.place(music, synth.sub(hz(root) * 2, end - start, 0.05, 0.5), start, 0.2)
    for i, note in enumerate(("D5", "F5", "A5", "D5", "F5", "A#5", "D5", "G5", "A#5")):
        synth.place(music, synth.pluck(hz(note), 1.8, 0.4 * (-1) ** i, 400 + i), 0.6 + i * 1.15, 0.16)
    synth.place(music, synth.bell(hz("A4"), 3.0), 3.1, 0.3)
    synth.place(music, synth.whoosh(1.8, 21), 10.2, 0.5)
    for at in (12.0, 15.1, 18.4):
        synth.place(music, synth.boom(46, 2.0, int(at)), at, 0.4)
    synth.place(music, synth.bell(hz("E5"), 2.4, -0.4), 20.4, 0.25)
    synth.place(music, synth.bell(hz("A5"), 2.4, 0.4), 22.2, 0.25)
    for i, note in enumerate(("D5", "F#5", "A5")):
        synth.place(music, synth.bell(hz(note), 2.6), 24.6 + i * 0.3, 0.3)
    return synth.room(music, 0.6, 0.18)


def main() -> None:
    """Speak the lines again and mix them with the bed onto the draft's picture."""
    script, video, out = (Path(a).resolve() for a in sys.argv[1:4])
    spec = importlib.util.spec_from_file_location("maker", script)
    maker = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(maker)
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        voice, _ = maker.speak(work)
        spoken = synth.filtered(synth.stereo(voice), synth.HighpassFilter(75))
        spoken *= 0.6 / np.abs(spoken).max()
        synth.write(work / "key.wav", spoken)
        rest = under(duck(bed(maker, len(spoken)), work / "key.wav", work, 0.025, 4), spoken, 14)
    finish(video, out, spoken, rest, fade=0.15)


if __name__ == "__main__":
    main()
