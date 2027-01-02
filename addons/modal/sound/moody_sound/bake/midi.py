# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""A standard MIDI file: a lane as a controller, and the hits as notes, on the piece's own beats.

A lane goes to `cc:74`, `cc:74/2` for channel 2, or `bend`, as `--bind`
says, and else to controllers 20 upward on channel 1. Its range is spread
over the controller's 128 steps, and a step is written only when it changes.
Kicks, snares, hats, and other onsets are the drum notes 36, 38, 42, and 37 on
channel 10, as strong as the hit. Cues are markers.

The file counts 960 ticks to a beat on the piece's tempo, so its bars are the
bars of the music: a first bar that comes after the start is led into by whole
bars at whatever tempo fits them, and a tempo that bends is written beat by
beat. A piece with no tempo is counted at 120.
"""

from __future__ import annotations

import re
import struct
from pathlib import Path

import numpy as np

from moody_sound.bake import Baked, Written
from moody_sound.cli import Wrong
from moody_sound.mapping import beat_number, bent_beats

ABOUT = "a MIDI file: lanes as controllers, hits as notes, cues as markers"
ENDING = ".mid"
TICKS = 960
"""Ticks to a beat."""
DRUMS = {"kick": 36, "snare": 38, "hat": 42, "onset": 37}
"""The note a kind of hit is."""
FIRST = 20
"""The first controller lanes go to, which General MIDI leaves free."""


def number(value: int) -> bytes:
    """A length as MIDI writes it, seven bits a byte."""
    out = [value & 127]
    while value := value >> 7:
        out.append(value & 127 | 128)
    return bytes(reversed(out))


class Clock:
    """Seconds as ticks, and the tempos that make them so."""

    def __init__(self, baked: Baked) -> None:
        """Lays out the beats of the stretch."""
        control, tempo = baked.control, baked.control.tempo
        length = baked.frames / baked.fps
        self.meter = tempo.meter if tempo else 4
        if tempo is None:
            self.at, self.beats = np.array([0.0, 1.0]), np.array([0.0, 2.0])
            return
        gap = 60 / tempo.bpm
        if len(bent_beats(control)):
            marks = np.array([at for at in control.beats if baked.start <= at <= baked.end])
        else:
            marks = np.empty(0)
        if len(marks) < 2:
            first = tempo.offset + np.ceil((baked.start - tempo.offset) / gap - 1e-9) * gap
            marks = np.array([first, first + gap])
        beats = np.rint(beat_number(control, marks))
        bar = np.ceil(beats[0] / self.meter) * self.meter
        lead = marks[0] - baked.start
        into = beats[0] - bar
        count = max(1.0 if lead > 1e-6 else 0.0, np.rint(lead / gap))
        whole = np.ceil((count - into) / self.meter) * self.meter + into
        self.at, self.beats = marks - baked.start, beats - beats[0] + (whole if lead > 1e-6 else into % self.meter)
        if lead > 1e-6:
            self.at, self.beats = np.concatenate([[0.0], self.at]), np.concatenate([[0.0], self.beats])
        elif self.beats[0] > 0:
            self.beats = self.beats - self.beats[0]
        self.length = length

    def ticks(self, second: float) -> int:
        """The tick a second falls on."""
        index = int(np.clip(np.searchsorted(self.at, second, side="right") - 1, 0, len(self.at) - 2))
        slope = (self.beats[index + 1] - self.beats[index]) / (self.at[index + 1] - self.at[index])
        return max(0, round((self.beats[index] + (second - self.at[index]) * slope) * TICKS))

    def tempos(self) -> list[tuple[int, bytes]]:
        """Each change of tempo, as microseconds a beat."""
        out, last = [], b""
        for index in range(len(self.at) - 1):
            gap = (self.at[index + 1] - self.at[index]) / (self.beats[index + 1] - self.beats[index])
            made = b"\xff\x51\x03" + max(1, min(0xFFFFFF, round(gap * 1e6))).to_bytes(3, "big")
            if made != last:
                out.append((round(self.beats[index] * TICKS), made))
            last = made
        return out


def track(events: list[tuple[int, bytes]]) -> bytes:
    """A track's chunk, its events in order of time."""
    body, last = b"", 0
    for at, event in sorted(events, key=lambda made: made[0]):
        body, last = body + number(at - last) + event, at
    body += b"\x00\xff\x2f\x00"
    return b"MTrk" + struct.pack(">I", len(body)) + body


def text(kind: int, said: str) -> bytes:
    """A name or a marker."""
    body = said.encode("utf-8")
    return bytes((0xFF, kind)) + number(len(body)) + body


def placed(place: str, index: int) -> tuple[int | None, int]:
    """A controller's number, nothing for a bend, and the channel from 0."""
    found = re.fullmatch(r"(?:cc:(\d+)|(bend))(?:/(\d+))?", place)
    if found is None:
        if ":" in place or "/" in place or FIRST + index > 31:
            raise Wrong(f"a lane goes to cc:0 to cc:127, cc:74/2 for channel 2, or bend, not {place!r}")
        return FIRST + index, 0
    control, channel = None if found[2] else int(found[1]), int(found[3] or 1) - 1
    if not 0 <= channel < 16 or (control or 0) > 127:
        raise Wrong(f"{place!r} is outside the 128 controllers and 16 channels MIDI has")
    return control, channel


def write(baked: Baked, out: Path) -> Written:
    """Writes the file."""
    clock = Clock(baked)
    first = [(0, text(3, baked.control.title or "sound")), (0, bytes((0xFF, 0x58, 4, clock.meter, 2, 24, 8))), *clock.tempos()]
    first += [(clock.ticks(at), text(6, name)) for at, name in baked.cues]
    tracks, said = [first], []
    for index, lane in enumerate(baked.lanes):
        control, channel = placed(baked.place(lane.name), index)
        low, high = lane.span
        spread = np.clip((baked.values[lane.name] - low) / ((high - low) or 1), 0, 1)
        steps = np.rint(spread * (127 if control is not None else 16383)).astype(int).tolist()
        events = [(0, text(3, lane.name))]
        for frame, step in enumerate(steps):
            if frame and step == steps[frame - 1]:
                continue
            made = bytes((0xB0 | channel, control, step)) if control is not None else bytes((0xE0 | channel, step & 127, step >> 7))
            events.append((clock.ticks(frame / baked.fps), made))
        tracks.append(events)
        said.append(f"{lane.name} {low:g} to {high:g} is {f'controller {control}' if control is not None else 'the bend'} on channel {channel + 1}")
    taken = {round(at, 3) for kind in ("kick", "snare", "hat") for at, _ in baked.control.mix.events.get(kind, [])}
    notes = [(0, text(3, "hits"))]
    count = 0
    for kind, key in DRUMS.items():
        for at, strength in baked.inside(baked.control.mix.events.get(kind, [])):
            if kind == "onset" and any(abs(at + baked.start - other) < 0.03 for other in taken):
                continue
            start = clock.ticks(at)
            notes += [(start, bytes((0x99, key, max(1, round(strength * 127))))), (start + TICKS // 8, bytes((0x89, key, 64)))]
            count += 1
    tracks.append(notes)
    out.write_bytes(b"MThd" + struct.pack(">IHHH", 6, 1, len(tracks), TICKS) + b"".join(track(events) for events in tracks))
    return [(out, f"{count} notes; " + "; ".join(said))]
