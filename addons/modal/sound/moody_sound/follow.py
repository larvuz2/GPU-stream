# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""How well a picture follows a sound: what changes in the picture, when, and how late.

The picture is measured small and in gray: `light`, its mean, and `motion`,
how much of it changed since the frame before. Each is laid against what is
heard: the hits one by one, and the channels as curves.

**Hits.** Each strong hit looks for a jump of the picture's motion, all of
them at one lag, and the lag up to `FAR` at which most find one within `NEAR`
is how late the picture is. What counts is how many do against how many would
by chance, a picture that flickers all the time being near every hit; of two
lags that do as well the smaller is taken, since on a steady beat a whole
beat off fits too. A picture that is in time shows a hit on the next frame it
has, so it is half a frame late on average and never early.

**Curves.** The correlation of a channel with the light, or of its rise with
the motion, at every shift up to `MOST` either way. The best shift is read
between two frames from the peak's own shape. On a steady beat a shift of a
whole beat fits as well, so the peak nearest to none is taken among those
about as high.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from moody_sound.control import Control, Event

NEAR = 0.045
"""How far from a hit, moved by the lag, a jump may be to be its own, in seconds."""
FAR = 0.4
"""The furthest lag looked at for the hits, in seconds."""
MOST = 0.5
"""The furthest shift looked at, in seconds."""
ALIKE = 0.4
"""The least correlation worth naming."""
STRONG = 0.35
"""How strong a hit is to be looked for."""


@dataclass(frozen=True)
class Picture:
    """A picture's light and motion, one value a frame, with each frame's second of the sound."""

    times: np.ndarray
    light: np.ndarray
    motion: np.ndarray

    @property
    def fps(self) -> float:
        """Its frames a second, as they came."""
        return float(1 / np.median(np.diff(self.times))) if len(self.times) > 1 else 0.0


@dataclass(frozen=True)
class Hits:
    """How a kind of hit is answered: how many there are, how many by a jump, how many would be by chance, and how late, in seconds."""

    kind: str
    count: int
    answered: int
    chance: float
    late: float
    spread: float


@dataclass(frozen=True)
class Curve:
    """How a channel and a side of the picture go together, `late` being the picture's lag in seconds."""

    channel: str
    side: str
    r: float
    late: float
    still: float
    """The correlation with no shift at all."""


def pictured(frames: list[np.ndarray], times: np.ndarray) -> Picture:
    """Measures small gray frames."""
    stack = [frame.astype(np.float32) for frame in frames]
    light = np.array([frame.mean() / 255 for frame in stack])
    motion = np.array([0.0, *(float(np.abs(after - before).mean()) / 255 for before, after in zip(stack, stack[1:], strict=False))])
    return Picture(np.asarray(times, float), light, motion)


def jumps(picture: Picture) -> np.ndarray:
    """The seconds the picture changes much more than it does around them."""
    motion = picture.motion
    if len(motion) < 3 or motion.max() < 0.002:
        return np.empty(0)
    size = max(3, round(picture.fps * 0.4)) | 1
    padded = np.pad(motion, size // 2, mode="reflect")
    around = np.median(np.lib.stride_tricks.sliding_window_view(padded, size), axis=1)
    over = motion - around
    floor = max(0.0015, 0.12 * float(np.percentile(over, 99)), 2.5 * float(np.median(np.abs(motion - around))))
    before, after = np.concatenate([[0], over[:-1]]), np.concatenate([over[1:], [0]])
    return picture.times[(over > floor) & (over >= before) & (over > after)]


def answered(kind: str, hits: list[Event], picture: Picture) -> Hits | None:
    """How the strong hits of a kind are answered, or nothing where there are too few."""
    first, last = picture.times[0] + FAR, picture.times[-1] - FAR
    strong = np.array([at for at, strength in hits if strength >= STRONG and first <= at <= last])
    if len(strong) < 3:
        return None
    seen = jumps(picture)
    if not len(seen):
        return Hits(kind, len(strong), 0, 0.0, 0.0, 0.0)

    def nearest(at: np.ndarray) -> np.ndarray:
        index = np.clip(np.searchsorted(seen, at), 1, len(seen) - 1) if len(seen) > 1 else np.zeros(len(at), int)
        before, after = seen[index - 1] if len(seen) > 1 else seen[index], seen[index]
        return np.where(np.abs(before - at) < np.abs(after - at), before, after) - at

    lags = np.arange(-round(FAR * 100), round(FAR * 100) + 1) / 100
    share = np.array([(np.abs(nearest(strong + lag)) <= NEAR).mean() for lag in lags])
    lag = float(lags[(share - 0.12 * np.abs(lags) / FAR).argmax()])
    chance = float((np.abs(nearest(np.arange(first, last, 0.01))) <= NEAR).mean())
    off = nearest(strong + lag)
    found = off[np.abs(off) <= NEAR] + lag
    middle = float(np.median(found)) if len(found) else 0.0
    spread = float(np.median(np.abs(found - middle))) if len(found) else 0.0
    return Hits(kind, len(strong), len(found), chance, middle, spread)


def together(a: np.ndarray, b: np.ndarray, rate: float) -> tuple[float, float, float]:
    """The best correlation of two rows within `MOST` either way, how late the second is then, and the correlation unshifted."""
    most = min(round(MOST * rate), len(a) // 3)
    scores = []
    for shift in range(-most, most + 1):
        x = a[max(0, -shift) : len(a) - max(0, shift)]
        y = b[max(0, shift) : len(b) - max(0, -shift)]
        x, y = x - x.mean(), y - y.mean()
        size = float(np.sqrt((x * x).sum() * (y * y).sum()))
        scores.append(float((x * y).sum()) / size if size > 1e-9 else 0.0)
    row = np.array(scores)
    size = np.abs(row)
    inner = np.arange(1, len(row) - 1)
    peaks = inner[(size[inner] >= size[inner - 1]) & (size[inner] >= size[inner + 1])]
    if not len(peaks):
        peaks = np.array([int(size.argmax())])
    tall = peaks[size[peaks] >= 0.95 * size[peaks].max()]
    best = int(tall[np.abs(tall - most).argmin()])
    part = 0.0
    if 0 < best < len(row) - 1:
        low, mid, high = size[best - 1], size[best], size[best + 1]
        bend = low - 2 * mid + high
        part = 0.5 * (low - high) / bend if abs(bend) > 1e-12 else 0.0
    return float(row[best]), (best - most + part) / rate, float(row[most])


def curves(control: Control, picture: Picture) -> list[Curve]:
    """Every channel against the light and its rise against the motion, the best first, those that hardly go together left out."""
    rate = control.rate
    times = np.arange(picture.times[0], picture.times[-1], 1 / rate)
    if len(times) < 4 * MOST * rate:
        return []
    light = np.interp(times, picture.times, picture.light)
    motion = np.interp(times, picture.times, picture.motion)
    rows = {"": control.mix, **control.stems}
    found = []
    for stem, part in rows.items():
        for name, channel in part.channels.items():
            heard = np.interp(times, np.arange(len(channel)) / rate, channel)
            if np.ptp(heard) < 0.02:
                continue
            address = f"{stem}.{name}" if stem else name
            if np.ptp(light) > 0.004:
                found.append(Curve(address, "light", *together(heard, light, rate)))
            rise = np.maximum(np.diff(heard, prepend=heard[0]), 0)
            if np.ptp(motion) > 0.002 and rise.max() > 0:
                found.append(Curve(f"{address}'s rise", "motion", *together(rise, motion, rate)))
    found = [made for made in found if made.r >= ALIKE or (made.side == "light" and made.r <= -ALIKE)]
    return sorted(found, key=lambda made: -abs(made.r))
