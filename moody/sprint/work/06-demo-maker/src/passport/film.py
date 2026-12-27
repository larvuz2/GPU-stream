# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V165's clock and sound: `python3 film.py <folder>` writes `times.json`, `effects.wav`, `music.wav`, and `film.json`.

Music and effects are the FluidR3 soundfont's recorded instruments: a tiptoe of bassoon and pizzicato, a marimba note
for every dab, silence where the officer looks, and a celesta once she beams. It is a draft for the Sound designer.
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
T = {"flash": 0.35, "print": 2.7, "thumb": 3.5, "retouch": 5.7, "dab": 6.6, "freckles": 7.6, "scar": 10.9, "nose": 12.1,
     "mouth": 12.8, "born": 14.0, "not": 15.7, "dummy": 17.4, "beam": 19.1, "fly": 21.2, "cta": 23.6, "end": 30.0}
END = T["end"]
LINES = [
    (0.5, "Passport photo day. One mole.", "passport photo day.|one *mole*.", {}),
    (3.4, "Thumb over it. Much better.", "thumb over it.|*much* better.", {}),
    (7.2, "The Spot Healing Brush fills a spot from what is around it.", "the Spot Healing Brush|fills a spot from|what is *around* it", {"size": 50, "y": 280}),
    (13.0, "Perfect!", "“*perfect!*”", {}),
    (15.7, "That is not you.", "“that is *not* you.”", {}),
    (19.2, "Oh! There you are. Have a nice flight!", "“oh! there you are.|have a *nice flight!*”", {}),
    (21.6, "Do not retouch a passport photo.", "do not retouch|a *passport* photo", {}),
    (23.8, "Odd passport photo? Describe it in a chat; a cartoon sends it on holiday.",
     "odd passport photo?|describe it in a chat;|a *cartoon* sends it on holiday", {"size": 46, "y": 262}),
    (28.6, "moody dot tools.", "*moody.tools*", {"y": 1440, "until": END}),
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
    quiet = (T["born"] + 1.0, T["beam"])
    beats = [i * 0.5 for i in range(int((END - 0.6) / 0.5)) if not quiet[0] <= i * 0.5 < quiet[1]]
    low = [(at, (38, 45, 41, 44)[int(at / 0.5) % 4], 58, 0.3) for at in beats]
    pluck = [(at + 0.25, (62, 65, 69, 68)[int(at / 0.5) % 4], 46, 0.2) for at in beats]
    dabs = [T["dab"]] + [T["freckles"] + s for s in (0, 0.55, 1.02, 1.42, 1.76, 2.05, 2.3, 2.52, 2.72, 2.9)] + [T["scar"], T["nose"], T["mouth"]]
    pops = [(at, 60 + i * 2, 96, 0.3) for i, at in enumerate(dabs)]
    glad = [(T["beam"] + i * 0.12, (74, 78, 81, 86)[i], 74, 0.8) for i in range(4)]
    drawn = [(T["fly"] + 1.52 + i * 0.52, 72 + (i % 5) * 2, 62, 0.25) for i in range(12)]
    music = play(folder, "bassoon", 70, low) + play(folder, "pizz", 45, pluck) + play(folder, "marimba", 12, pops + drawn) + play(folder, "celesta", 8, glad)
    taps = [(T["flash"], 49, 90, 0.5), (T["print"], 76, 70, 0.1), (T["thumb"] + 0.45, 64, 80, 0.1)] + [(at, 76, 90, 0.1) for at in dabs]
    taps += [(T["not"] - 0.15, 77, 100, 0.1), (T["dummy"], 41, 100, 0.2), (T["beam"], 81, 80, 0.6), (T["fly"], 46, 70, 0.6), (28.6, 81, 70, 0.6)]
    effects = play(folder, "taps", 0, taps, channel=9)
    for name, part, peak in (("music", music, 0.3), ("effects", effects, 0.4)):
        soundfile.write(folder / f"{name}.wav", part * (peak / np.abs(part).max()), RATE, subtype="FLOAT")
    (folder / "times.json").write_text(json.dumps({"T": T, "end": END}))
    (folder / "film.json").write_text(json.dumps({
        "picture": "picture.mp4", "music": "music.wav", "effects": "effects.wav", "voice": "bf_emma", "speed": 1.05,
        "music_under": 12, "cover_at": 0.9, "caption": {"font": "Archivo Black", "size": 58, "y": 300},
        "lines": [{"at": at, "say": say, "show": show, **extra} for at, say, show, extra in LINES],
    }, indent=1))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
