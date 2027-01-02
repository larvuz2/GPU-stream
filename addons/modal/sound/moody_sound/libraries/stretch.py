# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Extreme stretching: a second becomes a minute, and a chord a place to stand in.

This is the method of Nasca Octavian Paul's PaulStretch. A long window moves
over the sound at a fraction of the speed it is written at. In each window the
strength of every frequency is kept and its phase is drawn by lot, so nothing
of the sound's moments is left, only its color, changing slowly. The pieces
overlap by half, each faded by half a sine, which keeps the power even since
phases drawn by lot do not cancel.

The window decides what stays: at 0.25 s and more a voice becomes a choir and
a piano an organ of its own resonances; at 0.05 s rhythm can still be heard.
Left and right draw their own phases, so a mono sound comes out wide.

A loop is stretched in a circle: its last pieces overlap its first ones, so it
goes round without a seam, which is how the pads of `instruments/` are made.
"""

from __future__ import annotations

import numpy as np

from moody_sound.libraries.moves import Move, Value, at

RATE = 48000
LONGEST = 1800.0


def _size(samples: float) -> int:
    """The even length of small factors a Fourier transform is quick at, from `samples` up."""
    size = max(256, int(samples))
    while True:
        size += size % 2
        rest = size
        for factor in (2, 3, 5):
            while rest % factor == 0:
                rest //= factor
        if rest == 1:
            return size
        size += 2


def stretch(
    sound: np.ndarray,
    times: Value = 8.0,
    window: float = 0.25,
    freeze: Value | None = None,
    seconds: float | None = None,
    pitch: Value = 0.0,
    loop: bool = False,
    seed: int = 0,
    rate: int = RATE,
) -> np.ndarray:
    """A sound made `times` as long, its pitch kept.

    Args:
        sound: Channels by samples; mono comes out as stereo.
        times: How many times as long it gets; one that moves does so over the seconds of the result.
        window: The seconds one piece sees. Longer is smoother.
        freeze: Instead of going on, stands still at this second of the sound, or goes to the seconds a move says.
        seconds: The result's length, needed to freeze; else all of the sound is used once.
        pitch: Semitones up or down.
        loop: Makes the end run into the start.
        seed: Draws other phases.
        rate: The sound's samples a second.

    Raises:
        ValueError: There is no sound, `times` is or comes to 0 or less, or the result would be longer than half an hour.
    """
    source = np.atleast_2d(np.asarray(sound, dtype=np.float32))
    if source.shape[0] == 1:
        source = np.repeat(source, 2, axis=0)
    length = source.shape[1]
    if not length:
        raise ValueError("there is no sound in it")
    if not isinstance(times, Move) and not 0 < float(times) < np.inf:
        raise ValueError(f"times has to be over 0, and not {float(times):g}")
    size = _size(window * rate)
    hop = size // 2
    if freeze is not None:
        seconds = seconds or 10.0
    if seconds is None and not isinstance(times, Move):
        seconds = length * float(times) / rate
    count = int(np.ceil((seconds or LONGEST) * rate / hop))
    when = np.arange(count) * hop / rate
    if freeze is not None:
        places = at(freeze, when) * rate
    else:
        slower = at(times, when)
        if not np.all(slower > 0):
            raise ValueError(f"times comes to {float(slower.min()):g} on its way, and has to stay over 0")
        places = np.concatenate([[0.0], np.cumsum(hop / np.maximum(slower, 0.01))])[:count]
        if seconds is None:
            count = int(np.searchsorted(places, length))
            places = places[:count]
    if count * hop > LONGEST * rate:
        raise ValueError(f"it would be longer than {LONGEST / 60:.0f} minutes")
    ratios = 2 ** (at(pitch, when[:count]) / 12)
    random = np.random.default_rng(seed)
    taper = np.sin(np.pi * (np.arange(size) + 0.5) / size).astype(np.float32)
    wrapped = loop and freeze is None
    before = 0 if wrapped else size
    tail = source[:, : size * 2] if wrapped else np.zeros((source.shape[0], size * 2), dtype=np.float32)
    padded = np.concatenate([np.zeros((source.shape[0], before), dtype=np.float32), source, tail], axis=1)
    out = np.zeros((source.shape[0], (count + 1) * hop), dtype=np.float32)
    for piece in range(count):
        centered = 0.0 if freeze is None else size * ratios[piece] / 2
        start = before + min(max(places[piece], 0.0), length - 1) - centered
        out[:, piece * hop : piece * hop + size] += _piece(padded, max(start, 0.0), size, ratios[piece], taper, random)
    if loop:
        out[:, :hop] += out[:, -hop:]
        return out[:, : count * hop]
    return out[:, : round(seconds * rate)] if seconds else out[:, : count * hop]


def _piece(sound: np.ndarray, start: float, size: int, ratio: float, taper: np.ndarray, random: np.random.Generator) -> np.ndarray:
    """One window's color with its phases drawn by lot, at `ratio` times the pitch."""
    if ratio == 1:
        first = int(round(start))
        taken = sound[:, first : first + size]
        taken = np.pad(taken, ((0, 0), (0, size - taken.shape[1])))
    else:
        along = np.arange(size) * ratio + start
        taken = np.stack([np.interp(along, np.arange(sound.shape[1]), channel, 0, 0) for channel in sound])
    strength = np.abs(np.fft.rfft(taken * taper, axis=1))
    phases = np.exp(2j * np.pi * random.random(strength.shape))
    phases[:, [0, -1]] = 1
    return (np.fft.irfft(strength * phases, size, axis=1) * taper * np.sqrt(2)).astype(np.float32)
