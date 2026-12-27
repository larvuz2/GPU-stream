# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V136's sound beside its voice, as `bed.wav`: a picnic band that squabbles, waits, and sets off.

Pizzicato and accordion pull at the map, a celesta thinks of ice pops, a bassoon and a clarinet argue while the
quarter hour passes on the marimba, a harp marks the pebbles, and the whole band walks east. The instruments are
`band.py`'s recordings, the knocks Sonic Pi's samples. The music steps back while a word is said.
"""

import json
import sys
from pathlib import Path

import numpy as np
import soundfile

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE.parents[1]))

from band import RATE, Band, hit, mix  # noqa: E402

words = json.loads((HERE / "voice.motion.json").read_text())
length = words[-1]["e"] + 1.4 + 0.4
WALK = ("C5", "E5", "G5", "A5", "G5", "E5", "F5", "D5")

band = Band(bpm=60, seed=136, room=0.3, loose=0.5)
band.play("accordion", [(0.0, 0.5, ["C4", "Eb4", "G4"], 0.55)], swell=0.4, gain=-6)
band.play("pizzicato", [(0.62 + 0.2 * i, 0.18, n, 0.6) for i, n in enumerate(("G3", "Eb3", "C3"))], gain=-3)
band.play("celesta", [(1.55 + 0.24 * i, 0.7, n, 0.45) for i, n in enumerate(("E5", "G5", "C6", "G5", "E6"))], pan=0.2, gain=-4)
band.play("clarinet", [(2.9 + 0.3 * i, 0.3, n, 0.5) for i, n in enumerate(("D4", "F4", "Ab4", "B4"))], pan=-0.2, gain=-4)
band.play("pizzicato", [(4.2 + 0.25 * i, 0.2, n, 0.55) for i, n in enumerate(("C3", "E3", "G3", "C4"))], gain=-3)
band.play("harp", [(5.5 + 0.12 * i, 1.2, n, 0.45) for i, n in enumerate(("C3", "G3", "C4", "E4"))], gain=-3)
band.play("marimba", [(6.5, 0.6, "G4", 0.6)], gain=-3)
band.play("clarinet", [(7.05, 0.2, "G4", 0.5), (7.3, 0.2, "A4", 0.5), (7.55, 0.5, "D5", 0.55)], pan=-0.2, gain=-4)
band.play("bassoon", [(8.15 + 0.25 * i, 0.2, ("C3", "F#3", "C3", "G3")[i % 4], 0.65) for i in range(8)], pan=-0.25, gain=-3)
band.play("clarinet", [(8.27 + 0.25 * i, 0.18, ("Eb5", "C5", "F#5", "D5")[i % 4], 0.55) for i in range(7)], pan=0.25, gain=-5)
band.play("marimba", [(10.2 + 0.25 * i, 0.2, ("C4", "G4")[i % 2], 0.45) for i in range(6)], gain=-5)
band.play("slow strings", [(11.6, 1.8, ["C3", "G3", "E4"], 0.45)], swell=0.6, gain=-6)
band.play("marimba", [(13.96, 0.6, "C5", 0.6)], gain=-3)
band.play("harp", [(14.56 + 0.1 * i, 1.6, n, 0.5) for i, n in enumerate(("F3", "A3", "C4", "F4"))], gain=-3)
band.play("harp", [(15.96 + 0.1 * i, 1.8, n, 0.55) for i, n in enumerate(("G3", "B3", "D4", "G4", "B4"))], gain=-2)
band.play("slow strings", [(17.21, 2.0, ["D3", "A3", "F4"], 0.4)], swell=0.5, gain=-6)
march = int((length - 1.2 - 19.26) / 0.3)
band.play("pizzicato", [(19.26 + 0.3 * i, 0.22, ("C3", "G3", "E3", "G3")[i % 4], 0.6) for i in range(march)], gain=-3)
band.play("accordion", [(19.41 + 0.3 * i, 0.27, WALK[i % 8], 0.45) for i in range(march - 1)], pan=-0.2, gain=-6)
band.play("clarinet", [(22.41 + 0.3 * i, 0.27, WALK[(i + 2) % 8], 0.45) for i in range(7)], pan=0.25, gain=-6)
band.play("bassoon", [(24.71 + 0.2 * i, 0.18, n, 0.65) for i, n in enumerate(("G2", "B2", "D3", "G3"))], gain=-3)
band.play("accordion", [(length - 1.1, 0.9, ["C4", "E4", "G4"], 0.5)], gain=-5)
music = band.render(length)

talking = np.zeros(len(music))
for w in words:
    talking[max(0, int((w["s"] - 0.12) * RATE)) : int((w["e"] + 0.12) * RATE)] = 1
total_of = np.concatenate([[0.0], np.cumsum(np.pad(talking, RATE // 10, mode="edge"))])
talking = ((total_of[RATE // 5 :] - total_of[: -(RATE // 5)]) / (RATE // 5))[: len(music)]

total = mix(
    HERE / "bed.wav",
    music * 1.15,
    (hit("perc_swoosh", 1.7, 0.35), 0.52, -9),
    (hit("perc_swoosh", 1.0, 0.4), 4.2, -16),
    (hit("drum_tom_lo_soft", 1.1, 0.4), 4.8, -8),
    (hit("perc_snap", 1.3, 0.2), 6.45, -12),
    *[(hit("perc_swoosh", 1.3, 0.4), t, -17) for t in (8.47, 8.75)],
    *[(hit("perc_snap", 0.8, 0.25), t, -13) for t in (9.5, 9.75, 10.0)],
    (hit("perc_snap", 1.3, 0.2), 14.01, -12),
    (hit("perc_swoosh", 0.7, 0.7), 14.53, -18),
    (hit("perc_bell", 1.6, 0.6), 16.06, -17),
    (hit("perc_snap", 1.5, 0.2), 25.13, -9),
    (hit("perc_bell", 1.3, 0.8), length - 1.1, -18),
)
soundfile.write(HERE / "bed.wav", total * (1 - 0.6 * talking)[:, None], RATE, subtype="FLOAT")
# The renderer's ducking ends the music where the voice file ends, so the voice is padded to the film's length.
voice, voice_rate = soundfile.read(HERE / "voice.wav")
short = int(length * voice_rate) - len(voice)
if short > 0:
    soundfile.write(HERE / "voice.wav", np.concatenate([voice, np.zeros((short, *voice.shape[1:]))]), voice_rate)
