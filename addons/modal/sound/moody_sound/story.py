# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""A control track told in words: where a piece changes, where it is loud, and what hits hardest.

`sections` cuts a piece where its level, its balance, or how busy it is turns
into something else and stays so; a cut near a bar line goes onto it, where
there is a tempo. `reach` gives each channel's quiet and loud, as a mapping
takes them. `summary` is what `moody-sound map` prints.
"""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

from moody_sound.control import BANDS, Control, decibels
from moody_sound.mapping import beat_number, bent_beats

STEP = 0.25
"""The seconds between two places a piece may be cut."""
SPAN = 4.0
"""The seconds compared on each side of a place."""
NEAR = 1.0
"""The seconds compared on each side to settle a cut: what changes back after two seconds is level ground to the longer span."""
SNAP = 0.5
"""How near a bar line takes a cut, in seconds: no further, since music changes in the middle of a bar too."""
TURN = 0.055
"""How different the two sides of a cut are at least, as the mean change of a channel."""


@dataclass(frozen=True)
class Section:
    """A stretch of a piece with its mean level from 0 to 1 and its onsets a second."""

    start: float
    end: float
    level: float
    onsets: float
    low: float
    high: float


def clock(seconds: float) -> str:
    """A time as minutes and seconds with a tenth."""
    tenths = round(seconds * 10)
    return f"{tenths // 600}:{tenths % 600 / 10:04.1f}"


def _busy(control: Control, start: float, end: float) -> float:
    hits = control.mix.events.get("onset", [])
    return sum(start <= at < end for at, _ in hits) / max(end - start, 1e-6)


def bars_of(control: Control) -> np.ndarray:
    """The seconds the bars start at, where there is a tempo."""
    if control.tempo is None:
        return np.empty(0)
    beats = np.array(control.beats)
    if len(beats) and len(bent_beats(control)):
        number = np.rint(beat_number(control, beats)).astype(int)
        return beats[number % control.tempo.meter == 0]
    gap = 60 / control.tempo.bpm * control.tempo.meter
    return np.arange(control.tempo.offset % gap, control.seconds, gap)


def sections(control: Control) -> list[Section]:
    """A piece cut where it changes for good, in order, at least one."""
    names = ["level", *BANDS]
    if control.frames < 2 or any(name not in control.mix.channels for name in names):
        return []
    rows = np.stack([control.mix.channels[name] for name in names])
    onsets = np.zeros(control.frames)
    for at, _ in control.mix.events.get("onset", []):
        onsets[min(control.frames - 1, round(at * control.rate))] += 0.15 * control.rate
    rows = np.concatenate([rows, onsets[None]])
    total = np.pad(np.cumsum(rows, axis=1), ((0, 0), (1, 0)))
    step = max(1, round(STEP * control.rate))
    places = np.arange(step, control.frames - step, step)

    def turned(seconds: float) -> np.ndarray:
        span = round(seconds * control.rate)
        size = np.minimum(span, np.minimum(places, control.frames - places))
        after = (total[:, places + size] - total[:, places]) / size
        before = (total[:, places] - total[:, places - size]) / size
        return np.abs(after - before).mean(axis=0) * np.minimum(1, size / (span / 2))

    turn, close = turned(SPAN), turned(NEAR)
    apart = max(SPAN, control.seconds / 16)
    cuts: list[float] = []
    for index in np.argsort(-turn, kind="stable"):
        at = places[index] / control.rate
        if turn[index] < TURN or len(cuts) >= 12:
            break
        if all(abs(at - other) >= apart for other in cuts) and min(at, control.seconds - at) >= SPAN / 2:
            around = np.abs(places - places[index]) <= SPAN / 2 * control.rate
            settled = float(places[np.where(around, turn + close, -np.inf).argmax()] / control.rate)
            if all(abs(settled - other) >= NEAR for other in cuts):
                cuts.append(settled)
    bars = bars_of(control)
    if len(bars):
        near = [float(bars[np.argmin(np.abs(bars - at))]) for at in cuts]
        cuts = [bar if abs(bar - at) <= SNAP else at for bar, at in zip(near, cuts, strict=True)]
    ends = [0.0, *sorted({at for at in cuts if 0 < at < control.seconds}), control.seconds]
    return [_section(control, start, end) for start, end in zip(ends, ends[1:], strict=False)]


def _section(control: Control, start: float, end: float) -> Section:
    first, last = round(start * control.rate), max(round(start * control.rate) + 1, round(end * control.rate))

    def mean(name: str) -> float:
        return float(control.mix.channels[name][first:last].mean())

    return Section(start, end, mean("level"), _busy(control, start, end), (mean("sub") + mean("bass")) / 2, (mean("high") + mean("air")) / 2)


def reach(row: np.ndarray) -> tuple[float, float] | None:
    """A channel's quiet and loud, for a mapping's `low` and `high`: under the one a tenth of the time it sounds, over the other a fiftieth, as a drum sounds but briefly; nothing where it hardly moves."""
    heard = row[row > 0.02]
    if len(heard) < 0.02 * len(row) or not len(heard):
        return None
    low, high = (round(float(value), 2) for value in np.percentile(heard, [10, 98]))
    return (low, high) if high - low >= 0.05 else None


def worded(part: Section, all_parts: list[Section]) -> str:
    """A section against the others: how loud, how busy, and where its weight is."""
    levels = [other.level for other in all_parts]
    spread = max(levels) - min(levels)
    place = (part.level - min(levels)) / spread if spread > 0.04 else 0.5
    loud = "loudest" if place == 1 else "quietest" if place == 0 and spread > 0.04 else "loud" if place > 0.66 else "quiet" if place < 0.34 else "middle"
    lean = part.low - part.high
    weight = "deep" if lean > 0.25 else "bright" if lean < -0.05 else "full"
    return f"{loud}, {weight}, {float(decibels(part.level)):.0f} dB, {part.onsets:.1f} hits/s"


def tempo_line(control: Control) -> str:
    """The tempo with how far to trust it."""
    tempo = control.tempo
    if tempo is None:
        return "tempo: none found; the piece has no steady pulse, so drive pictures from its levels and hits"
    if tempo.confidence >= 0.9995:
        sure = "given, exact"
    else:
        word = "sure" if tempo.confidence > 0.7 else "fairly sure" if tempo.confidence > 0.45 else "a guess"
        sure = f"measured, {word} ({tempo.confidence:.2f}); half or double may be what a listener counts"
    bends = ", and it bends: the beats are listed one by one" if len(bent_beats(control)) else ""
    return f"tempo: {tempo.bpm:.2f} BPM, {tempo.meter} beats a bar, first bar at {tempo.offset:.3f} s ({sure}){bends}"


def summary(control: Control, hits: int = 8) -> str:
    """Length, tempo, loud and quiet, the strongest hits, sections, cues, and stems, a line or a few each."""
    out = [f"{control.title or 'untitled'}: {control.seconds:.2f} s, {control.frames} frames at {control.rate:g} a second", tempo_line(control)]
    level = control.mix.channels.get("level")
    if level is None or not len(level) or level.max() <= 0:
        return "\n".join([*out, "it is silent"])
    size = max(1, round(control.rate))
    smooth = np.convolve(level, np.ones(size) / size, mode="same")
    most = int(smooth.argmax())
    inner = smooth[size // 2 : max(size // 2 + 1, len(smooth) - size // 2)]
    least = int(inner.argmin()) + size // 2
    out.append(f"loudest around {clock(most / control.rate)} ({float(decibels(smooth[most])):.0f} dB), quietest around {clock(least / control.rate)} ({float(decibels(smooth[least])):.0f} dB)")
    counts = ", ".join(f"{len(rows)} {kind}{'s' if len(rows) != 1 else ''}" for kind, rows in control.mix.events.items())
    out.append(f"hits: {counts}")
    strongest = sorted(sorted(control.mix.events.get("onset", []), key=lambda hit: -hit[1])[:hits])
    if strongest:
        out.append("strongest: " + ", ".join(f"{at:.2f} s ({strength:.2f})" for at, strength in strongest))
    named = {**{name: row for name, row in control.mix.channels.items() if name != "peak"}, **{f"{stem}.level": part.channels["level"] for stem, part in control.stems.items() if "level" in part.channels}}
    found = {name: reach(row) for name, row in named.items()}
    if any(found.values()):
        out.append("quiet and loud here, for a mapping:")
        out += [f"  {name:12s} low {ends[0]:.2f} high {ends[1]:.2f}" for name, ends in found.items() if ends]
    if still := [name for name, ends in found.items() if not ends]:
        out.append(f"  hardly moving: {', '.join(still)}")
    parts = sections(control)
    if parts:
        out.append("sections:")
        out += [f"  {clock(part.start)} to {clock(part.end)}  {worded(part, parts)}" for part in parts]
    if control.cues:
        out.append("cues: " + ", ".join(f"{at:.2f} s {name}" for at, name in control.cues))
    if control.stems:
        out.append("stems: " + ", ".join(control.stems) + "  (read one as its name, a dot, and a channel: " + f"{next(iter(control.stems))}.level)")
    return "\n".join(out)
