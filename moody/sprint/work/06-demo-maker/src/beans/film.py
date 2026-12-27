# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V158's clock and sound: `python3 film.py <folder>` writes `times.json`, `effects.wav`, `music.wav`, and `film.json`.

Music and effects are played from the FluidR3 soundfont's recorded instruments: a plucked string that waits
while nothing moves, a marimba that goes round with the beans once the clip runs fast, a celesta at night, and
a woodblock for the camera's light, the click, and the pot. It is a draft for the Sound designer.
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
END = 30.0
LINES = [
    (0.5, "She stares at a bean. The bean wins.", "she stares at a bean.|the bean *wins*", {}),
    (3.9, "An hour and a half of film, and nothing moves.", "an hour and a half of film,|and *nothing moves*", {"y": 262}),
    (8.3, "Now a thousand times as fast!", "now *a thousand times*|as fast", {}),
    (11.1, "Climbing beans turn in circles until they touch something to climb.",
     "climbing beans turn in|circles until they touch|*something to climb*", {"y": 1270, "size": 52}),
    (15.7, "Too short, by one thumb.", "too short,|by *one thumb*", {}),
    (19.0, "There!", "*there!*", {"until": 20.4}),
    (21.8, "That night, the third one found something too.", "that night, the third one|found *something* too", {}),
    (24.8, "Got a lazy plant? Type its habits in a chat; sprouting cartoons follow.",
     "got a lazy plant?|type its habits in a chat;|*sprouting cartoons* follow", {"size": 48, "y": 1228}),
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
    plucks = [(0.05 + i * 0.9, (50, 57, 53, 57)[i % 4], 70, 0.3) for i in range(8)] + [(7.15, 62, 60, 0.5)]
    round_ = [(8.3 + i * 0.27, (62, 66, 69, 74, 69, 66)[i % 6] + (2 if i % 12 >= 6 else 0), 66, 0.22) for i in range(24)]
    careful = [(14.9 + i * 0.62, (55, 59, 62, 64, 66)[i], 68, 0.3) for i in range(5)] + [(17.95, 67, 62, 0.4), (18.35, 69, 62, 0.4)]
    joined = [(18.6 + i * 0.2, (62, 66, 69, 74, 78, 81, 86)[i], 74, 0.5) for i in range(7)] + [(20.35, 81, 60, 0.8), (20.95, 78, 56, 0.9)]
    lullaby = [(21.7 + i * 0.52, (74, 78, 81, 78, 79, 74, 76, 73, 74, 78, 81, 86, 81, 78, 74)[i], 56, 0.6) for i in range(15)]
    music = (play(folder, "pizz", 45, plucks + careful) + play(folder, "marimba", 12, round_ + joined) + play(folder, "celesta", 8, lullaby))
    taps = [(i * 1.0 + 0.02, 76, 40, 0.1) for i in range(4)]
    taps += [(7.75, 76, 110, 0.1), (7.8, 77, 90, 0.1), (13.35, 77, 50, 0.1)]
    taps += [(16.2 + i * 0.19, 61, 54 + i * 4, 0.08) for i in range(8)]
    taps += [(19.6, 81, 100, 0.6), (24.9, 81, 60, 0.6)]
    effects = play(folder, "taps", 0, taps, channel=9)
    for name, part, peak in (("music", music, 0.3), ("effects", effects, 0.4)):
        soundfile.write(folder / f"{name}.wav", part * (peak / np.abs(part).max()), RATE, subtype="FLOAT")
    (folder / "times.json").write_text(json.dumps({"end": END, "shots": ["before", "after"]}))
    (folder / "film.json").write_text(json.dumps({
        "picture": "picture.mp4", "music": "music.wav", "effects": "effects.wav", "voice": "bf_emma", "speed": 1.05,
        "music_under": 12, "cover_at": 0.6, "caption": {"font": "Archivo Black", "size": 56, "y": 1360},
        "lines": [{"at": at, "say": say, "show": show, **extra} for at, say, show, extra in LINES],
    }, indent=1))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
