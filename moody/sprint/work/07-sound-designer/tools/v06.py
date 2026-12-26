# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V06's final sound: three drops of ink, three pours, three clean pages, in a piece that loops.

    /opt/moody-tools/bin/python v06.py DRAFT.mp4 OUT.mp4

Each six-second act is eight beats at 80 bpm in a key of its own (D, B minor, G, which leads back to D). The drop
lands at 0.30 s as a falling-in-water chirp, a mallet figure and a pad follow the ink while a muffled rush opens
as it spreads and peaks when it fills the frame, and a bell chord rings as the title settles. What rings past
18 s is added to the start, the reverb's tail included, so the last frame leads into the first.
"""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

import numpy as np
import synth
from mix import master
from pedalboard import HighpassFilter, LowpassFilter
from synth import RATE, hz

LENGTH, ACT, BEAT = 18.0, 6.0, 0.75
# Per act: the bass, the pad's chord, the mallet's notes, and the bell chord of the clean page.
ACTS = (
    ("D2", ("D3", "A3", "F#4"), ("D4", "F#4", "A4", "E5", "A4", "F#4"), ("D5", "F#5", "A5")),
    ("B1", ("B2", "F#3", "D4"), ("B3", "D4", "F#4", "C#5", "F#4", "D4"), ("B4", "D5", "F#5")),
    ("G1", ("G2", "D3", "B3"), ("G3", "B3", "D4", "A4", "D4", "B3"), ("G4", "B4", "D5")),
)


def drop(pitch: float) -> np.ndarray:
    """A drop entering water: a sine whose pitch leaps upward as the cavity closes, after a tiny splash."""
    t = synth.seconds(0.45)
    chirp = synth.sine(pitch * (1 + 1.4 * (1 - np.exp(-t / 0.045))), t) * np.exp(-t / 0.09) * np.minimum(1, t / 0.003)
    splash = np.random.default_rng(int(pitch)).standard_normal(len(t)) * np.exp(-t / 0.012)
    return synth.stereo(chirp) + 0.25 * synth.filtered(synth.stereo(splash), HighpassFilter(2500))


def rush(seed: int) -> np.ndarray:
    """Ink spreading under water: low noise that opens to a brighter wash, peaking 3 s in."""
    length = 4.4
    t = synth.seconds(length)
    noise = np.random.default_rng(seed).standard_normal((len(t), 2))
    dark = synth.filtered(noise, LowpassFilter(350), LowpassFilter(500))
    bright = synth.filtered(noise, HighpassFilter(300), LowpassFilter(2200))
    opened = np.interp(t, (0, 1.6, 3.0, 3.5, length), (0, 0.15, 1.0, 0.3, 0))[:, None]
    swell = np.interp(t, (0, 0.2, 1.4, 3.0, length), (0, 0.45, 0.3, 1.0, 0))[:, None]
    return (dark * (1 - opened) + 0.6 * bright * opened) * swell


def main() -> None:
    """Build the loop and put it on the picture."""
    video, out = (Path(a).resolve() for a in sys.argv[1:3])
    size, tail = round(LENGTH * RATE), round(5 * RATE)
    music, water = (np.zeros((size + tail, 2)) for _ in range(2))
    for act, (root, chord, figure, bells) in enumerate(ACTS):
        start = act * ACT
        synth.place(water, drop(520 * 2 ** (-2 * act / 12)), start + 0.30, 0.55)
        synth.place(water, rush(60 + act), start + 0.3, 0.42)
        for note in chord:
            synth.place(music, synth.pad(hz(note), ACT + 0.9, 0.9, 1.1, 1500), start, 0.13)
        synth.place(music, synth.sub(hz(root) * 2, ACT - 0.2, 0.25, 0.8), start, 0.17)
        for i, note in enumerate(figure):
            synth.place(music, synth.bell(hz(note), 1.4, -0.45 + 0.18 * i), start + BEAT * (i + 1) / 1.0, 0.17 + 0.012 * i)
        synth.place(music, synth.boom(58, 1.2, 7 + act), start + 3.6, 0.3)
        for i, note in enumerate(bells):
            synth.place(music, synth.bell(hz(note), 2.6, -0.4 + 0.4 * i), start + 4.15 + 0.06 * i, 0.26)
    mixed = synth.room(music, 0.7, 0.22) + synth.room(water, 0.6, 0.2)
    mixed[:tail] += mixed[size:]
    with tempfile.TemporaryDirectory() as folder:
        premix = Path(folder) / "premix.wav"
        synth.write(premix, mixed[:size])
        lufs, peak = master(premix, out, ["-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart"], video)
    print(f"{out}: {lufs:.1f} LUFS, {peak:.1f} dBTP")


if __name__ == "__main__":
    main()
