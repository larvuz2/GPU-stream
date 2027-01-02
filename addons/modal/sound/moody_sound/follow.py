# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""How well a picture follows a sound: what changes in the picture, when, and how late.

The picture is measured small and in gray: `light`, its mean, and `motion`,
how much of it changed since the frame before. Each is laid against what is
heard: the hits one by one, and the channels as curves.

**Hits.** The picture's motion has jumps, and the strong hits are laid over
them at every lag up to `FAR`. At each lag the kinds of hit that count are
those that find a jump within `NEAR` well more often than chance would, a
picture that flickers all the time being near every hit. The lag taken is the
one where those hits find jumps and the jumps, by their size, find those hits:
on a steady beat a kind the picture does not follow finds every jump too, a
part of a beat away, but leaves the others unexplained. Of two that do about
as well the smaller is taken. A film that is in time has each hit on the
frame nearest to it, so up to half a frame either way; a page that plays shows
it on its next frame, so up to one late.

**Curves.** The correlation of a channel with the light, or of its rise with
the motion, at every shift up to `MOST` either way. The best shift is read
between two frames from the peak's own shape. On a steady beat a shift of a
whole beat fits as well, so the peak nearest to none is taken among those
about as high.
"""

from __future__ import annotations

from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field

import numpy as np

from moody_sound.control import Control, Event

NEAR = 0.045
"""How far from a hit, moved by the lag, a jump may be to be its own, in seconds."""
FAR = 0.4
"""The furthest lag looked at for the hits, in seconds."""
OVER_CHANCE = 0.4
"""How far over chance the share of a kind's hits with a jump is for the picture to follow it: the best of many lags is well over chance with a picture that follows nothing."""
ALONG = 0.25
"""The same for a further kind to be named beside one that is followed, at the lag of that one."""
FARTHER = 0.5
"""What the furthest lag costs against none, where 1 is a perfect fit."""
CLOSE = 0.15
"""How near to the best lag's fit another's is for the two to be hard to tell apart."""
MOST = 0.5
"""The furthest shift looked at, in seconds."""
ALIKE = 0.4
"""The least correlation worth naming."""
STRONG = 0.35
"""How strong a hit is to be looked for."""
LEAST = 3
"""How many strong hits a kind needs to be gone by."""
ENOUGH = 8
"""How many hits answered are enough to tell a lag by, whatever the others do."""
STRONGEST = 5
"""How many of the strongest hits are asked where fewer were answered: half of them have to be."""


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
    """How a kind of hit is answered at the picture's lag: how many there are, how many by a jump, and the share that would be by chance."""

    kind: str
    count: int
    answered: int
    chance: float

    @property
    def over(self) -> float:
        """How far the share answered is over chance."""
        return self.answered / self.count - self.chance


@dataclass(frozen=True)
class Followed:
    """How late a picture is for the hits it follows, in seconds, or nothing where it follows none, and each kind of hit.

    `by` names the kinds it follows, the best answered first. `other` is a lag
    that fits about as well with the kinds `others`, as an even beat has one
    between its hits. A lag that rests on a few weak hits, the strongest being
    unanswered at it, is not `sure`.
    """

    late: float | None
    kinds: list[Hits]
    by: tuple[str, ...] = ()
    left: dict[str, str] = field(default_factory=dict)
    """Why a kind of hit is not among `kinds`."""
    other: float | None = None
    others: tuple[str, ...] = ()
    sure: bool = True
    """Whether what was answered is enough to tell the lag by."""
    strongest: float | None = None
    """The second of the strongest hit that was looked for, to look at in the picture."""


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


def nearest(seen: np.ndarray, at: np.ndarray) -> np.ndarray:
    """How far the nearest of the seconds seen is from each of `at`, later ones above 0."""
    around = np.concatenate([[-np.inf], seen, [np.inf]])
    index = np.searchsorted(around, at, side="right")
    before, after = around[index - 1] - at, around[index] - at
    return np.where(-before < after, before, after)


def apart(at: Sequence[float], most: int | None = None) -> np.ndarray:
    """The first `most` of these seconds that are further than `NEAR` from one another, since several kinds tell one hit."""
    kept: list[float] = []
    for second in at:
        if len(kept) == most:
            break
        if all(abs(second - other) > NEAR for other in kept):
            kept.append(second)
    return np.array(kept)


def _few(hits: Sequence[Event], strong: int, first: float, last: float) -> str:
    """Why a kind of hit is not gone by."""
    if not hits:
        return "the sound has none"
    inside = sum(first <= at <= last for at, _ in hits)
    told = f"{inside} from {first:.1f} to {last:.1f} s"
    if strong < inside:
        told += f", of which {strong} {'is' if strong == 1 else 'are'} {STRONG} strong or more"
    return f"{told}; it takes {LEAST}"


def followed(events: Mapping[str, Sequence[Event]], picture: Picture) -> Followed:
    """How late a picture is for the hits it follows, and how each kind is answered at that lag; kinds with fewer than `LEAST` strong hits are left out."""
    first, last = picture.times[0] + FAR, picture.times[-1] - FAR
    strong = {kind: np.array([at for at, strength in hits if strength >= STRONG and first <= at <= last]) for kind, hits in events.items()}
    left = {kind: _few(events[kind], len(rows), first, last) for kind, rows in strong.items() if len(rows) < LEAST}
    strong = {kind: rows for kind, rows in strong.items() if len(rows) >= LEAST}
    seen = jumps(picture)
    if not strong or not len(seen):
        return Followed(None, [Hits(kind, len(rows), 0, 0.0) for kind, rows in strong.items()], left=left)
    heaviest = apart([at for _, at in sorted((-strength, at) for hits in events.values() for at, strength in hits if first <= at <= last)], STRONGEST)
    chance = float((np.abs(nearest(seen, np.arange(first, last, 0.01))) <= NEAR).mean())
    weight = np.interp(seen, picture.times, picture.motion)

    def at_lag(lag: float) -> tuple[float, list[str]]:
        kinds = [kind for kind, rows in strong.items() if (np.abs(nearest(seen, rows + lag)) <= NEAR).mean() - chance > OVER_CHANCE]
        if not kinds:
            return 0.0, []
        due = np.unique(np.concatenate([strong[kind] for kind in kinds])) + lag
        inside = (seen >= due[0] - NEAR) & (seen <= due[-1] + NEAR)
        explained = weight[inside & (np.abs(nearest(due, seen)) <= NEAR)].sum() / max(weight[inside].sum(), 1e-9)
        found = (np.abs(nearest(seen, due)) <= NEAR).mean()
        return 2 * explained * found / max(explained + found, 1e-9), kinds

    def settled(lag: float, kinds: list[str]) -> float:
        off = np.concatenate([nearest(seen, strong[kind] + lag) for kind in kinds])
        return lag + float(np.median(off[np.abs(off) <= NEAR]))

    def told(lag: float, kinds: Sequence[str]) -> bool:
        """Whether enough is answered at a lag: many hits, or else half of the strongest of any kind."""

        def answered(at: np.ndarray) -> int:
            return int((np.abs(nearest(seen, at + lag)) <= NEAR).sum())

        return answered(apart([at for kind in kinds for at in strong[kind].tolist()])) >= ENOUGH or 2 * answered(heaviest) >= len(heaviest)

    lags = np.arange(-round(FAR * 100), round(FAR * 100) + 1) / 100
    tried = [at_lag(lag) for lag in lags.tolist()]
    fits = np.array([fit for fit, _ in tried])
    worth = np.where(fits > 0, fits - FARTHER * np.abs(lags) / FAR, -np.inf)
    best = int(worth.argmax())
    late = settled(float(lags[best]), tried[best][1]) if tried[best][1] else None
    second = int(np.where(np.abs(lags - lags[best]) > 2 * NEAR, worth, -np.inf).argmax())
    rows = [Hits(kind, len(hits), int((np.abs(nearest(seen, hits + (late or 0.0))) <= NEAR).sum()), chance) for kind, hits in strong.items()]
    by = tuple(made.kind for made in sorted(rows, key=lambda made: -made.over) if made.kind in tried[best][1] or late is not None and made.over > ALONG)
    if not tried[second][1] or fits[second] < fits[best] - CLOSE:
        return Followed(late, rows, by, left, sure=late is not None and told(late, by), strongest=float(heaviest[0]))
    return Followed(late, rows, by, left, settled(float(lags[second]), tried[second][1]), tuple(tried[second][1]), late is not None and told(late, by), float(heaviest[0]))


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
