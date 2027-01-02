# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The words of a recipe: an effect with its numbers, a path through time, the notes, and the clock they are read by.

An effect is written as it is said: `"low 0:300 4:6000"` is a low pass that
opens from 300 to 6000 Hz over four seconds, `"stretch 12 window=0.4"` a sound
made twelve times as long. A word with a colon is a point of a path, `second:value`,
and points that follow each other are one path; a word with an equals sign is
named; the rest stand in their order.

Notes are the rows `moody-sound play` takes, in seconds: `"D2,A2 4 ff; 2s D3 3 mp"`.
In a recipe that has a tempo they are bars and beats, and a part may be drawn
instead, a letter for each sixteenth: `"D2 | X..x ..x. | X... xxxx | *4"`, where
`X` is very loud, `x` loud, `o` soft, `-` holds the note, `.` is a rest, and the
last word says how often it comes again. A number before the notes is the bar
it starts at: `"5 D2 | X..x |"`.

**Clock.** Every second in a recipe is read by `Clock.at`, so that the same
recipe can be longer or shorter: a riser, a swell, or a bed moves as a whole,
a hit keeps everything up to the moment it lands and only its tail is drawn
out.
"""

from __future__ import annotations

import re
from dataclasses import dataclass, field
from typing import Any

import numpy as np

from moody_sound.libraries import notes as written

STRENGTHS = {"ppp": 16, "pp": 33, "p": 49, "mp": 64, "mf": 80, "f": 96, "ff": 112, "fff": 126}
STEPS = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}
NOTE = re.compile(r"([A-Ga-g])([#b]?)(-?\d)?")
POINT = re.compile(r"(-?\d+(?:\.\d+)?):(-?\d+(?:\.\d+)?)")
NAMES = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")


@dataclass(frozen=True)
class Clock:
    """How a recipe's own seconds become those of the sound that was asked for."""

    unit: float = 1.0
    """Seconds in one of the recipe's: 1, or a beat where the recipe counts beats."""
    ratio: float = 1.0
    """How many times as long it is."""
    land: float = 0.0
    """The recipe's second from which on time is drawn out; what is before keeps its length."""

    def at(self, second: float) -> float:
        """A moment of the recipe in the sound."""
        second *= self.unit
        land = self.land * self.unit
        return second if second <= land else land + (second - land) * self.ratio

    def span(self, start: float) -> Clock:
        """The clock of a clip that begins at a moment of the recipe, whose own seconds count from there."""
        ratio = 1.0 if start < self.land else self.ratio
        return Clock(self.unit, ratio)

    def length(self, start: float, seconds: float) -> float:
        """How long something that starts at a moment of the recipe lasts."""
        return self.at(start + seconds) - self.at(start)


@dataclass(frozen=True)
class Path:
    """A value that moves: straight between its points, held beyond them."""

    points: tuple[tuple[float, float], ...]

    def read(self, clock: Clock, times: np.ndarray) -> np.ndarray:
        """The value at each of some seconds of the sound."""
        return np.interp(times, [clock.at(at) for at, _ in self.points], [value for _, value in self.points])


Value = float | Path


@dataclass(frozen=True)
class Call:
    """One effect with what it was given."""

    name: str
    given: tuple[Value | str, ...] = ()
    named: dict[str, Value | str] = field(default_factory=dict)

    def number(self, place: int, name: str, otherwise: float) -> float:
        """A number by its place or its name.

        Raises:
            ValueError: It is a path or a word.
        """
        value = self.value(place, name, otherwise)
        if not isinstance(value, float):
            raise ValueError(f"{self.name}: {name} has to be a number")
        return value

    def value(self, place: int, name: str, otherwise: float) -> Value:
        """A number or a path by its place or its name."""
        value = self.named.get(name, self.given[place] if 0 <= place < len(self.given) else otherwise)
        if isinstance(value, str):
            raise ValueError(f'{self.name}: {name} has to be a number or a path, and not "{value}"')
        return float(value) if isinstance(value, int) else value

    def word(self, place: int, name: str, otherwise: str) -> str:
        """A word by its place or its name."""
        return str(self.named.get(name, self.given[place] if 0 <= place < len(self.given) else otherwise))


def _one(word: str) -> Value | str:
    if POINT.fullmatch(word):
        return path(word)
    try:
        return float(word)
    except ValueError:
        return word


def call(text: str) -> Call:
    """An effect from its words.

    Raises:
        ValueError: There are none.
    """
    words = text.split()
    if not words:
        raise ValueError("an effect needs a name")
    given: list[Any] = []
    named: dict[str, Any] = {}
    last: str | None = None
    for word in words[1:]:
        name, equals, value = word.partition("=")
        if equals:
            named[name], last = _one(value), name
        elif POINT.fullmatch(word):
            point = path(word)
            before = named.get(last) if last else (given[-1] if given else None)
            if isinstance(before, Path) and before.points[-1][0] > point.points[0][0]:
                raise ValueError(f'"{text}" goes back in time; name its second path')
            if isinstance(before, Path):
                whole = Path(before.points + point.points)
                if last:
                    named[last] = whole
                else:
                    given[-1] = whole
            else:
                given.append(point)
                last = None
        else:
            given.append(_one(word))
            last = None
    return Call(words[0], tuple(given), named)


def path(text: str) -> Path:
    """A path from `second:value` words.

    Raises:
        ValueError: A word is no point, or they go back in time.
    """
    points = []
    for word in text.split():
        found = POINT.fullmatch(word)
        if not found:
            raise ValueError(f'"{word}" is no point of a path; write second:value')
        points.append((float(found[1]), float(found[2])))
    if [at for at, _ in points] != sorted(at for at, _ in points):
        raise ValueError(f'"{text}" goes back in time')
    return Path(tuple(points))


def key(name: str) -> int:
    """The MIDI number of a note, middle C being C4 and 60.

    Raises:
        ValueError: It is no note.
    """
    found = NOTE.fullmatch(name.strip())
    if not found:
        raise ValueError(f'"{name}" is no note; write D2, F#3, or Bb1')
    return 12 * (int(found[3] or 4) + 1) + STEPS[found[1].upper()] + {"#": 1, "b": -1, "": 0}[found[2]]


def steps(frm: str, to: str) -> int:
    """The half steps from one key to another by the nearest way, from -5 to 6."""
    return (key(f"{to}4") - key(f"{frm}4") + 5) % 12 - 5


@dataclass(frozen=True)
class Played:
    """One key of a part, in the recipe's seconds."""

    at: float
    key: int
    seconds: float
    velocity: int


DRAWN = {"X": 118, "x": 94, "o": 58}


def _drawn(text: str, half_steps: int, beats: int) -> list[Played]:
    """A part that is drawn, a letter for each sixteenth."""
    names, *bars = (word.strip() for word in text.split("|"))
    first, _, names = names.rpartition(" ")
    start = (int(first) - 1) * beats if first else 0
    times = int(bars.pop()[1:]) if bars and bars[-1].startswith("*") else 1
    line = "".join("".join(bars).split()) * times
    if not names or not line or set(line) - set("Xxo-."):
        raise ValueError(f'"{text.strip()}" is no drawn part: notes, then | X..x ..o- |, and *4 to have it four times')
    found = []
    for place, letter in enumerate(line):
        if letter in DRAWN:
            held = len(line[place + 1 :]) - len(line[place + 1 :].lstrip("-")) + 1
            found += [Played(start + place / 4, key(name) + half_steps, held / 4 * 0.96, DRAWN[letter]) for name in names.split(",")]
    return found


def notes(text: str, half_steps: int = 0, beats: int = 0) -> list[Played]:
    """The notes of a part; in bars and beats where `beats` says how many a bar has.

    Raises:
        ValueError: A note or its strength cannot be read.
    """
    found = []
    drawn = [part for part in text.split(";") if "|" in part]
    for part in drawn:
        found += _drawn(part, half_steps, beats or 4)
    text = ";".join(part for part in text.split(";") if "|" not in part)
    if not text.strip():
        return found
    tempo, meter = 60.0, f"{beats or 4}/4"
    for place, names, length, *strength in written.rows(text, tempo, meter):
        place = str(place)
        at = float(place[:-1]) if place.endswith("s") else written._beats(place, (beats or 4, 4), tempo)
        count, _, unit = str(length).partition(" ")
        top, _, under = count.partition("/")
        seconds = float(top) / float(under or 1) * ((beats or 4) if unit else 1)
        loud = strength[0] if strength else "mf"
        velocity = STRENGTHS[loud] if loud in STRENGTHS else int(loud)
        found += [Played(at, key(name) + half_steps, seconds, velocity) for name in str(names).split(",")]
    return found
