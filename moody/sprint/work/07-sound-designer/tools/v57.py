# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V57's final sound: a router, plywood that knocks together, and a small workshop tune under the maker's voice.

    /opt/moody-tools/bin/python v57.py FOLDER DRAFT.mp4 OUT.mp4

`FOLDER` holds the maker's `sound.py` and the Scout's `read_aloud.py`, so the voice is spoken again line for line at
their times. Effects follow the beats of `src/table/table.py`: the cut (0.55 to 5.5 s), the parts lifting and
standing, the knocks where they seat, the two 18 mm marks at 8.0 s, the top's fall, and the mug. The tune is held
back while the cutter runs, gathers as the parts go up, and lands on its home chord when the top seats.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import synth
from mix import finish, under
from pedalboard import HighpassFilter, LowpassFilter
from synth import RATE, hz

LENGTH = 17.0
CUT, SEATED = (0.55, 5.5), 11.55


def noise(length: float, low: float, high: float, seed: int) -> np.ndarray:
    """Stereo noise between two frequencies."""
    raw = np.random.default_rng(seed).standard_normal((round(length * RATE), 2))
    return synth.filtered(raw, HighpassFilter(low), LowpassFilter(high), LowpassFilter(high), LowpassFilter(high))


def router(length: float) -> np.ndarray:
    """A spinning cutter in plywood: two close motor tones, and grit that surges as the bit bites."""
    t = synth.seconds(length)
    spin = 1 - 0.35 * np.exp(-t / 0.12) - 0.3 * np.clip((t - length + 0.45) / 0.45, 0, 1)
    wobble = 1 + 0.012 * np.sin(2 * np.pi * 3.1 * t)
    motor = synth.saw(233 * spin * wobble, t) + 0.6 * synth.saw(466 * spin, t, 0.3) + 0.3 * synth.sine(1864 * spin, t)
    motor = synth.filtered(synth.stereo(motor, -0.1), LowpassFilter(3200), HighpassFilter(180))
    bite = 0.75 + 0.25 * np.sin(2 * np.pi * 1.7 * t) * np.sin(2 * np.pi * 0.6 * t)
    grit = noise(length, 1200, 6500, 11) * bite[:, None]
    return (0.22 * motor + 0.5 * grit) * synth.envelope(length, 0.08, 0.2)[:, None]


def wood(weight: float, seed: int) -> np.ndarray:
    """Plywood seating on plywood: a few short board modes under a dry slap, deeper as `weight` grows."""
    t = synth.seconds(0.4)
    modes = sum(a * synth.sine(f / weight, t) * np.exp(-t / d) for f, a, d in ((185, 1.0, 0.07), (430, 0.7, 0.04), (1070, 0.4, 0.018)))
    slap = noise(0.4, 500, 4500, seed) * np.exp(-t / 0.008)[:, None]
    return (synth.stereo(modes * np.minimum(1, t / 0.001)) + 1.4 * slap) * 0.5


def slide(length: float, low: float, high: float, seed: int) -> np.ndarray:
    """A board moving: noise that swells and dies over the move."""
    return noise(length, low, high, seed) * (np.sin(np.pi * synth.seconds(length) / length) ** 2)[:, None]


def main() -> None:
    """Speak the voice, build the rest around it, and put both on the picture."""
    folder, video, out = (Path(a).resolve() for a in sys.argv[1:4])
    sys.path.insert(0, str(folder))
    sys.argv[1] = str(folder)
    import sound as maker
    from kokoro_onnx import Kokoro

    read_aloud = maker.read_aloud
    kokoro = Kokoro(str(read_aloud.timed_model()), str(read_aloud.MODEL / "voices-v1.0.bin"))
    voice = np.zeros(round(LENGTH * RATE))
    for at, line in maker.LINES:
        audio, _ = read_aloud.speak(kokoro, [line], "af_heart", 1.05, 0.0, "en-us", 1)
        loud = np.nonzero(np.abs(audio) > 0.01)[0]
        audio = audio[loud[0] : loud[-1] + 1]
        maker.place(voice, at, np.interp(maker.times(len(audio) / read_aloud.RATE), np.arange(len(audio)) / read_aloud.RATE, audio))
    spoken = synth.filtered(synth.stereo(voice), HighpassFilter(75))
    spoken *= 0.6 / np.max(np.abs(spoken))

    music, marks = (np.zeros_like(spoken) for _ in range(2))
    beat = 0.6
    # One chord a bar of four beats; the sixth bar ends early so that home arrives as the top seats.
    bars = ((0.0, "D2", ("D4", "A4")), (2.4, "B1", ("B3", "F#4")), (4.8, "G1", ("G3", "D4", "B4")),
            (7.2, "E2", ("E4", "G4", "B4")), (9.6, "A1", ("A3", "C#4", "E4")), (SEATED, "D2", ("D4", "F#4", "A4", "D5")))
    for n, (start, root, notes) in enumerate(bars):
        end = bars[n + 1][0] if n + 1 < len(bars) else LENGTH
        synth.place(music, synth.sub(hz(root) * 2, end - start + 0.1, 0.05, 0.3), start, 0.16 if start < CUT[1] else 0.24)
        for i, when in enumerate(np.arange(start, min(end, 14.4) - 0.05, beat / 2)):
            quiet = 0.11 if when < CUT[1] else 0.22
            synth.place(music, synth.pluck(hz(notes[(0, 1, 0, -1)[i % 4]]), 0.9, -0.35 + 0.7 * (i % 2), 5 + i % 4), float(when), quiet)
    for i, note in enumerate(("D4", "F#4", "A4", "D5")):
        synth.place(music, synth.pad(hz(note), LENGTH - SEATED, 0.3, 1.2, 1800), SEATED, 0.09)
        synth.place(music, synth.bell(hz(note), 3.0, -0.45 + 0.3 * i), 14.45 + 0.09 * i, 0.26)

    synth.place(marks, router(CUT[1] - CUT[0]), CUT[0], 0.55)
    synth.place(marks, slide(0.85, 250, 2500, 20), 5.75, 0.5)
    for when, length, seed in ((5.95, 0.85, 21), (6.45, 1.25, 22)):
        synth.place(marks, synth.whoosh(length, seed), when, 0.5)
    synth.place(marks, slide(0.8, 600, 3800, 23), 9.15, 0.45)
    synth.place(marks, synth.whoosh(1.3, 24), 10.25, 0.65)
    for when, weight, gain, seed in ((6.8, 1.0, 0.8, 30), (7.7, 1.15, 0.6, 31), (9.95, 1.0, 0.8, 32), (SEATED, 1.6, 1.0, 33)):
        synth.place(marks, wood(weight, seed), when, gain)
    synth.place(marks, synth.boom(70, 0.9, 34), SEATED, 0.5)
    for i, when in enumerate((8.0, 8.12)):
        synth.place(marks, synth.tick(40 + i), when, 0.8)
        synth.place(marks, synth.bell(hz("A6"), 0.5, -0.2 + 0.4 * i), when, 0.14)
    synth.place(marks, wood(0.8, 35), 12.75, 0.35)
    for pitch, gain in ((2093.0, 0.3), (3320.0, 0.14)):
        synth.place(marks, synth.bell(pitch, 0.7, -0.25), 12.75, gain)

    rest = under(synth.room(music, 0.5, 0.15), spoken, 12) + under(synth.room(marks, 0.35, 0.12), spoken, 10)
    finish(video, out, spoken, rest, 0.5)


if __name__ == "__main__":
    main()
