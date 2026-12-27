# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V143's clock and sound: `python3 film.py <folder>` writes `times.json`, `music.wav`, `effects.wav`, and
`film.json`, which the factory's `assemble.py` puts together with `picture.mp4`.

The music is `band.py`'s recorded instruments: a plucked chase with a clarinet while she hunts, which thins to a
few low notes when she gives up, stops for the blend mode, and opens into celesta and strings on the drawing.
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

import numpy as np
import soundfile

RATE = 48000
END = 29.6
LINES = [
    (0.15, "One photo of a firefly. That's all she wants.", "one photo of a firefly.|*that's all* she wants"),
    (3.1, "It will not sit still.", "it will *not* sit still"),
    (5.9, "Thirty-six tries. Thirty-six scratches.", "thirty-six tries.|thirty-six *scratches*"),
    (10.3, "In PhotoCraft, she stacks them all.", "in *PhotoCraft*,|she stacks them all"),
    (12.6, "Still one scratch. Then: Lighten.", "still one scratch.|then: *Lighten*"),
    (17.2, "It was drawing her.", "it was drawing *her*"),
    (20.1, "It only forgot one thing.", "it only forgot *one thing*"),
    (23.2, "What would your firefly draw? Describe that shape in a chat: cartoon sparks trace it.",
     "what would your firefly draw?|describe that shape in a chat:|*cartoon sparks* trace it"),
]
"""Each line's second, what is said, and what is shown."""


def music(folder: Path) -> None:
    """A chase, a sag, a breath, and the drawing."""
    sys.path.insert(0, str(folder))
    from band import Band

    bpm = 116
    band = Band(bpm=bpm, seed=143)
    lows = ["D2", "A1", "B1", "G1"]
    chords = [["F#4", "A4"], ["E4", "A4"], ["F#4", "B4"], ["D4", "G4"]]
    tune = ["A5", "F#5", "D5", "E5", "C#5", "A4", "D5", "F#5", "B5", "B4", "D5", "G5"]
    bass, pluck, lead, pad, bells = [], [], [], [], []
    for beat in range(int((END - 0.8) * bpm / 60)):
        second, bar = beat * 60 / bpm, (beat // 4) % 4
        if 9.2 <= second < 15.0:
            if beat % 4 == 0:
                bass.append((beat, 1.5, lows[bar], 0.45))
            continue
        if beat % 2 == 0:
            bass.append((beat, 0.7, lows[bar], 0.55))
        else:
            pluck.append((beat, 0.3, chords[bar], 0.32))
        if second < 9.2 and beat % 4 < 3:
            lead.append((beat, 0.7, tune[bar * 3 + beat % 4], 0.4))
        if second >= 15.0 and beat % 2 == 0:
            bells.append((beat, 1.2, tune[bar * 3 + beat % 3], 0.34))
    pad = [(15.0 * bpm / 60, 8, ["D4", "F#4", "A4"], 0.4), (22.0 * bpm / 60, 6, ["B3", "D4", "G4"], 0.3)]
    last = (END - 0.75) * bpm / 60
    bass.append((last, 1.2, "D2", 0.5))
    bells.append((last, 1.2, ["D5", "F#5", "A5"], 0.34))
    band.play("pizzicato", bass, gain=-4)
    band.play("pizzicato", pluck, gain=-7, pan=0.3)
    band.play("clarinet", lead, gain=-8, pan=-0.25)
    band.play("strings", pad, gain=-9)
    band.play("celesta", bells, gain=-7, pan=0.2)
    soundfile.write(folder / "music.wav", band.render(END), RATE, subtype="FLOAT")


def effects(folder: Path) -> None:
    """Crickets of the dusk, shutter clicks, paper for the pile, and a chime for each tooth."""
    noise = np.random.default_rng(143)
    sound = np.zeros(round(END * RATE))

    def place(at: float, part: np.ndarray) -> None:
        start = round(at * RATE)
        sound[start: start + len(part)] += part[: len(sound) - start]

    def air(seconds: float, gain: float, soft: int) -> np.ndarray:
        n = round(seconds * RATE)
        return np.convolve(noise.standard_normal(n), np.ones(soft) / soft, "same") * np.sin(np.linspace(0, np.pi, n)) ** 2 * gain

    def tone(seconds: float, pitch: float, gain: float, decay: float) -> np.ndarray:
        time = np.arange(round(seconds * RATE)) / RATE
        return np.sin(2 * np.pi * pitch * time) * np.exp(-time * decay) * gain

    for i in range(int(END / 0.9)):
        for k in range(3):
            place(i * 0.9 + 0.2 + k * 0.055, tone(0.035, 4300, 0.025, 40))
    for at in (0.87, 3.22, 4.92, 22.05):
        place(at, air(0.06, 0.9, 2))
        place(at + 0.09, air(0.05, 0.6, 2))
    for at in (0.7, 3.05, 4.75):
        place(at, air(0.3, 0.25, 8))
    for i in range(33):
        place(5.8 + 3.4 * ((i + 1) / 33) ** (1 / 1.4), air(0.09, 0.3, 5))
    place(14.6, tone(1.2, 880, 0.2, 4) + tone(1.2, 1320, 0.12, 4))
    for i, pitch in enumerate((1175, 1318, 1480, 1760, 988)):
        place(20.4 + i * 0.34, tone(0.5, pitch, 0.14, 9))
    soundfile.write(folder / "effects.wav", np.repeat(sound[:, None], 2, axis=1), RATE, subtype="FLOAT")


def main(folder: Path) -> None:
    """Write the clock, the sound, and the film's description."""
    (folder / "times.json").write_text(json.dumps({"end": END}))
    music(folder)
    effects(folder)
    (folder / "film.json").write_text(json.dumps({
        "picture": "picture.mp4", "music": "music.wav", "effects": "effects.wav", "voice": "af_heart", "speed": 1.08,
        "music_under": 12, "cover_at": 0.4, "caption": {"font": "Archivo Black", "size": 52, "y": 270},
        "lines": [{"at": at, "say": say, "show": show, **({"size": 44, "until": END} if at > 23 else {})}
                  for at, say, show in LINES],
    }, indent=1))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
