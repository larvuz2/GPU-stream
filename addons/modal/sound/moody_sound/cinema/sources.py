# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""What a layer begins as: notes an instrument plays, a recording, a tone, or noise, always stereo at 48 kHz.

An instrument is one `moody-sound instruments` finds, a patch of our own
(`patches.toml`, a plug-in as it opens with what is set), or, where its name
begins with `gm`, a sound of the score player's sound font. Its notes come a
little apart, and a little louder and softer, when the layer is `loose`: a
section never starts as one. A key that is struck again is let go first, since
a player who is told to stop a note would stop the second one as well.

A tone is a sine whose pitch glides evenly in half steps, with a little of its
second and third harmonic, which is how it is still heard where a speaker has
no 40 Hz. Noise is drawn apart for each side, and partly the same in both, so
that it is wide and still there in mono.

With `MOODY_CINEMA_CACHE` naming a folder, what the plug-ins made is kept and
used again, for work on many recipes.
"""

from __future__ import annotations

import hashlib
import os
from functools import lru_cache
from pathlib import Path

import numpy as np

from moody_sound.cinema import book, signal, words
from moody_sound.cinema.signal import RATE, dsp
from moody_sound.cinema.words import Clock
from moody_sound.cli import Wrong
from moody_sound.libraries import index, places, render
from moody_sound.libraries.moves import Move

BOTH = 0.45
"""How much of a noise's power both sides share."""
COLORS = {"white": 0.0, "pink": -0.5, "brown": -1.0, "blue": 0.5}
"""Each noise's slope: the power of frequency its amplitude goes with."""


def read(path: Path) -> np.ndarray:
    """A recording, as stereo at 48 kHz."""
    from pedalboard.io import AudioFile

    try:
        with AudioFile(str(path)) as file:
            sound, rate = file.read(file.frames), int(file.samplerate)
    except (OSError, ValueError) as problem:
        raise Wrong(f"{path} cannot be read: {problem}") from problem
    sound = np.repeat(sound, 2, axis=0) if sound.shape[0] == 1 else sound[:2]
    return sound if rate == RATE else dsp.resampled(sound, RATE / rate)


def sample(name: str) -> np.ndarray:
    """A recording by its name in `instruments/samples.txt`, or, as `recorded/...`, one of the score player's."""
    folder = places.RECORDED if name.startswith("recorded/") else places.sfz() / "moody" / "samples"
    path = folder / (name.removeprefix("recorded/") if name.startswith("recorded/") else f"{name}.flac")
    return read(path)


def noise(color: str, length: int, random: np.random.Generator) -> np.ndarray:
    """Noise of a color.

    Raises:
        ValueError: The color is not known.
    """
    if color not in COLORS:
        raise ValueError(f"there is no {color} noise; it is {', '.join(COLORS)}")
    size = dsp.fft_size(length)
    drawn = random.standard_normal((3, size)).astype(np.float32)
    sides = np.sqrt(1 - BOTH) * drawn[:2] + np.sqrt(BOTH) * drawn[2]
    f = np.maximum(np.fft.rfftfreq(size, 1 / RATE), 20.0)
    return np.fft.irfft(np.fft.rfft(sides, size) * (f / 1000) ** COLORS[color], size)[:, :length].astype(np.float32) * np.float32(0.1)


def tone(path: words.Value, clock: Clock, length: int, half_steps: int, harmonics: tuple[float, float] = (0.12, 0.05)) -> np.ndarray:
    """A sine that glides along a path in hertz."""
    times = np.arange(length) / RATE
    points = path.points if isinstance(path, words.Path) else ((0.0, float(path)),)
    along = np.interp(times, [clock.at(at) for at, _ in points], [np.log2(hertz) for _, hertz in points])
    turned = 2 * np.pi * np.cumsum(2 ** (along + half_steps / 12)) / RATE
    wave = np.sin(turned) + harmonics[0] * np.sin(2 * turned) + harmonics[1] * np.sin(3 * turned)
    return np.repeat((0.2 * wave).astype(np.float32)[None], 2, axis=0)


@lru_cache(maxsize=1)
def _font() -> object:
    from scorekit.library import Library

    return Library()


def _in_range(key: int, low: int, high: int) -> int:
    """A key, moved by octaves into what an instrument has."""
    while key < low:
        key += 12
    while key > high:
        key -= 12
    return key


def _performed(layer: book.Layer, clock: Clock, half_steps: int, hold: float, random: np.random.Generator, beats: int) -> list[tuple[float, int, float, int]]:
    """The notes of a layer as they are played: second, key, seconds, and how hard.

    Where the clip is bent or sped up afterwards, which makes it run faster or
    slower, they are played as much later and longer as it takes for them to
    come out where they are written. Before a stretch or a cloud of grains the
    notes are material, and stay.
    """
    found = []
    material = any(made.name in ("stretch", "grain") for made in layer.make)
    pace = 2 ** (sum(made.number(0, "by", 0.0) for made in layer.make if made.name == "speed" and not material) / 12)
    bend = next((made.given[0] for made in layer.make if made.name == "bend" and made.given and isinstance(made.given[0], words.Path)), None)
    for note in words.notes(layer.notes, 0 if layer.fixed else half_steps, beats):
        late, off = (abs(random.normal(0, 0.018)), random.normal(0, 4)) if layer.loose else (0.0, 0.0)
        start, length = clock.at(note.at) + late, clock.length(note.at, note.seconds) * 2**hold
        if bend is not None:
            start, end = _before(bend, clock, start), _before(bend, clock, start + length)
            length = end - start
        start, length = start * pace, length * pace
        found.append((start, note.key, length, int(np.clip(round(note.velocity + off), 1, 127))))
    return found


def _before(bend: words.Path, clock: Clock, second: float) -> float:
    """The second of a clip that is heard at a second of it once it is bent."""
    along = np.linspace(0, second, 400)
    speeds = 2 ** (bend.read(clock, along) / 12)
    return float(np.trapezoid(speeds, along))


def play(layer: book.Layer, clock: Clock, seconds: float, half_steps: int, hold: float, random: np.random.Generator, beats: int = 4, turned: dict[str, float] | None = None) -> np.ndarray:
    """What a layer's instrument plays.

    Raises:
        Wrong: There is no such instrument, or it refuses.
    """
    notes = _performed(layer, clock, half_steps, hold, random, beats)
    if layer.source == "play" and str(layer.what).startswith("gm "):
        return _from_font(str(layer.what), notes, seconds, random)
    settings: dict[str, str | float] = dict(layer.set)
    if layer.source == "patch":
        patch = book.patches()[layer.what]
        entry, settings = index.instrument(patch["plugin"]), {**patch["set"], **settings}
    else:
        entry = index.instrument(str(layer.what))
    for name, by in (turned or {}).items():
        settings[name] = float(settings.get(name, 0)) + by
    events: list[tuple[bytes, float]] = []
    again: dict[int, float] = {}
    for at, key, length, velocity in sorted(notes, reverse=True):
        key = _in_range(key, entry.low, entry.high)
        end = min(at + max(0.02, length), again.get(key, 1e9) - 0.005)
        again[key] = at
        events += [(bytes([0x90, key, velocity]), at), (bytes([0x80, key, 0]), max(end, at + 0.005))]
    events.sort(key=lambda event: event[1])
    lanes = [Move(name, [clock.at(at) for at, _ in path.points], [to for _, to in path.points]) for name, path in layer.move.items()]
    seed = int(random.integers(1 << 20))
    return _kept((entry.name, entry.plugin, entry.file, events, seconds, settings, [(lane.parameter, lane.times, lane.values) for lane in lanes], seed), lambda: render.play(entry, events, seconds, settings, lanes, seed).sound)


def _kept(what: tuple[object, ...], make: object) -> np.ndarray:
    """What was made before of the same, where a folder to keep it in is named."""
    folder = os.environ.get("MOODY_CINEMA_CACHE")
    if not folder:
        return make()  # type: ignore[operator]
    path = Path(folder) / f"{hashlib.sha256(repr(what).encode()).hexdigest()[:32]}.npy"
    if path.is_file():
        return np.load(path)
    made = make()  # type: ignore[operator]
    path.parent.mkdir(parents=True, exist_ok=True)
    part = path.with_suffix(f".{os.getpid()}.part.npy")
    np.save(part, made)
    part.replace(path)
    return made


def _from_font(name: str, notes: list[tuple[float, int, float, int]], seconds: float, random: np.random.Generator) -> np.ndarray:
    """A part of the score player's sound font."""
    from scorekit import player
    from scorekit.performance import Note

    made = _font().find(name)  # type: ignore[attr-defined]
    if made is None:
        raise Wrong(f'there is no sound font instrument "{name}"')
    played = [Note(at, length, _in_range(key, made.low, made.high), velocity) for at, key, length, velocity in notes]
    return player.play(made, played, round(seconds * RATE), random)


def begin(layer: book.Layer, clock: Clock, length: int, half_steps: int, hold: float, random: np.random.Generator, beats: int, turned: dict[str, float], others: dict[str, np.ndarray]) -> np.ndarray:
    """The clip a layer begins as.

    Args:
        layer: The layer.
        clock: How the recipe's seconds are read.
        length: The samples of the whole sound.
        half_steps: How far it is from the key it is written in.
        hold: Octaves its notes are longer by.
        random: What is drawn by lot.
        beats: How many beats a bar has, where the recipe is counted in them.
        turned: What its settings add to the instrument's parameters.
        others: The layers that are finished, for one made of another.
    """
    if layer.source in ("play", "patch"):
        bent = bool(layer.make)
        seconds = max(at + held for at, _, held, _ in _performed(layer, clock, half_steps, hold, np.random.default_rng(0), beats)) + layer.ring if bent else length / RATE
        return signal.fitted(play(layer, clock, seconds, half_steps, hold, random, beats, turned), round(seconds * RATE))
    if layer.source == "sample":
        names = [layer.what] if isinstance(layer.what, str) else list(layer.what)
        return sample(names[int(random.integers(len(names)))])
    if layer.source == "tone":
        path = words.path(layer.what) if isinstance(layer.what, str) else float(layer.what)
        return tone(path, clock, length, 0 if layer.fixed else half_steps)
    if layer.source == "noise":
        return noise(str(layer.what), length, random)
    if layer.what not in others:
        raise ValueError(f"{layer.name} is made of {layer.what}, which has to come before it")
    return others[layer.what]
