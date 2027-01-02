# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""A parameter that moves: from points, or from what a mapping reads in a control track.

`play`, `plugin`, `stretch`, and `grain` all take `--automate NAME=PATH`, and
a path is said the same way in each:

    cutoff="0:200 3:4000 8:400"           second and value, straight between them
    cutoff="0:@0.2 3:@0.9"                places on the parameter's range, from 0 to 1
    cutoff='{"from": "level", "to": [200, 4000], "attack": 0.1}'      with --control TRACK

The last is a mapping as `moody-sound map` writes its control tracks for: what
is measured in a picture or a sound (`from`), and the values it comes to
(`to`), in the parameter's units, or from 0 to 1 with `"raw": true`.
"""

from __future__ import annotations

import json
import re
from collections.abc import Mapping, Sequence
from dataclasses import dataclass
from typing import Any

import numpy as np

from moody_sound import control as tracks
from moody_sound import mapping
from moody_sound.cli import Wrong

READ = 200
"""How many times a second a mapping is read."""
POINT = re.compile(r"\s*(\d+(?:\.\d+)?)\s*s?\s*:\s*(@?)(-?\d+(?:\.\d+)?)\s*(khz|hz|ms|s|db|%)?\s*", re.IGNORECASE)
UNITS = {"khz": 1000.0, "ms": 0.001}


@dataclass(frozen=True)
class Move:
    """A parameter's path: `values` at `times`, straight between them and held past the ends."""

    parameter: str
    times: Sequence[float]
    values: Sequence[float]
    raw: bool = False
    """Whether the values are places on the parameter's range, from 0 to 1, and not in its units."""

    def at(self, times: np.ndarray) -> np.ndarray:
        """The value at each of some seconds."""
        return np.interp(times, self.times, self.values)


Value = float | Move
"""A number that stays, or one that moves."""


def at(value: Value, times: np.ndarray) -> np.ndarray:
    """A value at each of some seconds, whether it moves or not."""
    return value.at(times) if isinstance(value, Move) else np.full(len(times), float(value))


def move(parameter: str, said: Any, control: tracks.Control | None = None, seconds: float = 0.0) -> Move:
    """A parameter's path from what the command line or a file says of it.

    Args:
        parameter: What moves.
        said: Points as text or as pairs of second and value, or a mapping.
        control: The control track a mapping reads, where it names none itself.
        seconds: How long the path goes on.

    Raises:
        Wrong: It is no path, or a mapping has no control track to read.
    """
    if isinstance(said, str) and said.lstrip().startswith(("{", "[")):
        try:
            said = json.loads(said)
        except json.JSONDecodeError as problem:
            raise Wrong(f"the path of {parameter} is not JSON: {problem}") from problem
    if isinstance(said, Mapping):
        return _mapped(parameter, dict(said), control, seconds)
    if isinstance(said, str):
        found = [POINT.fullmatch(part) for part in re.split(r"[\s,]+(?=\d+(?:\.\d+)?\s*s?\s*:)", said.strip())]
        points = [(float(point[1]), float(point[3]) * UNITS.get((point[4] or "").lower(), 1.0), bool(point[2])) for point in found if point]
        if len(points) < len(found):
            raise Wrong(f'"{said}" is no path for {parameter}; write points as "0:200 3:4000" (second and value), or a mapping as JSON')
        if len({raw for _, _, raw in points}) > 1:
            raise Wrong(f"the points of {parameter} have to be all in its units or all as @0.5")
    else:
        try:
            points = [(float(second), float(value), False) for second, value in said]
        except (TypeError, ValueError) as problem:
            raise Wrong(f"the path of {parameter} has to be pairs of second and value") from problem
    points.sort(key=lambda point: point[0])
    return Move(parameter, [second for second, _, _ in points], [value for _, value, _ in points], bool(points and points[0][2]))


def _mapped(parameter: str, said: dict[str, Any], control: tracks.Control | None, seconds: float) -> Move:
    """A path read from a control track through a mapping."""
    raw, named = bool(said.pop("raw", False)), said.pop("control", None)
    try:
        if named:
            control = tracks.read(named)
        if control is None:
            if said.get("from") not in ("time", "lfo"):
                raise Wrong(f'{parameter} follows "{said.get("from")}", which needs a control track: --control FILE, as `moody-sound map` writes one')
            control = tracks.Control("", seconds, tracks.RATE, tracks.Part())
        if why := mapping.missing(control, said):
            raise Wrong(f"{parameter}: {why}")
        times = np.arange(0, max(seconds, control.seconds) + 1 / READ, 1 / READ)
        values = np.asarray(mapping.value(said, control, times), dtype=np.float64)
    except (mapping.BadMapping, tracks.NotControl, OSError) as problem:
        raise Wrong(f"{parameter}: {problem}") from problem
    return Move(parameter, times.tolist(), values.tolist(), raw)


def asked(given: Sequence[str], control: str | None, seconds: float) -> list[Move]:
    """The moves `--automate NAME=PATH` names, a path of `@FILE` read from that file.

    Raises:
        Wrong: One has no name or no path, or a file cannot be read.
    """
    try:
        track = tracks.read(control) if control else None
    except (tracks.NotControl, OSError) as problem:
        raise Wrong(f"{control}: {problem}") from problem
    found = []
    for one in given:
        name, _, path = one.partition("=")
        if not name or not path:
            raise Wrong(f'--automate takes NAME=PATH, as cutoff="0:200 3:4000", and not "{one}"')
        if path.endswith(".json") and path.startswith("@"):
            try:
                with open(path[1:], encoding="utf-8") as file:
                    path = file.read()
            except OSError as problem:
                raise Wrong(f"{path[1:]}: {problem.strerror}") from problem
        found.append(move(name.strip(), path.strip(), track, seconds))
    return found
