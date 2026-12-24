# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Take a record apart the way a sampling producer does: read it, cut it into pads, and line up loops and a voice.

    cutroom chop read FILE [--bpm B] [--key "A minor"]
    cutroom chop slice FILE --from S --bars N --out DIR [--pads 16] [--at grid|onsets] [--bpm B] [--dust 0..1]
    cutroom chop hits FILE --out DIR [--only kick,clap] [--at kick=3.21] [--dust 0..1]
    cutroom chop loop FILE --bars N --bpm B --out FILE [--from S] [--semitones S] [--source-bpm B] [--dust 0..1]
    cutroom chop voice FILE --bpm B --at BAR --out FILE [--song FILE] [--source-bpm B] [--snap 16] [--from S] [--to S]

Every file named has to lie in the project folder, the one this runs in. A file
that cannot be read, has no sound, or is over 20 minutes long ends the command
with a sentence.

`read` says what a record is: its tempo, where its beats and its first
downbeat fall, its key and mode, its loudness, and the steadiest, most tonal
one-, two-, and four-bar windows that start cleanly, the best first. It prints
one line to read and then the same as JSON. Each of tempo, downbeat, and key
says how far to trust it (`sure`, `fair`, or `unsure`): where it is unsure,
listen to the file or give `--bpm` and `--key`, which win over the estimate.
Half and double time are not told apart for certain; the other reading is
printed beside it.

`slice` cuts a window of N bars that starts on a beat (`--from`, in seconds, is
moved to the nearest one) into pads, 16 unless told: equal steps of the beat
grid, or, with `--at onsets`, at the strongest attacks. Each cut is then moved
to the nearest attack and zero crossing and faded over a few milliseconds, so no
pad clicks. DIR gets `pads/01.wav` onward, `pads.json` (where each was taken
from, how long it is, the note or chord heard in it, its loudness), and
`pads.png`, the waveform with the pads numbered, to show the person. A score
plays them on a `pads` track (`cutroom score --help`).

`hits` finds the cleanest kick, snare, closed hat, and clap of a drum break and
writes each as a single hit in DIR, brought to a level of its own (a kick and a
snare peaking at -3 dB, a hat at -10), with a `pads.json` where kick is pad 1,
snare 2, hat 3, and clap 4. What the break does not have is said and left out,
never made up; `--only` takes some from another recording into the same DIR, and
`--at kick=3.21` takes the attack nearest that second in place of its own choice.

`loop` writes exactly N bars at B beats a minute: the source is stretched to the
tempo, shifted by `--semitones` without changing its length, and its end
crossfaded into its start, so it repeats without a seam.

`voice` lines a generated vocal stem up to the beat and writes a track that
begins at bar 1: put it in the score at `"1"`. The voice's own tempo is
`--source-bpm`, else read from `--song` (the recording it was split from), else
from the stem, and it is stretched by no more than 8%. The first word comes on
bar `--at`, or, with `--song`, at the place in the bar it had there, a pickup
staying a pickup. Each phrase is then moved to the nearest sixteenth
(`--snap 8` for eighths, `0` to leave the timing as sung). The shift applied is
printed. `--from` and `--to` take only the phrases that begin between those
seconds of the stem, so one verse of a long song can be used.

Beside each loop and voice track, `<FILE>.json` names the recording it was cut
from, which the score's credits read.

`--dust` adds a record's character from 0 to 1, made here: gentle saturation,
narrower top and bottom, a slow wow in pitch, and a quiet noise floor.
"""

from __future__ import annotations

import argparse
import json
import math
import re
import subprocess
import sys
from collections.abc import Sequence
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
from common import load_json, save_json, tool
from listen import MAJOR, MINOR, NOTES, key as fitted_key
from pedalboard import time_stretch
from pedalboard.io import AudioFile
from PIL import Image, ImageDraw, ImageFont
from scorekit import dsp
from sounds import READING

RATE = dsp.RATE
LISTEN_RATE = 22050
"""The rate a record is analyzed at: nothing that decides a tempo or a key lies above half of it."""
HOP = 110
"""Samples between two frames of the onset envelope at `LISTEN_RATE`: 5 ms."""
FRAMES = LISTEN_RATE / HOP
LONGEST = 1200.0
"""The most seconds a file may hold."""
PATIENCE = 180
"""The most seconds FFmpeg is given for one file."""
STRETCH = 0.08
"""The most a voice is stretched to meet the beat's tempo."""
HIT_PADS = {"kick": 1, "snare": 2, "hat": 3, "clap": 4}
HIT_BANDS = ((20, 120), (120, 400), (400, 2500), (2500, 6000), (6000, 24000))
"""The bands, in hertz, whose shares of an attack's energy tell a kick, a snare, a hat, and a clap apart."""
HIT_PEAKS = {"kick": -3.0, "snare": -3.0, "hat": -10.0, "clap": -4.0}
"""The peak each single hit is written at, in decibels, so a kit cut from a quiet break plays as loud as one from a loud one."""
HIT_LONGEST = {"kick": 0.45, "snare": 0.4, "hat": 0.15, "clap": 0.35}
TRUST = {"good": "sure", "fair": "fair", "none": "unsure"}


def stop(said: str) -> None:
    """Ends the command with a sentence."""
    sys.exit(f"cutroom chop: {said}")


# ---------------------------------------------------------------- files


def inside(path: str | Path) -> Path:
    """A path the caller gave, resolved, which must lie in the project folder, the one this runs in."""
    root, full = Path.cwd().resolve(), Path(path).resolve()
    if not full.is_relative_to(root):
        stop(f"{path} is outside the project folder, {root}; copy it in first.")
    return full


def source(path: str | Path) -> Path:
    """A file to read: inside the project folder and an ordinary file, so never a device or a pipe that does not end."""
    full = inside(path)
    if not full.is_file():
        stop(f"{path} is not a file there.")
    return full


def shown(path: Path) -> str:
    """A path as it is printed and kept: from the project folder."""
    return path.resolve().relative_to(Path.cwd().resolve()).as_posix()


def decode(path: Path, rate: int, channels: int) -> np.ndarray:
    """A file's first sound track as `(channels, samples)` at a rate.

    It is opened only as a plain sound or video file (`sounds.READING`), and no
    further than a little past `LONGEST`.
    """
    how = ["-map", "0:a:0", "-vn", "-ac", str(channels), "-ar", str(rate), "-t", str(LONGEST + 1), "-f", "f32le", "-"]
    try:
        done = subprocess.run(
            [tool("ffmpeg"), "-v", "error", "-nostdin", *READING, "-i", str(path), *how], capture_output=True, check=False, timeout=PATIENCE
        )
    except subprocess.TimeoutExpired:
        stop(f"{shown(path)} took over {PATIENCE} s to read; convert it to a WAV first.")
    whole = len(done.stdout) // (4 * channels) * 4 * channels
    if done.returncode or not whole:
        said = " ".join(done.stderr.decode(errors="replace").split())[-300:]
        stop(f"{shown(path)} has no sound FFmpeg can read{': ' + said if said else '.'}")
    sound = np.nan_to_num(np.frombuffer(done.stdout[:whole], np.float32)).reshape(-1, channels).T.copy()
    if sound.shape[1] > LONGEST * rate:
        stop(f"{shown(path)} is over {LONGEST / 60:.0f} minutes long; cut the part that is wanted out of it first.")
    return sound


def write_wav(path: Path, sound: np.ndarray) -> None:
    """Writes a 48 kHz, 24-bit WAV, its folder made where it is missing."""
    path.parent.mkdir(parents=True, exist_ok=True)
    with AudioFile(str(path), "w", RATE, sound.shape[0], bit_depth=24) as file:
        file.write(np.clip(sound, -1.0, 1.0))


# ---------------------------------------------------------------- hearing the beat


def spectrogram(mono: np.ndarray, size: int, hop: int) -> np.ndarray:
    """The magnitude of each window of `size` samples, `hop` apart, the first centered on the first sample."""
    padded = np.pad(mono, (size // 2, size // 2))
    window = np.hanning(size).astype(np.float32)
    frames = np.lib.stride_tricks.sliding_window_view(padded, size)[::hop]
    out = np.empty((len(frames), size // 2 + 1), np.float32)
    for start in range(0, len(frames), 2048):
        out[start : start + 2048] = np.abs(np.fft.rfft(frames[start : start + 2048] * window, axis=1))
    return out


def local_mean(values: np.ndarray, width: int) -> np.ndarray:
    """The mean of `width` values around each."""
    return np.convolve(np.pad(values, (width // 2, width - width // 2 - 1), mode="edge"), np.ones(width) / width, "valid")


def envelope(magnitude: np.ndarray, low: float = 0.0, high: float = float("inf")) -> np.ndarray:
    """How much new sound each frame brings between two frequencies: the rise of the compressed spectrum over its usual."""
    bins = np.fft.rfftfreq(2 * (magnitude.shape[1] - 1), 1 / LISTEN_RATE)
    band = np.log1p(100 * magnitude[:, (bins >= low) & (bins < high)])
    rise = np.maximum(0, np.diff(band, axis=0, prepend=band[:1])).mean(axis=1)
    return np.maximum(0, rise - local_mean(rise, int(FRAMES * 0.4)))


def attacks(mono: np.ndarray, rate: int) -> tuple[np.ndarray, np.ndarray]:
    """The sample each attack begins at and how strong it is.

    Loudness is read a millisecond at a time and held for 20 ms, so the cycles
    of a low kick are not each taken for a new one. An attack is a rise of the
    held level well over what the 30 ms before it held, and its start is where
    the rise left that level, which is where a cut has to fall to keep the whole
    of it.
    """
    step = max(1, rate // 1000)
    count = len(mono) // step
    if count < 40:
        return np.zeros(0, int), np.zeros(0)
    power = (mono[: count * step].reshape(count, step).astype(np.float64) ** 2).mean(axis=1)
    level = np.sqrt(np.convolve(power, np.ones(3) / 3, "same"))
    floor = max(float(np.percentile(level, 98)) * 0.03, 1e-4)
    held = np.lib.stride_tricks.sliding_window_view(np.pad(level, (19, 0)), 20).max(axis=1)
    before = np.pad(held, (32, 0))
    usual = np.lib.stride_tricks.sliding_window_view(before, 30)[: count].mean(axis=1)
    rise = np.maximum(0, held - usual)
    found, strengths = [], []
    last = -1000
    for at in np.flatnonzero((level > floor) & (held > 1.6 * usual + floor * 0.3)):
        if at - last < 60:
            continue
        ahead = level[at : at + 30]
        peak = at + int(ahead.argmax())
        base = float(usual[at])
        threshold = base + 0.12 * (level[peak] - base)
        start = at
        while start > 0 and start > at - 25 and level[start - 1] > threshold:
            start -= 1
        found.append(start * step)
        strengths.append(float(rise[at : at + 30].max()))
        last = at
    return np.array(found, int), np.array(strengths)


@dataclass
class Grid:
    """Where a record's beats are: beat `k` comes at `first + k * period` seconds, `downbeat` the beat that is a bar's first."""

    bpm: float
    first: float
    downbeat: int
    trust: str
    """How well attacks bear the grid out: `good`, `fair`, or `none`."""
    downbeat_trust: str
    other: float
    """The tempo it may be instead: half or double."""

    @property
    def period(self) -> float:
        return 60 / self.bpm

    def beat(self, number: float) -> float:
        """When a beat comes, in seconds."""
        return self.first + number * self.period

    def bar(self, number: int) -> float:
        """When a bar comes, the first downbeat's bar being 0."""
        return self.beat(self.downbeat + 4 * number)

    def nearest_beat(self, seconds: float) -> int:
        return int(round((seconds - self.first) / self.period))


def comb(env: np.ndarray, lags: np.ndarray) -> np.ndarray:
    """How well the envelope repeats at each lag and its multiples, up to eight beats, as a share of its own power."""
    size = 2 ** math.ceil(math.log2(2 * len(env)))
    spread = np.fft.irfft(np.abs(np.fft.rfft(env - env.mean(), size)) ** 2, size)[: len(env)]
    spread = spread / max(spread[0], 1e-12) * len(env) / np.maximum(len(env) - np.arange(len(env)), len(env) // 4 + 1)
    at = np.arange(len(spread))
    steps = [step for step in (1, 2, 3, 4, 8) if step * lags.max() < len(env) * 0.8] or [1]
    return np.mean([np.interp(step * lags, at, spread) for step in steps], axis=0)


def folded(env: np.ndarray, periods: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    """For each period in frames, the phase whose beats gather the most of the envelope, and how much that is per beat."""
    phases, scores = np.zeros(len(periods)), np.zeros(len(periods))
    at = np.arange(len(env))
    for i, period in enumerate(periods):
        tries = np.arange(0, period, 1.0)
        beats = np.arange(int(len(env) / period))
        marks = tries[:, None] + beats[None, :] * period
        gathered = np.interp(marks, at, env, right=0.0).mean(axis=1)
        best = int(gathered.argmax())
        phases[i], scores[i] = tries[best], gathered[best]
    return phases, scores


def grid_of(mono: np.ndarray, given: float | None = None) -> Grid:
    """A record's beat grid, from the envelope of what is new in it and then the attacks themselves.

    The tempo is where the envelope repeats best, leaning toward 95, the middle
    of what hip hop and soul sit at; the phase and the tempo are then fitted to
    the attacks in the waveform by least squares, which holds them to a few
    hundredths of a beat a minute. A given tempo is kept as it is, and only its
    phase is found.
    """
    magnitude = spectrogram(mono, 1024, HOP)
    whole = envelope(magnitude)
    low = envelope(magnitude, high=150)
    env = whole + 0.8 * low
    env = np.convolve(env, np.hanning(7) / 4, "same")
    if len(env) < FRAMES * 4 or float(env.max()) <= 0:
        stop("there is too little in it to find a beat; give a longer passage or a --bpm.")
    if given:
        bpm = float(given)
        other = bpm * 2 if bpm < 90 else bpm / 2
        strength = float(comb(env, np.array([60 * FRAMES / bpm]))[0])
        doubtful = False
    else:
        tempos = np.arange(55, 200.01, 0.25)
        held = comb(env, 60 * FRAMES / tempos)
        # A beat is borne out by what halves it too, which tells it from a tempo three or four thirds of it
        backed = held + 0.5 * comb(env, 30 * FRAMES / tempos)
        leaning = backed * np.exp(-0.5 * (np.log2(tempos / 95) / 0.7) ** 2)
        best = int(leaning.argmax())
        rough = float(tempos[best])
        rivals = leaning[np.all([np.abs(tempos / (rough * ratio) - 1) > 0.04 for ratio in (0.5, 1.0, 2.0)], axis=0)]
        doubtful = bool(len(rivals)) and float(rivals.max()) > 0.9 * float(leaning[best])
        fine = np.arange(rough * 0.985, rough * 1.015, 0.02)
        bpm = float(fine[int(folded(env, 60 * FRAMES / fine)[1].argmax())])
        strength = float(held[best])
        other = bpm * 2 if bpm < 90 else bpm / 2
    period = 60 * FRAMES / bpm
    phase = float(folded(env, np.array([period]))[0][0]) / FRAMES
    seconds = 60 / bpm
    starts, strengths = attacks(mono, LISTEN_RATE)
    times = starts / LISTEN_RATE
    matched = 0.0
    for turn in range(3):
        beats = np.round((times - phase) / seconds)
        near = np.abs(times - phase - beats * seconds) < (0.09, 0.05, 0.03)[turn]
        if near.sum() < 8:
            break
        weight = np.sqrt(strengths[near])
        if given or turn == 0:
            phase += float(np.average(times[near] - phase - beats[near] * seconds, weights=weight))
        else:
            slope, intercept = np.polyfit(beats[near], times[near], 1, w=weight)
            if abs(slope / seconds - 1) < 0.01:
                seconds, phase = float(slope), float(intercept)
        total = max(1, int(len(mono) / LISTEN_RATE / seconds))
        matched = len(np.unique(beats[near])) / total
    bpm = float(given) if given else 60 / seconds
    first = phase % seconds
    if first > seconds - 0.05:
        first -= seconds
    trust = "good" if strength > 0.25 and matched > 0.55 else "fair" if strength > 0.05 and matched > 0.3 else "none"
    if doubtful and trust == "good":
        trust = "fair"
    downbeat, downbeat_trust = downbeat_of(mono, magnitude, first, seconds)
    return Grid(bpm, first, downbeat, trust, downbeat_trust, other)


def chroma_frames(mono: np.ndarray, size: int, hop: int) -> np.ndarray:
    """The energy of each of the twelve notes in each window: the spectral peaks from 55 to 2000 Hz, by the note nearest each."""
    if len(mono) < size:
        mono = np.pad(mono, (0, size - len(mono)))
    magnitude = spectrogram(mono, size, hop)
    bins = np.fft.rfftfreq(size, 1 / LISTEN_RATE)
    voiced = np.flatnonzero((bins > 55) & (bins < 2000))
    middle = magnitude[:, voiced]
    peaks = (middle > magnitude[:, voiced - 1]) & (middle >= magnitude[:, voiced + 1])
    kept = np.sqrt(np.where(peaks, middle, 0))
    notes = np.round(12 * np.log2(bins[voiced] / 440) + 69).astype(int) % 12
    return np.stack([kept[:, notes == note].sum(axis=1) for note in range(12)], axis=1)


def chroma_of(mono: np.ndarray, size: int = 8192) -> np.ndarray:
    """The energy of each of the twelve notes over a whole sound."""
    return chroma_frames(mono, size, size // 2).sum(axis=0)


def beat_chroma(mono: np.ndarray, first: float, period: float, count: int) -> np.ndarray:
    """The twelve notes' energy in each of `count` beats from `first` seconds, a row a beat."""
    hop = 1024
    frames = chroma_frames(mono, 4096, hop)
    summed = np.concatenate([np.zeros((1, 12)), np.cumsum(frames, axis=0, dtype=np.float64)])
    edges = np.clip(((first + np.arange(count + 1) * period) * LISTEN_RATE / hop).astype(int), 0, len(frames))
    return summed[np.maximum(edges[1:], edges[:-1])] - summed[edges[:-1]]


def downbeat_of(mono: np.ndarray, magnitude: np.ndarray, first: float, period: float) -> tuple[int, str]:
    """Which of every four beats begins a bar, and how sure that is.

    A bar is taken to start where the kick is (and again, less, two beats
    later), where the snare is not (it answers on the second and fourth beat),
    and where the harmony changes.
    """
    count = int((len(mono) / LISTEN_RATE - first) / period)
    if count < 8:
        return 0, "none"
    low, snap = envelope(magnitude, high=150), envelope(magnitude, 1500, 6000)

    def at_beats(env: np.ndarray) -> np.ndarray:
        marks = [int((first + k * period) * FRAMES) for k in range(count)]
        return np.array([env[max(0, m - 8) : m + 10].max(initial=0.0) for m in marks])

    kick, snare = at_beats(low), at_beats(snap)
    notes = beat_chroma(mono, first, period, count)
    change = np.zeros(count)
    for k in range(2, count - 2):
        before, after = notes[k - 2 : k].sum(axis=0), notes[k : k + 2].sum(axis=0)
        size = np.linalg.norm(before) * np.linalg.norm(after)
        change[k] = 1 - float(before @ after) / size if size else 0.0

    def scaled(values: np.ndarray) -> np.ndarray:
        return (values - values.mean()) / (values.std() + 1e-9)

    kick, snare, change = scaled(kick), scaled(snare), scaled(change)
    starts, _ = attacks(mono[: int(LISTEN_RATE * 3 * period + LISTEN_RATE)], LISTEN_RATE)
    opening = None
    if len(starts):
        beat = (float(starts[0]) / LISTEN_RATE - first) / period
        if -0.1 < beat < 1.1 and abs(beat - round(beat)) < 0.1:
            opening = int(round(beat))
    scores = []
    for phase in range(4):
        part = [values[(phase + step) % 4 :: 4] for values in (kick, snare) for step in range(4)]
        kicks, snares = [p.mean() for p in part[:4]], [p.mean() for p in part[4:]]
        score = kicks[0] + 0.5 * kicks[2] - 0.4 * (kicks[1] + kicks[3])
        score += 0.6 * (snares[1] + snares[3] - snares[0] - snares[2])
        score += 1.5 * change[phase::4].mean()
        # A record usually begins on a one
        if opening is not None and opening % 4 == phase:
            score += 0.6
        scores.append(float(score))
    order = np.argsort(scores)[::-1]
    margin = scores[order[0]] - scores[order[1]]
    best = int(order[0])
    trust = "good" if margin > 0.8 else "fair" if margin > 0.3 else "none"
    return best, trust


def key_of(mono: np.ndarray) -> dict[str, Any]:
    """The key the notes of a record fit best, with how far to trust it and how well it fits."""
    chroma = chroma_of(mono)
    found = fitted_key(chroma)
    if found["name"]:
        note, mode = found["name"].split()
        profile = MAJOR if mode == "major" else MINOR
        found["fit"] = round(float(np.corrcoef(np.roll(profile, NOTES.index(note)), chroma)[0, 1]), 2)
    return found


def parse_key(text: str) -> str:
    """A key as `--key` takes it, such as `A minor` or `F# major`."""
    found = re.fullmatch(r"\s*([A-Ga-g])([#b]?)\s*(major|minor|maj|min|m)?\s*", text)
    if not found:
        stop(f'"{text}" is not a key; write it as "A minor" or "F# major".')
    step = NOTES.index(found[1].upper()) + {"#": 1, "b": -1, "": 0}[found[2]]
    return f"{NOTES[step % 12]} {'minor' if found[3] in ('minor', 'min', 'm') else 'major'}"


# ---------------------------------------------------------------- windows worth sampling


def windows(mono: np.ndarray, grid: Grid) -> dict[int, list[dict[str, Any]]]:
    """The best places to sample one, two, and four bars from, each starting on a downbeat, none overlapping another of its length.

    A window scores for notes that stand out of the noise (tonal), attacks on
    the grid and an even level from beat to beat (steady), and an attack at its
    start with quieter sound just before (clean); one much quieter than the
    record is, as an intro or a fade, is marked down.
    """
    length = len(mono) / LISTEN_RATE
    starts, _ = attacks(mono, LISTEN_RATE)
    times = starts / LISTEN_RATE
    beats = int((length - grid.first) / grid.period)
    level = np.full(beats + 1, -120.0)
    tone = np.zeros(beats + 1)
    on_grid = np.zeros(beats + 1)
    chromas = beat_chroma(mono, grid.first, grid.period, beats + 1)
    for k in range(beats):
        a = max(0, int(grid.beat(k) * LISTEN_RATE))
        piece = mono[a : a + int(grid.period * LISTEN_RATE)]
        if len(piece) < 1000:
            continue
        level[k] = float(dsp.db(np.sqrt((piece.astype(np.float64) ** 2).mean())))
        chroma = chromas[k]
        if chroma.sum() > 0:
            share = chroma / chroma.sum()
            tone[k] = 1 + float((share * np.log(share + 1e-12)).sum()) / math.log(12)
        on_grid[k] = float(np.any(np.abs(times - grid.beat(k)) < 0.035))
    usual = float(np.median(level[: max(1, beats)]))
    out: dict[int, list[dict[str, Any]]] = {}
    for bars in (1, 2, 4):
        found = []
        span = 4 * bars
        for first in range(grid.downbeat % 4, beats - span + 1, 4):
            start, end = grid.beat(first), grid.beat(first + span)
            if start < -0.02 or end > length + 0.05:
                continue
            piece = slice(first, first + span)
            tonal = float(tone[piece].mean())
            even = max(0.0, 1 - float(level[piece].std()) / 12)
            steady = 0.5 * float(on_grid[piece].mean()) + 0.5 * even
            a = max(0, int(start * LISTEN_RATE))
            before = mono[max(0, a - 1100) : a]
            after = mono[a : a + 1100]
            quiet_before = float(np.sqrt((before**2).mean())) if len(before) else 0.0
            clean = 1 - min(1.0, quiet_before / (float(np.sqrt((after**2).mean())) + 1e-9))
            if np.any(np.abs(times - start) < 0.04):
                clean = 0.5 + 0.5 * clean
            softer = max(0.0, usual - float(level[piece].mean()) - 4) / 20
            score = 1.2 * min(1.0, tonal * 2.5) + steady + 0.5 * clean - softer
            found.append(
                {
                    "from": round(max(0.0, start), 3),
                    "to": round(min(length, end), 3),
                    "bar": (first - grid.downbeat) // 4 + 1,
                    "score": round(score, 2),
                    "tonal": round(tonal, 2),
                    "steady": round(steady, 2),
                    "clean_start": round(clean, 2),
                }
            )
        found.sort(key=lambda one: -one["score"])
        kept: list[dict[str, Any]] = []
        for one in found:
            if all(one["from"] >= other["to"] - 0.05 or one["to"] <= other["from"] + 0.05 for other in kept):
                kept.append(one)
            if len(kept) == 3:
                break
        out[bars] = kept
    return out


def read(path: Path, bpm: float | None, key: str | None) -> dict[str, Any]:
    """Everything `read` says of a record.

    The file is decoded twice, mono for hearing it and in stereo for its
    loudness, and the two halves of the work run side by side.
    """
    named = {"name": parse_key(key), "trust": "given"} if key else None
    with ThreadPoolExecutor(3) as pool:
        full = pool.submit(decode, path, RATE, 2)
        mono = decode(path, LISTEN_RATE, 1)[0]
        if float(np.abs(mono).max(initial=0.0)) < 10 ** (-60 / 20):
            stop(f"{shown(path)} is silent.")
        stereo = full.result()
        loudness = pool.submit(dsp.loudness, stereo)
        peaks = pool.submit(dsp.true_peaks, stereo)
        grid = grid_of(mono, bpm)
        named = named or key_of(mono)
        found = windows(mono, grid)
        heard, highest = loudness.result(), float(dsp.db(peaks.result().max()))
    first = grid.bar(0) if grid.bar(0) > -0.05 else grid.bar(1)
    beats = int((len(mono) / LISTEN_RATE - grid.first) / grid.period) + 1
    return {
        "file": shown(path),
        "seconds": round(len(mono) / LISTEN_RATE, 2),
        "tempo": {"bpm": round(grid.bpm, 2), "trust": "given" if bpm else grid.trust, "or": round(grid.other, 2)},
        "downbeat": {"seconds": round(max(0.0, first), 3), "trust": grid.downbeat_trust},
        "beats": [round(grid.beat(k), 3) for k in range(beats) if grid.beat(k) >= -0.02],
        "key": named,
        "lufs": None if heard is None else round(heard, 1),
        "true_peak_db": round(highest, 1),
        "windows": {str(bars): kept for bars, kept in found.items()},
    }


def said(facts: dict[str, Any]) -> str:
    """`read`'s one line."""
    tempo, key, downbeat = facts["tempo"], facts["key"], facts["downbeat"]
    trust = {**TRUST, "given": "given"}
    name = key["name"] or "no clear key"
    line = [f"{facts['file']}: {tempo['bpm']:.4g} BPM ({trust[tempo['trust']]}; or {tempo['or']:.4g})"]
    line.append(f"first downbeat {downbeat['seconds']:.2f} s ({trust[downbeat['trust']]})")
    line.append(f"{name} ({trust[key['trust']]}{', or ' + key['or'] if key.get('or') else ''})")
    line.append(f"{facts['lufs']} LUFS, {int(facts['seconds'] // 60)}:{facts['seconds'] % 60:02.0f}")
    two = facts["windows"].get("2") or []
    if two:
        line.append(f"best 2 bars from {two[0]['from']:.2f} s")
    return ", ".join(line)


# ---------------------------------------------------------------- dust


def dusted(sound: np.ndarray, amount: float, seed: int = 1) -> np.ndarray:
    """A sound as an old record would give it back, `amount` from 0 to 1: the same sound and amount are the same result.

    In order: a slow wow and a faster flutter (the pitch moves by up to a
    quarter of a percent), saturation that keeps the peak, the top and bottom
    narrowed, and hiss 50 to 36 dB under the sound. Nothing is added that reads
    as a click.
    """
    if amount <= 0:
        return sound
    length = sound.shape[-1]
    time = np.arange(length) / RATE
    moved = np.zeros(length)
    for hertz, share in ((0.55, 0.0025), (6.3, 0.0003)):
        moved += share * amount / (2 * math.pi * hertz) * np.sin(2 * math.pi * hertz * time)
    at = np.clip((time + moved) * RATE, 0, length - 1)
    out = np.stack([np.interp(at, np.arange(length), channel) for channel in sound]).astype(np.float32)
    peak = float(np.abs(out).max()) or 1.0
    drive = 1.6 * amount
    out = (np.tanh(out / peak * drive) / math.tanh(drive) * peak).astype(np.float32)
    top = 19000 * (6000 / 19000) ** amount
    out = dsp.filtered(out, dsp.high_pass(25 + 45 * amount))
    out = dsp.filtered(out, dsp.low_pass(top))
    hiss = np.random.default_rng(seed).standard_normal(out.shape).astype(np.float32)
    hiss = dsp.filtered(dsp.filtered(hiss, dsp.low_pass(7000, 1)), dsp.high_pass(200, 1))
    rms = float(np.sqrt((out.astype(np.float64) ** 2).mean()))
    under = rms * 10 ** (-(50 - 14 * amount) / 20)
    return out + hiss * np.float32(under / (float(np.sqrt((hiss.astype(np.float64) ** 2).mean())) + 1e-12))


# ---------------------------------------------------------------- cutting


def fades(piece: np.ndarray, rise: float, fall: float) -> np.ndarray:
    """A copy of a piece faded in over `rise` seconds and out over `fall`."""
    out = piece.copy()
    first, last = (min(int(seconds * RATE), out.shape[-1]) for seconds in (rise, fall))
    if first:
        out[..., :first] *= dsp.fade(first)
    if last:
        out[..., out.shape[-1] - last :] *= dsp.fade(last)[::-1]
    return out


def zero_crossing(mono: np.ndarray, at: int, reach: float = 0.002) -> int:
    """The sample within `reach` seconds of `at` where the wave crosses zero, the nearest one, else the quietest."""
    span = int(reach * RATE)
    low, high = max(1, at - span), min(len(mono) - 1, at + span)
    if low >= high:
        return min(max(at, 0), len(mono))
    crosses = low + np.flatnonzero(np.signbit(mono[low:high]) != np.signbit(mono[low - 1 : high - 1]))
    if len(crosses):
        return int(crosses[np.abs(crosses - at).argmin()])
    return low + int(np.abs(mono[low:high]).argmin())


def cut_points(mono: np.ndarray, grid_points: Sequence[int], at_onsets: bool) -> list[int]:
    """Where each pad but the last begins: each grid point moved to the nearest attack and then to a zero crossing.

    A cut goes 2 ms before its attack, so the fade in takes nothing of it. An
    attack further than 35 ms (or a third of the step) off its grid point is not
    taken. With `at_onsets`, the points are the strongest attacks in place of
    the grid's, and where there are fewer than the pads, the longest steps are
    halved.
    """
    starts, strengths = attacks(mono, RATE)
    first, last = grid_points[0], grid_points[-1]
    step = (last - first) / (len(grid_points) - 1)
    reach = min(0.035 * RATE, step / 3)
    if at_onsets:
        inside_ = [(s, int(a)) for a, s in zip(starts, strengths) if first + step / 4 < a < last - step / 4]
        chosen = [first]
        for _, at in sorted(inside_, reverse=True):
            if len(chosen) == len(grid_points) - 1:
                break
            if all(abs(at - other) > 0.06 * RATE for other in chosen):
                chosen.append(at)
        chosen.sort()
        while len(chosen) < len(grid_points) - 1:
            ends = [*chosen[1:], last]
            widest = max(range(len(chosen)), key=lambda i: ends[i] - chosen[i])
            chosen.insert(widest + 1, (chosen[widest] + ends[widest]) // 2)
        targets = chosen
    else:
        targets = list(grid_points[:-1])
    out: list[int] = []
    for target in targets:
        near = starts[np.abs(starts - target) <= reach]
        at = int(near[np.abs(near - target).argmin()]) - int(0.002 * RATE) if len(near) else int(target)
        at = zero_crossing(mono, max(0, at))
        out.append(at if not out else max(at, out[-1] + int(0.02 * RATE)))
    return out


def chord_of(piece: np.ndarray) -> str | None:
    """The chord or note heard in a pad at the listening rate, or nothing where no note stands out.

    Only the strong peaks count, by their energy, so a pad is named for what
    carries it: one note where that holds most of it, else the major or minor
    triad that holds most.
    """
    size = 8192
    if len(piece) < 512 or float(np.sqrt((piece.astype(np.float64) ** 2).mean())) < 1e-3:
        return None
    magnitude = spectrogram(np.pad(piece, (0, max(0, size - len(piece)))), size, size // 4)
    bins = np.fft.rfftfreq(size, 1 / LISTEN_RATE)
    voiced = np.flatnonzero((bins > 55) & (bins < 2000))
    middle = magnitude[:, voiced]
    peaks = (middle > magnitude[:, voiced - 1]) & (middle >= magnitude[:, voiced + 1]) & (middle > 0.12 * middle.max(axis=1, keepdims=True))
    notes = np.round(12 * np.log2(bins[voiced] / 440) + 69).astype(int) % 12
    held = np.where(peaks, middle, 0).astype(np.float64) ** 2
    chroma = np.array([held[:, notes == note].sum() for note in range(12)])
    if chroma.sum() <= 0:
        return None
    share = chroma / chroma.sum()
    top = int(share.argmax())
    if share[top] > 0.55:
        return NOTES[top]
    fits = []
    for root in range(12):
        for third, name in ((4, ""), (3, "m")):
            fits.append((float(share[[root, (root + third) % 12, (root + 7) % 12]].sum()), f"{NOTES[root]}{name}"))
    in_chord, name = max(fits)
    return name if in_chord > 0.68 else NOTES[top] if share[top] > 0.35 else None


def picture(path: Path, mono: np.ndarray, cuts: Sequence[int], end: int, pads: Sequence[dict[str, Any]], title: str) -> None:
    """The window's waveform with its pads numbered and the note heard in each."""
    width, height, left = 1600, 420, 20
    image = Image.new("RGB", (width, height), (18, 18, 22))
    draw = ImageDraw.Draw(image)
    large, small = ImageFont.load_default(size=26), ImageFont.load_default(size=18)
    start = cuts[0]
    span = max(1, end - start)

    def x(sample: int) -> int:
        return left + int((sample - start) / span * (width - 2 * left))

    peak = float(np.abs(mono[start:end]).max()) or 1.0
    middle, half = 230, 120
    for column in range(width - 2 * left):
        a = start + column * span // (width - 2 * left)
        piece = mono[a : max(a + 1, start + (column + 1) * span // (width - 2 * left))]
        if len(piece):
            draw.line(
                [(left + column, middle - int(piece.max() / peak * half)), (left + column, middle - int(piece.min() / peak * half))],
                fill=(126, 190, 232),
            )
    for i, (cut, pad) in enumerate(zip(cuts, pads)):
        nxt = cuts[i + 1] if i + 1 < len(cuts) else end
        draw.line([(x(cut), 60), (x(cut), height - 36)], fill=(240, 196, 80), width=2)
        center = (x(cut) + x(nxt)) // 2
        draw.text((center, 80), str(pad["pad"]), fill=(255, 255, 255), font=large, anchor="mm")
        if pad.get("note"):
            draw.text((center, height - 46), pad["note"], fill=(190, 190, 200), font=small, anchor="mm")
    draw.line([(x(end), 60), (x(end), height - 36)], fill=(240, 196, 80), width=2)
    draw.text((left, 16), title, fill=(235, 235, 240), font=large)
    image.save(path)


def slice_pads(args: argparse.Namespace) -> None:
    """The `slice` command."""
    path, folder = source(args.file), inside(args.out)
    if not 1 <= args.bars <= 16 or not 2 <= args.pads <= 64:
        stop("--bars is 1 to 16 and --pads 2 to 64.")
    with ThreadPoolExecutor(1) as pool:
        full = pool.submit(decode, path, RATE, 2)
        mono = decode(path, LISTEN_RATE, 1)[0]
        grid = grid_of(mono, args.bpm)
        stereo = full.result()
    seconds = stereo.shape[1] / RATE
    beat = grid.nearest_beat(args.start)
    start = grid.beat(beat)
    length = 4 * args.bars * grid.period
    if start < -0.05 or start + length > seconds + 0.05:
        stop(f"{args.bars} bars at {grid.bpm:.4g} BPM are {length:.1f} s, and from {max(0.0, start):.2f} s the file has {seconds - start:.1f} s.")
    if args.dust:
        first, last = max(0, int((start - 0.25) * RATE)), min(stereo.shape[1], int((start + length + 0.25) * RATE))
        stereo[:, first:last] = dusted(stereo[:, first:last], args.dust)
    heard = stereo.mean(axis=0)
    points = [int(round((start + i * length / args.pads) * RATE)) for i in range(args.pads + 1)]
    points = [min(stereo.shape[1], max(0, p)) for p in points]
    end = points[-1]
    cuts = cut_points(heard, points, args.at == "onsets")
    pads = []
    (folder / "pads").mkdir(parents=True, exist_ok=True)
    for old in (folder / "pads").glob("[0-9][0-9].wav"):
        old.unlink()
    for number, cut in enumerate(cuts, 1):
        nxt = cuts[number] if number < len(cuts) else end
        piece = fades(stereo[:, cut:nxt], 0.002, 0.004)
        name = f"pads/{number:02d}.wav"
        write_wav(folder / name, piece)
        low = int(cut / RATE * LISTEN_RATE)
        loud = dsp.loudness(piece) if piece.shape[1] >= 0.4 * RATE else None
        rms = float(dsp.db(np.sqrt((piece.astype(np.float64) ** 2).mean())))
        pads.append(
            {
                "pad": number,
                "file": name,
                "start": round(cut / RATE, 4),
                "seconds": round(piece.shape[1] / RATE, 4),
                "beat": round((cut / RATE - start) / grid.period, 2),
                "note": chord_of(mono[low : low + int(piece.shape[1] / RATE * LISTEN_RATE)]),
                "level_db": round(rms, 1),
                "lufs": None if loud is None else round(loud, 1),
            }
        )
    found = key_of(mono[int(max(0.0, start) * LISTEN_RATE) : int((start + length) * LISTEN_RATE)])
    made = {
        "source": shown(path),
        "bpm": round(grid.bpm, 2),
        "bars": args.bars,
        "from": round(max(0.0, start), 3),
        "to": round(end / RATE, 3),
        "key": found["name"],
        "key_trust": found["trust"],
        "cut": args.at,
        "dust": args.dust,
        "choke": True,
        "pads": pads,
    }
    save_json(folder / "pads.json", made)
    title = f"{shown(path)}  {args.bars} bar{'s' if args.bars > 1 else ''} from {made['from']:.2f} s  {grid.bpm:.4g} BPM  {found['name'] or ''}"
    picture(folder / "pads.png", heard, cuts, end, pads, title)
    moved = max(0.0, start) - args.start
    print(f"{shown(folder)}: {len(pads)} pads of {args.bars} bars at {grid.bpm:.4g} BPM, {found['name'] or 'no clear key'}, from {made['from']:.2f} s", end="")
    print(f" (moved {moved:+.2f} s onto the beat)" if abs(moved) > 0.02 else "")
    for pad in pads:
        print(f"  {pad['pad']:2d}  {pad['start']:7.2f} s  {pad['seconds']:.2f} s  beat {pad['beat']:5.2f}  {pad['note'] or '-':4s} {pad['level_db']:6.1f} dBFS")
    print(f"picture: {shown(folder / 'pads.png')}; pads.json beside it")


# ---------------------------------------------------------------- single hits


@dataclass
class Found:
    """One attack of a break, as a candidate for a single hit."""

    start: int
    stop: int
    seconds: float
    scores: dict[str, float]


def candidates(stereo: np.ndarray) -> list[Found]:
    """Every attack with how well it serves as each kind of hit.

    Its spectrum says what it is: a kick is nearly all under 400 Hz, a closed
    hat nearly all over 6 kHz and short, a snare a body around 200 Hz with
    noise above, and a clap noise in the middle with no body, struck in quick
    bursts. How well it serves also counts how quiet what came before had
    fallen, and how much room it has to ring before the next.
    """
    heard = stereo.mean(axis=0)
    starts, _ = attacks(heard, RATE)
    out = []
    loudest = float(np.abs(heard).max()) or 1.0
    for i, start in enumerate(starts):
        after = int(starts[i + 1]) if i + 1 < len(starts) else len(heard)
        piece = heard[start : min(after, start + int(0.5 * RATE))]
        if len(piece) < int(0.03 * RATE) or float(np.abs(piece).max()) < 0.04 * loudest:
            continue
        head = piece[: int(0.12 * RATE)]
        spectrum = np.abs(np.fft.rfft(head * np.hanning(len(head)), 8192 if len(head) <= 8192 else dsp.fft_size(len(head)))) ** 2
        bins = np.linspace(0, RATE / 2, len(spectrum))
        total = float(spectrum.sum()) or 1.0

        sub, body, mid, top, air = (float(spectrum[(bins >= low) & (bins < high)].sum()) / total for low, high in HIT_BANDS)
        step = int(0.005 * RATE)
        level = np.sqrt(np.array([(piece[a : a + step] ** 2).mean() for a in range(0, len(piece) - step, step)]) + 1e-12)
        peak = float(level.max())
        fallen = np.flatnonzero(level[int(level.argmax()) :] < peak * 0.1)
        decay = float(fallen[0] * 0.005) if len(fallen) else len(level) * 0.005
        before = heard[max(0, start - int(0.04 * RATE)) : start]
        dirt = float(np.sqrt((before**2).mean())) / (peak + 1e-9) if len(before) else 0.0
        room = min(1.0, (after - start) / RATE / 0.25)
        relative = float(np.abs(piece).max()) / loudest
        early = level[: int(0.04 / 0.005)]
        bursts = int(((early[1:-1] > early[:-2]) & (early[1:-1] > early[2:]) & (early[1:-1] > 0.4 * peak)).sum()) if len(early) > 2 else 0
        low = sub + body
        clean = max(0.0, 1 - 2 * dirt) * (0.4 + 0.6 * room)
        scores = {
            "kick": (low - 0.55) * 2 * min(1.0, relative * 2) if low > 0.55 and air < 0.15 else 0.0,
            "snare": min(1.0, body + mid + top) * min(1.0, relative * 2) if body > 0.05 and mid + top > 0.3 and low < 0.6 and decay > 0.03 else 0.0,
            "hat": (air + top - 0.4) * min(1.0, relative * 8) if air + top > 0.65 and low + body < 0.1 and decay < 0.15 else 0.0,
            "clap": (mid + top) * (0.6 + 0.2 * min(2, bursts)) * min(1.0, relative * 2)
            if relative > 0.2 and low < 0.08 and mid + top > 0.6 and air < 0.45 and decay < 0.3 else 0.0,
        }
        out.append(Found(int(start), int(after), decay, {kind: max(0.0, value) * clean for kind, value in scores.items()}))
    return out


def one_hit(stereo: np.ndarray, found: Found, kind: str) -> tuple[np.ndarray, int]:
    """A hit cut out of a break, from 2 ms before its attack to where it has fallen away or the next begins, faded at both ends."""
    heard = stereo.mean(axis=0)
    start = zero_crossing(heard, max(0, found.start - int(0.002 * RATE)))
    end = min(found.stop - int(0.003 * RATE), start + int(HIT_LONGEST[kind] * RATE))
    end = max(end, start + int(0.04 * RATE))
    piece = stereo[:, start:end]
    level = np.abs(piece).max(axis=0)
    loud = np.flatnonzero(level > level.max() * 10 ** (-42 / 20))
    keep = min(piece.shape[1], (int(loud[-1]) if len(loud) else 0) + int(0.02 * RATE))
    piece = piece[:, : max(keep, int(0.04 * RATE))]
    return fades(piece, 0.001, max(0.01, piece.shape[1] / RATE * 0.25)), start


def hits(args: argparse.Namespace) -> None:
    """The `hits` command."""
    path, folder = source(args.file), inside(args.out)
    wanted = [kind.strip() for kind in (args.only or "kick,snare,hat,clap").split(",") if kind.strip()]
    chosen = {}
    for text in args.at or []:
        kind, _, seconds = text.partition("=")
        try:
            chosen[kind] = float(seconds)
        except ValueError:
            stop(f'--at takes a kind and a second, as kick=3.21, not "{text}".')
    for kind in [*wanted, *chosen]:
        if kind not in HIT_PADS:
            stop(f'"{kind}" is not a hit; choose from {", ".join(HIT_PADS)}.')
    stereo = decode(path, RATE, 2)
    if args.dust:
        stereo = dusted(stereo, args.dust)
    every = candidates(stereo)
    if not every:
        stop(f"{shown(path)} has no attack to take a hit from.")
    index = folder / "pads.json"
    before: dict[str, Any] = {}
    if index.is_file():
        before = load_json(index)
        if before.get("kind") != "hits":
            stop(f"{shown(index)} holds chops, not hits; give the hits a folder of their own.")
    pads = {pad["name"]: pad for pad in before.get("pads", [])}
    missing = []
    taken: set[int] = set()
    for kind in [*wanted, *(k for k in chosen if k not in wanted)]:
        if kind in chosen:
            found = min(every, key=lambda f: abs(f.start / RATE - chosen[kind]))
        else:
            ranked = sorted((f for f in every if f.scores[kind] > 0.08 and f.start not in taken), key=lambda f: -f.scores[kind])
            if not ranked:
                missing.append(kind)
                continue
            found = ranked[0]
        taken.add(found.start)
        piece, start = one_hit(stereo, found, kind)
        gain = HIT_PEAKS[kind] - float(dsp.db(max(float(np.abs(piece).max()), 1e-6)))
        piece = piece * np.float32(dsp.gain(gain))
        name = f"{kind}.wav"
        write_wav(folder / name, piece)
        pads[kind] = {
            "pad": HIT_PADS[kind],
            "name": kind,
            "file": name,
            "source": shown(path),
            "start": round(start / RATE, 4),
            "seconds": round(piece.shape[1] / RATE, 4),
            "gain_db": round(gain, 1),
        }
    if not pads:
        stop(f"no {', '.join(missing)} stands out in {shown(path)}; try a drums stem or another break, or name a second with --at.")
    save_json(index, {"kind": "hits", "choke": False, "pads": sorted(pads.values(), key=lambda pad: pad["pad"])})
    print(f"{shown(folder)}: " + ", ".join(f"{p['name']} (pad {p['pad']}) at {p['start']:.2f} s, {p['seconds']:.2f} s" for p in sorted(pads.values(), key=lambda p: p["pad"])))
    for kind in wanted:
        others = sorted((f for f in every if f.scores[kind] > 0.08), key=lambda f: -f.scores[kind])[1:4]
        if others:
            print(f"  other {kind}s at " + ", ".join(f"{f.start / RATE:.2f}" for f in others) + " s")
    if missing:
        print(f"NOTE: no {' or '.join(missing)} stands out in {shown(path)}; nothing was written for it.")


# ---------------------------------------------------------------- loops and voices


def stretched(piece: np.ndarray, factor: float, semitones: float) -> np.ndarray:
    """A sound at `factor` times its speed and `semitones` higher, the two independent."""
    if abs(factor - 1) < 1e-4 and not semitones:
        return piece.copy()
    return time_stretch(piece, RATE, stretch_factor=factor, pitch_shift_in_semitones=semitones, high_quality=True)


def loop(args: argparse.Namespace) -> None:
    """The `loop` command."""
    path, out = source(args.file), inside(args.out)
    if not 1 <= args.bars <= 64 or not 40 <= args.bpm <= 220 or not -12 <= args.semitones <= 12:
        stop("--bars is 1 to 64, --bpm 40 to 220, and --semitones -12 to 12.")
    mono = decode(path, LISTEN_RATE, 1)[0]
    if args.source_bpm and args.start is not None:
        own, start = args.source_bpm, args.start
    else:
        grid = grid_of(mono, args.source_bpm)
        own = grid.bpm
        start = max(0.0, grid.bar(0) if grid.bar(0) > -0.05 else grid.bar(1)) if args.start is None else grid.beat(grid.nearest_beat(args.start))
    stereo = decode(path, RATE, 2)
    factor = args.bpm / own
    if not 0.6 <= factor <= 1.6:
        stop(f"the source is at {own:.4g} BPM and {args.bpm:.4g} was asked: a stretch of {factor:.2f} will not hold up; choose a tempo nearer to it, or give --source-bpm.")
    length = round(args.bars * 4 * 60 / args.bpm * RATE)
    extra = int(0.25 * RATE)
    first = max(0, int(round(start * RATE)))
    wanted = int(math.ceil((length + extra) * factor)) + 64
    piece = stereo[:, first : first + wanted]
    if piece.shape[1] < int(length * factor) - int(0.02 * RATE):
        stop(f"from {start:.2f} s the file has {piece.shape[1] / RATE:.1f} s, and {args.bars} bars need {length * factor / RATE:.1f} s.")
    if args.dust:
        piece = dusted(piece, args.dust)
    made = stretched(piece, factor, args.semitones)
    if made.shape[1] < length:
        made = np.pad(made, ((0, 0), (0, length - made.shape[1])))
    out_sound = made[:, :length].copy()
    over = min(int(0.01 * RATE), made.shape[1] - length, length // 8)
    if over > 32:
        # What would have come after the end fades out under the start, so the last sample runs on into the first
        ramp = np.linspace(0.0, 1.0, over, dtype=np.float32)
        out_sound[:, :over] = out_sound[:, :over] * ramp + made[:, length : length + over] * (1 - ramp)
    else:
        out_sound = fades(out_sound, 0.003, 0.003)
    write_wav(out, out_sound)
    note_source(out, path, f"{args.bars} bars from {start:.2f} s")
    print(
        f"{shown(out)}: {args.bars} bars at {args.bpm:.4g} BPM, {length} samples ({length / RATE:.3f} s), from {start:.2f} s of {shown(path)} "
        f"at {own:.4g} BPM, stretched {100 * (factor - 1):+.1f}%, {args.semitones:+g} semitones"
    )


def note_source(out: Path, recording: Path, taken: str) -> None:
    """Write `<out>.json` beside a loop or a voice track, so a score's credits name the recording it came from."""
    save_json(out.with_name(out.name + ".json"), {"source": shown(recording), "taken": taken})


def phrases(sound: np.ndarray) -> list[tuple[int, int]]:
    """The (start, end) samples of each stretch of voice, pauses under 0.18 s joined, each start where the sound leaves silence."""
    heard = sound.mean(axis=0)
    step = RATE // 200
    count = len(heard) // step
    if not count:
        return []
    level = np.sqrt((heard[: count * step].reshape(count, step).astype(np.float64) ** 2).mean(axis=1))
    loud = float(np.percentile(level, 98))
    threshold = max(loud * 10 ** (-24 / 20), 10 ** (-52 / 20))
    on = level > threshold
    edges = np.flatnonzero(np.diff(np.concatenate(([0], on.astype(np.int8), [0]))))
    runs_ = [[int(a), int(b)] for a, b in zip(edges[::2], edges[1::2])]
    joined: list[list[int]] = []
    for a, b in runs_:
        if joined and a - joined[-1][1] < 36:
            joined[-1][1] = b
        else:
            joined.append([a, b])
    out = []
    for a, b in joined:
        if b - a < 14:
            continue
        start = a
        while start > 0 and a - start < 24 and level[start - 1] > threshold * 0.3:
            start -= 1
        out.append((start * step, min(len(heard), b * step + step * 6)))
    return out


def voice(args: argparse.Namespace) -> None:
    """The `voice` command."""
    path, out = source(args.file), inside(args.out)
    if not 40 <= args.bpm <= 220 or not 1 <= args.at <= 500:
        stop("--bpm is 40 to 220 and --at a bar from 1.")
    if args.snap not in (0, 4, 8, 16):
        stop("--snap is 16, 8, 4, or 0 to leave the timing as sung.")
    stereo = decode(path, RATE, 2)
    start, end = args.start or 0.0, args.end if args.end is not None else math.inf
    spoken = [(a, b) for a, b in phrases(stereo) if start <= a / RATE < end]
    if not spoken:
        stop(f"no voice is heard in {shown(path)}{'' if args.start is None and args.end is None else ' between those seconds'}.")
    song_grid = None
    if args.song:
        song_grid = grid_of(decode(source(args.song), LISTEN_RATE, 1)[0], args.source_bpm)
    if args.source_bpm:
        own = args.source_bpm
    elif song_grid:
        own = song_grid.bpm
    else:
        grid = grid_of(decode(path, LISTEN_RATE, 1)[0])
        if grid.trust != "good":
            stop("the stem's own tempo is not clear; give --source-bpm, the tempo it was generated at, or --song, the recording it came from.")
        own = grid.bpm
    for folded_ in (own, own * 2, own / 2):
        if abs(args.bpm / folded_ - 1) <= STRETCH:
            own = folded_
            break
    else:
        stop(f"the voice is at {own:.1f} BPM and the beat at {args.bpm:.4g}: more than {STRETCH:.0%} apart. Generate it again at the beat's tempo.")
    factor = args.bpm / own
    made = stretched(stereo, factor, 0.0)
    scaled = [(int(a / factor), min(made.shape[1], int(b / factor))) for a, b in spoken]
    beat = 60 / args.bpm * RATE
    bar = 4 * beat
    first = scaled[0][0]
    offset = 0.0
    if song_grid:
        song_bar = 4 * song_grid.period / factor * RATE
        phase = (first - song_grid.bar(0) / factor * RATE) % song_bar
        offset = phase / song_bar * bar
        # Near the end of a bar it is a pickup into the next
        if offset > bar - beat:
            offset -= bar
    target = (args.at - 1) * bar + offset
    shift = target - first
    step = bar / args.snap if args.snap else 0.0
    placed: list[tuple[int, int, int]] = []
    for a, b in scaled:
        to = a + shift
        if step:
            to = round(to / step) * step
        placed.append((a, b, int(round(to))))
    if placed[0][2] < 0:
        stop(f"the first word would come before the piece begins; place it on bar {args.at + 1} or later.")
    length = max(to + b - a for a, b, to in placed) + int(0.05 * RATE)
    length = int(math.ceil(length / bar) * bar)
    canvas = np.zeros((2, length), np.float32)
    lead = int(0.01 * RATE)
    for i, (a, b, to) in enumerate(placed):
        take = max(0, a - lead)
        end = b
        if i + 1 < len(placed):
            end = min(b, scaled[i + 1][0] - lead, a + (placed[i + 1][2] - lead - to))
        piece = made[:, take:end]
        piece = fades(piece, (a - take) / RATE, min(0.04, piece.shape[1] / RATE / 3))
        at = to - (a - take)
        if at < 0:
            piece, at = piece[:, -at:], 0
        canvas[:, at : at + piece.shape[1]] += piece[:, : length - at]
    write_wav(out, canvas)
    record = source(args.song) if args.song else path
    note_source(out, record, "the voice" if args.song is None else f"the voice split as {shown(path)}")
    moves = [(to - (a + shift)) / RATE for a, _, to in placed]
    print(
        f"{shown(out)}: {len(placed)} phrases, stretched {100 * (factor - 1):+.1f}% (from {own:.1f} to {args.bpm:.4g} BPM), "
        f"shifted {shift / RATE:+.3f} s, phrases moved {min(moves):+.3f} to {max(moves):+.3f} s onto the grid. Lay it at \"1\"."
    )
    for a, b, to in placed:
        whole, beats_in = divmod(round(to / beat, 2), 4)
        print(f"  bar {int(whole) + 1}, beat {beats_in + 1:.2f}  {to / RATE:7.3f} s  {(b - a) / RATE:.2f} s long")


# ---------------------------------------------------------------- the command


def main(argv: list[str] | None = None) -> None:
    """The command."""
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = ap.add_subparsers(dest="command", required=True)
    one = sub.add_parser("read", help="tempo, beats, downbeat, key, loudness, and the best windows")
    one.add_argument("file")
    one.add_argument("--bpm", type=float)
    one.add_argument("--key")
    one = sub.add_parser("slice", help="cut a window into pads")
    one.add_argument("file")
    one.add_argument("--from", dest="start", type=float, required=True)
    one.add_argument("--bars", type=int, required=True)
    one.add_argument("--pads", type=int, default=16)
    one.add_argument("--at", choices=("grid", "onsets"), default="grid")
    one.add_argument("--bpm", type=float)
    one.add_argument("--dust", type=float, default=0.0)
    one.add_argument("--out", required=True)
    one = sub.add_parser("hits", help="single drum hits from a break")
    one.add_argument("file")
    one.add_argument("--out", required=True)
    one.add_argument("--only")
    one.add_argument("--at", action="append")
    one.add_argument("--dust", type=float, default=0.0)
    one = sub.add_parser("loop", help="exactly N bars at a tempo")
    one.add_argument("file")
    one.add_argument("--bars", type=int, required=True)
    one.add_argument("--bpm", type=float, required=True)
    one.add_argument("--from", dest="start", type=float)
    one.add_argument("--semitones", type=float, default=0.0)
    one.add_argument("--source-bpm", type=float)
    one.add_argument("--dust", type=float, default=0.0)
    one.add_argument("--out", required=True)
    one = sub.add_parser("voice", help="a vocal stem lined up to the beat")
    one.add_argument("file")
    one.add_argument("--bpm", type=float, required=True)
    one.add_argument("--at", type=int, required=True)
    one.add_argument("--song")
    one.add_argument("--source-bpm", type=float)
    one.add_argument("--snap", type=int, default=16)
    one.add_argument("--from", dest="start", type=float)
    one.add_argument("--to", dest="end", type=float)
    one.add_argument("--out", required=True)
    args = ap.parse_args(argv)
    dust = getattr(args, "dust", 0.0)
    if not 0 <= dust <= 1:
        stop("--dust goes from 0 to 1.")
    for name in ("bpm", "source_bpm"):
        value = getattr(args, name, None)
        if value is not None and not 40 <= value <= 220:
            stop(f"--{name.replace('_', '-')} goes from 40 to 220.")
    if args.command == "read":
        facts = read(source(args.file), args.bpm, args.key)
        print(said(facts))
        print(json.dumps(facts))
    elif args.command == "slice":
        slice_pads(args)
    elif args.command == "hits":
        hits(args)
    elif args.command == "loop":
        loop(args)
    else:
        voice(args)


if __name__ == "__main__":
    main()
