# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Makes a sound of its recipe: the layers, the rooms, the bus, and the moment that lands on the cut.

**Layers.** Each is begun (`sources`), bent, laid where its `at`, `peak`, or
`end` says, and worked on there (`effects`). Then it is turned until its
loudest 50 ms are as loud as every other layer's, and its `gain` counts from
there, so a recipe's numbers are its balance and stay so in every key and
take.

**The bus.** What is under 120 Hz is the same on both sides, since a sub that
differs vanishes where a room or a phone adds the sides up, and up to 450 Hz
the sides differ by up to 7 dB less than the layers and rooms would have it. What is under
27 Hz is cut. The recipe's bus (`drive`, `squeeze`, and so on) is the glue,
and one gain with at most 4 dB of limiting brings the whole to its loudness
under a true peak of -1.5 dB: a hit that has more peak than that is left
quieter and keeps its front.

**Ends.** The tail goes on until it is 62 dB under the loudest moment, or as
long as the recipe says and six seconds more, the last four of them dying
away. A loop is cut
out of a longer take and its end crossed into its start; one that is counted
in bars gets what rings on after its last bar at its first.

**Landing.** An attack is where the sound steps up the most near the recipe's
second, at the first sample half as high as the step, a peak its loudest 50 ms, and the end
of a rise the second the recipe says.
"""

from __future__ import annotations

import zlib
from collections.abc import Mapping
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field, replace

import numpy as np

from moody_sound.cinema import book, effects, signal, sources, spaces, words
from moody_sound.cinema.signal import RATE, dsp, mixing
from moody_sound.cli import Wrong
from moody_sound.libraries import places

LEVEL = -18.0
"""What every layer's loudest 50 ms are turned to before its gain, in dBFS."""
CEILING = -1.5
MONO_UNDER = 120.0
NARROWED = words.call("shelf 450 -7 side=low")
"""What the difference of the sides goes through, so that the body of a sound stands in the middle and its rooms round it."""
RUMBLE = 27.0
RING = 6.0
"""The seconds past its own length a sound may ring on."""
SILENT = -62.0
"""How far under its loudest moment a tail is taken to be over, in decibels."""
HUSH = 4.0
"""The seconds over which a tail that would go on is let die, evenly in decibels as a room does it."""
LEAD, OVER = 3.0, 3.0
"""The seconds a loop's take has before it, and those its end is crossed into its start over."""


@dataclass(frozen=True)
class Asked:
    """How a sound is wanted."""

    key: str = ""
    seconds: float | None = None
    seed: int = 0
    settings: Mapping[str, float] = field(default_factory=dict)
    tempo: float | None = None

    def __post_init__(self) -> None:
        """Refuses a take and a tempo that no sound can be made with."""
        if self.seed < 0:
            raise Wrong(f"a seed is 0 or more, and not {self.seed}")
        if self.tempo is not None and not 20 <= self.tempo <= 300:
            raise Wrong("a tempo is 20 to 300 beats a minute")


@dataclass
class Made:
    """A finished sound."""

    sound: np.ndarray
    lands: float
    """The second of it that belongs on the cut."""
    stems: dict[str, np.ndarray]
    """Each layer and each room as they went into the bus, at the level the bus gave them."""
    key: str
    gain: float
    """What the bus turned the mix by, in decibels."""

    @property
    def seconds(self) -> float:
        """How long it is."""
        return self.sound.shape[1] / RATE


class _Knobs:
    """What the settings that were asked for add to each number of a recipe."""

    def __init__(self, sound: book.Sound, asked: Mapping[str, float]) -> None:
        known = {setting.name: setting for setting in sound.settings}
        for name, value in asked.items():
            if name not in known:
                raise Wrong(f"{sound.id} has no setting {name}; it has {', '.join(known) or 'none'}")
            if not known[name].least <= value <= 1:
                raise Wrong(f"{name} goes from {known[name].least:g} to 1")
        self.moves = [(*where.rsplit(".", 1), by * asked[name]) for name in asked for where, by in known[name].moves.items() if "." in where]
        self.decay = sum(by * asked[name] for name in asked for where, by in known[name].moves.items() if where == "decay")

    def of(self, layer: str, what: str) -> float:
        """What is added to one number of a layer."""
        return sum(by for who, name, by in self.moves if name == what and (layer.startswith(who) or (who == "*" and layer != "bus")))

    def turned(self, layer: str) -> dict[str, float]:
        """What is added to a layer's instrument's own parameters."""
        found: dict[str, float] = {}
        for who, name, by in self.moves:
            if name.startswith("set:") and (who == "*" or layer.startswith(who)):
                found[name[4:]] = found.get(name[4:], 0.0) + by
        return found


def _clock(sound: book.Sound, asked: Asked) -> tuple[words.Clock, float]:
    """How the recipe's seconds are read, and how many seconds the sound is to last."""
    unit = 60 / (asked.tempo or sound.bpm) if sound.bpm else 1.0
    whole = sound.seconds * unit
    if asked.tempo and not sound.bpm:
        raise Wrong(f"{sound.id} is not counted in beats, so it takes no tempo")
    if asked.seconds is None or sound.bpm:
        return words.Clock(unit), whole
    if not 0.2 <= asked.seconds <= 180:
        raise Wrong("a sound is 0.2 to 180 s long")
    if sound.lands in ("end", "start", "peak") and not sound.at < 0.35 * sound.seconds:
        return words.Clock(unit, asked.seconds / whole), asked.seconds
    land = sound.at * unit
    if asked.seconds < land + 0.3:
        raise Wrong(f"{sound.id} lands {land:.2f} s in, so it cannot be {asked.seconds:g} s long")
    return words.Clock(unit, (asked.seconds - land) / (whole - land), sound.at), asked.seconds


def _placed(layer: book.Layer, clip: np.ndarray, clock: words.Clock, length: int) -> np.ndarray:
    """A clip at its place in the whole."""
    if layer.peak is not None:
        start = round(clock.at(layer.peak) * RATE) - signal.loudest(clip)[1]
    elif layer.end is not None:
        start = round(clock.at(layer.end) * RATE) - clip.shape[1]
    else:
        start = round(clock.at(layer.at or 0.0) * RATE)
    if start < 0:
        over = min(-start, clip.shape[1])
        clip, start = clip[:, over:].copy(), 0
        span = min(clip.shape[1], RATE // 20)
        clip[:, :span] *= dsp.fade(span)
    out = np.zeros((2, length), np.float32)
    held = max(0, min(clip.shape[1], length - start))
    out[:, start : start + held] = clip[:, :held]
    return out


def _random(sound: book.Sound, seed: int, name: str) -> np.random.Generator:
    """What one part of a sound draws from: the same for the same seed, whatever else is rendered."""
    return np.random.default_rng([seed, zlib.crc32(f"{sound.id}/{name}".encode())])


def _layer(sound: book.Sound, layer: book.Layer, clock: words.Clock, length: int, moved: int, seed: int, knobs: _Knobs, others: dict[str, np.ndarray]) -> np.ndarray:
    """One layer, finished but for its gain."""
    random = _random(sound, seed, layer.name)
    bench = effects.Bench(clock, random, moved, knobs.of(layer.name, "cut"), knobs.of(layer.name, "drive"))
    try:
        clip = sources.begin(layer, clock, length, moved, knobs.of(layer.name, "hold"), random, sound.beats if sound.bpm else 0, knobs.turned(layer.name), others)
        if layer.tuned and moved:
            clip = effects.speed(clip, words.Call("speed", (float(moved),)), bench)
        own = replace(bench, clock=clock.span(layer.at or 0.0))
        for made in layer.make:
            clip = effects.MAKES[made.name](clip, made, own)
        out = _placed(layer, clip, clock, length)
        for made in layer.fx:
            out = effects.EFFECTS[made.name](out, made, bench)
        if layer.level:
            out = effects.level(out, words.Call("level", (layer.level,)), bench)
    except (KeyError, ValueError) as problem:
        raise Wrong(f"{sound.id}, {layer.name}: {problem}") from problem
    top = signal.loudest(out)[0]
    if top < -100:
        raise Wrong(f"{sound.id}, {layer.name}: it makes no sound")
    return out * np.float32(signal.gain(LEVEL - top))


def make(sound: book.Sound, asked: Asked | None = None) -> Made:
    """Makes a sound.

    Args:
        sound: The recipe.
        asked: The key, the length, the take, and the settings.

    Raises:
        Wrong: It cannot be made so, or a library it needs is not on this machine.
    """
    asked = asked or Asked()
    knobs = _Knobs(sound, asked.settings)
    clock, seconds = _clock(sound, asked)
    try:
        moved = words.steps(sound.root or asked.key.rstrip("m"), asked.key.rstrip("m")) if asked.key else 0
    except ValueError as problem:
        raise Wrong(str(problem)) from problem
    lead, over = _around(sound, clock)
    length = round((seconds + lead + over) * RATE)
    done: dict[str, np.ndarray] = {}
    first = [layer for layer in sound.layers if layer.source != "of"]
    with ThreadPoolExecutor(places.jobs()) as pool:
        def finish(layer: book.Layer) -> np.ndarray:
            return _layer(sound, layer, clock, length, moved, asked.seed, knobs, done)

        done.update(zip([layer.name for layer in first], pool.map(finish, first), strict=True))
        for layer in sound.layers:
            if layer.source == "of":
                done[layer.name] = finish(layer)
        parts = {layer.name: done[layer.name] * np.float32(signal.gain(layer.gain + knobs.of(layer.name, "gain"))) for layer in sound.layers}
        rooms = list(dict.fromkeys(name for layer in sound.layers for name, _ in layer.space))

        def answer(name: str) -> np.ndarray:
            sent = np.zeros((2, length), np.float32)
            for layer in sound.layers:
                for room, level in layer.space:
                    if room == name:
                        sent += parts[layer.name] * np.float32(signal.gain(level + knobs.of(layer.name, "send")))
            return spaces.respond(name, sent, knobs.decay, effects.Bench(clock, _random(sound, asked.seed, name)))

        parts.update(zip([f"space-{name}" for name in rooms], pool.map(answer, rooms), strict=True))
    return _finished(sound, parts, clock, seconds, lead, over, _random(sound, asked.seed, "bus"), knobs, (asked.key or sound.root) if sound.root else "")


def _around(sound: book.Sound, clock: words.Clock) -> tuple[float, float]:
    """The seconds a take has before and after what is kept of it."""
    if not sound.loop:
        return 0.0, RING
    return (0.0, RING) if sound.bpm else (LEAD * clock.ratio, OVER * clock.ratio)


def _finished(sound: book.Sound, parts: dict[str, np.ndarray], clock: words.Clock, seconds: float, lead: float, over: float, random: np.random.Generator, knobs: _Knobs, key: str) -> Made:
    """The layers and rooms through the bus, cut, and at their loudness."""
    mix = np.sum(list(parts.values()), axis=0)
    bench = effects.Bench(clock, random, drive=knobs.of("bus", "drive"))
    tilt, floor = knobs.of("bus", "tilt"), knobs.of("bus", "floor")
    shelves = ([words.call(f"shelf 1600 {tilt}")] if tilt else []) + ([words.call(f"shelf 95 {floor} side=low")] if floor else [])
    arc = [words.Call("level", (sound.arc,))] if sound.arc else []
    for made in (*shelves, *arc, *sound.bus):
        mix = effects.EFFECTS[made.name](mix, made, bench)
    mix = dsp.filtered(centered(mix), dsp.high_pass(RUMBLE, 3))
    if sound.loop:
        mix = looped(mix, round(lead * RATE), round(seconds * RATE), round(over * RATE), bool(sound.bpm))
        parts = {name: looped(part, round(lead * RATE), round(seconds * RATE), round(over * RATE), bool(sound.bpm)) for name, part in parts.items()}
    else:
        mix, parts = ended(mix, parts)
    done = mixing.master(mix, sound.lufs, CEILING)
    if done is None:
        raise Wrong(f"{sound.id}: it makes no sound")
    out, gained, *_ = done
    return Made(out, landing(out, sound, clock), {name: part * np.float32(signal.gain(gained)) for name, part in parts.items()}, key, gained)


def centered(mix: np.ndarray) -> np.ndarray:
    """A mix whose lows are the same on both sides, and its low middle nearly so."""
    middle, side = (mix[0] + mix[1]) / 2, (mix[0] - mix[1]) / 2
    side = dsp.filtered(side[None], dsp.high_pass(MONO_UNDER, 6))
    side = effects.EFFECTS["shelf"](np.repeat(side, 2, axis=0), NARROWED, effects.Bench(words.Clock(1.0), np.random.default_rng(0)))[0]
    return np.stack([middle + side, middle - side]).astype(np.float32)


def looped(mix: np.ndarray, lead: int, length: int, over: int, bars: bool) -> np.ndarray:
    """A longer take as a loop without a seam."""
    if bars:
        out = mix[:, :length].copy()
        rest = mix[:, length : 2 * length]
        out[:, : rest.shape[1]] += rest
        return out
    out = mix[:, lead : lead + length].copy()
    over = min(over, length // 2, mix.shape[1] - lead - length)
    rise = dsp.fade(over)
    out[:, :over] = out[:, :over] * np.sqrt(rise) + mix[:, lead + length : lead + length + over] * np.sqrt(rise[::-1])
    return out


def ended(mix: np.ndarray, parts: dict[str, np.ndarray]) -> tuple[np.ndarray, dict[str, np.ndarray]]:
    """A mix and its parts cut where the tail is over, and faded there."""
    span = RATE // 50
    rows = mix[:, : mix.shape[1] // span * span].reshape(2, -1, span)
    levels = 10 * np.log10(np.square(rows, dtype=np.float64).mean(axis=(0, 2)) + 1e-14)
    heard = np.flatnonzero(levels > levels.max() + SILENT)
    end = min(mix.shape[1], (int(heard[-1]) + 6) * span) if len(heard) else mix.shape[1]
    curve = np.ones(end, np.float32)
    if end == mix.shape[1]:
        fade = min(end // 3, round(HUSH * RATE))
        curve[end - fade :] = signal.gain(np.linspace(0, SILENT, fade))
    last = min(end // 4, RATE // 10)
    curve[end - last :] *= dsp.fade(last)[::-1]
    first = RATE // 1000
    curve[:first] *= dsp.fade(first)
    return mix[:, :end] * curve, {name: part[:, :end] * curve for name, part in parts.items()}


def landing(mix: np.ndarray, sound: book.Sound, clock: words.Clock) -> float:
    """The second that belongs on the cut, read from what came out."""
    said = clock.at(sound.at)
    if sound.lands in ("end", "start"):
        return min(said, mix.shape[1] / RATE)
    if sound.lands == "peak":
        first = max(0, round((said - 0.6) * RATE))
        return (first + signal.loudest(mix[:, first : round((said + 0.6) * RATE) + 1])[1]) / RATE
    return _struck(mix, said)


def _struck(mix: np.ndarray, near: float) -> float:
    """Where the sound steps up the most within an eighth of a second of a moment, to the sample that is half as high."""
    step, around = RATE // 1000, 120
    start = round(near * RATE) - 2 * around * step
    piece = mix[:, max(0, start) : round(near * RATE) + 2 * around * step]
    piece = np.pad(np.abs(piece).max(axis=0), (max(0, -start), 0))
    levels = piece[: len(piece) // step * step].reshape(-1, step).max(axis=1)
    running = np.concatenate([[0.0], np.cumsum(levels)])
    places = np.arange(around, min(3 * around, len(levels) - 15))
    rises = running[places + 15] - 2 * running[places] + running[places - 15]
    place = int(places[np.argmax(rises)])
    window = piece[max(0, place - 15) * step : (place + 15) * step]
    low = float(piece[max(0, place - 30) * step : place * step].mean()) if place else 0.0
    return max(0.0, (start + max(0, place - 15) * step + int(np.argmax(window > low + 0.5 * (window.max() - low)))) / RATE)
