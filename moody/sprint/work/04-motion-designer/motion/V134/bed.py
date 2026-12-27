# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V134's sound beside its voice, as `bed.wav`: a tune that pushes and is pushed back, knocks, and a tea waltz.

A bassoon and pizzicato strain with each push, cello bows saw while the wardrobe goes back and forth, a tuba and
trembling strings pile up for the third, a music box plays inside the wardrobe, and an accordion waltzes in the open
house. The instruments are `band.py`'s recordings and the knocks Sonic Pi's samples. The music steps back while a
word is said.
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

START = json.loads((HERE / "scene.json").read_text())["voice_start"] / 30
words = json.loads((HERE / "voice.motion.json").read_text())
length = START + words[-1]["e"] + 1.4 + 0.4

band = Band(bpm=60, seed=134, room=0.3, loose=0.5)
band.play("pizzicato", [(0.02, 0.2, "G3", 0.6), (0.2, 0.2, "A3", 0.6), (0.38, 0.2, "B3", 0.7)], gain=-2)
band.play("bassoon", [(0.55, 0.9, "C2", 0.7), (1.45, 0.4, "G2", 0.45)], gain=-3)
# The why: a little question, and its answer from the other room.
band.play("clarinet", [(2.1, 0.45, "E4", 0.4), (2.6, 0.45, "G4", 0.45), (3.1, 0.8, "A4", 0.5)], pan=-0.3, gain=-4)
band.play("pizzicato", [(2.0 + 0.5 * i, 0.3, n, 0.4) for i, n in enumerate(("C3", "G3", "C3", "G3"))], gain=-4)
band.play("celesta", [(4.15 + 0.26 * i, 0.6, n, 0.45) for i, n in enumerate(("E5", "B5", "G5", "D6", "B5"))], pan=0.3, gain=-4)
# Push one: up the scale with the heave, down again when it comes back.
band.play("bassoon", [(5.75 + 0.24 * i, 0.22, n, 0.5) for i, n in enumerate(("C2", "D2", "E2", "F2"))] + [(6.75, 0.8, "G2", 0.65)], gain=-3)
band.play("clarinet", [(7.65, 0.2, "C5", 0.5), (7.88, 0.2, "E5", 0.55), (8.11, 0.3, "G5", 0.55)], pan=-0.25, gain=-4)
band.play("bassoon", [(8.55, 0.25, "F#2", 0.55), (8.85, 0.7, "C2", 0.55)], gain=-3)
# Push two: a run, then the saw.
band.play("pizzicato", [(9.45 + 0.11 * i, 0.15, 55 + i, 0.5) for i in range(9)], gain=-2)
half = np.pi / 3.6
band.play("cello", [(10.45 + half * i, half * 0.92, "D3" if i % 2 else "G2", 0.55) for i in range(4)], swell=0.4, gain=-4)
band.play("pizzicato", [(10.45 + half / 2 * i, 0.2, ("D4", "A4", "G3", "D4")[i % 4], 0.4) for i in range(8)], pan=0.3, gain=-5)
# Push three: everything at once.
band.play("tuba", [(14.7 + 0.42 * i, 0.36, n, 0.55) for i, n in enumerate(("C2", "G1", "C2", "G1", "D2", "A1", "E2", "B1"))], gain=-3)
band.play("tremolo strings", [(15.9, 2.3, ["C3", "Eb3", "F#3"], 0.45)], swell=0.6, gain=-4)
band.play("french horn", [(16.1, 0.6, "G3", 0.5), (16.8, 0.6, "Ab3", 0.55), (17.5, 0.7, "A3", 0.6)], gain=-6)
band.play("bassoon", [(18.25, 0.2, "E2", 0.5), (18.45, 0.2, "D2", 0.45), (18.65, 0.5, "C2", 0.45)], gain=-3)
# The doors, the two faces, and the house.
band.play("harp", [(19.3 + 0.05 * i, 1.4, n, 0.45) for i, n in enumerate(("C3", "G3", "C4", "E4", "G4", "C5"))], gain=-3)
band.play("music box", [(19.9 + 0.3 * i, 0.9, n, 0.5) for i, n in enumerate(("E5", "G5", "C6", "B5", "G5", "A5"))], gain=-3)
waltz, bass = [], []
for i in range(int((length - 21.7) / 0.4) - 1):
    root, chord = (("C3", ["E4", "G4"]), ("F3", ["A4", "C5"]), ("G3", ["B4", "D5"]), ("C3", ["E4", "G4"]))[(i // 3) % 4]
    waltz.append((21.75 + 0.4 * i, 0.38, root if i % 3 == 0 else chord, 0.45))
band.play("nylon guitar", waltz, pan=-0.2, gain=-4)
SONG = ("G4", "C5", "E5", "D5", "A4", "D5", "F5", "E5", "C5")
band.play("accordion", [(21.75 + 0.8 * i, 0.74, SONG[i % 9], 0.35) for i in range(int((length - 22.9) / 0.8))], pan=0.2, gain=-8)
# The armchair sticks: the first push's bassoon once more.
band.play("bassoon", [(28.05, 0.3, "G2", 0.6), (28.4, 0.7, "C2", 0.55)], gain=-3)
music = band.render(length)

talking = np.zeros(len(music))
for w in words:
    talking[max(0, int((START + w["s"] - 0.12) * RATE)) : int((START + w["e"] + 0.12) * RATE)] = 1
talking = uniform_filter1d(talking, RATE // 5)

total = mix(
    HERE / "bed.wav",
    music * 1.15,
    (hit("drum_bass_soft", 1.0, 0.5), 0.55, -3),
    (hit("drum_tom_lo_soft", 1.0, 0.5), 0.56, -5),
    (hit("perc_snap", 0.8, 0.3), 1.28, -12),
    (hit("perc_swoosh", 1.1, 0.5), 3.95, -15),
    (hit("drum_tom_lo_soft", 1.2, 0.4), 6.7, -6),
    (hit("drum_bass_soft", 1.2, 0.4), 8.5, -5),
    (hit("drum_tom_mid_soft", 1.1, 0.3), 9.0, -12),
    *[(hit("drum_tom_lo_soft", 1.4, 0.3), 10.45 + half * (i + 0.9), -11) for i in range(4)],
    (hit("drum_bass_soft", 0.9, 0.6), 16.0, -7),
    (hit("drum_bass_soft", 1.0, 0.6), 17.0, -6),
    (hit("drum_tom_lo_soft", 0.8, 0.8), 18.3, -5),
    (hit("perc_snap2", 0.6, 0.6), 18.85, -13),
    (hit("perc_swoosh", 0.9, 0.6), 20.0, -13),
    (hit("perc_bell", 1.4, 0.8), 25.2, -21),
    (hit("drum_tom_lo_soft", 1.1, 0.5), 28.05, -6),
    (hit("drum_bass_soft", 1.0, 0.5), 28.07, -7),
)
soundfile.write(HERE / "bed.wav", total * (1 - 0.6 * talking)[:, None], RATE, subtype="FLOAT")
# The renderer's ducking ends the music where the voice file ends, so the voice is padded to the film's length.
voice, voice_rate = soundfile.read(HERE / "voice.wav")
short = int((length - START) * voice_rate) - len(voice)
if short > 0:
    soundfile.write(HERE / "voice.wav", np.concatenate([voice, np.zeros((short, *voice.shape[1:]))]), voice_rate)
