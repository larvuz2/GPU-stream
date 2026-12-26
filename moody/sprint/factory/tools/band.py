# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""A small band of recorded instruments, played from code so that it breathes.

A score made of sine waves sounds like a computer however good its notes are. Here every note is a
recording of a real instrument (the MuseScore General and FluidR3 sets, MIT, with parts in the public
domain), and `Band` plays it the way hands do: nobody lands exactly on the beat, repeated notes differ,
a phrase swells and falls, and the pulse leans a little. On top go `field` recordings of real places
(US National Park Service, public domain) and `hit`s of recorded objects (Sonic Pi's samples, CC0).

    from band import Band, field, hit, mix
    b = Band(bpm=92, seed=7)
    b.play("nylon guitar", [(0, 1, "E3", .6), (1, 1, "B3", .5), (2, 2, ["G3", "E4"], .7)])
    b.play("cello", [(0, 4, "E2", .5)], pan=-.3, swell=.35)
    b.drums([(0, "kick", .7), (1, "brush", .4), (1.5, "shaker", .3)])
    music = b.render(24.0)                       # stereo float, 48 kHz
    bed = field("rain", 24.0, gain=-26)
    mix("music.wav", music, bed, (hit("perc_door"), 3.2, -12))

Times and lengths are in beats, a strength runs from 0 to 1, and `python band.py` lists what there is.
"""

from __future__ import annotations

import random
import re
import subprocess
import sys
import tempfile
from collections.abc import Iterable, Sequence
from pathlib import Path

import mido
import numpy as np
import soundfile
from scipy.signal import resample_poly

RATE = 48000
FONTS = {"full": Path("/usr/share/sounds/sf3/MuseScore_General_Full.sf3"), "fluid": Path("/usr/share/sounds/sf2/FluidR3_GM.sf2")}
FIELD = Path("/opt/moody-field")
OBJECTS = Path("/usr/share/sonic-pi/samples")
INSTRUMENTS = {
    "piano": 0, "felt piano": 0, "electric piano": 4, "celesta": 8, "music box": 10, "vibraphone": 11, "marimba": 12, "xylophone": 13,
    "tubular bells": 14, "dulcimer": 15, "organ": 19, "reed organ": 20, "accordion": 21, "harmonica": 22, "nylon guitar": 24,
    "steel guitar": 25, "jazz guitar": 26, "clean guitar": 27, "muted guitar": 28, "upright bass": 32, "finger bass": 33,
    "fretless bass": 35, "violin": 40, "viola": 41, "cello": 42, "contrabass": 43, "tremolo strings": 44, "pizzicato": 45, "harp": 46,
    "timpani": 47, "strings": 48, "slow strings": 49, "choir": 52, "voice oohs": 53, "trumpet": 56, "trombone": 57, "tuba": 58,
    "muted trumpet": 59, "french horn": 60, "brass": 61, "soprano sax": 64, "alto sax": 65, "tenor sax": 66, "oboe": 68,
    "english horn": 69, "bassoon": 70, "clarinet": 71, "piccolo": 72, "flute": 73, "recorder": 74, "pan flute": 75, "ocarina": 79,
    "sitar": 104, "banjo": 105, "shamisen": 106, "koto": 107, "kalimba": 108, "bagpipe": 109, "fiddle": 110, "steel drums": 114,
    "woodblock": 115, "taiko": 116,
}
"""The General MIDI program of each instrument that these sets hold as a recording; synthesizers are left out on purpose."""

SUSTAINED = {"violin", "viola", "cello", "contrabass", "strings", "slow strings", "tremolo strings", "choir", "voice oohs", "organ",
             "reed organ", "accordion", "harmonica", "trumpet", "trombone", "tuba", "muted trumpet", "french horn", "brass",
             "soprano sax", "alto sax", "tenor sax", "oboe", "english horn", "bassoon", "clarinet", "piccolo", "flute", "recorder",
             "pan flute", "ocarina", "bagpipe", "fiddle"}
KITS = {"standard": 0, "room": 8, "jazz": 32, "brush": 40, "orchestra": 48}
DRUMS = {"kick": 36, "snare": 38, "rim": 37, "brush": 38, "clap": 39, "hat": 42, "pedal hat": 44, "open hat": 46, "low tom": 45,
         "mid tom": 47, "high tom": 50, "crash": 49, "ride": 51, "ride bell": 53, "tambourine": 54, "cowbell": 56, "high bongo": 60,
         "low bongo": 61, "mute conga": 62, "open conga": 63, "low conga": 64, "shaker": 70, "cabasa": 69, "claves": 75,
         "high woodblock": 76, "low woodblock": 77, "triangle": 81}
STEPS = {"C": 0, "D": 2, "E": 4, "F": 5, "G": 7, "A": 9, "B": 11}

Note = tuple[float, float, "str | int | Sequence[str | int]", float]


def number(name: str | int) -> int:
    """The MIDI number of a note such as `F#3`, `Bb4`, or 60; C4 is middle C."""
    if isinstance(name, int):
        return name
    found = re.fullmatch(r"([A-G])([#b]?)(-?\d)", name)
    if not found:
        raise ValueError(f"{name!r} is no note: write F#3 or Bb4")
    letter, sign, octave = found.groups()
    return 12 * (int(octave) + 1) + STEPS[letter] + {"#": 1, "b": -1, "": 0}[sign]


class Band:
    """Players who share a tempo; each `play` adds one part, and `render` records them in one room."""

    def __init__(self, bpm: float, seed: int, font: str = "full", loose: float = 1.0, swing: float = 0.0, room: float = 0.35) -> None:
        """`loose` scales how far hands stray, `swing` (0 to 0.33) delays off-beats, and `room` is the wetness of the hall."""
        self.beat, self.font, self.loose, self.swing, self.room = 60 / bpm, FONTS[font], loose, swing, room
        self.random = random.Random(seed)
        self.parts: list[tuple[int | None, list[tuple[float, float, int, int]], float, float, float, bool]] = []

    def at(self, beat: float) -> float:
        """The second a beat falls on, with the off-beat delayed by the swing and the pulse leaning slowly by a few milliseconds."""
        half = beat % 1
        late = self.swing * 0.5 * self.beat if 0.4 < half < 0.6 else 0.0
        return beat * self.beat + late + 0.006 * self.loose * np.sin(beat * 0.39)

    def play(self, instrument: str, notes: Iterable[Note], gain: float = 0.0, pan: float = 0.0, swell: float = 0.0, lay: float = 0.0) -> None:
        """Add a part of `(beat, beats, note or chord, strength)`.

        `gain` is in dB, `swell` (0 to 1) makes a sustained instrument open and close each note, and `lay` plays the
        whole part that many milliseconds behind the beat. A chord is rolled from its lowest note, as fingers do.
        """
        if instrument not in INSTRUMENTS:
            raise ValueError(f"no {instrument!r}: {', '.join(INSTRUMENTS)}")
        score, long = [], instrument in SUSTAINED
        for beat, beats, what, strength in notes:
            chord = sorted(number(n) for n in ([what] if isinstance(what, (str, int)) else what))
            start = self.at(beat) + lay / 1000 + self.random.gauss(0, 0.008) * self.loose
            for order, pitch in enumerate(chord):
                touch = strength * (1 + self.random.gauss(0, 0.07) * self.loose) * (1.0 if order == len(chord) - 1 else 0.88)
                roll = order * self.random.uniform(0.004, 0.016) * self.loose * (0.4 if long else 1)
                length = beats * self.beat * (1.03 if long else self.random.uniform(0.9, 1.0))
                score.append((max(0.0, start + roll), length, pitch, int(np.clip(20 + 100 * touch, 8, 122))))
        self.parts.append((INSTRUMENTS[instrument], score, gain, pan, swell if long else 0.0, instrument == "felt piano"))

    def drums(self, hits: Iterable[tuple[float, str, float]], kit: str = "standard", gain: float = 0.0, lay: float = 4.0) -> None:
        """Add recorded drums as `(beat, drum, strength)`, a few milliseconds behind the beat unless `lay` says otherwise."""
        score = []
        for beat, drum, strength in hits:
            start = self.at(beat) + lay / 1000 + self.random.gauss(0, 0.005) * self.loose
            touch = strength * (1 + self.random.gauss(0, 0.1) * self.loose)
            score.append((max(0.0, start), 0.2, DRUMS[drum], int(np.clip(15 + 105 * touch, 6, 122))))
        self.parts.append((None, score, gain, float(KITS[kit]), 0.0, False))

    def render(self, seconds: float) -> np.ndarray:
        """Record every part alone, set it in the picture, and return the sum as stereo floats at 48 kHz, peaking near -6 dBFS."""
        total = np.zeros((round(seconds * RATE), 2))
        with tempfile.TemporaryDirectory() as name:
            for index, (program, score, gain, pan, swell, felt) in enumerate(self.parts):
                song, wav = Path(name) / f"{index}.mid", Path(name) / f"{index}.wav"
                self._write(song, program, score, pan, swell)
                subprocess.run(["fluidsynth", "-ni", "-q", "-r", str(RATE), "-g", "0.5", "-O", "float", "-T", "wav",
                                "-o", f"synth.reverb.level={self.room}", "-o", "synth.reverb.room-size=0.55", "-o", "synth.chorus.active=0",
                                "-F", str(wav), str(self.font), str(song)], check=True, capture_output=True)
                sound = soundfile.read(wav, always_2d=True)[0][: len(total)]
                if felt:
                    sound = soften(sound, 1900)
                total[: len(sound)] += sound * 10 ** (gain / 20)
        return warm(total)

    def _write(self, path: Path, program: int | None, score: list[tuple[float, float, int, int]], pan: float, swell: float) -> None:
        """One part as a MIDI file in milliseconds, with an expression curve under each long note when it swells."""
        channel = 9 if program is None else 0
        song = mido.MidiFile(ticks_per_beat=1000)
        track = mido.MidiTrack([mido.MetaMessage("set_tempo", tempo=1_000_000), mido.Message(
            "program_change", channel=channel, program=int(pan) if program is None else program)])
        song.tracks.append(track)
        events: list[tuple[int, int, mido.Message]] = []
        if program is not None:
            events.append((0, 0, mido.Message("control_change", control=10, value=int(64 + 63 * np.clip(pan, -1, 1)))))
        events.append((0, 0, mido.Message("control_change", channel=channel, control=91, value=90)))
        for start, length, pitch, velocity in score:
            events.append((round(start * 1000), 2, mido.Message("note_on", channel=channel, note=pitch, velocity=velocity)))
            events.append((round((start + length) * 1000), 1, mido.Message("note_off", channel=channel, note=pitch)))
            if swell and length > 0.35:
                for step in range(13):
                    level = 1 - swell * (1 - np.sin(np.pi * min(1.0, 0.12 + step / 13 * 0.95)))
                    events.append((round((start + length * step / 13) * 1000), 0, mido.Message("control_change", control=11, value=int(127 * level))))
        last = 0
        for when, _, message in sorted(events, key=lambda event: event[:2]):
            track.append(message.copy(time=when - last))
            last = when
        song.save(path)


def soften(sound: np.ndarray, cutoff: float) -> np.ndarray:
    """A gentle low-pass, as felt between a hammer and its string."""
    alpha = 1 - np.exp(-2 * np.pi * cutoff / RATE)
    from scipy.signal import lfilter
    return lfilter([alpha], [1, alpha - 1], lfilter([alpha], [1, alpha - 1], sound, axis=0), axis=0) * 1.5


def warm(sound: np.ndarray, drive: float = 1.3) -> np.ndarray:
    """The rounding of tape: loud moments bend instead of standing out, then the sum is set to peak at -6 dBFS."""
    level = np.max(np.abs(sound))
    if level < 1e-6:
        return sound
    bent = np.tanh(sound / level * drive) / np.tanh(drive)
    return bent / np.max(np.abs(bent)) * 0.5


def read(path: Path) -> np.ndarray:
    """A recording as stereo floats at 48 kHz."""
    if path.suffix == ".mp3":
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(path), "-f", "f32le", "-ac", "2", "-ar", str(RATE), "-"], capture_output=True, check=True).stdout
        return np.frombuffer(raw, dtype=np.float32).reshape(-1, 2).astype(float)
    sound, rate = soundfile.read(path, always_2d=True)
    sound = resample_poly(sound, RATE, rate, axis=0) if rate != RATE else sound
    return np.repeat(sound, 2, axis=1) if sound.shape[1] == 1 else sound[:, :2]


def level(sound: np.ndarray, gain: float) -> np.ndarray:
    """The sound with its loud parts (95th percentile of short RMS) at `gain` dBFS."""
    step = RATE // 10
    loud = np.percentile([np.sqrt(np.mean(sound[a : a + step] ** 2)) for a in range(0, max(1, len(sound) - step), step)], 95)
    return sound * 10 ** (gain / 20) / max(loud, 1e-6)


def field(name: str, seconds: float, gain: float = -30.0, start: float = 0.0, fade: float = 0.6) -> np.ndarray:
    """`seconds` of a real place from `start`, crossfaded onto itself where the recording is shorter, its loud parts at `gain` dBFS."""
    sound = read(FIELD / f"{name}.mp3")[round(start * RATE):]
    need, over = round(seconds * RATE), RATE
    while len(sound) < need:
        ramp = np.linspace(0, 1, over)[:, None]
        sound = np.concatenate([sound[:-over], sound[-over:] * (1 - ramp) + sound[:over] * ramp, sound[over:]])
    sound = sound[:need].copy()
    edge = round(fade * RATE)
    sound[:edge] *= np.linspace(0, 1, edge)[:, None]
    sound[-edge:] *= np.linspace(1, 0, edge)[:, None]
    return level(sound, gain)


def hit(name: str, pitch: float = 1.0, seconds: float | None = None) -> np.ndarray:
    """A recorded object by its file name (`perc_door`, `misc_crow`), `pitch` times as fast, cut and faded at `seconds`; peak at 0 dBFS."""
    sound = read(OBJECTS / f"{name}.flac")
    if pitch != 1:
        places = np.arange(0, len(sound) - 1, pitch)
        sound = np.stack([np.interp(places, np.arange(len(sound)), sound[:, c]) for c in (0, 1)], axis=1)
    if seconds:
        sound = sound[: round(seconds * RATE)].copy()
        tail = min(len(sound), RATE // 20)
        sound[-tail:] *= np.linspace(1, 0, tail)[:, None]
    return sound / max(np.max(np.abs(sound)), 1e-6)


def place(total: np.ndarray, sound: np.ndarray, at: float, gain: float = 0.0) -> None:
    """Add `sound` into `total` at `at` seconds, `gain` dB louder; what falls outside is cut."""
    start = round(at * RATE)
    sound = sound[max(0, -start):]
    start = max(0, start)
    sound = sound[: max(0, len(total) - start)]
    total[start : start + len(sound)] += sound * 10 ** (gain / 20)


def mix(out: str | Path, music: np.ndarray, *layers: np.ndarray | tuple[np.ndarray, float, float]) -> np.ndarray:
    """Lay the layers over the music (`(sound, seconds, dB)` for one that starts later), write `out`, and return the sum."""
    total = music.copy()
    for layer in layers:
        place(total, *(layer if isinstance(layer, tuple) else (layer, 0.0, 0.0)))
    soundfile.write(out, total, RATE, subtype="FLOAT")
    return total


if __name__ == "__main__":
    print("instruments:", ", ".join(INSTRUMENTS))
    print("drums:", ", ".join(DRUMS), "| kits:", ", ".join(KITS))
    print("places:", ", ".join(sorted(p.stem for p in FIELD.glob("*.mp3"))))
    print("objects:", ", ".join(sorted(p.stem for p in OBJECTS.glob("*.flac"))))
    sys.exit(0)
