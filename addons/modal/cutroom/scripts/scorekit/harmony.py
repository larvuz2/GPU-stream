# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Notes that rub: a semitone or a minor ninth held between two parts, found for a writer that cannot hear it.

Only what is held counts. Two such notes in passing are how a melody moves,
and one left ringing under a pedal is heard fading, but a second of both is
heard as a wrong note unless it was meant. Down where a semitone is a murmur
and not a clash (`LOWEST`), nothing is said, and a major seventh never is.
Whether one was meant is not for this to know, so it is a remark and never an
error.
"""

from __future__ import annotations

import json
import re
from collections.abc import Callable, Iterable
from dataclasses import dataclass

import numpy as np

from .library import NOTES, note_name
from .notation import Score, Track
from .performance import Note

LONGEST_PASSING = 0.95
"""Seconds two notes may rub before it is worth a word."""
LOWEST = 50
"""The key both notes have to be above, D3."""
TOGETHER = 0.25
"""Seconds between two rubs that are still one moment."""
MOST = 8
"""How many moments are named, the others being counted."""


@dataclass(frozen=True)
class Rub:
    """Two notes that rub, the lower one first, and how much it is likely to be heard."""

    start: float
    lasts: float
    low: tuple[str, int]
    """The lower note's part and its key."""
    high: tuple[str, int]
    weight: float


def spelling(score: Score) -> Callable[[int], str]:
    """How to write a key's name: with a flat where the score writes that note, or most of its black notes, with one."""
    written = json.dumps([score.source.get("patterns"), [track.get("notes") for track in score.source.get("tracks", ())]])
    signs = {"b": [0] * 12, "#": [0] * 12}
    for letter, sign in re.findall(r"([A-G])([b#])-?\d", written):
        signs[sign][(NOTES.index(letter) + (1 if sign == "#" else -1)) % 12] += 1
    mostly = sum(signs["b"]) > sum(signs["#"])

    def spelled(key: int) -> str:
        flat, sharp = signs["b"][key % 12], signs["#"][key % 12]
        name = note_name(key)
        if "#" not in name or not (flat > sharp or flat == sharp and mostly):
            return name
        return f"{NOTES[(key + 1) % 12]}b{key // 12 - 1}"

    return spelled


def rubs(tracks: Iterable[Track]) -> list[Rub]:
    """Every two notes of pitched parts that rub while both are held."""
    notes: list[tuple[Note, Track]] = []
    for track in tracks:
        if track.instrument and track.instrument.pitched:
            notes += [(note, track) for note in track.notes if note.key > LOWEST and note.length >= LONGEST_PASSING]
    notes.sort(key=lambda played: played[0].start)
    found, held = [], []
    for note, track in notes:
        held = [other for other in held if other[0].start + other[0].length - note.start >= LONGEST_PASSING]
        for other, playing in held:
            if abs(note.key - other.key) not in (1, 13):
                continue
            lasts = min(note.start + note.length, other.start + other.length) - note.start
            if lasts >= LONGEST_PASSING:
                low, high = sorted(((note.key, track.name), (other.key, playing.name)))
                softer = min(_level(note, track), _level(other, playing))
                found.append(Rub(note.start, lasts, low[::-1], high[::-1], lasts * 10 ** (softer / 20)))
        held.append((note, track))
    return found


def _level(note: Note, track: Track) -> float:
    """About how loud a note is, in decibels, beside the loudest its instrument plays at 0 dB."""
    return track.level + track.instrument.dynamics * float(np.log10(note.velocity / 127))


def remarks(score: Score, tracks: Iterable[Track], start: float = 0.0, end: float = float("inf")) -> list[str]:
    """What to say of the rubs that begin in a stretch of a score: a line a moment, the longest and loudest first."""
    moments: list[list[Rub]] = []
    for rub in sorted(rubs(tracks), key=lambda rub: rub.start):
        if start <= rub.start < end:
            if moments and rub.start - moments[-1][0].start <= TOGETHER:
                moments[-1].append(rub)
            else:
                moments.append([rub])
    if not moments:
        return []
    spelled, line = spelling(score), score.timeline
    moments.sort(key=lambda moment: -max(rub.weight for rub in moment))
    out = [f"held notes rub, a semitone or a minor ninth apart, at {len(moments)} place{'s' * (len(moments) > 1)}:"]
    for moment in moments[:MOST]:
        pairs: dict[tuple[int, int], tuple[list[str], list[str]]] = {}
        for rub in moment:
            for parts, (name, _) in zip(pairs.setdefault((rub.low[1], rub.high[1]), ([], [])), (rub.low, rub.high)):
                if name not in parts:
                    parts.append(name)
        said = "; ".join(
            f"{spelled(low)} in {', '.join(lows)} against {spelled(high)} in {', '.join(highs)}" for (low, high), (lows, highs) in pairs.items()
        )
        at = min(rub.start for rub in moment)
        # A performed note comes a little before or after its beat, and is still that beat's
        bar, beat = line.place(round(line.quarters(at) * 4) / 4)
        out.append(f"  {bar}.{beat:.4g} ({int(at // 60)}:{at % 60:04.1f}), {max(rub.lasts for rub in moment):.1f} s: {said}")
    if len(moments) > MOST:
        out.append(f"  and {len(moments) - MOST} more")
    return [*out, "  A passing note of the melody, or a color you meant, can stay; move the others."]
