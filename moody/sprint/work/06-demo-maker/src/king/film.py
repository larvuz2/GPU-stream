# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V142's clock and sound: `python3 film.py <folder>` writes `times.json`, `effects.wav`, `music.wav`, and
`film.json`, which the factory's `assemble.py` puts together with `picture.mp4`.

Every note is a soundfont recording played by fluidsynth: a muted trumpet for the laugh, a wood block for the
hammer, a harp for each turn, and plucked strings and a bassoon under the story.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import mido
import numpy as np
import soundfile

RATE = 48000
FONT = "/usr/share/sounds/sf2/FluidR3_GM.sf2"
END = 29.6
LINES = [
    (0.75, "Somebody laughed in the royal kitchen.", "somebody laughed|in the *royal kitchen*"),
    (3.25, "The king wants that cook.", "the king wants|*that cook*"),
    (6.15, "So up goes the picture.", "so up goes|*the picture*"),
    (10.0, "Off its nail it slips.", "off its nail|it *slips*"),
    (12.35, "One way, the cook. The other way, the king.", "one way, the *cook*|the other way, the *king*"),
    (16.2, "One drawing, turned in VectorCraft.", "one drawing, turned|in *VectorCraft*"),
    (20.25, "By morning, it is a shop sign.", "by morning,|it is a *shop sign*"),
    (22.75, "Off come the hats.", "off come|*the hats*"),
    (24.4, "Who raids your fridge at night? Type that crime in a chat; the video is evidence.",
     "who raids your fridge at night?|type that crime in a chat;|the *video* is evidence"),
]
"""Each line's second, what is said, and what is shown."""


def played(folder: Path, name: str, program: int, notes: list[tuple[float, float, int, int]], drums: bool = False,
           level: float = 0.3) -> np.ndarray:
    """`notes` (start, length, key, velocity) on the soundfont's `program`, or its drum kit, peaking at `level`."""
    channel = 9 if drums else 0
    events = sorted([(a, 1, k, v) for a, _, k, v in notes] + [(a + d, 0, k, 0) for a, d, k, _ in notes])
    track, last = mido.MidiTrack([mido.Message("program_change", channel=channel, program=program, time=0)]), 0
    for at, on, key, velocity in events:
        tick = round(at * 960)
        track.append(mido.Message("note_on" if on else "note_off", channel=channel, note=key, velocity=velocity,
                                  time=tick - last))
        last = tick
    midi = mido.MidiFile(ticks_per_beat=480)
    midi.tracks.append(track)
    midi.save(folder / f"{name}.mid")
    subprocess.run(["fluidsynth", "-ni", "-g", "0.6", "-F", str(folder / f"{name}.wav"), "-r", str(RATE), FONT,
                    str(folder / f"{name}.mid")], check=True, capture_output=True)
    sound = np.zeros((round(END * RATE), 2))
    read = soundfile.read(folder / f"{name}.wav")[0][: len(sound)]
    sound[: len(read)] = read
    return sound * (level / max(np.abs(sound).max(), 1e-9))


def main(folder: Path) -> None:
    """Write the clock, the sound, and the film's description."""
    laugh = [(a, 0.13, k, 110) for a, k in ((0.03, 67), (0.2, 65), (0.37, 64), (0.54, 62), (0.71, 60), (1.45, 67),
                                            (1.6, 64), (1.75, 62))]
    effects = played(folder, "laugh", 59, laugh, level=0.45)
    effects += played(folder, "windows", 8, [(0.7 + i * 0.13, 0.2, 72 + i, 60) for i in range(9)], level=0.16)
    blows = [(at, 0.2, 76, 127) for at in (6.9, 7.5, 8.1)] + [(3.0 + i * 0.35, 0.1, 41, 100) for i in range(5)]
    effects += played(folder, "blows", 0, blows, drums=True, level=0.5)
    slide = [(9.7 + i * 0.07, 0.1, 84 - i * 2, 90) for i in range(12)] + [(10.7, 0.4, 40, 115)]
    effects += played(folder, "slide", 75, slide, level=0.35)
    turns = [(at + i * 0.06, 0.6, key + i * 4, 85) for at, key in ((12.3, 60), (13.7, 55), (14.8, 62), (22.45, 67), (24.65, 60), (26.4, 67), (28.1, 60))
             for i in range(6)]
    effects += played(folder, "harp", 46, turns, level=0.35)
    effects += played(folder, "clicks", 0, [(16.3 + i * 0.52, 0.1, 75, 100) for i in range(5)], drums=True, level=0.25)
    hats = [(at + 0.25 + i * 0.18, 0.3, 55 + i * 5, 100) for at in (22.45, 26.4) for i in range(3)]
    effects += played(folder, "hats", 45, hats, level=0.35)
    effects += played(folder, "out", 0, [(2.2, 0.1, 37, 120)], drums=True, level=0.4)
    soundfile.write(folder / "effects.wav", effects, RATE, subtype="FLOAT")
    steps = [45, 52, 48, 52, 43, 50, 47, 50]
    plucked = [(2.8 + i * 0.42, 0.3, steps[i % 8], 66) for i in range(int((29.5 - 2.8) / 0.42))]
    tune = [69, 72, 76, 74, 72, 69, 71, 67]
    song = [(3.3 + i * 1.68, 0.8, tune[i % 8] - 24, 70) for i in range(15)]
    music = played(folder, "plucked", 45, plucked, level=0.25) + played(folder, "bassoon", 70, song, level=0.16)
    soundfile.write(folder / "music.wav", music, RATE, subtype="FLOAT")
    (folder / "times.json").write_text(json.dumps({"end": END}))
    (folder / "film.json").write_text(json.dumps({
        "picture": "picture.mp4", "music": "music.wav", "effects": "effects.wav", "voice": "am_michael", "speed": 1.05,
        "music_under": 12, "cover_at": 0.6, "caption": {"font": "Archivo Black", "size": 52, "y": 262},
        "lines": [{"at": at, "say": say, "show": show, **({"size": 46, "until": END} if at > 24 else {})}
                  for at, say, show in LINES],
    }, indent=1))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
