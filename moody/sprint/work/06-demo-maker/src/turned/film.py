# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V166's clock and sound: `python3 film.py <folder>` writes `times.json`, `effects.wav`, `music.wav`, and `film.json`.

The four recorded words are lines like any other, but their sound is `sound.py`'s: it is put in `assemble.py`'s
voice cache under the line's key, so the mixer never speaks them. Music stops from just before each of them until
just after, since the joke works by ear alone. Music and effects are the FluidR3 soundfont's recorded instruments,
a draft for the Sound designer.
"""

from __future__ import annotations

import hashlib
import json
import shutil
import subprocess
import sys
from pathlib import Path

import mido
import numpy as np
import soundfile

RATE = 48000
FONT = "/usr/share/sounds/sf2/FluidR3_GM.sf2"
T = {"ask": 0.25, "no1": 2.25, "flowers": 3.0, "no2": 4.05, "bow": 4.8, "no3": 5.85, "say": 7.1, "glasses": 8.0,
     "app": 9.7, "play": 10.2, "click": 11.55, "yes": 12.55, "again": 14.0, "ask2": 14.2, "yes2": 16.0, "down": 17.0,
     "offer": 18.8, "say2": 19.8, "press": 20.7, "rain": 21.2, "who": 21.3, "yes3": 23.65, "cta": 24.4, "end": 30.0}
END = T["end"]
FATHER, GIRL = {"voice": "bm_george"}, {"voice": "bf_emma"}
LINES = [
    (T["ask"], "Say, can he stay?", "“say, can he *stay?*”", GIRL),
    (T["no1"], "No.", "“*no.*”", FATHER),
    (T["no2"], "No.", "“*no.*”", FATHER),
    (T["no3"], "No!", "“*no.*”", FATHER),
    (T["say"], "rec:father-say", "“say...”", FATHER),
    (T["glasses"], "Where are my glasses?", "“...where are my *glasses?*”", FATHER),
    (T["play"], "rec:father-say", "“say”", FATHER),
    (T["yes"], "rec:father-yes", "“*yes!*”", {**FATHER, "until": 13.9}),
    (T["ask2"], "Can he stay?", "“can he *stay?*”", GIRL),
    (T["yes2"], "rec:father-yes", "“*yes!*”", {**FATHER, "until": 17.4}),
    (T["say2"], "rec:girl-say", "“say...”", GIRL),
    (T["who"], "Who walks him when it rains?", "“who walks him|when it *rains?*”", FATHER),
    (T["yes3"], "rec:girl-yes", "“*yes!*”", {**GIRL, "until": 24.4}),
    (T["cta"], "Refused a pet as a child? Describe that pet in a chat; cartoons say yes.",
     "refused a pet as a child?|describe that pet in a chat;|*cartoons* say yes", {"voice": "af_heart", "speed": 1.14, "size": 46, "y": 262}),
    (28.85, "moody dot tools.", "*moody.tools*", {"voice": "af_heart", "speed": 1.1, "y": 330, "until": END}),
]
"""Each line's second, what is said (`rec:` names a file of `sound.py`), what is shown, and what differs."""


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
    (folder / ".voice").mkdir(exist_ok=True)
    lines = []
    for at, say, show, extra in LINES:
        line = {"at": at, "say": say, "show": show, "speed": 1.0, **extra}
        if say.startswith("rec:"):
            key = hashlib.sha256(f"{line['voice']}|{line['speed']}|{say}".encode()).hexdigest()[:16]
            shutil.copy(folder / f"{say[4:]}.wav", folder / ".voice" / f"{key}.wav")
        lines.append(line)

    hush = [(T["say"] - 0.3, T["say"] + 1.0), (T["play"] - 0.6, T["yes"] + 1.2), (T["yes2"] - 0.5, T["yes2"] + 1.3),
            (T["say2"] - 0.2, T["say2"] + 0.9), (T["yes3"] - 0.4, T["yes3"] + 0.9)]
    beats = [i * 0.5 for i in range(int((END - 0.6) / 0.5)) if not any(a - 0.3 < i * 0.5 < b for a, b in hush)]
    low = [(at, (41, 36, 43, 36)[int(at / 0.5) % 4], 60, 0.3) for at in beats]
    pluck = [(at + 0.25, (65, 69, 67, 72)[int(at / 0.5) % 4], 44, 0.2) for at in beats]
    glad = [(at + i * 0.12, (72, 76, 79, 84)[i], 72, 0.7) for at in (T["down"] + 0.4, T["yes3"] + 1.0) for i in range(4)]
    music = play(folder, "bassoon", 70, low) + play(folder, "pizz", 45, pluck) + play(folder, "celesta", 8, glad)
    taps = [(T["flowers"], 76, 90, 0.1), (T["bow"], 77, 90, 0.1), (T["app"], 46, 70, 0.4), (T["click"], 37, 110, 0.1), (T["down"], 70, 80, 0.3),
            (T["press"], 37, 100, 0.1), (26.9, 49, 70, 0.5), (28.85, 81, 70, 0.6)]
    taps += [(T["rain"] + i * 0.11, 42, 26 + (i % 3) * 8, 0.05) for i in range(int((END - T["rain"]) / 0.11))
             if not T["yes3"] - 0.3 < T["rain"] + i * 0.11 < T["yes3"] + 0.9]
    effects = play(folder, "taps", 0, taps, channel=9)
    for name, part, peak in (("music", music, 0.3), ("effects", effects, 0.3)):
        soundfile.write(folder / f"{name}.wav", part * (peak / np.abs(part).max()), RATE, subtype="FLOAT")
    (folder / "times.json").write_text(json.dumps({"T": T, "end": END}))
    (folder / "film.json").write_text(json.dumps({
        "picture": "picture.mp4", "music": "music.wav", "effects": "effects.wav", "voice": "bf_emma", "speed": 1.0,
        "music_under": 12, "cover_at": 0.9, "caption": {"font": "Archivo Black", "size": 58, "y": 300}, "lines": lines,
    }, indent=1))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
