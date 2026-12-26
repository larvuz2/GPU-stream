# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V87's sound beside its voice, as `bed.wav`: a small waltz on recorded instruments, and recorded objects.

A pizzicato for the dragon, a bassoon for its voice, a celesta for the candles, and a French horn for the knight
(MuseScore General, MIT, played by `band.py`); struck and swept objects from Sonic Pi's samples (CC0). The whole
band stops before the knight's breath, so it is heard alone, and comes back warm when the cake is cut. Every
event sits on the word the picture moves on, read from `voice.motion.json`.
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
# The candles first leap before the voice says so, as the picture has them.
LEAP = min(at["grew"] - 0.05, 1.6)
LENGTH = words[-1]["e"] + 1.5
BPM = 108
BEAT = 60 / BPM


def beat(second: float) -> float:
    """A second of the film as a beat of the band."""
    return second / BEAT


band = Band(bpm=BPM, seed=87, room=0.45)
# The waltz: two bars of D minor, then its answer. Thin under the hook, a player more as the candles climb.
bass = ("D3", "A2", "A#2", "A2", "G2", "D3", "A2", "A2")
chords = (("F3", "A3"), ("E3", "A3"), ("F3", "A#3"), ("E3", "G3"), ("A#2", "D3"), ("F3", "A3"), ("E3", "G3"), ("C#3", "G3"))
stop = beat(at["lifted"] - 0.1)
bar, i = 0.0, 0
while bar + 3 <= stop:
    soft = 0.42 + 0.012 * min(i, 12)
    band.play("pizzicato", [(bar, 1, bass[i % 8], soft + 0.08), (bar + 1, 0.7, chords[i % 8], soft - 0.14), (bar + 2, 0.7, chords[i % 8], soft - 0.18)], gain=-2, pan=-0.15)
    bar, i = bar + 3, i + 1
# The dragon: a tune of four notes, lower and slower when it sighs.
band.play("bassoon", [(beat(0.15), 1.2, "D3", 0.55), (beat(0.15) + 1.5, 0.5, "F3", 0.45), (beat(0.15) + 2, 1.6, "A3", 0.55)], gain=-3, pan=-0.3, swell=0.4)
band.play("bassoon", [(beat(at["so"]), 0.8, "A3", 0.32), (beat(at["so"]) + 1, 0.8, "G3", 0.3), (beat(at["gently"]), 1.4, "F3", 0.28)], gain=-6, pan=-0.3, swell=0.4)
band.play("bassoon", [(beat(at["sighed"]), 1.6, "A3", 0.5), (beat(at["sighed"]) + 1.6, 2.6, "D3", 0.45)], gain=-3, pan=-0.3, swell=0.55)
# The candles: each leap is a run up the celesta, longer every time.
for when, run, strength in (
    (LEAP, ("D5", "F5", "A5", "D6"), 0.5),
    (at["now"] + 0.1, ("D5", "E5", "F5", "A5", "C6", "D6", "F6"), 0.55),
    (at["worse"] - 0.05, ("E5", "G5", "A#5", "C#6", "E6", "G6", "A6"), 0.62),
):
    band.play("celesta", [(beat(when) + k * 0.16, 0.9, note, strength + 0.02 * k) for k, note in enumerate(run)], gain=-7, pan=0.2)
# The knight: a horn, far off and then near.
band.play("french horn", [(beat(2.6), 1, "A3", 0.2), (beat(2.6) + 1, 1.6, "D4", 0.22)], gain=-12, pan=0.55, swell=0.3)
t0 = beat(at["then"])
band.play("french horn", [(t0, 0.7, "D3", 0.55), (t0 + 0.75, 0.7, "A3", 0.6), (t0 + 1.5, 2.2, "D4", 0.66)], gain=-4, pan=0.35, swell=0.35)
band.play("french horn", [(beat(at["looked"]), 3.0, ["A#2", "F3"], 0.3)], gain=-7, pan=0.35, swell=0.5)
# The cake: the waltz comes back in the major, and ends on a ring.
home = beat(at["perfect"] + 0.05)
last = beat(said("open", 0) - 0.05)
major = (("F2", ("F3", "A3", "D4")), ("C3", ("E3", "A#3", "D4")), ("A2", ("E3", "G3", "C4")), ("D3", ("F3", "A3", "C4")), ("A#2", ("D3", "F3", "A3")), ("C3", ("E3", "A#3")))
bar, i = home, 0
while bar + 3 <= last:
    low, chord = major[i % len(major)]
    band.play("pizzicato", [(bar, 1, low, 0.55), (bar + 1, 0.7, list(chord[:2]), 0.32), (bar + 2, 0.7, list(chord[:2]), 0.28)], gain=-2, pan=-0.15)
    band.play("french horn", [(bar, 2.9, chord[1], 0.2)], gain=-11, pan=0.35, swell=0.4)
    tune = (("A5", "C6"), ("A#5", "G5"), ("E5", "G5"), ("F5", "A5"), ("D5", "F5"), ("E5", "G5"))[i % 6]
    band.play("celesta", [(bar, 1.8, tune[0], 0.34), (bar + 2, 1, tune[1], 0.28)], gain=-4, pan=0.2)
    bar, i = bar + 3, i + 1
end = last
band.play("pizzicato", [(end, 2, ["F2", "F3", "A3", "C4"], 0.6)], gain=-1)
band.play("celesta", [(end, 4, "F5", 0.42), (end + 0.33, 4, "A5", 0.4), (end + 0.66, 4, "C6", 0.4), (end + 1.0, 4, "F6", 0.45)], gain=-2, pan=0.2)
band.play("french horn", [(end, 4, ["F3", "C4"], 0.3)], gain=-8, swell=0.3)

# While the wicks smoke, two small notes keep the dark from being silent.
band.play("celesta", [(beat(at["blew"] + 0.75), 1.4, "A5", 0.3), (beat(at["blew"] + 1.2), 1.6, "E5", 0.26)], gain=-3, pan=0.2)

music = band.render(LENGTH)
# The band and the objects step back while a word is said, so the voice stays well above them.
talking = np.zeros(len(music))
for w in words:
    talking[max(0, int((w["s"] - 0.12) * RATE)) : int((w["e"] + 0.12) * RATE)] = 1
talking = uniform_filter1d(talking, RATE // 5)
blow, relit = at["blew"] + 0.05, at["who"] + 1.25
total = mix(
    HERE / "bed.wav",
    music * 0.55,
    (hit("perc_swash", 0.55, 0.9), 0.0, -13),
    (hit("perc_snap", 1.3, 0.25), LEAP, -18),
    (hit("perc_snap", 1.0, 0.25), at["now"] + 0.1, -16),
    (hit("perc_snap", 0.8, 0.3), at["worse"] - 0.05, -15),
    (hit("perc_swoosh", 0.7, 0.8), blow, -10),
    (hit("perc_snap2", 1.6, 0.15), blow + 0.24, -18),
    (hit("perc_snap2", 1.4, 0.15), blow + 0.42, -18),
    (hit("perc_snap2", 1.2, 0.15), blow + 0.6, -18),
    (hit("drum_cymbal_soft", 1.7, 0.7), at["perfect"] - 0.02, -15),
    (hit("perc_bell", 1.0, 1.6), at["cake"] + 0.15, -22),
    (hit("perc_swash", 1.2, 0.5), relit - 0.7, -18),
    (hit("perc_snap", 1.2, 0.25), relit + 0.5, -18),
)
soundfile.write(HERE / "bed.wav", total * (1 - 0.5 * talking)[:, None], RATE, subtype="FLOAT")
