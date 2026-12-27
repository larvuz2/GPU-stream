# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V153's clock and sound: `python3 film.py <folder>` reads `cut.py`'s bounces and writes `times.json`,
`effects.wav`, `music.wav`, and `film.json`.

The effects are SoundCraft's bounces alone, each an excerpt from the start of one step, and no spoken line
shares a half second with one, so the mix never turns the sound that the film is about down under the voice.
"""

from __future__ import annotations

import json
import subprocess
import sys
from pathlib import Path

import mido
import numpy as np
import soundfile

from cut import FONT, RATE

END = 30.0
HEARD = [("groan0", 0.0, 2.4), ("groan1", 7.0, 2.4), ("groan2", 11.0, 2.0), ("groan3", 14.1, 2.58),
         ("answer0", 18.0, 2.58), ("answer3", 22.5, 3.0)]
"""Each bounce, the second it sounds, and for how long."""
LINES = [
    (2.55, "Something in the wall is groaning.", "something in the wall|is *groaning*", {}),
    (4.7, "What is it?", "what *is* it?", {}),
    (5.85, "Twice as fast.", "*twice as fast*", {}),
    (9.55, "Twice as fast again.", "twice as fast *again*", {}),
    (13.05, "And again.", "and *again*", {}),
    (17.0, "A snail!", "a *snail!*", {}),
    (18.1, "", "she *sings it back*", {"until": 19.3}),
    (19.4, "", "too *fast* for a snail", {"until": 20.9}),
    (21.0, "So she slows it down.", "so she *slows it down*", {}),
    (24.2, "", "the whole street *hears it*", {"until": 25.55}),
    (25.65, "Describe your eeriest noise in a chat; a cartoon snail hums it back.",
     "describe your eeriest noise|in a chat; a cartoon snail|*hums it back*", {"size": 46}),
]
"""Each line's second, what is said, what is shown, and what differs in its caption; an empty line is only shown,
over a sound that must be heard."""


def main(folder: Path) -> None:
    """Write the clock, the sound, and the film's description."""
    effects = np.zeros((round(END * RATE), 2))
    for name, at, seconds in HEARD:
        part = soundfile.read(folder / f"{name}.wav", always_2d=True)[0].mean(axis=1)[: round(seconds * RATE)].copy()
        part *= 0.6 / np.abs(part).max()
        part[:240] *= np.linspace(0, 1, 240)
        part[-4800:] *= np.linspace(1, 0, 4800)
        start = round(at * RATE)
        effects[start : start + len(part)] += part[:, None]
    soundfile.write(folder / "effects.wav", effects, RATE, subtype="FLOAT")
    track, last = mido.MidiTrack([mido.Message("program_change", program=8)]), 0
    for index, key in enumerate([67, 71, 74, 71, 76, 74, 67, 71, 74, 71, 76, 74, 79]):
        at = round((25.6 + index * 0.33) * 960)
        track += [mido.Message("note_on", note=key, velocity=62, time=at - last), mido.Message("note_off", note=key, time=300)]
        last = at + 300
    midi = mido.MidiFile(ticks_per_beat=480)
    midi.tracks.append(track)
    midi.save(folder / "tune.mid")
    subprocess.run(["fluidsynth", "-ni", "-g", "0.6", "-F", str(folder / "tune.wav"), "-r", str(RATE), FONT, str(folder / "tune.mid")],
                   check=True, capture_output=True)
    music = np.zeros_like(effects)
    tune = soundfile.read(folder / "tune.wav")[0][: len(music)]
    music[: len(tune)] = tune
    soundfile.write(folder / "music.wav", music * (0.3 / np.abs(music).max()), RATE, subtype="FLOAT")
    (folder / "times.json").write_text(json.dumps({"end": END}))
    (folder / "film.json").write_text(json.dumps({
        "picture": "picture.mp4", "music": "music.wav", "effects": "effects.wav", "voice": "bf_emma", "speed": 1.05,
        "music_under": 12, "cover_at": 0.6, "caption": {"font": "Archivo Black", "size": 58, "y": 268},
        "lines": [{"at": at, "say": say, "show": show, **extra} for at, say, show, extra in LINES],
    }, indent=1))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
