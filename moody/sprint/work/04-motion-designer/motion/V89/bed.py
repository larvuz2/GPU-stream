# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V89's sound beside its voice, as `bed.wav`: a night walk along the years on recorded instruments and objects.

A harp walks, an oboe sings between the lines, pizzicato strings are the beetles' legs while they climb, and a low
conga and tambourine keep the pace (MuseScore General, MIT, played by `band.py`); struck and swept objects from Sonic
Pi's samples (CC0). Every event sits on the word the picture moves on, read from `voice.motion.json`.
"""

import json
import sys
from pathlib import Path

import numpy as np
import soundfile
from scipy.ndimage import uniform_filter1d

HERE = Path(__file__).parent
sys.path[:0] = [str(HERE.parents[1]), str(HERE)]

from band import RATE, Band, hit, mix  # noqa: E402
from layout import CUES  # noqa: E402

words = json.loads((HERE / "voice.motion.json").read_text())


def said(word: str, nth: int) -> float:
    """The second a word of the script starts."""
    return [w["s"] for w in words if w["w"].lower().strip(".,?!:") == word][nth]


at = {name: said(*value) for name, value in CUES.items()}
LENGTH = words[-1]["e"] + 1.6
BPM = 104
BEAT = 60 / BPM
band = Band(bpm=BPM, seed=89, room=0.5)

CHORDS = (["D3", "A3", "D4", "F4"], ["C3", "G3", "C4", "D#4"], ["A#2", "F3", "A#3", "D4"], ["A2", "E3", "A3", "C#4"])
TUNE = (("A4", "D5", "D#5"), ("D5", "C5", "A#4"), ("A4", "A#4", "D5"), ("C#5", "D5", "A4"))
harp, oboe, strings, low = [], [], [], []
bar = 0
while bar * 4 * BEAT < LENGTH - 1.6:
    beat, second = bar * 4, bar * 4 * BEAT
    chord = CHORDS[bar % 4]
    harp.extend((beat + k, 1.6, chord[(k + bar) % 4], 0.34) for k in range(4))
    low.append((beat, 3.5, chord[0].replace("3", "2"), 0.34))
    if second < at["up"] or second > at["home"]:
        oboe.extend((beat + 1 + k, 1.1, note, 0.3) for k, note in enumerate(TUNE[bar % 4]))
    else:
        strings.extend((beat + k / 2, 0.3, chord[1 + k % 3], 0.3 + 0.1 * (k % 2 == 0)) for k in range(8))
        band.drums([(beat, "low conga", 0.35), (beat + 1.5, "tambourine", 0.2), (beat + 2, "low conga", 0.3), (beat + 3, "tambourine", 0.2)], gain=-11)
    bar += 1
end = (LENGTH - 1.6) / BEAT
harp.extend((end + k * 0.12, 2.5, note, 0.45) for k, note in enumerate(("D3", "A3", "D4", "F#4", "A4", "D5")))
# The knots are counted on the harp: four steps up, then five down.
harp.extend(((at["four"] + 0.22 * k) / BEAT, 0.8, note, 0.6) for k, note in enumerate(("D5", "E5", "F#5", "A5")))
harp.extend(((at["five"] + 0.2 * k) / BEAT, 0.8, note, 0.6) for k, note in enumerate(("A4", "F#4", "E4", "D4", "A3")))
# One rendering for each part: the instrument set is loaded anew by every call.
band.play("harp", harp, gain=-6, pan=-0.2)
band.play("oboe", oboe, gain=-11, pan=0.25)
band.play("pizzicato", strings, gain=-9, pan=0.2)
band.play("cello", low, gain=-10, pan=0.0)

music = band.render(LENGTH)
talking = np.zeros(len(music))
for w in words:
    talking[max(0, int((w["s"] - 0.12) * RATE)) : int((w["e"] + 0.12) * RATE)] = 1
talking = uniform_filter1d(talking, RATE // 5)
total = mix(
    HERE / "bed.wav",
    music * 0.5,
    (hit("perc_swoosh", 0.7, 0.9), 0.05, -20),
    (hit("perc_snap", 0.6, 0.3), 2.2, -16),
    (hit("perc_snap", 1.4, 0.2), at["no"] + 0.3, -18),
    (hit("perc_snap", 1.6, 0.2), at["no"] + 0.45, -18),
    (hit("perc_swash", 1.4, 0.5), at["up"] - 0.1, -19),
    (hit("elec_triangle", 1.0, 0.8), at["up"] + 4.2, -20),
    (hit("perc_snap", 0.5, 0.4), at["up"] + 5.2, -17),
    (hit("elec_triangle", 1.3, 0.8), at["home"] + 0.12, -18),
    (hit("perc_swoosh", 1.1, 0.5), at["half"] - 1.0, -18),
    (hit("perc_snap", 0.8, 0.3), at["half"] - 0.2, -16),
    (hit("perc_swoosh", 0.9, 0.7), at["race"], -17),
)
soundfile.write(HERE / "bed.wav", total * (1 - 0.68 * talking)[:, None], RATE, subtype="FLOAT")
# The renderer's ducking ends the music where the voice file ends, so the voice is padded to the film's length.
voice, voice_rate = soundfile.read(HERE / "voice.wav")
short = int((words[-1]["e"] + 1.2) * voice_rate) - len(voice)
if short > 0:
    soundfile.write(HERE / "voice.wav", np.concatenate([voice, np.zeros((short, *voice.shape[1:]))]), voice_rate)
