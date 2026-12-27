# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V127's sound beside its voice, as `bed.wav`: a puppet show's little tune, a ladder that climbs, and a lullaby.

The booth plays a bouncing clarinet tune over pizzicato. Each new seat lifts the pizzicato a step higher, until
the whole house climbs it at once and stops at the top with a held, uneasy chord. Down on the floor the same tune
comes back on a music box, small and whole, for the one who can see it. The instruments are `band.py`'s
recordings and the knocks Sonic Pi's samples. All of it steps back while a word is said.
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
pull, two = said("borrowed") - 0.1, said("two") - 0.1
chairs, every = said("chairs") - 0.15, said("everybody") - 0.3
down = said("when") - 1.5
TUNE = ("C5", "E5", "G5", "E5", "F5", "D5", "E5", "C5")
band = Band(bpm=60, seed=127, room=0.3, loose=0.5)
tune = [(0.02 + 0.3 * i, 0.26, TUNE[i % 8], 0.45) for i in range(int((pull - 0.1) / 0.3))]
steps = [(0.05 + 0.6 * i, 0.3, ("C3", "G3")[i % 2], 0.45) for i in range(int((pull - 0.1) / 0.6))]
for start, end, root in ((pull + 0.6, two, 0), (two + 0.6, chairs, 2), (chairs + 0.3, every, 4)):
    notes = ("C3", "E3", "G3", "C4", "D3", "F3", "A3", "D4", "E3", "G3", "B3", "E4")[root * 2 :]
    steps += [(start + 0.3 * i, 0.3, notes[i % len(notes)], 0.5) for i in range(int((end - start) / 0.3))]
ladder = ("C3", "E3", "G3", "C4", "E4", "G4", "B4", "C5", "D5", "E5", "G5", "A5", "B5", "C6")
steps += [(every + 0.17 * i, 0.2, note, 0.35 + 0.02 * i) for i, note in enumerate(ladder)]
band.play("pizzicato", steps, pan=-0.2, gain=-2)
band.play("clarinet", tune, pan=-0.25, gain=-5)
band.play("cello", [(every, 2.4, "C2", 0.4), (every + 2.4, down - every - 2.4, ["B2", "F3"], 0.5)], swell=0.35, gain=-3)
lullaby = [(down + 0.9 + 0.55 * i, 0.9, TUNE[i % 8], 0.4) for i in range(int((length - down - 2.6) / 0.55))]
lullaby.append((down + 0.9 + 0.55 * len(lullaby), 1.6, ["C5", "G5"], 0.45))
band.play("music box", lullaby, pan=0.15, gain=-5)
band.play("nylon guitar", [(down + 0.9 + 1.1 * i, 1.1, ("C3", "F3", "G3", "C3")[i % 4], 0.35) for i in range(int((length - down - 1.6) / 1.1))], pan=-0.2, gain=-5)
band.play("cello", [(length - 2.6, 2.6, ["C3", "G3"], 0.35)], swell=0.2, gain=-6)
music = band.render(length)

talking = np.zeros(len(music))
for w in words:
    talking[max(0, int((w["s"] - 0.12) * RATE)) : int((w["e"] + 0.12) * RATE)] = 1
talking = uniform_filter1d(talking, RATE // 5)
knocks = [(hit("drum_tom_mid_soft", 1.2 + 0.08 * k, 0.5), chairs + 0.16 * k, -16) for k in range(4)]
knocks += [(hit("drum_tom_lo_soft", 1.0 + 0.06 * k, 0.6), every + 0.19 * k, -17) for k in range(11)]
total = mix(
    HERE / "bed.wav",
    music * 1.15,
    (hit("perc_snap", 0.8, 0.4), pull + 0.25, -12),
    (hit("perc_swoosh", 1.0, 0.6), pull + 0.3, -15),
    (hit("perc_snap", 0.9, 0.4), two + 0.55, -13),
    (hit("perc_swoosh", 0.7, 0.8), down - 0.1, -17),
    *knocks,
)
soundfile.write(HERE / "bed.wav", total * (1 - 0.62 * talking)[:, None], RATE, subtype="FLOAT")
# The renderer's ducking ends the music where the voice file ends, so the voice is padded to the film's length.
voice, voice_rate = soundfile.read(HERE / "voice.wav")
short = int(length * voice_rate) - len(voice)
if short > 0:
    soundfile.write(HERE / "voice.wav", np.concatenate([voice, np.zeros((short, *voice.shape[1:]))]), voice_rate)
