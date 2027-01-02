# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Holds a picture that flashes with the sound to three flashes a second, as the web kit does (`moody/web/src/soundmap/calm.ts`).

More than three flashes in any second over a large part of the screen can set
off a seizure (WCAG 2.2, success criterion 2.3.1). So what lights, darkens,
or inverts the whole picture reads thinned hits, a pulse whose cycle doubles
until it lasts a third of a second, and a channel that takes at least 0.1 s
to rise and 0.35 s to fall. This limits how often the picture flashes; it is
no measurement of the finished film. The web kit, which also hears a sound
as it comes, thins going forward; here the whole track is known, so a weak hit
never takes the place of a strong one.
"""

from __future__ import annotations

from bisect import bisect
from collections.abc import Mapping, Sequence
from dataclasses import replace
from typing import Any

from moody_sound.control import Control, Event

MOST = 3
"""The most flashes a second may hold."""
ATTACK, RELEASE = 0.1, 0.35
"""The quickest a calmed channel rises and falls."""


def hits(given: Sequence[Event]) -> list[Event]:
    """Hits thinned so that no second holds more than three, the strongest kept first and of equals the earliest; on a film's frames a whole second may be short by a rounding, and is one."""
    kept: list[Event] = []
    for hit in sorted(given, key=lambda hit: (-hit[1], hit[0])):
        place = bisect(kept, hit)
        near = [*kept[max(0, place - MOST) : place], hit, *kept[place : place + MOST]]
        if all(last[0] - first[0] >= 1 - 1e-6 for first, last in zip(near, near[MOST:], strict=False)):
            kept.insert(place, hit)
    return kept


def track(control: Control) -> Control:
    """The same track with every kind of hit thinned, and the cues of each name, since what climbs to a cue falls at it."""

    def thinned(events: Mapping[str, Sequence[Event]]) -> dict[str, list[Event]]:
        return {kind: hits(rows) for kind, rows in events.items()}

    stems = {name: replace(part, events=thinned(part.events)) for name, part in control.stems.items()}
    named = {name: hits([(at, 1.0) for at, cue in control.cues if cue == name]) for _, name in control.cues}
    cues = sorted((at, name) for name, rows in named.items() for at, _ in rows)
    return replace(control, mix=replace(control.mix, events=thinned(control.mix.events)), stems=stems, cues=cues)


def lane(given: Mapping[str, Any], control: Control) -> dict[str, Any]:
    """A mapping slowed until it passes at most three times a second; one of a hit or a cue as it is, since its hits are thinned."""
    made = {field: value for field, value in given.items() if value is not None}
    if made["from"] in ("beat", "bar", "lfo"):
        beat = 60 / control.tempo.bpm if control.tempo else 1.0
        meter = control.tempo.meter if control.tempo else 4
        every = float(made.get("every", 4 if made["from"] == "lfo" else 1))
        while every * beat * (meter if made["from"] == "bar" else 1) < 1 / MOST:
            every *= 2
        return {**made, "every": every}
    stem, _, name = str(made["from"]).rpartition(".")
    part = control.mix if not stem else control.stems.get(stem)
    if part is None or name not in (*part.channels, "rms"):
        return made
    return {**made, "attack": max(ATTACK, float(made.get("attack", 0))), "release": max(RELEASE, float(made.get("release", 0)))}
