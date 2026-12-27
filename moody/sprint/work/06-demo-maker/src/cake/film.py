# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Writes what V107's picture and sound are made from: `python3 film.py <work folder>`.

`times.json` is the picture's clock, `states.json` the Temp values LightCraft develops (even in mired, so that the
change looks even), `music.wav` a waltz on recorded instruments (`band.py`), `effects.wav` the small sounds, and
`film.json` is `assemble.py`'s description. The folder holds `band.py`.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import soundfile

RATE = 48000
T = {"up": 4.3, "down": 6.1, "who": 7.9, "lamp": 9.6, "eye": 12.4, "develop": 16.0, "slide": 17.0, "window": 20.1, "cta": 22.0,
     "puff": 26.1, "end": 27.8}
FROM, TO, SHOTS = 6500, 3200, 24
LINES = [
    (0.10, "I baked a white cake.", "I baked a|*white* cake", {}),
    (1.90, "My phone says it's orange.", "my phone says|it's *orange*", {}),
    (4.35, "I look up. White.", "I look up.|*white*", {}),
    (6.15, "I look down. Orange.", "I look down.|*orange*", {}),
    (7.95, "So who is wrong?", "so who is|*wrong?*", {}),
    (9.70, "Nobody. The lamp is orange.", "nobody.|the *lamp* is orange", {"y": 565}),
    (12.40, "Your eye allows for the lamp. The picture kept it.", "your eye allows for the lamp.|the picture *kept* it", {"size": 50}),
    (16.20, "Now, one setting: white balance.", "now, one setting:|*white balance*", {}),
    (18.55, "Look at the window.", "look at|the *window*", {}),
    (20.35, "That's LightCraft.", "that's *LightCraft*", {}),
    (22.10, "Got an orange birthday photo? Ask a chat to film why.", "got an orange birthday photo?|ask a chat to *film why*",
     {"size": 48, "until": 27.8}),
    (26.20, "moody dot tools.", "*moody.tools*", {"y": 420, "until": 27.8}),
]
"""Each line's second, what is said, what is shown, and what differs in its caption."""


def music(folder: Path) -> None:
    """A slow waltz: felt piano, an upright bass, and a nylon guitar."""
    sys.path.insert(0, str(folder))
    from band import Band

    band = Band(bpm=104, seed=107)
    bars = [("C2", ["E3", "G3", "C4"]), ("A1", ["E3", "A3", "C4"]), ("F2", ["F3", "A3", "C4"]), ("G1", ["F3", "B3", "D4"])]
    piano, bass, guitar = [], [], []
    for bar in range(17):
        low, chord = bars[bar % 4] if bar < 16 else bars[0]
        beat = bar * 3
        bass.append((beat, 2.5, low, .55))
        piano += [(beat + 1, .9, chord, .34), (beat + 2, .9, chord, .28)]
        if bar % 2:
            guitar += [(beat, 1, chord[2], .4), (beat + 1, 1, chord[1], .3), (beat + 2, 1, chord[2].replace("4", "5"), .35)]
    band.play("felt piano", piano)
    band.play("upright bass", bass, gain=-2)
    band.play("nylon guitar", guitar, gain=-3, pan=.3)
    soundfile.write(folder / "music.wav", band.render(T["end"]), RATE, subtype="FLOAT")


def effects(folder: Path) -> None:
    """A swish as the light is shown, a tick per step of the slider, a chime for the window, and the candle's puff."""
    sound = np.zeros(round(T["end"] * RATE))
    noise = np.random.default_rng(107)

    def place(at: float, part: np.ndarray) -> None:
        start = round(at * RATE)
        sound[start: start + len(part)] += part[: len(sound) - start]

    def air(seconds: float, smooth: int, gain: float) -> np.ndarray:
        n = round(seconds * RATE)
        return np.convolve(noise.standard_normal(n), np.ones(smooth) / smooth, "same") * np.sin(np.linspace(0, np.pi, n)) ** 2 * gain

    def ring(pitch: float, gain: float, decay: float) -> np.ndarray:
        t = np.arange(round(RATE)) / RATE
        return np.sin(2 * np.pi * pitch * t) * np.exp(-t * decay) * np.minimum(t * 500, 1) * gain

    place(T["lamp"] + 0.5, air(1.1, 30, 0.22))
    for step in range(12):
        place(T["slide"] + step * 0.2, ring(900 + 45 * step, 0.035, 45))
    place(T["window"], air(0.55, 20, 0.2))
    place(T["slide"] + 2.45, ring(1318.5, 0.07, 4))
    place(T["puff"], air(0.45, 8, 0.2))
    soundfile.write(folder / "effects.wav", np.repeat(sound[:, None], 2, axis=1), RATE, subtype="FLOAT")


def main(folder: Path) -> None:
    """Write the clock, the Temp values, the sound, and the film's description."""
    low, high = 1e6 / FROM, 1e6 / TO
    (folder / "states.json").write_text(json.dumps([{"wb.temp": round(1e6 / (low + (high - low) * i / (SHOTS - 1)) / 50) * 50}
                                                    for i in range(SHOTS)]))
    (folder / "times.json").write_text(json.dumps({"T": T, "shots": SHOTS}))
    music(folder)
    effects(folder)
    (folder / "film.json").write_text(json.dumps({
        "picture": "picture.mp4", "music": "music.wav", "effects": "effects.wav", "voice": "af_heart", "speed": 1.05,
        "music_under": 12, "cover_at": 0.7, "caption": {"font": "Archivo Black", "size": 58, "y": 262},
        "lines": [{"at": at, "say": say, "show": show, **extra} for at, say, show, extra in LINES],
    }, indent=1))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
