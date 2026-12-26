# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V80's final sound: a lake town from a night of lanterns back to noon, and on to night again.

    /opt/moody-tools/bin/python v80.py SOUND.py READ_ALOUD.py DRAFT.mp4 OUT.mp4

`SOUND.py` is the demo maker's draft sound, whose `LINES` are read without running it and spoken again at the same
voice and speed, so the captions still fit. The times are `scene.js`'s. The night opens on a wide warm chord and
chimes; from 2.4 s it rushes back down to noon, where birds and a bright plucked tune take over; the tune sinks and
slows with the hour; each of the thirteen houses has its own note, struck as its windows come on and placed where
it stands; at 9.95 s the first lantern leaves with a breath of air and the chord opens again, more chimes for every
second that more lanterns rise.
"""

from __future__ import annotations

import math
import sys
from pathlib import Path

import numpy as np
import synth
from mix import finish, under
from pedalboard import HighpassFilter
from synth import RATE, hz
from v55 import noise, swept
from v63 import constants

LENGTH = 16.5
SPEED = 1.02


def fraction(seed: int) -> float:
    """`scene.js`'s `random`."""
    x = math.sin(seed * 127.1 + 311.7) * 43758.5453
    return x - math.floor(x)


def time_of(hour: float) -> float:
    """The film's second at which the evening reaches `hour`."""
    hours, times = zip((12, 3.8), (13, 4.9), (17.6, 6.8), (18.6, 8.2), (19.9, 9.8))
    return float(np.interp(hour, hours, times))


def main() -> None:
    """Speak the voice at its times, build the rest around it, and put both on the picture."""
    source, reader, video, out = (Path(a).resolve() for a in sys.argv[1:5])
    sys.path.insert(0, str(reader.parent))
    import read_aloud
    from kokoro_onnx import Kokoro

    kokoro = Kokoro(str(read_aloud.timed_model()), str(read_aloud.MODEL / "voices-v1.0.bin"))
    spoken, music, marks = (np.zeros((round(LENGTH * RATE), 2)) for _ in range(3))
    for start, text in constants(source)["LINES"]:
        audio, _ = read_aloud.speak(kokoro, [text], "af_heart", SPEED, 0.0, "en-us", 1)
        times = np.arange(round(len(audio) / read_aloud.RATE * RATE)) / RATE
        synth.place(spoken, synth.stereo(np.interp(times, np.arange(len(audio)) / read_aloud.RATE, audio)), start)
    spoken = synth.filtered(spoken, HighpassFilter(75))
    spoken *= 0.6 / np.max(np.abs(spoken))

    def chord(notes: str, at: float, held: float, level: float, cutoff: float, attack: float = 0.3) -> None:
        for note in notes.split():
            synth.place(music, synth.pad(hz(note), held, attack, 0.7, cutoff), at, level)

    # Night, already full of lanterns.
    chord("D3 A3 F#4 E5", 0.0, 3.0, 0.14, 1700, 0.02)
    for i, note in enumerate(("D5", "A5", "F#5", "E6", "B5", "D6", "A5")):
        synth.place(marks, synth.bell(hz(note), 1.6, -0.6 + 0.2 * i), 0.02 + 0.33 * i, 0.16)
    # The hour runs back: air and a falling count of ticks.
    synth.place(marks, synth.whoosh(1.5, 801), 2.35, 0.6)
    synth.place(marks, swept(1400, 350, 1.4, 0.0), 2.4, 0.08)
    for i in range(12):
        synth.place(marks, synth.tick(802 + i), 2.4 + 1.4 * (i / 12) ** 0.8, 0.5)
    # Noon to evening: the tune falls and spreads out as the sun does.
    chord("G3 D4 B4", 3.7, 2.8, 0.11, 2600)
    chord("E3 B3 G4", 6.2, 2.2, 0.11, 1600)
    chord("C3 G3 E4", 8.1, 2.1, 0.12, 1100)
    tune = ("G5", "B5", "D6", "B5", "A5", "D6", "B5", "G5", "E5", "G5", "B5", "G5", "E5", "D5", "C5", "B4")
    at, step = 3.8, 0.25
    for i, note in enumerate(tune):
        synth.place(music, synth.pluck(hz(note) / 2, 0.9, 0.3 * (-1) ** i, 810 + i), at, 0.36)
        at, step = at + step, step * 1.045
    for i, at in enumerate((3.9, 4.45, 5.3, 6.2)):
        synth.place(marks, swept(2500 + 150 * i, 3400, 0.07, -0.4 + 0.3 * i), at, 0.07)
        synth.place(marks, swept(3200, 2400 + 100 * i, 0.08, -0.4 + 0.3 * i), at + 0.11, 0.05)
    # The windows, one house at a time.
    scale = ("C4", "D4", "E4", "G4", "A4", "C5", "D5", "E5", "G5", "A5", "C6", "D6", "E6")
    houses = sorted((18.1 + fraction(i + 60) * 1.7, i) for i in range(13))
    for k, (hour, i) in enumerate(houses):
        pan = -0.8 + 1.6 * i / 12
        synth.place(marks, synth.bell(hz(scale[k]), 1.1, pan), time_of(hour), 0.17)
        synth.place(marks, synth.tick(830 + k), time_of(hour), 0.4)
    # The first lantern, then all of them.
    synth.place(marks, synth.whoosh(1.1, 840), 9.75, 0.45)
    synth.place(marks, swept(300, 700, 0.9, 0.0), 9.95, 0.07)
    synth.place(marks, synth.boom(75, 1.0, 841), 9.95, 0.3)
    chord("D3 A3 F#4", 10.0, 4.4, 0.14, 1800)
    chord("D2 D3 A3 F#4 E5", 14.0, 2.5, 0.14, 2200)
    rng = np.random.default_rng(842)
    notes = ("D5", "F#5", "A5", "D6", "E6", "F#6")
    at, gap = 10.0, 0.42
    while at < 15.6:
        synth.place(marks, synth.bell(hz(notes[int(rng.integers(6))]), 1.5, float(rng.uniform(-0.8, 0.8))), at, 0.09)
        at, gap = at + gap, max(0.14, gap * 0.9)
    synth.place(marks, synth.bell(hz("D5"), 2.2), 14.25, 0.25)
    synth.place(marks, synth.bell(hz("A5"), 2.2), 14.37, 0.2)

    # Water against the landing stage, all the way.
    swell = 0.6 + 0.4 * np.sin(2 * np.pi * synth.seconds(LENGTH) / 2.9)
    marks += noise(LENGTH, 120, 900, 843) * swell[:, None] * 0.018

    rest = under(synth.room(music, 0.55, 0.18), spoken, 11) + under(synth.room(marks, 0.5, 0.16), spoken, 9)
    finish(video, out, spoken, rest, 0.5)


if __name__ == "__main__":
    main()
