# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V53's final sound: a church on wheels, told over a slow march in three, under the maker's voice.

    /opt/moody-tools/bin/python v53.py FOLDER DRAFT.mp4 OUT.mp4

`FOLDER` holds the maker's `voice.wav` and `voice.motion.json`, spoken as their `remake.sh` does. The map moves on
cues anchored to those words (`motion/V53/scene.json`), so the sound is anchored to them too: a horn hymn of its
own with a low drum in three, the mine's strokes under "iron", cracks, the lift, axles creaking once the church
rolls, two knocks for the five kilometers and two days, and bells when the tower arrives. The draft's own sound is
replaced whole.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import synth
from mix import finish, load, under
from pedalboard import HighpassFilter
from synth import RATE, hz
from v55 import noise


def main() -> None:
    """Build the march around the voice and put both on the picture."""
    folder, video, out = (Path(a).resolve() for a in sys.argv[1:4])
    words = json.loads((folder / "voice.motion.json").read_text(encoding="utf-8"))

    def at(word: str, frames: int = 0, nth: int = 0) -> float:
        starts = [w["s"] for w in words if w["w"].strip(".,?!").lower() == word]
        return max(starts[nth] + frames / 30, 0.0)

    probe = ["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=duration", "-of", "csv=p=0"]
    length = float(subprocess.run([*probe, str(video)], capture_output=True, text=True, check=True).stdout)
    size = round(length * RATE)
    spoken, music, marks = (np.zeros((size, 2)) for _ in range(3))
    synth.place(spoken, synth.filtered(load(folder / "voice.wav"), HighpassFilter(75)), 0)
    spoken *= 0.6 / np.max(np.abs(spoken))

    beat = 60 / 72
    arrive, evening = at("it", 6, 4), at("open", -3, 1)
    for i, when in enumerate(np.arange(0.0, evening - 0.1, beat)):
        synth.place(music, synth.boom(52 if i % 3 == 0 else 70, 1.0, 10 + i % 3), float(when), 0.45 if i % 3 == 0 else 0.16)
    chords = (("D2", "A3"), ("D2", "D4"), ("G2", "B3"), ("D2", "F#4"), ("B1", "D4"), ("G2", "G4"), ("A1", "E4"),
              ("D2", "A3"), ("G2", "D4"), ("A1", "E4"))
    bar = 3 * beat
    for i, (root, note) in enumerate(chords):
        start = i * bar
        if start >= evening:
            break
        held = min(bar, evening - start) + 0.1
        synth.place(music, synth.horn(hz(note), held), start, 0.2)
        synth.place(music, synth.horn(hz(root) * 2, held), start, 0.16)
        synth.place(music, synth.sub(hz(root), held, 0.05, 0.3), start, 0.22)
    for note in ("D2", "A2", "D3", "F#3", "A3"):
        synth.place(music, synth.pad(hz(note), length - evening, 0.05, 0.5, 2000), evening, 0.14)

    for i, when in enumerate(np.arange(at("iron"), at("and", -3), 0.42)):
        synth.place(marks, synth.boom(95, 0.4, 20), float(when), 0.3)
        synth.place(marks, noise(0.05, 1500, 5000, 30 + i) * np.exp(-synth.seconds(0.05) / 0.008)[:, None], float(when), 0.35)
    for i, step in enumerate((0.0, 0.09, 0.24, 0.5, 0.62, 0.95)):
        piece = noise(0.12, 300, 5000, 40 + i) * np.exp(-synth.seconds(0.12) / 0.015)[:, None]
        synth.place(marks, piece, at("cracks", -3) + step, 0.6)
    synth.place(marks, synth.whoosh(1.4, 50), at("wooden", -6), 0.4)
    roll, end = at("then", -3), arrive
    for when in np.arange(roll, end - 0.5, 2 * beat):
        creak = synth.seconds(0.6)
        swell = np.sin(np.pi * creak / 0.6) ** 2
        synth.place(marks, synth.stereo(synth.saw(185 + 60 * creak + 12 * np.sin(31 * creak), creak) * swell), float(when), 0.07)
    wheels = noise(end - roll, 60, 350, 51) * synth.envelope(end - roll, 0.5, 0.6)[:, None]
    synth.place(marks, wheels, roll, 0.2)
    for i, word in enumerate(("five", "two")):
        synth.place(marks, synth.boom(110, 0.5, 60 + i), at(word), 0.4)
        synth.place(marks, synth.tick(61 + i), at(word), 0.5)
    for i, note in enumerate(("D5", "A4", "D5", "F#5")):
        synth.place(marks, synth.bell(hz(note), 2.8, -0.3 + 0.2 * i), arrive + 0.55 * i, 0.32)

    rest = under(synth.room(music, 0.6, 0.18), spoken, 11) + under(synth.room(marks, 0.4, 0.12), spoken, 11)
    finish(video, out, spoken, rest, 0.3)


if __name__ == "__main__":
    main()
