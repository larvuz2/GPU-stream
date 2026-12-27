# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Writes what V104's picture and sound are made from: `python3 film.py <work folder>`.

`times.json` is the picture's clock, `music.wav` a slow waltz on recorded instruments (`band.py`), `effects.wav`
the footsteps and the clicks of the marks, and `film.json` is `assemble.py`'s description. The folder holds `band.py`.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import soundfile

RATE = 48000
T = {"letgo": 2.7, "swap": 4.6, "swapped": 9.4, "aside": 10.4, "top": 14.6, "far": 14.0, "meet": 16.7, "same": 18.3,
     "back": 20.6, "home": 22.8, "shake": 23.4, "end": 29.8}
CTA = "Got a very tall friend? Message a chat: a cartoon where they're tiny."
LINES = [
    (0.10, "Which one of them is the giant?", "which one of them|is the *giant?*", {}),
    (3.00, "Say it's her. Now watch them swap.", "say it's her.|now watch them *swap*", {}),
    (7.20, "And suddenly he fills the room.", "and suddenly|*he* fills the room", {}),
    (10.40, "Now take three steps to the side.", "now take *three steps*|to the side", {}),
    (13.60, "The room is crooked. That corner is twice as far away.",
     "the room is *crooked*.|that corner is *twice*|as far away", {}),
    (17.60, "And these two are exactly the same height.", "and these two are|exactly the *same height*", {}),
    (20.60, "From one spot, it looks like a straight room, so your eye believes it.",
     "from one spot it looks like|a straight room,|so your eye *believes it*", {"size": 48}),
    (24.20, CTA, "got a very tall friend?|message a chat: a *cartoon*|where they're tiny", {"size": 44, "until": T["end"]}),
    (28.15, "moody dot tools.", "*moody.tools*", {"y": 1480, "until": T["end"]}),
]
"""Each line's second, what is said, what is shown, and what differs in its caption."""


def music(folder: Path) -> None:
    """A waltz in F: a pizzicato bass on the one, plucked chords on two and three, and a clarinet over it.

    It holds its breath while the viewer steps aside, and a low line alone carries the walk.
    """
    sys.path.insert(0, str(folder))
    from band import Band

    bpm = 132
    band = Band(bpm=bpm, seed=104)
    chords = [("F2", ["A3", "C4", "F4"]), ("D2", ["A3", "D4", "F4"]), ("A#1", ["A#3", "D4", "F4"]), ("C2", ["A#3", "C4", "E4"])]
    bass, pluck, low = [], [], []
    for bar in range(int(T["end"] * bpm / 60 / 3) + 1):
        root, chord = chords[bar % 4]
        at = bar * 3
        if T["aside"] - .3 < at * 60 / bpm < T["far"] + 2.4:
            low.append((at, 2.8, root, .5))
            continue
        bass.append((at, .8, root, .6))
        pluck += [(at + 1, .4, chord, .32), (at + 2, .4, chord, .26)]
    tune = ["C5", "A4", "F5", "E5", "D5", "F5", "D5", "A#4", "F5", "E5", "G5", "C5"]
    reed = []
    for start in (T["swap"], T["back"]):
        first = round(start * bpm / 60 / 3) * 3
        reed += [(first + i * 1.5, 1.3, note, .42) for i, note in enumerate(tune)]
    band.play("pizzicato", bass, gain=2)
    band.play("pizzicato", pluck, gain=-5, pan=.3)
    band.play("cello", low, gain=-6, pan=-.1)
    band.play("clarinet", [n for n in reed if n[0] * 60 / bpm < T["end"] - 1.6], gain=-5, pan=-.2)
    soundfile.write(folder / "music.wav", band.render(T["end"]), RATE, subtype="FLOAT")


def effects(folder: Path) -> None:
    """Soft footsteps while they cross and while the viewer walks, and a small bell for each mark."""
    sound = np.zeros(round(T["end"] * RATE))
    noise = np.random.default_rng(104)

    def place(at: float, part: np.ndarray) -> None:
        start = round(at * RATE)
        sound[start: start + len(part)] += part[: len(sound) - start]

    def step(gain: float) -> np.ndarray:
        n = round(.09 * RATE)
        return np.convolve(noise.standard_normal(n), np.ones(90) / 90, "same") * np.exp(-np.linspace(0, 6, n)) * gain

    def ring(pitch: float, gain: float) -> np.ndarray:
        t = np.arange(RATE) / RATE
        return (np.sin(2 * np.pi * pitch * t) + .3 * np.sin(2 * np.pi * pitch * 2.76 * t)) * np.exp(-t * 6) * np.minimum(t * 400, 1) * gain

    for at in np.arange(T["swap"] + .1, T["swapped"], .34):
        place(float(at), step(1.4))
    for at in (T["aside"] + .1, T["aside"] + .75, T["aside"] + 1.4):
        place(at, step(3.0))
    for at, pitch in ((T["far"], 660), (T["far"] + .9, 880), (T["same"], 1046), (T["same"] + .35, 1046), (T["home"], 784)):
        place(at, ring(pitch, .09))
    soundfile.write(folder / "effects.wav", np.repeat(sound[:, None], 2, axis=1), RATE, subtype="FLOAT")


def main(folder: Path) -> None:
    """Write the clock, the sound, and the film's description."""
    (folder / "times.json").write_text(json.dumps({"T": T}))
    music(folder)
    effects(folder)
    (folder / "film.json").write_text(json.dumps({
        "picture": "picture.mp4", "music": "music.wav", "effects": "effects.wav", "voice": "af_heart", "speed": 1.08,
        "music_under": 12, "cover_at": 0.7, "caption": {"font": "Archivo Black", "size": 56, "y": 262},
        "lines": [{"at": at, "say": say, "show": show, **extra} for at, say, show, extra in LINES],
    }, indent=1))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
