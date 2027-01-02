# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The control track: a piece of sound as numbers over time, which everything that draws can read.

`moody.control/1` is a JSON file. Frame `i` is at `i / rate` seconds, always
from absolute time; each channel is a row of 16-bit numbers spread over its
own `min` to `max`, 0 to 1 unless it says otherwise, as base64 of
little-endian bytes; the spectrum, which is optional, is 8 bits a band, its
bands side by side within a frame. `events` are `[second, strength]` pairs,
`cues` are named moments, `tempo` is `null` where none was found, and `stems`
holds the same channels and events for each part of the mix by its name.
`moody/web/src/soundmap` reads and writes the same file in the browser and
owns its definition.

`Control` holds one in memory with the channels as NumPy arrays of their real
values, and `read` refuses a file that is not one, saying why.
"""

from __future__ import annotations

import base64
import json
import unicodedata
from collections.abc import Mapping
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

import numpy as np

FORMAT = "moody.control/1"
RATE = 60.0
"""Control frames a second unless asked otherwise."""
FLOOR_DB = -60.0
"""The level a perceptual channel reads as 0; 0 dBFS reads as 1."""
BANDS: dict[str, tuple[float, float]] = {
    "sub": (20.0, 60.0),
    "bass": (60.0, 150.0),
    "low": (150.0, 500.0),
    "mid": (500.0, 2000.0),
    "high": (2000.0, 6000.0),
    "air": (6000.0, 16000.0),
}
"""The bands of the mix by name, in hertz."""
CHANNELS = ("level", "peak", *BANDS, "bright", "noise", "width", "flux")
"""Every channel the analyzer measures, in the order the file has them."""
EVENTS = ("onset", "kick", "snare", "hat")
"""The kinds of hit."""

Event = tuple[float, float]


class NotControl(ValueError):
    """A file that is not a control track, with why."""


def named(text: object) -> str:
    """A name or a title on one line: what ends a line or steers a terminal is a space."""
    return " ".join("".join(" " if unicodedata.category(sign) in ("Cc", "Zl", "Zp") else sign for sign in str(text)).split())


def decibels(values: np.ndarray | float) -> Any:
    """The decibels a perceptual value from 0 to 1 stands for."""
    return np.asarray(values) * -FLOOR_DB + FLOOR_DB


def perceptual(amplitude: np.ndarray | float) -> Any:
    """Linear amplitude as 0 at -60 dBFS and under, 1 at 0 dBFS, straight in decibels between."""
    db = 20 * np.log10(np.maximum(np.asarray(amplitude, dtype=np.float64), 1e-12))
    return np.clip(1 - db / FLOOR_DB, 0.0, 1.0)


def linear(values: np.ndarray | float) -> Any:
    """A perceptual value as the linear amplitude it stands for, which is what `rms` is to `level`; 0 stays 0."""
    values = np.asarray(values, dtype=np.float64)
    return np.where(values <= 0, 0.0, 10 ** (decibels(values) / 20))


@dataclass
class Part:
    """What is measured of one sound, the mix or a stem: its channels and its hits."""

    channels: dict[str, np.ndarray] = field(default_factory=dict)
    events: dict[str, list[Event]] = field(default_factory=dict)
    ranges: dict[str, tuple[float, float]] = field(default_factory=dict)
    """The `min` and `max` of a channel that does not run from 0 to 1."""


@dataclass
class Tempo:
    """A steady tempo: `beat(t) = (t - offset) * bpm / 60`."""

    bpm: float
    offset: float = 0.0
    meter: int = 4
    confidence: float = 1.0


@dataclass
class Spectrum:
    """Levels from 0 to 1 by frame and band, the bands spaced evenly in logarithm from `low` to `high` hertz."""

    levels: np.ndarray
    low: float
    high: float


@dataclass
class Control:
    """A control track in memory."""

    title: str
    seconds: float
    rate: float
    mix: Part
    tempo: Tempo | None = None
    beats: list[float] = field(default_factory=list)
    spectrum: Spectrum | None = None
    cues: list[tuple[float, str]] = field(default_factory=list)
    stems: dict[str, Part] = field(default_factory=dict)

    def __post_init__(self) -> None:
        """Puts every name on one line, since scripts and tables are made with them."""
        self.title = named(self.title)
        self.cues = [(at, named(name)) for at, name in self.cues]
        self.stems = {named(name): part for name, part in self.stems.items()}

    @property
    def frames(self) -> int:
        """How many control frames there are."""
        return max((len(row) for row in self.mix.channels.values()), default=0)

    def part(self, stem: str | None) -> Part:
        """The mix, or the stem named; one that is not there is refused with those that are."""
        if stem is None:
            return self.mix
        if stem not in self.stems:
            have = ", ".join(self.stems) or "none"
            raise KeyError(f"no stem {stem} in this control track; its stems are: {have}")
        return self.stems[stem]


def packed(values: np.ndarray, low: float = 0.0, high: float = 1.0) -> dict[str, Any]:
    """One channel as the file has it."""
    spread = (np.asarray(values, dtype=np.float64) - low) / ((high - low) or 1.0)
    codes = np.floor(np.clip(spread, 0, 1) * 65535 + 0.5).astype("<u2")
    return {"data": base64.b64encode(codes.tobytes()).decode("ascii"), "min": low, "max": high}


def unpacked(channel: Mapping[str, Any]) -> tuple[np.ndarray, float, float]:
    """A channel's real values with its range."""
    low, high = float(channel.get("min", 0)), float(channel.get("max", 1))
    codes = np.frombuffer(base64.b64decode(channel["data"]), dtype="<u2")
    return low + codes.astype(np.float64) / 65535 * (high - low), low, high


def _part_out(part: Part) -> dict[str, Any]:
    channels = {name: packed(row, *part.ranges.get(name, (0.0, 1.0))) for name, row in part.channels.items()}
    events = {name: [[round(at, 6), round(strength, 5)] for at, strength in rows] for name, rows in part.events.items()}
    return {"channels": channels, "events": events}


def _part_in(data: Mapping[str, Any]) -> Part:
    part = Part()
    for name, channel in (data.get("channels") or {}).items():
        name = named(name)
        part.channels[name], low, high = unpacked(channel)
        if (low, high) != (0.0, 1.0):
            part.ranges[name] = (low, high)
    for name, rows in (data.get("events") or {}).items():
        part.events[named(name)] = [(float(row[0]), float(row[1]) if len(row) > 1 else 1.0) for row in rows]
    return part


def to_json(control: Control) -> dict[str, Any]:
    """A control track as the file's object."""
    tempo = control.tempo
    out: dict[str, Any] = {
        "format": FORMAT,
        "title": control.title,
        "seconds": round(control.seconds, 6),
        "rate": int(control.rate) if float(control.rate).is_integer() else control.rate,
        "tempo": tempo
        and {
            "bpm": round(tempo.bpm, 5),
            "offset": round(tempo.offset, 6),
            "meter": tempo.meter,
            "confidence": round(tempo.confidence, 3),
        },
        "beats": [round(at, 6) for at in control.beats],
        **_part_out(control.mix),
        "cues": [{"at": round(at, 6), "name": name} for at, name in control.cues],
    }
    if control.spectrum is not None:
        levels = np.floor(np.clip(control.spectrum.levels, 0, 1) * 255 + 0.5).astype(np.uint8)
        data = base64.b64encode(levels.tobytes()).decode("ascii")
        out["spectrum"] = {"bands": levels.shape[1], "low": control.spectrum.low, "high": control.spectrum.high, "data": data}
    if control.stems:
        out["stems"] = {name: _part_out(part) for name, part in control.stems.items()}
    return out


def from_json(data: Any) -> Control:
    """The control track a file's object describes; anything else is refused (`NotControl`)."""
    if not isinstance(data, dict) or data.get("format") != FORMAT:
        said = data.get("format") if isinstance(data, dict) else type(data).__name__
        raise NotControl(f'its "format" is {said!r}, not "{FORMAT}"; `moody-sound map` makes one from a sound')
    try:
        tempo = data.get("tempo")
        spectrum = data.get("spectrum")
        levels = None
        if spectrum:
            codes = np.frombuffer(base64.b64decode(spectrum["data"]), dtype=np.uint8)
            shaped = codes.reshape(-1, int(spectrum["bands"])).astype(np.float64) / 255
            levels = Spectrum(shaped, float(spectrum["low"]), float(spectrum["high"]))
        return Control(
            title=str(data.get("title", "")),
            seconds=float(data["seconds"]),
            rate=float(data["rate"]),
            mix=_part_in(data),
            tempo=Tempo(float(tempo["bpm"]), float(tempo.get("offset", 0)), int(tempo.get("meter", 4)), float(tempo.get("confidence", 1)))
            if tempo
            else None,
            beats=[float(at) for at in data.get("beats") or []],
            spectrum=levels,
            cues=[(float(cue["at"]), str(cue["name"])) for cue in data.get("cues") or []],
            stems={name: _part_in(part) for name, part in (data.get("stems") or {}).items()},
        )
    except (KeyError, TypeError, ValueError) as problem:
        raise NotControl(f"it is damaged: {type(problem).__name__} {problem}") from problem


def read(path: str | Path) -> Control:
    """A control track's file; one that is not there, or is not one, is refused (`NotControl`)."""
    try:
        data = json.loads(Path(path).read_text(encoding="utf-8"))
    except (OSError, ValueError) as problem:
        raise NotControl(f"{path} cannot be read as a control track: {problem}") from problem
    try:
        return from_json(data)
    except NotControl as problem:
        raise NotControl(f"{path} is not a control track: {problem}") from problem


def write(control: Control, path: str | Path) -> int:
    """Writes a control track on one line, and says its size in bytes."""
    text = json.dumps(to_json(control), ensure_ascii=False, separators=(",", ":"))
    Path(path).parent.mkdir(parents=True, exist_ok=True)
    Path(path).write_text(text, encoding="utf-8")
    return len(text.encode())
