# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V151's sound beside its voice, as `bed.wav`: a sly tune for the copier and a village band for the dog.

Pizzicato tiptoes over the maps, a clarinet calls the dog's three-note name, a bassoon traces with the thief, the
accordion builds as the crossroads fills, a harp takes the hats off, and the whole band plays the ceremony. The
instruments are `band.py`'s recordings, the knocks Sonic Pi's samples. The music steps back while a word is said.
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
TUNE = ("C5", "E5", "G5", "E5", "F5", "D5", "E5", "C5")
NAME = ("G4", "E5", "C5")

band = Band(bpm=60, seed=151, room=0.3, loose=0.5)
band.play("pizzicato", [(0.0 + 0.27 * i, 0.2, ("C3", "G3", "Eb3", "G3")[i % 4], 0.65) for i in range(8)], gain=-2)
band.play("celesta", [(2.25 + 0.3 * i, 0.6, n, 0.4) for i, n in enumerate(("C5", "G5", "E5", "G5", "C6"))], pan=0.25, gain=-5)
band.play("harp", [(3.0 + 0.1 * i, 1.4, n, 0.45) for i, n in enumerate(("C3", "G3", "C4", "E4"))], gain=-3)
band.play("clarinet", [(4.15 + 0.3 * i, 0.3, n, 0.5) for i, n in enumerate(NAME)], pan=-0.2, gain=-4)
band.play("clarinet", [(5.56, 0.18, "G4", 0.65), (5.76, 0.45, "E5", 0.7)], pan=-0.2, gain=-3)
band.play("bassoon", [(6.27 + 0.29 * i, 0.22, n, 0.6) for i, n in enumerate(("C3", "D3", "Eb3", "F#3"))], gain=-3)
band.play("trombone", [(7.45, 0.6, "G3", 0.75)], gain=-6)
band.play("slow strings", [(8.25, 1.3, ["C3", "G3", "Eb4"], 0.45)], swell=0.6, gain=-6)
band.play("harp", [(9.0 + 0.08 * i, 1.6, n, 0.5) for i, n in enumerate(("G3", "B3", "D4", "G4", "B4"))], gain=-3)
band.play("pizzicato", [(9.55 + 0.26 * i, 0.2, ("C3", "G3", "A3", "G3")[i % 4], 0.55) for i in range(8)], gain=-3)
band.play("accordion", [(9.6 + 0.26 * i, 0.24, TUNE[i % 8], 0.4 + 0.02 * i) for i in range(8)], pan=-0.2, gain=-6)
band.play("slow strings", [(11.62, 1.4, ["F3", "A3", "C4"], 0.5)], swell=0.5, gain=-5)
band.play("harp", [(12.6 + 0.08 * i, 1.8, n, 0.55) for i, n in enumerate(("C3", "G3", "C4", "E4", "G4", "C5"))], gain=-2)
band.play("celesta", [(13.15 + 0.14 * i, 0.9, n, 0.5) for i, n in enumerate(("E5", "G5", "C6"))], pan=0.2, gain=-4)
band.play("pizzicato", [(13.8 + 0.45 * i, 0.3, ("A2", "E3", "F3", "E3")[i % 4], 0.45) for i in range(7)], gain=-4)
band.play("celesta", [(15.35, 0.8, "B5", 0.5), (15.55, 1.0, "E6", 0.45)], pan=0.3, gain=-4)
band.play("bassoon", [(16.95 + 0.25 * i, 0.22, n, 0.55) for i, n in enumerate(("G2", "B2", "D3"))], gain=-3)
band.play("marimba", [(17.45, 0.5, "G4", 0.55), (17.7, 0.7, "C5", 0.55)], gain=-4)
band.play("pizzicato", [(18.4 + 0.3 * i, 0.22, ("C3", "G3", "E3", "G3")[i % 4], 0.55) for i in range(int((length - 19.4) / 0.3))], gain=-4)
band.play("clarinet", [(18.5 + 0.4 * i, 0.35, TUNE[i % 8], 0.45) for i in range(7)], pan=-0.25, gain=-6)
band.play("accordion", [(21.6 + 0.3 * i, 0.28, TUNE[i % 8], 0.5) for i in range(int((length - 22.8) / 0.3))], pan=0.2, gain=-5)
band.play("trombone", [(21.6, 0.3, "C3", 0.55), (22.2, 0.3, "G2", 0.55), (22.8, 0.3, "C3", 0.55)], gain=-8)
band.play("accordion", [(length - 1.1, 0.9, ["C4", "E4", "G4"], 0.5)], gain=-5)
music = band.render(length)

talking = np.zeros(len(music))
for w in words:
    talking[max(0, int((w["s"] - 0.12) * RATE)) : int((w["e"] + 0.12) * RATE)] = 1
talking = uniform_filter1d(talking, RATE // 5)

total = mix(
    HERE / "bed.wav",
    music * 1.15,
    (hit("drum_tom_lo_soft", 1.3, 0.4), 1.07, -10),
    (hit("perc_swoosh", 1.4, 0.3), 2.12, -16),
    (hit("perc_snap", 1.3, 0.2), 6.3, -16),
    (hit("drum_tom_lo_soft", 0.9, 0.5), 7.57, -6),
    (hit("perc_swoosh", 1.0, 0.5), 9.0, -15),
    *[(hit("perc_snap", 0.9, 0.3), t, -12) for t in (9.95, 10.2, 10.55, 10.9, 11.05, 11.2)],
    (hit("perc_swoosh", 0.8, 0.6), 12.55, -16),
    (hit("perc_bell", 1.6, 0.6), 13.1, -17),
    (hit("perc_swoosh", 1.2, 0.4), 16.85, -15),
    (hit("perc_snap", 0.7, 0.5), 17.45, -10),
    *[(hit("perc_snap", 1.5, 0.15), 22.15 + 0.16 * i, -12) for i in range(3)],
    (hit("perc_bell", 1.3, 0.8), length - 1.1, -18),
)
soundfile.write(HERE / "bed.wav", total * (1 - 0.6 * talking)[:, None], RATE, subtype="FLOAT")
# The renderer's ducking ends the music where the voice file ends, so the voice is padded to the film's length.
voice, voice_rate = soundfile.read(HERE / "voice.wav")
short = int(length * voice_rate) - len(voice)
if short > 0:
    soundfile.write(HERE / "voice.wav", np.concatenate([voice, np.zeros((short, *voice.shape[1:]))]), voice_rate)
