# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Standard MIDI Files, read and written.

Reading takes what a score is made of: each part's notes, the program its
channel is set to, and its sustain pedal, and the file's tempos, meters, and
markers. A part is one channel of one track of the file. Volume, pan, bends,
and everything else a file may carry are left, since the score file says those
for its own tracks.

Writing puts tempo, meters, and cues on the first track, and each part on a
track of its own with its name, its program, its notes as they were played,
and its pedal. Times are counted at 960 to the quarter note.
"""

from __future__ import annotations

import struct
from dataclasses import dataclass, field
from pathlib import Path

from .timeline import Tempo, Timeline

TICKS = 960
DRUM_CHANNEL = 9
"""The channel General MIDI keeps for drums, counted from 0."""


@dataclass
class Part:
    """One channel of one track: notes as (start, key, length, velocity) and pedal spans, both in quarters."""

    name: str
    track: int
    channel: int
    program: int = 0
    notes: list[tuple[float, int, float, int]] = field(default_factory=list)
    pedals: list[tuple[float, float]] = field(default_factory=list)


@dataclass
class File:
    """What a MIDI file holds of a score."""

    title: str
    parts: list[Part]
    timeline: Timeline
    markers: list[tuple[float, str]]


def _number(value: int) -> bytes:
    """A number as MIDI's variable-length quantity."""
    out = [value & 127]
    while value := value >> 7:
        out.append(value & 127 | 128)
    return bytes(reversed(out))


def read(path: Path) -> File:
    """A MIDI file's parts, tempos, meters, and markers.

    Raises:
        ValueError: It is not a MIDI file, or it counts time in film frames.
    """
    data = path.read_bytes()
    if data[:4] != b"MThd" or len(data) < 14:
        raise ValueError("it is not a MIDI file")
    size, _, _, division = struct.unpack(">IHHH", data[4:14])
    if division & 0x8000:
        raise ValueError("it counts time in film frames and not in beats")
    at, number = 8 + size, 0
    parts: dict[tuple[int, int], Part] = {}
    tempos, meters, markers = {}, {}, []
    title = ""
    while at + 8 <= len(data):
        kind, size = data[at : at + 4], int.from_bytes(data[at + 4 : at + 8], "big")
        if kind == b"MTrk":
            name = _track(data[at + 8 : at + 8 + size], number, division, parts, tempos, meters, markers)
            title = title or name
            number += 1
        at += 8 + size
    bars = [(1, 4, 4)]
    line = Timeline(bars)
    for quarters, (beats, unit) in sorted(meters.items()):
        bar, beat = line.place(quarters)
        bar += beat > 1.001
        bars = [mark for mark in bars if mark[0] < bar] + [(bar, beats, unit)]
        line = Timeline(bars)
    marks = [Tempo(quarters, bpm) for quarters, bpm in sorted(tempos.items())]
    if not marks or marks[0].quarters > 0:
        marks.insert(0, Tempo(0, 120))
    found = [part for part in parts.values() if part.notes]
    return File(title, found, Timeline(bars, marks), sorted(markers))


def _track(
    data: bytes,
    number: int,
    division: int,
    parts: dict[tuple[int, int], Part],
    tempos: dict[float, float],
    meters: dict[float, tuple[int, int]],
    markers: list[tuple[float, str]],
) -> str:
    """Adds one track's events to what is found so far, and answers with the track's name."""
    at, ticks, status, name = 0, 0, 0, ""
    sounding: dict[tuple[int, int], list[tuple[float, int]]] = {}
    down: dict[int, float] = {}

    def variable() -> int:
        nonlocal at
        value = 0
        while at < len(data):
            byte = data[at]
            at += 1
            value = value << 7 | byte & 127
            if byte < 128:
                break
        return value

    def part(channel: int) -> Part:
        return parts.setdefault((number, channel), Part(name, number, channel))

    while at < len(data):
        ticks += variable()
        now = ticks / division
        if at >= len(data):
            break
        if data[at] >= 0x80:
            status = data[at]
            at += 1
        if status == 0xFF:
            kind = data[at]
            at += 1
            length = variable()
            body = data[at : at + length]
            at += length
            text = body.decode("utf-8", "replace").strip()
            if kind == 0x03 and not name:
                name = text
                for made in parts.values():
                    if made.track == number and not made.name:
                        made.name = name
            elif kind in (0x06, 0x07) and text:
                markers.append((now, text))
            elif kind == 0x51 and length == 3:
                tempos[now] = 60e6 / max(1, int.from_bytes(body, "big"))
            elif kind == 0x58 and length >= 2 and body[0]:
                meters[now] = body[0], 1 << body[1]
            continue
        if status in (0xF0, 0xF7):
            at += variable()
            continue
        kind, channel = status & 0xF0, status & 15
        wide = 1 if kind in (0xC0, 0xD0) else 2
        values = data[at : at + wide]
        at += wide
        if len(values) < wide:
            break
        if kind == 0x90 and values[1]:
            sounding.setdefault((channel, values[0]), []).append((now, values[1]))
        elif kind in (0x80, 0x90):
            if struck := sounding.get((channel, values[0])):
                start, velocity = struck.pop(0)
                part(channel).notes.append((start, values[0], max(now - start, 0.01), velocity))
        elif kind == 0xC0:
            part(channel).program = values[0]
        elif kind == 0xB0 and values[0] == 64:
            if values[1] >= 64:
                down.setdefault(channel, now)
            elif channel in down:
                part(channel).pedals.append((down.pop(channel), now))
    end = ticks / division
    for (channel, key), struck in sounding.items():
        part(channel).notes += [(start, key, max(end - start, 0.01), velocity) for start, velocity in struck]
    for channel, start in down.items():
        part(channel).pedals.append((start, end))
    for made in parts.values():
        made.notes.sort()
    return name


def write(path: Path, title: str, timeline: Timeline, parts: list[Part], markers: list[tuple[float, str]]) -> None:
    """Writes a score as a MIDI file: its tempos, meters, and markers, then a track a part."""

    def text(kind: int, said: str) -> bytes:
        body = said.encode("utf-8")
        return bytes((0xFF, kind)) + _number(len(body)) + body

    def tick(quarters: float) -> int:
        return max(0, round(quarters * TICKS))

    first = [(0, text(0x03, title))]
    for meter in timeline.meters:
        first.append((tick(meter.quarters), bytes((0xFF, 0x58, 4, meter.beats, meter.unit.bit_length() - 1, 24 * 4 // meter.unit, 8))))
    first += [(tick(at), b"\xff\x51\x03" + round(60e6 / bpm).to_bytes(3, "big")) for at, bpm in timeline.steps()]
    first += [(tick(at), text(0x06, said)) for at, said in markers]
    tracks = [first]
    for made in parts:
        events = [(0, text(0x03, made.name)), (0, bytes((0xC0 | made.channel, made.program)))]
        for start, key, length, velocity in made.notes:
            events.append((tick(start), bytes((0x90 | made.channel, key, velocity))))
            events.append((max(tick(start) + 1, tick(start + length)), bytes((0x80 | made.channel, key, 64))))
        for pressed, lifted in made.pedals:
            events += [(tick(pressed), bytes((0xB0 | made.channel, 64, 127))), (tick(lifted), bytes((0xB0 | made.channel, 64, 0)))]
        tracks.append(events)
    out = b"MThd" + struct.pack(">IHHH", 6, 1, len(tracks), TICKS)
    for events in tracks:
        # A note's end goes before a start at the same tick, so a repeated key is not cut by the end of the last one
        events.sort(key=lambda event: (event[0], event[1][0] & 0xF0 != 0x80 and event[1][0] != 0xFF))
        body, last = b"", 0
        for at, event in events:
            body += _number(at - last) + event
            last = at
        body += b"\x00\xff\x2f\x00"
        out += b"MTrk" + struct.pack(">I", len(body)) + body
    path.write_bytes(out)
