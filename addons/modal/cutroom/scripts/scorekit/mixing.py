# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""From a score's tracks to its stems, its spaces' returns, and the mastered mix.

**Order.** A part is played, passes its low and high cut, its volume over
time, its level, and its pan, and that is its stem. The spaces are sent the
stem at each send's level, and what they give back is a stem of its own. The
score's own `volume`, and a short fade at the very end, are over everything,
the returns included, so a sudden drop there takes the reverb with it where a
track's own leaves it ringing.

**Mastering.** What is below hearing is cut, and one gain brings the sum to
the loudness asked for. Both are put on every stem alike, so the stems and the
returns add up to the mix to the last bit but for one thing, the limiter that
keeps the mix's true peak under its ceiling. The limiter turns down at most
`MOST_LIMITING` decibels; a mix with more peak than that is left quieter than
it was asked to be, and said to be, since more would be heard.
"""

from __future__ import annotations

import os
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass

import numpy as np

from . import dsp, player
from .library import Recorded
from .notation import SILENT_DB, Clip, Point, Score, Track
from .spaces import respond

RUMBLE_HZ = 22.0
"""What is under this is cut: it cannot be heard, and takes up the peak."""
MOST_LIMITING = 4.0
END_FADE = 0.4
"""Seconds the very end fades out over."""
Decoder = Callable[[Clip], np.ndarray]
"""Reads a clip's file as a stereo sound at 48 kHz."""


@dataclass
class Mix:
    """A rendered score."""

    parts: dict[str, np.ndarray]
    """Each track's stem, in the score's order."""
    returns: dict[str, np.ndarray]
    """What each space gives back, by its name."""
    master: np.ndarray
    limited: float
    """The most the limiter turned the mix down, in decibels."""
    short: float
    """How many decibels the mix is under the loudness asked for."""
    gain: float
    """What the mastering turned everything up by, in decibels."""
    cut_off: bool
    """Whether something was still clearly sounding where the end fades."""


def render(score: Score, decode: Decoder, only: str | None = None) -> Mix | None:
    """Plays and mixes a score, or one of its parts with its spaces; nothing where all of it is silent."""
    length = round(score.seconds * dsp.RATE)
    tracks = [track for track in score.tracks if only is None or track.name == only]
    whole = volume(score.volume, length)
    fading = min(length, int(END_FADE * dsp.RATE))
    end = np.ones(length, np.float32)
    end[length - fading :] = dsp.fade(fading)[::-1]
    with ThreadPoolExecutor(len(os.sched_getaffinity(0))) as pool:
        stems = list(pool.map(lambda track: _stem(score, track, length, decode), tracks))

        def give_back(space):
            sent = np.zeros((2, length), np.float32)
            for track, stem in zip(tracks, stems):
                if space.name in track.sends:
                    sent += stem * np.float32(dsp.gain(track.sends[space.name]))
            return respond(space, sent, length) * np.float32(dsp.gain(space.level))

        spaces = [space for space in score.spaces if any(space.name in track.sends for track in tracks)]
        returns = list(pool.map(give_back, spaces))

        def finish(sound):
            sound *= whole
            sound[:] = dsp.filtered(sound, dsp.high_pass(RUMBLE_HZ))
            return sound

        finished = list(pool.map(finish, stems + returns))
    total = sum(finished, np.zeros((2, length), np.float32))
    before = total[:, max(0, length - fading - dsp.RATE // 5) : length - fading]
    cut_off = bool(before.size) and _rms(before) > _rms(total) * dsp.gain(-28)
    for sound in (*finished, total):
        sound *= end
    done = master(total, score.loudness, score.peak)
    if done is None:
        return None
    mastered, gain, limited, short = done
    for sound in finished:
        sound *= np.float32(dsp.gain(gain))
    return Mix(
        parts={track.name: sound for track, sound in zip(tracks, finished)},
        returns={space.name: sound for space, sound in zip(spaces, finished[len(tracks) :])},
        master=mastered,
        limited=limited,
        short=short,
        gain=gain,
        cut_off=cut_off,
    )


def _rms(sound: np.ndarray) -> float:
    return float(np.sqrt((sound**2).mean()))


def _stem(score: Score, track: Track, length: int, decode: Decoder) -> np.ndarray:
    """One track's sound with its cuts, volume, level, and pan."""
    if track.clip:
        sound = laid(track.clip, decode(track.clip), length)
    else:
        random = np.random.default_rng((score.seed, *track.name.encode()))
        notes = list(track.notes)
        if isinstance(track.instrument, Recorded):
            sound = player.play(track.instrument, notes, length, random, list(track.pedals))
        else:
            sound = track.instrument.play(notes, length, random)
    cuts = [make(cut) for make, cut in ((dsp.high_pass, track.low_cut), (dsp.low_pass, track.high_cut)) if cut]
    for cut in cuts:
        sound = dsp.filtered(sound, cut)
    return panned(sound * volume(track.volume, length) * np.float32(dsp.gain(track.level)), track.pan)


def laid(clip: Clip, sound: np.ndarray, length: int) -> np.ndarray:
    """A sound file's sound at its place on a track of `length` samples, faded at both ends, repeated where it loops."""
    out = np.zeros((2, length), np.float32)
    at = round(clip.at * dsp.RATE)
    sound = sound[:, round(clip.start * dsp.RATE) :]
    wanted = length - at if clip.length is None else min(length - at, round(clip.length * dsp.RATE))
    if wanted <= 0 or not sound.shape[1]:
        return out
    if clip.loop and sound.shape[1] < wanted:
        # Each turn begins inside the last one's end, crossed over in a twentieth of a second
        over = min(sound.shape[1] // 2, dsp.RATE // 20)
        turn = sound.copy()
        turn[:, :over] *= np.sqrt(dsp.fade(over))
        turn[:, turn.shape[1] - over :] *= np.sqrt(dsp.fade(over)[::-1])
        step = turn.shape[1] - over
        turns = np.zeros((2, wanted + turn.shape[1]), np.float32)
        for start in range(0, wanted, step):
            turns[:, start : start + turn.shape[1]] += turn
        sound = turns
    sound = sound[:, :wanted].copy()
    rise, fall = (min(sound.shape[1], round(seconds * dsp.RATE)) for seconds in (clip.fade_in, clip.fade_out))
    sound[:, :rise] *= dsp.fade(rise)
    sound[:, sound.shape[1] - fall :] *= dsp.fade(fall)[::-1]
    out[:, at : at + sound.shape[1]] = sound
    return out


def corners(points: tuple[Point, ...]) -> tuple[list[float], list[float]]:
    """Volume over time as the times and levels of a line's corners; a step takes 4 ms, so that it does not click."""
    times, levels = [points[0].at], [points[0].level]
    for point in points[1:]:
        if point.step:
            times.append(max(times[-1], point.at - 0.002))
            levels.append(levels[-1])
            times.append(point.at + 0.002)
        else:
            times.append(max(times[-1], point.at))
        levels.append(point.level)
    return times, levels


def volume(points: tuple[Point, ...], length: int) -> np.ndarray:
    """Volume over time as a gain for each sample.

    Between two points it moves an even number of decibels a second; before
    the first and after the last it stays.
    """
    if not points:
        return np.ones(1, np.float32)
    times, levels = corners(points)
    along = np.interp(np.arange(length) / dsp.RATE, times, np.maximum(levels, SILENT_DB))
    gain = dsp.gain(along)
    # Silence is reached, and not only come near: what is left at -60 dB is taken off all the way up to 0 dB
    floor = dsp.gain(SILENT_DB)
    return np.where(along < 0, (gain - floor) / (1 - floor), gain).astype(np.float32)


def panned(sound: np.ndarray, pan: float) -> np.ndarray:
    """A stereo sound moved to a side: the side it leaves is folded into the other, so nothing of it is lost."""
    if not pan:
        return sound
    leaving, kept = (1, 0) if pan < 0 else (0, 1)
    angle = abs(pan) * np.pi / 2
    out = np.empty_like(sound)
    out[leaving] = sound[leaving] * np.float32(np.cos(angle))
    out[kept] = sound[kept] + sound[leaving] * np.float32(np.sin(angle))
    return out


def master(mix: np.ndarray, target: float, ceiling: float) -> tuple[np.ndarray, float, float, float] | None:
    """A mix at a loudness and under a true peak, with the gain, the most limiting, and how far under the loudness it is."""
    measured = dsp.loudness(mix)
    if measured is None:
        return None
    peaks = dsp.true_peaks(mix)
    highest = float(dsp.db(peaks.max()))
    most = ceiling + MOST_LIMITING - highest
    gain = min(target - measured, most)
    out = limited(mix * np.float32(dsp.gain(gain)), peaks * np.float32(dsp.gain(gain)), ceiling)
    for _ in range(2):
        # The limiter takes some loudness with it, which is given back while there is room
        off = target - dsp.loudness(out)
        if gain >= most or abs(off) < 0.05:
            break
        gain = min(gain + off, most)
        out = limited(mix * np.float32(dsp.gain(gain)), peaks * np.float32(dsp.gain(gain)), ceiling)
    return out, float(gain), float(max(0.0, highest + gain - ceiling)), max(0.0, float(target - dsp.loudness(out)))


def limited(mix: np.ndarray, peaks: np.ndarray, ceiling: float) -> np.ndarray:
    """A mix with its true peaks held under a ceiling.

    The gain is the least any peak within 30 ms asks for, smoothed over the
    same 30 ms, so it is all the way down when the peak comes and moves too
    slowly to be heard as distortion.
    """
    # A hair under the ceiling, since the moving gain itself changes what lies between two samples
    wanted = np.minimum(1.0, dsp.gain(ceiling - 0.05) / np.maximum(peaks, 1e-9))
    if wanted.min() >= 1:
        return mix
    reach = int(0.03 * dsp.RATE)
    held = dsp.sliding_min(wanted, reach).astype(np.float64)
    window = np.hanning(2 * reach + 3)[1:-1]
    window /= window.sum()
    size = dsp.fft_size(len(held) + 4 * reach)
    padded = np.pad(held, reach, mode="edge")
    smooth = np.fft.irfft(np.fft.rfft(padded, size) * np.fft.rfft(window, size), size)[2 * reach : 2 * reach + len(held)]
    return mix * np.minimum(smooth, 1.0).astype(np.float32)
