# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V15's bed and cue sheet, both timed by the voice's words, as the picture is.

    /opt/moody-tools/bin/python v15.py voice.motion.json FOLDER

A case file in D minor: a slow heartbeat in the bass under a held chord and a sparse plucked figure that changes
chord with each new piece of evidence, all of it stopping under "he never said where". Each pin and string the
draft's `scene.json` puts on the board gets a small sound, each camera move a pass-by, and the stamp a short,
dry thud that is over before the next word. Writes `bed.flac` and `cues.json`.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import soundfile
import synth
from synth import RATE, hz

LENGTH = 29.633333

# The word each piece of evidence starts on, and its chord from the bass up.
SECTIONS = [("the", ("D2", "A3", "D4", "F4")), ("it", ("Bb1", "F3", "A3", "D4")), ("then", ("G1", "G3", "Bb3", "D4")),
            ("signed", ("A1", "A3", "C#4", "E4")), ("months", ("Bb1", "F3", "A3", "D4")),
            ("today", ("G1", "G3", "Bb3", "E4")), ("who", ("A1", "A3", "D4", "E4")),
            ("build", ("D2", "A3", "D4", "F4"))]

# (effect, word, which of its occurrences, frames after it, gain in dB), after the draft's `scene.json`.
CUES = [("tick", "painted", 0, -4, 0), ("tick", "painted", 0, 4, -4), ("whoosh", "painted", 0, 0, -16),
        ("whoosh", "then", 0, 6, -15), ("hit", "then", 0, 2, -16), ("tick", "demanded", 0, 4, -2),
        ("tick", "signed", 0, -4, 0), ("tick", "signed", 0, 4, -4), ("whoosh", "months", 0, 8, -15),
        ("hit", "months", 0, 4, -16), ("tick", "named", 0, 0, -4), ("tick", "reportedly", 0, -4, 0),
        ("tick", "reportedly", 0, 4, -4), ("whoosh", "today", 0, 0, -15), ("tick", "today", 0, -4, 0),
        ("whoosh", "who", 0, 7, -15), ("stamp", "nobody", 0, -2, -6), ("bell", "build", 0, -3, -12),
        ("stamp", "build", 0, -3, -12)]


def main() -> None:
    """Write the bed and the cue sheet into the folder named on the command line."""
    said: dict[str, list[float]] = {}
    for word in json.loads(Path(sys.argv[1]).read_text(encoding="utf-8")):
        said.setdefault(word["w"].lower().strip(".,?!:;"), []).append(word["s"])
    folder = Path(sys.argv[2])
    figure, low, held = (np.zeros((round(LENGTH * RATE), 2)) for _ in range(3))
    starts = [said[word][0] for word, _ in SECTIONS]
    for (_, chord), start, end in zip(SECTIONS, starts, [*starts[1:], LENGTH]):
        for note in chord[1:]:
            synth.place(held, synth.pad(hz(note), end - start + 0.5, 0.4, 0.6, 1100), start, 0.16)
        for i in range(int((end - start - 0.1) / 0.4) + 1):
            if i % 4 != 3:
                synth.place(figure, synth.pluck(hz(chord[(1, 3, 2)[i % 3]]), 0.9, 0.25 * (-1) ** i, 500 + i % 5),
                            start + i * 0.4, 0.45)
        for i in range(int((end - start - 0.3) / 0.8) + 1):
            synth.place(low, synth.sub(hz(chord[0]), 0.3, 0.005, 0.15), start + i * 0.8, 0.5)
            synth.place(low, synth.sub(hz(chord[0]), 0.22, 0.005, 0.12), start + i * 0.8 + 0.22, 0.3)
    bed = synth.room(figure + held, 0.65, 0.18) + low
    # The line that ends the trail is left alone: everything stops just before it and returns with "today".
    silent = slice(round((said["he"][1] - 0.15) * RATE), round((said["today"][0] - 0.05) * RATE))
    bed[silent] *= 0.04
    soundfile.write(folder / "bed.flac", bed / np.abs(bed).max() * 0.5, RATE, subtype="PCM_16")
    cues = [{"effect": effect, "at": round(max(0.0, said[word][nth] + frames / 30), 3), "gain": gain}
            for effect, word, nth, frames, gain in CUES]
    (folder / "cues.json").write_text(json.dumps(cues), encoding="utf-8")


if __name__ == "__main__":
    main()
