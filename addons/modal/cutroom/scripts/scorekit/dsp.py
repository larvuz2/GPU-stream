# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The signal arithmetic a score is played and mixed with, all of it NumPy: resampling, filters, loudness, and peaks.

Sound is a float32 array of shape (channels, samples), full scale at 1.

Everything that filters or resamples does so in one transform of the whole
sound. A score is rendered ahead of time, so nothing here has to work in
blocks, and a note's pitch, its tone, and the conversion to 48 kHz are then
one multiplication between a forward and an inverse FFT: exact in tuning,
free of aliasing, and quicker than a sampler's per-sample interpolation. The
sizes are products of primes up to 11, which NumPy transforms fastest.

Loudness is ITU-R BS.1770-4's: K-weighting, 400 ms blocks a quarter apart, an
absolute gate at -70 and a relative one 10 below what passes it. The
K-weighting is the standard's two filters evaluated on the FFT's own
frequencies.
"""

from __future__ import annotations

from bisect import bisect_left
from collections.abc import Callable, Iterator
from functools import lru_cache

import numpy as np

RATE = 48000
SILENCE_DB = -120.0
"""What a level of nothing is called."""
PIECE = 30
"""The most seconds of a sound a filter transforms at once."""
Response = Callable[[np.ndarray], np.ndarray]
"""A filter as its response at each frequency in hertz, real or complex."""


@lru_cache(maxsize=1)
def smooth_sizes() -> list[int]:
    """Every product of primes up to 11, itself up to 2^26, in order: the lengths an FFT is quickest at."""
    top = 1 << 26
    sizes = [1]
    for prime in (2, 3, 5, 7, 11):
        grown = sizes
        while grown:
            grown = [size * prime for size in grown if size * prime <= top]
            sizes = sizes + grown
    return sorted(sizes)


def fft_size(length: int) -> int:
    """The smallest quick FFT length that holds `length` samples."""
    sizes = smooth_sizes()
    return sizes[bisect_left(sizes, max(length, 2))]


def db(ratio: float | np.ndarray) -> float | np.ndarray:
    """An amplitude in decibels, with nothing at `SILENCE_DB`."""
    return 20 * np.log10(np.maximum(ratio, 10 ** (SILENCE_DB / 20)))


def gain(decibels: float | np.ndarray) -> float | np.ndarray:
    """Decibels as an amplitude."""
    return 10 ** (np.asarray(decibels) / 20)


def low_pass(cut: float, order: int = 2) -> Response:
    """A Butterworth low pass at `cut` hertz with the phase of the real circuit, so nothing sounds before its cause."""
    return lambda f: 1 / _butterworth(1j * f / cut, order)


def high_pass(cut: float, order: int = 2) -> Response:
    """A Butterworth high pass at `cut` hertz, likewise."""
    return lambda f: 1 / _butterworth(cut / (1j * np.maximum(f, 1e-6)), order)


def _butterworth(s: np.ndarray, order: int) -> np.ndarray:
    """The Butterworth polynomial of an order at the normalized complex frequency `s`."""
    value = s + 1 if order % 2 else np.ones_like(s)
    for k in range(order // 2):
        value = value * (s * s + 2 * np.sin(np.pi * (2 * k + 1) / (2 * order)) * s + 1)
    return value


def filtered(sound: np.ndarray, response: Response, rate: int = RATE) -> np.ndarray:
    """A sound through a filter, at its own length."""
    out = np.empty(sound.shape, np.float32)
    for piece, kept, place, size in _pieces(sound, rate):
        spectrum = np.fft.rfft(piece, size)
        spectrum = spectrum * response(np.fft.rfftfreq(size, 1 / rate)).astype(spectrum.dtype)
        out[..., place] = np.fft.irfft(spectrum, size)[..., kept]
    return out


def _pieces(sound: np.ndarray, rate: int) -> Iterator[tuple[np.ndarray, slice, slice, int]]:
    """A sound as the stretches it is transformed in, so that a long one takes no more memory than a short one.

    Each comes with the half second on either side of it, so that what a
    filter spreads across its ends is as it would be in the whole; then where
    in it the stretch itself is, where that goes in the whole, and an FFT
    length with a fifth of a second to spare for the filter to ring into.
    """
    length, step = sound.shape[-1], PIECE * rate
    for start in range(0, length, step):
        first, end = max(0, start - rate // 2), min(length, start + step)
        piece = sound[..., first : end + rate // 2]
        yield piece, slice(start - first, end - first), slice(start, end), fft_size(piece.shape[-1] + rate // 5)


@lru_cache(maxsize=4096)
def _resampling(length: int, ratio: float) -> tuple[int, int]:
    """The two FFT lengths that resample at least `length` samples by `ratio`, within a cent or so and mostly within a quarter."""
    sizes = smooth_sizes()
    best = (float("inf"), 0, 0)
    start = bisect_left(sizes, length)
    for size in sizes[start : start + 90]:
        wanted = size * ratio
        at = bisect_left(sizes, wanted)
        for out in sizes[max(0, at - 1) : at + 1]:
            off = abs(np.log2(out / wanted)) * 1200
            if off < best[0]:
                best = (off, size, out)
        if best[0] < 0.25:
            break
    return best[1], best[2]


def resampled(sound: np.ndarray, ratio: float, response: Response | None = None) -> np.ndarray:
    """A sound with `ratio` samples for each of its own, through a filter given in the hertz of the 48 kHz result.

    Fewer samples played at one rate are a higher pitch, so this is how a
    recording is played at another note, as well as how it is brought to
    48 kHz. What would pass the new half rate is left out, so nothing aliases.
    """
    length = sound.shape[-1]
    size, out = _resampling(length + 2048, ratio)
    spectrum = np.fft.rfft(sound, size)
    kept = min(size, out) // 2 + 1
    moved = np.zeros((*sound.shape[:-1], out // 2 + 1), spectrum.dtype)
    moved[..., :kept] = spectrum[..., :kept] * (out / size)
    if response is not None:
        moved *= response(np.fft.rfftfreq(out, 1 / RATE))
    return np.fft.irfft(moved, out)[..., : int(np.ceil(length * ratio))].astype(np.float32)


def k_weighting(f: np.ndarray) -> np.ndarray:
    """The power response of BS.1770's K-weighting, its two biquads at 48 kHz, at each frequency."""
    z = np.exp(-2j * np.pi * np.minimum(f, RATE / 2) / RATE)
    shelf = (1.53512485958697 - 2.69169618940638 * z + 1.19839281085285 * z * z) / (
        1 - 1.69065929318241 * z + 0.73248077421585 * z * z
    )
    cut = (1 - 2 * z + z * z) / (1 - 1.99004745483398 * z + 0.99007225036621 * z * z)
    return np.abs(shelf * cut)


def weighted_power(sound: np.ndarray, rate: int, window: float, hop: float) -> np.ndarray:
    """The K-weighted power, summed over the channels, of each `window` seconds of a sound, `hop` seconds apart."""
    length = sound.shape[-1]
    power = np.empty(length, np.float32)
    for piece, kept, place, size in _pieces(sound, rate):
        spectrum = np.fft.rfft(piece, size) * k_weighting(np.fft.rfftfreq(size, 1 / rate)).astype(np.float32)
        power[place] = (np.fft.irfft(spectrum, size)[..., kept] ** 2).sum(0)
    total = np.concatenate([[0.0], np.cumsum(power, dtype=np.float64)])
    span = min(int(window * rate), length)
    starts = np.arange(0, length - span + 1, max(1, int(hop * rate)))
    return np.maximum(total[starts + span] - total[starts], 0) / max(span, 1)


def lufs(power: float | np.ndarray) -> float | np.ndarray:
    """K-weighted power as loudness."""
    return -0.691 + 10 * np.log10(np.maximum(power, 1e-12))


def loudness(sound: np.ndarray) -> float | None:
    """The integrated loudness of a 48 kHz sound in LUFS, or nothing where all of it is under the -70 gate."""
    blocks = weighted_power(sound, RATE, 0.4, 0.1)
    loud = blocks[lufs(blocks) > -70]
    if not len(loud):
        return None
    kept = loud[lufs(loud) > lufs(loud.mean()) - 10]
    return float(lufs(kept.mean()))


def true_peaks(sound: np.ndarray) -> np.ndarray:
    """The highest level any channel reaches in each sample period, read at four times the rate, as BS.1770's peak meter does.

    A quarter of a minute is transformed at a time with a few milliseconds of
    its neighbors, so a long mix does not need four times its size in memory.
    """
    length = sound.shape[-1]
    peaks = np.zeros(length, np.float32)
    step, edge = 15 * RATE, 1024
    for start in range(0, length, step):
        first, last = max(0, start - edge), min(length, start + step + edge)
        piece = sound[..., first:last]
        size = fft_size(piece.shape[-1] + edge)
        wide = np.zeros((*sound.shape[:-1], 2 * size + 1), np.complex64)
        wide[..., : size // 2 + 1] = np.fft.rfft(piece, size) * 4
        dense = np.abs(np.fft.irfft(wide, 4 * size)).max(0)[: 4 * piece.shape[-1]].reshape(-1, 4).max(1)
        kept = slice(start - first, start - first + min(step, length - start))
        peaks[start : start + step] = dense[kept]
    return peaks


def sliding_min(values: np.ndarray, reach: int) -> np.ndarray:
    """The least of the `reach` values on each side of each value, itself included, in time that does not grow with `reach`."""
    width = 2 * reach + 1
    padded = np.pad(values, reach, constant_values=1.0)
    padded = np.pad(padded, (0, -len(padded) % width), constant_values=1.0)
    blocks = padded.reshape(-1, width)
    ahead = np.minimum.accumulate(blocks, 1).ravel()
    behind = np.minimum.accumulate(blocks[:, ::-1], 1)[:, ::-1].ravel()
    return np.minimum(behind[: len(values)], ahead[width - 1 : width - 1 + len(values)])


def fade(length: int) -> np.ndarray:
    """A half cosine from 0 to 1 over `length` samples."""
    return (0.5 - 0.5 * np.cos(np.pi * (np.arange(length) + 0.5) / max(length, 1))).astype(np.float32)
