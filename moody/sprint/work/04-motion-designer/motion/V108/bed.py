# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V108's sound beside its voice, as `bed.wav`: the Sound designer's bed, stretched to the picture, and recorded paper.

`v108bed.py` is the Sound designer's, copied here; its four turns are given this film's own seconds. The objects are
from Sonic Pi's samples (CC0), one for each page that leaves, lands, or falls. Both step back while a word is said.
"""

import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile
from scipy.ndimage import uniform_filter1d

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parents[1]))

from band import RATE, hit, mix  # noqa: E402

words = json.loads((HERE / "voice.motion.json").read_text())


def said(word: str, nth: int = 0) -> float:
    """The second a word of the script starts."""
    return [w["s"] for w in words if w["w"].lower().strip(".,?!") == word][nth]


length = words[-1]["e"] + 1.2
times = [said("but"), said("it"), said("in", 1), said("which"), length]
subprocess.run([sys.executable, str(HERE / "sound" / "v108bed.py"), str(HERE.parents[1]), str(HERE / "music.wav"), *map(str, times)], check=True)
music, rate = soundfile.read(HERE / "music.wav")
assert rate == RATE
music = music * 10 ** (1 / 20) * 1.5
talking = np.zeros(len(music))
for w in words:
    talking[max(0, int((w["s"] - 0.12) * RATE)) : int((w["e"] + 0.12) * RATE)] = 1
talking = uniform_filter1d(talking, RATE // 5)
total = mix(
    HERE / "bed.wav",
    music,
    (hit("perc_swash", 0.8, 0.7), 0.15, -12),
    (hit("perc_swoosh", 1.0, 0.5), said("in") - 0.25, -17),
    (hit("perc_swash", 1.3, 0.4), said("woke") - 0.05, -15),
    (hit("perc_swoosh", 1.2, 0.5), said("it") - 0.25, -17),
    (hit("perc_swash", 0.7, 0.9), said("changed") + 1.15, -15),
    (hit("perc_swoosh", 1.0, 0.5), said("in", 1) - 0.25, -17),
    (hit("perc_snap", 1.4, 0.2), said("lived") - 0.1, -17),
    (hit("perc_snap", 1.2, 0.2), said("twice") - 0.25, -15),
    (hit("perc_swoosh", 1.2, 0.5), said("twenty", 1) - 0.25, -17),
    (hit("perc_snap", 0.9, 0.3), said("which"), -15),
)
soundfile.write(HERE / "bed.wav", total * (1 - 0.45 * talking)[:, None], RATE, subtype="FLOAT")
(HERE / "music.wav").unlink()
# The renderer's ducking ends the music where the voice file ends, so the voice is padded to the film's length.
voice, voice_rate = soundfile.read(HERE / "voice.wav")
short = int(length * voice_rate) - len(voice)
if short > 0:
    soundfile.write(HERE / "voice.wav", np.concatenate([voice, np.zeros((short, *voice.shape[1:]))]), voice_rate)
