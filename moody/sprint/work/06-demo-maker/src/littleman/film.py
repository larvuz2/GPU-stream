# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V155's clock and sound: `python3 film.py <folder>` writes `times.json`, `music.wav`, `effects.wav`, and `film.json`.

The music and the knocks are a General MIDI soundfont's recorded instruments played by fluidsynth: a pizzicato
walk and a clarinet while he is alone, a livelier one once there are two, and a woodblock for every copy, tap,
and collision, at the second the picture does it. The pencil is filtered noise.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import mido
import numpy as np
import soundfile
from scipy.signal import butter, sosfilt

RATE = 48000
FONT = "/usr/share/sounds/sf2/FluidR3_GM.sf2"
END = 30.0
PIZZICATO, CLARINET, CELESTA = 45, 71, 8
LINES = [
    (0.5, "He stands in a plan to show how big things are.", "he shows *how big*|things are", {}),
    (4.4, "In every plan, always alone.", "in every plan,|*always alone*", {}),
    (10.3, "Six of him. Six backs.", "six of him. *six backs*", {}),
    (14.5, "Unless one turns around.", "unless one *turns around*", {}),
    (23.7, "Describe your dream house in a chat; a cartoon tenant tips his hat and moves in.",
     "describe your dream house|in a chat; a cartoon tenant|tips his hat and *moves in*", {"size": 46}),
]
"""Each line's second, what is said, what is shown, and what differs in its caption."""
KNOCKS = [(8.95 + i * 0.17, 76, 80 + i * 6) for i in range(6)] + [(8.62, 37, 70), (14.42, 37, 70), (10.68, 77, 90), (11.18, 77, 90), (11.68, 77, 90), (12.08, 77, 90),
                                                                 (12.48, 77, 90), (15.6, 77, 80), (17.55, 76, 127), (17.55, 56, 100),
                                                                 (19.3, 76, 90), (19.65, 76, 100)]
"""Each knock's second, percussion key, and force."""


def play(folder: Path, name: str, parts: list[tuple[int, int, list[tuple[float, int, float, int]]]]) -> np.ndarray:
    """Play `parts`, each a channel, its program, and its notes (second, key, length, force), to stereo sound."""
    midi = mido.MidiFile(ticks_per_beat=480)
    for channel, program, notes in parts:
        events = [(round(at * 960), 1, key, force) for at, key, _, force in notes]
        events += [(round((at + length) * 960), 0, key, 0) for at, key, length, _ in notes]
        track = mido.MidiTrack([mido.Message("program_change", channel=channel, program=program)])
        last = 0
        for tick, on, key, force in sorted(events):
            track.append(mido.Message("note_on" if on else "note_off", channel=channel, note=key, velocity=force, time=tick - last))
            last = tick
        midi.tracks.append(track)
    midi.save(folder / f"{name}.mid")
    subprocess.run(["fluidsynth", "-ni", "-g", "0.6", "-F", str(folder / f"{name}-raw.wav"), "-r", str(RATE), FONT,
                    str(folder / f"{name}.mid")], check=True, capture_output=True)
    out = np.zeros((round(END * RATE), 2))
    sound = soundfile.read(folder / f"{name}-raw.wav")[0][: len(out)]
    out[: len(sound)] = sound
    return out


def music(folder: Path) -> np.ndarray:
    """A walk in D minor while he is alone, which stops for his sigh and turns to F major once a man faces him."""
    walk, reed, bells = [], [], []
    for index in range(16):
        walk.append((0.05 + index * 0.45, [50, 57, 53, 57][index % 4], 0.3, 78))
    reed += [(1.6, 69, 0.8, 52), (2.5, 74, 1.0, 56), (4.3, 72, 0.6, 50), (5.3, 70, 0.6, 50), (6.2, 69, 0.8, 50), (7.5, 65, 0.5, 58), (8.0, 62, 0.7, 54)]
    for index in range(12):
        walk.append((9.0 + index * 0.4, [50, 57, 55, 57][index % 4], 0.25, 74))
    reed += [(13.4, 69, 0.5, 48), (13.9, 65, 0.7, 48)]
    for index in range(26):
        walk.append((15.5 + index * 0.3, [53, 60, 57, 60, 58, 62, 60, 64][index % 8], 0.22, 80))
    tune = [72, 77, 81, 77, 79, 76, 72, 74, 76, 77, 81, 84, 81, 79, 77]
    reed += [(16.1 + i * 0.45, key, 0.4, 60) for i, key in enumerate(tune)]
    bells += [(22.4 + i * 0.36, key, 0.5, 55) for i, key in enumerate([77, 81, 84, 81, 86, 84, 77, 81, 84, 89, 86, 84, 81, 82, 84, 86, 84, 81, 77])]
    walk += [(23.0 + i * 0.72, [53, 60, 58, 60][i % 4], 0.5, 60) for i in range(9)]
    reed += [(29.0, 77, 0.9, 50)]
    return play(folder, "music", [(0, PIZZICATO, walk), (1, CLARINET, reed), (2, CELESTA, bells)])


def main(folder: Path) -> None:
    """Write the clock, the sound, and the film's description."""
    knocks = play(folder, "knocks", [(9, 0, [(at, key, 0.2, force) for at, key, force in KNOCKS])])
    band = sosfilt(butter(2, [2500, 7000], "bandpass", fs=RATE, output="sos"), np.random.default_rng(155).standard_normal(round(2.3 * RATE)))
    stroke = band * (0.25 + 0.75 * np.abs(np.sin(np.linspace(0, 7 * np.pi, len(band))))) * np.minimum(1, np.linspace(0, 12, len(band)))
    stroke *= np.minimum(1, np.linspace(12, 0, len(band)))
    knocks *= 0.6 / np.abs(knocks).max()
    knocks[: len(stroke)] += (0.12 * stroke / np.abs(stroke).max())[:, None]
    soundfile.write(folder / "effects.wav", knocks, RATE, subtype="FLOAT")
    tune = music(folder)
    soundfile.write(folder / "music.wav", tune * (0.35 / np.abs(tune).max()), RATE, subtype="FLOAT")
    (folder / "times.json").write_text(json.dumps({"end": END}))
    (folder / "film.json").write_text(json.dumps({
        "picture": "picture.mp4", "music": "music.wav", "effects": "effects.wav", "voice": "bm_george", "speed": 1.05,
        "music_under": 12, "cover_at": 17.6, "caption": {"font": "Archivo Black", "size": 58, "y": 268},
        "lines": [{"at": at, "say": say, "show": show, **extra} for at, say, show, extra in LINES],
    }, indent=1))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
