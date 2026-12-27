# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Writes what V111's picture and sound are made from: `python3 film.py <work folder>`.

`times.json` is the picture's clock, `music.wav` a sneaking tune on recorded instruments (`band.py`), `effects.wav`
the small sounds, and `film.json` is `assemble.py`'s description. The folder holds `band.py`.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import soundfile

RATE = 48000
T = {"yank": 4.1, "hop": 6.7, "away": 9.9, "window": 12.5, "back": 15.9, "walk": 20.6, "end": 26.2}
CTA = "Seen something that isn't there? Message a chat, make it a cartoon."
LINES = [
    (0.10, "This magpie found a very shiny square.", "this magpie found|a very *shiny* square", {}),
    (2.75, "Got it by the corner!", "got it by the|*corner!*", {}),
    (5.15, "There is no square.", "there is|*no square*", {}),
    (6.90, "Just four discs, each missing a quarter.", "just four discs,|each missing a *quarter*", {}),
    (9.90, "Turn the bites away, and it's gone.", "turn the bites away,|and it's *gone*", {}),
    (12.60, "VectorCraft's outlines: no square in there.", "VectorCraft's outlines:|*no square* in there", {"size": 50}),
    (15.60, "Your sight takes four bites for one square on top, and draws its edges for you.",
     "your sight takes four bites|for one square on top,|and *draws its edges* for you", {"size": 46}),
    (20.85, CTA, "seen something that isn't there?|message a chat, make it a *cartoon*", {"size": 44, "until": T["end"]}),
    (24.45, "moody dot tools.", "*moody.tools*", {"y": 1470, "until": T["end"]}),
]
"""Each line's second, what is said, what is shown, and what differs in its caption."""


def music(folder: Path) -> None:
    """A sneaking tune in D minor: plucked strings and a bassoon, with a clarinet once the square is back."""
    sys.path.insert(0, str(folder))
    from band import Band

    band = Band(bpm=112, seed=111)
    walk = ["D2", "F2", "G2", "G#2", "A2", "G2", "F2", "E2"]
    bass, pluck, reed = [], [], []
    for beat in range(48):
        if T["away"] + 0.6 < beat * 60 / 112 < T["window"]:
            continue
        bass.append((beat, .6, walk[beat % 8], .55))
        if beat % 2:
            pluck.append((beat + .5, .3, ["D4", "F4", "A4"], .35))
    start = T["back"] * 112 / 60
    for i, note in enumerate(["D5", "F5", "A5", "G5", "F5", "E5", "F5", "D5", "A4", "D5", "F5", "A5", "D6"]):
        reed.append((start + i * 1.5, 1.2, note, .4))
    band.play("pizzicato", bass, gain=2)
    band.play("pizzicato", pluck, gain=-4, pan=.3)
    band.play("clarinet", [n for n in reed if n[0] < 45], gain=-5, pan=-.2)
    soundfile.write(folder / "music.wav", band.render(T["end"]), RATE, subtype="FLOAT")


def effects(folder: Path) -> None:
    """Wingbeats, the snap of the empty beak, a click for each turning disc, and the magpie's steps."""
    sound = np.zeros(round(T["end"] * RATE))
    noise = np.random.default_rng(111)

    def place(at: float, part: np.ndarray) -> None:
        start = round(at * RATE)
        sound[start: start + len(part)] += part[: len(sound) - start]

    def air(seconds: float, smooth: int, gain: float) -> np.ndarray:
        n = round(seconds * RATE)
        return np.convolve(noise.standard_normal(n), np.ones(smooth) / smooth, "same") * np.sin(np.linspace(0, np.pi, n)) ** 2 * gain

    def ring(pitch: float, gain: float, decay: float) -> np.ndarray:
        t = np.arange(round(RATE / 2)) / RATE
        return np.sin(2 * np.pi * pitch * t) * np.exp(-t * decay) * np.minimum(t * 500, 1) * gain

    for beat in np.arange(0.05, T["yank"], 0.24):
        place(float(beat), air(0.13, 60, 0.35))
    place(T["yank"], air(0.6, 12, 0.3))
    place(T["yank"] + 0.75, ring(150, 0.25, 14))
    for disc in range(4):
        place(T["away"] + disc * 0.3 + 0.35, ring(700 - 90 * disc, 0.14, 40))
        place(T["back"] + disc * 0.3 + 0.35, ring(520 + 130 * disc, 0.12, 14))
    place(T["window"], air(0.5, 20, 0.2))
    for step in range(9):
        place(T["walk"] + 0.4 + step * 0.42, ring(1100 + 90 * (step % 2), 0.05, 50))
    soundfile.write(folder / "effects.wav", np.repeat(sound[:, None], 2, axis=1), RATE, subtype="FLOAT")


def main(folder: Path) -> None:
    """Write the clock, the sound, and the film's description."""
    (folder / "times.json").write_text(json.dumps({"T": T}))
    music(folder)
    effects(folder)
    (folder / "film.json").write_text(json.dumps({
        "picture": "picture.mp4", "music": "music.wav", "effects": "effects.wav", "voice": "af_heart", "speed": 1.08,
        "music_under": 12, "cover_at": 0.7, "caption": {"font": "Archivo Black", "size": 58, "y": 262},
        "lines": [{"at": at, "say": say, "show": show, **extra} for at, say, show, extra in LINES],
    }, indent=1))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
