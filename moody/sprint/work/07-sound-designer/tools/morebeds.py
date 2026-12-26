# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Beds for five films not yet drawn: V53, V57, V63, V61, and V60.

    /opt/moody-tools/bin/python morebeds.py

V53, a church on wheels, is a slow march in three: a low drum, a creak of axles on each bar, and a horn hymn of
its own that climbs when the tower is moving and settles on arrival. V57, one sheet and one table, is a cutter's
hum while four lines are cut, then wood knocking into place on an accelerating beat, and one solid chord as the
table stands. V63, Saturn's rings, opens wide and thins to one high note and almost nothing. V61, a shadow at a
bus stop, is a lamp's hum, a bus that leaves and returns, and a few lonely plucks. V60, rain on an umbrella, is
V55's walking line at half speed over rain that dulls while something is under the umbrella. Each writes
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


def swell(length: float) -> np.ndarray:
    """A half-sine rise and fall, one column wide."""
    return (np.sin(np.pi * synth.seconds(length) / length) ** 2)[:, None]


def church() -> tuple[np.ndarray, dict[str, object]]:
    """V53: rolling at 72 beats a minute in three, arriving at 17.5 s."""
    out = bus()
    beat = 60 / 72
    arrive = 17.5
    for i, at in enumerate(np.arange(0.0, arrive - 0.1, beat)):
        synth.place(out, synth.boom(52 if i % 3 == 0 else 70, 1.0, 10 + i % 3), float(at), 0.55 if i % 3 == 0 else 0.2)
        if i % 3 == 0:
            creak = synth.seconds(0.7)
            pitch = 190 + 60 * creak + 12 * np.sin(31 * creak)
            synth.place(out, synth.stereo(synth.saw(pitch, creak) * 0.3) * swell(0.7), float(at) + 1.4 * beat, 0.12)
    for start, held, root, note in ((0.0, 2.5, "D2", "A3"), (2.5, 2.5, "D2", "D4"), (5.0, 2.5, "G2", "B3"),
                                    (7.5, 2.5, "D2", "F#4"), (10.0, 2.5, "B1", "D4"), (12.5, 2.5, "G2", "G4"),
                                    (15.0, 2.5, "A1", "E4"), (arrive, 2.5, "D2", "F#4")):
        synth.place(out, synth.horn(hz(note), held + 0.1), start, 0.22)
        synth.place(out, synth.horn(hz(root) * 2, held + 0.1), start, 0.18)
        synth.place(out, synth.sub(hz(root), held, 0.05, 0.3), start, 0.25)
    for i, note in enumerate(("D5", "A4", "D5")):
        synth.place(out, synth.bell(hz(note), 2.4, -0.2 + 0.2 * i), arrive + 0.6 * i, 0.4)
    return synth.room(out, 0.6, 0.2), {"rolling": 0.0, "beat": round(beat, 3), "bar": 2.5, "tower_high": 12.5, "arrives": arrive}


def table() -> tuple[np.ndarray, dict[str, object]]:
    """V57: cut until 7 s, pieces knock in from 8 s, the table stands at 16 s."""
    out = bus()
    cuts = ((0.0, 1.5), (1.9, 3.3), (3.7, 5.0), (5.4, 6.8))
    for i, (start, end) in enumerate(cuts):
        t = synth.seconds(end - start)
        motor = synth.saw(220 + 8 * i + 3 * np.sin(40 * t), t) * 0.25 + synth.sine(110, t) * 0.4
        cutting = synth.stereo(motor) + noise(end - start, 2500, 7000, 20 + i) * 0.35
        synth.place(out, cutting * synth.envelope(end - start, 0.08, 0.1)[:, None], start, 0.3)
        synth.place(out, synth.tick(30 + i), end + 0.15, 0.8)
    knocks = (8.0, 9.2, 10.3, 11.3, 12.2, 13.0, 13.7, 14.3, 14.8)
    for i, at in enumerate(knocks):
        t = synth.seconds(0.3)
        body = (synth.sine(hz(("D3", "F#3", "A3")[i % 3]), t) + 0.4 * synth.sine(hz("D5"), t)) * np.exp(-t / 0.05)
        wood = synth.stereo(body * np.minimum(1, t * 900)) + noise(0.3, 700, 3000, 40 + i) * np.exp(-t / 0.008)[:, None]
        synth.place(out, wood, at, 0.55)
    for i, at in enumerate(np.arange(8.0, 15.0, 0.5)):
        synth.place(out, synth.pluck(hz(("D4", "A3", "F#4", "A3")[i % 4]), 0.8, 0.3 * (-1) ** i, 50 + i % 4), float(at), 0.22)
    synth.place(out, synth.boom(58, 2.0, 60), 16.0, 0.7)
    for i, note in enumerate(("D3", "A3", "F#4", "D5")):
        synth.place(out, synth.pluck(hz(note), 3.5, -0.3 + 0.2 * i, 70 + i), 16.0 + 0.03 * i, 0.5)
    return synth.room(out, 0.35, 0.12), {"cuts": [list(c) for c in cuts], "pieces_knock": list(knocks), "stands": 16.0}


def rings() -> tuple[np.ndarray, dict[str, object]]:
    """V63: huge from the first frame, nearly nothing from 12 s, the paper at 14.5 s."""
    out = bus()
    for i, note in enumerate(("D2", "A2", "D3", "F#3", "A3", "E4")):
        synth.place(out, synth.pad(hz(note), 12.0 - 0.9 * i, 0.15 + 0.1 * i, 3.0, 2600), 0.0, 0.16)
    synth.place(out, synth.boom(37, 2.4, 80), 0.0, 0.6)
    synth.place(out, synth.whoosh(4.0, 81), 7.5, 0.5)
    t = synth.seconds(LENGTH)
    thin = synth.sine(hz("A6"), t) * np.interp(t, [0, 9, 12, 16, LENGTH], [0, 0, 0.035, 0.018, 0.03])
    out += synth.stereo(thin)
    synth.place(out, synth.tick(82), 14.5, 0.6)
    for i, note in enumerate(("A5", "E5", "D5")):
        synth.place(out, synth.bell(hz(note), 2.8, 0.4 * (-1) ** i), 15.0 + 1.1 * i, 0.22)
    synth.place(out, synth.pad(hz("D2"), 2.8, 1.0, 1.0, 900), 17.2, 0.2)
    return synth.room(out, 0.9, 0.3, damping=0.6), {"wide": 0.0, "dive": 7.5, "edge_on": 12.0, "paper": 14.5, "back": 17.2}


def shadow() -> tuple[np.ndarray, dict[str, object]]:
    """V61: the bus leaves at 3 s, a stranger sits at 9 s, the owner returns at 15 s and fits at 17 s."""
    out = bus()
    t = synth.seconds(LENGTH)
    hum = synth.sine(100, t) + 0.4 * synth.sine(200, t) + 0.2 * synth.sine(300, t)
    out += synth.stereo(hum * np.interp(t, [0, 13.5, 14.5, LENGTH], [0.025, 0.025, 0.004, 0.004]))
    for at, seed, pan in ((2.6, 90, 1), (13.6, 91, -1)):
        engine = synth.seconds(2.4)
        rumble = synth.stereo(synth.saw(48 + 14 * engine, engine) * 0.3) + noise(2.4, 80, 900, seed) * 0.6
        rumble = synth.filtered(rumble, LowpassFilter(700)) * swell(2.4)
        ramp = engine / 2.4 if pan > 0 else 1 - engine / 2.4
        rumble *= np.stack([1 - 0.7 * ramp, 0.3 + 0.7 * ramp], axis=1)
        synth.place(out, rumble, at, 0.8)
    for i, (note, at) in enumerate((("E4", 5.2), ("C4", 6.4), ("B3", 7.6), ("A3", 11.4), ("B3", 12.6))):
        synth.place(out, synth.pluck(hz(note), 2.0, -0.1, 100 + i), at, 0.45)
    for i, note in enumerate(("F3", "B3")):
        synth.place(out, synth.pluck(hz(note), 1.2, 0.2, 110 + i), 9.4 + 0.05 * i, 0.4)
    for i, note in enumerate(("C3", "G3", "E4", "C5")):
        synth.place(out, synth.pluck(hz(note), 3.0, -0.3 + 0.2 * i, 120 + i), 17.0 + 0.05 * i, 0.5)
    for i, at in enumerate((14.2, 14.9, 15.6)):
        synth.place(out, synth.bell(hz(("E5", "G5", "C6")[i]), 1.6), at, 0.18)
    return synth.room(out, 0.5, 0.2), {"bus_leaves": 3.0, "night": 5.2, "stranger_sits": 9.4, "bus_back": 14.0, "it_fits": 17.0}


def rain() -> tuple[np.ndarray, dict[str, object]]:
    """V60: walking in rain, the bird under the umbrella from 11 s, its thank-you at 16.5 s."""
    out = bus()
    under_from, thanks = 11.0, 16.5
    t = synth.seconds(LENGTH)
    open_sky = noise(LENGTH, 700, 7000, 130) * 0.05
    muffled = noise(LENGTH, 150, 1200, 131) * 0.08
    cover = np.interp(t, [0, under_from - 0.3, under_from + 0.3, LENGTH], [0, 0, 1, 1])[:, None]
    out += open_sky * (1 - 0.6 * cover) + muffled * cover
    random = np.random.default_rng(132)
    for i, at in enumerate(np.sort(random.uniform(0, LENGTH - 0.1, 150))):
        drop = synth.seconds(0.05)
        pitch = float(random.uniform(700, 1800))
        synth.place(out, synth.stereo(synth.sine(pitch, drop) * np.exp(-drop / 0.008), float(random.uniform(-0.7, 0.7))),
                    float(at), float(random.uniform(0.03, 0.12)))
    walk = ("G3", "B3", "D4", "B3", "A3", "C4", "D4", "E4")
    for i, at in enumerate(np.arange(0.0, 15.5, 1.0)):
        synth.place(out, synth.pluck(hz(walk[i % 8]), 1.8, -0.2, 100 + i % 8), float(at), 0.42)
    for i, at in enumerate((under_from + 0.4, under_from + 0.65)):
        chirp = synth.seconds(0.09)
        synth.place(out, synth.stereo(synth.sine(2600 + 13000 * chirp, chirp) * np.sin(np.pi * chirp / 0.09), 0.3), at, 0.2 + 0.03 * i)
    for i, note in enumerate(("G5", "B5", "D6", "B5", "G6")):
        synth.place(out, synth.bell(hz(note), 1.6, 0.3), thanks + 0.22 * i, 0.3)
    for i, note in enumerate(("G2", "D3", "B3", "G4")):
        synth.place(out, synth.pluck(hz(note), 2.4, -0.3 + 0.2 * i, 140 + i), 17.6 + 0.04 * i, 0.45)
    return synth.room(out, 0.45, 0.14), {"rain": 0.0, "bird_under": under_from, "thank_you": thanks, "settle": 17.6}


def main() -> None:
    """Write the five beds and what a picture needs to cut to them."""
    for card, title, piece in (("V53", "The church that moved across town", church), ("V57", "One sheet, one table", table),
                               ("V63", "Thinner than paper", rings), ("V61", "The shadow that missed the bus", shadow),
                               ("V60", "The robot and the umbrella", rain)):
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
                 "remake": "/opt/moody-tools/bin/python moody/sprint/work/07-sound-designer/tools/morebeds.py"}
        (MEDIA / f"{card}-bed.json").write_text(json.dumps(facts, indent=2) + "\n", encoding="utf-8")
        print(card, lufs, peak)


if __name__ == "__main__":
    main()
