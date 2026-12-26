# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V72's final sound: a flat described in a few sentences, drawing itself as each room is named.

    /opt/moody-tools/bin/python v72.py FOLDER WORDS.json DRAFT.mp4 OUT.mp4

`FOLDER` holds the maker's `sound.py`, whose `LINES` are read without running it, and the Scout's `read_aloud.py`;
`WORDS.json` is what that script wrote, each line's start and word times, which `stage.html` draws to. A light
tune in even steps, like somebody measuring, gains a voice with every room. Each named room falls onto the plan
with a slide down, lands with a soft knock and a chime a step higher than the last, and is filled in by a pencil.
The camera's turn to the whole plan is a sweep into a full chord, the sizes ring one after another as they light,
and the last line gets the home chord.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import synth
from mix import finish, under
from pedalboard import HighpassFilter
from synth import RATE, hz
from v55 import swept
from v57 import noise, wood
from v63 import constants


def pencil(marks: np.ndarray, at: float, length: float, seed: int) -> None:
    """Short strokes of a lead over paper."""
    t = synth.seconds(length)
    stroke = (0.3 + 0.7 * np.abs(np.sin(np.pi * 6.5 * t))) * np.minimum(1, np.minimum(t / 0.05, (length - t) / 0.2))
    synth.place(marks, noise(length, 2200, 6500, seed) * stroke[:, None], at, 0.09)


def main() -> None:
    """Speak the voice at its times, build the rest around it, and put both on the picture."""
    folder, words, video, out = (Path(a).resolve() for a in sys.argv[1:5])
    said = json.loads(words.read_text(encoding="utf-8"))
    lines, length = said["lines"], said["seconds"]
    sys.path.insert(0, str(folder))
    import read_aloud
    from kokoro_onnx import Kokoro

    kokoro = Kokoro(str(read_aloud.timed_model()), str(read_aloud.MODEL / "voices-v1.0.bin"))
    spoken, music, marks = (np.zeros((round(length * RATE), 2)) for _ in range(3))
    for line, text in zip(lines, constants(folder / "sound.py")["LINES"]):
        audio, _ = read_aloud.speak(kokoro, [text], "af_heart", 1.05, 0.0, "en-us", 1)
        loud = np.nonzero(np.abs(audio) > 0.01)[0]
        audio = audio[loud[0] : loud[-1] + 1]
        times = np.arange(round(len(audio) / read_aloud.RATE * RATE)) / RATE
        synth.place(spoken, synth.stereo(np.interp(times, np.arange(len(audio)) / read_aloud.RATE, audio)), line["from"])
    spoken = synth.filtered(spoken, HighpassFilter(75))
    spoken *= 0.6 / np.max(np.abs(spoken))

    starts = [line["from"] for line in lines]
    turn, call = starts[4] - 0.9, starts[6] - 0.15
    steps = ("C4", "G4", "E4", "G4", "A3", "E4", "C4", "E4", "F3", "C4", "A3", "C4", "G3", "D4", "B3", "D4")
    for i, at in enumerate(np.arange(0.0, call - 0.1, 0.3)):
        synth.place(music, synth.pluck(hz(steps[i % 16]), 0.8, -0.2 + 0.4 * (i % 2), 20 + i % 16), float(at), 0.28)
        if i % 4 == 0:
            synth.place(music, synth.pluck(hz(steps[i % 16]) / 2, 1.3, 0.0, 40), float(at), 0.34)
        if at > starts[1] and i % 4 == 2:
            synth.place(music, synth.bell(hz(steps[i % 16]) * 4, 0.6, 0.35), float(at), 0.07)
    for note in ("F2", "C3", "A3", "E4"):
        synth.place(music, synth.pad(hz(note), call - turn, 0.4, 0.6, 1600), turn, 0.13)
    for i, note in enumerate(("C3", "G3", "E4", "C5")):
        synth.place(music, synth.pad(hz(note), length - call, 0.15, 0.8, 1900), call, 0.14)
        synth.place(music, synth.bell(hz(note) * 2, 2.4, -0.4 + 0.27 * i), call + 0.1 * i, 0.24)

    synth.place(marks, synth.boom(90, 0.5, 721), 0.0, 0.45)
    pencil(marks, 0.05, 1.7, 722)
    # Each room: its words slide down, land, and the pencil fills it in.
    falls = ((0.3, "E5", -0.2), (starts[1] + 0.8, "G5", 0.35), (starts[2] + 0.8, "A5", 0.35), (starts[3] + 1.65, "C6", -0.35))
    for i, (lands, note, pan) in enumerate(falls):
        if i:
            synth.place(marks, swept(1500, 500, 0.6, pan), lands - 0.65, 0.09)
        synth.place(marks, wood(0.7, 730 + i), lands, 0.5)
        synth.place(marks, synth.bell(hz(note), 1.3, pan), lands, 0.3)
        pencil(marks, lands + 0.05, 0.9, 740 + i)
    synth.place(marks, synth.whoosh(1.0, 750), turn, 0.55)
    pencil(marks, starts[4], 1.5, 751)
    for i in range(8):
        synth.place(marks, synth.tick(752 + i), starts[4] + 0.15 * i, 0.7)
    agreed = lines[5]["words"][5][1]
    for i, note in enumerate(("E5", "G5", "C6")):
        synth.place(marks, synth.bell(hz(note), 1.2, -0.3 + 0.3 * i), agreed + 0.09 * i, 0.22)

    rest = under(synth.room(music, 0.4, 0.14), spoken, 12) + under(synth.room(marks, 0.35, 0.1), spoken, 10)
    finish(video, out, spoken, rest, 0.4)


if __name__ == "__main__":
    main()
