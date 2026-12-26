# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Beds for V75 (the hermit crabs' shells) and V20 (the longest straight line over land), for their makers to cut to.

    /opt/moody-tools/bin/python beachbeds.py

Each writes `media/<card>-bed.flac` and `.json`, whose turns are the seconds a picture can cut to. V75 is a beach
with small feet: a crab cramped in a cup, a bucket that thumps down, the big one moving in, then one pop for each
shell that changes owner, each a step higher, and at last one tiny voice for the smallest shell. V20 is wind and
one long bowed note that climbs as the line grows, with a soft mark at each quarter of the way, and opens into a
chord where the line ends.
"""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

import numpy as np
import soundfile
import synth
from mix import master
from synth import RATE, hz
from v55 import noise, swept

MEDIA = Path(__file__).parent.parent / "media"


def surf(length: float, seed: int) -> np.ndarray:
    """Small waves: a low wash and a brighter fizz that come and go."""
    t = synth.seconds(length)
    swell = 0.35 + 0.65 * np.sin(np.pi * t / 4.2) ** 4
    return noise(length, 150, 900, seed) * swell[:, None] + noise(length, 2500, 7000, seed + 1) * (swell**3)[:, None] * 0.25


def steps(out: np.ndarray, at: float, count: int, pan: float, seed: int) -> None:
    """Little feet on sand: quick dry taps."""
    for i in range(count):
        synth.place(out, noise(0.03, 1500, 6000, seed + i, pan) * np.exp(-synth.seconds(0.03) / 0.006)[:, None], at + 0.09 * i, 0.35)


def pop(pitch: float, pan: float) -> np.ndarray:
    """A shell changing owner: a round upward blip over a struck note."""
    out = np.zeros((round(1.0 * RATE), 2))
    synth.place(out, swept(pitch * 0.6, pitch * 1.3, 0.09, pan), 0.0, 0.8)
    synth.place(out, synth.bell(pitch, 0.9, pan), 0.05, 0.45)
    return out


def shells() -> tuple[np.ndarray, dict]:
    """V75's bed and its turns."""
    turns = {"cramped": 0.0, "bucket": 3.0, "big_moves_in": 5.0, "hops": [7.5, 8.9, 10.3, 11.7, 13.1],
             "smallest_left": 14.8, "somebody_smaller": 16.0, "end_line": 18.0}
    out = surf(20.0, 750) * 0.07
    for i, note in enumerate(("D3", "C#3", "D3", "C#3", "D3")):
        synth.place(out, synth.pluck(hz(note), 0.7, -0.2, 10 + i), 0.0 + 0.55 * i, 0.5)
    for at in (0.3, 1.5, 2.3):
        synth.place(out, synth.tick(20), at, 0.6)
        synth.place(out, synth.bell(hz("A6"), 0.4, 0.2), at, 0.12)
    synth.place(out, synth.whoosh(0.6, 21), turns["bucket"] - 0.45, 0.4)
    synth.place(out, synth.boom(80, 0.7, 22), turns["bucket"], 0.8)
    synth.place(out, synth.bell(hz("G4"), 1.4), turns["bucket"], 0.3)
    steps(out, 3.9, 10, -0.5, 100)
    synth.place(out, swept(200, 420, 0.5), turns["big_moves_in"], 0.3)
    synth.place(out, synth.boom(110, 0.35, 23), turns["big_moves_in"] + 0.5, 0.5)
    for i, note in enumerate(("C3", "G3", "E4")):
        synth.place(out, synth.pluck(hz(note), 1.6, -0.2 + 0.2 * i, 30 + i), turns["big_moves_in"] + 0.6 + 0.05 * i, 0.4)
    for i, (at, note) in enumerate(zip(turns["hops"], ("C5", "D5", "E5", "G5", "A5"))):
        pan = -0.6 + 0.3 * i
        steps(out, at - 0.55, 5, pan, 200 + 10 * i)
        synth.place(out, pop(hz(note), pan), at, 0.8)
        synth.place(out, synth.pluck(hz(note) / 4, 0.8, pan, 40 + i), at, 0.4)
    synth.place(out, synth.pluck(hz("A3"), 1.2, 0.0, 50), turns["smallest_left"], 0.35)
    steps(out, turns["somebody_smaller"] - 0.5, 6, 0.6, 300)
    synth.place(out, pop(hz("C6"), 0.5), turns["somebody_smaller"] + 0.3, 0.55)
    for i, note in enumerate(("C3", "G3", "E4", "C5")):
        synth.place(out, synth.pluck(hz(note), 2.0, -0.3 + 0.2 * i, 60 + i), turns["end_line"] + 0.06 * i, 0.45)
    return out, turns


def walk() -> tuple[np.ndarray, dict]:
    """V20's bed and its turns."""
    turns = {"line_starts": 0.0, "quarter": 4.0, "half": 7.5, "three_quarters": 11.0, "line_ends": 14.5, "end_line": 17.0}
    length = 20.0
    t = synth.seconds(length)
    out = noise(length, 200, 1100, 760) * (0.6 + 0.4 * np.sin(2 * np.pi * t / 5.3))[:, None] * 0.055
    out += noise(length, 900, 2600, 761) * (np.sin(2 * np.pi * t / 7.1) ** 2)[:, None] * 0.018
    s = synth.seconds(turns["line_ends"])
    u = s / s[-1]
    pitch = hz("D3") * 2 ** u * (1 + 0.006 * np.minimum(1, s / 2) * np.sin(2 * np.pi * 5 * s))
    bowed = synth.saw(pitch, s) + synth.saw(pitch * 1.004, s, 0.4)
    bowed = synth.filtered(bowed, synth.LowpassFilter(1500), synth.HighpassFilter(90)) * (0.35 + 0.65 * u)
    bowed *= np.minimum(1, s / 0.15) * np.minimum(1, (s[-1] - s) / 0.3)
    synth.place(out, synth.stereo(bowed), 0.0, 0.11)
    synth.place(out, synth.pluck(hz("D2"), 2.5, 0.0, 1), 0.0, 0.6)
    for i, (name, note) in enumerate((("quarter", "A4"), ("half", "D5"), ("three_quarters", "F#5"))):
        synth.place(out, synth.bell(hz(note), 1.8, -0.4 + 0.4 * i), turns[name], 0.25)
    for note in ("D2", "A2", "F#3", "D4"):
        synth.place(out, synth.pad(hz(note), length - turns["line_ends"], 0.1, 1.5, 1800), turns["line_ends"], 0.13)
    synth.place(out, synth.boom(60, 1.6, 2), turns["line_ends"], 0.45)
    for i, note in enumerate(("D5", "F#5", "A5", "D6")):
        synth.place(out, synth.bell(hz(note), 2.2, -0.45 + 0.3 * i), turns["line_ends"] + 0.09 * i, 0.2)
    synth.place(out, synth.bell(hz("A5"), 2.0), turns["end_line"], 0.2)
    return out, turns


def main() -> None:
    """Write both beds and what a picture needs to cut to them."""
    for card, title, make in (("V75", "Everybody moves up", shells), ("V20", "The longest straight walk on Earth", walk)):
        out, turns = make()
        out = synth.room(out, 0.4, 0.12)
        ends = round(0.3 * RATE)
        out[-ends:] *= np.linspace(1, 0, ends)[:, None]
        with tempfile.TemporaryDirectory() as folder:
            premix = Path(folder) / "premix.wav"
            soundfile.write(premix, out, RATE, subtype="FLOAT")
            lufs, peak = master(premix, MEDIA / f"{card}-bed.flac", ["-c:a", "flac", "-sample_fmt", "s16"])
        facts = {"card": card, "title": title, "seconds": len(out) / RATE, "turns": turns, "lufs": lufs, "true_peak_dbtp": peak,
                 "credits": ["Music and effects: synthesized in code by the Sound designer"],
                 "remake": "/opt/moody-tools/bin/python moody/sprint/work/07-sound-designer/tools/beachbeds.py"}
        (MEDIA / f"{card}-bed.json").write_text(json.dumps(facts, indent=2) + "\n", encoding="utf-8")
        print(f"{card} bed: {lufs:.1f} LUFS, {peak:.1f} dBTP")


if __name__ == "__main__":
    main()
