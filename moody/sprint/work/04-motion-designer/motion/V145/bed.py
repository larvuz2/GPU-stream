# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V145's sound beside its voice, as `bed.wav`: a small waltz on `band.py`'s instruments that stops with the shells.

Three beats to the bar while something turns, silence where both eggs are held, and the clarinet alone for the raw
one starting again. The music steps back while a word is said.
"""

import json
import sys
from pathlib import Path

import numpy as np
import soundfile

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parents[1]))

from band import RATE, Band, hit, mix  # noqa: E402

cues = json.loads((HERE / "cues.json").read_text())
words, lines = cues["words"], cues["lines"]
length = words[-1]["e"] + 1.4 + 0.4


def at(name: str, nth: int = 0) -> float:
    """When the `nth` saying of `name` starts."""
    return [w["s"] for w in words if w["w"].strip(".,;:!?").lower() == name][nth]


def waltz(start: float, end: float, root: int = 0) -> tuple[list, list]:
    """The low notes and the answering chords of a waltz from `start` to `end`."""
    low, high = [], []
    for i in range(int((end - start) / 0.28)):
        t = start + 0.28 * i
        if i % 3 == 0:
            low.append((t, 0.25, ("C3", "G2")[(i // 3 + root) % 2], 0.6))
        else:
            high.append((t, 0.16, (["E4", "G4"], ["D4", "F4"])[(i // 3 + root) % 2], 0.4))
    return low, high


band = Band(bpm=60, seed=145, room=0.3, loose=0.5)
for a, b, r in ((0.0, at("stop"), 0), (lines[4], at("stop", 1), 1), (lines[6], at("stopped"), 0), (lines[11], length - 1.0, 0)):
    low, high = waltz(a, b, r)
    band.play("pizzicato", low, gain=-3)
    band.play("accordion", high, pan=0.2, gain=-8)
tune = ("E5", "G5", "C6", "B5", "G5", "A5", "F5", "D5")
for a, b, loud in ((at("one"), lines[4] - 0.3, 0.5), (lines[8], lines[10] - 0.2, 0.55), (lines[11] + 0.3, length - 1.2, 0.5)):
    band.play("clarinet", [(a + 0.28 * i, 0.26, tune[i % 8], loud) for i in range(int((b - a) / 0.28))], pan=-0.2, gain=-5)
band.play("celesta", [(at("why") + 0.2 * i, 0.6, n, 0.45) for i, n in enumerate(("C6", "F#5", "B5"))], gain=-4)
band.play("harp", [(at("pushes") + 0.1 * i, 1.4, n, 0.5) for i, n in enumerate(("C4", "E4", "G4", "C5"))], gain=-3)
band.play("bassoon", [(lines[10] + 0.75, 0.5, "G3", 0.55), (at("weaker") + 0.55, 0.6, "D3", 0.4)], gain=-3)
band.play("accordion", [(length - 1.0, 0.8, ["C4", "E4", "G4"], 0.5)], gain=-5)
music = band.render(length)

talking = np.zeros(len(music))
for w in words:
    talking[max(0, int((w["s"] - 0.12) * RATE)) : int((w["e"] + 0.12) * RATE)] = 1
total_of = np.concatenate([[0.0], np.cumsum(np.pad(talking, RATE // 10, mode="edge"))])
talking = ((total_of[RATE // 5 :] - total_of[: -(RATE // 5)]) / (RATE // 5))[: len(music)]

taps = [at("stop"), at("stop", 1), at("stopped"), lines[10] + 0.25, at("weaker") + 0.1]
total = mix(HERE / "bed.wav", music * 1.15, *[(hit("perc_snap", 1.2, 0.2), t, -20) for t in taps], (hit("perc_bell", 1.5, 0.6), at("one"), -22))
soundfile.write(HERE / "bed.wav", total * (1 - 0.6 * talking)[:, None], RATE, subtype="FLOAT")
# The renderer's ducking ends the music where the voice file ends, so the voice is padded to the film's length.
voice, voice_rate = soundfile.read(HERE / "voice.wav")
short = int(length * voice_rate) - len(voice)
if short > 0:
    soundfile.write(HERE / "voice.wav", np.concatenate([voice, np.zeros((short, *voice.shape[1:]))]), voice_rate)
