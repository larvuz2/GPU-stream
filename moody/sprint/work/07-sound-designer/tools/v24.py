# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V24's final sound: a story told in knocks, under the maker's voice.

    /opt/moody-tools/bin/python v24.py FOLDER DRAFT.mp4 OUT.mp4

`FOLDER` holds the maker's `voice.wav` and `voice.motion.json`, spoken and paused as their `remake.sh` does. The
picture moves on cues anchored to those words (`motion/V24/scene.py`), so every effect is placed the same way:
small taps inside the shell, wind for the snow, a fire from the hearth on, the crack, the eye, the hatch, the
sneeze and its sparks, four heavy knocks on the door that grow, the mother's breath at the window, and a warm
chord under the end card. The draft's own sound is replaced whole.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import synth
from mix import finish, load, under
from pedalboard import HighpassFilter, LowpassFilter
from synth import RATE, hz

LENGTH = 25.8


def noise(length: float, low: float, high: float, seed: int) -> np.ndarray:
    """Noise between two frequencies, in stereo."""
    raw = np.random.default_rng(seed).standard_normal(round(length * RATE))
    return synth.stereo(synth.filtered(raw, HighpassFilter(low), LowpassFilter(high)))


def tap(seed: int) -> np.ndarray:
    """A small beak on the inside of a shell: a hollow tick."""
    t = synth.seconds(0.25)
    body = (synth.sine(420, t) + 0.5 * synth.sine(690, t)) * np.exp(-t / 0.028) * np.minimum(1, t * 1500)
    return synth.stereo(body * 0.55) + noise(0.25, 900, 4000, seed) * np.exp(-t / 0.006)[:, None] * 0.35


def bang(seed: int) -> np.ndarray:
    """Something huge knocking on a wooden door."""
    t = synth.seconds(0.6)
    body = (synth.sine(72, t) + 0.7 * synth.sine(131, t) + 0.3 * synth.sine(240, t)) * np.exp(-t / 0.09)
    return synth.stereo(np.tanh(2 * body) * 0.6) + noise(0.6, 200, 1800, seed) * np.exp(-t / 0.025)[:, None] * 0.5


def fire(length: float, seed: int) -> np.ndarray:
    """A hearth: a soft roar and scattered crackles."""
    out = noise(length, 80, 450, seed) * 0.12
    random = np.random.default_rng(seed + 1)
    for i, at in enumerate(np.sort(random.uniform(0, length - 0.05, int(length * 6)))):
        t = synth.seconds(0.02)
        synth.place(out, noise(0.02, 1500, 7000, seed + 2 + i) * np.exp(-t / 0.002)[:, None], float(at), float(random.uniform(0.1, 0.45)))
    return out


def main() -> None:
    """Build the story's sound around the voice and put both on the picture."""
    folder, video, out = (Path(a).resolve() for a in sys.argv[1:4])
    words = json.loads((folder / "voice.motion.json").read_text(encoding="utf-8"))

    def at(word: str, frames: int = 0, nth: int = 0) -> float:
        starts = [w["s"] for w in words if w["w"].strip(".,?!").lower() == word]
        return max(starts[nth] + frames / 30, 0.0)

    size = round(LENGTH * RATE)
    spoken, bed, marks = (np.zeros((size, 2)) for _ in range(3))
    synth.place(spoken, synth.filtered(load(folder / "voice.wav"), HighpassFilter(75)), 0)
    spoken *= 0.6 / np.max(np.abs(spoken))

    t = synth.seconds(LENGTH)
    drone = synth.sine(55, t) + 0.5 * synth.sine(82.5, t) + 0.25 * synth.sine(110.4, t)
    bed += synth.stereo(drone * np.interp(t, [0, 16, 16.8, 20, 20.6, LENGTH], [0.05, 0.05, 0.1, 0.12, 0.03, 0.02]))
    snow, hearth = at("ada", -3), at("and", -2)
    gust = synth.seconds(hearth - snow)
    bed_wind = noise(hearth - snow, 200, 900, 5) * (0.6 + 0.4 * np.sin(2.6 * gust))[:, None]
    synth.place(bed, bed_wind * synth.envelope(hearth - snow, 0.2, 0.3)[:, None], snow, 0.35)
    burning = fire(LENGTH - hearth, 20)
    burning *= np.minimum(1, synth.seconds(LENGTH - hearth) / 0.4)[: len(burning), None]
    synth.place(bed, burning, hearth, 0.55)

    for i, when in enumerate((0.0, at("knocking"), at("inside"))):
        synth.place(marks, tap(30 + i), when, 0.8)
    for i, when in enumerate((at("knocked"), at("three"), at("times", 2))):
        synth.place(marks, tap(40 + i), when, 0.85 + 0.1 * i)
    crack = at("crack")
    random = np.random.default_rng(50)
    for i, step in enumerate((0.0, 0.07, 0.19, 0.38, 0.52, 0.8, 0.9, 1.25, 1.45)):
        t_ = synth.seconds(0.08)
        piece = noise(0.08, 1200, 8000, 51 + i) * np.exp(-t_ / 0.009)[:, None]
        synth.place(marks, piece, crack + step, float(random.uniform(0.4, 0.8)))
    for i, note in enumerate(("E5", "B5", "F#6")):
        synth.place(marks, synth.bell(hz(note), 1.8, -0.3 + 0.3 * i), at("something", -12) + 0.08 * i, 0.22)
    hatch = at("baby", -2)
    synth.place(marks, synth.boom(90, 0.7, 60), hatch, 0.35)
    for i, note in enumerate(("C5", "E5", "G5", "C6")):
        synth.place(marks, synth.pluck(hz(note), 1.0, -0.3 + 0.2 * i, 61 + i), hatch + 0.06 * i, 0.35)
    sneeze = at("sneezed")
    breath_in = synth.seconds(0.4)
    synth.place(marks, noise(0.4, 600, 2500, 65) * ((breath_in / 0.4) ** 2)[:, None], sneeze - 0.45, 0.25)
    burst = synth.seconds(0.5)
    synth.place(marks, noise(0.5, 900, 7000, 66) * np.exp(-burst / 0.07)[:, None], sneeze, 0.55)
    for i in range(10):
        synth.place(marks, synth.tick(70 + i), sneeze + 0.05 + 0.08 * i + float(random.uniform(0, 0.03)), 0.55 * (1 - i / 12))
    door = (at("knocked", -2, 1), at("much", -2), at("much", -1, 1), at("louder", 2))
    for i, when in enumerate(door):
        synth.place(marks, bang(80 + i), when, 0.75 + 0.15 * i)
        if i == 0:
            synth.place(marks, bang(90), when + 0.22, 0.6)
    mother = at("mother", -6)
    breathing = synth.seconds(1.8)
    synth.place(marks, noise(1.8, 60, 380, 91) * (np.sin(np.pi * breathing / 1.8) ** 2)[:, None], mother, 0.8)
    for i, note in enumerate(("A2", "E3", "A3", "C#4")):
        synth.place(bed, synth.pad(hz(note), LENGTH - mother - 0.2 * i, 1.2, 0.3, 1300), mother + 0.2 * i, 0.16)
    end = at("open", -4)
    for i, note in enumerate(("A4", "C#5", "E5", "A5")):
        synth.place(marks, synth.bell(hz(note), 2.6, -0.3 + 0.2 * i), end + 0.3 * i, 0.2)

    rest = under(bed, spoken, 15) + under(synth.room(marks, 0.4, 0.14), spoken, 9)
    finish(video, out, spoken, rest, 0.2)


if __name__ == "__main__":
    main()
