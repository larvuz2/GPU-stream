# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Holds a picture that flashes with the sound to three flashes a second, as the web kit does (`moody/web/src/soundmap/calm.ts`).

More than three flashes in any second over a large part of the screen can set
off a seizure (WCAG 2.2, success criterion 2.3.1). The screen does not ask
which lane lit it, so all that lights, darkens, or inverts the whole picture
shares one list of swings, lighter and darker, of which no second holds more
than three pairs.

**Hits** and cues go first: those of every kind such a lane reads are put
together, and the strongest are kept. One within 0.05 s of one that is kept
moves onto it, so a kick and a clap together flash once. A hit is two swings.

**Everything else** (a channel, a pulse, the clock) is slowed first: a pulse's
cycle doubles until it lasts a third of a second, and a channel takes at least
0.1 s to rise and 0.35 s to fall. Then what comes out is held: a lane that
turns by more than 0.05 of its way needs a swing of its own, or goes along
with one of the same way within 0.04 s, and stays where it was until there is
one. Nothing goes along with anything where a lane inverts the picture, since
lighter and darker then change places.

Each mapping of a lane counts for itself, before its `to` and its `blend`.
What a lane does to a picture depends on the picture, so this limits the
lanes, and `check` counts the flashes of a finished film. The web kit, which
also hears a sound as it comes, then keeps the earliest hits; here the whole
track is known, so a weak hit never takes the place of a strong one.
"""

from __future__ import annotations

import math
from bisect import bisect, insort
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, field, replace
from typing import Any

import numpy as np

from moody_sound import mapping
from moody_sound.control import Control, Event

MOST = 3
"""The most flashes a second may hold."""
ATTACK, RELEASE = 0.1, 0.35
"""The quickest a calmed channel rises and falls."""
TOGETHER = 0.05
"""How near two hits are one, and how long after it a hit is taken to fall, in seconds."""
NEAR = 0.04
"""How near a turn of another lane is to one of the same way that it goes along with, in seconds."""
SWING = 0.05
"""How far a lane moves, of its whole way, before it counts: in a picture's own values near white, 0.05 is a tenth of the light."""

Bounds = tuple[np.ndarray | float, np.ndarray | float]
"""The least and the most something may be, each second."""
OPEN: Bounds = (-np.inf, np.inf)


@dataclass
class Swings:
    """The seconds the picture gets lighter (1) or darker (-1) at, in order."""

    at: list[tuple[float, int]] = field(default_factory=list)

    def take(self, *swings: tuple[float, int]) -> bool:
        """Puts these in where every second is left with three pairs at most; on a film's frames a whole second may be short by a rounding, and is one."""
        room = 2 * MOST
        low, high = bisect(self.at, swings[0]), bisect(self.at, swings[-1])
        near = sorted([*self.at[max(0, low - room) : high + room], *swings])
        if any(last[0] - first[0] < 1 - mapping.HAIR for first, last in zip(near, near[room:], strict=False)):
            return False
        for swing in swings:
            insort(self.at, swing)
        return True

    def has(self, second: float, way: int) -> bool:
        """Whether the picture goes that way about now already."""
        beside = self.at[bisect(self.at, (second - NEAR - mapping.HAIR, -2)) : bisect(self.at, (second + NEAR + mapping.HAIR, 2))]
        return any(way == other for _, other in beside)


def read_by(given: Mapping[str, Any], control: Control) -> str:
    """The hits a mapping reads, as `kick`, `drums.kick`, or `hit:drop` for a cue in any of its ways; nothing where it reads none."""
    name = str(given.get("from", ""))
    if name.startswith(mapping.CUES):
        return f"hit:{name.partition(':')[2]}"
    stem, _, kind = name.rpartition(".")
    part = control.stems.get(stem) if stem else control.mix
    return name if name not in mapping.CLOCKS and part and kind in part.events and kind not in part.channels else ""


def lighter(given: Mapping[str, Any]) -> int:
    """1 where a mapping's value grows with what it reads, as if that were the light, and else -1."""
    first, last = given.get("to", (0, 1))
    return 1 if last >= first else -1


def hits(given: Mapping[str, Sequence[Event]], ways: Mapping[str, int], swings: Swings) -> dict[str, list[Event]]:
    """The hits of every kind that are kept, each at its strike: the strongest first, of equals the earliest, then by the kinds' own order."""
    kept: dict[str, list[Event]] = {kind: [] for kind in given}
    strikes: list[float] = []
    for kind, (at, strength) in sorted(((kind, hit) for kind, rows in given.items() for hit in rows), key=lambda row: (-row[1][1], row[1][0])):
        place = bisect(strikes, at)
        strike = min(strikes[max(0, place - 1) : place + 1], key=lambda other: abs(other - at), default=math.inf)
        if abs(strike - at) > TOGETHER + mapping.HAIR:
            if not swings.take((at, ways[kind]), (at + TOGETHER, -ways[kind])):
                continue
            strike = at
            strikes.insert(place, at)
        kept[kind].append((strike, strength))
    return {kind: sorted(rows) for kind, rows in kept.items()}


def slowed(given: Mapping[str, Any], control: Control) -> dict[str, Any]:
    """A mapping of a pulse or a channel that passes three times a second at most, or takes its time to rise and to fall."""
    if given.get("from") in ("beat", "bar", "lfo"):
        beat = 60 / control.tempo.bpm if control.tempo else 1.0
        meter = control.tempo.meter if control.tempo else 4
        every = float(given.get("every", mapping.EVERY[given["from"]]))
        while 0 < every * beat * (meter if given["from"] == "bar" else 1) < 1 / MOST:
            every *= 2
        return {**given, "every": every}
    return {**given, "attack": max(ATTACK, float(given.get("attack", 0))), "release": max(RELEASE, float(given.get("release", 0)))}


def held(rows: Sequence[np.ndarray], ways: Sequence[int], seconds: np.ndarray, swings: Swings, apart: bool) -> list[Bounds]:
    """The least and the most each of these rows may be at each second, so that it stays where it is until it may turn.

    They are walked side by side, in their order; `apart` is whether each
    needs swings of its own.
    """
    out = [(np.full(len(seconds), -np.inf), np.full(len(seconds), np.inf)) for _ in rows]
    up, turn = [False] * len(rows), [float(row[0]) for row in rows]
    for index, second in enumerate(seconds.tolist()):
        for which, row in enumerate(rows):
            now, way = float(row[index]), -1 if up[which] else 1
            turn[which] = way * min(way * turn[which], way * now)
            light = way * ways[which]
            if way * (now - turn[which]) > SWING and ((not apart and swings.has(second, light)) or swings.take((second, light))):
                up[which], turn[which] = not up[which], now
            least, most = out[which]
            if up[which]:
                least[index] = turn[which] - SWING
            else:
                most[index] = turn[which] + SWING
    return out


@dataclass
class Calm:
    """What the flashing lanes of one picture read, all of them held to three flashes a second together."""

    control: Control
    """The track with the hits that are kept."""
    maps: list[dict[str, Any]]
    """The mappings as they are read, in the order they were given."""
    bounds: list[Bounds]
    """The least and the most each of them may be at each of the seconds asked for."""


def together(given: Sequence[Mapping[str, Any]], control: Control, times: np.ndarray, frame: float = 0.0, inverts: bool = False) -> Calm:
    """Calms every mapping that flashes a picture at once.

    The track's hits and cues are on the picture's frames already where
    `frame` says how long one is. `inverts` is whether one of the lanes
    inverts the picture.
    """
    maps = [{name: value for name, value in made.items() if value is not None} for made in given]
    swings, kinds = Swings(), [read_by(made, control) for made in maps]
    ways = [lighter(made) for made in maps]
    first = {kind: at for at, kind in reversed(list(enumerate(kinds))) if kind}
    quiet = control
    found: dict[str, Sequence[Event]] = {}
    for kind in sorted(first, key=first.__getitem__):
        if kind.startswith("hit:"):
            found[kind] = [(at, 1.0) for at, name in control.cues if f"hit:{name}" == kind]
        else:
            stem, _, name = kind.rpartition(".")
            found[kind] = control.part(stem or None).events[name]
    for kind, rows in hits(found, {kind: ways[at] for kind, at in first.items()}, swings).items():
        if kind.startswith("hit:"):
            others = [cue for cue in quiet.cues if f"hit:{cue[1]}" != kind]
            quiet = replace(quiet, cues=sorted([*others, *((at, kind.removeprefix("hit:")) for at, _ in rows)]))
            continue
        stem, _, name = kind.rpartition(".")
        part = quiet.part(stem or None)
        part = replace(part, events={**part.events, name: rows})
        quiet = replace(quiet, stems={**quiet.stems, stem: part}) if stem else replace(quiet, mix=part)
    flowing = [which for which, kind in enumerate(kinds) if not kind]
    bounds = [OPEN] * len(maps)
    if flowing:
        step = frame or 1 / control.rate
        start = float(times[0]) if frame else 0.0
        before = math.floor(start / step + mapping.HAIR)
        last = max(control.seconds, float(np.max(times)))
        seconds = start + np.arange(-before, math.floor((last - start) / step + mapping.HAIR) + 1) * step
        for which in flowing:
            maps[which] = slowed(maps[which], control)
        rows = [mapping.value({**maps[which], "to": (0, 1), "blend": "set"}, quiet, seconds, frame=frame) for which in flowing]
        place = np.clip(np.floor((np.asarray(times) - start) / step + mapping.HAIR).astype(int) + before, 0, len(seconds) - 1)
        for which, (least, most) in zip(flowing, held(rows, [ways[which] for which in flowing], seconds, swings, inverts), strict=True):
            bounds[which] = (least[place], most[place])
    return Calm(quiet, maps, bounds)
