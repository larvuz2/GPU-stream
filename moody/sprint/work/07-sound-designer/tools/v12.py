# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V12's final sound: the voice spoken again, a low drone that empties before totality, and one struck bowl there.

    /opt/moody-tools/bin/python v12.py SCRIPT.txt READ_ALOUD.py DRAFT.mp4 OUT.mp4

`SCRIPT.txt` is the shader artist's and `READ_ALOUD.py` the Scout's, both read from their branches; the voice
starts at 0.35 s with 0.45 s between lines, as their `make.py` speaks it. The bead chimes (6.3 to 9.5 s) and the
diamond ring (11.3 s) are on the shader's times. The drone is gone by totality (13.4 s), so the bowl of
`tracks.eclipse` opens into quiet.
"""

from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import soundfile
import synth
from mix import duck, finish, load, under
from pedalboard import HighpassFilter
from synth import RATE, hz
from tracks import eclipse

LENGTH, LEAD, DIAMOND, TOTALITY = 22.4, 0.35, 11.3, 13.4


def drone() -> np.ndarray:
    """A low fifth that thins away as the Sun goes."""
    t = synth.seconds(TOTALITY)
    wave = sum(a * np.sin(2 * np.pi * f * t + f) for f, a in ((55.0, 0.5), (82.4, 0.3), (110.3, 0.22), (164.8, 0.12), (220.4, 0.07)))
    level = np.interp(t, [0.0, 0.05, 9.5, DIAMOND, 12.4, TOTALITY], [0.8, 1.0, 0.8, 0.55, 0.12, 0.0])
    return synth.stereo(wave * level * (0.85 + 0.15 * np.sin(2 * np.pi * 0.13 * t)))


def main() -> None:
    """Speak the script, set the drone, chimes, and bowl under it, and put the whole on the draft's picture."""
    script, reader, video, out = (Path(a).resolve() for a in sys.argv[1:5])
    spoken, music, chimes = (np.zeros((round(LENGTH * RATE), 2)) for _ in range(3))
    with tempfile.TemporaryDirectory() as name:
        folder = Path(name)
        subprocess.run([sys.executable, reader, script, "--out", folder / "voice", "--gap", "0.45"], check=True)
        synth.place(spoken, synth.filtered(load(folder / "voice.wav"), HighpassFilter(75)), LEAD)
        spoken /= np.abs(spoken).max() / 0.6
        synth.place(music, drone(), 0, 0.3)
        synth.place(music, eclipse().parts["bowl"], TOTALITY, 0.35)
        for at, note in ((6.3, "E6"), (6.9, "D6"), (7.6, "G6"), (8.6, "C6"), (9.5, "E6")):
            synth.place(chimes, synth.bell(hz(note), 0.9), at, 0.12)
        for note, gain in (("A5", 0.09), ("A6", 0.05), ("E7", 0.03)):
            synth.place(chimes, synth.bell(hz(note), 2.2), DIAMOND, gain)
        soundfile.write(folder / "voice.wav", spoken, RATE, subtype="FLOAT")
        music = under(duck(music, folder / "voice.wav", folder, 0.03, 2.5), spoken, 14)
        chimes = duck(chimes, folder / "voice.wav", folder, 0.05, 1.8)
    finish(video, out, spoken, music + synth.room(chimes, 0.8, 0.2), 0.15)


if __name__ == "__main__":
    main()
