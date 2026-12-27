# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V120's sound beside its voice, as `bed.wav`: an easy holiday tune that expects a long flight and is cut short.

A nylon guitar and a marimba loll along until the wheels touch, where they stop on a bump; they start again for the
way back and are cut short a second time. A vibraphone chimes as a cabin does. The instruments are `band.py`'s
recordings and the objects Sonic Pi's samples. All of it steps back while a word is said.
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


touch = said("too") - 0.23

length = json.loads((HERE / "timing.json").read_text()).get("duration", words[-1]["e"]) + 1.6
band = Band(bpm=60, seed=120, room=0.3, loose=0.5)
band.play("vibraphone", [(0.02, 0.8, "E5", 0.45), (0.32, 1.2, "C5", 0.45), (touch, 1.0, "G5", 0.4),
                         (said("open"), 0.5, "C5", 0.45), (said("open") + 0.2, 1.8, "G5", 0.45)], pan=0.15, gain=-4)
walk, tune, chords = [], [], (("C3", "E3", "G3", "B3"), ("A2", "E3", "G3", "C4"), ("D3", "F3", "A3", "C4"), ("G2", "F3", "B3", "D4"))
melody = ("E5", "G5", "A5", "G5", "C5", "E5", "D5", "B4")
at, i = 0.5, 0
while at < said("open") - 0.3:
    if not touch - 0.05 <= at < said("luckily"):
        walk.append((at, 0.5, list(chords[(i // 4) % 4]) if i % 4 == 0 else chords[(i // 4) % 4][i % 4], 0.3))
        if i % 2 == 0:
            tune.append((at + 0.22, 0.4, melody[(i // 2) % len(melody)], 0.35))
    at, i = at + 0.42, i + 1
walk.append((said("open") + 0.3, length - said("open") - 0.3, ["C3", "G3", "C4", "E4"], 0.45))
band.play("nylon guitar", walk, pan=-0.25, gain=-3)
band.play("marimba", tune, pan=0.25, gain=-5)
band.play("cello", [(said("westray"), 2.2, "C3", 0.35), (said("shortest"), 1.8, "G2", 0.35)], swell=0.4)
music = band.render(length)

talking = np.zeros(len(music))
for w in words:
    talking[max(0, int((w["s"] - 0.12) * RATE)) : int((w["e"] + 0.12) * RATE)] = 1
talking = uniform_filter1d(talking, RATE // 5)
total = mix(
    HERE / "bed.wav",
    music * 1.6,
    (hit("perc_swoosh", 1.0, 0.5), 0.3, -16),
    (hit("perc_snap", 0.9, 0.3), said("pillow") + 0.1, -16),
    (hit("perc_snap", 1.2, 0.3), said("slippers") + 0.1, -15),
    (hit("perc_swash", 1.1, 0.5), said("sandwich") + 0.35, -17),
    (hit("perc_swash", 1.3, 0.5), touch - 0.45, -17),
    (hit("perc_swoosh", 1.4, 0.5), said("orkney"), -18),
    (hit("perc_swash", 0.7, 0.6), said("orkney") + 0.75, -13),
    (hit("drum_heavy_kick", 0.9, 0.6), touch, -12),
    (hit("drum_heavy_kick", 0.9, 0.6), said("open"), -13),
)
soundfile.write(HERE / "bed.wav", total * (1 - 0.45 * talking)[:, None], RATE, subtype="FLOAT")
# The renderer's ducking ends the music where the voice file ends, so the voice is padded to the film's length.
voice, voice_rate = soundfile.read(HERE / "voice.wav")
short = int(length * voice_rate) - len(voice)
if short > 0:
    soundfile.write(HERE / "voice.wav", np.concatenate([voice, np.zeros((short, *voice.shape[1:]))]), voice_rate)
