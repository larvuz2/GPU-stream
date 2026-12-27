# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V122's clock and sound: `python3 film.py <folder>` reads `cut.py`'s `knocks.wav` and `marks.json` and writes
`times.json`, `effects.wav`, `music.wav`, and `film.json`.

The effects are SoundCraft's bounce and nothing else until the door opens; the singer's A and the music after it
are soundfont recordings.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import mido
import numpy as np
import soundfile

from cut import FONT, RATE, STEPS

END, WINDOW, FAR, OPEN, SING = 30.0, 19.9, 21.6, 22.9, 23.15
LINES = [
    (0.55, "Three knocks. Nobody opens.", "three knocks.|*nobody opens*", {}),
    (3.95, "What does he want?", "what does|*he want?*", {}),
    (9.30, "Somewhere past twenty a second, the knocks run together and begin to hum.",
     "somewhere past *twenty a second*|the knocks run together|and begin to *hum*", {"size": 46}),
    (16.20, "Four hundred and forty a second is the A that many orchestras tune to.",
     "*440 a second* is the *A*|that many orchestras|tune to", {"size": 50}),
    (21.10, "One knock, copied in SoundCraft.", "one knock, *copied*|in *SoundCraft*", {}),
    (25.20, "Who is loudest near you? Type their racket into a chat, get cartoon revenge.",
     "who is loudest near you?|type their racket into a chat,|get *cartoon* revenge", {"size": 46, "until": 30.0}),
]
"""Each line's second, what is said, what is shown, and what differs in its caption."""


def played(folder: Path, name: str, program: int, notes: list[tuple[float, float, int, int]]) -> np.ndarray:
    """`notes` (start, length, key, velocity) on the soundfont's `program`, as stereo samples."""
    events = sorted([(a, 1, k, v) for a, _, k, v in notes] + [(a + d, 0, k, 0) for a, d, k, _ in notes])
    track, last = mido.MidiTrack([mido.Message("program_change", program=program, time=0)]), 0
    for at, on, key, velocity in events:
        tick = round(at * 960)
        track.append(mido.Message("note_on" if on else "note_off", note=key, velocity=velocity, time=tick - last))
        last = tick
    midi = mido.MidiFile(ticks_per_beat=480)
    midi.tracks.append(track)
    midi.save(folder / f"{name}.mid")
    subprocess.run(["fluidsynth", "-ni", "-g", "0.6", "-F", str(folder / f"{name}.wav"), "-r", str(RATE), FONT,
                    str(folder / f"{name}.mid")], check=True, capture_output=True)
    sound = np.zeros((round(END * RATE), 2))
    read = soundfile.read(folder / f"{name}.wav")[0][: len(sound)]
    sound[: len(read)] = read
    return sound


def main(folder: Path) -> None:
    """Write the clock, the sound, and the film's description."""
    knocks = soundfile.read(folder / "knocks.wav")[0]
    knocks = knocks if knocks.ndim == 2 else np.repeat(knocks[:, None], 2, axis=1)
    effects = np.zeros((round(END * RATE), 2))
    effects[: len(knocks)] = knocks * 0.5
    # the last copy ends where the door flies open
    effects[len(knocks) - 480: len(knocks)] *= np.linspace(1, 0, 480)[:, None]
    sung = played(folder, "sung", 52, [(SING, 2.4, 69, 118), (SING, 2.4, 57, 40)])
    effects += sung * (0.45 / max(np.abs(sung).max(), 1e-9))
    soundfile.write(folder / "effects.wav", effects, RATE, subtype="FLOAT")
    tune = [(25.6 + i * 0.36, 0.3, key, 70) for i, key in enumerate([57, 64, 69, 73, 76, 73, 69, 64, 57, 64, 69, 81])]
    music = played(folder, "tune", 45, tune)
    soundfile.write(folder / "music.wav", music * (0.3 / max(np.abs(music).max(), 1e-9)), RATE, subtype="FLOAT")
    (folder / "times.json").write_text(json.dumps({
        "end": END, "window": WINDOW, "far": FAR, "open": OPEN, "sing": SING, "steps": STEPS,
        "marks": json.loads((folder / "marks.json").read_text())}))
    (folder / "film.json").write_text(json.dumps({
        "picture": "picture.mp4", "music": "music.wav", "effects": "effects.wav", "voice": "am_michael", "speed": 1.05,
        "music_under": 12, "cover_at": 0.3, "caption": {"font": "Archivo Black", "size": 56, "y": 262},
        "lines": [{"at": at, "say": say, "show": show, **extra} for at, say, show, extra in LINES],
    }, indent=1))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
