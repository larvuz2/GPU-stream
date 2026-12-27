# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V116's sound beside its voice, as `bed.wav`: a teetering marimba that becomes an elephant's walk home.

Short high notes totter while the walker does; a low cello answers each bow of the hill and holds its breath at the
eye; then a nylon guitar and the cello walk in an easy two until the end. The instruments are `band.py`'s recordings
and the objects Sonic Pi's samples. All of it steps back while a word is said.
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


length = json.loads((HERE / "timing.json").read_text()).get("duration", words[-1]["e"]) + 1.6
wake, stand = said("hills") + 1.5, said("oh") + 0.8
band = Band(bpm=60, seed=116, room=0.35, loose=0.5)
totter, walk, low = [], [], [(said("the"), 0.9, "D2", 0.55), (said("hills"), 1.2, "C2", 0.5), (wake, 2.0, "G1", 0.45)]
at, i = 0.02, 0
while at < wake - 0.2:
    totter.append((at, 0.25, ("E5", "F5", "E5", "D5", "G5", "E5")[i % 6], 0.35))
    at, i = at + (0.36 if i % 2 else 0.5), i + 1
at, i = stand + 0.8, 0
while at < length - 1.2:
    walk.append((at, 0.6, ("C3", "G3", "E3", "G3", "F3", "C4", "G3", "D4")[i % 8], 0.4))
    if i % 2 == 0:
        low.append((at, 0.9, ("C2", "C2", "F2", "G2")[(i // 2) % 4], 0.4))
    if i % 4 == 2:
        totter.append((at + 0.3, 0.5, ("E5", "G5", "A5", "G5")[(i // 4) % 4], 0.3))
    at, i = at + 0.6, i + 1
walk.append((at, length - at, ["C3", "G3", "C4", "E4"], 0.45))
band.play("marimba", totter, pan=0.2, gain=-4)
band.play("nylon guitar", walk, pan=-0.2, gain=-3)
band.play("cello", low, swell=0.3, gain=-2)
band.play("vibraphone", [(wake, 1.5, "B5", 0.5), (said("open"), 1.8, "G5", 0.45)], gain=-5)
music = band.render(length)

talking = np.zeros(len(music))
for w in words:
    talking[max(0, int((w["s"] - 0.12) * RATE)) : int((w["e"] + 0.12) * RATE)] = 1
talking = uniform_filter1d(talking, RATE // 5)
steps = [(hit("drum_heavy_kick", 0.7, 0.5), stand + 1.0 + 0.65 * k, -19) for k in range(int((length - stand - 2.2) / 0.65))]
total = mix(
    HERE / "bed.wav",
    music * 1.6,
    (hit("perc_snap", 0.6, 0.4), stand + 0.3, -13),
    (hit("perc_swoosh", 0.8, 0.7), stand + 0.35, -15),
    *steps,
)
soundfile.write(HERE / "bed.wav", total * (1 - 0.45 * talking)[:, None], RATE, subtype="FLOAT")
# The renderer's ducking ends the music where the voice file ends, so the voice is padded to the film's length.
voice, voice_rate = soundfile.read(HERE / "voice.wav")
short = int(length * voice_rate) - len(voice)
if short > 0:
    soundfile.write(HERE / "voice.wav", np.concatenate([voice, np.zeros((short, *voice.shape[1:]))]), voice_rate)
