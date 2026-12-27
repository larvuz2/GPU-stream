# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V112's sound: the maker's voice, a banjo ride for the camel, and recorded strikes for every synthesized effect.

    /opt/moody-tools/bin/python v112.py <empty work folder>

The voice is spoken by the maker's `speak`. Banjo and upright bass pedal while the camel does and stop when he
stops beside the duck, whose two squeaks a clarinet plays. They go faster from 6.4 s, an oboe greets the van's
picture, and the view from the side gets a slow dulcimer with a viola that climbs as the ray bends up. The chain
is a rim tick at the turns the maker's draft clicked, the chimes are a triangle, and the slurp is a tabla's bass
drum. There is no wind: no recording of one is at hand.
"""

from __future__ import annotations

import importlib
import importlib.util
import os
import sys
from pathlib import Path

import numpy as np

from finalmix import RATE, deliver, fit, open_film
from struck import strike

COMMIT = "993f168a"
SECONDS = 30.0
BEAT = 60 / 112


def ride(band) -> np.ndarray:
    """The score, its notes written in seconds."""
    players = band.Band(bpm=60, seed=112, room=0.3)
    rolls = [["D3", "A3", "D4", "F#4"], ["G3", "B3", "D4", "G4"], ["D3", "A3", "D4", "F#4"], ["A2", "A3", "C#4", "E4"]]
    roots = ["D2", "G2", "D2", "A1"]
    banjo, bass = [], []
    for first, last, step in ((0.05, 2.7, BEAT / 2), (4.9, 6.4, BEAT / 2), (6.4, 12.8, BEAT / 3), (24.1, 27.0, BEAT / 3)):
        for k in range(int((last - first) / step)):
            at = first + k * step
            chord = int(at / (2 * BEAT)) % 4
            banjo.append((at, step, rolls[chord][(0, 2, 1, 3)[k % 4]], 0.5 if k % 4 == 0 else 0.36))
        for k in range(int((last - first) / BEAT)):
            at = first + k * BEAT
            bass.append((at, 0.4, roots[int(at / (2 * BEAT)) % 4], 0.45))
    players.play("banjo", banjo, gain=-4, pan=-0.25)
    hammered = []
    for number in range(10):
        at = 13.1 + number * 4 * BEAT / 2
        chord = rolls[number % 4]
        hammered += [(at + i * BEAT / 2, 0.8, note, 0.34) for i, note in enumerate(chord)]
        bass.append((at, 1.9 * BEAT, roots[number % 4], 0.35))
    players.play("dulcimer", [note for note in hammered if note[0] < 23.8], gain=-3, pan=0.2)
    players.play("upright bass", bass + [(28.2, 1.7, "D2", 0.55)])
    climb = [(16.6, 0.8, "D4", 0.35), (17.4, 0.8, "F#4", 0.4), (18.2, 0.8, "A4", 0.45), (19.0, 1.4, "D5", 0.5)]
    players.play("viola", climb, gain=-3, swell=0.25)
    tune = [(10.6, 0.3, "F#5", 0.45), (10.9, 0.3, "A5", 0.45), (11.2, 0.9, "D6", 0.4),
            (24.3, 0.5, "A4", 0.4), (24.85, 0.5, "D5", 0.4), (25.4, 0.5, "F#5", 0.4), (26.0, 1.1, "E5", 0.4),
            (28.3, 1.6, "D5", 0.35)]
    players.play("oboe", tune, gain=-4, pan=0.15)
    players.play("banjo", [(28.2, 1.7, ["D3", "A3", "D4", "F#4", "A4"], 0.5)], gain=-4, pan=-0.25)
    return players.render(SECONDS)


def clicks() -> np.ndarray:
    """The seconds at which the maker's chain clicked: their road ridden, as the shader's pedals turn."""
    t = np.arange(round(SECONDS * RATE)) / RATE

    def since(at: float) -> np.ndarray:
        return np.maximum(t - at, 0)

    def idled(a: float, b: float) -> np.ndarray:
        k = np.clip((t - a) / (b - a), 0, 1)
        return (b - a) * (k**3 - 0.5 * k**4) + since(b)

    ridden = 4.0 * (t - idled(2.6, 3.4) + idled(4.7, 5.3)) + 2.25 * (t - 6.4 + np.sqrt((t - 6.4) ** 2 + 0.4))
    turns = t[1:][np.diff(np.floor(ridden * 1.6)) > 0]
    return turns[((turns < 3.1) | (turns >= 4.9)) & (turns < 13.0) | ((turns >= 24.0) & (turns < 26.8))]


def main(work: Path) -> None:
    """Write `V112.mp4`, with `voice.wav` and `bed.wav` for `scorecheck.py`."""
    work = work.resolve()
    home = open_film(work, "03-shader-artist", "V112", COMMIT, ["v112"])
    band = importlib.import_module("band")
    os.environ["SPRINT_CLONE"] = "/tmp/sprint"
    spec = importlib.util.spec_from_file_location("v112_make", home / "v112/make.py")
    make = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(make)
    count = round(SECONDS * RATE)
    said = make.speak(work)[0]
    voice = fit(np.repeat(said[:, None], 2, axis=1) * 0.6 / np.abs(said).max(), count)

    effects = np.zeros((count, 2))

    def put(sound: np.ndarray, at: float, gain: float) -> None:
        band.place(effects, sound, at, gain)

    tick = strike(band, "rim", 1.6, 0.05)
    for at in clicks():
        put(tick, at, -26)
    rush = band.hit("perc_swoosh", 1.0, 0.7)
    for at in (9.4, 13.0, 24.0):
        # the rush is loudest at its cut, so it starts as much earlier as its peak is late
        put(rush, at - np.argmax(np.abs(rush).max(1)) / RATE, -14)
    for at, pitch, gain in ((10.6, 1.0, -17), (19.0, 1.2, -17), (19.15, 1.5, -19), (26.9, 1.3, -18)):
        put(strike(band, "triangle", pitch, 1.0), at, gain)
    squeak = band.Band(bpm=60, seed=3, room=0.15, loose=0.0)
    squeak.play("clarinet", [(3.45, 0.13, "C6", 0.8), (3.66, 0.2, "F6", 0.85)])
    squeaks = fit(squeak.render(SECONDS), count)
    gulp = band.hit("tabla_ghe4", 1.5, 0.35)
    for at in (27.3, 27.9):
        put(gulp, at, -14)

    deliver(work, "V112", voice, fit(ride(band), count) * 0.45 + effects + squeaks * 0.4)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
