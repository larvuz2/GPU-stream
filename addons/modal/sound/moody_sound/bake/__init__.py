# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Lanes written out frame by frame for the program that draws them.

Each module here is a target of `moody-sound bake`, by its name: `ABOUT` is
its line in the list, `ENDING` the ending its file has, and `write(baked,
out)` writes it and answers with the files it wrote and how each is used.

Frame `n` is at `start + n / fps`, worked out from the beginning every time,
so nothing drifts however long a piece is. A hit, a cue, and a beat are on
the frame nearest to them, at their full strength there (`mapping.framed`).
"""

from __future__ import annotations

import importlib
import pkgutil
import re
from dataclasses import dataclass, field
from pathlib import Path
from types import ModuleType

import numpy as np

from moody_sound import lanes
from moody_sound.cli import Wrong
from moody_sound.control import Control, Event, named
from moody_sound.lanes import Lane
from moody_sound.mapping import beat_number, beside

Written = list[tuple[Path, str]]
"""The files a target wrote, each with what to do with it."""


@dataclass
class Baked:
    """What a target writes: every lane's value at every frame, with the track they came from."""

    control: Control
    lanes: list[Lane]
    fps: float
    start: float = 0.0
    end: float = 0.0
    places: dict[str, str] = field(default_factory=dict)
    """Where a lane goes in the target's own words (`--bind`), by the lane's name."""
    into: Path | None = None
    """A file of the target's own to put the lanes into (`--into`)."""
    cut: str = ""
    """What a picture is cut on (`--cut`)."""
    size: tuple[int, int] | None = None
    """The picture's width and height where the target needs them (`--size`)."""
    values: dict[str, np.ndarray] = field(init=False)

    def __post_init__(self) -> None:
        self.values = lanes.values(self.lanes, self.control, self.times, 1 / self.fps)

    @property
    def frames(self) -> int:
        """How many frames there are."""
        return max(1, round((self.end - self.start) * self.fps))

    @property
    def times(self) -> np.ndarray:
        """The second of each frame in the piece."""
        return self.start + np.arange(self.frames) / self.fps

    def place(self, name: str) -> str:
        """Where a lane goes: as bound, else its own name."""
        return self.places.get(name, name)

    def inside(self, hits: list[Event]) -> list[Event]:
        """The hits of a list that fall in the stretch, counted from its start."""
        return [(at - self.start, strength) for at, strength in hits if self.start <= at < self.end]

    @property
    def cues(self) -> list[tuple[float, str]]:
        """The cues in the stretch, counted from its start."""
        return [(at - self.start, name) for at, name in self.control.cues if self.start <= at < self.end]


def targets() -> dict[str, ModuleType]:
    """Every target by its name."""
    names = sorted(made.name for made in pkgutil.iter_modules(__path__))
    return {name: importlib.import_module(f"{__name__}.{name}") for name in names}


def short(row: np.ndarray, digits: int = 6) -> list[float]:
    """A row as numbers of so many significant digits, whole ones without a point."""
    return [int(value) if value.is_integer() else value for value in (float(f"{value:.{digits}g}") for value in row.tolist())]


def thinned(row: np.ndarray, share: float = 0.0005) -> list[int]:
    """The frames worth a key: those a straight line between their neighbors would miss by over `share` of the lane's span."""
    slack = float(np.ptp(row)) * share
    last = len(row) - 1
    keep, waiting = {0, last}, [(0, last)]
    while waiting:
        low, high = waiting.pop()
        if high - low < 2:
            continue
        at = np.arange(low, high + 1)
        off = np.abs(row[low : high + 1] - np.interp(at, (low, high), (row[low], row[high])))
        most = int(off.argmax())
        if off[most] > slack:
            keep.add(low + most)
            waiting += [(low, low + most), (low + most, high)]
    return sorted(keep)


def said(text: str) -> str:
    """A title or a file's name inside a comment or a docstring of a script, which it can neither end nor continue."""
    return named(text).replace("\\", "/").replace('"', "'")


def word(name: str) -> str:
    """A lane's name as an identifier."""
    made = re.sub(r"\W+", "_", name, flags=re.ASCII).strip("_") or "value"
    return f"_{made}" if made[0].isdigit() else made


def words(names: list[str]) -> dict[str, str]:
    """Each lane's name as an identifier no other has."""
    out: dict[str, str] = {}
    for name in names:
        made = word(name)
        while made in out.values():
            made += "_"
        out[name] = made
    return out


def moments(baked: Baked, what: str) -> list[float]:
    """The seconds something happens, from the stretch's start: `beat`, `bar:2`, `cue`, `kick`, or `drums.onset:0.5` for those that strong."""
    kind, _, number = what.partition(":")
    control = baked.control
    try:
        amount = float(number) if number else None
    except ValueError as problem:
        raise Wrong(f"{what!r} ends in {number!r}, which is no number") from problem
    if kind == "cue":
        return [at - baked.start for at, _ in beside(control, 0.5 / baked.fps) if baked.start <= at < baked.end]
    if kind in ("beat", "bar"):
        if control.tempo is None:
            raise Wrong(f"this track has no tempo, so there is no {kind} to cut on; cut on onset:0.6 or on cue")
        every = round(amount or 1) * (control.tempo.meter if kind == "bar" else 1)
        beats = np.array(control.beats)
        number_of = np.rint(beat_number(control, beats)).astype(int)
        return [float(at) - baked.start for at in beats[number_of % max(1, every) == 0] if baked.start <= at < baked.end]
    stem, _, event = kind.rpartition(".")
    try:
        hits = control.part(stem or None).events[event]
    except KeyError as problem:
        raise Wrong(f"{what!r} is nothing this track can be cut on; try bar, beat:4, cue, kick, or onset:0.6") from problem
    return [at for at, strength in baked.inside(hits) if strength >= (amount or 0)]
