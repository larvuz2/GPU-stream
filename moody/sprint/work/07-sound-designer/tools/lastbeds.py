# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Beds for three films not yet drawn: V65, V66, and V64.

    /opt/moody-tools/bin/python lastbeds.py

V65, a wood of fireflies, is computed as its picture should be: forty oscillators, each ticking once a cycle in a
pitch of its own, pulled toward their common phase with a strength that grows, so scattered ticks gather into one
pulse, which then breaks up again to loop. V66, an elevator, is a motor's hum, one bell a floor, and a tune the
doors cut off, up to a top floor where the doors open on a warm chord and the tune is allowed to end. V64, rain
just stopped, is drips that thin out and two plucked voices a third apart, the second stepping when the first
does. Each writes `media/<card>-bed.flac` and a `.json` whose `turns` are the seconds the picture should change
on; V65's also lists its unison pulses.
"""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

import numpy as np
import synth
from mix import master
from morebeds import LENGTH, MEDIA, bus, noise, swell
from pedalboard import LowpassFilter
from synth import RATE, hz

PERIOD = 1.25


def fireflies() -> tuple[np.ndarray, dict[str, object]]:
    """V65: scattered until 4 s, gathering to 13 s, one pulse, scattered again from 18 s."""
    out, night = bus(), bus()
    random = np.random.default_rng(65)
    count, step = 40, 0.01
    phase = random.uniform(0, 1, count)
    rate = random.normal(1 / PERIOD, 0.02, count)
    scatter = random.normal(0, 1, count)
    pitch = [hz(n) for n in ("D5", "E5", "F#5", "A5", "B5", "D6", "E6", "F#6")]
    ticks: list[tuple[float, int]] = []
    for n in range(round(LENGTH / step)):
        now = n * step
        pull = float(np.interp(now, [0, 4, 9, 13, 18, 18.01, LENGTH], [0, 0.05, 0.4, 3.0, 3.0, 0, 0]))
        mean = np.angle(np.mean(np.exp(2j * np.pi * phase)))
        kick = scatter * np.interp(now, [0, 18, 18.5, LENGTH], [0, 0, 0.4, 0.4])
        after = phase + step * (rate + pull * np.sin(mean - 2 * np.pi * phase) / (2 * np.pi) * 4 + kick)
        ticks.extend((now, int(i)) for i in np.flatnonzero(np.floor(after) > np.floor(phase)))
        phase = after % 1.0
    for now, i in ticks:
        t = synth.seconds(0.18)
        chirp = synth.sine(pitch[i % len(pitch)], t) * np.exp(-t / 0.035) * np.minimum(1, t / 0.002)
        synth.place(out, synth.stereo(chirp, -0.85 + 1.7 * i / (count - 1)), now, 0.09)
    times = np.array([now for now, _ in ticks])
    pulses: list[float] = []
    for now in times:
        near = times[(times >= now) & (times < now + 0.12)]
        if len(near) >= 0.8 * count and (not pulses or now - pulses[-1] > PERIOD / 2):
            pulses.append(round(float(np.median(near)), 2))
    for at in pulses:
        for note in ("D3", "A3", "F#4"):
            synth.place(night, synth.pad(hz(note), 1.1, 0.04, 0.8, 1500), at, 0.16)
        synth.place(night, synth.sub(hz("D2"), 0.8, 0.02, 0.5), at, 0.3)
    night += noise(LENGTH, 3800, 5200, 66) * (0.006 + 0.004 * np.sin(2 * np.pi * 14 * synth.seconds(LENGTH)))[:, None]
    for note in ("D2", "A2"):
        synth.place(night, synth.pad(hz(note), LENGTH, 2.0, 1.5, 600), 0.0, 0.09)
    mixed = synth.room(out, 0.7, 0.3) + synth.room(night, 0.6, 0.2)
    return mixed, {"scattered": 0.0, "first_nudge": 4.0, "pull_strong": 9.0, "period": PERIOD, "unison": pulses, "breaks_up": 18.0}


def elevator() -> tuple[np.ndarray, dict[str, object]]:
    """V66: four floors that shut their doors, and a top floor at 15.5 s that does not."""
    out = bus()
    floors, top = (1.0, 4.6, 8.2, 11.8), 15.5
    t = synth.seconds(LENGTH)
    moving = np.ones(len(t))
    for at in floors:
        moving[(t > at) & (t < at + 2.2)] = 0.25
    moving[t > top] = 0.1
    moving = np.convolve(moving, np.ones(9600) / 9600, mode="same")
    motor = synth.sine(55, t) + 0.5 * synth.sine(110, t) + 0.15 * synth.saw(220, t)
    out += synth.filtered(synth.stereo(motor), LowpassFilter(500)) * (0.09 * moving)[:, None]
    tunes = (("D4", "F#4", "A4", "B4"), ("E4", "G4", "B4", "C#5"), ("F#4", "A4", "C#5", "D5"), ("G4", "B4", "D5", "E5"))
    for floor, (at, tune) in enumerate(zip(floors, tunes)):
        synth.place(out, synth.bell(hz(("D5", "E5", "F#5", "G5")[floor]), 1.6), at, 0.45)
        synth.place(out, noise(0.55, 200, 1800, 70 + floor) * swell(0.55), at + 0.35, 0.25)
        for i, note in enumerate(tune):
            synth.place(out, synth.pluck(hz(note), 0.28, -0.3 + 0.2 * i, 80 + i), at + 0.9 + 0.25 * i, 0.5)
        synth.place(out, noise(0.45, 200, 1800, 90 + floor) * swell(0.45), at + 1.75, 0.25)
        synth.place(out, synth.boom(90, 0.35, 95 + floor), at + 2.2, 0.6)
        for i in range(3):
            synth.place(out, synth.pluck(hz(("A2", "C#3", "D3")[i]), 0.5, 0.0, 60 + i), at + 2.55 + 0.3 * i, 0.3)
    synth.place(out, synth.bell(hz("A5"), 2.5), top, 0.45)
    synth.place(out, noise(0.9, 200, 1800, 99) * swell(0.9), top + 0.35, 0.25)
    for note in ("D3", "A3", "F#4", "C#5"):
        synth.place(out, synth.pad(hz(note), 3.6, 0.6, 1.2, 2000), top + 0.9, 0.13)
    for i, note in enumerate(("D4", "F#4", "A4", "B4", "D5")):
        synth.place(out, synth.pluck(hz(note), 2.6, -0.3 + 0.15 * i, 100 + i), top + 1.2 + 0.3 * i, 0.45)
    turns = {"floor_bells": [*floors, top], "doors_shut": [round(at + 2.2, 2) for at in floors], "top_opens": top + 0.35}
    return synth.room(out, 0.3, 0.14), turns


def after_rain() -> tuple[np.ndarray, dict[str, object]]:
    """V64: the rain stops at 2 s, the bow at 3.5 s, one steps at 9 s, they reach for its foot at 13 s."""
    out = bus()
    t = synth.seconds(LENGTH)
    out += noise(LENGTH, 700, 6000, 640) * np.interp(t, [0, 1.2, 2.4, LENGTH], [0.07, 0.05, 0, 0])[:, None]
    random = np.random.default_rng(64)
    at = 1.4
    while at < LENGTH - 1:
        drip = synth.seconds(0.12)
        note = synth.sine(float(random.uniform(900, 1700)) * (1 + 3 * drip), drip) * np.exp(-drip / 0.02)
        synth.place(out, synth.stereo(note * np.minimum(1, drip / 0.002), float(random.uniform(-0.8, 0.8))), at, float(random.uniform(0.08, 0.2)))
        at += float(random.uniform(0.6, 1.6)) * (0.15 + at / 9)
    for note in ("G2", "D3", "B3", "F#4"):
        synth.place(out, synth.pad(hz(note), LENGTH - 3.5, 3.0, 1.5, 1900), 3.5, 0.11)
    for i, note in enumerate(("G4", "B4", "D5", "F#5", "A5")):
        synth.place(out, synth.bell(hz(note), 2.6, -0.5 + 0.25 * i), 3.5 + 0.28 * i, 0.22)
    first, second = ("D4", "E4", "G4", "A4"), ("B4", "C5", "E5", "F#5")
    for when, step in ((5.5, 0), (7.0, 0), (9.0, 1), (10.5, 2), (13.0, 2), (14.2, 3)):
        synth.place(out, synth.pluck(hz(first[step]), 1.8, -0.45, 110 + step), when, 0.4)
        synth.place(out, synth.pluck(hz(second[step]), 1.8, 0.45, 120 + step), when + 0.35, 0.32)
    for i, note in enumerate(("G3", "D4", "B4", "G5")):
        synth.place(out, synth.pluck(hz(note), 3.5, -0.3 + 0.2 * i, 130 + i), 16.5 + 0.05 * i, 0.5)
    return synth.room(out, 0.75, 0.25), {"rain_stops": 2.0, "bow": 3.5, "one_steps": 9.0, "toward_its_foot": 13.0, "together": 16.5}


def main() -> None:
    """Write the three beds and what a picture needs to cut to them."""
    for card, title, piece in (("V65", "One firefly out of time", fireflies), ("V66", "The elevator", elevator),
                               ("V64", "Your rainbow is not my rainbow", after_rain)):
        sound, turns = piece()
        ends = round(0.3 * RATE)
        sound[-ends:] *= np.linspace(1, 0, ends)[:, None]
        with tempfile.TemporaryDirectory() as folder:
            premix = Path(folder) / "premix.wav"
            synth.write(premix, sound)
            lufs, peak = master(premix, MEDIA / f"{card}-bed.flac", ["-c:a", "flac", "-sample_fmt", "s16"])
        facts = {"card": card, "title": title, "seconds": LENGTH, "turns": turns, "lufs": lufs, "true_peak_dbtp": peak,
                 "credits": ["Music and effects: synthesized in code by the Sound designer"],
                 "remake": "/opt/moody-tools/bin/python moody/sprint/work/07-sound-designer/tools/lastbeds.py"}
        (MEDIA / f"{card}-bed.json").write_text(json.dumps(facts, indent=2) + "\n", encoding="utf-8")
        print(card, lufs, peak, turns)


if __name__ == "__main__":
    main()
