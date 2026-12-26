# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Draft sound of V80: the voice, a swish as the hour runs back, a note for each lit window and for the first
lantern, and a plain chord bed.

    /opt/moody-tools/bin/python sound.py <folder holding read_aloud.py> <out folder>

Writes `mix.wav` and `words.js`, the latter each caption with its words' times, which the page follows.
"""

import json
import sys
from pathlib import Path

import numpy as np
import soundfile

sys.path.insert(0, sys.argv[1])
import read_aloud  # noqa: E402
from kokoro_onnx import Kokoro  # noqa: E402

RATE = 48_000
SECONDS = 16.5
LINES = [
    (0.10, "This film is a web page."),
    (2.55, "One number in it is the hour."),
    (4.95, "Watch it run from noon to night."),
    (8.15, "Windows first. Then the lanterns."),
    (11.55, "In Moody, switch on HyperFrames."),
    (14.25, "Open moody dot tools."),
]
RNG = np.random.default_rng(80)


def place(track: np.ndarray, at: float, sound: np.ndarray) -> None:
    """Adds `sound` to `track` from `at` seconds, cut at the end."""
    i = round(at * RATE)
    n = min(len(sound), len(track) - i)
    track[i : i + n] += sound[:n]


def times(seconds: float) -> np.ndarray:
    """The sample times of a sound this long."""
    return np.arange(round(seconds * RATE)) / RATE


def bell(pitch: float, gain: float) -> np.ndarray:
    """A small struck bell."""
    t = times(1.4)
    tone = np.sin(2 * np.pi * pitch * t) + 0.35 * np.sin(2 * np.pi * pitch * 2.76 * t) * np.exp(-t * 6)
    return tone * np.exp(-t * 4) * np.minimum(t * 400, 1) * gain


def swish(seconds: float) -> np.ndarray:
    """Air rushing backward: noise whose highs open toward the middle."""
    t = times(seconds)
    noise = RNG.standard_normal(len(t))
    soft = np.convolve(noise, np.ones(40) / 40, "same")
    swell = np.sin(np.pi * t / seconds) ** 2
    return (soft + noise * 0.08 * swell) * swell * 0.5


def pad(notes: list[float], seconds: float) -> np.ndarray:
    """A slow chord that fades in and out."""
    t = times(seconds)
    tone = sum(np.sin(2 * np.pi * f * t) + 0.3 * np.sin(4 * np.pi * f * t + 1) for f in notes)
    return tone * np.minimum(np.minimum(t / 0.3, (seconds - t) / 0.8), 1).clip(0) * 0.022


def main(out: Path) -> None:
    """Speaks the lines, lays the effects and the bed under them, and writes both files."""
    voice = np.zeros(round(SECONDS * RATE))
    model = Kokoro(str(read_aloud.timed_model()), str(read_aloud.MODEL / "voices-v1.0.bin"))
    captions = []
    for start, line in LINES:
        script = out / "line.txt"
        script.write_text(line)
        sys.argv = ["read_aloud", str(script), "--out", str(out / "voice"), "--voice", "af_heart", "--speed", "1.02"]
        read_aloud.main()
        audio, rate = soundfile.read(out / "voice.wav")
        audio = np.interp(times(len(audio) / rate), np.arange(len(audio)) / rate, audio)
        place(voice, start, audio)
        words = json.loads((out / "voice.words.json").read_text())
        captions.append({"start": start, "end": round(start + len(audio) / RATE, 3), "words": words})
        print(start, round(start + len(audio) / RATE, 2), line)
    bed = np.zeros_like(voice)
    for start, seconds, notes in [
        (0.0, 3.0, [146.8, 220.0, 293.7, 370.0]),
        (2.6, 3.6, [196.0, 246.9, 293.7]),
        (5.8, 3.0, [164.8, 246.9, 329.6]),
        (8.4, 2.0, [130.8, 196.0, 261.6]),
        (10.1, 4.6, [146.8, 220.0, 293.7, 440.0]),
        (14.3, 2.2, [146.8, 220.0, 370.0]),
    ]:
        place(bed, start, pad(notes, seconds))
    place(bed, 2.35, swish(1.4))
    for i, pitch in enumerate([587, 659, 740, 880, 988, 1175]):
        place(bed, 8.2 + i * 0.22, bell(pitch, 0.05))
    place(bed, 9.95, bell(587, 0.16))
    place(bed, 10.05, bell(880, 0.12))
    for i in range(18):
        place(bed, 10.5 + i * 0.21 + RNG.uniform(0, 0.08), bell(RNG.choice([587.0, 740, 880, 1175, 1480]), 0.03))
    for i in range(9):
        place(bed, 0.05 + i * 0.27, bell(RNG.choice([587.0, 740, 880, 1175]), 0.04))
    ducked = np.convolve(np.abs(voice), np.ones(4800) / 4800, "same")
    mix = voice + bed * (1 - 0.45 * np.minimum(ducked * 20, 1))
    mix *= 0.8 / np.abs(mix).max()
    soundfile.write(out / "mix.wav", mix, RATE)
    (out / "words.js").write_text("window.CAPTIONS = " + json.dumps(captions) + ";\n")


main(Path(sys.argv[2]))
