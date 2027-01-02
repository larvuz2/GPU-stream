# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Lanes: the named values a sound drives, each by one mapping or by several put on one another.

A lane is a name and its mappings. They are written as JSON, in a file or on
the command line:

    {"scale": {"from": "kick", "to": [1, 1.2]},
     "glow":  [{"from": "level", "to": [0.2, 1]}, {"from": "bar", "to": [1, 0.8], "blend": "multiply"}]}

One mapping alone is a lane called `value`. A ready-made look
(`presets.json`) is read by its name, and is the same with `drives` for the
lane's name. Several mappings of one lane are put on one another in order by
their `blend`, from `base` where the lane names one (`{"base": 1, "map":
[...]}`), and else from 1 where the first multiplies and 0 where it does not.
A lane marked `"flash": true` lights or darkens the whole picture; all such
lanes of a picture together are held to three flashes a second (`calm`).
"""

from __future__ import annotations

import json
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np

from moody_sound import calm, kit, mapping
from moody_sound.cli import Wrong
from moody_sound.control import Control, named

INVERTS = "invert"
"""The name of a lane that turns light to dark."""


@dataclass
class Lane:
    """One named value with what drives it."""

    name: str
    maps: list[dict[str, Any]] = field(default_factory=list)
    base: float | None = None
    flash: bool = False
    """Whether it lights or darkens the whole picture, and so is calmed."""

    def __post_init__(self) -> None:
        """Puts its name on one line, since scripts and tables are made with it, and refuses a mapping whose values are of the wrong kind."""
        self.name = named(self.name)
        try:
            for made in self.maps:
                mapping.misfits(made)
        except mapping.BadMapping as problem:
            raise Wrong(f"{self.name}: {problem}") from problem

    def values(self, control: Control, times: np.ndarray, frame: float = 0.0) -> np.ndarray:
        """This lane alone, as `values` gives it."""
        return values([self], control, times, frame)[self.name]

    @property
    def span(self) -> tuple[float, float]:
        """The lowest and the highest the lane can come out at."""
        low = high = self.base if self.base is not None else 1.0 if self.maps[0].get("blend") == "multiply" else 0.0
        for made in self.maps:
            ends = [float(end) for end in made.get("to") or (0, 1)]
            blend = made.get("blend", "set")
            if blend == "add":
                low, high = low + min(ends), high + max(ends)
            elif blend == "multiply":
                every = [side * end for side in (low, high) for end in ends]
                low, high = min(every), max(every)
            else:
                low, high = min(ends), max(ends)
        return low, high


def values(lanes: list[Lane], control: Control, times: np.ndarray, frame: float = 0.0) -> dict[str, np.ndarray]:
    """Every lane of one picture at each of these seconds, or at each frame where `frame` says how long one is.

    The lanes that flash are calmed together, so they are to be asked for
    together.
    """
    if frame:
        control = mapping.framed(control, float(times[0]), frame)
    out = {}
    try:
        calmed = calm.together([given for lane in lanes if lane.flash for given in lane.maps], control, times, frame, any(lane.flash and lane.name == INVERTS for lane in lanes))
        made = zip(calmed.maps, calmed.bounds, strict=True)
    except mapping.BadMapping as problem:
        raise Wrong(f"{', '.join(lane.name for lane in lanes if lane.flash)}: {problem}") from problem
    for lane in lanes:
        row: Any = lane.base if lane.base is not None else 1.0 if lane.maps[0].get("blend", "set") == "multiply" else 0.0
        for given in lane.maps:
            read, bounds = next(made) if lane.flash else (given, calm.OPEN)
            try:
                row = mapping.value(read, calmed.control if lane.flash else control, times, row, frame, *bounds)
            except mapping.BadMapping as problem:
                raise Wrong(f"{lane.name}: {problem}") from problem
        out[lane.name] = np.asarray(row, dtype=np.float64)
    return out


def parsed(data: Any) -> list[Lane]:
    """The lanes some JSON writes, in its order."""
    if not isinstance(data, dict):
        raise Wrong('mappings are an object, as {"scale": {"from": "kick", "to": [1, 1.2]}}')
    if "from" in data:
        return [Lane("value", [data])]
    if "lanes" in data:
        out: dict[str, Lane] = {}
        for row in data["lanes"]:
            lane = out.setdefault(str(row["drives"]), Lane(str(row["drives"])))
            lane.maps.append(row["map"])
            lane.flash |= row.get("flash") is True
        return list(out.values())
    lanes = []
    for name, given in data.items():
        if str(name).startswith("_") or name in ("format", "about", "title"):
            continue
        holder = given if isinstance(given, dict) and "map" in given else {"map": given}
        maps = holder["map"] if isinstance(holder["map"], list) else [holder["map"]]
        maps = [{"from": one} if isinstance(one, str) else one for one in maps]
        if not maps or not all(isinstance(one, dict) and "from" in one for one in maps):
            raise Wrong(f'{name}: a mapping is an object with a "from", such as {{"from": "kick", "to": [1, 1.2]}}')
        lanes.append(Lane(str(name), maps, holder.get("base"), holder.get("flash") is True))
    if not lanes:
        raise Wrong("there is no mapping in it")
    return lanes


def read(word: str) -> list[Lane]:
    """Lanes from a file, from JSON on the command line, or from a look by its name."""
    if word.lstrip().startswith("{"):
        text, where = word, "--map"
    elif Path(word).is_file():
        text, where = Path(word).read_text(encoding="utf-8"), word
    else:
        known = {look["name"]: look for look in kit.looks()}
        if word not in known:
            raise Wrong(f"no file and no look called {word}; the looks are {', '.join(known)}")
        return parsed(known[word])
    try:
        return parsed(json.loads(text))
    except json.JSONDecodeError as problem:
        raise Wrong(f"{where} is not JSON: {problem}") from problem


def notes(lanes: list[Lane], control: Control) -> list[str]:
    """What of these lanes has nothing to read in a track, a line each; refused where none has anything."""
    told, every = [], 0
    for lane in lanes:
        for made in lane.maps:
            every += 1
            if why := mapping.missing(control, made):
                told.append(f"{lane.name}: {why}")
    if told and len(told) == every:
        raise Wrong("nothing here can be driven by this track. " + "; ".join(dict.fromkeys(told)))
    return [f"NOTE: {line}, so that part rests" for line in told]
