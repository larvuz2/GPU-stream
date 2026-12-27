# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V156's sound beside its voice, as `bed.wav`: a small tune on `band.py`'s instruments for two who learn one bird.

A clarinet is hers and a bassoon is his; alone each gets half a phrase, and once the thumbs hook they play it
together over strings. The saw is heard in the morning, never seen. The music steps back while a word is said.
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
length = words[-1]["e"] + 1.0 + 0.4


def at(name: str, nth: int = 0) -> float:
    """When the `nth` saying of `name` starts."""
    return [w["s"] for w in words if w["w"].strip(".,;:!?").lower() == name][nth]


band = Band(bpm=60, seed=156, room=0.35, loose=0.5)
tune = ("G4", "C5", "D5", "E5", "D5", "C5", "A4", "B4")


def play(name: str, start: float, end: float, loud: float, pan: float, octave: int = 0, gain: float = -5) -> None:
    """The tune on `name` from `start` to `end`, one note each 0.3 s."""
    notes = [(start + 0.3 * i, 0.34, tune[i % 8][:-1] + str(int(tune[i % 8][-1]) + octave), loud) for i in range(int((end - start) / 0.3))]
    band.play(name, notes, pan=pan, gain=gain)


play("clarinet", 0.0, 1.2, 0.55, -0.2)
play("clarinet", L[1] + 0.1, L[2], 0.45, -0.2)
play("bassoon", L[3] + 0.3, L[3] + 1.6, 0.45, 0.25, -2)
play("clarinet", at("two"), L[8] - 0.2, 0.55, -0.25)
play("bassoon", at("two"), L[8] - 0.2, 0.45, 0.25, -2)
play("clarinet", L[9], at("lets"), 0.5, -0.2)
play("bassoon", L[11], L[12] - 0.2, 0.4, 0.25, -2)
play("clarinet", L[12] + 0.4, length - 1.0, 0.5, -0.25)
play("bassoon", L[13], length - 1.0, 0.4, 0.25, -2)
for a, b in ((at("two"), L[8] - 0.2), (L[12] + 0.6, length - 0.6)):
    band.play("strings", [(a, b - a, ["C3", "G3", "E4"], 0.35)], gain=-9, swell=0.3)
band.play("pizzicato", [(t, 0.3, "C3", 0.5) for t in np.arange(at("they"), L[8] - 0.3, 0.6)], gain=-4)
band.play("harp", [(at("thumb") + 0.35 + 0.1 * i, 1.4, n, 0.55) for i, n in enumerate(("C4", "E4", "G4", "C5"))], gain=-3)
band.play("celesta", [(L[7] + i * (L[8] - L[7]) / 3, 0.7, n, 0.5) for i, n in enumerate(("E5", "G5", "C6"))], gain=-4)
band.play("accordion", [(length - 1.0, 0.8, ["C4", "E4", "G4"], 0.5)], gain=-6)
music = band.render(length)

talking = np.zeros(len(music))
for w in words:
    talking[max(0, int((w["s"] - 0.12) * RATE)) : int((w["e"] + 0.12) * RATE)] = 1
total_of = np.concatenate([[0.0], np.cumsum(np.pad(talking, RATE // 10, mode="edge"))])
talking = ((total_of[RATE // 5 :] - total_of[: -(RATE // 5)]) / (RATE // 5))[: len(music)]

sounds = [(hit("perc_snap", 1.2, 0.2), 1.75, -16), (hit("perc_bell", 1.5, 0.6), at("two"), -22)]
# The saw: four short strokes of a scraped sample as the morning comes.
sounds += [(hit("vinyl_scratch", 0.9, 0.3), L[8] - 0.55 + 0.28 * i, -18) for i in range(4)]
total = mix(HERE / "bed.wav", music * 1.15, *sounds)
soundfile.write(HERE / "bed.wav", total * (1 - 0.6 * talking)[:, None], RATE, subtype="FLOAT")
# The renderer's ducking ends the music where the voice file ends, so the voice is padded to the film's length.
voice, voice_rate = soundfile.read(HERE / "voice.wav")
short = int(length * voice_rate) - len(voice)
if short > 0:
    soundfile.write(HERE / "voice.wav", np.concatenate([voice, np.zeros((short, *voice.shape[1:]))]), voice_rate)
