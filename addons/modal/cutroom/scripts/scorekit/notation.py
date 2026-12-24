# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The score file, read, checked, and performed: from JSON to notes in seconds.

The format is `cutroom score`'s manual (`scripts/score.py`). This module turns
it into a `Score`, whose tracks hold notes as they are played, and says
everything that is wrong with a file at once: `read` raises `Wrong` with one
line a problem, each naming the place (`track 2 "Strings", note 5`) and the
fix, since the writer is a model that corrects a file in one go when it is
told all of it.

**Places.** `3` is bar 3, `3.2` its second beat, `3.2.5` half a beat later,
`3.2+1/3` a third of one, `[3, 2.5]` the same as a list, and `12.5s` a time. A
beat is the meter's lower number, so a bar of 6/8 has six.

**Performance.** A track's `feel` moves its notes a little in time and in
force. What moves a note is drawn from the seed, the track's name, and the
note's own place and key, so the same score is always the same performance,
and a note added or taken out leaves every other note as it was. The notes of
a chord share most of their movement, as one hand plays them. Swing is a
warp of each quarter note that carries its middle later.

**Pads.** A track with `pads` names a `pads.json` of `cutroom chop`, and its
notes name the pads, by number or by the names the file gives them, in place of
pitches. Its hits are kept apart from `Track.notes` (`Track.hits`, a `Note`
whose key is the pad's number), so that what reads notes as pitches, as the
check for notes that rub does, never sees them. They are performed as notes
are, except that their feel is `tight` unless said: chops replayed in order
have to meet each other on the grid.
"""

from __future__ import annotations

import json
import os
import re
import zlib
from dataclasses import dataclass, field, replace
from difflib import get_close_matches
from pathlib import Path
from typing import Any

import numpy as np

from . import midi
from .library import Library, Recorded, note_name, plain
from .performance import Note
from .synths import Synth
from .timeline import Tempo, Timeline

PAD_VELOCITY = 100
"""The velocity that plays a pad as loud as it was recorded, which a pads track's notes have where they say none."""
DYNAMICS = {"ppp": 16, "pp": 30, "p": 44, "mp": 58, "mf": 72, "f": 90, "ff": 108, "fff": 124}
"""The velocities the marks of loudness stand for."""
FEELS = {
    "tight": {"timing": 0, "velocity": 0},
    "human": {"timing": 6, "velocity": 4},
    "loose": {"timing": 14, "velocity": 8},
}
"""The feels that have a name; `human` is a track's where it says none."""
LONGEST = 600
"""The seconds a score may last: it is rendered whole, in about half a gigabyte of memory a minute for eight parts."""
SILENT_DB = -60.0
"""A volume at or under this is silence."""
SPACES: dict[str, dict[str, Any]] = {
    "hall": {"type": "hall", "predelay": 28, "decay": 3.6, "low_cut": 180, "high_cut": 7000, "level": 0},
    "room": {"type": "room", "predelay": 6, "decay": 0.9, "low_cut": 150, "high_cut": 9000, "level": 0},
    "plate": {"type": "plate", "predelay": 12, "decay": 2.0, "low_cut": 250, "high_cut": 10000, "level": 0},
    "delay": {"type": "delay", "predelay": 0, "time": 1, "feedback": 0.4, "low_cut": 300, "high_cut": 3200, "level": 0},
}
"""Each type of space with its own settings, also what a track may send to without the score naming it."""
SPACE_LIMITS = {
    "predelay": (0, 250), "decay": (0.1, 20), "low_cut": (20, 1000), "high_cut": (500, 20000), "level": (-60, 12), "feedback": (0, 0.9),
}  # fmt: skip
NOTE = re.compile(r"([A-Ga-g])([#b\u266f\u266d]?)(-?\d)")
SCORE_FIELDS = (
    "title", "tempo", "meter", "bars", "seconds", "tail", "seed", "loudness", "peak", "spaces", "patterns", "cues", "volume",
    "tracks", "midi", "played",
)  # fmt: skip
TRACK_FIELDS = (
    "name", "group", "instrument", "level", "pan", "sends", "low_cut", "high_cut", "volume", "notes", "velocity", "transpose", "feel", "pedal",
    "midi", "audio", "at", "from", "length", "fade_in", "fade_out", "loop", "pads", "choke", "semitones", "lowpass", "highpass", "drive",
)  # fmt: skip
SHAPING = {"semitones": (-24, 24), "lowpass": (30, 20000), "highpass": (20, 8000), "drive": (0, 36)}
"""The fields of a track that are a number or change over the piece, with the least and the most each takes."""


class Wrong(ValueError):
    """A score that cannot be played, with every problem found in it."""

    def __init__(self, problems: list[str]) -> None:
        super().__init__("\n".join(problems))
        self.problems = problems


@dataclass(frozen=True)
class Space:
    """A shared reverb or delay, and what comes back from it."""

    name: str
    type: str
    predelay: float
    """Milliseconds before it answers."""
    low_cut: float
    high_cut: float
    level: float
    decay: float = 0.0
    """Seconds a reverb takes to fall 60 dB."""
    time: float = 0.0
    """Seconds between a delay's echoes."""
    feedback: float = 0.0


@dataclass(frozen=True)
class Clip:
    """A sound file laid on a track."""

    path: Path
    at: float
    start: float
    """Where in the file it is taken from, in seconds."""
    length: float | None
    fade_in: float
    fade_out: float
    loop: bool


@dataclass(frozen=True)
class Point:
    """A volume reached at a time, in decibels over the track's level; `step` when it jumps there."""

    at: float
    level: float
    step: bool = False


@dataclass(frozen=True)
class Pad:
    """A sound on a pad: its number, what it is called, its file, and how long it is in seconds."""

    number: int
    name: str
    path: Path
    seconds: float


@dataclass(frozen=True)
class Pads:
    """A `pads.json` of `cutroom chop`."""

    path: Path
    pads: tuple[Pad, ...]
    source: tuple[str, ...]
    """The recordings the pads were cut from, as the file names them."""
    taken: str
    """Where in them, in words, for the credits."""
    bpm: float | None
    """The tempo chops were cut at; nothing for single hits."""
    choke: bool
    """Whether a pad stops the one before it, where the track does not say."""

    def numbered(self, number: int) -> Pad:
        """The pad of a number that is one of these."""
        return next(pad for pad in self.pads if pad.number == number)


@dataclass(frozen=True)
class Track:
    """One part: what plays it, where it sits in the mix, and its notes as played or its sound file."""

    name: str
    instrument: Recorded | Synth | None
    level: float
    pan: float
    sends: dict[str, float]
    low_cut: float | None
    high_cut: float | None
    volume: tuple[Point, ...]
    notes: tuple[Note, ...] = ()
    pedals: tuple[tuple[float, float], ...] = ()
    clip: Clip | None = None
    group: str = ""
    """The parts it shares a stem with, by the name of that stem; empty for one of its own."""
    pads: Pads | None = None
    hits: tuple[Note, ...] = ()
    """A pads track's notes as played, each note's key the number of its pad."""
    choke: bool = True
    semitones: tuple[Point, ...] = ()
    """How far a pad or a sound file is played up or down, in semitones over time: faster and higher together."""
    lowpass: tuple[Point, ...] = ()
    """A four-pole low pass's cutoff in hertz over time."""
    highpass: tuple[Point, ...] = ()
    drive: tuple[Point, ...] = ()
    """How hard the track is saturated, in decibels over time."""


@dataclass(frozen=True)
class Score:
    """A whole score, ready to be played."""

    title: str
    seconds: float
    """How long the mix is."""
    seed: int
    loudness: float
    peak: float
    timeline: Timeline
    spaces: tuple[Space, ...]
    tracks: tuple[Track, ...]
    cues: tuple[tuple[float, str], ...]
    """Each cue's time in seconds and name, in order."""
    volume: tuple[Point, ...]
    source: dict[str, Any] = field(default_factory=dict)
    """The score as it was written."""
    remarks: tuple[str, ...] = ()
    """What is allowed but probably not meant."""


Row = tuple[float, list[int], float, int]
"""Notes as written: where they start and how long they last in quarters, their keys, and their velocity."""


class _Reader:
    """One reading of a score file, gathering what is wrong with it."""

    def __init__(self, data: dict[str, Any], folder: Path, library: Library, name: str) -> None:
        self.data, self.folder, self.library, self.name = data, folder, library, name
        self.problems: list[str] = []
        self.remarks: list[str] = []
        self.file: midi.File | None = None
        self.timeline = Timeline([(1, 4, 4)])
        self.seed = 0
        self.end: float | None = None
        """Where the music ends in quarters, once known."""

    def wrong(self, where: str, said: str) -> None:
        self.problems.append(f"{where}: {said}" if where else said)

    def unknown(self, where: str, given: dict[str, Any], known: tuple[str, ...] | list[str]) -> None:
        """Says each field that is not one, with the one it was probably meant as."""
        for name in given:
            if name not in known:
                near = get_close_matches(str(name), known, 1, 0.5)
                self.wrong(where, f'there is no field "{name}"' + (f'; did you mean "{near[0]}"?' if near else f" (it takes {', '.join(known)})"))

    def number(self, where: str, given: dict[str, Any], name: str, default: Any, low: float, high: float) -> Any:
        """A field's number, or its default where it is missing or wrong."""
        value = given.get(name, default)
        if value is default:
            return default
        if isinstance(value, bool) or not isinstance(value, (int, float)):
            self.wrong(where, f'"{name}" has to be a number from {low:g} to {high:g}, not {json.dumps(value)}')
            return default
        if not low <= value <= high:
            self.wrong(where, f'"{name}" is {value:g}, and goes from {low:g} to {high:g}')
            return default
        return value

    def place(self, where: str, value: Any, inside: bool = True) -> float | None:
        """A place in the score, in quarters, or nothing where it is not one."""
        text = str(value) if isinstance(value, (int, float, str)) and not isinstance(value, bool) else ""
        if isinstance(value, (list, tuple)) and len(value) == 2:
            text = f"{value[0]}.{value[1]}"
        if found := re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*s\s*", text):
            return self.timeline.quarters(float(found[1]))
        found = re.fullmatch(r"\s*(\d+)(?:\.(\d+(?:\.\d+)?)(?:\+(\d+)/(\d+))?)?\s*", text)
        if not found or found[4] and not int(found[4]):
            self.wrong(where, f'{json.dumps(value)} is not a place; write a bar and a beat as "3.2" (bar 3, beat 2), "3.2.5" for half a beat later, or a time as "12.5s"')
            return None
        bar, beat = int(found[1]), float(found[2] or 1)
        if found[3]:
            beat += int(found[3]) / int(found[4])
        if bar < 1 or beat < 1:
            self.wrong(where, f"{text} is before the start; bars and beats are counted from 1")
            return None
        meter = self.timeline.meter(bar)
        if beat >= meter.beats + 1:
            half = f'; a place between beats has a second point, as in "{bar}.2.5"' if beat >= 10 else ""
            self.wrong(where, f"bar {bar} has {meter.beats} beats, so there is no beat {beat:g}{half}")
            return None
        quarters = self.timeline.bar(bar) + (beat - 1) * meter.beat
        if inside and self.end is not None and quarters > self.end - 1e-6:
            self.wrong(where, f"{text} is past the end, which is after bar {self.timeline.place(self.end - 1e-3)[0]}")
            return None
        return quarters

    def length(self, where: str, value: Any, at: float) -> float | None:
        """A length in quarters from beats, a fraction of one, or bars, or nothing where it is not one."""
        bar = self.timeline.place(at)[0]
        meter = self.timeline.meter(bar)
        if isinstance(value, str):
            if found := re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*bars?\s*", value):
                return float(found[1]) * meter.beats * meter.beat
            if re.fullmatch(r"\s*\d+(\.\d+)?(/[1-9]\d*)?\s*", value):
                top, _, under = value.partition("/")
                value = float(top) / int(under or 1)
        if isinstance(value, bool) or not isinstance(value, (int, float)) or value <= 0:
            self.wrong(where, f'{json.dumps(value)} is not a length; write beats as 2, 0.5, or "1/3", or bars as "2 bars"')
            return None
        return value * meter.beat

    def velocity(self, where: str, value: Any) -> int | None:
        """A velocity from a number or a mark of loudness."""
        if isinstance(value, str) and value in DYNAMICS:
            return DYNAMICS[value]
        if isinstance(value, bool) or not isinstance(value, (int, float)) or not 1 <= value <= 127:
            self.wrong(where, f"{json.dumps(value)} is not a velocity; write 1 to 127, or one of {', '.join(DYNAMICS)}")
            return None
        return round(value)

    def struck(self, where: str, value: Any, pads: Pads) -> list[int]:
        """The numbers of the pads a note strikes, each by its number or its name."""
        names = value if isinstance(value, list) else re.split(r"[\s,+]+", value.strip()) if isinstance(value, str) else [value]
        numbers = {str(pad.number): pad.number for pad in pads.pads} | {pad.name.lower(): pad.number for pad in pads.pads if pad.name}
        found = []
        for name in names:
            number = numbers.get(str(name).lower()) if isinstance(name, (int, str)) and not isinstance(name, bool) else None
            if number is None:
                has = ", ".join(f"{pad.number} ({pad.name})" if pad.name else str(pad.number) for pad in pads.pads)
                self.wrong(where, f"{json.dumps(name)} is not a pad of {pads.path.name}; it has {has}")
            else:
                found.append(number)
        return found

    def keys(self, where: str, value: Any, made: Recorded | Synth | None) -> list[int]:
        """The keys of a note or a chord, each a note's name, a kit's sound, or a MIDI key."""
        names = value if isinstance(value, list) else re.split(r"[\s,+]+", value.strip()) if isinstance(value, str) else [value]
        hits = (made.hits or {}) if made else {}
        keys = []
        for name in names:
            if isinstance(name, int) and not isinstance(name, bool) and 0 <= name <= 127:
                key = name
            elif isinstance(name, str) and name.lower() in hits:
                key = hits[name.lower()]
            elif isinstance(name, str) and (found := NOTE.fullmatch(name)):
                step = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}[found[1].upper()]
                key = 12 * (int(found[3]) + 1) + step + {"#": 1, "\u266f": 1, "b": -1, "\u266d": -1}.get(found[2], 0)
            else:
                if hits:
                    near = get_close_matches(str(name).lower(), hits, 1, 0.5)
                    self.wrong(where, f'{json.dumps(name)} is not a sound of the {made.name}' + (f'; did you mean "{near[0]}"?' if near else "") + f" It has {', '.join(hits)}")
                else:
                    self.wrong(where, f'{json.dumps(name)} is not a note; write its letter and octave, as "D4", "F#3", or "Bb2" (middle C is C4)')
                continue
            keys.append(key)
        return keys

    def score(self) -> Score:
        """The whole score.

        Raises:
            Wrong: Anything in it cannot be read or played.
        """
        data = self.data
        self.unknown("score", data, SCORE_FIELDS)
        if "midi" in data:
            self.file = self.midi(data["midi"])
        self.time()
        self.seed = self.number("score", data, "seed", 1, 0, 2**32 - 1)
        spaces = self.spaces()
        tracks = data.get("tracks")
        if tracks is None and self.file:
            tracks = self.tracks_of_midi()
        if not isinstance(tracks, list) or not tracks:
            self.wrong("score", '"tracks" has to be a list with at least one track')
            tracks = []
        played, names = [], set()
        for number, track in enumerate(tracks, 1):
            where = f"track {number}"
            if not isinstance(track, dict):
                self.wrong(where, f"it has to be an object with a name and an instrument, not {json.dumps(track)[:40]}")
                continue
            name = track.get("name") or track.get("instrument")
            if not isinstance(name, str) or not name.strip():
                self.wrong(where, 'it has no "name"')
                name = str(number)
            where += f' "{name}"'
            if slug(name) in names or slug(name) in {slug(space) for space in spaces} | {"master"}:
                self.wrong(where, "another track or a space has that name, and each is a file of its own; rename it")
            names.add(slug(name))
            if made := self.track(where, name, track, spaces):
                played.append(made)
        for track in played:
            if track.group and slug(track.group) in names | {slug(space) for space in spaces} | {"master"}:
                self.wrong(f'track "{track.name}"', f'its "group" is "{track.group}", the name of a track or a space; a group is a stem of its own, so call it something else')
        cues = self.cues()
        volume = self.points("score", data.get("volume", []))
        loudness = self.number("score", data, "loudness", -16, -40, -8)
        peak = self.number("score", data, "peak", -1, -12, -0.1)
        if self.end is None:
            last = max([note.end for track in played for note in (*track.notes, *track.hits)] or [0])
            bar, beat = self.timeline.place(self.timeline.quarters(max(0.0, last - 0.05)))
            self.end = self.timeline.bar(bar + 1)
        seconds = data.get("seconds")
        if seconds is None:
            seconds = self.timeline.seconds(self.end) + self.number("score", data, "tail", 4, 0, 60)
            if seconds > LONGEST:
                self.wrong("score", f"it lasts {seconds:.0f} s, and may last {LONGEST}")
        if self.problems:
            raise Wrong(self.problems)
        used = {space for track in played for space in track.sends}
        if not used and any(isinstance(track.instrument, Recorded) for track in played):
            self.remarks.append('no track sends to a space, so all of it is dry; "sends": {"hall": -14} on a track puts it in a hall')
        self.tempo_of_chops(played)
        return Score(
            title=str(data.get("title") or (self.file and self.file.title) or self.name),
            seconds=float(seconds),
            seed=self.seed,
            loudness=loudness,
            peak=peak,
            timeline=self.timeline,
            spaces=tuple(space for name, space in spaces.items() if name in used),
            tracks=tuple(played),
            cues=tuple(cues),
            volume=volume,
            source=data,
            remarks=tuple(self.remarks),
        )

    def midi(self, name: Any) -> midi.File | None:
        """The MIDI file a score takes its notes from."""
        path = self.path("score", "midi", name)
        if not path:
            return None
        try:
            return midi.read(path)
        except (ValueError, IndexError) as error:
            self.wrong("score", f'"midi": {name} cannot be read: {error}')
            return None

    def path(self, where: str, field: str, name: Any) -> Path | None:
        """A file a score names, looked for beside the score and then in the folder the command runs in."""
        if isinstance(name, str) and name:
            for path in (self.folder / name, Path(name)):
                if path.is_file():
                    return Path(os.path.normpath(path))
        self.wrong(where, f'"{field}": there is no file {json.dumps(name)}, beside the score or in the folder this runs in')
        return None

    def time(self) -> None:
        """Reads the meters, the tempos, and the length."""
        data = self.data
        meters = [(1, 4, 4)]
        given = data.get("meter")
        if given is not None:
            rows = [[1, given]] if isinstance(given, str) else given
            meters = []
            for row in rows if isinstance(rows, list) else [rows]:
                bar, meter = row if isinstance(row, list) and len(row) == 2 else (None, None)
                found = re.fullmatch(r"\s*(\d+)\s*/\s*(1|2|4|8|16|32)\s*", str(meter))
                if not found or not str(bar).isdigit() or not 1 <= int(found[1]) <= 32 or int(bar) < 1:
                    self.wrong("meter", f'{json.dumps(row)} is not one; write "3/4", or [[1, "4/4"], [9, "3/4"]] for a change at a bar')
                    continue
                meters.append((int(bar), int(found[1]), int(found[2])))
            meters.sort()
            if not meters or meters[0][0] != 1:
                meters.insert(0, (1, 4, 4))
        self.timeline = Timeline(meters)
        if self.file and given is None:
            meters = [(meter.bar, meter.beats, meter.unit) for meter in self.file.timeline.meters]
            self.timeline = Timeline(meters)
        tempos: list[Tempo] = []
        given = data.get("tempo", 90)
        for row in given if isinstance(given, list) else [[1, given]]:
            ramp = isinstance(row, list) and len(row) == 3 and row[2] == "ramp"
            if not isinstance(row, list) or not (len(row) == 2 or ramp) or not isinstance(row[1], (int, float)) or not 10 <= row[1] <= 400:
                self.wrong("tempo", f'{json.dumps(row)} is not one; write quarter notes a minute, 10 to 400, or [[1, 66], [9, 80], [13, 60, "ramp"]] for changes at bars')
                continue
            if str(row[0]).strip().endswith("s"):
                self.wrong("tempo", f"{row[0]} is a time, and a tempo is set at a bar")
                continue
            quarters = self.place("tempo", row[0])
            if quarters is not None:
                tempos.append(Tempo(quarters, float(row[1]), ramp))
        tempos.sort(key=lambda tempo: tempo.quarters)
        if len({tempo.quarters for tempo in tempos}) < len(tempos):
            self.wrong("tempo", "two tempos are at the same place")
            tempos = tempos[:1]
        if tempos and tempos[0].quarters > 0:
            tempos.insert(0, Tempo(0, tempos[0].bpm))
        if self.file and "tempo" not in data:
            tempos = self.file.timeline.tempos
        self.timeline = Timeline(meters, tempos)
        if "bars" in data and "seconds" in data:
            self.wrong("score", 'it has both "bars" and "seconds"; keep the one that is meant, and "tail" for the seconds after the last bar')
        elif "bars" in data:
            bars = self.number("score", data, "bars", 0, 1, 1000)
            self.end = self.timeline.bar(int(bars) + 1) if bars else None
        elif "seconds" in data:
            seconds = self.number("score", data, "seconds", 0, 0.5, LONGEST)
            self.end = self.timeline.quarters(seconds) if seconds else None

    def spaces(self) -> dict[str, Space]:
        """The spaces the score describes, and the ones it may use without describing."""
        given = self.data.get("spaces", {})
        if not isinstance(given, dict):
            self.wrong("spaces", 'it has to be an object of names, as {"hall": {"type": "hall", "decay": 4}}')
            given = {}
        out = {}
        for name, space in {**{name: {} for name in SPACES}, **given}.items():
            where = f'space "{name}"'
            if not isinstance(space, dict):
                self.wrong(where, "it has to be an object of settings")
                continue
            kind = space.get("type", name if name in SPACES else None)
            if kind not in SPACES:
                self.wrong(where, f'its "type" has to be one of {", ".join(SPACES)}')
                continue
            usual = SPACES[kind]
            self.unknown(where, space, list(usual))
            settings = {field: self.number(where, space, field, usual[field], *SPACE_LIMITS[field]) for field in usual if field in SPACE_LIMITS}
            if kind == "delay":
                settings["time"] = self.echo(where, space.get("time", usual["time"]))
            if settings["low_cut"] >= settings["high_cut"]:
                self.wrong(where, f'its "low_cut" ({settings["low_cut"]:g} Hz) is not under its "high_cut" ({settings["high_cut"]:g} Hz), which leaves nothing')
            out[name] = Space(name=name, type=kind, **settings)
        return out

    def echo(self, where: str, value: Any) -> float:
        """The seconds between two echoes, from beats at the first tempo or milliseconds."""
        found = re.fullmatch(r"\s*(\d+(?:\.\d+)?)\s*ms\s*", value) if isinstance(value, str) else None
        if found:
            seconds = float(found[1]) / 1000
        else:
            beats = self.length(where + ', "time"', value, 0.0)
            seconds = 0.5 if beats is None else beats * 60 / self.timeline.tempos[0].bpm
        if not 0.001 <= seconds <= 2:
            self.wrong(where, f'its "time" is {seconds:.3f} s, and goes from 0.001 to 2; write beats, or milliseconds as "375ms"')
        return seconds

    def points(self, where: str, given: Any) -> tuple[Point, ...]:
        """Volume over time."""
        return self.over_time(where, "volume", given, float("-inf"), 12, "decibels")

    def over_time(self, where: str, name: str, given: Any, low: float, high: float, unit: str) -> tuple[Point, ...]:
        """A value over time as [place, value] rows, held within its bounds."""
        if not isinstance(given, list):
            self.wrong(where, f'"{name}" has to be a list of [place, {unit}], as [["1", -20], ["3", 0], ["7.3", -60, "step"]]')
            return ()
        points = []
        for number, row in enumerate(given, 1):
            at = f"{where}, {name} point {number}"
            step = isinstance(row, list) and len(row) == 3 and row[2] == "step"
            if not isinstance(row, list) or not (len(row) == 2 or step) or isinstance(row[1], bool) or not isinstance(row[1], (int, float)):
                self.wrong(at, f'{json.dumps(row)} is not one; write [place, {unit}], with "step" after them for a jump')
                continue
            if row[1] > high:
                self.wrong(at, f"{row[1]:g} dB is over the 12 it can be raised by" if name == "volume" else f"{row[1]:g} is over the {high:g} it goes to")
                continue
            if row[1] < low:
                self.wrong(at, f"{row[1]:g} is under the {low:g} it goes from")
                continue
            quarters = self.place(at, row[0], inside=False)
            if quarters is not None:
                points.append(Point(self.timeline.seconds(quarters), float(row[1]), step))
        for number, (before, after) in enumerate(zip(points, points[1:]), 2):
            if after.at < before.at:
                self.wrong(f"{where}, {name} point {number}", "it is earlier than the one before it; put them in order")
        return tuple(points)

    def shaping(self, where: str, given: dict[str, Any], name: str) -> tuple[Point, ...]:
        """A field of `SHAPING`: one number held all through, or a change over the piece; nothing where it is not given."""
        if name not in given:
            return ()
        low, high = SHAPING[name]
        value = given[name]
        if isinstance(value, (int, float)) and not isinstance(value, bool):
            held = self.number(where, given, name, None, low, high)
            return () if held is None else (Point(0.0, float(held)),)
        return self.over_time(where, name, value, low, high, {"semitones": "semitones", "drive": "decibels"}.get(name, "hertz"))

    def cues(self) -> list[tuple[float, str]]:
        """The named moments, in order."""
        given = self.data.get("cues")
        if given is None:
            return [(self.timeline.seconds(at), name) for at, name in self.file.markers] if self.file else []
        cues = []
        for number, row in enumerate(given if isinstance(given, list) else [given], 1):
            if not isinstance(row, list) or len(row) != 2 or not isinstance(row[1], str) or not row[1]:
                self.wrong(f"cue {number}", f'{json.dumps(row)} is not one; write [place, name], as ["5.1", "strings enter"]')
                continue
            quarters = self.place(f"cue {number}", row[0])
            if quarters is not None:
                cues.append((self.timeline.seconds(quarters), row[1]))
        return sorted(cues)

    def track(self, where: str, name: str, given: dict[str, Any], spaces: dict[str, Space]) -> Track | None:
        """One track, or nothing where it cannot be played."""
        self.unknown(where, given, TRACK_FIELDS)
        sends = given.get("sends", {})
        if not isinstance(sends, dict):
            self.wrong(where, '"sends" has to be an object of spaces and decibels, as {"hall": -12}')
            sends = {}
        for space in sends:
            if space not in spaces:
                self.wrong(where, f'it sends to "{space}", which is not a space; the score has {", ".join(spaces)}')
            self.number(f'{where}, send to "{space}"', sends, space, None, -60, 12)
        low_cut, high_cut = (self.number(where, given, side, None, 10, 20000) for side in ("low_cut", "high_cut"))
        made = None
        if "audio" not in given and "pads" not in given:
            wanted = given.get("instrument")
            made = self.library.find(wanted) if isinstance(wanted, str) else None
            if not isinstance(wanted, str):
                self.wrong(where, 'it has no "instrument" (or "audio", for a sound file)')
            elif made is None and not self.library.recorded:
                self.wrong(where, f"no recorded instruments are on this machine: {self.library.root} has no index.json")
            elif made is None:
                near = self.library.like(wanted)
                self.wrong(where, f'there is no instrument "{wanted}"; ' + (f"close to it are {', '.join(near)}, and " if near else "") + "`cutroom score --instruments` lists them all")
        track = Track(
            name=name,
            instrument=made,
            level=self.number(where, given, "level", 0, -60, 12),
            pan=self.number(where, given, "pan", 0, -1, 1),
            sends={space: float(level) for space, level in sends.items() if isinstance(level, (int, float))},
            low_cut=low_cut,
            high_cut=high_cut,
            volume=self.points(where, given.get("volume", [])),
            group=self.group(where, given.get("group", "")),
            lowpass=self.shaping(where, given, "lowpass"),
            highpass=self.shaping(where, given, "highpass"),
            drive=self.shaping(where, given, "drive"),
        )
        if "pads" in given:
            return self.pads_track(where, track, given)
        if "choke" in given:
            self.wrong(where, '"choke" is for a track that plays "pads"')
        if "semitones" in given and "audio" not in given:
            self.wrong(where, '"semitones" is for a track that plays "pads" or lays "audio"; an instrument\'s notes move with "transpose"')
        if "audio" in given:
            clip = self.clip(where, given)
            return replace(track, clip=clip, semitones=self.shaping(where, given, "semitones")) if clip else None
        for name in ("at", "from", "fade_in", "fade_out", "loop", "length"):
            if name in given:
                self.wrong(where, f'"{name}" is for a track with "audio", and this one plays an instrument')
        rows, pedals = self.written(where, given, made)
        if made is None:
            return None
        notes, pedals = self.performed(where, name=track.name, given=given, rows=rows, pedals=pedals)
        if not notes and not self.problems:
            self.wrong(where, 'it has no notes; "notes" is a list of [place, pitch, length, velocity], as ["1.1", "D4", 2, 60]')
        return replace(track, notes=tuple(notes), pedals=tuple(pedals))

    def pads_track(self, where: str, track: Track, given: dict[str, Any]) -> Track | None:
        """A track that plays pads, or nothing where it cannot be played."""
        for name in ("instrument", "audio", "midi", "pedal", "transpose", "at", "from", "fade_in", "fade_out", "loop", "length"):
            if name in given:
                also = '; "semitones" plays pads higher or lower' if name == "transpose" else ""
                self.wrong(where, f'"{name}" is not for a track that plays "pads"{also}')
        pads = self.pads_file(where, given["pads"])
        semitones = self.shaping(where, given, "semitones")
        choke = given.get("choke", pads.choke if pads else True)
        if not isinstance(choke, bool):
            self.wrong(where, '"choke" has to be true or false')
        if pads is None:
            return None
        rows, _ = self.written(where, given, None, pads)
        hits, _ = self.performed(where, name=track.name, given={"feel": "tight", **given}, rows=rows, pedals=[])
        if not hits and not self.problems:
            self.wrong(where, 'it has no notes; "notes" is a list of [place, pad, length, velocity], as ["1.1", 1, 0.5]')
        return replace(track, pads=pads, hits=tuple(hits), choke=bool(choke), semitones=semitones)

    def pads_file(self, where: str, name: Any) -> Pads | None:
        """A `pads.json`, with every pad's file found beside it and nowhere else."""
        path = self.path(where, "pads", name)
        if path is None:
            return None
        try:
            made = json.loads(path.read_text(encoding="utf-8"))
            listed = made["pads"]
            folder = path.resolve().parent
            pads = []
            for row in listed:
                number, file = row["pad"], (folder / str(row["file"])).resolve()
                if not isinstance(number, int) or not 1 <= number <= 64 or not file.is_relative_to(folder) or not file.is_file():
                    raise ValueError(f"pad {number} has no file of its own beside it")
                pads.append(Pad(number, str(row.get("name") or ""), path.parent / str(row["file"]), float(row["seconds"])))
            if not pads:
                raise ValueError("it has no pads")
            sources = tuple(dict.fromkeys(str(row.get("source") or made.get("source") or "") for row in listed))
            taken = f"{made['bars']} bars from {made['from']:.2f} s" if "bars" in made else "single hits"
            bpm = float(made["bpm"]) if made.get("bpm") else None
            return Pads(path, tuple(pads), tuple(one for one in sources if one), taken, bpm, bool(made.get("choke", True)))
        except (OSError, UnicodeDecodeError, ValueError, KeyError, TypeError) as error:
            self.wrong(where, f'"pads": {name} is not a pads.json that `cutroom chop` wrote ({error})')
            return None

    def tempo_of_chops(self, tracks: list[Track]) -> None:
        """Remarks on chops played at a tempo far from their record's, so that replayed in order they leave gaps or run over."""
        for track in tracks:
            if not track.pads or not track.pads.bpm or not track.hits:
                continue
            moved = track.semitones[0].level if track.semitones else 0.0
            own = track.pads.bpm * 2 ** (moved / 12)
            played = self.timeline.tempos[0].bpm
            if min(abs(played / own / ratio - 1) for ratio in (0.5, 1, 2)) > 0.05:
                at = f" and pitched {moved:+g} semitones" if moved else ""
                self.remarks.append(
                    f'part "{track.name}" was cut at {track.pads.bpm:.4g} BPM{at}, which plays at {own:.1f}, and the score is at {played:g}: '
                    "its pads leave gaps or are cut short"
                )

    def group(self, where: str, value: Any) -> str:
        """The name of the stem a track shares."""
        if not isinstance(value, str):
            self.wrong(where, f'"group" has to be the name its stem is shared under, as "Strings", not {json.dumps(value)[:40]}')
            return ""
        return value.strip()

    def clip(self, where: str, given: dict[str, Any]) -> Clip | None:
        """A track's sound file."""
        for name in ("instrument", "notes", "midi", "pedal", "feel", "velocity", "transpose", "choke"):
            if name in given:
                self.wrong(where, f'"{name}" is for a track that plays an instrument, and this one lays "audio"')
        path = self.path(where, "audio", given["audio"])
        at = given.get("at", "1")
        if isinstance(at, (int, float)) and not isinstance(at, bool):
            bar, _, beat = str(at).partition(".")
            place = f"bar {bar}" + (f", beat {beat}" if beat.strip("0") else "")
            self.wrong(where, f'"at": {at:g} could be {place}, or {at:g} seconds; write "{at:g}" for the place, or "{at:g}s" for the time')
            return None
        at = self.place(f'{where}, "at"', at)
        if path is None or at is None:
            return None
        return Clip(
            path=path,
            at=self.timeline.seconds(at),
            start=self.number(where, given, "from", 0.0, 0, 36000),
            length=self.number(where, given, "length", None, 0.01, 3600),
            fade_in=self.number(where, given, "fade_in", 0.01, 0, 600),
            fade_out=self.number(where, given, "fade_out", 0.05, 0, 600),
            loop=bool(given.get("loop", False)),
        )

    def written(
        self, where: str, given: dict[str, Any], made: Recorded | Synth | None, pads: Pads | None = None
    ) -> tuple[list[Row], list[tuple[float, float]]]:
        """A track's notes as written, patterns played out, and the pedal a MIDI file has for it."""
        rows: list[Row] = []
        pedals: list[tuple[float, float]] = []
        usual = self.velocity(f'{where}, "velocity"', given.get("velocity", PAD_VELOCITY if pads else "mf")) or 72
        if not pads and ("midi" in given or (self.file and "notes" not in given)):
            for part in self.parts(where, given.get("midi", given.get("name"))):
                rows += [(start, [key], length, velocity) for start, key, length, velocity in part.notes]
                pedals += part.pedals
        notes = given.get("notes", [])
        if not isinstance(notes, list):
            self.wrong(where, '"notes" has to be a list of [place, pitch, length, velocity]')
            notes = []
        for number, row in enumerate(notes, 1):
            at = f"{where}, note {number}"
            if isinstance(row, dict):
                rows += self.pattern(at, row, usual, made, pads)
            elif read := self.row(at, row, usual, made, pads):
                rows.append(read)
        moved = self.number(where, given, "transpose", 0, -48, 48)
        if moved:
            rows = [(start, [key + round(moved) for key in keys], length, velocity) for start, keys, length, velocity in rows]
        self.range(where, rows, made)
        return sorted(rows), pedals

    def row(self, where: str, row: Any, usual: int, made: Recorded | Synth | None, pads: Pads | None = None) -> Row | None:
        """One written note or chord."""
        if not isinstance(row, list) or not 3 <= len(row) <= 4:
            self.wrong(where, f'{json.dumps(row)[:60]} is not one; write [place, pitch, length, velocity], as ["1.1", "D3 A3 F4", 4, 60]')
            return None
        start = self.place(where, row[0])
        keys = self.keys(where, row[1], made) if pads is None else self.struck(where, row[1], pads)
        length = self.length(where, row[2], start or 0.0)
        velocity = self.velocity(where, row[3]) if len(row) == 4 else usual
        if start is None or not keys or length is None or velocity is None:
            return None
        return start, keys, length, velocity

    def pattern(
        self, where: str, given: dict[str, Any], usual: int, made: Recorded | Synth | None, pads: Pads | None = None
    ) -> list[Row]:
        """The notes of a pattern, at each of the times it is played."""
        self.unknown(where, given, ("pattern", "at", "times", "transpose", "velocity"))
        patterns = self.data.get("patterns", {})
        name = given.get("pattern")
        pattern = patterns.get(name) if isinstance(patterns, dict) else None
        if not isinstance(pattern, dict) or not isinstance(pattern.get("notes"), list):
            known = ", ".join(patterns) if isinstance(patterns, dict) and patterns else "none"
            self.wrong(where, f'there is no pattern {json.dumps(name)} with "notes"; the score\'s "patterns" has {known}')
            return []
        at = self.place(f'{where}, "at"', given.get("at", 1))
        times = self.number(where, given, "times", 1, 1, 1000)
        louder = self.number(where, given, "velocity", 0, -126, 126)
        steps = given.get("transpose", 0)
        steps = steps if isinstance(steps, list) else [steps]
        if not steps or not all(isinstance(step, int) and -48 <= step <= 48 for step in steps):
            self.wrong(where, '"transpose" has to be semitones from -48 to 48, or a list of them, one for each time')
            steps = [0]
        if pads is not None and any(steps):
            self.wrong(where, 'a pad has no pitch to "transpose"; the track\'s "semitones" plays pads higher or lower')
            steps = [0]
        if at is None:
            return []
        # A pattern's own places are counted from its start, in the meter of the bar it is played in
        meter = self.timeline.meter(self.timeline.place(at)[0])
        inner = _Reader(self.data, self.folder, self.library, self.name)
        inner.timeline = Timeline([(1, meter.beats, meter.unit)])
        rows = [
            read
            for number, row in enumerate(pattern["notes"], 1)
            if (read := inner.row(f'pattern "{name}", note {number}', row, usual, made, pads))
        ]
        self.problems += [problem for problem in inner.problems if problem not in self.problems]
        whole = meter.beats * meter.beat
        if "beats" in pattern:
            length = (self.number(f'pattern "{name}"', pattern, "beats", 0, 0.25, 256) or 0) * meter.beat
        elif "bars" in pattern:
            length = (self.number(f'pattern "{name}"', pattern, "bars", 0, 1, 64) or 0) * whole
        else:
            length = max([int(start / whole + 1e-9) + 1 for start, *_ in rows] or [1]) * whole
        out = []
        for turn in range(int(times)):
            for start, keys, lasts, velocity in rows:
                begins = at + turn * (length or whole) + start
                if self.end is not None and begins > self.end - 1e-6:
                    self.wrong(where, f'time {turn + 1} of pattern "{name}" goes past the end, which is after bar {self.timeline.place(self.end - 1e-3)[0]}')
                    return out
                moved = [key + steps[turn % len(steps)] for key in keys]
                out.append((begins, moved, lasts, int(max(1, min(127, velocity + louder)))))
        return out

    def parts(self, where: str, wanted: Any) -> list[midi.Part]:
        """The parts of the score's MIDI file a track plays, by their name or by the number of the track or the channel."""
        if not self.file:
            if "midi" not in self.data:
                self.wrong(where, 'it takes its notes from a part of a MIDI file, and the score names none in "midi"')
            return []
        if isinstance(wanted, int):
            found = [part for part in self.file.parts if part.track == wanted] or [part for part in self.file.parts if part.channel == wanted - 1]
        else:
            found = [part for part in self.file.parts if plain(part.name) == plain(str(wanted))]
        if not found:
            has = ", ".join(f'"{part.name}" (track {part.track}, channel {part.channel + 1})' for part in self.file.parts)
            self.wrong(where, f'the MIDI file has no part {json.dumps(wanted)}; name one in "midi": {has or "it has no notes at all"}')
        return found

    def tracks_of_midi(self) -> list[dict[str, Any]]:
        """A track for each part of a MIDI file played with no word on its instruments: each General MIDI program's nearest here."""
        tracks, names = [], set()
        for part in self.file.parts:
            made = "drum kit" if part.channel == midi.DRUM_CHANNEL else PROGRAMS.get(part.program, f"gm {part.program + 1}")
            name = part.name or made
            while slug(name) in names | set(SPACES):
                name += " 2"
            names.add(slug(name))
            dry = made in ("drum kit", "electric bass", "sub bass")
            tracks.append({"name": name, "instrument": made, "midi": part.track if len({p.channel for p in self.file.parts if p.track == part.track}) == 1 else part.channel + 1,
                           "feel": "tight", "sends": {"room" if dry else "hall": -16}})  # fmt: skip
        return tracks

    def range(self, where: str, rows: list[Row], made: Recorded | Synth | None) -> None:
        """Says the notes an instrument does not have, once each."""
        if made is None:
            return
        if made.hits:
            keys = set(made.hits.values()) if isinstance(made, Recorded) else set(range(128))
            missing = sorted({key for _, chord, _, _ in rows for key in chord} - keys)
            if missing:
                self.wrong(where, f"the {made.name} has nothing on MIDI key{'s' * (len(missing) > 1)} {', '.join(map(str, missing))}; it plays {', '.join(made.hits)}")
            return
        out = sorted({key for _, chord, _, _ in rows for key in chord if not made.low <= key <= made.high})
        if out:
            names = ", ".join(note_name(key) if 0 <= key <= 127 else str(key) for key in out[:8])
            self.wrong(where, f"{names} {'is' if len(out) == 1 else 'are'} outside the {made.name}, which plays {note_name(made.low)} to {note_name(made.high)}")

    def performed(
        self, where: str, name: str, given: dict[str, Any], rows: list[Row], pedals: list[tuple[float, float]]
    ) -> tuple[list[Note], list[tuple[float, float]]]:
        """The notes as they are played, in seconds, and when the pedal is down."""
        feel = given.get("feel", "human")
        if isinstance(feel, str) and feel in FEELS:
            feel = FEELS[feel]
        if not isinstance(feel, dict):
            self.wrong(where, f'"feel" has to be one of {", ".join(FEELS)}, or an object as {{"timing": 8, "velocity": 5, "swing": 58, "late": 0}}')
            feel = {}
        self.unknown(f'{where}, "feel"', feel, ("timing", "velocity", "swing", "late"))
        timing = self.number(where, feel, "timing", 0, 0, 100) / 1000
        force = self.number(where, feel, "velocity", 0, 0, 40)
        swing = self.number(where, feel, "swing", 50, 50, 80) / 100
        late = self.number(where, feel, "late", 0, -200, 200) / 1000
        line = self.timeline
        part = zlib.crc32(name.encode())

        def drawn(place: int, key: int) -> np.ndarray:
            """What moves a note, in standard deviations: its time and its force."""
            return np.clip(np.random.default_rng((self.seed, part, place, key)).standard_normal(2), -2.5, 2.5)

        def swung(quarters: float) -> float:
            whole, rest = divmod(quarters + 1e-9, 1)
            return whole + (rest * 2 * swing if rest < 0.5 else swing + (rest - 0.5) * 2 * (1 - swing))

        notes = []
        for start, keys, length, velocity in rows:
            place = round(start * midi.TICKS)
            together = drawn(place, 128)
            for key in keys:
                time, hit = 0.85 * together + 0.5 * drawn(place, key) if timing or force else (0.0, 0.0)
                begins = max(0.0, line.seconds(swung(start)) + late + time * timing)
                ends = line.seconds(swung(start + length)) + late + time * timing
                notes.append(Note(begins, max(0.02, ends - begins), key, int(max(1, min(127, round(velocity + hit * force))))))
        notes.sort(key=lambda note: (note.start, note.key))
        spans = [(line.seconds(down), line.seconds(up)) for down, up in pedals] + self.pedal(where, given.get("pedal"), rows)
        return _pedaled(_unlapped(notes), sorted(spans)), sorted(spans)

    def pedal(self, where: str, given: Any, rows: list[Row]) -> list[tuple[float, float]]:
        """When the sustain pedal goes down and comes up."""
        if given is None or given is False:
            return []
        line = self.timeline
        last = max([start + length for start, _, length, _ in rows] or [0.0])
        marks: list[tuple[float, float]] = []
        if given == "bar":
            for bar in range(1, line.place(max(0.0, last - 1e-6))[0] + 1):
                marks.append((line.bar(bar), line.bar(bar + 1)))
        elif isinstance(given, (int, float)) and not isinstance(given, bool) and given > 0:
            step = given * line.meters[0].beat
            marks = [(i * step, (i + 1) * step) for i in range(int(np.ceil(last / step - 1e-9)))]
        elif isinstance(given, list):
            for number, span in enumerate(given, 1):
                at = f"{where}, pedal {number}"
                if not isinstance(span, list) or len(span) != 2:
                    self.wrong(at, f'{json.dumps(span)} is not one; write [down, up], as ["1.1", "3.1"]')
                    continue
                down, up = (self.place(at, place, inside=False) for place in span)
                if down is not None and up is not None:
                    if up <= down:
                        self.wrong(at, "it comes up before it goes down")
                    marks.append((down, up))
        else:
            self.wrong(where, '"pedal" has to be "bar" (changed every bar), a number of beats to change it after, or a list of [down, up] places')
        # The foot goes down just after the notes it is changed for, so what sounded before them is let go
        return [(line.seconds(down) + 0.05, line.seconds(up)) for down, up in marks]


def _unlapped(notes: list[Note]) -> list[Note]:
    """The notes with a key let go no later than it is next struck."""
    following: dict[int, float] = {}
    out = []
    for note in reversed(notes):
        after = following.get(note.key)
        if after is not None and note.start + note.length > after:
            note = replace(note, length=max(0.01, after - note.start))
        following[note.key] = note.start
        out.append(note)
    return out[::-1]


def _pedaled(notes: list[Note], pedals: list[tuple[float, float]]) -> list[Note]:
    """The notes with each let go while the pedal is down ringing on until it comes up."""
    out = []
    for note in notes:
        ends = note.start + note.length
        up = next((up for down, up in pedals if down <= ends < up), None)
        out.append(note if up is None else replace(note, rings=up - ends))
    return out


def slug(name: str) -> str:
    """A name as a file's."""
    return re.sub(r"[^\w]+", "-", name.lower()).strip("-") or "part"


PROGRAMS = {
    0: "grand piano", 1: "grand piano", 3: "upright piano", 4: "electric piano", 9: "glockenspiel", 11: "vibraphone", 12: "marimba",
    14: "tubular bells", 24: "nylon guitar", 27: "electric guitar", 32: "acoustic bass", 33: "electric bass", 34: "electric bass",
    38: "sub bass", 40: "solo violin", 41: "violas", 42: "solo cello", 43: "double bass", 44: "strings tremolo",
    45: "strings pizzicato", 46: "harp", 47: "timpani", 48: "strings", 49: "strings", 56: "trumpet", 57: "trombone", 58: "tuba",
    60: "french horn", 68: "oboe", 70: "bassoon", 71: "clarinet", 73: "flute", 89: "warm pad",
}  # fmt: skip
"""The recorded instrument each General MIDI program is played by; the sound font plays the others."""
NEAREST = {
    "felt piano": 0, "violins": 48, "violas": 48, "cellos": 48, "strings staccato": 48, "bowed vibraphone": 92, "soft pulse": 81,
    "tape noise": 122, "riser": 119,
}  # fmt: skip
"""The program nearest to an instrument none of them is played by, for a MIDI file other software opens."""


def program(made: Recorded | Synth) -> int:
    """The General MIDI program that sounds most like an instrument, counted from 0."""
    if isinstance(made, Recorded) and made.program is not None:
        return made.program
    family = made.name.split(" ")[0]
    same = [number for number, name in PROGRAMS.items() if made.name == name]
    return (same or [NEAREST.get(made.name, NEAREST.get(family, 0))])[0]


def read(path: Path, library: Library, instead: dict[str, Any] | None = None) -> Score:
    """A score from its JSON file, or from a MIDI file alone, with the fields of `instead` in place of its own.

    Raises:
        Wrong: It cannot be read or played, with everything found to be wrong.
    """
    if path.suffix.lower() in (".mid", ".midi"):
        data: Any = {"midi": path.name}
    else:
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, UnicodeDecodeError) as error:
            raise Wrong([f"{path} cannot be read: {error}"]) from error
        except json.JSONDecodeError as error:
            raise Wrong([f"{path} is not JSON: line {error.lineno}, column {error.colno}: {error.msg}"]) from error
    if not isinstance(data, dict):
        raise Wrong([f'{path} has to hold one object, as {{"title": "...", "tempo": 70, "bars": 8, "tracks": [...]}}'])
    return _Reader({**data, **(instead or {})}, path.parent, library, path.stem).score()
