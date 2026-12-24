# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The instruments a score can name: the recorded ones the image carries, and the parts made in code.

The recorded ones are the folder `convert` wrote, `/opt/cutroom/instruments`
or the one `SCOREKIT_INSTRUMENTS` names. Its index is read once; an
instrument's own zones when a score first plays it, and a recording when a
note first needs it.

**Names.** A name is matched after folding case, hyphens, and spaces:
an instrument's own name, then the other names it goes by, so "Rhodes" is the
electric piano and "violin" the solo violin. The sound font's instruments come
after all the others: one whose name is taken goes by `gm NAME`, as every one
of them may, and `gm 53` names a General MIDI program by its number, counted
from 1 as MIDI's own tables do.
"""

from __future__ import annotations

import difflib
import json
import os
import re
from collections.abc import Iterator
from dataclasses import dataclass, field, replace
from functools import cached_property, lru_cache
from pathlib import Path
from typing import Any

import numpy as np
from pedalboard.io import AudioFile

from .synths import SYNTHS, Synth

IMAGE_FOLDER = Path("/opt/cutroom/instruments")
NOTES = ("C", "C#", "D", "D#", "E", "F", "F#", "G", "G#", "A", "A#", "B")


def folder() -> Path:
    """Where the recorded instruments are."""
    return Path(os.environ.get("SCOREKIT_INSTRUMENTS", IMAGE_FOLDER))


def note_name(key: int) -> str:
    """A MIDI key as a note's name, middle C being C4."""
    return f"{NOTES[key % 12]}{key // 12 - 1}"


def plain(name: str) -> str:
    """A name as names are compared."""
    return " ".join(re.sub(r"[\s_-]+", " ", name.lower()).split())


@dataclass(frozen=True)
class Source:
    """Whose recordings an instrument is made of, and the terms they are given on."""

    title: str
    author: str
    license: str
    page: str
    credit: str = ""
    """The words its author asks to be credited with."""
    required: bool = False
    """Whether music made with it has to carry them."""
    music: str = ""
    """What the author says of finished music beside the license."""


@dataclass(frozen=True)
class Recorded:
    """An instrument made of recordings.

    `zones` are its recordings, each with the key it sounds as; `keys` which of
    them a key plays, as rows of the lowest and highest velocity, the zone, and
    its gain in decibels.
    """

    name: str
    root: Path
    file: str
    about: str
    family: str
    source: Source
    low: int
    high: int
    held: bool
    dynamics: float
    release: float
    aliases: tuple[str, ...] = ()
    undamped: int = 128
    layers: int = 1
    balance: float = 0.0
    program: int | None = None
    """Its General MIDI program, counted from 0, where it is the sound font's."""
    hits: dict[str, int] = field(default_factory=dict)
    """The names of a kit's sounds, and the key each is on; empty for an instrument of notes."""
    rolls: tuple[int, ...] = ()
    """The keys whose sound the note's length ends, where the others ring on."""
    swells: tuple[int, ...] = ()
    """The keys whose loudest moment is placed at the note's end."""

    @cached_property
    def _parts(self) -> dict[str, Any]:
        return json.loads((self.root / self.file).read_text(encoding="utf-8"))

    @property
    def pitched(self) -> bool:
        """Whether its notes are heard as notes; a kit's are not."""
        return not self.hits

    @property
    def zones(self) -> list[dict[str, Any]]:
        return self._parts["zones"]

    @property
    def felt(self) -> dict[str, Any] | None:
        """How its notes are muffled and its keys and pedal heard, where it is a felt piano."""
        return self._parts.get("felt")

    def rows(self, key: int, velocity: int) -> list[tuple[int, int, int, float]]:
        """What a note plays: every row of its key that answers to its velocity."""
        return [tuple(row) for row in self._parts["keys"].get(str(key), ()) if row[0] <= velocity <= row[1]]

    def recording(self, file: str) -> tuple[np.ndarray, int]:
        """A recording's sound and its rate."""
        return _recording(self.root / file)


@lru_cache(maxsize=64)
def _recording(path: Path) -> tuple[np.ndarray, int]:
    with AudioFile(str(path)) as file:
        sound = file.read(file.frames)
        rate = int(file.samplerate)
    sound.setflags(write=False)
    return sound, rate


class Library:
    """Every instrument a score can name."""

    def __init__(self, root: Path | None = None) -> None:
        self.root = root or folder()
        self.recorded: dict[str, Recorded] = {}
        index = self.root / "index.json"
        if index.is_file():
            held = json.loads(index.read_text(encoding="utf-8"))
            sources = {name: Source(**source) for name, source in held["sources"].items()}
            for name, made in held["instruments"].items():
                lists = {part: tuple(made.get(part, ())) for part in ("aliases", "rolls", "swells")}
                self.recorded[name] = Recorded(name=name, root=self.root, **{**made, **lists, "source": sources[made["source"]]})
        self._names: dict[str, Recorded | Synth] = {}
        fonts = {name: made for name, made in self.recorded.items() if made.program is not None}
        first = [made for name, made in self.recorded.items() if name not in fonts] + list(SYNTHS.values())
        for made in first:
            self._names.setdefault(plain(made.name), made)
        for made in first:
            for alias in made.aliases:
                self._names.setdefault(plain(alias), made)
        for name, made in fonts.items():
            short = name.removeprefix("gm ")
            if plain(short) not in self._names:
                made = self.recorded[name] = replace(made, name=short)
            for known in (short, name, *made.aliases, *(() if made.hits else (f"gm {made.program + 1}",))):
                self._names.setdefault(plain(known), made)

    def __iter__(self) -> Iterator[Recorded | Synth]:
        yield from self.recorded.values()
        yield from SYNTHS.values()

    def find(self, name: str) -> Recorded | Synth | None:
        """The instrument of a name, or nothing."""
        return self._names.get(plain(name.replace(":", " ")))

    def like(self, name: str) -> list[str]:
        """Up to three names close to one that is not here."""
        wanted = plain(name)
        near = difflib.get_close_matches(wanted, self._names, 4, 0.6)
        near += [known for known in self._names if set(wanted.split()) & set(known.split()) and not known.startswith("gm ")]
        found: list[str] = []
        for known in near:
            if self._names[known].name not in found:
                found.append(self._names[known].name)
        return found[:3]
