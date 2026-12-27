# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V131's clock, sound, and the photo LightCraft develops: `python3 film.py <folder>` writes `times.json`,
`states.json`, `music.wav`, `effects.wav`, and `film.json`; `python3 film.py <folder> dim` turns `bright.raw`, the
room as `stage.html` draws it, into `photo.png`, the same picture `STOPS` stops underexposed in 16 bits.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import soundfile

RATE = 48000
STOPS, WINDOW_STOPS = 8.7, 5.2
"""How far under the room is, and how far the window's night sky, which is a light of its own."""
T = {"lift": 2.3, "phone": 4.9, "drag": 5.6, "drag2": 10.4, "shadow": 10.8, "cake": 12.1, "down": 14.0, "again": 15.4, "window": 17.1,
     "safe": 18.8, "look": 21.5, "rustle": 22.1, "lamp": 23.3, "end": 29.6}
LINES = [
    (0.15, "Home at last. The room is dark.", "home at last.|the room is *dark*", {}),
    (2.50, "She takes a photo. Nobody came.", "she takes a photo.|*nobody came*", {}),
    (5.20, "Then she pulls one slider.", "then she pulls|*one slider*", {}),
    (8.40, "Eyes. Paper hats.", "eyes.|*paper hats*", {}),
    (10.80, "The shadows too,", "the *shadows* too,", {}),
    (12.20, "and that cake is going over.", "and that *cake*|is going over", {}),
    (14.00, "Down, nobody.", "down, *nobody*", {}),
    (15.45, "Up, everybody.", "up, *everybody*", {}),
    (17.15, "That's LightCraft.", "that's *LightCraft*", {}),
    (18.90, "A photo too dark to see is often not empty.", "a photo too dark to see|is often *not empty*", {}),
    (21.85, "Something rustles.", "something *rustles*", {}),
    (23.60, "Got a photo that came out black? Describe who was there for a cartoon.",
     "got a photo that came out black?|describe who was there|for a *cartoon*", {"size": 46, "until": 28.1}),
    (28.15, "moody dot tools.", "*moody.tools*", {"size": 76, "until": 29.6}),
]
"""Each line's second, what is said, what is shown, and what differs in its caption."""


def dim(folder: Path) -> None:
    """The room underexposed in linear light, written as a 16-bit PNG so that the deep shades survive."""
    import cv2

    rgb = np.fromfile(folder / "bright.raw", np.uint8).reshape(1350, 1080, 4)[..., :3] / 255
    linear = np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)
    stops = np.full(rgb.shape[:2], STOPS)
    stops[420 - 330: 600 - 330, 80:330] = WINDOW_STOPS
    linear = linear * 2.0 ** -stops[..., None]
    out = np.where(linear <= 0.0031308, linear * 12.92, 1.055 * linear ** (1 / 2.4) - 0.055)
    out += np.random.default_rng(131).normal(0, 0.0006, out.shape[:2])[..., None]
    cv2.imwrite(str(folder / "photo.png"), (np.clip(out, 0, 1) * 65535).round().astype(np.uint16)[..., ::-1])


def music(folder: Path) -> None:
    """Sparse celesta while the room is empty, pizzicato as the friends come, everybody when the lamps do."""
    sys.path.insert(0, str(folder))
    from band import Band

    bpm = 104
    band = Band(bpm=bpm, seed=131)
    beats = lambda second: second * bpm / 60
    chords = [("C2", ["E4", "G4"]), ("A1", ["E4", "A4"]), ("F2", ["F4", "A4"]), ("G1", ["D4", "G4"])]
    tune = ["G5", "E5", "C5", "A5", "E5", "C5", "A5", "F5", "C5", "B5", "G5", "D5"]
    soft, pluck, bass, lead, pad = [], [], [], [], []
    for bar in range(int(beats(T["end"] - 1.2) / 3) + 1):
        at, (low, chord) = bar * 3, chords[bar % 4]
        second = at * 60 / bpm
        if second < T["drag"] + 2:
            soft += [(at, 2.0, tune[(bar % 4) * 3], 0.3), (at + 2, 1.0, tune[(bar % 4) * 3 + 2], 0.22)]
            continue
        bass.append((at, 0.6, low, 0.55))
        pluck += [(at + 1, 0.3, chord, 0.36), (at + 2, 0.3, chord, 0.3)]
        if second >= T["shadow"]:
            soft += [(at + i, 0.9, tune[(bar % 4) * 3 + i], 0.32) for i in range(3)]
        if second >= T["lamp"] - 1:
            lead += [(at + i, 0.8, tune[(bar % 4) * 3 + i], 0.4) for i in range(3)]
            pad.append((at, 3, chord, 0.34))
    band.play("celesta", soft, gain=-6)
    band.play("pizzicato", pluck, gain=-6, pan=0.3)
    band.play("pizzicato", bass, gain=-3)
    band.play("clarinet", lead, gain=-8, pan=-0.25)
    band.play("strings", pad, gain=-11)
    soundfile.write(folder / "music.wav", band.render(T["end"]), RATE, subtype="FLOAT")


def effects(folder: Path) -> None:
    """The door, the shutter, a tick as the slider goes, a rustle of paper, the switch, and hands clapping."""
    sound = np.zeros(round(T["end"] * RATE))
    noise = np.random.default_rng(131)

    def place(at: float, part: np.ndarray) -> None:
        start = round(at * RATE)
        sound[start: start + len(part)] += part[: len(sound) - start]

    def air(seconds: float, width: int, gain: float) -> np.ndarray:
        n = round(seconds * RATE)
        return np.convolve(noise.standard_normal(n), np.ones(width) / width, "same") * np.sin(np.linspace(0, np.pi, n)) ** 2 * gain

    def click(gain: float, decay: float) -> np.ndarray:
        n = round(0.08 * RATE)
        return noise.standard_normal(n) * np.exp(-np.arange(n) / RATE * decay) * gain

    place(0.05, air(1.3, 60, 0.3))
    place(4.3, click(0.25, 220))
    place(4.42, click(0.15, 220))
    for start, seconds, count in ((T["drag"], 4.8, 20), (T["shadow"], 1.3, 8), (T["down"], 0.8, 8), (T["again"], 1.0, 8)):
        for i in range(count):
            place(start + seconds * i / count, click(0.035, 500))
    for i in range(9):
        place(T["rustle"] + i * 0.09, air(0.12, 3, 0.09))
    place(T["lamp"] - 0.03, click(0.45, 120))
    for _ in range(70):
        place(T["lamp"] + 0.15 + noise.random() * 1.3, click(0.09 * noise.random() + 0.03, 90))
    soundfile.write(folder / "effects.wav", np.repeat(sound[:, None], 2, axis=1), RATE, subtype="FLOAT")


def main(folder: Path) -> None:
    """Write the clock, the develop states, the sound, and the film's description."""
    states = [{"light.exposure": i / 4, "light.shadows": 0} for i in range(21)]
    states += [{"light.exposure": 5, "light.shadows": round(i * 12.5)} for i in range(1, 9)]
    (folder / "states.json").write_text(json.dumps(states))
    (folder / "times.json").write_text(json.dumps({"T": T, "shots": len(states)}))
    music(folder)
    effects(folder)
    (folder / "film.json").write_text(json.dumps({
        "picture": "picture.mp4", "music": "music.wav", "effects": "effects.wav", "voice": "af_heart", "speed": 1.05,
        "music_under": 12, "cover_at": 0.9, "caption": {"font": "Archivo Black", "size": 56, "y": 262},
        "lines": [{"at": at, "say": say, "show": show, **extra} for at, say, show, extra in LINES],
    }, indent=1))


if __name__ == "__main__":
    dim(Path(sys.argv[1])) if sys.argv[2:] == ["dim"] else main(Path(sys.argv[1]))
