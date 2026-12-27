# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V70's draft sound beside its voice, as `bed.wav`: a music-box lullaby and the sounds of what is on screen.

Times are the seconds `motion/styles/sheep.py` draws by. Everything is synthesized here.
"""

from pathlib import Path

import numpy as np
import soundfile

SR = 48000
LENGTH = 21.0
rng = np.random.default_rng(70)
mix = np.zeros(int(LENGTH * SR), np.float32)


def add(at: float, sound: np.ndarray, gain: float) -> None:
    """A sound laid into the track at `at` on the picture's clock, which runs ahead of the film's after the wait."""
    at -= 0.8 * min(1.0, max(0.0, (at - 8.6) / 2.4))
    i = max(0, int(at * SR))
    n = max(0, min(len(sound), len(mix) - i))
    mix[i : i + n] += sound[:n].astype(np.float32) * gain


def clock(seconds: float) -> np.ndarray:
    """The time of every sample of a sound."""
    return np.arange(int(seconds * SR)) / SR


def note(midi: float, seconds: float = 1.5) -> np.ndarray:
    """A music box's plucked tine."""
    t = clock(seconds)
    f = 440 * 2 ** ((midi - 69) / 12)
    tone = np.sin(2 * np.pi * f * t) + 0.3 * np.sin(2 * np.pi * f * 3 * t) * np.exp(
        -t * 8
    )
    return tone * np.exp(-t * 3.0) * np.minimum(1, t * 300)


def glide(f0: float, f1: float, seconds: float, decay: float = 4.0) -> np.ndarray:
    """A tone sliding between two pitches."""
    t = clock(seconds)
    phase = 2 * np.pi * np.cumsum(f0 * (f1 / f0) ** (t / seconds)) / SR
    return np.sin(phase) * np.exp(-t * decay) * np.minimum(1, t * 200)


def thud(seconds: float = 0.3, f: float = 95.0) -> np.ndarray:
    """A soft landing."""
    return glide(f * 1.7, f * 0.6, seconds, 14)


def creak(seconds: float) -> np.ndarray:
    """A dry hinge: a buzzing tone that wavers upward."""
    t = clock(seconds)
    phase = 2 * np.pi * np.cumsum(190 + 120 * t + 40 * np.sin(2 * np.pi * 9 * t)) / SR
    return (
        np.sign(np.sin(phase))
        * np.sin(np.pi * t / seconds)
        * (0.6 + 0.4 * np.sin(2 * np.pi * 23 * t))
    )


room = np.cumsum(rng.standard_normal(len(mix) + 90))
room = (room[90:] - room[:-90]) / 90
mix += (room / np.abs(room).max()).astype(np.float32) * 0.035
for chord_at, chord in (
    (0, (48, 55)),
    (4, (45, 52)),
    (8, (41, 48)),
    (12, (48, 55)),
    (16, (43, 50)),
    (19, (48, 55)),
):
    t = clock(4.3)
    for m in chord:
        f = 440 * 2 ** ((m - 69) / 12)
        add(
            chord_at,
            np.sin(2 * np.pi * f * t)
            * np.minimum(1, t / 0.8)
            * np.minimum(1, (4.3 - t) / 0.8),
            0.035,
        )
tune = (76, 72, 74, 67, 69, 72, 67, 64, 65, 69, 72, 76, 74, 71, 67, 74)
beat, k = 0.0, 0
while beat < 3.4:
    add(beat, note(tune[k % 16]), 0.09)
    beat, k = beat + 0.48, k + 1
beat = 12.4
while beat < 21.4:
    add(beat, note(tune[k % 16]), 0.1 if beat < 17 else 0.07)
    beat, k = beat + (0.36 if beat < 15.8 else 0.62), k + 1
for apex in (0.0, 1.07, 1.97):
    if apex:
        add(apex - 0.45, glide(330, 680, 0.4, 3), 0.16)
    else:
        add(0.0, glide(620, 330, 0.4, 3), 0.16)
    add(apex + 0.45, thud(), 0.45)
for at in np.arange(2.05, 2.85, 0.16):
    add(at, thud(0.12, 140), 0.18)
add(2.82, glide(900, 620, 0.25, 9), 0.12)
add(3.2, note(64, 0.6), 0.14)
add(3.9, thud(0.5, 70), 0.7)
for i, start in enumerate((4.15, 4.85, 5.55, 6.55, 7.45, 8.35, 9.2)):
    add(start + 0.4, glide(280 + 45 * i, 420 + 60 * i, 0.3, 7), 0.13)
    add(start + 0.72, thud(0.35, 120 - 6 * i), 0.45)
for i, at in enumerate(np.arange(8.6, 11.0, 0.45)):
    add(at, note(52 + i, 0.8), 0.12)
    add(at + 0.2, creak(0.18), 0.015 + 0.006 * i)
for at in (10.8, 11.05, 11.3):
    add(at, thud(0.12, 150), 0.22)
add(11.5, creak(0.85), 0.085)
add(12.3, thud(0.4, 80), 0.3)
for i in range(7):
    at = 12.25 + i * 0.42
    add(at, glide(420, 300, 0.25, 7), 0.1)
    add(at + 0.55, thud(0.25, 130), 0.28)
    for s in range(4):
        add(at + 0.7 + s * 0.2, thud(0.1, 170), 0.1)
for at in (16.2, 18.4):
    t = clock(1.6)
    n = np.cumsum(rng.standard_normal(len(t) + 40))
    n = (n[40:] - n[:-40]) / 40
    add(at, n / np.abs(n).max() * np.sin(np.pi * t / 1.6) ** 2, 0.09)
add(17.05, creak(0.55), 0.06)
add(17.68, thud(0.3, 110), 0.4)
for i, m in enumerate((72, 76, 79, 84)):
    add(19.6 + i * 0.16, note(m, 2.0), 0.11)
soundfile.write(Path(__file__).parent / "bed.wav", mix, SR)
