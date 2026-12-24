# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Where in time a bar and a beat are: a score's meters and tempos.

Everything inside is counted in quarter notes from the start, as MIDI counts.
A bar and a beat are turned into quarters by the meters, and quarters into
seconds by the tempos. A tempo either holds until the next one or is reached
gradually, evenly from beat to beat, which is what the logarithm in `seconds`
adds up.
"""

from __future__ import annotations

import math
from bisect import bisect_right
from collections.abc import Sequence
from dataclasses import dataclass


@dataclass(frozen=True)
class Meter:
    """A meter from a bar on, that bar starting at `quarters`."""

    bar: int
    quarters: float
    beats: int
    unit: int
    """The note a beat is: 4 for a quarter, 8 for an eighth."""

    @property
    def beat(self) -> float:
        """A beat's length in quarters."""
        return 4 / self.unit


@dataclass(frozen=True)
class Tempo:
    """A tempo from a place on, in quarter notes a minute; `ramp` when it is reached gradually from the one before."""

    quarters: float
    bpm: float
    ramp: bool = False


class Timeline:
    """A score's bars, beats, and seconds."""

    def __init__(self, meters: Sequence[tuple[int, int, int]], tempos: Sequence[Tempo] = ()) -> None:
        self.meters: list[Meter] = []
        for bar, beats, unit in meters:
            quarters = self.bar(bar) if self.meters else 0.0
            self.meters.append(Meter(bar, quarters, beats, unit))
        self.tempos = list(tempos) or [Tempo(0, 120)]
        self._starts = [0.0]
        for here, after in zip(self.tempos, self.tempos[1:]):
            self._starts.append(self._starts[-1] + _lasts(here, after, after.quarters))

    def meter(self, bar: int) -> Meter:
        """The meter a bar is in."""
        return self.meters[bisect_right([meter.bar for meter in self.meters], bar) - 1]

    def bar(self, bar: int) -> float:
        """Where a bar starts, in quarters."""
        meter = self.meter(bar)
        return meter.quarters + (bar - meter.bar) * meter.beats * meter.beat

    def place(self, quarters: float) -> tuple[int, float]:
        """The bar and the beat, counted from 1, of a place in quarters."""
        meter = self.meters[max(0, bisect_right([meter.quarters for meter in self.meters], quarters + 1e-9) - 1)]
        beats = (quarters - meter.quarters) / meter.beat
        bars = math.floor(beats / meter.beats + 1e-9)
        return meter.bar + bars, max(1.0, beats - bars * meter.beats + 1)

    def seconds(self, quarters: float) -> float:
        """When a place in quarters comes."""
        at = max(0, bisect_right([tempo.quarters for tempo in self.tempos], quarters) - 1)
        after = self.tempos[at + 1] if at + 1 < len(self.tempos) else None
        return self._starts[at] + _lasts(self.tempos[at], after, quarters)

    def quarters(self, seconds: float) -> float:
        """The place in quarters that comes at a time."""
        at = max(0, bisect_right(self._starts, seconds) - 1)
        here = self.tempos[at]
        after = self.tempos[at + 1] if at + 1 < len(self.tempos) else None
        left = seconds - self._starts[at]
        slope = _slope(here, after)
        if slope:
            return here.quarters + here.bpm * math.expm1(left * slope / 60) / slope
        return here.quarters + left * here.bpm / 60


    def steps(self) -> list[tuple[float, float]]:
        """The tempos as sudden changes only, a gradual one as a small step every quarter of a beat, for what knows no other."""
        out = []
        for before, mark in zip([None, *self.tempos], self.tempos):
            if mark.ramp and before:
                span, gained = mark.quarters - before.quarters, mark.bpm - before.bpm
                count = max(1, round(span * 4))
                out.pop()
                out += [(before.quarters + span * i / count, before.bpm + gained * (i + 0.5) / count) for i in range(count)]
            out.append((mark.quarters, mark.bpm))
        return out


def _slope(here: Tempo, after: Tempo | None) -> float:
    """How many beats a minute the tempo gains with each quarter between two of its marks."""
    return (after.bpm - here.bpm) / (after.quarters - here.quarters) if after and after.ramp else 0.0


def _lasts(here: Tempo, after: Tempo | None, quarters: float) -> float:
    """The seconds from a tempo's mark to a place before the next."""
    slope = _slope(here, after)
    if slope:
        return 60 / slope * math.log1p(slope * (quarters - here.quarters) / here.bpm)
    return (quarters - here.quarters) * 60 / here.bpm
