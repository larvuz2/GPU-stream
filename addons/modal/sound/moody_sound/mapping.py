# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The mapping layer: a small object that turns a control track into the value of one thing that is seen.

A mapping names where its input comes from (`from`), the input's range that
counts (`low`, `high`), how quickly it follows (`attack`, `release`), the
shape of the answer (`curve`), and the range it comes out in (`to`), which may
run backward. `moody/web/src/soundmap` evaluates the same object in the
browser, and both give the same number for the same second.

The order is fixed: the source is read, spread over `low` to `high` and
clamped to 0 to 1, smoothed, bent by the curve, laid on `to`, and then put on
the base value by `blend`.

**Sources.** `level` or `drums.level` is a channel of the mix or of a stem,
read straight between its frames and held at its ends; `rms` is the linear
amplitude `level` stands for. `beat`, `bar`, and `lfo` come from the tempo:
`beat` and `bar` are a ramp from 0 to 1, `lfo` a sine from 0 to 1. `every` is
how many of them a cycle has (bars for `bar`, beats for the others), and
`phase` moves it, in cycles.
Without a tempo `beat` and `bar` are 0 and the `lfo` counts seconds. `time` is
the second itself. An event (`kick`, `drums.onset`) is the strongest of its
hits still sounding, each of them its strength times a rise over `attack` and
then a fall that `release` is the time constant of. A source the track does not have reads 0, so what it
drives rests at the first end of `to`; `missing` says which that is and what
the track has instead. `low` equal to `high` is a switch: 1 from there up.

**Cues** are read four ways. `cue:drop` is 0 and, from the first cue of that
name on, 1. `until:drop` climbs straight to 1 over the `over` seconds before
the cue and is 0 from the cue on, until the next of that name nears.
`since:drop` is 0 before the cue, climbs straight to 1 over the `over` seconds
after it, and stays there until the next. `hit:drop` is the cues as hits of
strength 1, each falling by `release`. What `until` and `since` read is shaped
already, so `attack` and `release` do nothing to them.

**Frames.** For a picture drawn frame by frame (`framed`, and `frame` of
`value`), what happens at a moment happens on the frame nearest to it: a hit
is at its full strength there, a cue steps there, and a `beat` or a `bar`
starts over there. A cue with an onset within half a frame of it goes to that
onset's frame, so what lets go at a drop does so as the drum strikes. A
`since` no longer than a frame is a step. Read at
the frames' own seconds instead, a hit would show up to a frame late, and
faded by as much. Channels, the `lfo`, and `time` are read at the frame's own
second.

**Smoothing** is a one-pole filter run over the track's own frames from the
first, whatever frames are asked for, so the value at a second is the same
when a picture is played, sought, or rendered out of order. Its rise and its
fall have a time constant each: after one of them 63% of a step is done, after
2.3 of them 90%.
"""

from __future__ import annotations

import math
from collections.abc import Callable, Mapping, Sequence
from dataclasses import replace
from typing import Any

import numpy as np

from moody_sound.control import Control, Event, Part, linear

CLOCKS = ("beat", "bar", "lfo", "time")
"""The sources that come from the clock and not from the sound."""
BLENDS = ("set", "add", "multiply")
FIELDS = ("from", "every", "phase", "over", "low", "high", "attack", "release", "curve", "to", "blend")
"""What a mapping may say."""
EVERY = {"beat": 1.0, "bar": 1.0, "lfo": 4.0}
"""How long a cycle of each clock is unless the mapping says."""
CUES = ("cue:", "until:", "since:", "hit:")
"""The ways a cue is read, each before its name."""
OVER = 4.0
"""How many seconds `until` and `since` climb for unless the mapping says."""
EVENT_RELEASE = 0.25
"""The time constant a hit falls by unless the mapping says."""
GRID_SLACK = 0.002
"""How far a beat may lie from the steady grid, in seconds, before the beats themselves are read."""
HAIR = 1e-6
"""A rounding's worth: a hit is put so many seconds before its frame, so that the frame's own second is never short of it, and what is half a frame from two goes to the later."""
CURVES = ("linear", "smooth", "ease-in", "ease-out", "pow:2", "db", "steps:4")

Lane = Mapping[str, Any]


class BadMapping(ValueError):
    """A mapping that cannot be followed, with why."""


def curve(name: str, u: np.ndarray) -> np.ndarray:
    """A named curve over values from 0 to 1."""
    kind, _, number = name.partition(":")
    try:
        amount = float(number) if number else 0.0
    except ValueError as problem:
        raise BadMapping(f'the curve "{name}" has no number after its colon') from problem
    if kind == "linear":
        return u
    if kind == "smooth":
        return u * u * (3 - 2 * u)
    if kind == "ease-in":
        return u * u
    if kind == "ease-out":
        return 1 - (1 - u) ** 2
    if kind == "db":
        return np.where(u <= 0, 0.0, 10 ** (3 * (u - 1)))
    if kind == "pow" and amount > 0:
        return u**amount
    if kind == "steps" and amount >= 2:
        steps = int(amount)
        return np.minimum(steps - 1, np.floor(u * steps)) / (steps - 1)
    raise BadMapping(f'there is no curve "{name}"; there are {", ".join(CURVES)}')


def bent_beats(control: Control) -> np.ndarray:
    """The beats to read a beat number from where the tempo's own grid does not tell it, as in a piece that breathes, else none."""
    tempo, beats = control.tempo, np.array(control.beats)
    if tempo is None or len(beats) < 2:
        return np.empty(0)
    gap = 60 / tempo.bpm
    past = beats - tempo.offset
    off = np.abs(past - np.floor(past / gap + 0.5) * gap) > GRID_SLACK
    skipped = np.abs(np.diff(beats) - gap) > 2 * GRID_SLACK
    return beats if off.any() or skipped.any() else np.empty(0)


def beat_number(control: Control, t: np.ndarray) -> np.ndarray | None:
    """The beat each second falls on, 0 being the one the tempo starts on, or nothing where the track has no tempo.

    Where the beats bend it is read between the two around the second, and
    carried on past the first and the last at their own gaps.
    """
    tempo = control.tempo
    if tempo is None:
        return None
    beats = bent_beats(control)
    if not len(beats):
        return (t - tempo.offset) * tempo.bpm / 60
    zero = max(0, int(np.searchsorted(beats, tempo.offset + 1e-6, side="right")) - 1)
    index = np.clip(np.searchsorted(beats, t, side="right") - 1, 0, len(beats) - 2)
    return index - zero + (t - beats[index]) / np.maximum(1e-6, beats[index + 1] - beats[index])


def beside(control: Control, reach: float) -> list[tuple[float, str]]:
    """The cues, each at the second of the nearest onset of the mix where one is within `reach` seconds."""
    onsets = np.array([at for at, _ in control.mix.events.get("onset", [])])

    def settled(at: float) -> float:
        nearest = float(onsets[np.abs(onsets - at).argmin()]) if len(onsets) else np.inf
        return nearest if abs(nearest - at) <= reach + HAIR else at

    return [(settled(at), name) for at, name in control.cues]


def framed(control: Control, first: float, frame: float) -> Control:
    """The track with its hits and cues on the nearest of the frames that are `frame` seconds long, one of them at the second `first`."""

    def near(at: float) -> float:
        return first + math.floor((at - first) / frame + 0.5 + HAIR) * frame - HAIR

    def part(given: Part) -> Part:
        return replace(given, events={kind: [(near(at), strength) for at, strength in hits] for kind, hits in given.events.items()})

    cues = [(near(at), name) for at, name in beside(control, frame / 2)]
    return replace(control, mix=part(control.mix), stems={name: part(stem) for name, stem in control.stems.items()}, cues=cues)


def strongest(hits: Sequence[Event], t: np.ndarray, attack: float, release: float) -> np.ndarray:
    """The largest of the hits' envelopes at each second: a straight rise over `attack`, then an exponential fall."""
    out = np.zeros_like(t)
    for at, strength in hits:
        since = t - at
        rise = since / attack if attack > 0 else np.ones_like(t)
        fall = np.exp(-np.maximum(since - attack, 0) / release) if release > 0 else (since <= attack).astype(float)
        out = np.maximum(out, np.where(since < 0, 0.0, strength * np.where(since < attack, rise, fall)))
    return out


def smoothed(values: np.ndarray, rate: float, attack: float, release: float) -> np.ndarray:
    """A row of control frames through a one-pole filter that rises and falls at its own speeds, from its first value."""
    up = math.exp(-1 / rate / attack) if attack > 0 else 0.0
    down = math.exp(-1 / rate / release) if release > 0 else 0.0
    out = np.empty(len(values))
    last = float(values[0]) if len(values) else 0.0
    for index, value in enumerate(values.tolist()):
        a = up if value > last else down
        last = a * last + (1 - a) * value
        out[index] = last
    return out


def held(row: np.ndarray, rate: float, t: np.ndarray) -> np.ndarray:
    """A row of control frames read at any second: straight between two frames, and held past its ends."""
    return np.interp(t * rate, np.arange(len(row)), row)


def missing(control: Control, lane: Lane) -> str:
    """Why a mapping has nothing to read in this track, or nothing where it has."""
    name = str(lane.get("from", ""))
    if name.startswith(CUES):
        wanted, have = name.partition(":")[2], [cue for _, cue in control.cues]
        return "" if wanted in have else f'no cue "{wanted}" in this track; its cues are: {", ".join(have) or "none"}'
    if name in CLOCKS:
        return "this track has no tempo, so it stays at 0" if control.tempo is None and name in ("beat", "bar") else ""
    stem, _, channel = name.rpartition(".")
    try:
        part = control.part(stem or None)
    except KeyError as problem:
        return str(problem.args[0])
    if channel in part.channels or channel in part.events or (channel == "rms" and "level" in part.channels):
        return ""
    return f'nothing called "{name}" in this track; it has {", ".join([*part.channels, "rms", *part.events, *CLOCKS])}'


def source(control: Control, name: str, lane: Lane, frame: float = 0.0) -> tuple[Callable[[np.ndarray], np.ndarray], bool]:
    """How a mapping's input is read at any seconds, and whether its own attack and release already shaped it."""
    if name in CLOCKS:
        return _clock(control, name, lane, frame), False
    if missing(control, lane):
        return np.zeros_like, False
    if name.startswith(CUES):
        return _cue(control, name, lane, frame), True
    stem, _, channel = name.rpartition(".")
    part = control.part(stem or None)
    if channel == "rms" and channel not in part.channels:
        row = linear(part.channels["level"])
    elif channel in part.channels:
        row = part.channels[channel]
    else:
        hits = part.events[channel]
        attack, release = float(lane.get("attack", 0)), float(lane.get("release", EVENT_RELEASE))
        return lambda t: strongest(hits, t, attack, release), True
    return lambda t: held(row, control.rate, t), False


def _cue(control: Control, name: str, lane: Lane, frame: float) -> Callable[[np.ndarray], np.ndarray]:
    """A source that comes from the cues of one name, of which the track has at least one."""
    how, _, wanted = name.partition(":")
    cues = sorted(at for at, cue in control.cues if cue == wanted)
    attack = float(lane.get("attack", 0))
    if how == "hit":
        hits = [(at, 1.0) for at in cues]
        return lambda t: strongest(hits, t, attack, float(lane.get("release", EVENT_RELEASE)))
    if how == "cue":
        if attack > 0:
            return lambda t: np.where(t < cues[0], 0.0, 1 - np.exp(-np.maximum(t - cues[0], 0) / attack))
        return lambda t: (t >= cues[0]).astype(float)
    over = float(lane.get("over", OVER))
    around = np.array([-np.inf, *cues, np.inf])

    def read(t: np.ndarray) -> np.ndarray:
        following = np.searchsorted(around, t, side="right")
        if how == "until":
            return np.clip(1 - (around[following] - t) / over, 0.0, 1.0)
        last = around[following - 1]
        if over <= frame + HAIR:
            return np.isfinite(last).astype(float)
        return np.where(np.isfinite(last), np.clip((t - last) / over, 0.0, 1.0), 0.0)

    return read


def _clock(control: Control, name: str, lane: Lane, frame: float) -> Callable[[np.ndarray], np.ndarray]:
    """A source that comes from the clock alone; with frames, a ramp that starts over within half a frame either way does so there."""
    if name == "time":
        return lambda t: t
    every, phase = float(lane.get("every", EVERY[name])), float(lane.get("phase", 0))
    if every <= 0:
        raise BadMapping(f'"every" is {every:g}; a cycle is longer than 0')
    length = every * (control.tempo.meter if name == "bar" and control.tempo else 1)

    def read(t: np.ndarray) -> np.ndarray:
        beats = beat_number(control, t)
        if name == "lfo":
            return 0.5 + 0.5 * np.sin(2 * np.pi * ((t if beats is None else beats) / length + phase))
        if beats is None:
            return np.zeros_like(t)
        turned = beats / length + phase
        if not frame:
            return turned - np.floor(turned)
        began, begun = (np.floor(beat_number(control, t + side * frame / 2) / length + phase - HAIR) for side in (-1, 1))
        return np.where(begun > began, 0.0, turned - np.floor(turned))

    return read


def misfits(lane: Lane) -> None:
    """Refuses a field whose value is of the wrong kind."""
    for name, given in lane.items():
        if given is None:
            continue
        if name in ("from", "curve", "blend"):
            if not isinstance(given, str):
                raise BadMapping(f'"{name}" is a word in quotes, not {given!r}')
        elif name == "to":
            if not isinstance(given, list | tuple) or len(given) != 2 or not all(map(number, given)):
                raise BadMapping(f'"to" is two numbers, as [1, 1.2], not {given!r}')
        elif name in FIELDS and not number(given):
            raise BadMapping(f'"{name}" is a number, not {given!r}')


def number(given: object) -> bool:
    """Whether a value is a number that can be counted with."""
    return isinstance(given, int | float) and not isinstance(given, bool) and math.isfinite(given)


def value(lane: Lane, control: Control, times: np.ndarray | Sequence[float] | float, base: np.ndarray | float = 0.0, frame: float = 0.0, least: np.ndarray | float = -np.inf, most: np.ndarray | float = np.inf) -> np.ndarray:
    """What a mapping gives at each of `times`, in seconds, put on `base` by its `blend`.

    `frame` is how long each is shown, where they are the frames of a picture,
    and `least` and `most` what its curve may come out between at each (`calm`).
    """
    strange = [field for field in lane if field not in FIELDS and not str(field).startswith("_")]
    if strange or "from" not in lane:
        wrong = f"does not know {', '.join(map(repr, strange))}" if strange else 'needs a "from"'
        raise BadMapping(f"a mapping {wrong}; it may say {', '.join(FIELDS)}")
    misfits(lane)
    lane = {field: given for field, given in lane.items() if given is not None}
    if float(lane.get("over", OVER)) <= 0:
        raise BadMapping(f'"over" is {float(lane["over"]):g}; a climb takes longer than 0 seconds')
    t = np.atleast_1d(np.asarray(times, dtype=np.float64))
    low, high = float(lane.get("low", 0)), float(lane.get("high", 1))
    attack, release = float(lane.get("attack", 0)), float(lane.get("release", 0))
    read, shaped = source(control, str(lane["from"]), lane, frame)

    def spread(at: np.ndarray) -> np.ndarray:
        return (read(at) >= high).astype(float) if high == low else np.clip((read(at) - low) / (high - low), 0.0, 1.0)

    if shaped or (attack <= 0 and release <= 0):
        u = spread(t)
    else:
        frames = np.arange(max(control.frames, 1)) / control.rate
        u = held(smoothed(spread(frames), control.rate, attack, release), control.rate, t)
    first, last = (float(end) for end in lane.get("to", (0, 1)))
    out = first + (last - first) * np.clip(curve(str(lane.get("curve", "linear")), u), least, most)
    blend = lane.get("blend", "set")
    if blend == "set":
        return out
    if blend == "add":
        return base + out
    if blend == "multiply":
        return base * out
    raise BadMapping(f'there is no blend "{blend}"; there are {", ".join(BLENDS)}')
