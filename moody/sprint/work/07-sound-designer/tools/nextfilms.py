# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Music for two films not yet drawn: V33, a line of ink that becomes a mountain, and V49, a storm in a bottle.

    /opt/moody-tools/bin/python nextfilms.py

V33 is one instrument, a plucked string: single notes far apart, then closer and doubled an octave down as the
mountain rises, a wide rolled chord at the summit, and one note to end on. V49 is quiet glass and water, a storm of
wind, rain, rolling thunder, and a driven low figure, and the same glass again with drops thinning out. Each writes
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


def ink() -> tuple[np.ndarray, dict[str, float]]:
    """V33: the line, the climb, the summit, and the rest."""
    out = bus()
    line = (("D3", 0.0), ("A3", 1.6), ("E3", 3.2))
    climb = ("D3", "F#3", "A3", "B3", "D4", "E4", "F#4", "A4", "B4", "D5", "E5", "F#5", "A5")
    for i, (note, at) in enumerate(line):
        synth.place(out, synth.pluck(hz(note), 3.5, -0.2 + 0.2 * i, 10 + i), at, 0.55)
    at, step = 4.8, 0.95
    for i, note in enumerate(climb):
        synth.place(out, synth.pluck(hz(note), 2.8, 0.35 * (-1) ** i, 30 + i), at, 0.35 + 0.02 * i)
        if i >= 5:
            synth.place(out, synth.pluck(hz(note) / 2, 2.8, -0.35 * (-1) ** i, 50 + i), at + 0.03, 0.2 + 0.015 * i)
        at += step
        step *= 0.9
    summit = round(at, 2)
    for i, note in enumerate(("D2", "A2", "D3", "A3", "D4", "F#4", "A4", "E5", "D6")):
        synth.place(out, synth.pluck(hz(note), LENGTH - summit, -0.5 + 0.125 * i, 70 + i), summit + 0.035 * i, 0.4)
    for i, (note, at) in enumerate((("F#4", 13.4), ("A4", 14.6), ("E4", 15.9), ("D4", 17.2), ("D3", 17.25), ("D5", 18.5))):
        synth.place(out, synth.pluck(hz(note), 3.0, 0.3 * (-1) ** i, 90 + i), at, 0.32)
    return synth.room(out, 0.7, 0.22), {"line": 0.0, "climb": 4.8, "summit": summit, "settles": 13.4, "last_note": 18.5}


def noise(length: float, low: float, high: float, seed: int) -> np.ndarray:
    """Noise between two frequencies, different in each ear."""
    rng = np.random.default_rng(seed)
    return np.stack([synth.filtered(rng.standard_normal(round(length * RATE)), HighpassFilter(low), LowpassFilter(high))
                     for _ in range(2)], axis=1)


def bottle() -> tuple[np.ndarray, dict[str, float]]:
    """V49: calm, the storm from 6 to 14 s with its thunder, and calm again."""
    calm, storm = bus(), bus()
    t = synth.seconds(LENGTH)
    for i, (note, at) in enumerate((("E6", 0.0), ("B5", 1.3), ("G#5", 2.7), ("C#6", 4.1), ("B5", 5.2),
                                    ("E6", 14.8), ("B5", 16.2), ("G#5", 17.4), ("E5", 18.5))):
        synth.place(calm, synth.bell(hz(note), 2.6, 0.4 * (-1) ** i), at, 0.17)
    for start, held in ((0.0, 6.3), (14.3, 5.7)):
        for note in ("E3", "B3", "G#4"):
            synth.place(calm, synth.pad(hz(note), held, 0.6, 1.0, 1200), start, 0.07)
    for i, at in enumerate((0.7, 2.1, 3.4, 4.7, 15.3, 16.8, 18.0, 19.2)):
        drop = synth.seconds(0.09)
        synth.place(calm, synth.stereo(synth.sine(700 + 500 * drop / 0.09 + 40 * i, drop) * np.exp(-drop / 0.03), 0.5 * (-1) ** i), at, 0.2)
    level = np.interp(t, [0, 4.5, 6.0, 9.5, 11.5, 13.0, 14.6, LENGTH], [0, 0, 0.6, 1.0, 1.0, 0.7, 0, 0])[:, None]
    gusts = (0.65 + 0.35 * np.sin(2 * np.pi * (t / 2.3 + 0.2 * np.sin(1.7 * t))))[:, None]
    storm += (noise(LENGTH, 180, 900, 1) * gusts * 0.3 + noise(LENGTH, 2500, 9000, 2) * 0.08) * level
    for i, at in enumerate((6.4, 8.2, 10.1, 11.6, 12.5)):
        synth.place(storm, synth.boom(48 + 4 * (i % 3), 2.2, 20 + i), at, 0.5 + 0.1 * (i == 3))
        synth.place(storm, noise(0.3, 900, 7000, 40 + i) * np.exp(-synth.seconds(0.3) / 0.05)[:, None], at - 0.03, 0.2)
    for i, at in enumerate(np.arange(6.0, 13.6, 0.2)):
        note = ("E2", "E2", "G2", "E2", "Bb2", "E2", "A2", "F2")[i % 8]
        synth.place(storm, synth.pluck(hz(note), 0.7, 0.2 * (-1) ** i, 60 + i % 8), float(at), 0.45 * float(level[round(at * RATE), 0]))
    return synth.room(calm, 0.6, 0.2) + synth.room(storm, 0.5, 0.12), {"calm": 0.0, "storm_builds": 4.5, "storm": 6.0, "peak": 11.6, "calm_again": 14.6}


def main() -> None:
    """Write both beds at -16 LUFS and what a picture needs to cut to them."""
    for card, title, piece in (("V33", "Ink line", ink), ("V49", "Storm in a bottle", bottle)):
        sound, turns = piece()
        ends = round(0.6 * RATE)
        sound[-ends:] *= np.linspace(1, 0, ends)[:, None]
        flac = MEDIA / f"{card}-bed.flac"
        with tempfile.TemporaryDirectory() as folder:
            premix = Path(folder) / "premix.wav"
            soundfile.write(premix, sound, RATE, subtype="FLOAT")
            lufs, peak = master(premix, flac, ["-c:a", "flac", "-sample_fmt", "s16"])
        facts = {"card": card, "title": title, "seconds": LENGTH, "turns": turns, "lufs": lufs, "true_peak_dbtp": peak,
                 "credits": [], "remake": "/opt/moody-tools/bin/python moody/sprint/work/07-sound-designer/tools/nextfilms.py"}
        (MEDIA / f"{card}-bed.json").write_text(json.dumps(facts, indent=2) + "\n", encoding="utf-8")
        print(card, turns, lufs, peak)


if __name__ == "__main__":
    main()
