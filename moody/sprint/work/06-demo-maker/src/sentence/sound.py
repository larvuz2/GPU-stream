# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Draft sound of V72: the voice lines, a pencil while walls are drawn, a chime as each room lands, and a plain bed.

    /opt/moody-tools/bin/python sound.py <folder holding read_aloud.py> <out folder>

Writes `mix.wav` and `words.json`, each line with its words' times, which `stage.html` draws to.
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
LINES = [
    "A flat, ten by eight meters.",
    "Two bedrooms.",
    "A bathroom.",
    "And one big room to live and cook in.",
    "Now it's a plan, drawn to scale.",
    "Moody draws it once you agree the sizes.",
    "Open moody dot tools.",
]
GAPS = [0.05, 0.55, 0.9, 0.85, 1.25, 0.45, 0.6]
TAIL = 0.9
RNG = np.random.default_rng(72)


def place(track: np.ndarray, at: float, sound: np.ndarray) -> None:
    """Adds `sound` to `track` from `at` seconds, cut at the end."""
    i = round(at * RATE)
    n = min(len(sound), len(track) - i)
    track[i : i + n] += sound[:n]


def times(seconds: float) -> np.ndarray:
    """The sample times of a sound this long."""
    return np.arange(round(seconds * RATE)) / RATE


def smooth(x: np.ndarray, n: int) -> np.ndarray:
    """A moving average, which takes the highs off noise."""
    return np.convolve(x, np.ones(n) / n, "same")


def pencil(seconds: float) -> np.ndarray:
    """A lead dragged over paper in short strokes."""
    t = times(seconds)
    grain = smooth(RNG.standard_normal(len(t)), 3) - smooth(RNG.standard_normal(len(t)), 30)
    stroke = 0.35 + 0.65 * np.abs(np.sin(np.pi * t * 6.5))
    edge = np.minimum(1, np.minimum(t / 0.06, (seconds - t) / 0.2))
    return grain * stroke * edge * 0.09


def chime(note: int) -> np.ndarray:
    """A struck note, one for each room."""
    t = times(0.9)
    f = 440 * 2 ** ((note - 69) / 12)
    return (np.sin(2 * np.pi * f * t) + 0.35 * np.sin(2 * np.pi * 2.01 * f * t)) * np.exp(-t * 5.5) * 0.13


def bed(seconds: float) -> np.ndarray:
    """Soft plucked notes over a low root, one every 0.3 s."""
    track = np.zeros(round(seconds * RATE))
    chords = [(57, 60, 64, 69), (53, 57, 60, 65), (48, 55, 60, 64), (55, 59, 62, 67)]
    for i in range(int(seconds / 0.3)):
        chord = chords[(i // 8) % 4]
        t = times(0.6)
        f = 440 * 2 ** ((chord[(0, 2, 1, 3)[i % 4]] - 69) / 12)
        place(track, i * 0.3, (np.sin(2 * np.pi * f * t) + 0.25 * np.sin(4 * np.pi * f * t)) * np.exp(-t * 7) * 0.06)
        if i % 4 == 0:
            low = times(1.2)
            f = 440 * 2 ** ((chord[0] - 12 - 69) / 12)
            place(track, i * 0.3, np.sin(2 * np.pi * f * low) * np.minimum(1, low * 40) * np.exp(-low * 2) * 0.09)
    t = times(seconds)
    return track * np.minimum(1, (seconds - t) / 0.3)


def main() -> None:
    """Writes the mix and the words."""
    out = Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    kokoro = Kokoro(str(read_aloud.timed_model()), str(read_aloud.MODEL / "voices-v1.0.bin"))
    spoken, captions, at = [], [], 0.0
    for gap, line in zip(GAPS, LINES):
        audio, said = read_aloud.speak(kokoro, [line], "af_heart", 1.05, 0.0, "en-us", 1)
        loud = np.nonzero(np.abs(audio) > 0.01)[0]
        cut = loud[0] / read_aloud.RATE
        audio = audio[loud[0] : loud[-1] + 1]
        audio = np.interp(times(len(audio) / read_aloud.RATE), np.arange(len(audio)) / read_aloud.RATE, audio)
        at += gap
        spoken.append((at, audio))
        words = [(w, round(at + max(a - cut, 0), 3), round(at + b - cut, 3)) for w, a, b in said]
        end = at + len(audio) / RATE
        captions.append({"from": round(at, 3), "until": round(end, 3), "words": words})
        print(f"{at:5.2f}-{end:5.2f} {line}")
        at = end
    seconds = round((at + TAIL) * 30) / 30
    voice = np.zeros(round(seconds * RATE))
    for start, audio in spoken:
        place(voice, start, audio)
    fx = np.zeros_like(voice)
    starts = [line["from"] for line in captions]
    for index, (length, note) in enumerate(((1.9, 69), (1.6, 72), (1.2, 76), (1.9, 81))):
        place(fx, starts[index] + (0.0 if index == 0 else 0.25), pencil(length))
        place(fx, starts[index] + (1.6 if index == 0 else 0.3), chime(note))
    place(fx, starts[4], pencil(1.4))
    for i, note in enumerate((69, 76, 81)):
        place(fx, starts[4] + 1.3 + i * 0.07, chime(note))
    speaking = np.clip(smooth((np.abs(voice) > 0.02).astype(float), RATE // 5) * 3, 0, 1)
    mix = voice * 0.9 + (bed(seconds) + fx) * (1 - 0.45 * speaking)
    soundfile.write(out / "mix.wav", mix / max(1.0, np.abs(mix).max() / 0.95), RATE)
    (out / "words.json").write_text(json.dumps({"seconds": seconds, "lines": captions}))


if __name__ == "__main__":
    main()
