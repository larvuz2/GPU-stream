# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""A bed for V67, a clay snail that wants a strawberry, made before the picture.

    /opt/moody-tools/bin/python v67bed.py

The turns follow the story of the Scout's seven-second trial, spread over 18 s. A plucked tiptoe tune plays while
the snail looks; when it stretches, the tune stretches with it, one note sliding up and thinning until it breaks
with a squeak. It climbs on rising plucks with a wet squelch each step, the stem creaks down under its weight,
the berry lands on a soft low note, three small bites follow, and a last slide is left for the second joke. Writes
`media/V67-bed.flac` and a `.json` whose `turns` are the seconds the picture should change on.
"""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

import numpy as np
import soundfile
import synth
from mix import master
from morebeds import noise
from synth import RATE, hz

LENGTH = 18.0
MEDIA = Path(__file__).parent.parent / "media"
TURNS = {"look": 0.0, "stretch": 2.0, "give_up": 4.0, "climb": 5.5, "stem_bends": 9.0, "berry_down": 11.5,
         "bites": 12.5, "second_joke": 15.0, "end_line": 16.0}


def squeak(start: float, end: float, length: float) -> np.ndarray:
    """Wet clay on clay: a sliding tone roughened by a fast tremble."""
    t = synth.seconds(length)
    pitch = start * (end / start) ** (t / length)
    tremble = 0.65 + 0.35 * np.sin(2 * np.pi * 38 * t)
    return synth.stereo((synth.sine(pitch, t) + 0.25 * synth.sine(2 * pitch, t)) * tremble * np.sin(np.pi * t / length))


def squelch(seed: int) -> np.ndarray:
    """One step of a snail: a short soft slap of clay."""
    t = synth.seconds(0.18)
    return noise(0.18, 250, 1600, seed) * (np.exp(-t / 0.04) * np.minimum(1, t / 0.02))[:, None]


def main() -> None:
    """Write the bed and what a picture needs to cut to it."""
    out = np.zeros((round(LENGTH * RATE), 2))
    for i, at in enumerate((0.0, 0.4, 0.8, 1.2, 1.6)):
        synth.place(out, synth.pluck(hz(("C4", "E4", "G4", "E4", "A4")[i]), 0.7, -0.2, 10 + i), at, 0.45)
    t = synth.seconds(TURNS["give_up"] - TURNS["stretch"])
    u = t / t[-1]
    long_note = synth.sine(hz("A4") * 2 ** u * (1 + 0.012 * u * np.sin(2 * np.pi * 7 * t)), t)
    synth.place(out, synth.stereo(long_note * np.minimum(1, t / 0.05) * (1 - 0.5 * u) * np.minimum(1, (t[-1] - t) / 0.02)), TURNS["stretch"], 0.22)
    synth.place(out, squeak(1400, 1900, 0.25), 3.6, 0.2)
    synth.place(out, squeak(700, 240, 0.55), TURNS["give_up"], 0.3)
    for i, note in enumerate(("E3", "D#3")):
        synth.place(out, synth.pluck(hz(note), 0.9, 0.0, 20 + i), 4.6 + 0.4 * i, 0.45)
    steps = ("C4", "D4", "E4", "F4", "G4", "A4", "B4")
    for i, note in enumerate(steps):
        at = TURNS["climb"] + 0.5 * i
        synth.place(out, synth.pluck(hz(note), 0.6, -0.4 + 0.13 * i, 30 + i), at, 0.45)
        synth.place(out, squelch(40 + i), at, 0.4)
    creak = synth.seconds(TURNS["berry_down"] - TURNS["stem_bends"])
    grain = np.sign(np.sin(2 * np.pi * np.cumsum(28 - 16 * creak / creak[-1]) / RATE))
    wood = synth.sine(330 - 110 * creak / creak[-1], creak) * np.maximum(0, grain)
    synth.place(out, synth.stereo(wood * np.sin(np.pi * creak / creak[-1]) ** 0.5), TURNS["stem_bends"], 0.14)
    synth.place(out, synth.boom(70, 1.0, 50), TURNS["berry_down"], 0.35)
    synth.place(out, synth.bell(hz("C5"), 1.6), TURNS["berry_down"], 0.35)
    for i, at in enumerate((12.5, 13.1, 13.7)):
        synth.place(out, squelch(60 + i), at, 0.55)
        synth.place(out, squeak(500 + 90 * i, 800 + 90 * i, 0.14), at + 0.18, 0.2)
        synth.place(out, synth.pluck(hz(("E4", "G4", "C5")[i]), 1.0, 0.2, 70 + i), at, 0.35)
    synth.place(out, squeak(900, 1500, 0.3), TURNS["second_joke"], 0.25)
    synth.place(out, squeak(1500, 300, 0.45), TURNS["second_joke"] + 0.35, 0.25)
    for i, note in enumerate(("C3", "G3", "E4", "C5")):
        synth.place(out, synth.pluck(hz(note), 2.0, -0.3 + 0.2 * i, 80 + i), TURNS["end_line"] + 0.05 * i, 0.5)
    out += noise(LENGTH, 2500, 6000, 90) * 0.006

    out = synth.room(out, 0.3, 0.1)
    ends = round(0.3 * RATE)
    out[-ends:] *= np.linspace(1, 0, ends)[:, None]
    with tempfile.TemporaryDirectory() as folder:
        premix = Path(folder) / "premix.wav"
        soundfile.write(premix, out, RATE, subtype="FLOAT")
        lufs, peak = master(premix, MEDIA / "V67-bed.flac", ["-c:a", "flac", "-sample_fmt", "s16"])
    facts = {"card": "V67", "title": "The snail and the strawberry", "seconds": LENGTH, "turns": TURNS, "lufs": lufs,
             "true_peak_dbtp": peak, "credits": ["Music and effects: synthesized in code by the Sound designer"],
             "remake": "/opt/moody-tools/bin/python moody/sprint/work/07-sound-designer/tools/v67bed.py"}
    (MEDIA / "V67-bed.json").write_text(json.dumps(facts, indent=2) + "\n", encoding="utf-8")
    print(f"V67 bed: {lufs:.1f} LUFS, {peak:.1f} dBTP")


if __name__ == "__main__":
    main()
