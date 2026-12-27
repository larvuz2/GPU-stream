# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V106's sound beside its voice, as `bed.wav`: a walking tune that goes round twice, snips, and a longer reprise.

A pizzicato walk and a clarinet carry the painter round; the celesta asks when the white side turns up, a harp
answers when all is red, the snips are Sonic Pi's samples, and the second tune is the first at half the pace, for a
ring twice as long. The instruments are `band.py`'s recordings. The music steps back while a word is said.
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
length = words[-1]["e"] + 1.4 + 0.4
TUNE = ("C4", "E4", "G4", "A4", "G4", "E4", "F4", "D4")

band = Band(bpm=60, seed=106, room=0.3, loose=0.5)
band.play("celesta", [(0.4 + 0.3 * i, 0.5, n, 0.35) for i, n in enumerate(("G5", "B5", "D6", "C6"))], pan=0.3, gain=-5)
band.play("pizzicato", [(0.05 + 0.45 * i, 0.3, ("C3", "G3")[i % 2], 0.45) for i in range(13)], gain=-3)
band.play("clarinet", [(2.95 + 0.4 * i, 0.36, TUNE[i % 8], 0.45) for i in range(8)], pan=-0.25, gain=-5)
# The white side: the walk stops, and one little question.
band.play("celesta", [(6.3, 0.5, "E5", 0.5), (6.65, 0.5, "F#5", 0.5), (7.0, 1.2, "B5", 0.55)], pan=0.25, gain=-3)
band.play("bassoon", [(7.4, 0.5, "F#2", 0.45), (8.0, 0.6, "G2", 0.45)], gain=-5)
band.play("pizzicato", [(8.65 + 0.2 * i, 0.18, 48 + 2 * i, 0.5) for i in range(8)], gain=-2)
band.play("harp", [(10.25 + 0.06 * i, 1.6, n, 0.5) for i, n in enumerate(("C3", "G3", "C4", "E4", "G4", "C5", "E5"))], gain=-3)
band.play("french horn", [(10.3, 1.4, "G3", 0.4)], gain=-7)
band.play("tremolo strings", [(12.2, 1.9, ["D3", "F3", "Ab3"], 0.4)], swell=0.6, gain=-6)
band.play("xylophone", [(13.6, 0.2, "C5", 0.5), (13.85, 0.2, "C5", 0.5)], pan=0.3, gain=-5)
band.play("harp", [(14.45 + 0.09 * i, 1.6, n, 0.5) for i, n in enumerate(("F3", "A3", "C4", "F4", "A4", "C5", "F5", "A5"))], gain=-3)
# The making: a plain count to work by, and a harp as the new ring falls open.
band.play("pizzicato", [(16.5 + 0.4 * i, 0.3, ("C3", "E3", "G3", "E3")[i % 4], 0.45) for i in range(10)], gain=-4)
band.play("celesta", [(17.85, 0.5, "E5", 0.45), (18.25, 0.6, "B5", 0.45)], pan=0.3, gain=-4)
band.play("harp", [(20.85 + 0.09 * i, 1.6, n, 0.45) for i, n in enumerate(("F3", "A3", "C4", "F4", "A4", "C5"))], gain=-4)
band.play("pizzicato", [(21.3 + 0.5 * i, 0.35, ("C3", "G3", "F3", "G3")[i % 4], 0.4) for i in range(int((length - 22.1) / 0.5))], gain=-4)
band.play("clarinet", [(21.3 + 0.8 * i, 0.74, TUNE[i % 8], 0.4) for i in range(int((length - 22.4) / 0.8))], pan=-0.25, gain=-6)
band.play("celesta", [(length - 1.3, 1.2, "C6", 0.45)], gain=-4)
music = band.render(length)

talking = np.zeros(len(music))
for w in words:
    talking[max(0, int((w["s"] - 0.12) * RATE)) : int((w["e"] + 0.12) * RATE)] = 1
talking = uniform_filter1d(talking, RATE // 5)

total = mix(
    HERE / "bed.wav",
    music * 1.15,
    (hit("perc_snap", 1.0, 0.2), 0.02, -14),
    (hit("perc_swoosh", 1.1, 0.5), 1.35, -17),
    (hit("perc_snap2", 0.9, 0.3), 2.35, -15),
    (hit("perc_swoosh", 1.0, 0.5), 2.9, -16),
    *[(hit("perc_snap", 1.3, 0.15), 12.3 + 0.37 * i, -10) for i in range(5)],
    (hit("perc_swoosh", 0.8, 0.8), 14.35, -13),
    (hit("perc_swoosh", 1.2, 0.4), 17.55, -15),
    (hit("perc_snap", 0.9, 0.25), 18.8, -11),
    *[(hit("perc_snap", 1.3, 0.15), 19.65 + 0.33 * i, -11) for i in range(4)],
    (hit("perc_swoosh", 0.8, 0.8), 20.85, -14),
    (hit("drum_tom_lo_soft", 1.2, 0.4), 22.9, -10),
    (hit("perc_bell", 1.5, 0.7), length - 1.3, -22),
)
soundfile.write(HERE / "bed.wav", total * (1 - 0.6 * talking)[:, None], RATE, subtype="FLOAT")
# The renderer's ducking ends the music where the voice file ends, so the voice is padded to the film's length.
voice, voice_rate = soundfile.read(HERE / "voice.wav")
short = int(length * voice_rate) - len(voice)
if short > 0:
    soundfile.write(HERE / "voice.wav", np.concatenate([voice, np.zeros((short, *voice.shape[1:]))]), voice_rate)
