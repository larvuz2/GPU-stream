# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""From a score's tracks to its stems, its spaces' returns, and the mastered mix.

**Order.** A part is played, passes what shapes it over time (its high pass,
low pass, and drive), its low and high cut, its volume over time, its level,
and its pan, and that is its stem. The spaces are sent the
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

**Pads** are struck as on a sampler (`struck`): a pad played higher or lower is
faster or slower with it, and one that chokes is cut off, over a few
milliseconds, where the next begins. A filter whose cutoff moves is the sound
through a filter at each of a ladder of cutoffs, a third of an octave apart,
crossed from one to the next as the cutoff passes them (`swept`): each rung is
exact and free of the clicks a filter changed block by block would make.
"""

from __future__ import annotations

import math
import os
from collections.abc import Callable
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, replace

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
        clip, source = track.clip, decode(track.clip)
        if track.semitones:
            # Cut at its place in the file before its speed changes, since `from` is a place in the recording
            wanted = None if clip.loop else length - round(clip.at * dsp.RATE)
            source = varispeed(source[:, round(clip.start * dsp.RATE) :], track.semitones, clip.at, wanted)
            clip = replace(clip, start=0.0)
        sound = laid(clip, source, length)
    elif track.pads:
        sound = struck(track, length, decode)
    else:
        random = np.random.default_rng((score.seed, *track.name.encode()))
        notes = list(track.notes)
        if isinstance(track.instrument, Recorded):
            sound = player.play(track.instrument, notes, length, random, list(track.pedals))
        else:
            sound = track.instrument.play(notes, length, random)
    sound = shaped(track, sound)
    cuts = [make(cut) for make, cut in ((dsp.high_pass, track.low_cut), (dsp.low_pass, track.high_cut)) if cut]
    for cut in cuts:
        sound = dsp.filtered(sound, cut)
    return panned(sound * volume(track.volume, length) * np.float32(dsp.gain(track.level)), track.pan)


def struck(track: Track, length: int, decode: Decoder) -> np.ndarray:
    """A pads track of `length` samples: each hit's pad, at the pitch the track has then, held as long as its note.

    A velocity of 100 is the pad as recorded, and others move it by twice
    their ratio's decibels. A pad ends with its note or its own sound, and,
    where the track chokes, 2 ms into the next hit, over a 4 ms fade.
    """
    assert track.pads
    files = {
        pad.number: decode(Clip(pad.path, 0.0, 0.0, None, 0.0, 0.0, False))
        for pad in (track.pads.numbered(number) for number in sorted({hit.key for hit in track.hits}))
    }
    out = np.zeros((2, length), np.float32)
    starts = sorted(hit.start for hit in track.hits)
    turned: dict[tuple[int, float], np.ndarray] = {}
    for hit in track.hits:
        moved = round(float(curve(track.semitones, np.array([hit.start]))[0]), 3) if track.semitones else 0.0
        if (hit.key, moved) not in turned:
            sound = files[hit.key]
            turned[hit.key, moved] = dsp.resampled(sound, 2 ** (-moved / 12)) if moved else sound
        sound = turned[hit.key, moved]
        end = hit.start + min(hit.length, sound.shape[1] / dsp.RATE)
        if track.choke:
            following = next((start for start in starts if start > hit.start + 0.001), None)
            if following is not None:
                end = min(end, following + 0.002)
        at = round(hit.start * dsp.RATE)
        held = max(0, min(round(end * dsp.RATE), length) - at)
        piece = sound[:, :held].copy()
        if piece.shape[1] < sound.shape[1]:
            fall = min(piece.shape[1], dsp.RATE // 250)
            piece[:, piece.shape[1] - fall :] *= dsp.fade(fall)[::-1]
        out[:, at : at + piece.shape[1]] += piece * np.float32((hit.velocity / 100) ** 2)
    return out


def curve(points: tuple[Point, ...], times: np.ndarray) -> np.ndarray:
    """A value over time at each of some times, even between two points and held beyond them."""
    at, values = corners(points)
    return np.interp(times, at, values)


def varispeed(sound: np.ndarray, semitones: tuple[Point, ...], at: float, wanted: int | None) -> np.ndarray:
    """A sound played up or down by the track's semitones, faster and higher together, its first sample `at` seconds into the piece.

    Only the `wanted` samples of it are made, or all of it for None, and a
    pitch that moves is played ten seconds at a time, so that a short piece
    over a long recording takes the memory of the piece. A pitch that holds is
    resampled; one that moves is read between the samples on a straight line,
    as its speed is another at each of them.
    """
    if wanted is not None and wanted <= 0:
        return sound[:, :0]
    if len({point.level for point in semitones}) == 1:
        moved = semitones[0].level
        ratio = 2 ** (-moved / 12)
        # A second more than is heard, so that the filter meets no edge in it
        source = sound if wanted is None else sound[:, : math.ceil(wanted / ratio) + dsp.RATE]
        return dsp.resampled(source, ratio) if moved else source
    pieces: list[np.ndarray] = []
    length, made, place = sound.shape[1], 0, 0.0
    while place < length - 1 and (wanted is None or made < wanted):
        times = at + np.arange(made, made + 10 * dsp.RATE) / dsp.RATE
        reached = place + np.cumsum(2 ** (curve(semitones, times) / 12))
        where = np.concatenate([[place], reached[:-1]])
        where = where[: int(np.searchsorted(where, length - 1))]
        before = where.astype(np.int64)
        part = (where - before).astype(np.float32)
        pieces.append(sound[:, before] * (1 - part) + sound[:, before + 1] * part)
        made, place = made + len(times), float(reached[-1])
    return np.concatenate(pieces, axis=1) if pieces else sound


def shaped(track: Track, sound: np.ndarray) -> np.ndarray:
    """A track's sound through its high pass, its low pass, and its drive, as far as it has them."""
    for points, low in ((track.highpass, False), (track.lowpass, True)):
        if points:
            sound = swept(sound, points, low)
    return driven(sound, track.drive) if track.drive else sound


def swept(sound: np.ndarray, points: tuple[Point, ...], low: bool) -> np.ndarray:
    """A sound through a four-pole low or high pass whose cutoff moves as the points say.

    A low pass at 20 kHz and a high pass at 20 Hz are open: the sound as it is.
    """
    length = sound.shape[1]
    at, values = corners(points)
    octaves = np.interp(np.arange(length) / dsp.RATE, at, np.log2(values)).astype(np.float32)
    bottom, top = float(octaves.min()), float(octaves.max())
    rungs = np.linspace(bottom, top, int(np.ceil((top - bottom) * 3 - 1e-6)) + 1)
    place = (octaves - bottom) / max(top - bottom, 1e-9) * (len(rungs) - 1)
    out = np.zeros_like(sound)
    margin = dsp.RATE // 2
    for number, rung in enumerate(rungs):
        weight = np.maximum(0, 1 - np.abs(place - number))
        used = np.flatnonzero(weight)
        if not len(used):
            continue
        first, last = int(used[0]), int(used[-1]) + 1
        a, b = max(0, first - margin), min(length, last + margin)
        cutoff = float(2**rung)
        piece = sound[:, a:b]
        if not (low and cutoff >= 19999 or not low and cutoff <= 20.01):
            piece = dsp.filtered(piece, (dsp.low_pass if low else dsp.high_pass)(cutoff, 4))
        out[:, first:last] += piece[:, first - a : last - a] * weight[first:last]
    return out


def driven(sound: np.ndarray, points: tuple[Point, ...]) -> np.ndarray:
    """A sound saturated, its peaks kept where they were, so that what was quiet comes up and overtones are added.

    The curve is `tanh`, bent more the more decibels of drive there are and
    straight at none. It is applied at four times the rate, so the overtones
    it makes above 24 kHz do not fold back into what is heard.
    """
    peak = float(np.percentile(np.abs(sound), 99.9))
    if peak <= 0:
        return sound
    length = sound.shape[1]
    at, values = corners(points)
    bend = (10 ** (np.interp(np.arange(length) / dsp.RATE, at, values) / 20) - 1).astype(np.float32)
    if bend.max() < 1e-4:
        return sound
    bend = np.maximum(bend, 1e-4)
    out = np.empty_like(sound)
    step, edge = 5 * dsp.RATE, 1024
    for start in range(0, length, step):
        first, last = max(0, start - edge), min(length, start + step + edge)
        size = dsp.fft_size(last - first + edge)
        spectrum = np.fft.rfft(sound[:, first:last], size) * 4
        dense = np.fft.irfft(np.pad(spectrum, ((0, 0), (0, 2 * size + 1 - spectrum.shape[1]))), 4 * size)
        how = np.repeat(np.pad(bend[first:last], (0, size - (last - first)), mode="edge"), 4)
        dense = peak * np.tanh(how * dense / peak) / np.tanh(how)
        back = np.fft.irfft(np.fft.rfft(dense)[:, : size // 2 + 1] / 4, size)
        keep = min(step, length - start)
        out[:, start : start + keep] = back[:, start - first : start - first + keep]
    return out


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
