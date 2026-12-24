# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The spaces a score's parts share: a hall, a room, or a plate, and a delay whose echoes darken.

**Reverb.** A space is its impulse response, made and not recorded: noise in
octave bands, each falling at its own rate, since air and walls take the high
end first. A hall's sound builds up over tens of milliseconds and starts with
a few separate reflections, a plate's is dense at once. Both sides of the
input reach both sides of the output through noises of their own, so a part
in the middle comes back wide. The same settings are always the same space.

**Delay.** Each echo is the last one through the same low and high cut,
turned down by the feedback. All of them together are one fraction of the
delay's own response, so the whole of it is a single multiplication of the
sound's spectrum.

What a space gives back of a steady sound in the middle of the range is as
loud as what it was sent, so a send's level says how far under the part its
reverb sits.
"""

from __future__ import annotations

import zlib
from typing import Any

import numpy as np

from . import dsp

CHARACTER: dict[str, dict[str, Any]] = {
    "hall": {"build": 0.030, "high": 0.38, "reflections": 14, "span": (0.012, 0.095), "strength": 0.5},
    "room": {"build": 0.004, "high": 0.55, "reflections": 10, "span": (0.003, 0.035), "strength": 0.9},
    "plate": {"build": 0.001, "high": 0.70, "reflections": 0, "span": (0, 0), "strength": 0.0},
}
"""How each kind of reverb differs: the seconds its sound takes to build up, how long the top octaves last beside
the middle, and its separate reflections: how many, when, and how strong beside what follows."""
BANDS = (125, 250, 500, 1000, 2000, 4000, 8000, 16000)


def respond(space: Any, sent: np.ndarray, length: int) -> np.ndarray:
    """What a space (`notation.Space`) gives back of a stereo sound, `length` samples of it."""
    if space.type == "delay":
        return _echoes(space, sent, length)
    impulses = _impulses(space).astype(np.float32)
    size = dsp.fft_size(sent.shape[1] + impulses.shape[2])
    spectrum = np.fft.rfft(sent, size)
    out = np.empty((2, length), np.float32)
    for side in range(2):
        out[side] = np.fft.irfft((spectrum * np.fft.rfft(impulses[side], size)).sum(0), size)[:length]
    return out


def _echoes(space: Any, sent: np.ndarray, length: int) -> np.ndarray:
    """A feedback delay with its filters inside the loop."""
    # An echo that would come round the end of the transform to its start has fallen 80 dB by then
    turns = np.log(1e-4) / np.log(max(space.feedback, 1e-3))
    size = dsp.fft_size(length + int((space.time * (turns + 1) + space.predelay / 1000) * dsp.RATE))
    f = np.fft.rfftfreq(size, 1 / dsp.RATE)
    once = dsp.high_pass(space.low_cut)(f) * dsp.low_pass(space.high_cut)(f) * np.exp(-2j * np.pi * f * space.time)
    whole = once / (1 - space.feedback * once) * np.exp(-2j * np.pi * f * space.predelay / 1000)
    return np.fft.irfft(np.fft.rfft(sent, size) * whole.astype(np.complex64), size)[:, :length].astype(np.float32)


def _impulses(space: Any) -> np.ndarray:
    """A reverb's impulse responses, by output side and input side."""
    kind = CHARACTER[space.type]
    random = np.random.default_rng(zlib.crc32(space.type.encode()))
    first = int(space.predelay / 1000 * dsp.RATE)
    length = int(space.decay * 1.25 * dsp.RATE)
    time = np.arange(length) / dsp.RATE
    size = dsp.fft_size(length)
    f = np.fft.rfftfreq(size, 1 / dsp.RATE)
    noise = np.fft.rfft(random.standard_normal((2, 2, length)), size)
    octave = np.log2(np.maximum(f, 1) / BANDS[0])
    late = np.zeros((2, 2, length))
    for band, hertz in enumerate(BANDS):
        place = np.clip(octave, 0, len(BANDS) - 1)
        share = np.cos(np.clip(np.abs(place - band), 0, 1) * np.pi / 2)
        high = np.clip(np.log2(hertz / 1000) / 3, 0, 1)
        decay = space.decay * kind["high"] ** high
        late += np.fft.irfft(noise * share, size)[..., :length] * 10 ** (-3 * time / decay)
    late *= 1 - np.exp(-time / kind["build"])
    late[1, 0] *= 0.7
    late[0, 1] *= 0.7
    strongest = np.sqrt((late[..., : int(0.1 * dsp.RATE)] ** 2).mean()) if length else 1.0
    early = np.zeros_like(late)
    for at in random.uniform(*kind["span"], kind["reflections"]):
        place = min(length - 1, int(at * dsp.RATE))
        side, other = random.uniform(0.3, 1, 2) * random.choice((-1, 1), 2)
        early[random.integers(2), :, place] += np.array([side, other]) * strongest * kind["strength"] * 12 * (1 - at / 0.12)
    whole = late + early
    end = max(1, length // 8)
    whole[..., length - end :] *= dsp.fade(end)[::-1]
    spectrum = np.fft.rfft(whole, size)
    middle = (f > 300) & (f < 3000)
    whole /= np.sqrt((np.abs(spectrum[..., middle]) ** 2).sum(1).mean())
    whole = dsp.filtered(whole, lambda f: dsp.high_pass(space.low_cut)(f) * dsp.low_pass(space.high_cut)(f))
    return np.pad(whole, ((0, 0), (0, 0), (first, 0)))
