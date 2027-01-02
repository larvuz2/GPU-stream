# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Whose recordings and patches a sound is made of, and what they ask.

`credits.toml` names the sources and which of them each instrument is from; a
recording's own is read from the list the instruments are made by
(`instruments/samples.txt`). A layer that nobody is named for is an error, so
no sound is listed without its licenses.
"""

from __future__ import annotations

import tomllib
from collections.abc import Iterable
from dataclasses import dataclass
from functools import lru_cache
from pathlib import Path
from typing import Any

from moody_sound.cinema import book
from moody_sound.libraries import credits as kept

HERE = Path(__file__).resolve().parent
SAMPLES = HERE.parents[1] / "instruments" / "samples.txt"


@dataclass(frozen=True)
class Source:
    """One source of recordings or patches."""

    id: str
    title: str
    license: str
    page: str = ""
    author: str = ""
    credit: str = ""
    """What a published piece has to say; empty where it has to say nothing."""
    notice: str = ""
    """What goes along where the sound itself is handed on, and not for a piece it is in."""


@lru_cache(maxsize=1)
def _table() -> dict[str, Any]:
    return tomllib.loads((HERE / "credits.toml").read_text(encoding="utf-8"))


@lru_cache(maxsize=1)
def sources() -> dict[str, Source]:
    """Every source by its name."""
    return {name: Source(name, **said) for name, said in _table()["sources"].items()}


@lru_cache(maxsize=1)
def _samples() -> dict[str, str]:
    """Each recording's source: a file of a library, or another recording of the list."""
    rows = (line.split("|") for line in SAMPLES.read_text(encoding="utf-8").splitlines() if line and not line.startswith("#"))
    return {row[0].strip(): row[2].strip() for row in rows}


def of_sample(name: str) -> str:
    """The source of one recording.

    Raises:
        KeyError: It is not on the list, or from no source that is known.
    """
    while name in _samples():
        name = _samples()[name]
    library, _, rest = name.partition("/")
    if library == "recorded":
        return "msbasic" if rest.startswith("gm") else _table()["played"][rest.split("/")[0].replace("-", " ")][0]
    return sources()[library].id


def of_layer(layer: book.Layer) -> tuple[str, ...]:
    """The sources of one layer."""
    if layer.source == "sample":
        names = [layer.what] if isinstance(layer.what, str) else list(layer.what)
        return tuple(dict.fromkeys(of_sample(name) for name in names))
    if layer.source == "play":
        return ("msbasic",) if layer.what.startswith("gm ") else tuple(_table()["played"][layer.what])
    return ("own",)


def of(sound: book.Sound) -> list[Source]:
    """The sources of a sound, each once."""
    return [sources()[name] for name in dict.fromkeys(name for layer in sound.layers for name in of_layer(layer))]


def needed(sounds: Iterable[book.Sound]) -> list[str]:
    """What a finished piece with these sounds in it has to say, each line once."""
    return list(dict.fromkeys(source.credit for sound in sounds for source in of(sound) if source.credit))


def entries(sounds: Iterable[book.Sound]) -> list[dict[str, str]]:
    """The sources of `needed` as `libraries.credits` keeps them beside a sound, so that a score the sound is laid into knows them."""
    asking = dict.fromkeys(source for sound in sounds for source in of(sound) if source.credit)
    return [
        {"title": one.title, "author": one.author, "license": one.license, "license_url": kept.DEEDS[one.license], "page": one.page, "line": one.credit}
        for one in asking
    ]  # fmt: skip
