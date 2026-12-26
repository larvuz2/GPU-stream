# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Beds for two films not yet drawn: V68, a paper boat by a drain, and V81, why the sun goes red.

    /opt/moody-tools/bin/python sunbeds.py

V68 opens on the drain, heard before anything else: a low swallow that comes back nearer each time while rain
falls and a small plucked tune, the boat, is drawn toward it. A twig's snap holds it, the tune waits on one note,
a tram's bell and rumble grow, its wave breaks, and the tune runs away free. V81 is one held chord that loses its
high voices one after another as the light loses its blue, down to the low two; the lost voices then come back
high and clear, somebody else's blue sky, over the low ones. Each writes `media/<card>-bed.flac` and a `.json`
whose `turns` are the seconds the picture should change on.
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


def boat() -> tuple[np.ndarray, dict[str, object]]:
    """V68: the twig at 7.5 s, the tram from 10 s, its wave at 13 s."""
    out = bus(19.0)
    rain = np.interp(synth.seconds(19.0), [0, 13.0, 16.0, 19.0], [1.0, 1.0, 0.5, 0.4])[:, None]
    out += noise(19.0, 1200, 7000, 680) * rain * 0.018
    for i, at in enumerate((0.0, 1.9, 3.5, 4.8, 5.8, 6.6)):
        t = synth.seconds(0.9)
        gulp = synth.sine(95 - 45 * t + 14 * np.sin(2 * np.pi * 9 * t), t) * swell(0.9)[:, 0]
        synth.place(out, synth.stereo(gulp, 0.3), at, 0.2 + 0.05 * i)
        synth.place(out, noise(0.9, 150, 700, 681 + i) * swell(0.9), at, 0.12 + 0.04 * i)
    tune = ("E5", "G5", "A5", "G5", "E5", "D5", "E5", "G5")
    at, step = 1.0, 0.55
    for i in range(14):
        if at > 7.3:
            break
        synth.place(out, synth.pluck(hz(tune[i % 8]), 0.7, -0.25, 690 + i % 8), at, 0.34)
        at, step = at + step, step * 0.93
    synth.place(out, synth.tick(700), 7.5, 1.0)
    synth.place(out, synth.pluck(hz("C3"), 1.4, -0.1, 701), 7.5, 0.5)
    for k in (8.4, 9.3, 10.2):
        synth.place(out, synth.pluck(hz("E5"), 0.9, -0.25, 702), k, 0.22)
    for at in (10.0, 11.3, 12.2):
        for k in range(2):
            synth.place(out, synth.bell(hz("E5"), 0.7, 0.5 - 0.3 * k), at + 0.17 * k, 0.24)
    t = synth.seconds(4.5)
    rumble = noise(4.5, 40, 240, 703) * (np.clip(t / 3.0, 0, 1) ** 2 * np.clip((4.5 - t) / 1.2, 0, 1))[:, None]
    synth.place(out, rumble, 10.0, 0.55)
    synth.place(out, noise(1.4, 500, 4500, 704) * swell(1.4), 12.6, 0.4)
    synth.place(out, synth.boom(70, 0.9, 705), 13.0, 0.5)
    run = ("G4", "B4", "D5", "E5", "G5", "A5", "B5", "D6", "E6", "G6")
    for i, note in enumerate(run):
        synth.place(out, synth.pluck(hz(note), 0.8, -0.5 + 0.11 * i, 710 + i), 13.6 + 0.24 * i, 0.34)
    for note in ("C3", "G3", "E4"):
        synth.place(out, synth.pad(hz(note), 3.6, 0.6, 1.4, 1800), 15.4, 0.14)
    synth.place(out, synth.bell(hz("C6"), 2.4), 16.4, 0.26)
    synth.place(out, swept(300, 160, 0.5, 0.4), 17.2, 0.07)
    return synth.room(out, 0.55, 0.18), {"drain_first": 0.0, "boat_pulled": 1.0, "twig_holds": 7.5,
                                         "tram_comes": 10.0, "wave": 13.0, "free": 13.6, "calm": 15.4}


def sunset() -> tuple[np.ndarray, dict[str, object]]:
    """V81: a voice leaves at 4, 6.5, 9, and 11.5 s, and they return from above at 16 s."""
    out = bus(22.0)
    voices = (("D2", 22.0), ("A2", 22.0), ("F#3", 11.5), ("D4", 9.0), ("A4", 6.5), ("F#5", 4.0))
    for i, (note, until) in enumerate(voices):
        synth.place(out, synth.pad(hz(note), min(until + 0.8, 22.0), 0.05 if i < 2 else 0.4, 1.4, 700 + 500 * i),
                    0.0, 0.2 - 0.015 * i)
    for i, (note, until) in enumerate(voices[:1:-1]):
        synth.place(out, synth.bell(hz(note) * 2, 2.6, 0.5 - 0.3 * i), until, 0.2)
        synth.place(out, swept(hz(note) * 2, hz(note) * 1.5, 1.2, 0.5 - 0.3 * i), until, 0.04)
    sea = 0.6 + 0.4 * np.sin(2 * np.pi * synth.seconds(22.0) / 4.4)
    out += noise(22.0, 120, 900, 720) * sea[:, None] * 0.02
    for i, note in enumerate(("F#4", "A4", "D5", "F#5", "A5", "D6")):
        synth.place(out, synth.bell(hz(note), 3.5, -0.6 + 0.24 * i), 16.0 + 0.3 * i, 0.2)
        synth.place(out, synth.pad(hz(note), 22.0 - 16.0 - 0.3 * i, 0.8, 1.0, 4500), 16.0 + 0.3 * i, 0.06)
    synth.place(out, synth.bell(hz("D5"), 2.0), 20.0, 0.2)
    return synth.room(out, 0.75, 0.24), {"sun_on_the_sea": 0.0, "colors_leave": [4.0, 6.5, 9.0, 11.5],
                                         "only_red": 12.5, "seen_from_above": 16.0}


def main() -> None:
    """Write the two beds and what a picture needs to cut to them."""
    for card, title, piece in (("V68", "The paper boat and the drain", boat), ("V81", "Why the sun goes red", sunset)):
        sound, turns = piece()
        ends = round(0.3 * RATE)
        sound[-ends:] *= np.linspace(1, 0, ends)[:, None]
        with tempfile.TemporaryDirectory() as folder:
            premix = Path(folder) / "premix.wav"
            synth.write(premix, sound)
            lufs, peak = master(premix, MEDIA / f"{card}-bed.flac", ["-c:a", "flac", "-sample_fmt", "s16"])
        facts = {"card": card, "title": title, "seconds": len(sound) / RATE, "turns": turns, "lufs": lufs,
                 "true_peak_dbtp": peak, "credits": ["Music and effects: synthesized in code by the Sound designer"],
                 "remake": "/opt/moody-tools/bin/python moody/sprint/work/07-sound-designer/tools/sunbeds.py"}
        (MEDIA / f"{card}-bed.json").write_text(json.dumps(facts, indent=2) + "\n", encoding="utf-8")
        print(card, lufs, peak, len(sound) / RATE)


if __name__ == "__main__":
    main()
