# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V170's sound beside its voice, as `bed.wav`: an accordion's fishing tune that thins out under water, on `band.py`.

A plucked bass walks while the socks come up, one celesta note for each; below the sea only strings and a clarinet are
left; the count is eight harp notes up and eight down; the hug is the accordion again. The music steps back for words.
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
SCALE = ("C4", "D4", "E4", "G4", "A4", "C5", "D5", "E5")

band = Band(bpm=60, seed=170, room=0.3, loose=0.5)
n = int((L[5] - 0.2) / 0.5)
band.play("pizzicato", [(0.5 * i, 0.3, ("C2", "G2", "A2", "G2")[i % 4], 0.5) for i in range(n)], gain=-5)
band.play("accordion", [(0.0, L[2], ["C4", "E4"], 0.35), (L[2], L[5] - L[2] - 0.2, ["D4", "G4"], 0.4)], gain=-11, swell=0.3)
band.play("celesta", [(L[2] + 0.11 * i, 0.5, note, 0.5) for i, note in enumerate(SCALE[1:])], gain=-6)
band.play("strings", [(L[5], L[7] - L[5], ["A2", "E3", "C4"], 0.35)], gain=-9, swell=0.3)
band.play("clarinet", [(L[5] + 0.2, 0.8, "E4", 0.4), (L[5] + 1.1, 0.8, "D4", 0.4), (L[6] + 0.3, 1.2, "C4", 0.4)], gain=-8)
band.play("harp", [(L[8] + 0.14 * i, 0.9, note, 0.5) for i, note in enumerate(SCALE)], gain=-5)
band.play("harp", [(L[9] + 0.14 * i, 0.9, note, 0.5) for i, note in enumerate(SCALE[::-1])], gain=-5)
band.play("strings", [(L[10], L[12] - L[10], ["F3", "A3", "C4"], 0.35)], gain=-10, swell=0.3)
band.play("accordion", [(L[12], L[13] - L[12], ["C4", "E4", "G4"], 0.5)], gain=-8, swell=0.3)
band.play("celesta", [(L[13] + 0.5 * i, 0.6, ("E5", "G5", "A5", "G5")[i % 4], 0.35) for i in range(int((length - L[13] - 0.6) / 0.5))], gain=-8)
band.play("pizzicato", [(L[13] + 1.0 * i, 0.3, ("C2", "G2")[i % 2], 0.45) for i in range(int(length - L[13] - 0.5))], gain=-6)
music = band.render(length)

talking = np.zeros(len(music))
for w in words:
    talking[max(0, int((w["s"] - 0.12) * RATE)) : int((w["e"] + 0.12) * RATE)] = 1
total_of = np.concatenate([[0.0], np.cumsum(np.pad(talking, RATE // 10, mode="edge"))])
talking = ((total_of[RATE // 5 :] - total_of[: -(RATE // 5)]) / (RATE // 5))[: len(music)]

sounds = [(hit("ambi_drone", 1.4, 0.2), 0.0, -24), (hit("perc_bell", 1.5, 0.6), L[12] + 0.1, -20)]
total = mix(HERE / "bed.wav", music * 1.15, *sounds)
soundfile.write(HERE / "bed.wav", total * (1 - 0.6 * talking)[:, None], RATE, subtype="FLOAT")
# The renderer's ducking ends the music where the voice file ends, so the voice is padded to the film's length.
voice, voice_rate = soundfile.read(HERE / "voice.wav")
short = int(length * voice_rate) - len(voice)
if short > 0:
    soundfile.write(HERE / "voice.wav", np.concatenate([voice, np.zeros((short, *voice.shape[1:]))]), voice_rate)
