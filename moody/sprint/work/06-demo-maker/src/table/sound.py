# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Draft sound of V57: the voice lines at their times, synthesized effects on the picture's beats, and a plain bed.

    /opt/moody-tools/bin/python sound.py <folder holding read_aloud.py> <out folder>

Writes `mix.wav` and `words.json`, each caption line with its words' times for `post.py`. Loudness is set
when `post.py` encodes.
"""

import json
import sys
from pathlib import Path

import numpy as np
import soundfile

sys.path.insert(0, sys.argv[1])
import read_aloud  # noqa: E402
from kokoro_onnx import Kokoro  # noqa: E402

RATE, SECONDS = 48_000, 17.0
LINES = [
    (0.1, "One sheet of plywood."),
    (1.9, "Say what you want. Moody draws it."),
    (4.4, "Cut on the lines."),
    (6.0, "No screws."),
    (7.75, "Each slot is as wide as the wood is thick."),
    (10.55, "The top drops on."),
    (12.6, "One sheet. One table."),
    (14.6, "Open moody dot tools."),
]
KNOCKS = [(6.8, 1.0), (7.7, 0.7), (9.95, 1.0), (11.55, 1.3), (12.75, 0.45)]
RNG = np.random.default_rng(57)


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


def knock() -> np.ndarray:
    """Wood meeting wood."""
    t = times(0.25)
    body = np.sin(2 * np.pi * 190 * t) + 0.6 * np.sin(2 * np.pi * 470 * t) * np.exp(-t * 25)
    return (body + smooth(RNG.standard_normal(len(t)), 6) * np.exp(-t * 90) * 2) * np.exp(-t * 28) * 0.28


def router(seconds: float) -> np.ndarray:
    """A cutter's whine with the grit of the cut."""
    t = times(seconds)
    phase = 2 * np.pi * np.cumsum(330 + 14 * np.sin(2 * np.pi * 7 * t)) / RATE
    whine = sum(np.sin(k * phase) / k for k in range(1, 7))
    grit = smooth(RNG.standard_normal(len(t)), 4) - smooth(RNG.standard_normal(len(t)), 40)
    edge = np.minimum(1, np.minimum(t / 0.12, (seconds - t) / 0.25))
    return (0.028 * whine + 0.075 * grit) * edge


def bed() -> np.ndarray:
    """Soft plucked notes over a low root, one every 0.3 s."""
    track = np.zeros(round(SECONDS * RATE))
    chords = [(57, 60, 64, 69), (53, 57, 60, 65), (48, 55, 60, 64), (55, 59, 62, 67)]
    for i in range(int(SECONDS / 0.3)):
        chord = chords[(i // 8) % 4]
        t = times(0.6)
        f = 440 * 2 ** ((chord[(0, 2, 1, 3)[i % 4]] - 69) / 12)
        place(track, i * 0.3, (np.sin(2 * np.pi * f * t) + 0.25 * np.sin(4 * np.pi * f * t)) * np.exp(-t * 7) * 0.06)
        if i % 4 == 0:
            low = times(1.2)
            f = 440 * 2 ** ((chord[0] - 12 - 69) / 12)
            place(track, i * 0.3, np.sin(2 * np.pi * f * low) * np.minimum(1, low * 40) * np.exp(-low * 2) * 0.09)
    t = times(SECONDS)
    return track * np.minimum(1, (SECONDS - t) / 0.3)


def main() -> None:
    """Writes the mix and the words."""
    out = Path(sys.argv[2])
    out.mkdir(parents=True, exist_ok=True)
    kokoro = Kokoro(str(read_aloud.timed_model()), str(read_aloud.MODEL / "voices-v1.0.bin"))
    voice = np.zeros(round(SECONDS * RATE))
    captions = []
    for at, line in LINES:
        audio, said = read_aloud.speak(kokoro, [line], "af_heart", 1.05, 0.0, "en-us", 1)
        loud = np.nonzero(np.abs(audio) > 0.01)[0]
        cut = loud[0] / read_aloud.RATE
        audio = audio[loud[0] : loud[-1] + 1]
        audio = np.interp(times(len(audio) / read_aloud.RATE), np.arange(len(audio)) / read_aloud.RATE, audio)
        place(voice, at, audio)
        words = [(w, at + max(a - cut, 0), at + b - cut) for w, a, b in said]
        end = at + len(audio) / RATE
        captions.append({"from": at, "until": end, "words": words})
        print(f"{at:5.2f}-{end:5.2f} {line}")
    under = bed()
    fx = np.zeros_like(voice)
    place(fx, 0.55, router(4.95))
    for at, loud in KNOCKS:
        place(fx, at - 0.01, knock() * loud)
    for at, length in ((5.75, 0.8), (6.45, 1.0), (10.25, 0.7)):
        t = times(length)
        place(fx, at, smooth(RNG.standard_normal(len(t)), 24) * np.sin(np.pi * t / length) ** 2 * 0.3)
    speaking = np.clip(smooth((np.abs(voice) > 0.02).astype(float), RATE // 5) * 3, 0, 1)
    mix = voice * 0.9 + (under + fx) * (1 - 0.45 * speaking)
    soundfile.write(out / "mix.wav", mix / max(1.0, np.abs(mix).max() / 0.95), RATE)
    (out / "words.json").write_text(json.dumps(captions))


if __name__ == "__main__":
    main()
