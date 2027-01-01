# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The score player's signal arithmetic, which the recipes are mixed with: its filters, drive, loudness, and limiter."""

from __future__ import annotations

from typing import Any

import numpy as np

from moody_sound import score
from moody_sound.cli import Wrong

if not score.scripts():
    raise Wrong("the score player's scripts are not on this machine, and the sounds are mixed with them; CUTROOM_SCRIPTS names their folder")

from scorekit import dsp, mixing  # noqa: E402
from scorekit.notation import Point  # noqa: E402

RATE = dsp.RATE
__all__ = ["RATE", "db", "dsp", "fitted", "gain", "line", "loudest", "mixing"]

db = dsp.db
gain = dsp.gain


def line(times: np.ndarray, values: np.ndarray) -> tuple[Any, ...]:
    """Times and values as the points the score player's filters and drive read."""
    return tuple(Point(float(at), float(value)) for at, value in zip(times, values, strict=True))


def fitted(sound: np.ndarray, length: int) -> np.ndarray:
    """A sound cut or filled with silence to `length` samples."""
    return np.pad(sound[:, :length], ((0, 0), (0, max(0, length - sound.shape[1]))))


def loudest(sound: np.ndarray, seconds: float = 0.05) -> tuple[float, int]:
    """The level of a sound's loudest stretch of `seconds` in decibels, and the sample its middle is at."""
    power = np.square(sound, dtype=np.float64).mean(axis=0)
    span = max(1, min(len(power), round(seconds * RATE)))
    running = np.concatenate([[0.0], np.cumsum(power)])
    means = running[span:] - running[:-span]
    where = int(np.argmax(means))
    return float(10 * np.log10(max(means[where] / span, 1e-12))), where + span // 2
