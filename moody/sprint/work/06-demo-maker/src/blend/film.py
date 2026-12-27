# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V159's clock and sound: `python3 film.py <folder>` writes `times.json`, `effects.wav`, `music.wav`, and `film.json`.

Music and effects are played from the FluidR3 soundfont's recorded instruments: a bassoon for the round one and
a clarinet for the square one, apart until the steps arrive, a marimba that climbs as they do, and a celesta on
the portrait. It is a draft for the Sound designer.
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
T = {"reach": 3.0, "app": 5.9, "click": 7.6, "five": 8.7, "page": 9.9, "pass": 12.5, "leave": 18.3, "portrait": 21.6,
     "cta": 23.5, "end": 30.0}
END = T["end"]
LINES = [
    (0.35, "He is all round. She is all corners.", "he is all round.|she is all *corners*", {}),
    (3.4, "His flower can't reach.", "his flower|*can't reach*", {}),
    (6.05, "So somebody clicks Blend.", "so somebody|clicks *Blend*", {}),
    (9.1, "Blend draws the steps between two shapes.", "Blend draws the steps|between *two shapes*", {"y": 350}),
    (12.75, "And the flower travels, one small step at a time.", "and the flower travels,|one *small step* at a time", {"size": 52}),
    (18.6, "The others tip their hats and go.", "the others tip|their hats and *go*", {}),
    (22.15, "Just like me!", "“just like *me!*”", {}),
    (23.55, "Two mismatched chairs at home? Describe both in a chat; a cartoon matchmaker moves in.",
     "two mismatched chairs at home?|describe both in a chat;|a *cartoon matchmaker* moves in", {"size": 46, "y": 262}),
    (28.6, "moody dot tools.", "*moody.tools*", {"y": 1460, "until": END}),
]
"""Each line's second, what is said, what is shown, and what differs in its caption."""


def play(folder: Path, name: str, program: int, notes: list[tuple[float, int, int, float]], channel: int = 0) -> np.ndarray:
    """Notes as (second, key, velocity, seconds) on one of the soundfont's programs, stereo, `END` long."""
    events = sorted([(at, 1, key, velocity) for at, key, velocity, _ in notes] + [(at + held, 0, key, 0) for at, key, _, held in notes])
    track, last = mido.MidiTrack(), 0
    if channel != 9:
        track.append(mido.Message("program_change", program=program, channel=channel))
    for at, on, key, velocity in events:
        tick = round(at * 960)
        track.append(mido.Message("note_on" if on else "note_off", note=key, velocity=velocity, channel=channel, time=tick - last))
        last = tick
    midi = mido.MidiFile(ticks_per_beat=480)
    midi.tracks.append(track)
    midi.save(folder / f"{name}.mid")
    subprocess.run(["fluidsynth", "-ni", "-g", "0.6", "-F", str(folder / f"{name}.wav"), "-r", str(RATE), FONT, str(folder / f"{name}.mid")],
                   check=True, capture_output=True)
    out = np.zeros((round(END * RATE), 2))
    sound = soundfile.read(folder / f"{name}.wav", always_2d=True)[0][: len(out)]
    out[: len(sound)] = sound
    return out


def main(folder: Path) -> None:
    """Write the clock, the sound, and the film's description."""
    low = [(0.05 + i * 0.12, 41 + i * 2, 84, 0.12) for i in range(7)] + [(1.5 + i * 0.75, (46, 41, 43, 45)[i % 4], 66, 0.4) for i in range(6)]
    high = [(0.62, 81, 96, 0.3)] + [(3.0 + i * 0.5, 70 + i, 60, 0.45) for i in range(5)]
    climb = [(T["five"] + i * 0.24, (58, 62, 65, 70, 74)[i], 90, 0.35) for i in range(5)]
    steps = [(T["pass"] + 0.55 + i * 0.9 + k * 0.3, (65, 67, 69, 70, 72, 74)[i] + (0, 4, 7)[k], 66, 0.28) for i in range(6) for k in range(3)]
    away = [(T["leave"] + 1.1 + i * 0.3, 77 - i * 2, 62, 0.25) for i in range(8)]
    home = [(T["portrait"] + i * 0.48, (70, 74, 77, 82, 81, 77, 79, 74, 75, 79, 82, 81, 77, 72, 70, 74)[i], 58, 0.6) for i in range(16)]
    born = [(T["page"] + 0.1 + i * 0.2, (77, 79, 81, 82, 86)[i], 70, 0.3) for i in range(5)]
    born += [(T["page"] + 1.3 + i * 0.3, (70, 74, 77, 74)[i], 52, 0.25) for i in range(4)]
    bass = [(T["pass"] + i * 0.9, (46, 51, 53, 46)[i % 4], 56, 0.5) for i in range(11)]
    music = (play(folder, "bassoon", 70, low) + play(folder, "clarinet", 71, high + away) + play(folder, "marimba", 12, climb + born + steps)
             + play(folder, "pizz", 45, bass) + play(folder, "celesta", 8, home))
    taps = [(0.55, 76, 100, 0.1), (T["click"], 77, 110, 0.1), (T["click"] + 0.06, 76, 80, 0.1), (T["cta"] + 0.9, 61, 90, 0.1)]
    taps += [(T["page"] + 0.1 + i * 0.2, 64, 80, 0.1) for i in range(5)] + [(T["portrait"] + 0.45, 81, 70, 0.6), (28.6, 81, 70, 0.6)]
    taps += [(T["leave"] + 1.1 + i * 0.22, 77, 40, 0.05) for i in range(9)]
    effects = play(folder, "taps", 0, taps, channel=9)
    for name, part, peak in (("music", music, 0.3), ("effects", effects, 0.4)):
        soundfile.write(folder / f"{name}.wav", part * (peak / np.abs(part).max()), RATE, subtype="FLOAT")
    (folder / "times.json").write_text(json.dumps({"T": T, "end": END}))
    (folder / "film.json").write_text(json.dumps({
        "picture": "picture.mp4", "music": "music.wav", "effects": "effects.wav", "voice": "bf_emma", "speed": 1.05,
        "music_under": 12, "cover_at": 0.9, "caption": {"font": "Archivo Black", "size": 58, "y": 300},
        "lines": [{"at": at, "say": say, "show": show, **extra} for at, say, show, extra in LINES if say or show],
    }, indent=1))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
