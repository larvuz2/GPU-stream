# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Notes in the words of `cutroom score`, as the MIDI a synth is played with.

On the command line a part is rows with semicolons between them:

    "1 D3,A3,F4 2 bars p; 3.1 E4 4; 12.5s C2 6 ff"

A row is a place, the notes, a length, and how hard. The place is a bar
(`3`), a bar and a beat (`3.2`, `3.2.5`, `3.2+1/3`), or a time (`12.5s`); a row
that starts with its notes follows the one before it. The length is beats
(`2`, `0.5`, `1/3`), bars (`2 bars`), or seconds (`30s`), 4 beats unless said,
and the strength 1 to 127 or `ppp` to `fff`. A part may also be a score's own JSON rows, a
track of a score file, or a MIDI file, and all of them are read by the score
player's own reader, so they mean here what they mean there.
"""

from __future__ import annotations

import json
import re
from collections.abc import Mapping
from dataclasses import dataclass, replace
from pathlib import Path
from typing import Any

from moody_sound import score
from moody_sound.cli import Wrong
from moody_sound.libraries.index import Entry

PLACE = re.compile(r"\d+(?:\.\d+)?s|\d+(?:\.\d+(?:\.\d+)?(?:\+\d+/\d+)?)?")
LENGTH = re.compile(r"\d+(?:\.\d+)?(?:/\d+|s)?")
MARKS = ("ppp", "pp", "p", "mp", "mf", "f", "ff", "fff")
ANY = Entry("any", "", "instrument", "")
"""Stands in for an instrument that plays every key."""


@dataclass(frozen=True)
class Played:
    """A part, performed."""

    events: list[tuple[bytes, float]]
    """Each MIDI message with its second."""
    seconds: float
    """When the last key is let go."""


class _Shelf:
    """The one instrument a part is read for, in the place of the score player's library."""

    def __init__(self, entry: Entry, hits: Mapping[str, int]) -> None:
        from scorekit.synths import SYNTHS

        low, high = (0, 127) if hits else (entry.low, entry.high)
        self.made = replace(next(iter(SYNTHS.values())), name=entry.name, low=low, high=high, hits=dict(hits) or None, pitched=True)
        self.recorded: dict[str, Any] = {}
        self.root = Path()

    def find(self, name: str) -> Any:
        """The instrument, whatever a score calls it."""
        return self.made

    def like(self, name: str) -> list[str]:
        """No other name is offered."""
        return []


def _beats(place: str, meter: tuple[int, int], tempo: float) -> float:
    """A place as beats from the start, in one meter and tempo."""
    if place.endswith("s"):
        return float(place[:-1]) * tempo * meter[1] / 240
    bar, _, beat = place.partition(".")
    whole, _, part = beat.partition("+")
    top, _, under = part.partition("/")
    return (int(bar) - 1) * meter[0] + (float(whole) - 1 if whole else 0) + (int(top) / int(under) if part else 0)


def rows(text: str, tempo: float = 90.0, meter: str = "4/4") -> list[list[Any]]:
    """The rows of a part written on the command line, as a score has them.

    Raises:
        Wrong: A row cannot be read.
    """
    if text.lstrip().startswith("["):
        try:
            return list(json.loads(text))
        except json.JSONDecodeError as problem:
            raise Wrong(f"the notes are not JSON: {problem}") from problem
    beats, _, unit = meter.partition("/")
    try:
        counted = (int(beats), int(unit))
    except ValueError as problem:
        raise Wrong(f'"{meter}" is no meter; write it as 4/4') from problem
    found: list[list[Any]] = []
    at = 0.0
    for part in filter(None, (piece.strip() for piece in re.split(r"[;\n]", text))):
        words = part.split()
        place = words.pop(0) if PLACE.fullmatch(words[0]) else f"{at * 240 / (tempo * counted[1]):.6f}s"
        if not words:
            raise Wrong(f'"{part}" has no notes; write a row as "3.2 D3,A3 4 mp": a place, the notes, beats, and how hard')
        strength = words.pop() if words[-1] in MARKS else None
        bars = len(words) > 1 and words[-1] in ("bar", "bars")
        if bars:
            words.pop()
        lengths = [word for word in words if LENGTH.fullmatch(word)]
        names = ",".join(words[: len(words) - len(lengths)])
        if not names or len(lengths) > 2 or words[len(words) - len(lengths) :] != lengths:
            raise Wrong(f'"{part}" cannot be read; write a row as "3.2 D3,A3 4 mp": a place, the notes, beats, and how hard')
        length = lengths[0] if lengths else "4"
        if len(lengths) == 2:
            strength = lengths[1]
        if length.endswith("s"):
            length = f"{_beats(length, counted, tempo):.6f}"
        top, _, under = length.partition("/")
        long = float(top) / int(under or 1) * (counted[0] if bars else 1)
        at = _beats(place, counted, tempo) + long
        found.append([place, names, f"{length} bars" if bars else length, *([strength] if strength in MARKS else [round(float(strength))] if strength else [])])
    if not found:
        raise Wrong('there are no notes; write them as "D3,A3,F4 2 bars p; 3.1 E4 4"')
    return found


def performed(data: dict[str, Any], entry: Entry = ANY, hits: Mapping[str, int] | None = None, folder: Path = Path()) -> Played:
    """A score of one or several tracks as MIDI for one instrument.

    Raises:
        Wrong: The score player's reader refuses it, with all it found.
    """
    if not score.scripts():
        raise Wrong("the score player's scripts are not on this machine, and notes are read by them; CUTROOM_SCRIPTS names their folder")
    from scorekit import notation

    try:
        read = notation._Reader(data, folder, _Shelf(entry, hits or {}), "play").score()
    except notation.Wrong as problem:
        raise Wrong("; ".join(problem.problems).replace("track 1 ", "")) from problem
    events = []
    for note in (note for track in read.tracks for note in track.notes):
        start = max(0.0, note.start)
        events.append((start, 1, bytes([0x90, note.key, note.velocity])))
        events.append((max(start + 0.01, note.start + note.length + note.rings), 0, bytes([0x80, note.key, 0])))
    if not events:
        raise Wrong("there are no notes in it")
    events.sort()
    return Played([(message, at) for at, _, message in events], events[-1][0])


def written(text: str, tempo: float = 90.0, meter: str = "4/4", entry: Entry = ANY, hits: Mapping[str, int] | None = None, seed: int = 1, feel: str = "tight") -> Played:
    """A part written on the command line."""
    track = {"name": "play", "instrument": entry.name, "notes": rows(text, tempo, meter), "feel": feel}
    return performed({"tempo": tempo, "meter": meter, "seed": seed, "tracks": [track]}, entry, hits)


def scored(path: Path, track: str | None = None, entry: Entry = ANY, hits: Mapping[str, int] | None = None) -> Played:
    """A track of a score file, by its name or its number; the only one needs neither."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError) as problem:
        raise Wrong(f"{path} cannot be read as a score: {problem}") from problem
    if isinstance(data, list):
        data = {"tracks": [{"name": "play", "notes": data}]}
    tracks = data.get("tracks") if isinstance(data, dict) else None
    if not isinstance(tracks, list) or not tracks:
        raise Wrong(f'{path} has no "tracks"')
    names = [str(made.get("name") or made.get("instrument") or number) for number, made in enumerate(tracks, 1)]
    wanted = [number for number, name in enumerate(names) if track is None or track.lower() == name.lower() or track == str(number + 1)]
    if len(wanted) != 1:
        raise Wrong(f"{path} has the tracks {', '.join(names)}; choose one with --track")
    chosen = {"feel": "human", "instrument": entry.name, **tracks[wanted[0]], "name": "play", "sends": {}}
    kept = {name: value for name, value in data.items() if name in ("tempo", "meter", "bars", "seconds", "seed", "patterns", "midi")}
    if "pads" in chosen:
        raise Wrong(f"the track {names[wanted[0]]} plays pads, which have no pitch for a synth")
    return performed({**kept, "tracks": [chosen]}, entry, hits, path.parent)


def from_midi(path: Path, track: str | None = None, entry: Entry = ANY, hits: Mapping[str, int] | None = None) -> Played:
    """A MIDI file's notes and its pedal, all of its parts or one, by its name or its number. Its controllers are left out."""
    if not path.is_file():
        raise Wrong(f"there is no file {path}")
    if track is None:
        return performed({"midi": path.name}, entry, hits, path.parent)
    part = {"name": "play", "instrument": entry.name, "midi": int(track) if track.isdigit() else track, "feel": "tight"}
    return performed({"midi": path.name, "tracks": [part]}, entry, hits, path.parent)
