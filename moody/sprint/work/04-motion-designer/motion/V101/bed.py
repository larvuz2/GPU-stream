# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V101's sound beside its voice, as `bed.wav`: the walker's tune, a high note on every hill and a low one in every valley.

A marimba sounds each month as the walker lands on it, so the rule is heard as well as seen; a nylon guitar walks
underneath, and stops while February swallows the walker. The instruments are `band.py`'s recordings and the objects
Sonic Pi's samples. All of it steps back while a word is said.
"""

import json
import sys
from pathlib import Path

import numpy as np
import soundfile
from scipy.ndimage import uniform_filter1d

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parents[1]))

from band import RATE, Band, hit, mix  # noqa: E402

words = json.loads((HERE / "voice.motion.json").read_text())


def said(word: str, nth: int = 0) -> float:
    """The second a word of the script starts."""
    return [w["s"] for w in words if w["w"].lower().strip(".,?!:") == word][nth]


length = 27.0
landings = [said("january"), said("february"), said("march"), said("april", 1), said("may"), said("june"), said("july"),
            said("august"), said("down"), said("up"), said("down", 1), said("up", 1)]
notes = ["C5", "D4", "E5", "F4", "G5", "A4", "A5", "A5", "B4", "C6", "D5", "E6"]

band = Band(bpm=60, seed=101, room=0.35, loose=0.5)
tune = [(max(0.0, at), 0.5, note, 0.62) for at, note in zip(landings, notes)]
tune += [(0.05, 0.3, "C5", 0.4), (said("ask"), 0.4, "G5", 0.35), (said("so") + 0.75, 0.6, "F4", 0.6), (said("thirty"), 0.8, "A4", 0.6)]
tune += [(said("open") + 0.17 * i, 0.6 if i < 3 else 2.2, n, 0.45) for i, n in enumerate(("C5", "E5", "G5", "C6"))]
band.play("marimba", tune, pan=0.2, gain=-2)
walk, chords = [], (("C3", "G3", "E4"), ("A2", "E3", "C4"), ("F2", "C3", "A3"), ("G2", "D3", "B3"))
at, i = said("two"), 0
while at < said("open") - 0.6:
    if not said("sinks") - 0.2 < at < said("march") - 0.3:
        walk.append((at, 0.8, chords[(i // 3) % 4][i % 3], 0.34 * (1.2, 0.85, 0.95)[i % 3]))
    at, i = at + 0.46, i + 1
walk.append((said("open"), length - said("open") + 0.3, ["C3", "G3", "C4", "E4"], 0.45))
band.play("nylon guitar", walk, pan=-0.25, gain=-3)
band.play("cello", [(said("sinks"), 1.0, "D2", 0.45)], pan=-0.1, swell=0.4)
music = band.render(length)

talking = np.zeros(len(music))
for w in words:
    talking[max(0, int((w["s"] - 0.12) * RATE)) : int((w["e"] + 0.12) * RATE)] = 1
talking = uniform_filter1d(talking, RATE // 5)
total = mix(
    HERE / "bed.wav",
    music * 1.6,
    (hit("perc_swoosh", 1.0, 0.5), 1.15, -18),
    (hit("perc_snap", 0.8, 0.3), said("side") + 0.05, -14),
    (hit("perc_swash", 0.8, 0.6), said("sinks"), -16),
    (hit("perc_snap", 1.3, 0.3), said("august") - 0.1, -16),
    (hit("perc_swoosh", 1.2, 0.5), said("so") + 0.1, -18),
    (hit("perc_snap", 0.9, 0.3), said("birthday") + 0.1, -16),
)
soundfile.write(HERE / "bed.wav", total * (1 - 0.45 * talking)[:, None], RATE, subtype="FLOAT")
# The renderer's ducking ends the music where the voice file ends, so the voice is padded to the film's length.
voice, voice_rate = soundfile.read(HERE / "voice.wav")
short = int(length * voice_rate) - len(voice)
if short > 0:
    soundfile.write(HERE / "voice.wav", np.concatenate([voice, np.zeros((short, *voice.shape[1:]))]), voice_rate)
