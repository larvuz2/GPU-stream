# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The parts made in code: a warm pad, a sub bass, a soft pulse, a tape's noise, and a riser.

Each is a function from one note to its sound in stereo, unscaled; `play` sets
every note to the loudness its velocity asks for, so a synth and a recorded
instrument at one velocity are close.

A tone is read from a table holding one cycle, built from only the harmonics
that fit under the half rate, so nothing aliases, at a phase that may wander.
What is random, a phase, a drift, a grain of noise, is drawn from the track's
own generator, so one seed makes one sound.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass

import numpy as np

from . import dsp
from .performance import REFERENCE_DB, Note

TABLE = 1 << 15


@dataclass(frozen=True)
class Synth:
    """One part made in code: what it is, its range, and the function that makes a note of it."""

    name: str
    about: str
    voice: Callable[[Note, np.random.Generator], np.ndarray]
    low: int = 0
    high: int = 127
    aliases: tuple[str, ...] = ()
    dynamics: float = 30.0
    family: str = "made in code"
    held: bool = True
    pitched: bool = True
    """Whether its notes are heard as notes, which can be in or out of tune with others."""
    hits: dict[str, int] | None = None
    """For a part with no pitch, the one name its notes take."""

    def play(self, notes: list[Note], length: int, random: np.random.Generator) -> np.ndarray:
        """Every note of a track, in one stereo sound of `length` samples."""
        out = np.zeros((2, length), np.float32)
        for note in notes:
            sound = self.voice(note, random)
            loudest = dsp.lufs(dsp.weighted_power(sound, dsp.RATE, 0.4, 0.05).max())
            sound *= np.float32(dsp.gain(REFERENCE_DB + self.dynamics * np.log10(note.velocity / 127) - loudest))
            start = round(note.start * dsp.RATE)
            end = min(length, start + sound.shape[1])
            if end > start:
                out[:, start:end] += sound[:, : end - start]
        return out


def _table(harmonics: np.ndarray) -> np.ndarray:
    """One cycle of a tone from its harmonics' amplitudes, the first being the pitch itself."""
    spectrum = np.zeros(TABLE // 2 + 1, np.complex128)
    spectrum[1 : len(harmonics) + 1] = -0.5j * TABLE * harmonics
    return np.fft.irfft(spectrum, TABLE).astype(np.float32)


def _read(table: np.ndarray, phase: np.ndarray) -> np.ndarray:
    """A table at each phase, counted in cycles. The table is long enough for its nearest entry to do."""
    return table[(phase * TABLE).astype(np.int64) & (TABLE - 1)]


def _harmonics(hertz: float) -> np.ndarray:
    """The numbers of the harmonics of a pitch that are worth making: under 14 kHz, and at most 200."""
    return np.arange(1, max(2, min(200, int(14000 / hertz)) + 1))


def _shape(note: Note, attack: float, release: float, least: float = 0.0) -> np.ndarray:
    """A note's loudness over time: up in `attack`, held, and down in `release` after it is let go."""
    held = max(note.length, least)
    rise = min(attack, held * 0.6)
    length = int((held + release) * dsp.RATE)
    shape = np.ones(length, np.float32)
    up, down = int(rise * dsp.RATE), int(release * dsp.RATE)
    shape[:up] = dsp.fade(up)
    shape[length - down :] = dsp.fade(down)[::-1] ** 1.5
    return shape


def _wander(length: int, random: np.random.Generator, seconds: float) -> np.ndarray:
    """A slow random line around 0, within about 1 either way, a new way to go every `seconds`."""
    points = random.uniform(-1, 1, int(length / dsp.RATE / seconds) + 4)
    coarse = np.arange(0, length + 512, 512)
    at = coarse / coarse[-1] * (len(points) - 1.001)
    whole = at.astype(int)
    part = 0.5 - 0.5 * np.cos(np.pi * (at - whole))
    return np.interp(np.arange(length), coarse, points[whole] * (1 - part) + points[whole + 1] * part).astype(np.float32)


def _pad(note: Note, random: np.random.Generator) -> np.ndarray:
    """Six slightly detuned saws across the stereo field, their filter opening and closing slowly."""
    shape = _shape(note, 1.4, 2.2, 0.4)
    length = len(shape)
    time = np.arange(length) / dsp.RATE
    harmonics = _harmonics(note.hertz)
    bright = 1 + note.velocity / 127
    dark, light = (_table(1 / harmonics / (1 + (harmonics * note.hertz / cut) ** 2)) for cut in (420 * bright, 1500 * bright))
    lighter = light - dark
    opened = 0.35 + 0.3 * _wander(length, random, 4.0)
    out = np.zeros((2, length), np.float32)
    for cents, place in zip((-11, -6, -2, 3, 7, 12), (-0.9, 0.6, -0.3, 0.3, -0.6, 0.9)):
        # The drift is of the phase: a thousandth of a second to and back in some seconds is a cent or two
        drift = note.hertz * 0.0008 * _wander(length, random, 3.0)
        phase = random.uniform() + time * note.hertz * 2 ** (cents / 1200) + drift
        at = (phase * TABLE).astype(np.int64) & (TABLE - 1)
        voice = dark[at] + opened * lighter[at]
        for side, share in enumerate((1 - place, 1 + place)):
            out[side] += voice * np.float32(np.sqrt(share / 2))
    out += 0.7 * np.sin(2 * np.pi * note.hertz * time).astype(np.float32)
    return out * shape


def _sub(note: Note, random: np.random.Generator) -> np.ndarray:
    """A sine with a trace of its octave and fifth above, so a small speaker still says there is a bass."""
    shape = _shape(note, 0.02, 0.12)
    phase = np.arange(len(shape)) * note.hertz / dsp.RATE
    tone = np.sin(2 * np.pi * phase) + 0.12 * np.sin(4 * np.pi * phase) + 0.05 * np.sin(6 * np.pi * phase)
    return np.tile((tone * shape).astype(np.float32), (2, 1))


def _pulse(note: Note, random: np.random.Generator) -> np.ndarray:
    """A soft square that closes as it falls, for a repeated figure; each side a little out of tune with the other."""
    shape = _shape(note, 0.006, 0.18, 0.05)
    length = len(shape)
    time = np.arange(length) / dsp.RATE
    harmonics = _harmonics(note.hertz)
    square = np.sin(np.pi * harmonics * 0.42) / harmonics
    cut = 500 + 1800 * note.velocity / 127
    dark, light = (_table(square / (1 + (harmonics * note.hertz / c) ** 2)) for c in (cut * 0.6, cut * 2.5))
    closing = np.exp(-time / 0.12).astype(np.float32)
    out = np.empty((2, length), np.float32)
    start = random.uniform()
    for side, cents in enumerate((-3, 3)):
        phase = start + time * note.hertz * 2 ** (cents / 1200)
        out[side] = _read(dark, phase) * (1 - closing) + _read(light, phase) * closing
    return out * shape * (0.35 + 0.65 * np.exp(-time / 0.45)).astype(np.float32)


def _noise(length: int, random: np.random.Generator, slope: float) -> np.ndarray:
    """Stereo noise that falls by `slope` times 6 dB an octave, 1 being brown and 0.5 pink."""
    size = dsp.fft_size(length)
    f = np.fft.rfftfreq(size, 1 / dsp.RATE)
    spectrum = random.standard_normal((2, len(f))) + 1j * random.standard_normal((2, len(f)))
    out = np.fft.irfft(spectrum * (np.maximum(f, 30) / 1000) ** -slope * (f > 30), size)[:, :length]
    return (out / np.sqrt((out**2).mean())).astype(np.float32)


def _tape(note: Note, random: np.random.Generator) -> np.ndarray:
    """A tape running with nothing on it: soft hiss that breathes, a low rumble under it, and a few ticks."""
    shape = _shape(note, 1.5, 1.5, 0.5)
    length = len(shape)
    hiss = dsp.filtered(_noise(length, random, 0.5), lambda f: dsp.high_pass(300)(f) * dsp.low_pass(5200)(f))
    rumble = dsp.filtered(_noise(length, random, 1.0), lambda f: dsp.high_pass(45)(f) * dsp.low_pass(160)(f))
    ticks = np.zeros((2, length), np.float32)
    for at in random.uniform(0, length - 200, random.poisson(1.6 * length / dsp.RATE)).astype(int):
        ticks[:, at : at + 120] += random.exponential(1.2) * random.uniform(0.3, 1, (2, 1)) * (
            random.standard_normal(120) * np.exp(-np.arange(120) / 14)
        )
    ticks = dsp.filtered(ticks, lambda f: dsp.low_pass(3500)(f))
    return (hiss * (1 + 0.25 * _wander(length, random, 1.2)) + 0.35 * rumble + ticks) * shape


def _riser(note: Note, random: np.random.Generator) -> np.ndarray:
    """Noise and a tone that climb two octaves to the note's own pitch and stop with it."""
    length = max(int(note.length * dsp.RATE), dsp.RATE // 4)
    way = np.linspace(0, 1, length, dtype=np.float32)
    hertz = note.hertz * 2.0 ** (2 * way**1.5 - 2)
    phase = np.cumsum(hertz) / dsp.RATE
    harmonics = _harmonics(note.hertz)[:12]
    table = _table(1 / harmonics**1.6)
    tone = np.stack([_read(table, phase * 2 ** (cents / 1200)) for cents in (-6, 6)])
    # The noise climbs by crossing between bands, each an octave over the last
    noise = _noise(length, random, 0.5)
    place = 5 * way
    climbed = np.zeros_like(noise)
    for band in range(6):
        low = 250 * 2**band
        weight = np.clip(1 - np.abs(place - band), 0, 1)
        climbed += dsp.filtered(noise, lambda f, low=low: dsp.high_pass(low)(f) * dsp.low_pass(low * 2)(f)) * np.sqrt(weight)
    out = (0.5 * tone + 1.6 * climbed) * way**2.2
    end = min(length, int(0.02 * dsp.RATE))
    out[:, length - end :] *= dsp.fade(end)[::-1]
    return out.astype(np.float32)


SYNTHS = {
    synth.name: synth
    for synth in (
        Synth("warm pad", "a soft analog-style pad, slow to arrive and to leave", _pad, 24, 96, ("pad", "analog pad", "synth pad")),
        Synth("sub bass", "a deep sine bass, felt more than heard", _sub, 21, 55, ("sub", "sine bass")),
        Synth("soft pulse", "a round plucked synth for a repeated figure", _pulse, 28, 96, ("pulse", "synth pulse", "pluck synth")),
        Synth("tape noise", "tape hiss, rumble, and ticks under a piece; its notes are `noise`", _tape, aliases=("noise", "texture", "tape", "tape hiss"), hits={"noise": 60}, pitched=False),
        Synth("riser", "a climb of noise and tone into the note's end, at the note's pitch", _riser, 36, 96, ("sweep", "build", "uplifter"), pitched=False),
    )
}  # fmt: skip
"""Every part made in code, by its name."""
