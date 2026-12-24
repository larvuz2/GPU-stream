# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The sampler: a track's notes played by the recordings of an instrument.

A note plays the zones its key and velocity choose. Notes that would be the
same sound (one zone, one key, one shade of tone) are made once, as long as
the longest of them, and each is then a copy with its own loudness, start, and
end. Making one is a single pass of `dsp.resampled`: the recording unrolled
along its loop as far as the note needs, moved to the key's pitch and to
48 kHz, and shaded for its velocity.

**Tone.** A harder note is brighter as well as louder. A recorded take has the
tone of one loudness, so the velocities on each side of it are shaded by a
shelf over the note's upper partials, on a scale of 12 dB from the softest
note to the hardest; the take changes where the shades meet. A felt piano's
notes also pass the filter its felt is (`recordings.Felt`).

**Time.** The place in a recording where the note is heard to begin lands on
the note's start, so a section's bows start moving a little before the beat.
What would sound before the score begins is left out, faded in over 5 ms at
most.

**Ends.** A note let go fades in its instrument's release; a piano's top keys
have no damper and ring on. A key played again stops the note it was still
sounding, as it does on the instrument, so repeated notes under a pedal do not
pile up. A kit's sounds ring as recorded, but for its rolls.
"""

from __future__ import annotations

from collections import defaultdict
from dataclasses import replace

import numpy as np

from . import dsp
from .library import Recorded
from .performance import REFERENCE_DB, Note

SHADE = 8
"""How many velocities share one shade of tone."""
TILT_DB = 12.0
"""How much brighter the hardest note is than the softest, beyond what the takes themselves hold."""
KEY_NOISE_DB, PEDAL_NOISE_DB = -33.0, -36.0
"""How loud a felt piano's key coming up and its pedal moving are, beside its loudest note."""
RESTRUCK = 0.09
"""Seconds a string takes to give way to the same key struck again."""


def play(made: Recorded, notes: list[Note], length: int, random: np.random.Generator, pedals: list[tuple[float, float]] = ()) -> np.ndarray:
    """Every note of a track in one stereo sound of `length` samples; `pedals` are when a piano's pedal goes down and up."""
    out = np.zeros((2, length), np.float32)
    groups: dict[tuple[int, int, int], list[tuple[Note, float, bool]]] = defaultdict(list)
    for note, cut in _in_turn(made, notes):
        velocity = max(1, min(127, note.velocity))
        rows = made.rows(note.key, velocity)
        if note.key in made.swells:
            rows = [min(rows, key=lambda row: abs(made.zones[row[2]]["peak"] - note.length))]
        for soft, loud, zone, gain in rows:
            middle = (soft + loud) / 2
            shade = round((velocity - middle) / SHADE)
            level = gain + REFERENCE_DB + made.dynamics * np.log10(velocity / 127)
            groups[zone, note.key, shade].append((note, float(dsp.gain(level)), cut))
    for (number, key, shade), played in groups.items():
        _voices(made, number, key, shade, played, out)
    if made.felt:
        _mechanics(made, notes, pedals, random, out)
    return out


def _in_turn(made: Recorded, notes: list[Note]) -> list[tuple[Note, bool]]:
    """The notes with each cut short where its key is played again, and whether it was."""
    if made.hits:
        return [(note, False) for note in notes]
    by_key: dict[int, list[Note]] = defaultdict(list)
    for note in sorted(notes, key=lambda note: note.start):
        by_key[note.key].append(note)
    out = []
    for same in by_key.values():
        for note, after in zip(same, [*same[1:], None]):
            if after and note.key < made.undamped and note.end > after.start:
                held = max(0.0, after.start - note.start)
                out.append((replace(note, length=min(note.length, held), rings=max(0.0, held - note.length)), True))
            else:
                out.append((note, False))
    return out


def _voices(made: Recorded, number: int, key: int, shade: int, played: list[tuple[Note, float, bool]], out: np.ndarray) -> None:
    """Adds to `out` every note that is one zone at one key in one shade."""
    zone = made.zones[number]
    sound, rate = made.recording(zone["file"])
    tracking = zone.get("tracking", 1)
    ratio = dsp.RATE / rate * 2 ** (-(key - zone["pitch"]) * tracking / 12)
    lead = zone["onset"] * ratio
    rings = key >= made.undamped or (bool(made.hits) and key not in made.rolls)
    release = zone["env"][4] if "env" in zone else made.release * (1.4 - 0.8 * (key - made.low) / max(1, made.high - made.low))
    release = max(release, 0.03)
    tail = min(release * (0.7 if "env" in zone else 1.0), 6.0)
    loop = zone.get("loop")
    longest = max(note.end - note.start for note, _, _ in played) + tail
    wanted = int((longest * dsp.RATE + lead) / ratio) + 64
    if loop:
        turns = max(0, -(-(wanted - loop[1]) // (loop[1] - loop[0])))
        sound = np.concatenate([sound[:, : loop[1]], np.tile(sound[:, loop[0] : loop[1]], (1, turns))], 1)
    if not rings or loop:
        sound = sound[:, :wanted]
    voice = dsp.resampled(sound, ratio, lambda f: _tone(made, zone, key, shade, f))
    if voice.shape[0] == 1:
        place = zone.get("pan", 0.0)
        voice = voice * np.array([[np.cos((place + 1) * np.pi / 4)], [np.sin((place + 1) * np.pi / 4)]], np.float32)
    else:
        even = zone.get("even", made.balance) / 2
        voice = voice * np.array([[dsp.gain(-even)], [dsp.gain(even)]], np.float32)
    if made.felt:
        soft = int(made.felt["soften"] * dsp.RATE)
        voice[:, :soft] *= dsp.fade(soft)
    for note, gain, cut in played:
        first = round(note.start * dsp.RATE - lead)
        if key in made.swells:
            first = round((note.start + note.length - zone["peak"]) * dsp.RATE)
        held = voice.shape[1] if rings else min(voice.shape[1], int((note.end - note.start + tail) * dsp.RATE + lead))
        shape = _shape(zone, held, lead, note, RESTRUCK if cut else release, rings)
        skip = max(0, -first)
        end = min(out.shape[1], first + held)
        if end <= first + skip:
            continue
        piece = voice[:, skip : end - first] * (shape[skip : end - first] * np.float32(gain))
        if skip:
            into = min(piece.shape[1], skip, int(0.005 * dsp.RATE))
            piece[:, :into] *= dsp.fade(into)
        out[:, first + skip : end] += piece


def _shape(zone: dict, length: int, lead: float, note: Note, release: float, rings: bool) -> np.ndarray:
    """A note's loudness over its sound: the sound font's envelope where the zone has one, then the fall once it is let go."""
    shape = np.ones(length, np.float32)
    time = None
    if "env" in zone:
        attack, hold, decay, sustain, _ = zone["env"]
        time = np.arange(length, dtype=np.float32) / dsp.RATE
        if decay and sustain:
            shape = dsp.gain(-np.minimum(np.maximum(time - attack - hold, 0) * 100 / decay, sustain)).astype(np.float32)
        rise = min(length, max(int(attack * dsp.RATE), 48))
        shape[:rise] *= dsp.fade(rise)
    if rings:
        return shape
    let_go = int((note.end - note.start) * dsp.RATE + lead)
    if let_go < length:
        after = np.arange(length - let_go, dtype=np.float32) / dsp.RATE
        # The sound font counts a release to 100 dB down; a recording's is a damper's, most of it over in a third of the time
        falling = np.exp(-after * (11.5 if "env" in zone else 5.0) / release)
        shape[let_go:] *= falling
        end = min(length - let_go, int(max(0.02, release * 0.35) * dsp.RATE))
        shape[length - end :] *= dsp.fade(end)[::-1]
    return shape


def _tone(made: Recorded, zone: dict, key: int, shade: int, f: np.ndarray) -> np.ndarray:
    """What a voice's spectrum is multiplied by: its velocity's shade, the font's filter, and a felt's."""
    note = 440 * 2 ** ((key - 69) / 12)
    corner = np.clip(4 * note, 700, 4000)
    response = dsp.gain(TILT_DB * shade * SHADE / 127 * f**2 / (f**2 + corner**2))
    if "cut" in zone:
        response = response * dsp.low_pass(zone["cut"])(f)
    if made.felt:
        low, high = made.felt["cut"]
        across = np.clip((key - made.low) / (made.high - made.low), 0, 1)
        cut = low * (high / low) ** across
        takes = [row for row in made.rows(key, 1) + made.rows(key, 64) + made.rows(key, 127) if made.zones[row[2]] is zone]
        velocity = (takes[0][0] + takes[0][1]) / 2 + shade * SHADE if takes else 64
        response = response * dsp.low_pass(cut * 2 ** (made.felt["octaves"] * (velocity / 127 - 0.5)))(f)
    return response


def _mechanics(made: Recorded, notes: list[Note], pedals: list[tuple[float, float]], random: np.random.Generator, out: np.ndarray) -> None:
    """A felt piano's keys coming up and its pedal moving, each a recording of the same piano, faint under the notes."""

    def add(zone: dict, level: float, at: float, key: float | None = None) -> None:
        sound, rate = made.recording(zone["file"])
        ratio = dsp.RATE / rate * (1.0 if key is None else 2 ** (-key / 12))
        voice = dsp.resampled(sound, ratio, dsp.low_pass(2600)) * np.float32(dsp.gain(level + REFERENCE_DB + random.uniform(-2, 2)))
        # The recording goes on with the room's hiss, which would be heard to stop
        fall = min(voice.shape[1] // 2, int(0.25 * dsp.RATE))
        voice[:, voice.shape[1] - fall :] *= dsp.fade(fall)[::-1]
        first = round(at * dsp.RATE)
        end = min(out.shape[1], first + voice.shape[1])
        if 0 <= first < end:
            out[:, first:end] += voice[:, : end - first]

    keys = made.felt["keys"]
    for note in notes:
        key, zone, level = min(keys, key=lambda row: abs(row[0] - note.key))
        add(zone, level + KEY_NOISE_DB, note.start + note.length, note.key - key)
    down, up = made.felt["pedal"]
    for pressed, lifted in pedals:
        for takes, at in ((down, pressed), (up, lifted)):
            zone, level = takes[random.integers(len(takes))]
            add(zone, level + PEDAL_NOISE_DB, at)
