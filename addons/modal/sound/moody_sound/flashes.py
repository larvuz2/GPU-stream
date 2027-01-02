# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Counts how often a finished picture flashes.

A flash is a swing of relative luminance by a tenth of white or more and the
swing back, where the darker side is under 0.8 (WCAG 2.2, "general flash").
The picture is read as a grid of cells. A cell swings when it has gone a tenth
from its last turn, and the picture when a quarter of its cells swing the same
way within `TOGETHER`. Two swings, there and back, are a flash, and more than
three flashes within any second are too many.

This counts light alone. It knows nothing of saturated red, which has a limit
of its own, nor of how large the picture is shown, and it is no broadcast
test.
"""

from __future__ import annotations

from collections.abc import Sequence
from dataclasses import dataclass

import numpy as np

from moody_sound.media import to_light

CELLS = (32, 18)
"""The cells a picture is read as, across and down."""
STEP, DARK, AREA = 0.1, 0.8, 0.25
"""How far a swing goes, what its darker side is under, and how much of the picture swings."""
TOGETHER = 0.05
"""How near in time cells swing for it to be one swing of the picture, in seconds."""
MOST = 3
"""The most flashes a second may hold."""


@dataclass(frozen=True)
class Stretch:
    """A part of a film that flashes too often, in seconds, with the most flashes one of its seconds holds."""

    start: float
    end: float
    most: int


def turns(light: np.ndarray) -> list[tuple[int, int, int]]:
    """Every swing of every cell, as the frame by which it has gone far enough, its way (1 or -1), and the cell; `light` has a row a frame."""
    low, high, way = light[0].copy(), light[0].copy(), np.zeros(light.shape[1], int)
    out = []
    for frame, now in enumerate(light):
        low, high = np.minimum(low, now), np.maximum(high, now)
        rises = (way <= 0) & (now - low >= STEP - 1e-6) & (low < DARK)
        falls = (way >= 0) & (high - now >= STEP - 1e-6) & (now < DARK) & ~rises
        for cells, turned in ((rises, 1), (falls, -1)):
            way[cells] = turned
            low[cells] = high[cells] = now[cells]
            out += [(frame, turned, int(cell)) for cell in np.flatnonzero(cells)]
    return out


def swings(frames: Sequence[np.ndarray], times: np.ndarray) -> list[float]:
    """The seconds the picture as a whole swings at, lighter and darker by turns; the frames are gray bytes."""
    if not len(frames):
        return []
    light = to_light(np.stack(frames).reshape(len(frames), -1) / 255)
    lately: dict[int, dict[int, float]] = {1: {}, -1: {}}
    out: list[float] = []
    last = 0
    for frame, way, cell in turns(light):
        now = float(times[frame])
        cells = lately[way]
        cells[cell] = now
        if way != last and sum(now - at <= TOGETHER + 1e-6 for at in cells.values()) >= AREA * light.shape[1]:
            out.append(now)
            last = way
            cells.clear()
    return out


def flashes_from(at: Sequence[float], first: int) -> tuple[int, float]:
    """How many whole flashes lie within a second of a swing, and the second of the last."""
    held = [other for other in at[first : first + 1000] if other - at[first] < 1 - 1e-6]
    return len(held) // 2, held[-1]


def too_many(at: Sequence[float]) -> list[Stretch]:
    """The stretches in which some second holds more than three flashes, by the seconds of the swings."""
    out: list[Stretch] = []
    for first, start in enumerate(at):
        count, end = flashes_from(at, first)
        if count <= MOST:
            continue
        if out and start <= out[-1].end:
            out[-1] = Stretch(out[-1].start, end, max(out[-1].most, count))
        else:
            out.append(Stretch(start, end, count))
    return out


def most(at: Sequence[float]) -> int:
    """The most flashes any second holds."""
    return max((flashes_from(at, first)[0] for first in range(len(at))), default=0)
