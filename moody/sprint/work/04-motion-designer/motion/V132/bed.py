# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V132's sound beside its voice, as `bed.wav`: a climbing tune, a knock for each piece of washing, and a garden waltz.

A pizzicato and a clarinet go up step by step with the climber, a horn salutes the flag, everything stops when the
hand takes it, a harp turns the card round, and an accordion waltzes in the garden. The instruments are `band.py`'s
recordings and the knocks Sonic Pi's samples; the wind is soft filtered noise that ends at the turn. All of it steps
back while a word is said.
"""

import json
import sys
from pathlib import Path

import numpy as np
import soundfile
from scipy.ndimage import uniform_filter1d

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parents[1]))

from band import RATE, Band, hit, mix, soften  # noqa: E402

FRAMES_BEFORE_VOICE = json.loads((HERE / "scene.json").read_text())["voice_start"]
START = FRAMES_BEFORE_VOICE / 30
words = json.loads((HERE / "voice.motion.json").read_text())
length = START + words[-1]["e"] + 1.3 + 0.4

band = Band(bpm=60, seed=132, room=0.32, loose=0.5)
STEPS = ("C3", "G3", "D3", "A3", "E3", "B3", "F3", "C4", "G3", "D4", "A3", "E4")
climb = [(0.55 + 0.42 * i, 0.35, STEPS[(i % 4) + 2 * (i // 4) % 8], 0.5) for i in range(30)]
band.play("pizzicato", climb, pan=0.2, gain=-3)
TUNE = ("G4", "C5", "A4", "D5", "B4", "E5", "C5", "F5", "D5", "G5")
band.play("clarinet", [(1.0 + 1.2 * i, 0.8, TUNE[i], 0.45) for i in range(10)], pan=-0.25, gain=-5)
band.play("cello", [(0.02, 5.4, "C2", 0.35), (5.4, 5.4, "D2", 0.4), (10.8, 2.6, "G2", 0.45)], swell=0.4, gain=-6)
band.play("french horn", [(13.65, 0.3, "G4", 0.5), (13.97, 0.3, "C5", 0.55), (14.3, 1.25, ["C5", "E5"], 0.6)], gain=-4)
band.play("strings", [(13.9, 1.7, ["C3", "G3", "E4"], 0.4)], swell=0.3, gain=-7)
band.play("pizzicato", [(16.1, 0.3, "E3", 0.5), (16.45, 0.3, "Eb3", 0.45), (16.75, 0.3, "D3", 0.4)], gain=-2)
glide = ("C3", "E3", "G3", "C4", "E4", "G4", "C5", "E5", "G5")
band.play("harp", [(16.95 + 0.045 * i, 1.2, n, 0.5) for i, n in enumerate(glide)], gain=-3)
BAR = ("C3", "F3", "G3", "C3")
waltz = []
for i in range(int((length - 17.6) / 0.42)):
    root = BAR[(i // 3) % 4]
    waltz.append((17.55 + 0.42 * i, 0.4, root if i % 3 == 0 else ["E4", "G4"] if root != "F3" else ["F4", "A4"], 0.45))
band.play("nylon guitar", waltz, pan=-0.2, gain=-4)
SONG = ("E5", "G5", "C6", "A5", "F5", "A5", "B5", "G5", "D5", "C5")
band.play("accordion", [(17.55 + 0.84 * i, 0.78, SONG[i % 10], 0.35) for i in range(int((length - 18.6) / 0.84))], pan=0.2, gain=-8)
band.play("music box", [(length - 1.7, 1.6, ["C5", "E5", "G5"], 0.45)], gain=-5)
music = band.render(length)

talking = np.zeros(len(music))
for w in words:
    talking[max(0, int((START + w["s"] - 0.12) * RATE)) : int((START + w["e"] + 0.12) * RATE)] = 1
talking = uniform_filter1d(talking, RATE // 5)

# The wind that carries the washing: it gusts with each arrival and drops when the card turns.
clock = np.arange(len(music)) / RATE
air = soften(np.random.default_rng(132).standard_normal(music.shape), 500)
air /= np.abs(air).max()
gust = 0.5 + 0.3 * np.sin(clock * 2.1) + sum(np.exp(-(((clock - at) / 0.35) ** 2)) for at in (0.4, 3.2, 5.6, 8.3, 11.0))
air *= (gust * np.clip((17.1 - clock) / 0.3, 0, 1) * np.clip(clock / 0.05, 0.3, 1))[:, None] * 0.085

total = mix(
    HERE / "bed.wav",
    music * 1.15,
    air,
    (hit("perc_swash", 1.2, 0.5), 0.1, -10),
    (hit("drum_tom_lo_soft", 1.6, 0.4), 0.47, -7),
    (hit("perc_swoosh", 1.4, 0.5), 2.85, -14),
    (hit("drum_tom_lo_soft", 1.9, 0.4), 3.32, -8),
    (hit("perc_swoosh", 1.1, 0.6), 5.3, -13),
    (hit("drum_tom_mid_soft", 1.5, 0.4), 5.78, -9),
    (hit("perc_swoosh", 0.8, 0.8), 8.2, -11),
    (hit("perc_snap2", 0.8, 0.5), 8.6, -13),
    (hit("perc_swoosh", 0.7, 0.9), 10.9, -12),
    (hit("drum_bass_soft", 1.0, 0.5), 11.38, -10),
    (hit("drum_bass_soft", 1.4, 0.4), 13.65, -9),
    (hit("elec_pop", 0.7, 0.3), 15.68, -12),
    (hit("perc_snap", 1.3, 0.3), 17.75, -15),
    (hit("perc_bell", 1.0, 1.2), 22.6, -20),
)
soundfile.write(HERE / "bed.wav", total * (1 - 0.6 * talking)[:, None], RATE, subtype="FLOAT")
# The renderer's ducking ends the music where the voice file ends, so the voice is padded to the film's length.
voice, voice_rate = soundfile.read(HERE / "voice.wav")
short = int((length - START) * voice_rate) - len(voice)
if short > 0:
    soundfile.write(HERE / "voice.wav", np.concatenate([voice, np.zeros((short, *voice.shape[1:]))]), voice_rate)
