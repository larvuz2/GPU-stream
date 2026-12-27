# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V150's sound beside its voice, as `bed.wav`: a little waltz that turns with the weathercock.

A clarinet answers each time she is there, low strings and timpani bring the storm, a wood knock drives the
twig home, the tune thins out while he waits, and a harp lifts the view before the waltz goes round with the hen.
The instruments are `band.py`'s recordings, the knocks Sonic Pi's samples. The music steps back while a word is said.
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
length = words[-1]["e"] + 0.35
BEAT = 0.36
TUNE = ("E5", "G5", "C6", "B5", "G5", "E5", "F5", "A5", "D6", "B5", "G5", "D5")


def waltz(band: Band, start: float, bars: int, lead: str, strength: float) -> None:
    """Three to the bar: a plucked bass, two plucked chords, and one lead note over each."""
    for bar in range(bars):
        t = start + bar * 3 * BEAT
        root, chord = (("C3", ["E4", "G4"]), ("G2", ["D4", "F4"]))[bar % 2]
        band.play("pizzicato", [(t, 0.3, root, strength + 0.1)], gain=-3)
        band.play("pizzicato", [(t + BEAT * k, 0.2, chord, strength - 0.1) for k in (1, 2)], gain=-6)
        band.play(lead, [(t + BEAT * k, BEAT, TUNE[(bar * 3 + k) % 12], strength) for k in range(3)], pan=-0.2, gain=-7)


band = Band(bpm=60, seed=150, room=0.3, loose=0.5)
band.play("harp", [(0.02 + 0.07 * i, 0.5, n, 0.6) for i, n in enumerate(("C4", "E4", "G4", "C5", "E5", "G5", "C6", "E6", "G5", "C6"))], gain=-2)
waltz(band, 1.3, 4, "clarinet", 0.45)
for t in (3.4, 5.25):
    band.play("celesta", [(t, 0.4, "G5", 0.5), (t + 0.16, 0.8, "C6", 0.55)], pan=0.3, gain=-4)
band.play("slow strings", [(6.3, 2.6, ["C3", "Eb3", "G3"], 0.55)], swell=0.6, gain=-5)
band.play("timpani", [(6.3 + 0.12 * i, 0.12, "C2", 0.25 + 0.05 * i) for i in range(8)], gain=-8)
band.play("clarinet", [(8.7 + 0.22 * i, 0.2, n, 0.45) for i, n in enumerate(("G4", "B4", "D5", "F5"))], gain=-5)
band.play("bassoon", [(10.2, 0.7, "C3", 0.55)], gain=-3)
band.play("slow strings", [(11.2, 1.2, ["E3", "G3", "C4"], 0.4)], swell=0.6, gain=-7)
band.play("clarinet", [(12.3 + 0.3 * i, 0.35, n, 0.45) for i, n in enumerate(("G4", "Eb4", "C4"))], gain=-4)
band.play("pizzicato", [(13.5 + 0.54 * i, 0.3, ("C3", "G2")[i % 2], 0.4) for i in range(6)], gain=-6)
band.play("slow strings", [(13.4, 3.0, ["A2", "E3", "C4"], 0.4)], swell=0.5, gain=-7)
band.play("harp", [(18.55 + 0.09 * i, 1.6, n, 0.55) for i, n in enumerate(("C3", "G3", "C4", "E4", "G4", "C5", "E5", "G5", "C6"))], gain=-2)
band.play("slow strings", [(19.3, 3.0, ["C3", "G3", "E4", "C5"], 0.5)], swell=0.6, gain=-6)
ring = int((length - 20.4) / (3 * BEAT))
waltz(band, 20.4, ring, "accordion", 0.45)
band.play("celesta", [(length - 0.55, 0.55, ["C5", "E5", "C6"], 0.5)], gain=-4)
music = band.render(length)

total = mix(
    HERE / "bed.wav",
    music * 1.15,
    (hit("perc_swoosh", 0.7, 1.1), 0.0, -12),
    (hit("perc_snap", 0.6, 0.4), 1.23, -10),
    *[(hit("perc_swoosh", 0.9, 0.8), t, -15) for t in (2.15, 4.4)],
    (hit("drum_tom_lo_soft", 0.6, 0.9), 6.4, -12),
    (hit("perc_swoosh", 1.4, 0.4), 8.65, -14),
    (hit("perc_snap", 0.9, 0.3), 9.2, -13),
    (hit("perc_snap", 0.55, 0.5), 10.12, -5),
    *[(hit("perc_swoosh", 0.55, 1.6), t, -19) for t in (13.6, 15.0)],
    *[(hit("perc_snap", 1.3, 0.12), t, -9) for t in (16.7, 16.84)],
    (hit("perc_swoosh", 1.5, 0.5), 17.85, -12),
    (hit("perc_bell", 1.5, 0.8), 19.2, -18),
    *[(hit("perc_snap", 1.9 + 0.1 * i, 0.1), 24.2 + 0.75 * i, -17) for i in range(5)],
)
talking = np.zeros(len(total))
for w in words:
    talking[max(0, int((w["s"] - 0.12) * RATE)) : int((w["e"] + 0.12) * RATE)] = 1
talking = uniform_filter1d(talking, RATE // 5)
soundfile.write(HERE / "bed.wav", total * (1 - 0.6 * talking)[:, None], RATE, subtype="FLOAT")
# The renderer's ducking ends the music where the voice file ends, so the voice is padded to the film's length.
voice, voice_rate = soundfile.read(HERE / "voice.wav")
short = int(length * voice_rate) - len(voice)
if short > 0:
    soundfile.write(HERE / "voice.wav", np.concatenate([voice, np.zeros((short, *voice.shape[1:]))]), voice_rate)
