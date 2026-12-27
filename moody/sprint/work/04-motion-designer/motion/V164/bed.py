# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V164's sound beside its voice, as `bed.wav`: a waltz for a table on the water, on `band.py`'s instruments.

The accordion is hers and the celesta is the light's. The bass drops out while the chart searches, the celesta enters
with the light, and each course gets one glass. The music steps back while a word is said.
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

band = Band(bpm=60, seed=164, room=0.35, loose=0.5)
CHORDS = (["E3", "G3", "C4"], ["F3", "A3", "C4"], ["D3", "G3", "B3"], ["E3", "G3", "C4"])
BASS = ("C2", "F2", "G2", "C2")


def waltz(start: float, end: float, loud: float) -> None:
    """Three beats to a bar from `start` to `end`: a bass note, then two chords."""
    bars = int((end - start) / 1.2)
    band.play("pizzicato", [(start + 1.2 * i, 0.4, BASS[i % 4], loud) for i in range(bars)], gain=-4)
    band.play("accordion", [(start + 1.2 * i + 0.4 * k, 0.28, CHORDS[i % 4], loud * 0.7) for i in range(bars) for k in (1, 2)], gain=-10)


waltz(0.0, L[1], 0.6)
# The chart: one rising note for each distance.
band.play("clarinet", [(L[1], 1.6, "C4", 0.4), (L[2], 1.3, "E4", 0.45), (L[3], 1.6, "G4", 0.5)], gain=-6)
band.play("strings", [(L[3] + 0.9, L[5] - L[3] - 0.9, ["C3", "G3", "E4"], 0.35)], gain=-10, swell=0.3)
band.play("celesta", [(L[5] + 0.28 * i, 0.8, n, 0.5) for i, n in enumerate(("C5", "E5", "G5", "B5", "D6"))], gain=-4)
band.play("strings", [(L[6], L[9] - L[6], ["F3", "C4", "A4"], 0.35)], gain=-10, swell=0.3)
band.play("harp", [(L[6] + 0.9 + 0.12 * i, 1.4, n, 0.55) for i, n in enumerate(("C6", "G5", "E5", "C5"))], gain=-3)
waltz(L[10], L[15], 0.6)
band.play("celesta", [(L[i] + 0.1, 0.9, n, 0.5) for i, n in ((11, "E5"), (12, "G5"), (13, "A5"), (14, "C6"))], gain=-3)
waltz(L[15], length - 0.5, 0.45)
band.play("accordion", [(length - 0.8, 0.7, ["C4", "E4", "G4"], 0.5)], gain=-6)
music = band.render(length)

talking = np.zeros(len(music))
for w in words:
    talking[max(0, int((w["s"] - 0.12) * RATE)) : int((w["e"] + 0.12) * RATE)] = 1
total_of = np.concatenate([[0.0], np.cumsum(np.pad(talking, RATE // 10, mode="edge"))])
talking = ((total_of[RATE // 5 :] - total_of[: -(RATE // 5)]) / (RATE // 5))[: len(music)]

sounds = [(hit("ambi_drone", 1.4, 0.2), 0.0, -24), (hit("elec_ping", 1.0, 0.5), L[5], -20), (hit("perc_bell", 1.5, 0.6), L[14] + 0.6, -20)]
total = mix(HERE / "bed.wav", music * 1.15, *sounds)
soundfile.write(HERE / "bed.wav", total * (1 - 0.6 * talking)[:, None], RATE, subtype="FLOAT")
# The renderer's ducking ends the music where the voice file ends, so the voice is padded to the film's length.
voice, voice_rate = soundfile.read(HERE / "voice.wav")
short = int(length * voice_rate) - len(voice)
if short > 0:
    soundfile.write(HERE / "voice.wav", np.concatenate([voice, np.zeros((short, *voice.shape[1:]))]), voice_rate)
