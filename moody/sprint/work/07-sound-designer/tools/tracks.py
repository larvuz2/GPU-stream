# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The visualizers' tracks and the films' music, composed here and played by `synth`'s instruments.

    /opt/moody-tools/bin/python tracks.py OUT_FOLDER [V04 V07 V09 V11 V29 V27 V30 V12 V52]

The visualizers' are 30 seconds, V29's tune 22, and V27's bed of rain and a distant city 30 and a seamless loop.
Each is written to `<card>-track.flac` (the beds of V27 and V30 to `-bed.flac`, V12's struck tone to `-tone.flac`, V52's notes to
`-string.flac`, the last two at a -3 dBFS peak) at -14 LUFS with a `.json` beside it: its tempo, its beat and bar
times, the onset of every note of every part, and `levels`, the low, middle, and high bands' loudness for each
frame of 30 per second, each scaled to its own loudest. A visualizer moves from those numbers, so what is seen
is what was played. Every part is collected on its own bus, which is how the onsets and the balance stay per part.
"""

from __future__ import annotations

import argparse
import json
import tempfile
from collections.abc import Callable
from pathlib import Path

import numpy as np
import soundfile
import synth
from mix import master, measure
from synth import RATE, hz

LENGTH = 30.0
FPS = 30


class Track:
    """A piece being written: a bus and a list of onsets for each part, placed by the beat."""

    def __init__(self, title: str, bpm: float, meter: int, length: float = LENGTH, kind: str = "track") -> None:
        """An empty piece of `length` seconds at `bpm`, `meter` beats to the bar; `kind` ends its file names."""
        self.title, self.bpm, self.meter, self.length, self.kind = title, bpm, meter, length, kind
        self.parts: dict[str, np.ndarray] = {}
        self.onsets: dict[str, list[float]] = {}

    def time(self, beat: float) -> float:
        """The second a beat (counted from 0) falls on."""
        return beat * 60 / self.bpm

    def play(self, part: str, beat: float, sound: np.ndarray, gain: float = 1.0) -> None:
        """Puts a sound on a part's bus at a beat, and records its onset."""
        bus = self.parts.setdefault(part, np.zeros((round(self.length * RATE), 2)))
        synth.place(bus, sound, self.time(beat), gain)
        self.onsets.setdefault(part, []).append(round(self.time(beat), 4))


def weight() -> Track:
    """V04: D minor at 64, a drum that lands like a weight, a slow horn line that climbs and comes home."""
    track = Track("Weight", 64, 4)
    beat = 60 / 64
    roots = ["D2", "D2", "Bb1", "Bb1", "G1", "G1", "A1", "D2"]
    chords = [("D3", "A3", "E4"), ("D3", "A3", "F4"), ("Bb2", "F3", "D4"), ("Bb2", "F3", "A3"),
              ("G2", "D3", "Bb3"), ("G2", "D3", "A3"), ("A2", "E3", "C#4"), ("D2", "A2", "F4")]
    for bar, (root, chord) in enumerate(zip(roots, chords)):
        start = bar * 4
        track.play("bass", start, synth.sub(hz(root), 4 * beat, 0.06, 0.5), 0.5 if bar < 7 else 0.8)
        for note in chord:
            track.play("strings", start, synth.pad(hz(note), 4 * beat + 0.4, 1.0, 0.8, 900 + 250 * bar), 0.24)
        if bar < 7:
            track.play("drum", start, synth.boom(48), 0.85)
        if 2 <= bar < 6:
            track.play("drum", start + 2.5, synth.boom(73, 0.9, 11), 0.35)
            track.play("drum", start + 3.5, synth.boom(65, 0.9, 12), 0.45)
    for step in range(8):
        track.play("drum", 26 + step * 0.25, synth.boom(70 + 3 * step, 0.5, 20 + step), 0.18 + 0.07 * step)
    track.play("drum", 28, synth.boom(41, 2.8), 1.0)
    for start, held, note in ((4, 3, "A3"), (7, 1, "G3"), (8, 4, "F3"), (12, 2, "D4"), (14, 2, "C4"), (16, 3, "Bb3"),
                              (19, 1, "A3"), (20, 4, "D4"), (24, 2, "E4"), (26, 2, "C#4"), (28, 4, "D4")):
        track.play("horn", start, synth.horn(hz(note), held * beat + 0.15), 0.48)
    return track


def growl(pitch: float, length: float) -> np.ndarray:
    """The bass line two octaves up, clipped and band-limited: what a phone speaker plays of a bass at 55 Hz."""
    t = synth.seconds(length)
    wave = np.tanh(3 * synth.saw(pitch * 4, t)) * synth.envelope(length, 0.003, 0.02, 0.18)
    return synth.filtered(synth.stereo(wave), synth.HighpassFilter(180), synth.LowpassFilter(1600))


def neon() -> Track:
    """V07: A minor at 128, four on the floor, a resonant bass that opens at the drop, a break, and a last hit."""
    track = Track("Neon", 128, 4)
    beat = 60 / 128
    line = [("A1", 0.0), ("A1", 0.75), ("A2", 1.5), ("A1", 2.0), ("C2", 2.75), ("G1", 3.5)]
    for bar in range(16):
        start = bar * 4
        dropped, broken = bar >= 4, bar in (12, 13)
        for i in range(4):
            if not broken:
                track.play("kick", start + i, synth.kick(1.6 if dropped else 0.8), 0.7)
            track.play("hat", start + i + 0.5, synth.hat(0.07 if dropped else 0.03, i), 1.3)
            if dropped and not broken:
                track.play("hat", start + i + 0.75, synth.hat(0.02, 40 + i), 0.8)
        if dropped and not broken:
            track.play("clap", start + 1, synth.clap(), 1.4)
            track.play("clap", start + 3, synth.clap(5), 1.4)
        for note, offset in line:
            pitch = hz("F1" if bar % 8 == 6 and offset < 2 else note)
            cutoff = 180 + 90 * bar if not dropped else 700 + 1500 * (offset % 1.5) + 400 * (bar % 2)
            track.play("bass", start + offset, synth.acid(pitch, 0.6 * beat, cutoff), 0.28)
            track.play("bass", start + offset, growl(pitch, 0.6 * beat), 0.34 if dropped else 0.17)
        if dropped and bar % 2 == 0:
            for offset, chord in ((0.0, ("A3", "C4", "E4")), (3.5, ("G3", "B3", "D4"))):
                for note in chord:
                    track.play("stab", start + offset, synth.acid(hz(note), 0.45, 3200, 0.3), 0.3)
        if dropped and not broken:
            for i, note in enumerate(("A4", "E5", "C5", "A4", "D5", "E5")):
                track.play("lead", start + i * 0.75 - (0.25 if i > 3 else 0), synth.acid(hz(note), 0.2, 2600 + 500 * (bar % 4), 0.4), 0.2)
    for start, held in ((12, 4), (52, 4)):
        track.play("riser", start, synth.rise(110, held * beat), 0.8)
    for part in ("kick", "clap"):
        track.parts[part][round(track.time(63) * RATE) + RATE // 2 :] = 0
    track.play("kick", 63, synth.boom(55, 0.45), 1.0)
    return track


def sand() -> Track:
    """V09: C major at 80, pads that change every two bars, a few bells, and noise that pours like sand."""
    track = Track("Slow sand", 80, 4)
    beat = 60 / 80
    chords = [("C3", "G3", "E4", "B4"), ("A2", "G3", "C4", "B4"), ("F2", "C3", "A3", "E4"),
              ("G2", "D3", "B3", "E4"), ("C3", "G3", "D4", "E4")]
    noise = np.random.default_rng(31)
    for index, chord in enumerate(chords):
        start = index * 8
        for note in chord:
            track.play("pad", start, synth.pad(hz(note), 8 * beat + 1.2, 1.6 if index else 0.5, 1.8, 1400), 0.2)
        track.play("bass", start, synth.sub(hz(chord[0]) / (2 if chord[0] == "C3" else 1), 8 * beat, 0.8, 1.5), 0.25)
        t = synth.seconds(8 * beat)
        swell = np.sin(np.pi * t / t[-1]) ** 2
        pour = synth.filtered(noise.standard_normal((len(t), 2)) * swell[:, None],
                              synth.HighpassFilter(1800), synth.LowpassFilter(5200))
        track.play("sand", start, pour, 0.07)
    for i, (start, note) in enumerate(((2, "E5"), (5, "G5"), (6.5, "D5"), (10, "C5"), (13, "B4"), (18, "A5"),
                                       (21, "G5"), (22.5, "E5"), (26, "D5"), (29, "G4"), (34, "E5"), (35.5, "C5"))):
        track.play("bell", start, synth.bell(hz(note), 3.5, 0.45 if i % 2 else -0.45), 0.3)
    return track


def light() -> Track:
    """V11: E minor at 60 in three, one wordless voice over a plucked string, nothing else."""
    track = Track("Light", 60, 3)
    bars = [("E2", "B2", "G3"), ("C3", "G3", "E4"), ("G2", "D3", "B3"), ("D3", "A3", "F#4"), ("E2", "B2", "G3"),
            ("A2", "E3", "C4"), ("C3", "G3", "B3"), ("B2", "F#3", "D4"), ("C3", "G3", "E4"), ("E2", "B2", "G3")]
    for bar, (low, middle, high) in enumerate(bars):
        figure = (low, middle, high) if bar == 9 else (low, middle, high, middle, high, middle)
        for i, note in enumerate(figure):
            track.play("harp", bar * 3 + i * 0.5, synth.pluck(hz(note), 3.0, 0.0 if i == 0 else 0.2 * (-1) ** i, 100 + i), 0.55 if i == 0 else 0.35)
    sung = [(3, 2, "B4", "u"), (5, 1, "A4", "o"), (6, 3, "B4", "a"), (9, 2.8, "A4", "o"), (12, 2, "G4", "u"),
            (14, 1, "A4", "o"), (15, 2, "C5", "a"), (17, 1, "B4", "a"), (18, 2, "E5", "a"), (20, 1, "D5", "o"),
            (21, 3, "B4", "o"), (24, 2, "G4", "u"), (26, 1, "F#4", "u"), (27, 3, "E4", "u")]
    phrase = synth.voice([(start, held, hz(note), vowel) for start, held, note, vowel in sung], LENGTH)
    track.parts["voice"] = 0.5 * phrase
    track.onsets["voice"] = [float(start) for start, *_ in sung]
    return track


def festival() -> Track:
    """V29: G major at 120, a plucked dance with its own tune, a shaker, a soft drum, and gusts for the paper."""
    track = Track("Paper festival", 120, 4, 22.0)
    g, c, d, e = ("G2", "B3", "D4", "G4"), ("C3", "C4", "E4", "G4"), ("D3", "A3", "D4", "F#4"), ("E3", "B3", "E4", "G4")
    for bar, (root, *notes) in enumerate((g, g, c, d, g, e, c, d, c, d, g)):
        start = bar * 4
        last = bar == 10
        for i in range(1 if last else 8):
            if i % 2:
                for n, note in enumerate(notes):
                    track.play("guitar", start + i * 0.5 + n * 0.02, synth.pluck(hz(note), 0.5, -0.4, 800 + n), 0.16)
            track.play("shaker", start + i * 0.5, synth.hat(0.03, 90 + i), 0.5 if i % 2 else 0.25)
        for beat in (0,) if last else (0, 2):
            track.play("bass", start + beat, synth.sub(hz(root) * (1 if beat == 0 else 1.498), 0.4, 0.01, 0.15), 0.4)
            track.play("drum", start + beat, synth.kick(0.5), 0.35)
    # The tune, a line to a bar: the beat within the bar and the note.
    tune = (((0, "D5"), (0.5, "G5"), (1.5, "B5"), (2, "A5"), (3, "G5")),
            ((0, "A5"), (1, "D5"), (2.5, "E5"), (3, "G5")),
            ((0, "E5"), (0.5, "G5"), (1.5, "C6"), (2, "B5"), (3, "G5")),
            ((0, "A5"), (1.5, "F#5"), (2, "A5"), (3, "B5")),
            ((0, "D6"), (1, "B5"), (1.5, "G5"), (2.5, "A5"), (3, "B5")),
            ((0, "G5"), (1, "E5"), (2, "B5"), (3.5, "A5")),
            ((0, "C6"), (0.5, "B5"), (1.5, "G5"), (2, "E5"), (3, "C6")),
            ((0, "D6"), (1, "A5"), (2, "F#5"), (2.5, "A5"), (3, "D6")),
            ((0, "E6"), (1, "C6"), (1.5, "G5"), (2.5, "C6"), (3, "E6")),
            ((0, "D6"), (0.5, "A5"), (1, "F#5"), (2, "A5"), (2.5, "B5"), (3, "C6"), (3.5, "A5")),
            ((0, "G5"), (0.12, "B5"), (0.24, "D6"), (0.36, "G6")))
    for bar, line in enumerate(tune):
        for beat, note in line:
            track.play("tune", bar * 4 + beat, synth.pluck(hz(note), 1.4, 0.3, 850), 0.4)
            track.play("tune", bar * 4 + beat, synth.bell(hz(note), 0.6, 0.3), 0.16)
    for note in ("G3", "B3", "D4", "G4"):
        track.play("chord", 40, synth.pad(hz(note), 2.0, 0.05, 0.6, 2000), 0.14)
    for beat, seed in ((0, 41), (15, 42), (31, 43)):
        track.play("gust", beat, synth.whoosh(1.8, seed), 0.45)
    return track


def band(noise: np.ndarray, low: float, high: float, tilt: float) -> np.ndarray:
    """Noise between two frequencies, at unit loudness; filtered round the whole length, so it loops."""
    spectrum = np.fft.rfft(noise, axis=0)
    f = np.fft.rfftfreq(len(noise), 1 / RATE)
    keep = np.clip(f / low - 0.5, 0, 1) * np.clip(2 - f / high, 0, 1) * (np.maximum(f, low) / low) ** -tilt
    out = np.fft.irfft(spectrum * keep[:, None], len(noise), axis=0)
    return out / np.sqrt(np.mean(out**2))


def rain() -> Track:
    """V27: steady rain, drops close by, a city far off with cars passing on the wet road, and two low chords.

    Everything wraps over the end into the start, so the bed repeats without a seam.
    """
    track = Track("Rain over the city", 60, 4, LENGTH, "bed")
    size = round(track.length * RATE)
    random = np.random.default_rng(27)
    t = np.arange(size) / RATE
    breathe = 1 + 0.15 * np.sin(2 * np.pi * 3 * t / track.length)

    def add(part: str, sound: np.ndarray, at: float, gain: float) -> None:
        """Puts a sound on a part, its tail carrying over the loop's end."""
        bus = track.parts.setdefault(part, np.zeros((size, 2)))
        np.add.at(bus, (round(at * RATE) + np.arange(len(sound))) % size, gain * sound)
        track.onsets.setdefault(part, []).append(round(at, 4))

    track.parts["rain"] = band(random.standard_normal((size, 2)), 500, 8000, 0.45) * breathe[:, None] * 0.11
    track.parts["city"] = band(random.standard_normal((size, 2)), 60, 420, 0.8) * (1.3 - 0.3 * breathe)[:, None] * 0.09
    for at in np.sort(random.uniform(0, track.length, 150)):
        pitch = random.uniform(900, 3200)
        s = synth.seconds(0.05)
        drop = synth.sine(pitch * (1 + 6 * s), s) * np.exp(-s / 0.008)
        add("drops", synth.stereo(drop, random.uniform(-0.9, 0.9)), float(at), random.uniform(0.02, 0.09))
    for at, side in ((4.0, -1), (13.5, 1), (23.0, -1)):
        s = synth.seconds(4.0)
        swell = (np.sin(np.pi * s / 4.0) ** 3)[:, None]
        pan = np.column_stack([1 - side * (s / 4 - 0.5), 1 + side * (s / 4 - 0.5)])
        add("cars", band(random.standard_normal((len(s), 2)), 250, 2600, 0.6) * swell * pan, at, 0.07)
    for at, chord in ((0.0, ("D3", "A3", "F4")), (15.0, ("A#2", "F3", "D4"))):
        for note in chord:
            add("pad", synth.pad(hz(note), 17.0, 3.0, 3.0, 800), at, 0.035)
    return track


def kitchen() -> Track:
    """V30: a small kitchen at 12 pictures a second: a marimba figure, a knife, a simmering pot, a spoon, a ding.

    At 120 beats a minute a beat is 6 pictures and an eighth note 3, so every knock falls on a drawing. Everything
    wraps over the end into the start, so the bed repeats without a seam.
    """
    track = Track("Little clay kitchen", 120, 4, 20.0, "bed")
    size = round(track.length * RATE)
    random = np.random.default_rng(30)

    def add(part: str, sound: np.ndarray, beat: float, gain: float) -> None:
        bus = track.parts.setdefault(part, np.zeros((size, 2)))
        np.add.at(bus, (round(track.time(beat) * RATE) + np.arange(len(sound))) % size, gain * sound)
        track.onsets.setdefault(part, []).append(round(track.time(beat), 4))

    def wood(pitch: float, length: float, pan: float) -> np.ndarray:
        t = synth.seconds(length)
        body = synth.sine(pitch, t) * np.exp(-t / 0.09) + 0.3 * synth.sine(pitch * 3.93, t) * np.exp(-t / 0.025)
        return synth.stereo(body * synth.envelope(length, 0.002, 0.05), pan)

    chords = (("C3", "C5", "E5", "G5"), ("A2", "A4", "C5", "E5"), ("F2", "A4", "C5", "F5"), ("G2", "B4", "D5", "G5"))
    for bar in range(10):
        root, *notes = chords[bar % 4] if bar < 8 else chords[(bar - 8) * 3]
        for beat, note in ((0, 0), (1.5, 1), (2, 2), (3, 1), (3.5, 0)):
            add("marimba", wood(hz(notes[note]), 0.5, 0.25), bar * 4 + beat, 0.3)
        for beat in (0, 2):
            add("bass", synth.sub(hz(root), 0.5, 0.01, 0.2), bar * 4 + beat, 0.22)
    for bar in (1, 3, 7):
        for i in range(6):
            chop = synth.filtered(random.standard_normal(len(synth.seconds(0.08))), synth.HighpassFilter(700)) * np.exp(
                -synth.seconds(0.08) / 0.008)
            add("knife", synth.stereo(chop * 0.5, -0.4) + wood(190, 0.08, -0.4), bar * 4 + i * 0.5, 0.35)
    for at in np.sort(random.uniform(16, 36, 90)):
        t = synth.seconds(0.06)
        pitch = random.uniform(250, 700)
        bubble = synth.sine(pitch * (1 + 9 * t), t) * np.sin(np.pi * t / 0.06)
        add("pot", synth.stereo(bubble, random.uniform(0.0, 0.7)), float(at), random.uniform(0.04, 0.12))
    for beat in (21, 21.5, 29, 29.5):
        add("spoon", synth.bell(hz("E6"), 0.35, 0.4), beat, 0.22)
    add("ding", synth.bell(hz("C6"), 2.0), 36, 0.45)
    return track


def eclipse() -> Track:
    """V12: one struck bowl, to start on the picture of totality, fading for 14 seconds."""
    track = Track("Totality", 60, 4, 14.0, "tone")
    t = synth.seconds(14.0)
    wave = sum(a * (synth.sine(146.83 * r, t) + synth.sine(146.83 * r + 0.6, t)) * np.exp(-t / d)
               for r, a, d in ((1.0, 1.0, 5.0), (2.76, 0.5, 2.8), (5.4, 0.22, 1.3), (8.93, 0.08, 0.6)))
    track.play("bowl", 0, synth.stereo(wave * synth.envelope(14.0, 0.008, 1.5)))
    return track


def string() -> Track:
    """V52: one string of 110 Hz plucked whole, then halved, in thirds, and in quarters, 4 seconds apart."""
    track = Track("One string", 60, 4, 16.0, "string")
    for part, divided in enumerate((1, 2, 3, 4)):
        track.play("string", part * 4, synth.pluck(110.0 * divided, 3.9), 0.8)
    return track


# Each card's piece, its reverb's size and level, and the fade at its end.
TRACKS: dict[str, tuple[Callable[[], Track], float, float, float]] = {
    "V04": (weight, 0.85, 0.22, 1.0),
    "V07": (neon, 0.3, 0.06, 0.15),
    "V09": (sand, 0.9, 0.3, 2.5),
    "V11": (light, 0.75, 0.2, 1.2),
    "V29": (festival, 0.35, 0.12, 0.6),
    "V27": (rain, 0.0, 0.0, 0.0),
    "V30": (kitchen, 0.0, 0.0, 0.0),
    "V12": (eclipse, 0.7, 0.2, 1.0),
    "V52": (string, 0.0, 0.0, 0.1),
}


def levels(sound: np.ndarray) -> dict[str, list[float]]:
    """For each video frame, how loud the low, middle, and high bands are, 1 being that band's loudest frame."""
    spectrum = np.fft.rfft(sound.mean(axis=1))
    frequency = np.fft.rfftfreq(len(sound), 1 / RATE)
    out = {}
    for name, low, high in (("low", 0, 150), ("mid", 150, 2000), ("high", 2000, RATE)):
        band = np.fft.irfft(np.where((frequency >= low) & (frequency < high), spectrum, 0), len(sound))
        rms = np.sqrt(np.mean(band.reshape(-1, RATE // FPS) ** 2, axis=1))
        out[name] = [round(float(v), 3) for v in rms / rms.max()]
    return out


def render(card: str, folder: Path) -> None:
    """Writes one card's track and its timing, and prints what it measures."""
    compose, size, wet, fade = TRACKS[card]
    track = compose()
    dry = sum((bus for name, bus in track.parts.items() if name in ("kick", "bass")), np.zeros((round(track.length * RATE), 2)))
    sent = sum(bus for name, bus in track.parts.items() if name not in ("kick", "bass"))
    looped = track.kind == "bed"
    # A loop takes no reverb, whose tail would be missing at its start, and its filter runs in over a turn before it.
    mixed = dry + (synth.room(sent, size, wet) if wet else sent)
    sound = synth.filtered(np.tile(mixed, (2 if looped else 1, 1)), synth.HighpassFilter(28))[-len(mixed) :]
    # The reverb's two sides differ enough on a sparse piece to pull it off center.
    sides = np.sqrt(np.mean(sound**2, axis=0))
    sound *= sides.mean() / sides
    if fade:
        sound[-round(fade * RATE) :] *= np.linspace(1, 0, round(fade * RATE))[:, None] ** 1.5
    flac = folder / f"{card}-{track.kind}.flac"
    with tempfile.TemporaryDirectory() as name:
        premix = Path(name) / "premix.wav"
        # A loop is mastered with a turn on each side and cut out, so the resampler's edges are not at its seam.
        turns = 3 if looped else 1
        soundfile.write(premix, np.tile(sound * 0.3, (turns, 1)), RATE, subtype="FLOAT")
        if track.kind in ("tone", "string"):
            # A lone struck sound keeps its shape: its peak is set, and the film's mix sets the loudness.
            soundfile.write(flac, sound * 0.7 / np.abs(sound).max(), RATE, subtype="PCM_16")
            lufs, peak = measure(flac)
        else:
            lufs, peak = master(premix, flac, ["-c:a", "flac", "-sample_fmt", "s16"])
        if looped:
            kept = soundfile.read(flac, always_2d=True)[0][len(sound) : 2 * len(sound)]
            soundfile.write(flac, kept, RATE, subtype="PCM_16")
            lufs, peak = measure(flac)
    beats = [round(track.time(i), 4) for i in range(int(track.length * track.bpm / 60))]
    facts = {
        "card": card, "title": track.title, "seconds": track.length, "loops": looped, "bpm": track.bpm, "beats_per_bar": track.meter,
        "lufs": lufs, "true_peak_dbtp": peak, "beats": beats, "bars": beats[:: track.meter],
        **({"notes": [{"time": 4.0 * i, "parts": i + 1, "hz": 110.0 * (i + 1)} for i in range(4)]} if card == "V52" else {}),
        "onsets": {part: sorted(set(times)) for part, times in track.onsets.items()},
        "levels_fps": FPS, "levels": levels(soundfile.read(flac, always_2d=True)[0]),
        "credits": [], "remake": f"/opt/moody-tools/bin/python moody/sprint/work/07-sound-designer/tools/tracks.py moody/sprint/work/07-sound-designer/media {card}",
    }
    (folder / f"{card}-{track.kind}.json").write_text(json.dumps(facts, separators=(",", ":")) + "\n", encoding="utf-8")
    print(f"{flac.name}: {track.bpm:g} bpm, {lufs:.1f} LUFS, {peak:.1f} dBTP")


def main() -> None:
    """Render the named cards' tracks, or all of them."""
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("folder", type=Path)
    parser.add_argument("cards", nargs="*", default=list(TRACKS))
    arguments = parser.parse_args()
    arguments.folder.mkdir(parents=True, exist_ok=True)
    for card in arguments.cards:
        render(card, arguments.folder)


if __name__ == "__main__":
    main()
