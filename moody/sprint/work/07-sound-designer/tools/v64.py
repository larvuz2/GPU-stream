# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V64's final sound: one shower, two people ten steps apart, and a rainbow for each.

    /opt/moody-tools/bin/python v64.py MAKE.py READ_ALOUD.py DRAFT.mp4 OUT.mp4

The voice is the maker's lines at the maker's times (`LINES` of `v64/make.py`), spoken as theirs are. The other
times are the picture's (`v64.glsl`). Rain stays thin and high all through. The two people are two plucked
voices a third apart, hers in the left ear and his in the right, over a chord that opens with the bow; drops ring
up the scale as each one's ring of lit drops draws; his steps to her spot are soft and even, and the one drop the
camera follows gets one clear bell as it lights and a low one as it goes dark.
"""

from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import synth
from mix import duck, finish, load, under
from pedalboard import HighpassFilter
from synth import RATE, hz
from v55 import noise
from v63 import constants

LENGTH = 26.6


def bed() -> np.ndarray:
    """The rain, the two voices, and the marks on the picture's turns."""
    out = np.zeros((round(LENGTH * RATE), 2))
    t = synth.seconds(LENGTH)
    rain = np.interp(t, [0, 9.0, 10.7, 15.7, 16.6, LENGTH], [1, 1, 0.7, 0.7, 1, 0.8])
    out += noise(LENGTH, 900, 6500, 640) * (rain * 0.035)[:, None]
    for note in ("G2", "D3", "B3", "F#4"):
        synth.place(out, synth.pad(hz(note), 9.4, 0.6, 1.0, 1700), 0.0, 0.13)
    for note in ("E2", "B2", "G3", "D4"):
        synth.place(out, synth.pad(hz(note), 7.4, 1.0, 1.0, 1300), 9.1, 0.13)
    for note in ("C2", "G2", "E3", "B3"):
        synth.place(out, synth.pad(hz(note), 8.2, 0.8, 1.0, 1500), 16.3, 0.13)
    for note in ("G2", "D3", "B3", "G4"):
        synth.place(out, synth.pad(hz(note), LENGTH - 24.4, 0.2, 0.9, 1900), 24.4, 0.14)
    for i, note in enumerate(("D5", "F#5", "A5", "B5", "D6")):
        synth.place(out, synth.bell(hz(note), 2.0, -0.6 + 0.2 * i), 0.02 + 0.13 * i, 0.22)
    for i, note in enumerate(("D4", "G4", "A4")):
        synth.place(out, synth.pluck(hz(note), 1.6, -0.5, 700 + i), 1.6 + 0.45 * i, 0.3)
        synth.place(out, synth.pluck(hz(("F#4", "B4", "C#5")[i]), 1.6, 0.5, 710 + i), 6.5 + 0.45 * i, 0.3)
    synth.place(out, synth.whoosh(2.3, 641), 3.6, 0.16)
    synth.place(out, synth.rise(147, 1.5, 642), 9.2, 0.18)
    scale = ("G4", "B4", "D5", "F#5", "G5", "B5", "D6", "F#6")
    for k, note in enumerate(scale):
        synth.place(out, synth.bell(hz(note), 0.7, -0.6), 10.6 + 0.09 * k, 0.11)
        synth.place(out, synth.bell(hz(note) * 1.26, 0.7, 0.6), 11.35 + 0.09 * k, 0.11)
    synth.place(out, synth.bell(hz("A5"), 2.0), 12.7, 0.2)
    for k in range(9):
        step = synth.seconds(0.09)
        synth.place(out, noise(0.09, 200, 1500, 650 + k, 0.4 - 0.1 * k) * np.exp(-step / 0.02)[:, None], 16.4 + 0.28 * k, 0.35)
        synth.place(out, synth.pluck(hz(("G3", "A3")[k % 2]), 0.5, 0.4 - 0.1 * k, 660 + k), 16.4 + 0.28 * k, 0.2)
    for i, note in enumerate(("D4", "G4", "B4", "D5")):
        synth.place(out, synth.pluck(hz(note), 2.4, -0.4, 720 + i), 18.75 + 0.07 * i, 0.34)
    synth.place(out, synth.bell(hz("D6"), 1.8, -0.2), 22.3, 0.32)
    synth.place(out, synth.bell(hz("D4"), 1.8, -0.2), 23.5, 0.28)
    for i, (note, pan) in enumerate((("D5", -0.5), ("F#5", 0.5), ("G5", -0.2), ("B5", 0.2))):
        synth.place(out, synth.bell(hz(note), 2.2, pan), 24.6 + 0.14 * i, 0.26)
    # The frame splits: hers above, his below.
    synth.place(out, synth.whoosh(0.6, 642), 24.05, 0.3)
    for note, pan in (("G3", -0.5), ("B3", 0.5)):
        synth.place(out, synth.pluck(hz(note), 1.8, pan, 730), 24.25, 0.35)
    return synth.room(out, 0.75, 0.2)


def main() -> None:
    """Speak the maker's lines at their times, build the bed, and mix both onto the draft's picture."""
    make, reader, video, out = (Path(a).resolve() for a in sys.argv[1:5])
    lines = constants(make)["LINES"]
    spoken = np.zeros((round(LENGTH * RATE), 2))
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        for index, (start, text, _) in enumerate(lines):
            (work / f"l{index}.txt").write_text(text + "\n", encoding="utf-8")
            subprocess.run([sys.executable, str(reader), str(work / f"l{index}.txt"), "--out", str(work / f"v{index}")],
                           check=True, capture_output=True)
            line = load(work / f"v{index}.wav")
            end = start + len(line) / RATE
            following = lines[index + 1][0] if index + 1 < len(lines) else LENGTH
            if end > following:
                print(f"line {index} runs into the next: ends {end:.2f}, next {following}")
            synth.place(spoken, line, start)
        spoken = synth.filtered(spoken, HighpassFilter(75))
        spoken *= 0.6 / np.abs(spoken).max()
        synth.write(work / "key.wav", spoken)
        rest = under(duck(bed(), work / "key.wav", work, 0.03, 2.5), spoken, 12)
    finish(video, out, spoken, rest, fade=0.3)


if __name__ == "__main__":
    main()
