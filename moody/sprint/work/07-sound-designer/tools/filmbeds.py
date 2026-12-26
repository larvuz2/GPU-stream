# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Beds for three films not yet drawn: V24, a knock from inside; V55, a robot at a red light; V08, down into the sea.

    /opt/moody-tools/bin/python filmbeds.py

V24 is mostly silence: knocks on wood that come closer together, over a drone barely there, and one hard knock at
the end. V55 is one patient plucked instrument, a tick for the red light, and a quick rising turn at green. V08
never stops: a drone and single notes that fall in pitch, come further apart, and lose their highs. Each writes
`media/<card>-bed.flac` and a `.json` whose `turns` are the seconds the picture should change on.
"""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

import numpy as np
import soundfile
import synth
from mix import master
from pedalboard import HighpassFilter, LowpassFilter
from synth import RATE, hz

LENGTH = 20.0
MEDIA = Path(__file__).parent.parent / "media"


def bus() -> np.ndarray:
    """An empty bus as long as a piece."""
    return np.zeros((round(LENGTH * RATE), 2))


def noise(length: float, low: float, high: float, seed: int) -> np.ndarray:
    """Noise between two frequencies, in stereo."""
    raw = np.random.default_rng(seed).standard_normal(round(length * RATE))
    return synth.stereo(synth.filtered(raw, HighpassFilter(low), LowpassFilter(high)))


def knock(seed: int) -> np.ndarray:
    """A knuckle on a wooden door: a short low body and a dry edge."""
    t = synth.seconds(0.35)
    body = (synth.sine(135, t) + 0.6 * synth.sine(212, t)) * np.exp(-t / 0.045) * np.minimum(1, t * 900)
    return synth.stereo(body * 0.6) + noise(0.35, 500, 2500, seed) * np.exp(-t / 0.012)[:, None] * 0.5


def door() -> tuple[np.ndarray, dict[str, object]]:
    """V24: two knocks, two, three, silence, and the last one."""
    out = bus()
    groups = ((0.0, 0.42), (5.0, 5.42), (9.5, 9.82, 10.14), (13.0, 13.25, 13.5, 13.75))
    for number, group in enumerate(groups):
        for i, at in enumerate(group):
            synth.place(out, knock(10 + i), at, 0.45 + 0.1 * number)
    synth.place(out, knock(30), 17.5, 1.1)
    synth.place(out, synth.boom(42, 2.4, 31), 17.5, 0.7)
    t = synth.seconds(LENGTH)
    drone = synth.sine(41.2, t) + 0.6 * synth.sine(43.7, t) + 0.3 * synth.sine(82.6, t)
    level = np.interp(t, [0, 9, 15.5, 16.2, 17.5, 17.6, LENGTH], [0.02, 0.04, 0.09, 0.0, 0.0, 0.05, 0.02])
    out += synth.stereo(drone * level)
    return synth.room(out, 0.55, 0.22), {"knocks": [list(g) for g in groups], "holds_breath": 16.2, "last_knock": 17.5}


def robot() -> tuple[np.ndarray, dict[str, object]]:
    """V55: waiting from the first frame, green at 13 s, and off."""
    out = bus()
    for i, (note, at) in enumerate((("C4", 0.0), ("E4", 1.6), ("G4", 3.2), ("E4", 4.8), ("A4", 6.4), ("G4", 8.0),
                                    ("E4", 9.6), ("D4", 11.2))):
        synth.place(out, synth.pluck(hz(note), 2.2, -0.15, 10 + i), at, 0.55)
    for i, at in enumerate(np.arange(0.8, 12.5, 1.0)):
        synth.place(out, synth.tick(40), float(at), 0.45 if i % 2 == 0 else 0.3)
    synth.place(out, synth.bell(hz("C6"), 1.5), 13.0, 0.5)
    for i, note in enumerate(("G4", "C5", "E5", "G5", "E5", "G5", "A5", "C6", "A5", "G5", "E5", "G5")):
        synth.place(out, synth.pluck(hz(note), 1.0, 0.3 * (-1) ** i, 60 + i), 13.6 + 0.3 * i, 0.55)
    for i, note in enumerate(("C3", "G3", "E4", "C5")):
        synth.place(out, synth.pluck(hz(note), 2.6, -0.3 + 0.2 * i, 80 + i), 17.4 + 0.04 * i, 0.55)
    return synth.room(out, 0.45, 0.14), {"waiting": 0.0, "green": 13.0, "goes": 13.6, "arrives": 17.4}


def deep() -> tuple[np.ndarray, dict[str, object]]:
    """V08: sinking, slower and emptier to the last frame."""
    out = bus()
    t = synth.seconds(LENGTH)
    fall = 2 ** (-1.2 * t / LENGTH)
    drone = synth.sine(73.4 * fall, t) + 0.5 * synth.sine(110 * fall, t) + 0.35 * synth.sine(146.8 * fall, t)
    out += synth.stereo(drone * np.minimum(1, 0.3 + t) * np.interp(t, [0, LENGTH], [0.14, 0.1]))
    water = np.random.default_rng(1).standard_normal(len(t))
    bright, dark = synth.filtered(water, LowpassFilter(1600), HighpassFilter(150)), synth.filtered(water, LowpassFilter(240))
    mixed = np.interp(t, [0, 12, LENGTH], [0, 1, 1])
    out += synth.stereo((bright * (1 - mixed) * 0.09 + dark * mixed * 0.2))
    at, gap, notes = 0.0, 0.7, ("A5", "F5", "D5", "A4", "F4", "D4", "A3", "F3", "D3")
    for i, note in enumerate(notes):
        synth.place(out, synth.bell(hz(note), 3.5, 0.5 * (-1) ** i), at, 0.35 - 0.015 * i)
        at += gap
        gap *= 1.24
    return synth.room(out, 0.85, 0.3, damping=0.7), {"surface": 0.0, "twilight": 5.0, "dark": 12.0, "never_ends": LENGTH}


def main() -> None:
    """Write the three beds and what a picture needs to cut to them."""
    for card, title, piece in (("V24", "A knock from inside", door), ("V55", "The robot at the red light", robot),
                               ("V08", "Down into the ocean", deep)):
        sound, turns = piece()
        ends = round(0.3 * RATE)
        sound[-ends:] *= np.linspace(1, 0, ends)[:, None]
        flac = MEDIA / f"{card}-bed.flac"
        with tempfile.TemporaryDirectory() as folder:
            premix = Path(folder) / "premix.wav"
            soundfile.write(premix, sound, RATE, subtype="FLOAT")
            lufs, peak = master(premix, flac, ["-c:a", "flac", "-sample_fmt", "s16"])
        facts = {"card": card, "title": title, "seconds": LENGTH, "turns": turns, "lufs": lufs, "true_peak_dbtp": peak,
                 "credits": ["Music and effects: synthesized in code by the Sound designer"],
                 "remake": "/opt/moody-tools/bin/python moody/sprint/work/07-sound-designer/tools/filmbeds.py"}
        (MEDIA / f"{card}-bed.json").write_text(json.dumps(facts, indent=2) + "\n", encoding="utf-8")
        print(card, lufs, peak)


if __name__ == "__main__":
    main()
