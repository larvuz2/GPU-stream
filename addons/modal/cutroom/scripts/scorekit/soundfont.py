# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""A SoundFont 2 or 3 file read into what a sampler needs of it: each preset's regions and each sample's sound.

A sound font is presets made of instruments made of samples. Each level has
zones, a zone is a list of numbered settings (generators), and the settings of
the levels add up: an instrument's zone gives a value, its instrument's first
zone (the global one) the value where the zone has none, and the preset's
zones an amount to add. `regions` does that arithmetic and answers with one
flat list a preset, in seconds, decibels, and semitones. Modulators are not
read: how velocity becomes loudness is the player's, the same for every
instrument.

SoundFont 3 keeps the same file with each sample an Ogg Vorbis stream of its
own, its loop counted from its own start, so a sample is handed out as those
bytes. Nothing here decodes a SoundFont 2 file's plain samples, since the font
the image carries is a SoundFont 3.
"""

from __future__ import annotations

import struct
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

START, END, LOOP_START, LOOP_END = 0, 1, 2, 3
FILTER, PAN = 8, 17
DELAY, ATTACK, HOLD, DECAY, SUSTAIN, RELEASE = 33, 34, 35, 36, 37, 38
INSTRUMENT, KEY_RANGE, VELOCITY_RANGE = 41, 43, 44
LOOP_START_COARSE, ATTENUATION, LOOP_END_COARSE = 45, 48, 50
COARSE_TUNE, FINE_TUNE, SAMPLE, LOOPED, KEY_TRACKING, ROOT_KEY = 51, 52, 53, 54, 56, 58
DEFAULTS = {FILTER: 13500, DELAY: -12000, ATTACK: -12000, HOLD: -12000, DECAY: -12000, RELEASE: -12000, KEY_TRACKING: 100}
RANGES = (KEY_RANGE, VELOCITY_RANGE)
COMPRESSED = 0x10


@dataclass(frozen=True)
class Sample:
    """One recording of the font: its bytes as an Ogg Vorbis file, its rate, its loop, and the key it sounds as."""

    name: str
    ogg: bytes
    rate: int
    loop: tuple[int, int]
    key: float


@dataclass(frozen=True)
class Region:
    """One sample over a rectangle of keys and velocities, with everything the levels of the font say of it added up."""

    sample: int
    keys: tuple[int, int]
    velocities: tuple[int, int]
    pitch: float
    """The key the sample sounds as here, its tuning included."""
    tracking: float
    """Semitones the pitch moves for each key: 1, or 0 for a sound that is the same on every key."""
    attenuation: float
    pan: float
    """From -1, left, to 1, right."""
    looped: bool
    attack: float
    hold: float
    decay: float
    """Seconds from full level to 100 dB below it, of which the note falls as far as `sustain`."""
    sustain: float
    """Decibels below full level a held note settles at."""
    release: float
    """Seconds a note let go takes to fall 100 dB."""
    cutoff: float
    """The low pass over the sample, in hertz."""


@dataclass(frozen=True)
class Preset:
    """One sound of the font by the bank and program that select it."""

    bank: int
    program: int
    name: str
    regions: tuple[Region, ...]


def _chunks(data: bytes, start: int, end: int) -> Iterator[tuple[bytes, int, int]]:
    """The RIFF chunks between two offsets: each one's four letters, and where its body starts and ends."""
    while start + 8 <= end:
        name, size = struct.unpack_from("<4sI", data, start)
        yield name, start + 8, start + 8 + size
        start += 8 + size + (size & 1)


def _seconds(timecents: int) -> float:
    return 0.0 if timecents <= -12000 else 2 ** (timecents / 1200)


def _zones(bags: list[tuple[int, int]], first: int, last: int, generators: list[tuple[int, bytes]], ends_in: int) -> list[dict[int, int]]:
    """An instrument's or a preset's zones, each a generator's number to its value, the global zone's values filled in.

    A zone ends with the generator naming what it plays (`ends_in`); only the
    first may lack it, and is then the global one.
    """
    common: dict[int, int] = {}
    zones = []
    for bag in range(first, last):
        zone: dict[int, int] = {}
        for number, amount in generators[bags[bag][0] : bags[bag + 1][0]]:
            kind = "<BB" if number in RANGES else "<H" if number in (SAMPLE, INSTRUMENT, LOOPED) else "<h"
            value = struct.unpack(kind, amount)
            zone[number] = value[0] | value[1] << 8 if number in RANGES else value[0]
        if ends_in in zone:
            zones.append({**common, **zone})
        elif bag == first:
            common = zone
    return zones


def read(path: Path) -> tuple[list[Sample], list[Preset]]:
    """Every sample and every preset of a SoundFont 3 file.

    Raises:
        ValueError: It is not a sound font, or its samples are not compressed.
    """
    data = path.read_bytes()
    if data[:4] != b"RIFF" or data[8:12] != b"sfbk":
        raise ValueError(f"{path} is not a sound font")
    found: dict[bytes, tuple[int, int]] = {}
    for name, start, end in _chunks(data, 12, len(data)):
        if name == b"LIST":
            found.update({inner: (a, b) for inner, a, b in _chunks(data, start + 4, end)})

    def table(name: bytes, layout: str) -> list[tuple]:
        start, end = found[name]
        return list(struct.iter_unpack(layout, data[start:end]))

    def text(raw: bytes) -> str:
        return raw.split(b"\0")[0].decode("latin-1").strip()

    base = found[b"smpl"][0]
    samples = []
    for name, start, end, loop_start, loop_end, rate, key, correction, _link, kind in table(b"shdr", "<20sIIIIIBbHH")[:-1]:
        if not kind & COMPRESSED:
            raise ValueError(f"{path}: sample {text(name)} is not compressed, so this is not a SoundFont 3")
        samples.append(
            Sample(
                text(name),
                data[base + start : base + end],
                rate,
                (loop_start, loop_end),
                (key if key <= 127 else 60) - correction / 100,
            )
        )
    instruments = table(b"inst", "<20sH")
    instrument_bags, instrument_generators = table(b"ibag", "<HH"), table(b"igen", "<H2s")
    preset_bags, preset_generators = table(b"pbag", "<HH"), table(b"pgen", "<H2s")
    headers = table(b"phdr", "<20sHHHIII")
    parts = [
        _zones(instrument_bags, here[1], after[1], instrument_generators, SAMPLE)
        for here, after in zip(instruments, instruments[1:])
    ]
    presets = []
    for here, after in zip(headers, headers[1:]):
        regions = [
            region
            for outer in _zones(preset_bags, here[3], after[3], preset_generators, INSTRUMENT)
            for inner in parts[outer[INSTRUMENT]]
            if (region := _region(inner, outer, samples)) is not None
        ]
        presets.append(Preset(here[2], here[1], text(here[0]), tuple(regions)))
    return samples, presets


def _region(inner: dict[int, int], outer: dict[int, int], samples: list[Sample]) -> Region | None:
    """One sample's region from its instrument's zone and the preset's over it, or nothing where the two share no key."""

    def span(number: int) -> tuple[int, int]:
        low, high = 0, 127
        for zone in (inner, outer):
            if number in zone:
                low, high = max(low, zone[number] & 255), min(high, zone[number] >> 8)
        return low, high

    def value(number: int) -> int:
        return inner.get(number, DEFAULTS.get(number, 0)) + outer.get(number, 0)

    keys, velocities = span(KEY_RANGE), span(VELOCITY_RANGE)
    if keys[0] > keys[1] or velocities[0] > velocities[1]:
        return None
    sample = samples[inner[SAMPLE]]
    root = inner.get(ROOT_KEY, -1)
    key = sample.key if root < 0 or root > 127 else root + sample.key - round(sample.key)
    return Region(
        sample=inner[SAMPLE],
        keys=keys,
        velocities=velocities,
        pitch=key - value(COARSE_TUNE) - value(FINE_TUNE) / 100,
        tracking=value(KEY_TRACKING) / 100,
        attenuation=max(0, value(ATTENUATION)) / 10 * 0.4,
        pan=max(-1.0, min(1.0, value(PAN) / 500)),
        looped=inner.get(LOOPED, 0) in (1, 3),
        attack=_seconds(value(ATTACK)) + _seconds(value(DELAY)),
        hold=_seconds(value(HOLD)),
        decay=_seconds(value(DECAY)),
        sustain=max(0, value(SUSTAIN)) / 10,
        release=_seconds(value(RELEASE)),
        cutoff=8.176 * 2 ** (max(1500, min(13500, value(FILTER))) / 1200),
    )
