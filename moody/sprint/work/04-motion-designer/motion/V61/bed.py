# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V61's draft sound beside its voice, as `bed.wav`: night wind, a music box, and the sounds of what is on screen.

Times are the seconds `motion/styles/lastbus.py` draws by. Everything is synthesized here.
"""

from pathlib import Path

import numpy as np
import soundfile

SR = 48000
LENGTH = 25.5
rng = np.random.default_rng(61)
mix = np.zeros(int(LENGTH * SR), np.float32)


def add(at: float, sound: np.ndarray, gain: float) -> None:
    """A sound laid into the track from `at` seconds."""
    i = int(at * SR)
    n = min(len(sound), len(mix) - i)
    mix[i : i + n] += sound[:n].astype(np.float32) * gain


def clock(seconds: float) -> np.ndarray:
    """The time of every sample of a sound."""
    return np.arange(int(seconds * SR)) / SR


def noise(seconds: float, smooth: int) -> np.ndarray:
    """Noise low-passed by a moving average `smooth` samples wide, at unit peak."""
    n = rng.standard_normal(int(seconds * SR) + smooth)
    total = np.cumsum(n)
    out = (total[smooth:] - total[:-smooth]) / smooth
    return out / np.abs(out).max()


def swell(sound: np.ndarray, rise: float, fall: float) -> np.ndarray:
    """A linear fade in and out."""
    env = np.ones(len(sound))
    a, b = min(len(sound), int(rise * SR)), min(len(sound), int(fall * SR))
    env[:a] = np.linspace(0, 1, a)
    env[-b:] *= np.linspace(1, 0, b)
    return sound * env


def note(midi: float, seconds: float = 1.6) -> np.ndarray:
    """A music box's plucked tine."""
    t = clock(seconds)
    f = 440 * 2 ** ((midi - 69) / 12)
    tone = np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * f * 3 * t) * np.exp(
        -t * 8
    )
    return tone * np.exp(-t * 3.2) * np.minimum(1, t * 300)


def glide(f0: float, f1: float, seconds: float) -> np.ndarray:
    """A tone sliding between two pitches."""
    t = clock(seconds)
    phase = 2 * np.pi * np.cumsum(f0 + (f1 - f0) * t / seconds) / SR
    return swell(np.sin(phase) * (1 + 0.3 * np.sin(2 * np.pi * 14 * t)), 0.03, 0.12)


def thump(f: float, seconds: float = 0.4) -> np.ndarray:
    """A weight coming down."""
    t = clock(seconds)
    return np.sin(2 * np.pi * f * t * np.exp(-t * 2)) * np.exp(-t * 14) + 0.3 * noise(
        seconds, 40
    ) * np.exp(-t * 30)


def engine(seconds: float) -> np.ndarray:
    """A bus idling and pulling away."""
    t = clock(seconds)
    throb = (
        np.sin(2 * np.pi * 55 * t)
        + 0.6 * np.sin(2 * np.pi * 82 * t)
        + 1.4 * noise(seconds, 200)
    )
    return throb * (1 + 0.3 * np.sin(2 * np.pi * 11 * t))


add(
    0,
    swell(
        noise(14.6, 300) * (1 + 0.5 * np.sin(2 * np.pi * 0.17 * clock(14.6))), 0.05, 1.5
    ),
    0.07,
)
NIGHT = [69, 72, 76, 72, 65, 69, 74, 69]
DAY = [72, 76, 79, 84, 77, 81, 84, 81]
for i, at in enumerate(np.arange(0.0, 14.4, 0.6)):
    add(at, note(NIGHT[i % 8]), 0.11)
    if i % 4 == 0:
        add(at, note(NIGHT[i % 8] - 24, 2.4), 0.13)
for i, at in enumerate(np.arange(14.6, 24.6, 0.4)):
    add(at, note(DAY[i % 8]), 0.12)
    if i % 4 == 0:
        add(at, note(DAY[i % 8] - 24, 2.0), 0.13)
for at, m in ((23.9, 72), (24.15, 79), (24.4, 84)):
    add(at, note(m, 1.0), 0.7)

add(0, swell(engine(4.6), 0.05, 1.2), 0.13)
add(1.0, swell(noise(0.6, 4), 0.02, 0.5), 0.09)
for at in (2.35, 17.7):
    add(at, thump(140), 0.35)
for at in np.arange(1.2, 2.3, 0.35):
    add(at, thump(190, 0.2), 0.2)
add(4.15, glide(330, 990, 0.3), 0.14)
for at in (5.1, 5.45, 5.8):
    add(at, glide(700, 520, 0.22), 0.09)
for at in np.arange(8.1, 9.7, 0.4):
    add(at, thump(85), 0.45)
add(9.95, thump(55, 0.7), 0.7)
add(10.35, glide(400, 620, 0.25), 0.1)
add(10.95, glide(220, 660, 0.55), 0.15)
add(12.05, glide(620, 150, 0.5), 0.15)
for at in np.arange(13.3, 14.8, 0.4):
    add(at, thump(85), 0.35)
for at in (14.9, 15.2, 15.55, 22.9, 23.2):
    add(at, glide(2600, 3400, 0.09), 0.07)
    add(at + 0.13, glide(3100, 2500, 0.08), 0.05)
add(15.0, swell(engine(4.6), 0.9, 1.0), 0.12)
add(16.7, swell(noise(0.6, 4), 0.02, 0.5), 0.09)
for at in np.arange(17.2, 18.5, 0.36):
    add(at, thump(190, 0.2), 0.2)
add(19.1, thump(120), 0.3)
add(19.25, glide(400, 800, 0.3), 0.1)
for i, m in enumerate((72, 76, 79, 84, 88)):
    add(19.7 + 0.11 * i, note(m, 2.2), 0.2)

out = np.tanh(mix * 1.2) / 1.2
soundfile.write(Path(__file__).parent / "bed.wav", np.stack([out, out], 1), SR)
# The engine ducks the bed under the voice, and its compressor stops where the voice does: the voice is given
# silence to the last frame so that the bed is heard until then.
voice, rate = soundfile.read(Path(__file__).parent / "voice.wav", dtype="float32")
soundfile.write(
    Path(__file__).parent / "voice.wav",
    np.pad(voice, (0, max(0, int(LENGTH * rate) - len(voice)))),
    rate,
)
