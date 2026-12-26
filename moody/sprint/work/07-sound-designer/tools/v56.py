# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V56's final sound: a logo half pixels and half curves, a pen drawing it, a dive into one edge, a bag, and a sign.

    /opt/moody-tools/bin/python v56.py FOLDER DRAFT.mp4 OUT.mp4

`FOLDER` holds the maker's `sound.py`, whose `v56` lines and times are read without running it, and the Scout's
`read_aloud.py`, so the voice is the draft's. Effects follow `src/logo/stage.html`: the camera comes in on the
split mark until 3 s, the curves draw from there to 4.6 s and fill by 5.2, the zoom leaps from 5.45, creeps while
the halves are compared, leaps again to 400 times at 8.75 and falls back by 10.85, the stamp lands at 11.45, the
sign drops at 14, and the end card arrives at 16.4. A light tune with a plucked bass runs under it, thinning to a
held chord for the dive.
"""

from __future__ import annotations

import ast
import sys
from pathlib import Path

import numpy as np
import synth
from mix import finish, under
from pedalboard import HighpassFilter, LowpassFilter
from synth import RATE, hz
from v57 import noise, slide, wood

LENGTH = 22.0


def lines(source: Path, card: str = "v56") -> list[tuple[float, str]]:
    """The `card` entry of the `LINES` table in the maker's script."""
    for node in ast.parse(source.read_text(encoding="utf-8")).body:
        if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "LINES":
            return ast.literal_eval(node.value)[card]
    raise ValueError(f"{source}: no LINES table")


def main() -> None:
    """Speak the voice, build the rest around it, and put both on the picture."""
    folder, video, out = (Path(a).resolve() for a in sys.argv[1:4])
    sys.path.insert(0, str(folder))
    import read_aloud
    from kokoro_onnx import Kokoro

    kokoro = Kokoro(str(read_aloud.timed_model()), str(read_aloud.MODEL / "voices-v1.0.bin"))
    spoken, music, marks = (np.zeros((round(LENGTH * RATE), 2)) for _ in range(3))
    for at, line in lines(folder / "sound.py"):
        audio, _ = read_aloud.speak(kokoro, [line], "af_heart", 1.05, 0.0, "en-us", 1)
        loud = np.nonzero(np.abs(audio) > 0.01)[0]
        audio = audio[loud[0] : loud[-1] + 1]
        times = np.arange(round(len(audio) / read_aloud.RATE * RATE)) / RATE
        synth.place(spoken, synth.stereo(np.interp(times, np.arange(len(audio)) / read_aloud.RATE, audio)), at)
    spoken = synth.filtered(spoken, HighpassFilter(75))
    spoken *= 0.6 / np.max(np.abs(spoken))

    beat = 0.6
    bars = (("F2", ("A4", "C5", "F5", "C5")), ("D2", ("A4", "D5", "F5", "D5")), ("A#1", ("A#4", "D5", "F5", "D5")),
            ("C2", ("G4", "C5", "E5", "C5")))
    for n, when in enumerate(np.arange(0.0, 16.3, beat / 2)):
        if 5.4 <= when < 10.9:
            continue
        root, notes = bars[n // 8 % 4]
        synth.place(music, synth.pluck(hz(notes[n % 4]), 0.7, -0.3 + 0.2 * (n % 4), 5 + n % 4), float(when), 0.2)
        if n % 4 == 0:
            synth.place(music, synth.pluck(hz(root) * 2, 1.3, 0.0, 9), float(when), 0.45)
            synth.place(music, synth.sub(hz(root) * 2, 0.9, 0.02, 0.4), float(when), 0.14)
    for note in ("D3", "A3", "F4"):
        synth.place(music, synth.pad(hz(note), 5.6, 0.6, 0.8, 1400), 5.4, 0.13)
    for i, note in enumerate(("F3", "A3", "C4", "F4")):
        synth.place(music, synth.pad(hz(note), LENGTH - 16.4, 0.15, 1.0, 1800), 16.4, 0.11)
        synth.place(music, synth.bell(hz(note) * 4, 2.5, -0.4 + 0.27 * i), 16.4 + 0.1 * i, 0.24)
    for note in ("F4", "C5", "A5"):
        synth.place(music, synth.bell(hz(note), 2.2), 19.25, 0.16)

    synth.place(marks, synth.boom(90, 0.5, 55), 0.0, 0.5)
    synth.place(marks, synth.rise(130, 2.9, 56), 0.05, 0.25)
    for i, when in enumerate((3.0, 3.3, 3.6, 3.9, 4.15, 4.4)):
        synth.place(marks, noise(0.3, 2500, 6000, 560 + i) * synth.envelope(0.3, 0.04, 0.1)[:, None], when, 0.13)
        synth.place(marks, synth.tick(570 + i), when, 0.6)
        synth.place(marks, synth.bell(hz(("C5", "D5", "F5", "G5", "A5", "C6")[i]), 0.9, -0.4 + 0.16 * i), when, 0.16)
    for note in ("F4", "A4", "C5"):
        synth.place(marks, synth.bell(hz(note), 1.8), 4.8, 0.2)
    synth.place(marks, synth.whoosh(1.3, 58), 5.4, 0.8)
    synth.place(marks, synth.tick(59), 6.45, 0.8)
    for i in range(8):
        synth.place(marks, synth.tick(590 + i), 6.75 + 0.24 * i, 0.3 + 0.04 * i)
    synth.place(marks, synth.rise(175, 0.8, 60), 8.75, 0.55)
    synth.place(marks, synth.bell(hz("A6"), 1.0), 9.55, 0.2)
    synth.place(marks, synth.whoosh(1.1, 61)[::-1], 9.8, 0.7)
    synth.place(marks, synth.whoosh(0.5, 62), 10.75, 0.45)
    synth.place(marks, synth.boom(100, 0.6, 63), 11.45, 0.9)
    synth.place(marks, noise(0.18, 200, 1800, 64) * np.exp(-synth.seconds(0.18) / 0.04)[:, None], 11.45, 0.8)
    synth.place(marks, slide(0.5, 900, 4500, 65), 11.65, 0.4)
    synth.place(marks, wood(1.0, 66), 14.4, 0.7)
    creak = synth.seconds(0.6)
    swing = synth.saw(310 + 90 * np.sin(2 * np.pi * 2 * creak), creak) * np.sin(np.pi * creak / 0.6) ** 2
    synth.place(marks, synth.filtered(synth.stereo(swing, 0.2), LowpassFilter(1800)), 14.45, 0.07)
    synth.place(marks, synth.tick(67), 14.6, 0.7)
    synth.place(marks, synth.bell(hz("C6"), 1.6, 0.25), 14.6, 0.22)
    synth.place(marks, synth.tick(68), 16.95, 0.9)
    synth.place(marks, synth.bell(hz("F6"), 1.2), 20.5, 0.18)

    rest = under(synth.room(music, 0.45, 0.14), spoken, 12) + under(synth.room(marks, 0.4, 0.14), spoken, 10)
    finish(video, out, spoken, rest, 0.5)


if __name__ == "__main__":
    main()
