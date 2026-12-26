# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V79's sound beside its voice, as `bed.wav`: a moving-day waltz on recorded instruments, and recorded objects.

An accordion and an upright bass for London, a clarinet that takes the tune for the voyage, and a nylon guitar in the
desert (MuseScore General, MIT, played by `band.py`); struck and swept objects from Sonic Pi's samples (CC0). Every
event sits on the word the picture moves on, read from `voice.motion.json`.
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
    return [w["s"] for w in words if w["w"].lower().strip(".,?!") == word][nth]


at = {name: said(*value) for name, value in CUES.items()}
LENGTH = words[-1]["e"] + 1.6
BPM = 132
BEAT = 60 / BPM
band = Band(bpm=BPM, seed=79, room=0.45)

# Three beats to a bar: the bass on one, the chord on two and three.
CHORDS = (("D2", ["F3", "A3", "D4"]), ("G2", ["G3", "A#3", "D4"]), ("A2", ["E3", "A3", "C#4"]), ("D2", ["F3", "A3", "D4"]))
MAJOR = (("D2", ["F#3", "A3", "D4"]), ("G2", ["G3", "B3", "D4"]), ("A2", ["E3", "A3", "C#4"]), ("D2", ["F#3", "A3", "D4"]))
TUNE = (("A4", "D5", "F5"), ("G5", "D5", "A#4"), ("A4", "C#5", "E5"), ("D5", "A4", "F4"))
GLAD = (("A4", "D5", "F#5"), ("G5", "B5", "D5"), ("E5", "C#5", "A4"), ("D5", "F#5", "A5"))

parts: dict = {}


def part(who: str, gain: float, pan: float) -> list:
    """The notes of one instrument at one level and place."""
    return parts.setdefault((who, gain, pan), [])


bar = 0
while bar * 3 * BEAT < LENGTH - 1.4:
    second, beat = bar * 3 * BEAT, bar * 3
    glad = second >= at["an"]
    root, chord = (MAJOR if glad else CHORDS)[bar % 4]
    part("upright bass", -4, 0.0).append((beat, 1.4, root, 0.5))
    part("accordion" if second < at["sailed"] else "nylon guitar", -10, -0.25).extend([(beat + 1, 0.7, chord, 0.22), (beat + 2, 0.7, chord, 0.18)])
    if bar % 2 == 0 or second >= at["sailed"]:
        lead = "clarinet" if at["sailed"] - 0.3 <= second < at["no"] else "accordion"
        notes = (GLAD if glad else TUNE)[bar % 4]
        part(lead, -7, 0.25).extend((beat + k, 0.9, note, 0.36) for k, note in enumerate(notes))
    if at["every"] <= second < at["in"]:
        band.drums([(beat + 1, "shaker", 0.25), (beat + 2, "shaker", 0.2)], gain=-12)
    bar += 1
end = (LENGTH - 1.4) / BEAT
part("accordion", -6, 0.0).append((end, 2.5, ["D4", "F#4", "A4", "D5"], 0.45))
part("upright bass", -3, 0.0).append((end, 2, "D2", 0.6))
# One rendering for each part: the instrument set is loaded anew by every call.
for (who, gain, pan), notes in parts.items():
    band.play(who, notes, gain=gain, pan=pan)


music = band.render(LENGTH)
talking = np.zeros(len(music))
for w in words:
    talking[max(0, int((w["s"] - 0.12) * RATE)) : int((w["e"] + 0.12) * RATE)] = 1
talking = uniform_filter1d(talking, RATE // 5)
total = mix(
    HERE / "bed.wav",
    music * 0.5,
    (hit("perc_swoosh", 0.8, 0.8), 0.05, -18),
    (hit("perc_snap", 0.6, 0.3), at["it"] + 1.0, -14),
    (hit("perc_swash", 0.6, 0.8), at["which"] + 1.3, -21),
    (hit("perc_snap", 0.9, 0.3), at["so"] + 0.35, -18),
    (hit("perc_swoosh", 1.0, 0.5), at["an"] - 0.2, -17),
    *[(hit("perc_snap", 1.5 + 0.08 * i, 0.15), at["every"] + 0.14 + 0.17 * i, -20) for i in range(6)],
    (hit("perc_swash", 1.2, 0.5), at["sailed"] - 0.2, -18),
    (hit("perc_swoosh", 1.2, 0.5), at["and"] - 0.2, -17),
    (hit("perc_snap", 0.55, 0.4), at["in"] + 1.45, -17),
    (hit("perc_swash", 1.5, 0.7), at["in"] + 1.6, -17),
)
soundfile.write(HERE / "bed.wav", total * (1 - 0.68 * talking)[:, None], RATE, subtype="FLOAT")
