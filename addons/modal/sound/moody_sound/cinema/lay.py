# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Sounds laid on the seconds of a film: one at its cut, or a whole list of them as one track.

What is laid is the second that belongs on the cut (`make.Made.lands`), not
the file's beginning, so a riser begins as long before the cut as it has to.
One that would begin before the film does is made shorter where it rises, and
else begins late. A loop is a bed: it starts at the second, goes round as
often as it takes, and ends where the next second of it is asked for or the
film is over.

Every sound has its family's loudness, so a bed before a hit and one behind it
are equally loud, and no place opens. A cue that hits may ask that it `opens`
the film by so many decibels (`opened`).

It may ask for `silence`: that many seconds of nothing before it.
What was there is faded out in a moment and stays away, tails and rises as
well; only a bed whose `until` is later comes back, with the hit. The hit's
own breath before its moment is cut too.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Iterator, Sequence
from dataclasses import dataclass, field, replace
from typing import Any

import numpy as np

from moody_sound.cinema import book, make, signal
from moody_sound.cinema.signal import RATE, dsp, mixing
from moody_sound.cli import Wrong

HUSHED, STRUCK = 0.04, 0.01
"""The seconds the film falls silent in where the silence begins, and those before the hit it is back in."""
OPENS = 18.0
"""The most decibels a film is turned down by before a hit that opens it: under that, what is before it is lost."""
IN, OUT = 0.03, 1.5
"""The seconds a bed fades in and out over, where nothing else is asked for."""


@dataclass(frozen=True)
class Cue:
    """One sound of a list: its id, the second its moment lands on, and how it is wanted."""

    id: str
    land: float
    gain: float = 0.0
    until: float | None = None
    """The second a bed ends at."""
    silence: float = 0.0
    """The seconds of nothing before it."""
    opens: float = 0.0
    """The decibels what follows it is louder by than what was before it, at least."""
    asked: make.Asked = field(default_factory=make.Asked)


def read(rows: Any, key: str = "") -> list[Cue]:
    """A list of cues as it is written: `{"id", "land", "gain", "until", "silence", "opens", "key", "seconds", "seed", "set", "tempo"}`.

    `key` is everybody's who has one and states none.

    Raises:
        Wrong: A row is not understood.
    """
    if not isinstance(rows, list) or not rows:
        raise Wrong('the cues are a list: [{"id": "riser-ascent", "land": 12.5}, {"id": "hit-colossus", "land": 12.5, "gain": -2}]')
    found = []
    for number, row in enumerate(rows, 1):
        known = {"id", "land", "gain", "until", "silence", "opens", "key", "seconds", "seed", "set", "tempo"}
        if not isinstance(row, dict) or "id" not in row or "land" not in row or set(row) - known:
            raise Wrong(f"cue {number}: it takes id and land, and {', '.join(sorted(known - {'id', 'land'}))}")
        sound = book.sound(str(row["id"]))
        try:
            asked = make.Asked(
                str(row.get("key", key if sound.root else "")), None if row.get("seconds") is None else float(row["seconds"]), int(row.get("seed", 0)),
                {name: float(value) for name, value in dict(row.get("set", {})).items()}, None if row.get("tempo") is None else float(row["tempo"]),
            )  # fmt: skip
            until = None if row.get("until") is None else float(row["until"])
            cue = Cue(sound.id, float(row["land"]), float(row.get("gain", 0)), until, float(row.get("silence", 0)), float(row.get("opens", 0)), asked)
        except (TypeError, ValueError, OverflowError, Wrong) as problem:
            raise Wrong(f"cue {number}, {sound.id}: {problem}") from problem
        if not all(math.isfinite(value) for value in (cue.land, cue.gain, cue.silence, until or 0.0)):
            raise Wrong(f"cue {number}, {sound.id}: land, gain, until, and silence are plain numbers")
        if (cue.silence or cue.opens) and sound.lands != "attack":
            raise Wrong(f"cue {number}: silence and opens are for a sound that hits, and {sound.id} does not")
        if not 0 <= cue.opens <= OPENS:
            raise Wrong(f"cue {number}: opens is 0 to {OPENS:g} dB")
        if cue.silence and not 0.1 <= cue.silence <= cue.land:
            raise Wrong(f"cue {number}: silence is 0.1 s or more, and fits before the second the sound lands on")
        found.append(cue)
    return found


def hushed(piece: np.ndarray, cue: Cue, hits: Sequence[Cue]) -> np.ndarray:
    """One cue's sound in the film, silent before the hits that ask for it."""
    sound = book.sound(cue.id)
    for hit in hits:
        struck = abs(cue.land - hit.land) < 0.05 and sound.lands == "attack"
        over = not struck and cue.land <= hit.land + 0.05 and not (sound.loop and (cue.until is None or cue.until > hit.land))
        quiet, back = (round(second * RATE) for second in (hit.land - hit.silence, hit.land - STRUCK))
        fall, rise = round(HUSHED * RATE), round(STRUCK * RATE) // 2
        piece[:, quiet : quiet + fall] *= dsp.fade(fall)[::-1]
        piece[:, quiet + fall : back] = 0
        if over:
            piece[:, back:] = 0
        else:
            held = piece[:, back : back + rise]
            held *= dsp.fade(rise)[: held.shape[1]]
    return piece


def made_for(sound: book.Sound, asked: make.Asked, land: float | None) -> make.Made:
    """A sound, made shorter where its rise does not fit before the second it lands on."""
    if land is not None and not 0 <= land < math.inf:
        raise Wrong("a sound lands at 0 or later")
    done = make.make(sound, asked)
    if land is None or asked.seconds is not None or sound.bpm or sound.loop or done.lands <= land + 0.02:
        return done
    if sound.lands in ("end", "peak") and land >= 0.3:
        clock, whole = make._clock(sound, asked)
        shorter = make.make(sound, replace(asked, seconds=whole * land / clock.at(sound.at)))
        return shorter if shorter.lands < done.lands else done
    return done


def placed(sound: np.ndarray, lands: float, land: float, total: float, loop: bool, until: float | None = None) -> np.ndarray:
    """A sound in a film's length of silence, its moment on the second."""
    length = round(total * RATE)
    out = np.zeros((2, length), np.float32)
    first = round(land * RATE) - (0 if loop else round(lands * RATE))
    if loop:
        last = min(length, round((until if until is not None else total) * RATE))
        if last - first < RATE // 10:
            raise Wrong("a bed needs room between the second it starts at and the one it ends at")
        bed = np.take(sound, np.arange(last - first) % sound.shape[1], axis=1)
        rise, fall = min(round(IN * RATE), bed.shape[1] // 4), min(round(OUT * RATE), bed.shape[1] // 3)
        bed[:, :rise] *= dsp.fade(rise)
        bed[:, -fall:] *= dsp.fade(fall)[::-1]
        out[:, first:last] = bed
        return out
    piece = sound
    if first < 0:
        piece = piece[:, -first:].copy()
        piece[:, : RATE // 50] *= dsp.fade(min(RATE // 50, max(1, piece.shape[1])))[: piece.shape[1]]
        first = 0
    held = min(piece.shape[1], length - first)
    if held <= 0:
        raise Wrong(f"it lands at {land:g} s, and the film is {total:g} s long")
    out[:, first : first + held] = piece[:, :held]
    if held < piece.shape[1]:
        fall = min(held, RATE // 10)
        out[:, first + held - fall : first + held] *= dsp.fade(fall)[::-1]
    return out


@dataclass
class Piece:
    """One cue's sound in the film, without the nothing before and behind it."""

    cue: Cue
    first: int
    sound: np.ndarray
    bed: bool

    def between(self, start: int, end: int, out: np.ndarray) -> None:
        """Adds what is heard of it between two samples of the film."""
        low, high = max(start, self.first), min(end, self.first + self.sound.shape[1])
        if high > low:
            out[:, low - start : high - start] += self.sound[:, low - self.first : high - self.first]


def _level(pieces: Sequence[Piece], start: float, end: float) -> float | None:
    """How loud pieces are together between two seconds, in LUFS: their beds, where there are any."""
    first, last = max(0, round(start * RATE)), round(end * RATE)
    for some in ([piece for piece in pieces if piece.bed], pieces):
        out = np.zeros((2, max(0, last - first)), np.float32)
        for piece in some:
            piece.between(first, last, out)
        if out.shape[1] >= RATE // 2 and np.abs(out).max() > 1e-5:
            return float(dsp.lufs(dsp.weighted_power(out, RATE, 0.4, 0.1).mean()))
    return None


def opened(pieces: Sequence[Piece], hit: Cue) -> float | None:
    """Turns down what is heard before a hit until what follows is louder by what the hit asks for.

    Beds are compared where both sides have one, since a hit is loud by
    itself and says nothing of the place it opens. A bed that goes on behind
    the hit is at its own level again there. A rise that leads to the hit
    stays as it is.

    Returns:
        The decibels it was turned down by, `OPENS` at most, or None where one side is silent.
    """
    struck = round((hit.land - STRUCK) * RATE)
    early = [piece for piece in pieces if piece.cue.land < hit.land - 0.05]
    late = [piece for piece in pieces if piece.cue.land >= hit.land - 0.05 or (piece.bed and piece.first + piece.sound.shape[1] > struck + RATE)]
    before = _level(early, hit.land - 6, hit.land - max(hit.silence, 0.1))
    after = _level(late, hit.land + 0.5, hit.land + 6.5)
    if before is None or after is None:
        return None
    missing = min(OPENS, max(0.0, hit.opens - (after - before)))
    for piece in early:
        if book.sound(piece.cue.id).lands == "end" and piece.cue.land > hit.land - 2:
            continue
        down = np.float32(signal.gain(-missing))
        if not piece.bed:
            piece.sound = piece.sound * down
            continue
        here = min(max(0, struck - piece.first), piece.sound.shape[1])
        back = min(round(STRUCK * RATE), piece.sound.shape[1] - here)
        curve = np.concatenate([np.full(here, down), down + (1 - down) * dsp.fade(back), np.ones(piece.sound.shape[1] - here - back)]).astype(np.float32)
        piece.sound = piece.sound * curve
    return missing


def laid(cues: Sequence[Cue], total: float, tell: Callable[[str], None] = lambda said: None, families: bool = False) -> tuple[np.ndarray, Iterator[tuple[str, np.ndarray]]]:
    """The track of a list of cues, and each cue's part of it, or each family's.

    The levels are the sounds' own with each cue's gain. Only where they add
    up to more than a true peak of -1.5 dB is the whole turned down and, by 4
    dB at most, limited. The parts are as they were before that limiter, and
    are laid out one after the other as they are asked for.

    Raises:
        Wrong: A cue cannot be made, or lies outside the film.
    """
    for cue in cues:
        if cue.land >= total and book.sound(cue.id).lands == "attack":
            raise Wrong(f"{cue.id} hits at {cue.land:g} s, and the film is {total:g} s long")
    pieces: list[Piece] = []
    hits = [cue for cue in cues if cue.silence]
    for cue in cues:
        sound = book.sound(cue.id)
        done = made_for(sound, cue.asked, cue.land)
        piece = placed(done.sound, done.lands, cue.land, total, sound.loop, cue.until) * np.float32(signal.gain(cue.gain))
        piece = hushed(piece, cue, hits)
        heard = np.flatnonzero(piece.any(axis=0))
        first, last = (int(heard[0]), int(heard[-1]) + 1) if len(heard) else (0, 1)
        pieces.append(Piece(cue, first, piece[:, first:last].copy(), sound.loop))
        tell(
            f"{cue.land:8.2f}  {cue.id}{f' {cue.gain:+g} dB' if cue.gain else ''}"
            + (f" until {cue.until if cue.until is not None else total:g}" if sound.loop else f", begins {cue.land - done.lands:.2f}")
            + (f", after silence from {cue.land - cue.silence:.2f}" if cue.silence else "")
            + (f", and has no key: {cue.asked.key} changes nothing" if cue.asked.key and not sound.root else "")
        )
    for cue in cues:
        if cue.opens:
            down = opened(pieces, cue)
            tell(f"{cue.land:8.2f}  {cue.id} opens it by {cue.opens:g} dB: " + ("there is nothing on one side of it to compare" if down is None else f"what is before it is turned down by {down:.1f} dB" + (", and no further" if down >= OPENS else "")))
    length = round(total * RATE)
    mix = np.zeros((2, length), np.float32)
    for piece in pieces:
        piece.between(0, length, mix)
    peaks = dsp.true_peaks(mix)
    over = float(dsp.db(peaks.max())) - make.CEILING
    down = np.float32(1)
    if over > 0:
        down = np.float32(signal.gain(-max(0.0, over - 4)))
        mix = mixing.limited(mix * down, peaks * down, make.CEILING)
        tell(f"they add up to {over:.1f} dB too much: turned down {max(0.0, over - 4):.1f} dB, and the rest limited")
    return mix, _parts(pieces, length, down, families)


def names(cues: Sequence[Cue], families: bool = False) -> list[str]:
    """The part each cue is in: its sound's id, numbered where a sound comes twice, or its family."""
    found: list[str] = []
    for cue in cues:
        name = book.sound(cue.id).family.id if families else cue.id
        if not families and name in found:
            name = next(f"{name}-{number}" for number in range(2, len(cues) + 2) if f"{name}-{number}" not in found)
        found.append(name)
    return found


def _parts(pieces: Sequence[Piece], length: int, down: np.float32, families: bool) -> Iterator[tuple[str, np.ndarray]]:
    """The pieces as tracks of the film's length, by the part each is in (`names`)."""
    groups: dict[str, list[Piece]] = {}
    for name, piece in zip(names([piece.cue for piece in pieces], families), pieces, strict=True):
        groups.setdefault(name, []).append(piece)
    for name, some in groups.items():
        out = np.zeros((2, length), np.float32)
        for piece in some:
            piece.between(0, length, out)
        yield name, out * down
