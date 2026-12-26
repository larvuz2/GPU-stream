# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V77's track and effects: a telephone building turned with its staff inside. Run by `narrated.sh V77`.

    /opt/moody-tools/bin/python v77.py WORDS.json FOLDER

The office never misses a beat: a plucked walk keeps even time from the first frame to the last, a telephone
bell rings under the first four seconds, and the house groans slowly round. The effects follow the panels: the
switchboard plug, the wrecking ball and the snapped line, jacks clanking, water in the pipes, a clock over the
coffee, steps on the walkway, a ratchet as the plan turns to ninety degrees and sets down, a chime for the new
view, and the home chord under the last line, which also fills the quiet just before it. `FOLDER` gets
`bed.flac`, `fx.wav`, and `cues.json`; the panel times come from the lines' first words in `WORDS.json`.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import soundfile
import synth
from morebeds import noise, swell
from synth import RATE, hz
from v55 import swept
from v57 import wood

LENGTH = 27.5


def main() -> None:
    """Writes the three files."""
    words = json.loads(Path(sys.argv[1]).read_text(encoding="utf-8"))
    folder = Path(sys.argv[2])
    lines = [w["s"] for i, w in enumerate(words) if i == 0 or words[i - 1]["w"][-1] in ".?!"]
    _, call, knock, moved, pipes, speed, staff, turn, desk, look, end = lines
    music, marks = (np.zeros((round(LENGTH * RATE), 2)) for _ in range(2))

    walk = ("C3", "G3", "E3", "G3", "A2", "E3", "C3", "E3", "F2", "C3", "A2", "C3", "G2", "D3", "B2", "D3")
    tune = ("E5", "G5", "C5", "E5", "A5", "G5", "F5", "D5")
    for i, at in enumerate(np.arange(0.0, end - 0.3, 0.45)):
        synth.place(music, synth.pluck(hz(walk[i % 16]), 0.9, -0.15, 780 + i % 16), float(at), 0.34)
        if i % 2 and not knock < at < moved:
            synth.place(music, synth.pluck(hz(tune[(i // 2) % 8]), 0.8, 0.3, 800 + i % 8), float(at), 0.16)
    for note in ("C3", "G3", "E4", "C5"):
        synth.place(music, synth.pad(hz(note), LENGTH - (look + 0.9), 0.5, 0.5, 1700), look + 0.9, 0.13)

    def ring(at: float, level: float) -> None:
        for k in range(10):
            synth.place(marks, synth.bell(hz("B5") * (1 + 0.02 * (k % 2)), 0.18, -0.4), at + 0.05 * k, level)

    def groan(at: float, seed: float, level: float) -> None:
        t = synth.seconds(1.2)
        wave = synth.saw(62 + 14 * np.sin(2.2 * t + seed) + 5 * np.sin(31 * t), t)
        synth.place(marks, synth.stereo(synth.filtered(wave, synth.LowpassFilter(700))) * swell(1.2), at, level)

    ring(0.05, 0.28)
    ring(1.9, 0.22)
    for i, at in enumerate((0.0, 1.5, 2.8)):
        groan(at, i, 0.3)
    # The switchboard: a plug goes home.
    for at in (call + 0.1, call + 1.3):
        synth.place(marks, synth.tick(810), at, 0.9)
        synth.place(marks, wood(0.35, 811), at + 0.02, 0.3)
    # The ball swings, the line breaks, and the telephone across town goes dead.
    synth.place(marks, synth.whoosh(1.2, 812), knock, 0.55)
    synth.place(marks, synth.boom(55, 0.8, 813), knock + 0.9, 0.6)
    synth.place(marks, synth.tick(814), 7.0, 1.0)
    synth.place(marks, swept(700, 90, 0.6, 0.45), 7.02, 0.18)
    # Jacks and rollers.
    for i, at in enumerate(np.arange(moved + 0.3, pipes - 0.2, 0.38)):
        synth.place(marks, wood(0.45, 815 + i), float(at), 0.4)
        synth.place(marks, synth.bell(hz("D4") * 1.9, 0.15, 0.2), float(at) + 0.03, 0.18)
    groan(moved + 0.4, 4, 0.3)
    for i, at in enumerate(np.arange(pipes + 0.2, speed - 0.3, 0.29)):
        synth.place(marks, swept(420 + 60 * (i % 3), 900 + 90 * (i % 3), 0.07, -0.3 + 0.3 * (i % 3)), float(at), 0.1)
    for i, at in enumerate(np.arange(speed + 0.1, staff - 0.2, 0.5)):
        synth.place(marks, synth.tick(830 + i % 2), float(at), 0.55 if i % 2 else 0.35)
    synth.place(marks, synth.bell(hz("E6"), 1.0, 0.3), speed + 1.9, 0.14)
    for i, at in enumerate(np.arange(staff + 0.15, turn - 0.2, 0.42)):
        synth.place(marks, wood(0.3 + 0.03 * (i % 2), 840 + i), float(at), 0.32)
    # Ninety degrees, then set down.
    for i, at in enumerate(np.arange(turn + 0.2, desk - 0.5, 0.17)):
        synth.place(marks, synth.tick(850 + i), float(at), 0.45)
    groan(turn + 0.3, 2, 0.35)
    groan(turn + 1.5, 5, 0.35)
    synth.place(marks, synth.boom(60, 1.2, 860), desk - 0.35, 0.65)
    synth.place(marks, synth.whoosh(0.9, 861), look + 0.2, 0.35)
    for i, note in enumerate(("G5", "C6", "E6")):
        synth.place(marks, synth.bell(hz(note), 2.2, -0.3 + 0.3 * i), look + 0.9 + 0.12 * i, 0.24)
    ring(end - 0.6, 0.14)
    for i, note in enumerate(("C5", "E5", "G5", "C6")):
        synth.place(marks, synth.bell(hz(note), 2.0, -0.3 + 0.2 * i), end + 0.05 + 0.09 * i, 0.24)

    marks += noise(LENGTH, 150, 900, 770) * 0.008
    soundfile.write(folder / "bed.flac", synth.room(music, 0.45, 0.14) * 0.8, RATE)
    synth.write(folder / "fx.wav", synth.room(marks, 0.4, 0.12))
    (folder / "cues.json").write_text(json.dumps([{"file": "fx.wav", "at": 0}]), encoding="utf-8")


if __name__ == "__main__":
    main()
