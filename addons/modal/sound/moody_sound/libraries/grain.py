# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""A cloud of grains: short pieces of a sound, many a second, each from about where the cloud is.

Where the cloud reads (`position`), how long a grain is, how many there are,
how far each strays (`spray`), and its pitch are all values that may move
(`moves`), so a picture can scrub through a sound or tear it apart.

Each grain's start, place, pitch, and pan are drawn by lot from one seed, and
the grains fall a little unevenly in time, since an even row of them hums at
the rate they come. The cloud is brought to one loudness whatever its density
and grain length: grains that overlap add by their power.
"""

from __future__ import annotations

import numpy as np

from moody_sound.libraries.moves import Value, at

RATE = 48000
MOST = 2000.0
"""The most grains a second."""


def grain(
    sound: np.ndarray,
    grain: Value = 0.08,
    density: Value = 40.0,
    spray: Value = 0.05,
    pitch: Value = 0.0,
    scatter: Value = 0.0,
    position: Value | None = None,
    speed: float = 1.0,
    spread: Value = 0.5,
    reverse: Value = 0.0,
    level: Value = 0.0,
    seconds: float | None = None,
    seed: int = 0,
    rate: int = RATE,
) -> np.ndarray:
    """A sound taken apart into grains, as stereo.

    Args:
        sound: Channels by samples.
        grain: A grain's seconds.
        density: Grains a second, up to 2000.
        spray: How many seconds around its place a grain may be taken from.
        pitch: Semitones up or down.
        scatter: How many semitones around that a grain may be.
        position: The second of the sound the cloud is at; without one it goes through at `speed`.
        speed: How fast it goes through, 0.25 being four times as long and 0 standing still at the start.
        spread: How far to the sides grains are put, from 0 to 1.
        reverse: How many of the grains run backward, from 0 to 1.
        level: Decibels.
        seconds: The result's length; else the sound's, by `speed`.
        seed: Draws other grains.
        rate: The sound's samples a second.

    Raises:
        ValueError: There is no sound, or its length has to be given and is not.
    """
    source = np.atleast_2d(np.asarray(sound, dtype=np.float32))[:2]
    length = source.shape[1]
    if not length:
        raise ValueError("there is no sound in it")
    if seconds is None:
        if position is None and speed <= 0:
            raise ValueError("a cloud that stands still needs its length in seconds")
        seconds = length / rate / (speed if position is None else 1.0)
    random = np.random.default_rng(seed)
    grid = np.arange(0, seconds, 0.005)
    wanted = np.clip(at(density, grid), 0, MOST)
    due = np.concatenate([[0.0], np.cumsum(wanted * 0.005)])
    numbers = np.arange(int(due[-1]))
    starts = np.interp(numbers + random.random(len(numbers)) * 0.9, due, np.append(grid, seconds))
    sizes = np.clip(at(grain, starts), 0.002, 5.0)
    places = (at(position, starts) if position is not None else starts * speed) + (2 * random.random(len(starts)) - 1) * at(spray, starts)
    ratios = 2 ** ((at(pitch, starts) + (2 * random.random(len(starts)) - 1) * at(scatter, starts)) / 12)
    pans = np.clip((2 * random.random(len(starts)) - 1) * at(spread, starts), -1, 1)
    backward = random.random(len(starts)) < at(reverse, starts)
    overlap = np.maximum(1.0, np.interp(starts, grid, wanted) * sizes * 0.375)
    gains = 10 ** (at(level, starts) / 20) / np.sqrt(overlap)
    out = np.zeros((2, round(seconds * rate) + int(5.1 * rate)), dtype=np.float32)
    shapes: dict[int, np.ndarray] = {}
    along = np.arange(length)
    for start, size, place, ratio, pan, back, gain in zip(starts, sizes, places, ratios, pans, backward, gains, strict=True):
        samples = max(32, round(size * rate))
        shape = shapes.setdefault(samples, np.hanning(samples + 2)[1:-1].astype(np.float32))
        middle = min(max(place * rate, 0.0), length - 1.0)
        where = middle + (np.arange(samples) - samples / 2) * (-ratio if back else ratio)
        low, high = max(0, int(where.min()) - 1), min(length, int(where.max()) + 2)
        piece = np.stack([np.interp(where, along[low:high], channel[low:high], 0, 0) for channel in source]) if high > low else np.zeros((1, samples))
        turn = (pan + 1) * np.pi / 4
        first = round(start * rate)
        out[0, first : first + samples] += piece[0] * shape * (gain * np.sqrt(2) * np.cos(turn))
        out[1, first : first + samples] += piece[-1] * shape * (gain * np.sqrt(2) * np.sin(turn))
    return out[:, : round(seconds * rate)]
