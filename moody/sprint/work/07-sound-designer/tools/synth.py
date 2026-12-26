# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Instruments and effects made in code: every sound here is arithmetic, so no recording needs a credit.

A sound is a float array of shape (samples, 2) at `RATE`. An instrument takes a length in seconds and returns
one note, with a tail past that length where it rings. `place` adds a sound onto a bus at a time. Noise comes
from a seeded generator, so a render repeats sample for sample.
"""

from __future__ import annotations

import numpy as np
import soundfile
from pedalboard import HighpassFilter, LadderFilter, LowpassFilter, Pedalboard, Reverb

RATE = 48_000


def seconds(length: float) -> np.ndarray:
    """The time of every sample of a sound `length` seconds long."""
    return np.arange(round(length * RATE)) / RATE


def hz(note: str) -> float:
    """The pitch of a note name such as `D2` or `F#4`."""
    step = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}[note[0]] + note.count("#") - note[1:].count("b")
    return 440.0 * 2 ** ((step + 12 * (int(note[-1]) + 1) - 69) / 12)


def stereo(mono: np.ndarray, pan: float = 0.0) -> np.ndarray:
    """A mono sound on two channels, `pan` from -1 (left) to 1 (right) at equal power."""
    angle = (pan + 1) * np.pi / 4
    return np.stack([mono * np.cos(angle), mono * np.sin(angle)], axis=1) * np.sqrt(2)


def envelope(length: float, attack: float, release: float, decay: float = 0.0) -> np.ndarray:
    """A note's level: a ramp up, an exponential decay of time constant `decay` if given, and a ramp down at its end."""
    t = seconds(length)
    level = np.minimum(1.0, t / max(attack, 1e-4)) * np.minimum(1.0, (length - t) / max(release, 1e-4))
    return level * np.exp(-t / decay) if decay else level


def filtered(sound: np.ndarray, *plugins: object) -> np.ndarray:
    """The sound through a chain of Pedalboard plugins, its length kept."""
    return Pedalboard(list(plugins))(sound.astype(np.float32), RATE, reset=True).astype(np.float64)


def room(sound: np.ndarray, size: float, wet: float, damping: float = 0.5) -> np.ndarray:
    """A shared reverb over a bus, its lows cut so the tail does not cover the bass."""
    tail = filtered(sound, Reverb(room_size=size, damping=damping, wet_level=1.0, dry_level=0.0, width=1.0))
    return sound + wet * filtered(tail, HighpassFilter(220), LowpassFilter(7000))


def place(bus: np.ndarray, sound: np.ndarray, at: float, gain: float = 1.0) -> None:
    """Adds a sound onto a bus from the time `at`, dropping what falls past either end."""
    start = round(at * RATE)
    skip = max(0, -start)
    start = max(0, start)
    stop = min(len(bus), start + len(sound) - skip)
    if stop > start:
        bus[start:stop] += gain * sound[skip : skip + stop - start]


def write(file: object, sound: np.ndarray) -> None:
    """Writes a sound at the mix's rate, in floating point so that nothing clips before the master."""
    soundfile.write(file, sound, RATE, subtype="FLOAT")


def sine(frequency: np.ndarray | float, t: np.ndarray) -> np.ndarray:
    """A sine whose frequency may move from sample to sample."""
    return np.sin(2 * np.pi * np.cumsum(np.broadcast_to(frequency, t.shape)) / RATE)


def saw(frequency: np.ndarray | float, t: np.ndarray, phase: float = 0.0) -> np.ndarray:
    """A band-limited sawtooth (PolyBLEP), its frequency free to move."""
    step = np.broadcast_to(frequency, t.shape) / RATE
    cycle = (np.cumsum(step) + phase) % 1.0
    out = 2 * cycle - 1
    low, high = cycle < step, cycle > 1 - step
    x = cycle[low] / step[low]
    out[low] -= x + x - x * x - 1
    x = (cycle[high] - 1) / step[high]
    out[high] -= x * x + x + x + 1
    return out


def kick(punch: float = 1.0, length: float = 0.45) -> np.ndarray:
    """An electronic kick: a sine falling from 160 Hz to 48 Hz with a click, driven by `punch`."""
    t = seconds(length)
    body = sine(48 + 112 * np.exp(-t / 0.028), t) * envelope(length, 0.001, 0.05, 0.19)
    body[:96] += 0.5 * np.random.default_rng(1).standard_normal(96) * np.linspace(1, 0, 96)
    return stereo(np.tanh(body * (1 + punch)) * 0.8)


def boom(pitch: float = 55.0, length: float = 1.8, seed: int = 2) -> np.ndarray:
    """A large skin drum: a low membrane mode pair under a short burst of stick noise."""
    t = seconds(length)
    skin = sine(pitch * (1 + 0.5 * np.exp(-t / 0.04)), t) + 0.45 * sine(pitch * 1.59, t) * np.exp(-t / 0.2)
    skin *= envelope(length, 0.002, 0.2, 0.55)
    stick = filtered(np.random.default_rng(seed).standard_normal(len(t)) * np.exp(-t / 0.035), LowpassFilter(900))
    return stereo(np.tanh(1.6 * (skin + 0.8 * stick)) * 0.7)


def clap(seed: int = 3) -> np.ndarray:
    """A clap: three quick noise bursts and their tail, band-limited."""
    t = seconds(0.3)
    bursts = sum(np.where(t >= d, np.exp(-(t - d) / 0.006), 0) for d in (0.0, 0.011, 0.023))
    level = bursts + 0.5 * np.where(t >= 0.023, np.exp(-(t - 0.023) / 0.08), 0)
    noise = np.random.default_rng(seed).standard_normal((len(t), 2)) * level[:, None]
    return filtered(noise, HighpassFilter(900), LowpassFilter(6500)) * 0.4


def hat(decay: float = 0.03, seed: int = 4) -> np.ndarray:
    """A hi-hat: high-passed noise, closed or open by `decay`."""
    t = seconds(decay * 6)
    noise = np.random.default_rng(seed).standard_normal(len(t)) * np.exp(-t / decay)
    return filtered(stereo(noise), HighpassFilter(8000), HighpassFilter(8000)) * 0.35


def sub(pitch: float, length: float, attack: float = 0.02, release: float = 0.2) -> np.ndarray:
    """A deep bass: a sine with a little second and third harmonic so a phone speaker still carries it."""
    t = seconds(length)
    wave = sine(pitch, t) + 0.25 * sine(pitch * 2, t) + 0.12 * sine(pitch * 3, t)
    return stereo(np.tanh(1.3 * wave) * envelope(length, attack, release) * 0.6)


def acid(pitch: float, length: float, cutoff: float, resonance: float = 0.75) -> np.ndarray:
    """A hard synth bass: saws through a driven resonant ladder filter."""
    t = seconds(length)
    wave = 0.6 * saw(pitch, t) + 0.4 * saw(pitch * 1.008, t, 0.3)
    out = filtered(wave, LadderFilter(mode=LadderFilter.Mode.LPF24, cutoff_hz=cutoff, resonance=resonance, drive=3.0))
    return stereo(out * envelope(length, 0.003, 0.02, 0.25))


def pad(pitch: float, length: float, attack: float, release: float, cutoff: float = 2200) -> np.ndarray:
    """A wide soft chord voice: detuned saws, a different pair in each ear, low-passed."""
    t = seconds(length)
    sides = [sum(saw(pitch * d, t, p) for d, p in pairs) / 3 for pairs in (
        ((0.996, 0.1), (1.0, 0.5), (1.005, 0.8)), ((0.994, 0.7), (1.001, 0.2), (1.006, 0.4)))]
    wide = filtered(np.stack(sides, axis=1), LowpassFilter(cutoff), LowpassFilter(cutoff))
    return wide * envelope(length, attack, release)[:, None]


def horn(pitch: float, length: float, attack: float = 0.18) -> np.ndarray:
    """A broad brass-like line: saws whose brightness opens with the note, with late vibrato."""
    t = seconds(length)
    vibrato = 1 + 0.005 * np.sin(2 * np.pi * 5 * t) * np.clip((t - 0.5) * 2, 0, 1)
    wave = 0.5 * (saw(pitch * vibrato, t) + saw(pitch * 1.004 * vibrato, t, 0.4))
    dull = filtered(wave, LowpassFilter(pitch * 2.5), LowpassFilter(pitch * 4))
    bright = filtered(wave, LowpassFilter(pitch * 9))
    opened = np.clip(t / (attack * 3), 0, 1) * 0.45
    return stereo((dull * (1 - opened) + bright * opened) * envelope(length, attack, 0.35))


def bell(pitch: float, length: float = 3.5, pan: float = 0.0) -> np.ndarray:
    """A soft mallet bell: a few inharmonic partials, the higher ones dying first."""
    t = seconds(length)
    partials = ((1.0, 1.0, 1.4), (2.0, 0.28, 0.8), (3.01, 0.16, 0.45), (5.43, 0.06, 0.18))
    wave = sum(a * sine(pitch * r, t) * np.exp(-t / d) for r, a, d in partials)
    return stereo(wave * envelope(length, 0.006, 0.2) * 0.5, pan)


def pluck(pitch: float, length: float = 3.0, pan: float = 0.0, seed: int = 5) -> np.ndarray:
    """A plucked string by the Karplus-Strong loop, tuned between samples by a first-order all-pass."""
    period = RATE / pitch - 0.5
    size = int(period - 0.1)
    fraction = period - size
    coefficient = (1 - fraction) / (1 + fraction)
    line = np.random.default_rng(seed).uniform(-1, 1, size)
    line = 0.5 * (line + np.roll(line, 1))
    line -= line.mean()
    out = np.zeros(round(length * RATE))
    damping = 0.001 ** (1 / (pitch * length * 1.3))
    index, last, previous = 0, 0.0, 0.0
    for n in range(len(out)):
        value = line[index]
        out[n] = value
        mean = damping * 0.5 * (value + last)
        last = value
        passed = coefficient * mean + previous
        previous = mean - coefficient * passed
        line[index] = passed
        index = (index + 1) % size
    return stereo(out * envelope(length, 0.001, 0.3), pan)


def voice(notes: list[tuple[float, float, float, str]], length: float) -> np.ndarray:
    """A sung line without words: one glottal source through moving vowel formants.

    `notes` are (start, length, pitch, vowel). The pitch glides between notes that touch, vibrato arrives late in
    each note, and the formants cross-fade from vowel to vowel, which is what makes it read as a voice.
    """
    t = seconds(length)
    vowels = {"a": (800, 1150, 2900), "o": (450, 800, 2830), "u": (325, 700, 2530), "e": (400, 1700, 2600)}
    pitch, level, age = np.zeros_like(t), np.zeros_like(t), np.zeros_like(t)
    formant = np.zeros((len(t), 3))
    for start, held, frequency, vowel in notes:
        span = (t >= start) & (t < start + held)
        pitch[span] = frequency
        formant[span] = vowels[vowel]
        age[span] = t[span] - start
        level[span] = np.minimum(1, (t[span] - start) / 0.12) * np.minimum(1, (start + held - t[span]) / 0.25)
    sung = pitch > 0
    pitch = np.interp(t, t[sung], pitch[sung])
    formant = np.stack([np.interp(t, t[sung], formant[sung, i]) for i in range(3)], axis=1)
    glide = np.ones(round(0.07 * RATE)) / round(0.07 * RATE)
    pitch = np.convolve(np.pad(pitch, len(glide), mode="edge"), glide, mode="same")[len(glide) : -len(glide)]
    pitch *= 1 + 0.012 * np.sin(2 * np.pi * 5.4 * t) * np.clip((age - 0.35) * 2.5, 0, 1)
    breath = np.random.default_rng(6).standard_normal(len(t))
    source = filtered(saw(pitch, t) + 0.05 * breath, LowpassFilter(1800))
    out = np.zeros_like(t)
    block = 256
    states = np.zeros((3, 2))
    for begin in range(0, len(t), block):
        chunk = source[begin : begin + block]
        for i, (gain, width) in enumerate(((1.0, 90), (0.55, 110), (0.2, 160))):
            r = np.exp(-np.pi * width / RATE)
            a1, a2 = -2 * r * np.cos(2 * np.pi * formant[begin, i] / RATE), r * r
            y1, y2 = states[i]
            for n, x in enumerate(chunk):
                y = (1 - r) * x - a1 * y1 - a2 * y2
                y2, y1 = y1, y
                out[begin + n] += gain * y
            states[i] = y1, y2
    # A pitch that sits on a formant rings far louder than one between them, so each note is brought to one level.
    gain = np.zeros_like(t)
    for start, held, _, _ in notes:
        span = (t >= start) & (t < start + held)
        gain[span] = 1 / np.sqrt(np.mean(out[span] ** 2))
    gain = np.interp(t, t[gain > 0], gain[gain > 0])
    out *= level * np.convolve(gain, glide, mode="same")
    return stereo(out / np.max(np.abs(out)) * 0.7)


def whoosh(length: float = 0.7, seed: int = 7) -> np.ndarray:
    """A pass-by: noise whose band climbs and falls, loudest at its middle, moving left to right."""
    t = seconds(length)
    noise = np.random.default_rng(seed).standard_normal(len(t))
    shape = np.sin(np.pi * t / length) ** 2
    dark, bright = filtered(noise, LowpassFilter(700)), filtered(noise, LowpassFilter(5000), HighpassFilter(600))
    wave = (dark * (1 - shape) + bright * shape) * shape
    pan = np.linspace(-0.8, 0.8, len(t))
    angle = (pan + 1) * np.pi / 4
    return np.stack([wave * np.cos(angle), wave * np.sin(angle)], axis=1) * 0.5


def rise(pitch: float, length: float, seed: int = 8) -> np.ndarray:
    """A climb of noise and tone that stops dead at its end."""
    t = seconds(length)
    ramp = (t / length) ** 2.5
    noise = filtered(np.random.default_rng(seed).standard_normal(len(t)), HighpassFilter(1500))
    tone = saw(pitch * 2 ** (2 * t / length), t)
    return stereo((0.25 * noise + 0.2 * filtered(tone, LowpassFilter(4000))) * ramp * envelope(length, 0.01, 0.008))


def tick(seed: int = 9) -> np.ndarray:
    """A small dry click for a cursor, a key, or a counter."""
    t = seconds(0.04)
    noise = np.random.default_rng(seed).standard_normal(len(t)) * np.exp(-t / 0.003)
    return filtered(stereo(noise + sine(2200, t) * np.exp(-t / 0.006)), HighpassFilter(1200)) * 0.4


# Effects a cue sheet can name, each with the time inside it that lands on the picture.
EFFECTS = {
    "whoosh": (whoosh, 0.35),
    "hit": (boom, 0.0),
    "tick": (tick, 0.0),
    "stamp": (lambda: boom(110, 0.25), 0.0),
    "rise": (lambda: rise(220, 1.5), 1.5),
    "bell": (lambda: bell(hz("D5")), 0.0),
}
