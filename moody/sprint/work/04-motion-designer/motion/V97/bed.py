# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V97's sound beside its voice, as `bed.wav`: a tiptoe on recorded instruments, and recorded objects.

A kalimba for the mouse, a marimba for the cat's patience and the brain's brush, a shaker for the walk (MuseScore
General, MIT, played by `band.py`); struck and swept objects from Sonic Pi's samples (CC0). While the viewer tries,
only a slow pulse and a few far notes play, so the quiet is for looking and never silent. Every event sits on the
word the picture moves on, read from `voice.motion.json`.
"""

import json
import sys
from pathlib import Path

import numpy as np
import soundfile
from scipy.ndimage import uniform_filter1d

HERE = Path(__file__).parent
sys.path[:0] = [str(HERE.parents[1]), str(HERE)]

from band import RATE, Band, hit, mix  # noqa: E402
from layout import CUES  # noqa: E402

words = json.loads((HERE / "voice.motion.json").read_text())


def said(word: str, nth: int) -> float:
    """The second a word of the script starts."""
    return [w["s"] for w in words if w["w"].lower().strip(".,?!") == word][nth]


at = {name: said(*value) for name, value in CUES.items()}
LENGTH = words[-1]["e"] + 1.6
BPM = 96
BEAT = 60 / BPM


def beat(second: float) -> float:
    """A second of the film as a beat of the band."""
    return second / BEAT


band = Band(bpm=BPM, seed=97, room=0.4)


def phrase(second: float, notes, step: float = 0.5, strength: float = 0.5, who: str = "kalimba", gain: float = -3, pan: float = 0.25) -> None:
    """Notes one after another from a second of the film, `step` beats apart."""
    band.play(who, [(beat(second) + k * step, 1.6, note, strength) for k, note in enumerate(notes)], gain=gain, pan=pan)


# The mouse: a greeting, gone under the patch, and back.
phrase(0.05, ("A4", "C#5", "E5", "A5"), 0.4, 0.6)
phrase(0.95, ("E5", "C5", "A4"), 0.3, 0.3)
phrase(2.15, ("A4", "E5", "A5"), 0.25, 0.55)
# A slow walk under the telling, which thins to its pulse while the viewer tries.
low = ("A2", "E3", "F#3", "E3")
t, i = 0.1, 0
while t < words[-1]["e"]:
    trying = at["look"] <= t < at["gone"]
    band.play("marimba", [(beat(t), 1.2, low[i % 4], 0.22 if trying else 0.42)], gain=-5, pan=-0.2)
    if not trying:
        band.play("marimba", [(beat(t) + 1, 0.8, ("C#4", "E4")[i % 2], 0.2)], gain=-8, pan=-0.2)
        band.drums([(beat(t) + 0.5, "shaker", 0.22), (beat(t) + 1.5, "shaker", 0.3)], gain=-12)
    t, i = t + 2 * BEAT, i + 1
for k, note in enumerate(("E5", "C#5", "F#5", "C#5", "A5", "E5", "B5")):
    phrase(at["now"] + 1.7 + 0.72 * k, (note,), strength=0.26 + 0.015 * k, gain=-4)
# One long low chord under the last of the quiet, so it never falls to nothing.
band.play("marimba", [(beat(at["gone"] - 1.6), 4, ["E3", "B3"], 0.3)], gain=-4)
# What happened, the eye, and the gap.
phrase(at["gone"] - 0.05, ("E5", "A5"), 0.4, 0.55)
phrase(at["the"] + 0.3, ("A4", "B4", "C#5", "E5", "F#5", "A5", "B5", "C#6"), 0.3, 0.42)
phrase(at["except"] + 0.1, ("G5", "E5", "C#5", "A#4"), 0.55, 0.45)
# The brain's brush, up and down.
phrase(at["so"] + 0.45, ("A3", "C#4", "E4", "A4", "C#4", "E4", "A4", "C#5"), 0.28, 0.46, "marimba", -3, 0.1)
# She tears out, and the tune comes home.
phrase(at["what"] + 0.25, ("A4", "C#5", "E5", "A5", "C#6"), 0.2, 0.62)
home = (("E5", "C#5"), ("F#5", "D5"), ("E5", "C#5"), ("B4", "G#4"))
t, i = at["what"] + 1.6, 0
while t < at["open"] - 0.3:
    phrase(t, home[i % 4], 1.0, 0.38)
    t, i = t + 4 * BEAT, i + 1
phrase(at["open"] + 0.35, ("E5", "A5"), 0.3, 0.55)
phrase(words[-1]["e"] - 0.45, ("A4", "C#5", "E5", "A5"), 0.3, 0.6)
band.play("marimba", [(beat(words[-1]["e"] - 0.1), 3, ["A2", "E3", "C#4"], 0.45)], gain=-3)

music = band.render(LENGTH)
# The band and the objects step back while a word is said, so the voice stays well above them.
talking = np.zeros(len(music))
for w in words:
    talking[max(0, int((w["s"] - 0.12) * RATE)) : int((w["e"] + 0.12) * RATE)] = 1
talking = uniform_filter1d(talking, RATE // 5)
total = mix(
    HERE / "bed.wav",
    music * 0.6,
    (hit("perc_swash", 1.0, 0.6), 0.35, -17),
    (hit("perc_snap", 1.4, 0.2), 2.15, -18),
    (hit("perc_swoosh", 1.0, 0.5), at["the"] - 0.25, -16),
    (hit("perc_swoosh", 1.2, 0.5), at["so"] - 0.35, -16),
    (hit("perc_swash", 1.3, 0.4), at["so"] + 0.5, -18),
    (hit("perc_swash", 1.1, 0.4), at["so"] + 1.2, -18),
    (hit("perc_snap", 0.9, 0.3), at["what"] + 0.25, -14),
)
soundfile.write(HERE / "bed.wav", total * (1 - 0.55 * talking)[:, None], RATE, subtype="FLOAT")
