# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V152's clock and sound: `python3 film.py <folder>` writes `times.json`, `music.wav`, `effects.wav`, and
`film.json`, which the factory's `assemble.py` puts together with `picture.mp4`.

The music is `band.py`'s recorded instruments: a tuba and a clarinet march for the tall tale, which thins to
pizzicato as each edge opens, stops for the bear, and comes back for his chin.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import soundfile

RATE = 48000
END = 29.8
LINES = [
    (0.15, "Grandpa met a bear, nose to nose.", "grandpa met a bear,|*nose to nose*"),
    (3.05, "So why does his photo stop at his shoes?", "so why does his photo|*stop at his shoes?*"),
    (6.25, "Down: a fruit crate.", "down: a *fruit crate*"),
    (9.25, "Left: a friend with a pole, and lunch.", "left: a friend|with a pole, and *lunch*"),
    (12.2, "Right: that bear is painted.", "right: that bear|is *painted*"),
    (14.75, "Enough!", "*enough!*"),
    (16.6, "In LightCraft, she drags the last edge up.", "in *LightCraft*, she drags|the last edge up"),
    (19.75, "Over the cloth: a real bear.", "over the cloth:|a *real bear*"),
    (22.2, "So he was nose to nose.", "so he *was*|nose to nose"),
    (24.6, "What did that photo miss? Type the missing bit into a chat: a cartoon bear appears.",
     "what did that photo miss?|type the missing bit into a chat:|a *cartoon bear* appears"),
]
"""Each line's second, what is said, and what is shown."""


def music(folder: Path) -> None:
    """A march while the tale is whole, plucked steps as it is opened, and everybody at the end."""
    sys.path.insert(0, str(folder))
    from band import Band

    bpm = 112
    band = Band(bpm=bpm, seed=152)
    lows = ["C2", "G1", "A1", "F2"]
    chords = [["E4", "G4"], ["D4", "G4"], ["E4", "A4"], ["F4", "A4"]]
    tune = ["C5", "E5", "G5", "B4", "D5", "G5", "C5", "E5", "A5", "A4", "C5", "F5"]
    bass, pluck, lead, pad = [], [], [], []
    for beat in range(int((END - 0.6) * bpm / 60)):
        second, bar = beat * 60 / bpm, (beat // 4) % 4
        if 15.0 <= second < 22.0:
            if 16.6 <= second < 19.3 and beat % 2 == 0:
                pluck.append((beat, 0.3, chords[bar], 0.3))
            continue
        if beat % 2 == 0:
            bass.append((beat, 0.7, lows[bar], 0.55))
        else:
            pluck.append((beat, 0.3, chords[bar], 0.32))
        if (second < 5.5 or second >= 22.0) and beat % 4 < 3:
            lead.append((beat, 0.8, tune[bar * 3 + beat % 4], 0.4))
    # strings hold their breath at "Enough!" and open at the bear
    pad = [(14.6 * bpm / 60, 3.8, ["B3", "D4", "F4"], 0.34), (19.6 * bpm / 60, 5, ["C4", "E4", "G4"], 0.4)]
    # a last chord, so the end is not left in silence
    last = (END - 0.75) * bpm / 60
    bass.append((last, 1.2, "C2", 0.5))
    pluck.append((last, 1.0, ["C4", "E4", "G4"], 0.36))
    band.play("tuba", bass, gain=-5)
    band.play("pizzicato", pluck, gain=-7, pan=0.3)
    band.play("clarinet", lead, gain=-8, pan=-0.25)
    band.play("strings", pad, gain=-8)
    soundfile.write(folder / "music.wav", band.render(END), RATE, subtype="FLOAT")


def effects(folder: Path) -> None:
    """A growl for the painted roar and the real bear, a wooden knock and paper slides for the edges, and clicks."""
    sound = np.zeros(round(END * RATE))
    noise = np.random.default_rng(152)

    def place(at: float, part: np.ndarray) -> None:
        start = round(at * RATE)
        sound[start: start + len(part)] += part[: len(sound) - start]

    def growl(seconds: float, pitch: float, gain: float) -> np.ndarray:
        n = round(seconds * RATE)
        time = np.arange(n) / RATE
        phase = 2 * np.pi * np.cumsum(pitch * (1 + 0.08 * np.sin(2 * np.pi * 5 * time))) / RATE
        voice = sum(np.sin(k * phase) / k for k in range(1, 14))
        rough = 0.6 + 0.4 * np.sin(2 * np.pi * 27 * time)
        air = np.convolve(noise.standard_normal(n), np.ones(30) / 30, "same")
        return (voice * 0.5 + air * 2) * rough * np.sin(np.linspace(0, np.pi, n)) ** 0.7 * gain

    def slide(gain: float) -> np.ndarray:
        n = round(0.8 * RATE)
        return np.convolve(noise.standard_normal(n), np.ones(12) / 12, "same") * np.sin(np.linspace(0, np.pi, n)) ** 2 * gain

    def knock(gain: float, pitch: float = 190) -> np.ndarray:
        time = np.arange(round(0.18 * RATE)) / RATE
        return np.sin(2 * np.pi * pitch * time) * np.exp(-time * 32) * gain

    place(0.02, growl(1.2, 92, 0.3))
    for at in (6.0, 9.0, 12.0):
        place(at, slide(0.16))
        place(at + 0.8, knock(0.35))
    place(14.72, knock(0.5, 120))
    for i in range(24):
        place(16.7 + i * 0.1, knock(0.07, 900))
    place(19.4, growl(0.7, 150, 0.14))
    place(22.95, knock(0.4, 140))
    for at in (24.95, 25.5, 26.05, 26.55):
        place(at, knock(0.3, 78))
    place(26.95, knock(0.55, 62))
    place(27.6, growl(0.6, 150, 0.12))
    soundfile.write(folder / "effects.wav", np.repeat(sound[:, None], 2, axis=1), RATE, subtype="FLOAT")


def main(folder: Path) -> None:
    """Write the clock, the sound, and the film's description."""
    (folder / "times.json").write_text(json.dumps({"end": END}))
    music(folder)
    effects(folder)
    (folder / "film.json").write_text(json.dumps({
        "picture": "picture.mp4", "music": "music.wav", "effects": "effects.wav", "voice": "af_heart", "speed": 1.08,
        "music_under": 12, "cover_at": 0.4, "caption": {"font": "Archivo Black", "size": 52, "y": 262},
        "lines": [{"at": at, "say": say, "show": show, **({"size": 44, "until": END} if at > 24 else {})}
                  for at, say, show in LINES],
    }, indent=1))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
