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

A cue that hits may ask for `silence`: that many seconds of nothing before it.
What was there is faded out in a moment and stays away, tails and rises as
well; only a bed whose `until` is later comes back, with the hit. The hit's
own breath before its moment is cut too.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
from dataclasses import dataclass, field, replace
from typing import Any

import numpy as np

from moody_sound.cinema import book, make, signal
from moody_sound.cinema.signal import RATE, dsp, mixing
from moody_sound.cli import Wrong

HUSHED, STRUCK = 0.04, 0.01
"""The seconds the film falls silent in where the silence begins, and those before the hit it is back in."""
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
    asked: make.Asked = field(default_factory=make.Asked)


def read(rows: Any, key: str = "") -> list[Cue]:
    """A list of cues as it is written: `{"id", "land", "gain", "until", "silence", "key", "seconds", "seed", "set", "tempo"}`.

    `key` is everybody's who has one and states none.

    Raises:
        Wrong: A row is not understood.
    """
    if not isinstance(rows, list) or not rows:
        raise Wrong('the cues are a list: [{"id": "riser-ascent", "land": 12.5}, {"id": "hit-colossus", "land": 12.5, "gain": -2}]')
    found = []
    for number, row in enumerate(rows, 1):
        known = {"id", "land", "gain", "until", "silence", "key", "seconds", "seed", "set", "tempo"}
        if not isinstance(row, dict) or "id" not in row or "land" not in row or set(row) - known:
            raise Wrong(f"cue {number}: it takes id and land, and {', '.join(sorted(known - {'id', 'land'}))}")
        sound = book.sound(str(row["id"]))
        try:
            asked = make.Asked(
                str(row.get("key", key if sound.root else "")), None if row.get("seconds") is None else float(row["seconds"]), int(row.get("seed", 0)),
                {name: float(value) for name, value in dict(row.get("set", {})).items()}, None if row.get("tempo") is None else float(row["tempo"]),
            )  # fmt: skip
            until = None if row.get("until") is None else float(row["until"])
            cue = Cue(sound.id, float(row["land"]), float(row.get("gain", 0)), until, float(row.get("silence", 0)), asked)
        except (TypeError, ValueError) as problem:
            raise Wrong(f"cue {number}, {sound.id}: {problem}") from problem
        if cue.silence and sound.lands != "attack":
            raise Wrong(f"cue {number}: silence goes before a sound that hits, and {sound.id} does not")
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
    if land is not None and land < 0:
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


def laid(cues: Sequence[Cue], total: float, tell: Callable[[str], None] = lambda said: None) -> tuple[np.ndarray, Mapping[str, np.ndarray]]:
    """The track of a list of cues, and each family's part of it.

    The levels are the sounds' own with each cue's gain. Only where they add
    up to more than a true peak of -1.5 dB is the whole turned down and, by 4
    dB at most, limited.

    Raises:
        Wrong: A cue cannot be made, or lies outside the film.
    """
    parts: dict[str, np.ndarray] = {}
    hits = [cue for cue in cues if cue.silence]
    for cue in cues:
        sound = book.sound(cue.id)
        done = made_for(sound, cue.asked, cue.land)
        piece = placed(done.sound, done.lands, cue.land, total, sound.loop, cue.until) * np.float32(signal.gain(cue.gain))
        piece = hushed(piece, cue, hits)
        family = sound.family.id
        parts[family] = parts[family] + piece if family in parts else piece
        tell(f"{cue.land:8.2f}  {cue.id}{f' {cue.gain:+g} dB' if cue.gain else ''}" + (f", begins {cue.land - done.lands:.2f}" if not sound.loop else f" until {cue.until if cue.until is not None else total:g}") + (f", after silence from {cue.land - cue.silence:.2f}" if cue.silence else ""))
    mix = np.sum(list(parts.values()), axis=0)
    peaks = dsp.true_peaks(mix)
    over = float(dsp.db(peaks.max())) - make.CEILING
    if over > 0:
        down = signal.gain(-max(0.0, over - 4))
        mix = mixing.limited(mix * np.float32(down), peaks * np.float32(down), make.CEILING)
        parts = {name: part * np.float32(down) for name, part in parts.items()}
        tell(f"they add up to {over:.1f} dB too much: turned down {max(0.0, over - 4):.1f} dB, and the rest limited")
    return mix, parts
