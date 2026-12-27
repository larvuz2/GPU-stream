# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V140's sound beside its voice, as `bed.wav`: a trumpet through the wall, a travelling tune, and the trumpet again.

Pizzicato and accordion carry the letter round the country, woodblocks click for the train, a harp answers the
pressed flower, strings swell with the river, and a bassoon sits down with its feet in the tub. The instruments are
`band.py`'s recordings, the knocks Sonic Pi's samples. The music steps back while a word is said.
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
TUNE = ("G4", "B4", "D5", "B4", "C5", "A4", "B4", "G4")
BLAST = [(0.02, 0.22, "G4", 0.95), (0.27, 0.22, "G4", 0.95), (0.52, 0.9, "D5", 1.0)]

band = Band(bpm=60, seed=140, room=0.3, loose=0.5)
band.play("trumpet", BLAST, pan=0.35, gain=-2)
band.play("trumpet", [(1.55, 0.2, "B4", 0.4), (1.78, 0.3, "G4", 0.35)], pan=0.35, gain=-9)
band.play("pizzicato", [(2.1 + 0.3 * i, 0.2, ("D3", "A3", "D3", "Bb3")[i % 4], 0.55) for i in range(5)], gain=-3)
band.play("pizzicato", [(3.7 + 0.28 * i, 0.2, ("G2", "D3")[i % 2], 0.55) for i in range(14)], gain=-3)
band.play("accordion", [(3.75 + 0.28 * i, 0.26, TUNE[i % 8], 0.45) for i in range(13)], pan=-0.2, gain=-6)
band.play("celesta", [(7.0, 0.5, "B5", 0.5), (7.2, 1.0, "D6", 0.5)], pan=0.3, gain=-4)
band.play("bassoon", [(7.55 + 0.45 * i, 0.4, n, 0.55) for i, n in enumerate(("G2", "Bb2", "D3", "C3"))], gain=-3)
band.play("trombone", [(9.5, 0.55, "C3", 0.75)], gain=-6)
band.play("bassoon", [(10.12, 0.6, "E3", 0.45)], gain=-4)
band.play("celesta", [(10.45, 0.5, "A5", 0.45)], pan=0.25, gain=-4)
band.play("marimba", [(11.55, 0.4, "C4", 0.5), (11.8, 0.4, "E4", 0.5), (12.0, 0.6, "G4", 0.55)], gain=-4)
band.play("harp", [(12.25 + 0.09 * i, 1.8, n, 0.55) for i, n in enumerate(("C3", "G3", "C4", "E4", "G4", "C5"))], gain=-2)
band.play("slow strings", [(12.3, 2.8, ["C3", "G3", "E4"], 0.45)], swell=0.6, gain=-6)
band.play("celesta", [(13.55, 0.8, "E5", 0.45), (14.1, 0.8, "G5", 0.45), (14.35, 1.0, "C6", 0.45)], pan=0.2, gain=-4)
band.play("slow strings", [(15.55, 1.75, ["G2", "D3", "B3", "G4"], 0.55)], swell=0.6, gain=-4)
band.play("accordion", [(15.60 + 0.4 * i, 0.38, TUNE[i % 8], 0.45) for i in range(4)], pan=-0.2, gain=-6)
band.play("pizzicato", [(17.65 + 0.3 * i, 0.22, ("C3", "E3", "G3", "A3", "B3")[i], 0.6) for i in range(5)], gain=-2)
band.play("celesta", [(19.15, 0.7, "C6", 0.5)], pan=-0.2, gain=-4)
band.play("bassoon", [(19.40, 0.8, "C3", 0.45), (20.25, 1.0, "G2", 0.45)], gain=-4)
band.play("trumpet", [(t + 21.45, d, n, v) for t, d, n, v in BLAST], pan=0.35, gain=-2)
band.play("pizzicato", [(22.70 + 0.45 * i, 0.3, ("G2", "D3", "E3", "D3")[i % 4], 0.45) for i in range(int((length - 23.5) / 0.45))], gain=-4)
band.play("clarinet", [(22.90 + 0.45 * i, 0.4, TUNE[i % 8], 0.42) for i in range(int((length - 23.9) / 0.45))], pan=-0.25, gain=-6)
band.play("trumpet", [(24.40, 0.15, "B4", 0.35), (25.80, 0.15, "D5", 0.35), (26.00, 0.25, "B4", 0.35)], pan=0.35, gain=-11)
band.play("accordion", [(length - 1.0, 0.9, ["G3", "B3", "D4"], 0.45)], gain=-6)
music = band.render(length)

talking = np.zeros(len(music))
for w in words:
    talking[max(0, int((w["s"] - 0.12) * RATE)) : int((w["e"] + 0.12) * RATE)] = 1
talking = uniform_filter1d(talking, RATE // 5)

total = mix(
    HERE / "bed.wav",
    music * 1.15,
    (hit("perc_snap", 0.7, 0.5), 0.34, -14),
    (hit("perc_snap", 0.8, 0.4), 0.75, -9),
    (hit("perc_snap", 0.75, 0.4), 0.85, -11),
    (hit("perc_swoosh", 1.2, 0.4), 3.35, -15),
    (hit("perc_swoosh", 0.8, 0.8), 3.65, -13),
    *[(hit("perc_snap", 1.6, 0.1), 4.86 + 0.13 * i, -18) for i in range(4)],
    (hit("perc_swoosh", 0.6, 0.9), 5.38, -14),
    (hit("perc_snap", 0.9, 0.3), 6.65, -12),
    *[(hit("perc_swoosh", 1.3, 0.35), t, -14) for t in (9.45, 10.1)],
    *[(hit("perc_snap", 1.4, 0.15), 10.95 + 0.14 * i, -13) for i in range(3)],
    (hit("drum_tom_lo_soft", 0.9, 0.4), 12.72, -9),
    (hit("perc_swoosh", 1.3, 0.3), 13.5, -16),
    *[(hit("perc_snap", 1.1, 0.2), 17.75 + 0.3 * i, -16) for i in range(3)],
    (hit("perc_swoosh", 0.9, 0.5), 20.40, -18),
    (hit("perc_snap", 0.6, 0.6), 22.25, -9),
    (hit("perc_swoosh", 1.0, 0.5), 25.85, -14),
    (hit("perc_bell", 1.5, 0.7), 28.40, -18),
)
soundfile.write(HERE / "bed.wav", total * (1 - 0.6 * talking)[:, None], RATE, subtype="FLOAT")
# The renderer's ducking ends the music where the voice file ends, so the voice is padded to the film's length.
voice, voice_rate = soundfile.read(HERE / "voice.wav")
short = int(length * voice_rate) - len(voice)
if short > 0:
    soundfile.write(HERE / "voice.wav", np.concatenate([voice, np.zeros((short, *voice.shape[1:]))]), voice_rate)
