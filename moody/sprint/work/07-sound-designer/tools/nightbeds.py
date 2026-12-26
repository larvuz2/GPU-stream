# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Beds for three films not yet drawn: V70, V71, and V69.

    /opt/moody-tools/bin/python nightbeds.py

V70, a child counting sheep, is a music box that plays one phrase a jump, stops short when the fourth sheep does,
thuds as the others pile up behind it, creaks when the gate opens, tumbles as they all go through, and slows into
sleep. V71, a painting that wants the cake, is a guard's footsteps and, whenever the light is away, a tiptoe in
plucks that freezes dead when the light comes back; each try is a note longer than the last. V69, a sheet folded
in half again and again, is one rustle and one note a fold, climbing and coming faster, small for a long while and
then far too large, ending on air and one bell. Each writes `media/<card>-bed.flac` and a `.json` whose `turns`
are the seconds the picture should change on.
"""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

import numpy as np
import synth
from mix import master
from morebeds import MEDIA, noise, swell
from synth import RATE, hz


def bus(length: float) -> np.ndarray:
    """An empty bus `length` seconds long."""
    return np.zeros((round(length * RATE), 2))


def sheep() -> tuple[np.ndarray, dict[str, object]]:
    """V70: three jumps, the fourth sits at 3.4 s, the gate opens at 10 s, asleep from 15 s."""
    out = bus(18.0)
    jumps, sits, gate, asleep = (0.0, 1.0, 2.0), 3.4, 10.0, 15.0
    for i, at in enumerate(jumps):
        for k, note in enumerate(("G4", "B4", "D5")):
            synth.place(out, synth.bell(hz(note) * 2 ** (i * 2 / 12), 0.9, -0.3 + 0.3 * k), at + 0.28 * k, 0.3)
        synth.place(out, noise(0.45, 300, 2000, 700 + i) * swell(0.45), at + 0.15, 0.1)
    synth.place(out, synth.bell(hz("G4"), 0.5), 3.0, 0.3)
    synth.place(out, synth.boom(95, 0.3, 710), sits, 0.45)
    for i, at in enumerate((4.6, 5.7, 6.7, 7.6, 8.4, 9.1)):
        synth.place(out, synth.boom(80 + 9 * i, 0.3, 720 + i), at, 0.3 + 0.04 * i)
        synth.place(out, synth.pluck(hz("D3") * 2 ** (i / 12), 0.6, 0.3 * (-1) ** i, 730 + i), at, 0.35)
    creak = synth.seconds(0.9)
    synth.place(out, synth.stereo(synth.saw(260 + 120 * creak + 18 * np.sin(27 * creak), creak) * 0.3) * swell(0.9), gate, 0.14)
    run = ("G4", "A4", "B4", "D5", "E5", "G5", "A5", "B5", "D6", "E6")
    for i, at in enumerate(np.arange(11.0, 14.6, 0.14)):
        synth.place(out, synth.pluck(hz(run[i % 10]), 0.5, -0.6 + 1.2 * (i % 7) / 6, 740 + i % 10), float(at), 0.3)
        synth.place(out, synth.boom(110, 0.15, 750 + i % 5), float(at), 0.13)
    for note in ("C3", "G3", "E4"):
        synth.place(out, synth.pad(hz(note), 3.0, 1.0, 1.5, 1100), asleep, 0.13)
    for at, note in ((15.0, "E5"), (15.8, "D5"), (16.9, "C5")):
        synth.place(out, synth.bell(hz(note), 2.0), at, 0.28)
    for at in (15.4, 16.9):
        synth.place(out, noise(1.0, 150, 700, int(at * 10)) * swell(1.0), at, 0.09)
    turns = {"jumps": list(jumps), "fourth_sits": sits, "pile_up": [4.6, 5.7, 6.7, 7.6, 8.4, 9.1], "gate_opens": gate,
             "all_go_through": 11.0, "asleep": asleep}
    return synth.room(out, 0.45, 0.15), turns


def portrait() -> tuple[np.ndarray, dict[str, object]]:
    """V71: the light leaves and returns four times, each reach longer; the fork is hung up at 18.5 s."""
    length = 21.0
    out = bus(length)
    away, back = (0.0, 4.2, 8.4, 12.6), (2.4, 6.8, 11.4, 16.0)
    steps = ("D4", "F4", "G#4", "A4", "C5", "D5", "F5", "G#5", "A5", "C6", "D6", "F6", "G#6")
    for i, (gone, returns) in enumerate(zip(away, back)):
        for k, at in enumerate(np.arange(gone + 0.35, returns - 0.05, 0.3)):
            synth.place(out, synth.pluck(hz(steps[min(k, 12)]), 0.35, -0.3, 760 + k), float(at), 0.32)
        synth.place(out, synth.tick(770 + i), returns, 1.0)
        synth.place(out, synth.bell(hz("G#5") * 2 ** (i / 12), 0.35, 0.3), returns, 0.35)
    for i, at in enumerate(np.arange(2.9, 17.6, 0.62)):
        if any(gone + 0.9 < at < returns for gone, returns in zip(away, back)):
            continue
        synth.place(out, synth.boom(75 + 6 * (i % 2), 0.22, 780 + i % 4), float(at), 0.22)
        synth.place(out, noise(0.05, 900, 3500, 790 + i % 4) * swell(0.05), float(at), 0.16)
    for note in ("D2", "A2"):
        synth.place(out, synth.pad(hz(note), length, 1.0, 1.5, 500), 0.0, 0.08)
    synth.place(out, synth.pluck(hz("D3"), 1.5, 0.0, 800), 17.6, 0.45)
    synth.place(out, synth.bell(hz("A6"), 1.4, 0.2), 18.5, 0.35)
    for i, note in enumerate(("D4", "F#4", "A4", "D5")):
        synth.place(out, synth.pluck(hz(note), 2.2, -0.3 + 0.2 * i, 810 + i), 19.0 + 0.16 * i, 0.38)
    turns = {"light_away": list(away), "light_back": list(back), "crumbs_seen": 17.6, "fork_hung": 18.5}
    return synth.room(out, 0.65, 0.22), turns


def folds() -> tuple[np.ndarray, dict[str, object]]:
    """V69: 42 folds, the first 23 small and even, the rest faster and far larger, the Moon passed at 16.5 s."""
    out = bus(20.0)
    times = [0.1 + 0.42 * i for i in range(23)]
    at = times[-1]
    for i in range(19):
        at += 0.42 - 0.012 * i
        times.append(at)
    times = [round(x * (16.5 - 0.1) / (times[-1] - 0.1) + 0.1 * (1 - (16.5 - 0.1) / (times[-1] - 0.1)), 3) for x in times]
    scale = (0, 2, 4, 7, 9)
    for i, when in enumerate(times):
        big = max(0, i - 22) / 19
        rustle = 0.16 + 0.3 * big
        synth.place(out, noise(rustle, 1800 - 1400 * big, 7000 - 3000 * big, 820 + i) * swell(rustle), when, 0.18 + 0.2 * big)
        pitch = 196.0 * 2 ** ((12 * (i // 5) + scale[i % 5]) / 24)
        synth.place(out, synth.pluck(pitch, 0.5, -0.3 + 0.6 * (i % 2), 830 + i % 12), when, 0.2 + 0.15 * big)
        if i >= 26:
            synth.place(out, synth.boom(100 - 60 * big, 0.5 + 1.2 * big, 850 + i % 5), when, 0.12 + 0.45 * big)
    synth.place(out, synth.rise(82, 6.5, 860), times[-1] - 6.5, 0.4)
    synth.place(out, synth.boom(36, 2.8, 861), 16.5, 0.8)
    for note in ("D4", "A4", "E5"):
        synth.place(out, synth.pad(hz(note), 3.5, 0.8, 1.5, 2400), 16.5, 0.1)
    synth.place(out, synth.bell(hz("A5"), 2.0), 18.0, 0.3)
    turns = {"folds": times, "nothing_much_until": times[22], "moon_passed": 16.5, "quiet": 18.0}
    return synth.room(out, 0.6, 0.18), turns


def main() -> None:
    """Write the three beds and what a picture needs to cut to them."""
    for card, title, piece in (("V70", "The sheep that would not jump", sheep),
                               ("V71", "The portrait that wanted the cake", portrait), ("V69", "Fold it forty-two times", folds)):
        sound, turns = piece()
        ends = round(0.3 * RATE)
        sound[-ends:] *= np.linspace(1, 0, ends)[:, None]
        with tempfile.TemporaryDirectory() as folder:
            premix = Path(folder) / "premix.wav"
            synth.write(premix, sound)
            lufs, peak = master(premix, MEDIA / f"{card}-bed.flac", ["-c:a", "flac", "-sample_fmt", "s16"])
        facts = {"card": card, "title": title, "seconds": len(sound) / RATE, "turns": turns, "lufs": lufs,
                 "true_peak_dbtp": peak, "credits": ["Music and effects: synthesized in code by the Sound designer"],
                 "remake": "/opt/moody-tools/bin/python moody/sprint/work/07-sound-designer/tools/nightbeds.py"}
        (MEDIA / f"{card}-bed.json").write_text(json.dumps(facts, indent=2) + "\n", encoding="utf-8")
        print(card, lufs, peak, len(sound) / RATE)


if __name__ == "__main__":
    main()
