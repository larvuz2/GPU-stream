# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V167's sound beside its voice, as `bed.wav`: a squabble for two instruments that ends as a lullaby, on `band.py`.

The bassoon is his and the clarinet is hers; they answer each other while the two disagree. The girl's wait is a
music box, the two hands get one high and one low note, and the soak slows into harp chords, one for each hour.
The music steps back while a word is said.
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
words, L = cues["words"], cues["lines"]
length = words[-1]["e"] + 0.8 + 0.4

band = Band(bpm=60, seed=167, room=0.3, loose=0.5)


def squabble(start: float, end: float, loud: float) -> None:
    """His bassoon and her clarinet in turns from `start` to `end`, over plucked bass."""
    n = int((end - start) / 0.5)
    band.play("pizzicato", [(start + 0.5 * i, 0.3, ("C2", "G2")[i % 2], loud) for i in range(n)], gain=-5)
    band.play("bassoon", [(start + 1.0 * i, 0.4, ("C3", "E3", "D3", "G2")[i % 4], loud) for i in range(int((end - start)))], gain=-7)
    band.play("clarinet", [(start + 0.5 + 1.0 * i, 0.4, ("G4", "B4", "A4", "D5")[i % 4], loud) for i in range(int(end - start - 0.5))], gain=-8)


squabble(0.0, L[6], 0.55)
band.play("celesta", [(L[6] + 0.45 * i, 0.9, n, 0.45) for i, n in enumerate(("E5", "G5", "C6", "G5", "E5", "A5", "C6", "A5", "F5"))], gain=-5)
band.play("strings", [(L[6], L[9] - L[6], ["C3", "G3"], 0.3)], gain=-11, swell=0.3)
band.play("clarinet", [(L[10], 0.6, "E5", 0.55)], gain=-5)
band.play("bassoon", [(L[11], 0.6, "C3", 0.55)], gain=-5)
band.play("strings", [(L[12], L[13] - L[12] + 0.5, ["F3", "A3", "C4"], 0.4)], gain=-9, swell=0.3)
band.play("harp", [(L[13] + 0.09 * i, 1.2, n, 0.55) for i, n in enumerate(("C4", "E4", "G4", "C5", "E5", "G5"))], gain=-4)
for k, chord in enumerate((("C3", "E4", "G4"), ("A2", "E4", "A4"), ("F2", "F4", "A4"))):
    band.play("harp", [(L[14 + k] + 0.08 * i, 1.6, n, 0.5 - 0.08 * k) for i, n in enumerate(chord)], gain=-4)
band.play("celesta", [(L[17] + 0.55, 0.5, "B5", 0.55), (L[17] + 0.7, 0.8, "F5", 0.5)], gain=-4)
squabble(L[18], L[20] - 0.2, 0.4)
band.play("accordion", [(L[20] + 0.6, length - L[20] - 0.9, ["C4", "E4", "G4"], 0.4)], gain=-9, swell=0.3)
music = band.render(length)

talking = np.zeros(len(music))
for w in words:
    talking[max(0, int((w["s"] - 0.12) * RATE)) : int((w["e"] + 0.12) * RATE)] = 1
total_of = np.concatenate([[0.0], np.cumsum(np.pad(talking, RATE // 10, mode="edge"))])
talking = ((total_of[RATE // 5 :] - total_of[: -(RATE // 5)]) / (RATE // 5))[: len(music)]

sounds = [(hit("ambi_drone", 1.4, 0.2), 0.0, -24), (hit("perc_bell", 1.5, 0.6), L[20] + 0.1, -18)]
total = mix(HERE / "bed.wav", music * 1.15, *sounds)
soundfile.write(HERE / "bed.wav", total * (1 - 0.6 * talking)[:, None], RATE, subtype="FLOAT")
# The renderer's ducking ends the music where the voice file ends, so the voice is padded to the film's length.
voice, voice_rate = soundfile.read(HERE / "voice.wav")
short = int(length * voice_rate) - len(voice)
if short > 0:
    soundfile.write(HERE / "voice.wav", np.concatenate([voice, np.zeros((short, *voice.shape[1:]))]), voice_rate)
