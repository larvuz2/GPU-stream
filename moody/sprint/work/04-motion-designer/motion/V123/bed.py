# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V123's sound beside its voice, as `bed.wav`: a lazy bath tune, the crew's hauling song, and two sneezes.

A nylon guitar rocks in three while a clarinet hums in the bath. Inside the fingertip the pizzicato and the cello
pull on each beat, lower as the skin folds. When the message stops the music box takes the bath tune back, and the
last bars skip with the hiccup. The instruments are `band.py`'s recordings and the knocks Sonic Pi's samples.
All of it steps back while a word is said.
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
crew, out, smooth, ask = said("nerves") - 0.3, said("out") - 0.1, said("smooth") - 0.75, said("hiccup") - 0.15
TUNE = ("E4", "G4", "C5", "B4", "A4", "G4", "F4", "A4", "D5", "C5", "B4", "G4")
band = Band(bpm=60, seed=123, room=0.3, loose=0.5)


def beats(start: float, end: float, step: float) -> list[float]:
    """The times from `start` to before `end`, `step` apart."""
    return [start + step * i for i in range(max(0, int((end - start) / step)))]


rock = [(t, 0.4, ("C3", "G3", "G3", "F3", "A3", "A3")[i % 6], 0.45) for i, t in enumerate(beats(0.02, crew, 0.36))]
band.play("nylon guitar", rock, pan=-0.2, gain=-3)
band.play("clarinet", [(t, 0.6, TUNE[i % 12], 0.4) for i, t in enumerate(beats(0.1, crew - 0.3, 0.72))], pan=-0.25, gain=-6)
haul = [(t, 0.3, ("C3", "G2", "A2", "E2")[(i // 2) % 4], 0.5) for i, t in enumerate(beats(crew, out, 0.48))]
band.play("pizzicato", haul, pan=0.2, gain=-2)
band.play("cello", [(crew, said("folds") - crew, "C2", 0.4), (said("folds"), out - said("folds"), ["A2", "E3"], 0.5)], swell=0.4, gain=-4)
band.play("music box", [(t, 0.8, TUNE[i % 12].replace("4", "5") if i % 12 < 3 else TUNE[i % 12], 0.4) for i, t in enumerate(beats(out + 0.1, ask, 0.5))], pan=0.15, gain=-5)
band.play("nylon guitar", [(t, 0.4, ("C3", "G3", "E3", "G3")[i % 4], 0.45) for i, t in enumerate(beats(ask, length - 1.6, 0.36))], pan=-0.2, gain=-4)
band.play("clarinet", [(t, 0.55, TUNE[i % 12], 0.4) for i, t in enumerate(beats(said("describe"), length - 1.9, 0.54))], pan=-0.25, gain=-6)
band.play("music box", [(length - 1.6, 1.6, ["C5", "E5", "G5"], 0.45)], pan=0.15, gain=-5)
band.play("cello", [(length - 1.8, 1.8, ["C3", "G3"], 0.35)], swell=0.2, gain=-6)
music = band.render(length)

talking = np.zeros(len(music))
for w in words:
    talking[max(0, int((w["s"] - 0.12) * RATE)) : int((w["e"] + 0.12) * RATE)] = 1
talking = uniform_filter1d(talking, RATE // 5)
total = mix(
    HERE / "bed.wav",
    music * 1.15,
    *[(hit("drum_tom_hi_soft", 2.2 + 0.1 * k, 0.3), said("soaked") + 0.42 + 0.07 * k, -18) for k in range(4)],
    (hit("perc_swoosh", 1.0, 0.6), said("message") + 0.05, -15),
    (hit("perc_snap", 1.0, 0.4), said("poles") + 0.1, -13),
    (hit("perc_snap", 0.8, 0.4), said("stops") + 0.05, -13),
    (hit("drum_tom_mid_soft", 2.4, 0.3), said("hiccup") + 0.05, -12),
    (hit("perc_swoosh", 1.5, 0.5), said("sneeze") + 0.22, -10),
    (hit("perc_swoosh", 1.7, 0.4), said("twice") + 0.22, -11),
    (hit("perc_snap", 1.3, 0.4), said("comes", 0) + 0.02, -13),
)
soundfile.write(HERE / "bed.wav", total * (1 - 0.62 * talking)[:, None], RATE, subtype="FLOAT")
# The renderer's ducking ends the music where the voice file ends, so the voice is padded to the film's length.
voice, voice_rate = soundfile.read(HERE / "voice.wav")
short = int(length * voice_rate) - len(voice)
if short > 0:
    soundfile.write(HERE / "voice.wav", np.concatenate([voice, np.zeros((short, *voice.shape[1:]))]), voice_rate)
