# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V13's bed and cue sheet, both timed by the voice's words, as the picture is.

    /opt/moody-tools/bin/python v13.py voice.motion.json FOLDER

The draft's `scene.json` puts every change on screen at a spoken word plus some frames, so the same words place
the sound: a plucked figure in D that restarts, on a new chord, where each section of the story begins, and an
effect for each flag that flips, card that lands, and move of the map. Writes `bed.flac` and `cues.json`.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import soundfile
import synth
from synth import RATE, hz

LENGTH = 22.2
STEP = 0.3125

# The word each section starts on, and its chord from the bass up.
SECTIONS = [("This", ("D2", "A3", "D4", "F#4", "A4")), ("It", ("G2", "B3", "D4", "G4", "B4")),
            ("In", ("B1", "B3", "D4", "F#4", "B4")), ("eighteen", ("G2", "B3", "E4", "G4", "B4")),
            ("From", ("D2", "A3", "D4", "F#4", "A4")), ("August,", ("E2", "B3", "E4", "G4", "B4")),
            ("No", ("B1", "B3", "D4", "F#4", "A4")), ("Only", ("A1", "A3", "C#4", "E4", "A4")),
            ("Make", ("D2", "A3", "D4", "F#4", "A4"))]

# (effect, word, which of its occurrences, frames after it, gain in dB), after the draft's `scene.json`.
CUES = [("tick", "changes", 0, -2, 0), ("tick", "twice", 0, -2, 0), ("tick", "year.", 0, 2, 0),
        ("whoosh", "river", 0, 11, -12), ("bell", "France", 0, -2, -14), ("bell", "Spain.", 0, -2, -14),
        ("hit", "sixteen", 0, -2, -12), ("tick", "peace", 0, -6, 0), ("hit", "eighteen", 0, -2, -12),
        ("tick", "share", 0, -8, 0), ("whoosh", "February,", 0, 2, -12), ("hit", "February,", 0, -3, -12),
        ("whoosh", "August,", 0, 6, -12), ("hit", "August,", 0, -3, -12), ("hit", "soldiers.", 0, -8, -14),
        ("tick", "island", 1, -2, 0), ("tick", "Only", 0, -2, 0), ("tick", "country", 0, -8, -2),
        ("tick", "changes.", 0, 3, -2), ("hit", "Make", 0, -3, -9), ("bell", "Make", 0, -3, -12),
        ("tick", "story", 0, 4, 0), ("tick", "dot", 0, 0, 0)]


def main() -> None:
    """Write the bed and the cue sheet into the folder named on the command line."""
    said: dict[str, list[float]] = {}
    for word in json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")):
        said.setdefault(word["w"], []).append(word["s"])
    folder = Path(sys.argv[2])
    plucks, low, shaker = (np.zeros((round(LENGTH * RATE), 2)) for _ in range(3))
    starts = [said[word][0] for word, _ in SECTIONS]
    for number, ((_, chord), start, end) in enumerate(zip(SECTIONS, starts, [*starts[1:], LENGTH - 1.2])):
        synth.place(low, synth.sub(hz(chord[0]), min(end - start, 2.6), 0.01, 0.4), start, 0.4)
        order = (1, 3, 2, 4, 3, 2)
        for i in range(int((end - start - 0.05) / STEP) + 1):
            note = chord[order[i % len(order)]]
            synth.place(plucks, synth.pluck(hz(note), 1.1, 0.25 * (-1) ** i, 200 + i % 6), start + i * STEP,
                        0.6 if i == 0 else 0.38)
            if i % 2:
                synth.place(shaker, synth.hat(0.018, 60 + number), start + i * STEP, 0.18)
    for i, note in enumerate(("D3", "A3", "D4", "F#4", "A4")):
        synth.place(plucks, synth.pluck(hz(note), 2.0, 0.0, 300 + i), LENGTH - 1.2 + 0.02 * i, 0.4)
        # Held to the last frame, so a looping player does not run a silence into the first word.
        synth.place(plucks, synth.pad(hz(note), 1.2, 0.1, 0.1, 1800), LENGTH - 1.2, 0.14)
    bed = synth.room(plucks, 0.45, 0.12) + low + shaker
    soundfile.write(folder / "bed.flac", bed / np.abs(bed).max() * 0.5, RATE, subtype="PCM_16")
    cues = [{"effect": effect, "at": round(max(0.0, said[word][nth] + frames / 30), 3), "gain": gain}
            for effect, word, nth, frames, gain in CUES]
    (folder / "cues.json").write_text(json.dumps(cues), encoding="utf-8")


if __name__ == "__main__":
    main()
