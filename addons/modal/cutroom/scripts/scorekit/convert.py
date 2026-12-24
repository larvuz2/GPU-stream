# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Turns the downloaded recordings into the instruments a score plays: run once, as the image is built.

    python3 -m scorekit.convert build RAW_DIR OUT_DIR    convert the recordings of RAW_DIR
    python3 -m scorekit.convert verify OUT_DIR           read every file back, and fail on a missing or silent one
    python3 -m scorekit.convert pins RAW_DIR             the checksum of every file of RAW_DIR the instruments use

RAW_DIR holds a folder a source, named as in `recordings.SOURCES`, with the
files at the paths the source keeps them at. OUT_DIR is what `library` reads:

- `index.json`: every instrument's name, range, character, and source, and
  every source's author and license; a file of its own for each instrument
  (`<name>.json`) with its zones and which of them each key plays.
- the recordings, FLAC at 16 bits, or the sound font's own Ogg Vorbis.
- `licenses/<source>/`: each source's license as it came.

**What is done to a recording,** and why a sampler of its own is worth it:

- *Trimmed.* The silence before a note is cut to its onset, which is kept as a
  place in the file (`onset`), so a note is heard on its beat: a bow's swell
  starts before it. A dying note ends in a fade where it sinks into the room's
  noise, never in a cut.
- *Cleaned,* where the recording is quiet: each moment's spectrum is lowered,
  by at most 14 dB, where it is no louder than the steady hiss under it.
- *Freed of ticks.* A tick of the stool or the bow in a note that is ringing, a
  few milliseconds of high end well over what is around them, is brought down
  to it.
- *Steadied,* where the note is held. A player leans into a long note and lets
  it sink by ten decibels and more, and no two takes alike; three quarters of
  that are taken out, slowly enough to leave the vibrato, since how a held
  note grows is for the score's velocities and volume to say.
- *Tuned.* The pitch is measured from the first partials, as the ear weighs
  them, and kept in the zone, so a note plays in equal temperament at A = 440
  whatever the instrument was tuned to.
- *Leveled.* Each file is stored near full scale, and what a key plays carries
  the gain that brings every take of an instrument to one loudness, so a
  harder note is always a louder one though takes were recorded at different
  levels. The register's own balance is kept, within 4 dB.
- *Looped,* where the instrument can hold a note: from the end of the
  recording back to a place that matches it. The place is the best match in
  waveform within reach, which keeps a solo player's vibrato in step, and the
  crossfade between them keeps the power constant at whatever likeness was
  found, so the seam neither dips nor swells.

It imports the standard library, NumPy, and Pedalboard, which reads and writes
the files.
"""

from __future__ import annotations

import hashlib
import io
import json
import os
import re
import shutil
import sys
from concurrent.futures import ProcessPoolExecutor
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import numpy as np
from pedalboard.io import AudioFile

from . import dsp, recordings, soundfont

Zone = dict[str, Any]
SEMITONES = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11, "#": 1, "b": -1}
PEAK = 0.89
"""How high a stored recording peaks: 1 dB under full scale."""
VELOCITY_SPLITS = {1: (), 2: (72,), 3: (52, 92), 4: (40, 68, 96), 5: (32, 56, 80, 104)}
"""The velocity each take but the first starts at, by how many takes a note has."""
LAYER_COST = 2.5
"""How many semitones of retuning a take of the wrong loudness is worth avoiding with."""
GM_HITS = {
    "kick-2": 35, "kick": 36, "side-stick": 37, "snare": 38, "clap": 39, "snare-2": 40, "tom-floor-low": 41, "hat": 42,
    "tom-floor": 43, "hat-pedal": 44, "tom-low": 45, "hat-open": 46, "tom-mid": 47, "tom-mid-high": 48, "crash": 49,
    "tom-high": 50, "ride": 51, "china": 52, "ride-bell": 53, "tambourine": 54, "splash": 55, "cowbell": 56, "crash-2": 57,
    "vibraslap": 58, "ride-2": 59, "bongo-high": 60, "bongo-low": 61, "conga-mute": 62, "conga-high": 63, "conga-low": 64,
    "timbale-high": 65, "timbale-low": 66, "agogo-high": 67, "agogo-low": 68, "cabasa": 69, "maracas": 70,
    "whistle-short": 71, "whistle-long": 72, "guiro-short": 73, "guiro-long": 74, "claves": 75, "woodblock-high": 76,
    "woodblock-low": 77, "cuica-mute": 78, "cuica-open": 79, "triangle-mute": 80, "triangle": 81,
}  # fmt: skip
"""General MIDI's percussion keys by the names a score gives them."""


@dataclass(frozen=True)
class Job:
    """One recording to convert, and what is known of it before it is heard."""

    source: Path
    out: Path
    """Where it goes, relative to the folder the instruments are in."""
    root: Path
    key: float | None = None
    """The key it should sound near, or nothing for a sound with no pitch."""
    partial: float = 1.0
    partials: int = 8
    held: bool = False
    seconds: float = 12.0
    clean: bool = False
    swell: bool = False


def key_of(name: str) -> int:
    """The MIDI key of a note's name, middle C being C4."""
    letter, accidental, octave = re.fullmatch(r"([A-Ga-g])([#b]?)(-?\d+)", name).groups()
    return 12 * (int(octave) + 1) + SEMITONES[letter.upper()] + SEMITONES.get(accidental, 0)


def slug(name: str) -> str:
    """An instrument's name as a file's."""
    return re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-")


def read(source: Path | io.BytesIO) -> tuple[np.ndarray, int]:
    """A sound file as float32 (channels, samples), and its rate."""
    with AudioFile(source if isinstance(source, io.BytesIO) else str(source)) as file:
        return file.read(file.frames), int(file.samplerate)


def envelope(sound: np.ndarray, rate: int, window: float = 0.01) -> tuple[np.ndarray, int]:
    """A sound's RMS level in decibels over each `window` seconds, and how many samples a step is."""
    step = max(1, int(window * rate))
    steps = sound.shape[-1] // step
    power = (sound[..., : steps * step] ** 2).mean(0).reshape(steps, step).mean(1)
    return 10 * np.log10(power + 1e-14), step


def cleaned(sound: np.ndarray, rate: int) -> np.ndarray:
    """A recording with the steady hiss under it lowered by up to 14 dB.

    The hiss is what is left in the quietest tenth of the moments of each
    frequency, smoothed across its neighbors so that a string still ringing at
    the end, a peak among them, is not taken for noise.
    """
    size, hop = 4096, 1024
    window = np.sqrt(np.hanning(size + 1)[:-1]).astype(np.float32)
    padded = np.pad(sound, ((0, 0), (size, size + hop)))
    frames = np.lib.stride_tricks.sliding_window_view(padded, size, axis=-1)[:, ::hop]
    spectrum = np.fft.rfft(frames * window, axis=-1)
    power = np.abs(spectrum) ** 2
    heard = power[:, 5:-5] if power.shape[1] > 30 else power
    quiet = np.percentile(heard, 10, axis=1) / 0.105
    reach = 40
    wide = np.lib.stride_tricks.sliding_window_view(np.pad(quiet, ((0, 0), (reach, reach)), mode="reflect"), 2 * reach + 1, axis=-1)
    hiss = np.median(wide, axis=-1)[:, None]
    smooth = (np.roll(power, 1, 1) + power + np.roll(power, -1, 1)) / 3
    smooth = (np.roll(smooth, 1, 2) + smooth + np.roll(smooth, -1, 2)) / 3
    kept = np.fft.irfft(spectrum * np.clip(1 - 1.5 * hiss / np.maximum(smooth, 1e-20), 0.2, 1), axis=-1) * window
    out = np.zeros_like(padded)
    for start in range(4):
        part = kept[:, start::4]
        flat = part.reshape(part.shape[0], -1)
        out[:, start * hop : start * hop + flat.shape[1]] += flat
    return (out[:, size : size + sound.shape[1]] / 2).astype(np.float32)


def unticked(sound: np.ndarray, rate: int, after: int) -> np.ndarray:
    """A recording with each tick that comes later than `after` samples lowered to the sound around it.

    A tick is a moment whose high end stands over that of the 80 ms on each
    side of it, by more on the side it is followed by: a string's own regular
    pulses stand over nothing but the gaps between them, and a new attack is
    followed by its note.
    """
    high = dsp.filtered(sound, lambda f: 1 / (1 + (4000 / np.maximum(f, 1)) ** 8), rate)
    step = rate // 1000
    steps = sound.shape[1] // step
    level = np.abs(high[:, : steps * step]).reshape(-1, steps, step).max((0, 2))
    near, far = 6, 80
    if steps < 4 * far:
        return sound
    around = np.lib.stride_tricks.sliding_window_view(np.pad(level, far), far - near).max(1)
    before, behind = around[:steps], around[far + near + 1 : far + near + 1 + steps]
    floor = np.abs(sound).max() * 10 ** (-65 / 20)
    ticks = (level > 3 * behind) & (level > 1.5 * before) & (level > floor)
    ticks[: after // step + 100] = False
    ticks[-far:] = False
    if not ticks.any():
        return sound
    lowered = np.ones(steps)
    for at in np.nonzero(ticks)[0]:
        span = slice(max(0, at - near), at + near + 1)
        lowered[span] = np.minimum(lowered[span], np.minimum(1, max(behind[at], floor / 4) / np.maximum(level[span], 1e-9)))
    lowered = dsp.sliding_min(lowered, 1)
    gain = np.interp(np.arange(sound.shape[1]), (np.arange(steps) + 0.5) * step, lowered)
    return (sound - high * (1 - gain)).astype(np.float32)


def steadied(sound: np.ndarray, rate: int) -> np.ndarray:
    """A held note with three quarters of its slow swells and sinkings taken out, its attack left as it is."""
    level, step = envelope(sound, rate, 0.05)
    held = np.nonzero(level > np.percentile(level, 75) - 15)[0]
    first, last = held[0], held[-1]
    window = np.hanning(11)[1:-1]
    padded = np.pad(level[first : last + 1], 4, mode="edge")
    slow = np.convolve(padded, window / window.sum(), "valid")
    # What the note is in its first fifth of a second is its attack, moved as a whole
    slow[: min(4, len(slow))] = slow[min(4, len(slow) - 1)]
    moved = np.clip(0.75 * (np.median(slow) - slow), -12, 9)
    moved = np.interp(np.arange(len(level)), np.arange(first, last + 1), moved)
    gain = dsp.gain(np.interp(np.arange(sound.shape[1]), (np.arange(len(level)) + 0.5) * step, moved))
    return (sound * gain).astype(np.float32)


def pitch(sound: np.ndarray, rate: int, expected: float, held: bool = False, partial: float = 1.0, partials: int = 8) -> float:
    """The key, with its fraction, a recorded note sounds as, looked for within a semitone of the one it should be.

    Each of the first partials is found as the center of the power around where
    it should lie, which takes in a vibrato or a section's spread, and they are
    averaged by their strength. A plucked or struck string is measured early,
    since it starts sharp and is heard by its start; a bell or a drum, which
    is measured by one partial, for as long as a held note.
    """
    start = int((0.4 if held else 0.06) * rate)
    mono = sound.sum(0)[start : start + int((3.0 if held or partials == 1 else 0.9) * rate)]
    size = max(1 << 19, dsp.fft_size(len(mono)))
    power = np.abs(np.fft.rfft(mono * np.hanning(len(mono)), size)) ** 2
    note = 440 * 2 ** ((expected - 69) / 12) * partial
    off = 0.0
    for reach in (90, 45, 30):
        found = []
        for harmonic in range(1, partials + 1):
            middle = note * harmonic * 2 ** (off / 1200)
            if middle > min(6000, rate * 0.45) and found:
                break
            low, high = (int(middle * 2 ** (side * reach / 1200) * size / rate) for side in (-1, 1))
            band = power[low : high + 2]
            strong = np.where(band > band.max() * 0.03, band, 0)
            cents = 1200 * np.log2((np.arange(low, low + len(band)) * rate / size) / (note * harmonic))
            found.append((np.sqrt(band.max()), float((cents * strong).sum() / strong.sum())))
        strongest = max(strength for strength, _ in found)
        kept = [(strength, cents) for strength, cents in found if strength > strongest * 0.03]
        off = sum(strength * cents for strength, cents in kept) / sum(strength for strength, _ in kept)
    return expected + off / 100


def looped(sound: np.ndarray, rate: int) -> tuple[np.ndarray, list[int] | None]:
    """A held note cut at the end of its steady part, faded there into the place it goes back to, and that loop.

    Nothing where the steady part is too short to loop, and the note then ends
    where its recording does.
    """
    level, step = envelope(sound, rate, 0.05)
    steady = np.median(level)
    held = np.nonzero(level > steady - 5)[0]
    end = min(int(held[-1] - 2) * step, sound.shape[1])
    cross = int(0.5 * rate)
    first = int(max(1.0 * rate, (held[0] + 6) * step))
    if end - first < 2 * cross + int(0.5 * rate):
        cross = int(0.15 * rate)
        first = int(max(0.35 * rate, (held[0] + 3) * step))
        if end - first < 3 * cross:
            return sound, None
    mono = sound.sum(0).astype(np.float64)
    tail = mono[end - cross : end]
    # The loop starts anywhere in the first part of what is steady, and stays at least half of it long
    region = mono[first - cross if first >= cross else 0 : first + max(1, (end - first) // 2)]
    size = dsp.fft_size(len(region) + cross)
    match = np.fft.irfft(np.fft.rfft(region, size) * np.conj(np.fft.rfft(tail, size)), size)[: len(region) - cross + 1]
    total = np.concatenate([[0], np.cumsum(region**2)])
    power = total[cross:] - total[:-cross]
    likeness = match[: len(power)] / np.sqrt(np.maximum(power * (tail**2).sum(), 1e-20))
    best = int(np.argmax(likeness))
    start = (first - cross if first >= cross else 0) + best + cross
    likeness = float(np.clip(likeness[best], 0, 1))
    out = sound[:, :end].copy()
    # The two ends are brought to one level along the loop, so each pass does not swell or sink
    before, after = (float(np.sqrt((sound[:, at - cross : at] ** 2).mean())) for at in (start, end))
    drift = float(np.clip(before / max(after, 1e-9), 0.5, 2))
    out[:, start:end] *= drift ** np.linspace(0, 1, end - start, dtype=np.float32)
    angle = np.linspace(0, np.pi / 2, cross)
    leaving, coming = np.cos(angle), np.sin(angle)
    even = np.sqrt(1 + likeness * np.sin(2 * angle))
    out[:, end - cross : end] = (out[:, end - cross : end] * leaving + sound[:, start - cross : start] * coming) / even
    return out, [start, end]


def level_of(sound: np.ndarray, rate: int, loop: list[int] | None = None) -> float:
    """How loud a note is, in LUFS: a held one along its loop, another at its loudest fifth of a second."""
    if loop:
        return float(dsp.lufs(np.median(dsp.weighted_power(sound[:, loop[0] : loop[1]], rate, 0.2, 0.05))))
    return float(dsp.lufs(dsp.weighted_power(sound, rate, 0.2, 0.02).max()))


def converted(job: Job) -> Zone:
    """One recording trimmed, cleaned, tuned, looped, and stored; answers with the zone that plays it."""
    sound, rate = read(job.source)
    cut = 25.0 if job.key is None else max(18.0, 440 * 2 ** ((job.key - 69) / 12) * 0.45)
    sound = dsp.filtered(sound, dsp.high_pass(cut), rate)
    if job.clean:
        sound = cleaned(sound, rate)
    level, step = envelope(sound, rate, 0.005)
    smooth = np.convolve(level, np.ones(3) / 3, "same")
    top = np.percentile(level, 75) if job.held else level.max()
    early = 0.15 if job.held else 0.003
    heard = int(np.argmax(smooth > top - (15 if job.held else 24))) * step
    begins = int(np.argmax(smooth > top - 34)) * step
    start = 0 if job.swell else max(0, begins - step, heard - int(early * rate))
    sound = sound[:, start:]
    onset = 0 if job.swell else max(0, heard - start)
    loop = None
    if job.key is not None:
        sound = unticked(sound, rate, onset)
    if job.held:
        sound, loop = looped(steadied(sound[:, : int(job.seconds * rate)], rate), rate)
    if loop is None:
        level, step = envelope(sound, rate, 0.05)
        floor = np.percentile(level, 3)
        last = np.nonzero(level > max(level.max() - 66, floor + 3))[0]
        end = min(int((last[-1] + 1) * step) if len(last) else sound.shape[1], int(job.seconds * rate), sound.shape[1])
        sound = sound[:, :end].copy()
        out = min(int(1.2 * rate), end // 3)
        sound[:, end - out :] *= dsp.fade(out)[::-1]
    lead = min(max(int(0.006 * rate) if job.held else 12, min(onset, int(0.008 * rate))), sound.shape[1] // 4)
    sound[:, :lead] *= dsp.fade(lead)
    peak = float(np.abs(sound).max())
    natural = level_of(sound, rate, loop)
    sound = sound * (PEAK / peak)
    zone: Zone = {
        "file": str(job.out),
        "onset": onset,
        "level": round(level_of(sound, rate, loop), 2),
        "natural": round(natural, 2),
        "balance": round(float(dsp.db(np.sqrt((sound[0] ** 2).mean())) - dsp.db(np.sqrt((sound[-1] ** 2).mean()))), 2),
    }
    if job.key is not None:
        zone["pitch"] = round(pitch(sound, rate, job.key, job.held, job.partial, job.partials), 3)
    if loop:
        zone["loop"] = loop
    if job.swell:
        blocks = dsp.weighted_power(sound, rate, 0.1, 0.02)
        zone["peak"] = round(float(np.argmax(blocks)) * 0.02 + 0.05, 3)
    target = job.root / job.out
    target.parent.mkdir(parents=True, exist_ok=True)
    with AudioFile(str(target), "w", rate, sound.shape[0], bit_depth=16) as file:
        file.write(sound)
    return zone


def splits(count: int) -> list[tuple[int, int]]:
    """The velocities each of `count` takes answers to, softest first."""
    starts = VELOCITY_SPLITS.get(count) or tuple(round(127 * i / count) + 1 for i in range(1, count))
    if count == 1:
        starts = ()
    return list(zip((1, *starts), (*(start - 1 for start in starts), 127)))


def keyed(zones: list[Zone], layers: list[int], low: int, high: int, count: int) -> dict[str, list[list[float]]]:
    """Which zone each key plays at each velocity, and its gain: the nearest take of the right loudness.

    A take of a neighboring loudness is used where the right one was not
    recorded near the key. The gain brings the zone to the instrument's one
    level, on which only the register's own balance is left: a curve through
    the levels the notes were recorded at.
    """
    pitches = np.array([zone["pitch"] for zone in zones])
    natural = np.array([zone["natural"] for zone in zones])
    middle = np.array(layers) == sorted(layers)[len(layers) // 2]
    shape = np.zeros(128)
    if middle.sum() >= 4:
        curve = np.polynomial.Polynomial.fit(pitches[middle], natural[middle], 2)(np.arange(128.0))
        inside = curve[low : high + 1]
        shape = np.clip(curve - inside.max(), -4, 0)
    keys: dict[str, list[list[float]]] = {}
    for key in range(low, high + 1):
        rows: list[list[float]] = []
        for layer, (soft, loud) in enumerate(splits(count)):
            cost = np.abs(pitches - key) + LAYER_COST * np.abs(np.array(layers) - layer)
            zone = int(np.argmin(cost))
            if rows and rows[-1][2] == zone:
                rows[-1][1] = loud
            else:
                rows.append([soft, loud, zone, round(float(shape[key] - zones[zone]["level"]), 2)])
        keys[str(key)] = rows
    return keys


def _instrument_jobs(name: str, made: recordings.Instrument, raw: Path, out: Path) -> tuple[list[Job], list[int]]:
    """The recordings of an instrument and which of its layers each belongs to."""
    root = raw / made.source
    jobs, layers = [], []
    for path in sorted(root.rglob("*")):
        found = re.fullmatch(made.files, path.relative_to(root).as_posix())
        if not found:
            continue
        note = found["note"]
        if made.keys:
            key = made.keys[note]
        elif made.first_key is not None:
            key = made.first_key + 2 * int(note)
        else:
            key = key_of(note) + made.transpose
        layer = next((i for i, pattern in enumerate(made.layers) if re.fullmatch(pattern, found["layer"])), 0) if made.layers else 0
        jobs.append(
            Job(
                path,
                Path(slug(name)) / f"{path.stem.replace('#', 's')}.flac",
                out,
                key=key,
                partial=made.partial,
                partials=made.partials,
                held=made.held,
                seconds=made.seconds,
                clean=made.clean,
            )
        )
        layers.append(layer)
    if not jobs:
        raise FileNotFoundError(f"no recordings of {name} in {root}")
    return jobs, layers


def _balance(zones: list[Zone]) -> float:
    """How many decibels louder the left is over an instrument's notes, which the player evens out."""
    return round(float(np.clip(np.mean([zone["balance"] for zone in zones]), -9, 9)), 2)


def _bare(zone: Zone) -> Zone:
    """A zone without what only the build needed of it."""
    return {name: value for name, value in zone.items() if name not in ("level", "natural", "balance")}


def _gm(out: Path, font: Path) -> dict[str, dict[str, Any]]:
    """The sound font's presets as instruments, their samples written out as the font holds them."""
    samples, presets = soundfont.read(font)
    folder = out / "gm"
    folder.mkdir(parents=True, exist_ok=True)
    heard: dict[int, tuple[float, float]] = {}

    def hear(number: int) -> tuple[float, float]:
        """A sample's level, and how far in keys it is from the pitch the font gives it."""
        if number not in heard:
            sample = samples[number]
            sound, rate = read(io.BytesIO(sample.ogg))
            level = float(dsp.lufs(dsp.weighted_power(sound, rate, 0.2, 0.02).max()))
            off = 0.0
            if sound.shape[1] > rate * 0.15:
                loop = sample.loop
                if sound.shape[1] < rate * 1.5 and loop[1] - loop[0] > 8:
                    sound = np.concatenate([sound[:, : loop[1]], np.tile(sound[:, loop[0] : loop[1]], 1 + rate * 2 // (loop[1] - loop[0]))], 1)
                off = pitch(sound, rate, sample.key) - sample.key
            heard[number] = level, off
            (folder / f"{number}.ogg").write_bytes(sample.ogg)
        return heard[number]

    made = {}
    for preset in presets:
        kit = preset.bank == 128 and recordings.SOUND_FONT_KITS.get(preset.program)
        if not kit and (preset.bank != 0 or preset.program in recordings.SOUND_FONT_LEFT_OUT):
            continue
        name = kit or preset.name.lower()
        zones: list[Zone] = []
        numbers: dict[str, int] = {}
        rows = []
        for region in preset.regions:
            level, off = hear(region.sample)
            sample = samples[region.sample]
            # A sample a little off its stated pitch is corrected; further off, the sound has no one pitch to correct
            pitched = region.tracking == 1 and preset.program < 112 and not kit
            zone: Zone = {
                "file": f"gm/{region.sample}.ogg",
                "onset": 0,
                "pitch": round(region.pitch + (off if pitched and abs(off) < 0.3 else 0), 3),
                "env": [round(value, 4) for value in (region.attack, region.hold, region.decay, region.sustain, region.release)],
            }
            if region.looped and sample.loop[1] - sample.loop[0] > 8:
                zone["loop"] = list(sample.loop)
            if region.pan:
                zone["pan"] = round(region.pan, 3)
            if region.cutoff < 16000:
                zone["cut"] = round(region.cutoff)
            if region.tracking != 1:
                zone["tracking"] = region.tracking
            number = numbers.setdefault(json.dumps(zone, sort_keys=True), len(zones))
            if number == len(zones):
                zones.append(zone)
            rows.append((region, number, level))
        pitches = [zone["pitch"] for zone in zones]
        low, high = (0, 127) if kit else (max(0, int(min(pitches)) - 12), min(127, int(max(pitches)) + 8))
        keys = {
            str(key): [
                [*region.velocities, number, -region.attenuation, level]
                for region, number, level in rows
                if region.keys[0] <= key <= region.keys[1]
            ]
            for key in range(low, high + 1)
        }
        keys = {key: rows for key, rows in keys.items() if rows}
        totals = [
            10 * np.log10(sum(10 ** ((gain + level) / 10) for a, b, _, gain, level in rows if a <= 100 <= b) + 1e-12)
            for rows in keys.values()
        ]
        even = -float(np.median(totals))
        for rows in keys.values():
            for row in rows:
                row[3:] = [round(row[3] + even, 2)]
        made[name] = {
            "about": "from the General MIDI sound font",
            "family": "sound font kits" if kit else "sound font",
            "program": preset.program,
            "aliases": list(recordings.SOUND_FONT_ALIASES.get(name, ())),
            "source": recordings.SOUND_FONT[0],
            "low": int(min(keys, key=int)),
            "high": int(max(keys, key=int)),
            "held": not kit and any("loop" in zone and zone["env"][3] < 60 for zone in zones),
            "dynamics": 40.0,
            "release": 0.2,
            "zones": zones,
            "keys": keys,
        }
        if kit:
            made[name]["hits"] = {hit: key for hit, key in GM_HITS.items() if str(key) in keys}
    return made


def build(raw: Path, out: Path) -> None:
    """Convert every recording of `raw` into the instruments of `out`, which is made anew."""
    shutil.rmtree(out, ignore_errors=True)
    out.mkdir(parents=True)
    instruments: dict[str, dict[str, Any]] = {}
    workers = len(os.sched_getaffinity(0))
    with ProcessPoolExecutor(workers) as pool:
        drawn: dict[tuple[str, str], tuple[list[Zone], list[int]]] = {}
        waiting = {}
        for name, made in recordings.INSTRUMENTS.items():
            jobs, layers = _instrument_jobs(name, made, raw, out)
            if (made.source, made.files) not in waiting:
                waiting[made.source, made.files] = pool.map(converted, jobs, chunksize=2), layers
        kits = {}
        for name, kit in recordings.KITS.items():
            for hit, sound in kit.hits.items():
                kits[name, hit] = pool.map(
                    converted,
                    [
                        Job(raw / kit.source / file, Path(slug(name)) / f"{hit}-{i}.flac", out, held=sound.held, swell=sound.swell, seconds=16)
                        for i, file in enumerate(sound.files)
                    ],
                )
        noises = {}
        for name, pattern in recordings.FELT_NOISES.items():
            files = [path for path in sorted((raw / "vcsl").rglob("*.wav")) if re.fullmatch(pattern, path.relative_to(raw / "vcsl").as_posix())]
            noises[name] = files, pool.map(
                converted,
                [Job(path, Path("felt-noises") / f"{slug(name)}-{i}.flac", out, seconds=0.7, clean=True) for i, path in enumerate(files)],
            )
        drawn = {place: (list(zones), layers) for place, (zones, layers) in waiting.items()}
        struck = {place: list(zones) for place, zones in kits.items()}
        moved = {name: (files, list(zones)) for name, (files, zones) in noises.items()}

    for name, made in recordings.INSTRUMENTS.items():
        zones, layers = drawn[made.source, made.files]
        count = max(layers) + 1
        instruments[name] = {
            "about": made.about,
            "family": made.family,
            "aliases": list(made.aliases),
            "source": made.source,
            "low": made.low,
            "high": made.high,
            "held": made.held,
            "dynamics": made.dynamics,
            "release": made.release,
            "undamped": made.undamped,
            "layers": count,
            "balance": _balance(zones),
            "zones": [_bare(zone) for zone in zones],
            "keys": keyed(zones, layers, made.low, made.high, count),
        }
        if made.felt:
            files, keys = moved["key"]
            names = [re.search(recordings.NOTE + r"\.wav$", path.name)["note"] for path in files]
            instruments[name]["felt"] = {
                "cut": [made.felt.cut_low, made.felt.cut_high],
                "octaves": made.felt.velocity_octaves,
                "soften": made.felt.soften,
                "keys": [[key_of(note) + 12, _bare(zone), round(-zone["level"], 2)] for note, zone in zip(names, keys)],
                "pedal": [[[_bare(zone), round(-zone["level"], 2)] for zone in moved[way][1]] for way in ("pedal down", "pedal up")],
            }
    for name, (about, aliases, parts) in recordings.COMPOSITES.items():
        first = instruments[parts[0][0]]
        zones, keys = [], {}
        for part, low, high in parts:
            start = len(zones)
            zones += [{**zone, "even": instruments[part]["balance"]} for zone in instruments[part]["zones"]]
            for key in range(low, high + 1):
                keys[str(key)] = [[a, b, zone + start, gain] for a, b, zone, gain in instruments[part]["keys"][str(key)]]
        instruments[name] = {
            **first,
            "about": about,
            "aliases": list(aliases),
            "low": parts[0][1],
            "high": parts[-1][2],
            "balance": 0.0,
            "zones": zones,
            "keys": keys,
        }
    for name, kit in recordings.KITS.items():
        zones, keys, hits = [], {}, {}
        loudest = max(max(zone["natural"] for zone in struck[name, hit]) for hit in kit.hits)
        for hit, sound in kit.hits.items():
            takes = struck[name, hit]
            quieter = max(-14.0, 0.7 * (max(zone["natural"] for zone in takes) - loudest))
            # Swells are chosen by their length, so every one of them answers to every velocity
            spans = [(1, 127)] * len(takes) if sound.swell else splits(len(takes))
            keys[str(sound.key)] = [
                [soft, loud, len(zones) + i, round(quieter - zone["level"], 2)] for i, ((soft, loud), zone) in enumerate(zip(spans, takes))
            ]
            zones += [{**_bare(zone), "pitch": sound.key, "tracking": 0} for zone in takes]
            hits[hit] = sound.key
        instruments[name] = {
            "about": kit.about,
            "family": kit.family,
            "aliases": list(kit.aliases),
            "source": kit.source,
            "low": min(hits.values()),
            "high": max(hits.values()),
            "held": False,
            "dynamics": kit.dynamics,
            "release": 0.35,
            "balance": 0.0,
            "hits": hits,
            "rolls": [sound.key for sound in kit.hits.values() if sound.held],
            "swells": [sound.key for sound in kit.hits.values() if sound.swell],
            "zones": zones,
            "keys": keys,
        }
    source, font = recordings.SOUND_FONT
    instruments |= {f"gm {name}": made for name, made in sorted(_gm(out, raw / source / font).items(), key=lambda made: made[1]["program"])}

    for name, source in recordings.SOURCES.items():
        folder = out / "licenses" / name
        folder.mkdir(parents=True)
        for file in source.license_files:
            shutil.copyfile(raw / name / file, folder / Path(file).name)
    index = {
        "sources": {
            name: {
                "title": source.title,
                "author": source.author,
                "license": source.license,
                "page": source.page,
                "credit": source.credit,
                "required": source.required,
                "music": source.music,
            }
            for name, source in recordings.SOURCES.items()
        },
        "instruments": {},
    }
    for name, made in instruments.items():
        file = f"{slug(name)}.json"
        (out / file).write_text(json.dumps({part: made[part] for part in ("zones", "keys", "felt") if part in made}, separators=(",", ":")))
        index["instruments"][name] = {part: value for part, value in made.items() if part not in ("zones", "keys", "felt")} | {"file": file}
    (out / "index.json").write_text(json.dumps(index, indent=1))


def used(raw: Path) -> list[Path]:
    """The files of `raw` the instruments are made of, with each source's license, relative to it and in order."""
    files = [job.source for name, made in recordings.INSTRUMENTS.items() for job in _instrument_jobs(name, made, raw, raw)[0]]
    files += [raw / kit.source / file for kit in recordings.KITS.values() for hit in kit.hits.values() for file in hit.files]
    files += [
        path
        for pattern in recordings.FELT_NOISES.values()
        for path in (raw / "vcsl").rglob("*.wav")
        if re.fullmatch(pattern, path.relative_to(raw / "vcsl").as_posix())
    ]
    files += [raw / name / file for name, source in recordings.SOURCES.items() for file in source.license_files]
    return sorted({path.relative_to(raw) for path in (*files, raw / recordings.SOUND_FONT[0] / recordings.SOUND_FONT[1])})


def _missing(job: tuple[Path, str]) -> str | None:
    """What is wrong with one stored recording, or nothing."""
    root, file = job
    try:
        sound, _ = read(root / file)
    except Exception as error:  # Pedalboard raises plain ValueError and RuntimeError alike for a file it cannot read
        return f"{file}: {error}"
    return None if np.abs(sound).max(initial=0) > 1e-3 else f"{file} is silent"


def verify(out: Path) -> None:
    """End the program unless every instrument's files are there, open, and hold sound, and every source's license is beside them."""
    index = json.loads((out / "index.json").read_text())
    files = set()
    for made in index["instruments"].values():
        parts = json.loads((out / made["file"]).read_text())
        files |= {zone["file"] for zone in parts["zones"]}
        if "felt" in parts:
            files |= {zone["file"] for _, zone, _ in parts["felt"]["keys"]}
            files |= {zone["file"] for takes in parts["felt"]["pedal"] for zone, _ in takes}
    with ProcessPoolExecutor(len(os.sched_getaffinity(0))) as pool:
        wrong = [said for said in pool.map(_missing, [(out, file) for file in sorted(files)], chunksize=16) if said]
    wrong += [f"no license beside {name}" for name in index["sources"] if not any((out / "licenses" / name).glob("*"))]
    if wrong:
        sys.exit("score instruments: " + "; ".join(wrong[:20]))
    size = sum(path.stat().st_size for path in out.rglob("*") if path.is_file())
    print(f"score instruments: {len(index['instruments'])} play from {len(files)} recordings, {size / 1e6:.0f} MB")


if __name__ == "__main__":
    if sys.argv[1:2] == ["build"] and len(sys.argv) == 4:
        build(Path(sys.argv[2]), Path(sys.argv[3]))
    elif sys.argv[1:2] == ["verify"] and len(sys.argv) == 3:
        verify(Path(sys.argv[2]))
    elif sys.argv[1:2] == ["pins"] and len(sys.argv) == 3:
        for file in used(Path(sys.argv[2])):
            print(f"{hashlib.sha256((Path(sys.argv[2]) / file).read_bytes()).hexdigest()}  {file.as_posix()}")
    else:
        sys.exit("usage: python3 -m scorekit.convert build RAW_DIR OUT_DIR | verify OUT_DIR | pins RAW_DIR")
