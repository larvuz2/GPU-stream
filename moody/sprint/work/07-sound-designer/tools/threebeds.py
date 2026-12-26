# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Beds for three films not yet drawn: V77, V74, and V78.

    /opt/moody-tools/bin/python threebeds.py

V77, a telephone building turned with its staff inside, is an office that never misses a beat: bells ring, a
wordless murmur of calls goes on, a steady plucked walk keeps time, and under it all the house creaks round, slowly,
until it sets down with a thud and one bright chime. V74, a goldfish whose bowl a paw pushes to the window, is water
and a far sea: the paw is a low padding, each push a short slide of glass on wood with the water slopping after it,
a night between the first pushes, then three close together, and the sea opening wide when the bowl arrives. V78, a
race of raindrops, is rain on a roof with a tune for each racer: the fat drop's low notes run ahead, slow, and
stop; the small one's high notes start late, find the track, and slide past. Each writes `media/<card>-bed.flac` and
a `.json` whose `turns` are the seconds the picture should change on.
"""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

import numpy as np
import synth
from mix import master
from morebeds import MEDIA, noise, swell
from nightbeds import bus
from synth import RATE, hz
from v55 import swept


def murmur(out: np.ndarray, at: float, pitch: float, seed: int, pan: float) -> None:
    """A few muffled syllables of somebody on a call, without words."""
    rng = np.random.default_rng(seed)
    for i in range(int(rng.integers(3, 7))):
        t = synth.seconds(0.11)
        note = pitch * rng.uniform(0.85, 1.2)
        wave = (synth.sine(note, t) + 0.5 * synth.sine(note * 2, t) + 0.25 * synth.sine(note * 3.1, t)) * np.sin(np.pi * t / 0.11) ** 2
        synth.place(out, synth.stereo(wave, pan), at + 0.13 * i, 0.035)


def exchange() -> tuple[np.ndarray, dict[str, object]]:
    """V77: turning from the first second, set down at 15 s."""
    out = bus(19.0)
    out += noise(19.0, 150, 900, 770) * 0.01
    for i, at in enumerate((0.0, 2.6, 6.2, 9.7, 12.4)):
        for k in range(8):
            synth.place(out, synth.bell(hz("B5") * (1 + 0.02 * (k % 2)), 0.18, -0.5 + 0.25 * (i % 4)), at + 0.045 * k, 0.16)
    for i, at in enumerate(np.arange(0.7, 14.5, 0.9)):
        murmur(out, float(at), 170 + 45 * (i % 4), 771 + i, 0.6 * (-1) ** i)
    walk = ("C3", "G3", "E3", "G3", "A2", "E3", "C3", "E3", "F2", "C3", "A2", "C3", "G2", "D3", "B2", "D3")
    tune = ("E5", "G5", "C5", "E5", "A5", "G5", "F5", "D5")
    for i, at in enumerate(np.arange(0.0, 14.8, 0.45)):
        synth.place(out, synth.pluck(hz(walk[i % 16]), 0.9, -0.15, 780 + i % 16), float(at), 0.34)
        if i % 2:
            synth.place(out, synth.pluck(hz(tune[(i // 2) % 8]), 0.8, 0.3, 800 + i % 8), float(at), 0.16)
    for i, at in enumerate((0.3, 3.3, 5.6, 8.1, 10.8, 13.2)):
        t = synth.seconds(1.2)
        groan = synth.saw(62 + 14 * np.sin(2.2 * t + i) + 5 * np.sin(31 * t), t)
        synth.place(out, synth.stereo(synth.filtered(groan, synth.LowpassFilter(700))) * swell(1.2), at, 0.2)
    synth.place(out, synth.boom(60, 1.2, 790), 15.0, 0.55)
    for i, note in enumerate(("C5", "E5", "G5", "C6")):
        synth.place(out, synth.bell(hz(note), 3.0, -0.3 + 0.2 * i), 15.4 + 0.1 * i, 0.26)
    for note in ("C3", "G3", "E4"):
        synth.place(out, synth.pad(hz(note), 3.8, 0.3, 1.2, 1500), 15.2, 0.13)
    return synth.room(out, 0.45, 0.14), {"turning_from": 0.0, "rings": [0.0, 2.6, 6.2, 9.7, 12.4],
                                         "creaks": [0.3, 3.3, 5.6, 8.1, 10.8, 13.2], "set_down": 15.0}


def bowl() -> tuple[np.ndarray, dict[str, object]]:
    """V74: the first push at 3 s, a second night at 7 s, three pushes from 11 s, at the window from 15.5 s."""
    out = bus(20.0)
    t = synth.seconds(20.0)
    sea = np.interp(t, [0, 14.8, 16.2, 20.0], [0.25, 0.3, 1.0, 0.8]) * (0.5 + 0.5 * np.sin(2 * np.pi * t / 4.6) ** 2)
    out += noise(20.0, 120, 1300, 810) * sea[:, None] * 0.07
    for i, at in enumerate((0.9, 1.9, 4.4, 6.1, 8.2, 10.3, 12.0, 13.9, 17.9)):
        synth.place(out, swept(500 + 40 * (i % 3), 1300 + 80 * (i % 3), 0.07, 0.3 * (-1) ** i), at, 0.11)
    for night in (0.0, 7.0):
        for i, note in enumerate(("E4", "B4", "G4", "F#4")):
            synth.place(out, synth.bell(hz(note), 2.4, -0.3 + 0.2 * i), night + 0.05 + 0.85 * i, 0.15)
        for note in ("E2", "B2", "G3"):
            synth.place(out, synth.pad(hz(note), 5.0, 1.0, 1.5, 900), night + 0.2, 0.12)
    for i, at in enumerate((0.3, 0.9, 1.6, 2.4, 7.8, 8.6)):
        synth.place(out, synth.boom(70, 0.25, 820 + i), at, 0.16 + 0.03 * i)
    pushes = (3.0, 9.4, 11.4, 12.7, 14.0)
    for i, at in enumerate(pushes):
        synth.place(out, synth.boom(110, 0.2, 830 + i), at - 0.05, 0.3)
        synth.place(out, noise(0.45, 700, 3200, 831 + i) * swell(0.45), at, 0.28)
        synth.place(out, swept(420, 220, 0.3, -0.2), at + 0.3, 0.14)
        synth.place(out, swept(260, 520, 0.22, 0.2), at + 0.55, 0.1)
        synth.place(out, synth.pluck(hz(("E4", "F#4", "G4", "A4", "B4")[i]), 1.4, 0.0, 840 + i), at + 0.5, 0.35)
    for note in ("G2", "D3", "B3", "F#4"):
        synth.place(out, synth.pad(hz(note), 4.6, 1.0, 1.4, 2000), 15.4, 0.17)
    for i, note in enumerate(("G4", "B4", "D5", "F#5", "A5", "B5")):
        synth.place(out, synth.bell(hz(note), 2.8, -0.5 + 0.2 * i), 15.6 + 0.22 * i, 0.24)
    return synth.room(out, 0.7, 0.2), {"paw": 0.3, "pushes": list(pushes), "second_night": 7.0, "at_the_window": 15.5}


def race() -> tuple[np.ndarray, dict[str, object]]:
    """V78: a swallow at 2.5 s, the fat drop away at 4 s and stopped at 10.5, the small one past it at 14 s."""
    out = bus(18.0)
    out += noise(18.0, 900, 6000, 850) * 0.014
    rng = np.random.default_rng(851)
    for i, at in enumerate(rng.uniform(0, 18.0, 110)):
        synth.place(out, synth.tick(852 + i), float(at), float(rng.uniform(0.1, 0.4)))
    for i, note in enumerate(("D6", "A5", "D6")):
        synth.place(out, synth.pluck(hz(note), 0.6, -0.2, 860 + i), 0.05 + 0.5 * i, 0.3)
    synth.place(out, swept(250, 900, 0.18), 2.5, 0.4)
    synth.place(out, synth.bell(hz("A4"), 1.2), 2.65, 0.3)
    at, gap = 4.0, 0.28
    for i in range(20):
        if at > 10.3:
            break
        synth.place(out, synth.pluck(hz(("D3", "F#3", "A3", "B3")[i % 4]), 0.7, -0.45, 870 + i % 8), at, 0.45)
        at += gap
        gap *= 1.08 if at > 7.5 else 0.98
    synth.place(out, swept(800, 300, 3.0, -0.4), 4.0, 0.04)
    synth.place(out, synth.pluck(hz("C#3"), 2.0, -0.45, 880), 10.5, 0.4)
    for i, at in enumerate((5.0, 6.6, 8.4, 11.4)):
        synth.place(out, synth.bell(hz("E6"), 0.4, 0.45), at, 0.14)
    for i, note in enumerate(("D5", "E5", "F#5", "A5", "B5", "D6", "E6", "F#6")):
        synth.place(out, synth.pluck(hz(note), 0.6, -0.45 + 0.12 * i, 890 + i), 12.2 + 0.22 * i, 0.34)
    synth.place(out, swept(400, 1600, 1.8, 0.0), 12.2, 0.07)
    synth.place(out, synth.whoosh(0.6, 881), 13.7, 0.3)
    for note in ("D3", "A3", "F#4"):
        synth.place(out, synth.pad(hz(note), 3.9, 0.2, 1.2, 1800), 14.1, 0.15)
    for i, note in enumerate(("D5", "F#5", "A5", "D6")):
        synth.place(out, synth.bell(hz(note), 2.6, -0.3 + 0.2 * i), 14.1 + 0.12 * i, 0.28)
    return synth.room(out, 0.55, 0.16), {"small_one": 0.0, "swallow": 2.5, "fat_one_away": 4.0, "fat_one_stops": 10.5,
                                         "small_one_in_the_track": 12.2, "passes": 14.0}


def main() -> None:
    """Write the three beds and what a picture needs to cut to them."""
    for card, title, piece in (("V77", "The building that turned around with everybody inside", exchange),
                               ("V74", "The goldfish and the paw", bowl), ("V78", "The race on the window", race)):
        sound, turns = piece()
        ends = round(0.3 * RATE)
        sound[-ends:] *= np.linspace(1, 0, ends)[:, None]
        with tempfile.TemporaryDirectory() as folder:
            premix = Path(folder) / "premix.wav"
            synth.write(premix, sound)
            lufs, peak = master(premix, MEDIA / f"{card}-bed.flac", ["-c:a", "flac", "-sample_fmt", "s16"])
        facts = {"card": card, "title": title, "seconds": len(sound) / RATE, "turns": turns, "lufs": lufs,
                 "true_peak_dbtp": peak, "credits": ["Music and effects: synthesized in code by the Sound designer"],
                 "remake": "/opt/moody-tools/bin/python moody/sprint/work/07-sound-designer/tools/threebeds.py"}
        (MEDIA / f"{card}-bed.json").write_text(json.dumps(facts, indent=2) + "\n", encoding="utf-8")
        print(card, lufs, peak, len(sound) / RATE)


if __name__ == "__main__":
    main()
