# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V14's bed and cue sheet, both timed by the voice's words, as the picture is.

    /opt/moody-tools/bin/python v14.py voice.motion.json FOLDER

A quiz in D minor: a dry two-note tick-tock that keeps time while the viewer is asked to do something, falls
silent just before each trap, and gives way to a warmer chord once the trick is explained. Each word that the
draft's `scene.json` puts on screen with force gets a hit on its frame. Writes `bed.flac` and `cues.json`.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import soundfile
import synth
from synth import RATE, hz

LENGTH = 21.633333
BEAT = 0.3

# (effect, word, which of its occurrences, frames after it, gain in dB), after the draft's `scene.json`.
CUES = [("hit", "pineapple", 0, -1, -6), ("hit", "too", 0, -1, -9), ("tick", "now", 0, -1, 0),
        ("bell", "this", 0, -2, -10), ("bell", "this", 1, -2, -10), ("bell", "and", 0, -2, -10),
        ("tick", "you", 1, -1, 0), ("tick", "you", 1, 3, 0), ("tick", "you", 1, 7, 0),
        ("tick", "harder", 0, -1, 0), ("whoosh", "you", 1, -1, -14), ("tick", "a", 0, -1, 0),
        ("hit", "nineteen", 0, -2, -9), ("hit", "make", 0, -1, -9), ("bell", "moody", 0, 0, -12)]


def main() -> None:
    """Write the bed and the cue sheet into the folder named on the command line."""
    said: dict[str, list[float]] = {}
    for word in json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")):
        said.setdefault(word["w"].lower().strip(".,?!:;"), []).append(word["s"])
    folder = Path(sys.argv[2])
    ticks, low, chords = (np.zeros((round(LENGTH * RATE), 2)) for _ in range(3))

    def tick_tock(start: float, end: float) -> None:
        for i in range(int((end - start) / BEAT)):
            synth.place(ticks, synth.pluck(hz("A4" if i % 2 else "D4"), 0.35, 0.3 * (-1) ** i, 400 + i % 4),
                        start + i * BEAT, 0.6)
            if i % 4 == 0:
                synth.place(low, synth.sub(hz("D2"), 0.5, 0.005, 0.2), start + i * BEAT, 0.5)

    tick_tock(0.0, said["pineapple"][0] - 0.35)
    tick_tock(said["now"][0], said["harder"][0] - 0.2)
    sections = [("harder", ("Bb1", "F3", "A3", "D4")), ("a", ("G1", "G3", "Bb3", "D4")),
                ("make", ("D2", "F#3", "A3", "D4"))]
    starts = [said[word][0] for word, _ in sections]
    for (_, chord), start, end in zip(sections, starts, [*starts[1:], LENGTH]):
        synth.place(low, synth.sub(hz(chord[0]), end - start, 0.05, 0.4), start, 0.3)
        for note in chord[1:]:
            synth.place(chords, synth.pad(hz(note), end - start + 0.4, 0.15, 0.5, 1800), start, 0.2)
        for i in range(int((end - start) / (2 * BEAT))):
            synth.place(ticks, synth.pluck(hz(chord[1 + i % 3]) * 2, 0.8, 0.25 * (-1) ** i, 410 + i % 4),
                        start + i * 2 * BEAT, 0.4)
    bed = synth.room(ticks + chords, 0.4, 0.1) + low
    soundfile.write(folder / "bed.flac", bed / np.abs(bed).max() * 0.5, RATE, subtype="PCM_16")
    cues = [{"effect": effect, "at": round(max(0.0, said[word][nth] + frames / 30), 3), "gain": gain}
            for effect, word, nth, frames, gain in CUES]
    (folder / "cues.json").write_text(json.dumps(cues), encoding="utf-8")


if __name__ == "__main__":
    main()
