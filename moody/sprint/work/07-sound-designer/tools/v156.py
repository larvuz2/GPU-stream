# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V156's sound: a clarinet for her, a bassoon for him, and both only while the thumbs are hooked.

    /opt/moody-tools/bin/python v156.py <empty work folder>

The maker's voice is built again from their own steps, and every note is a recording played by their copy of
`band.py`. Alone, the clarinet plays the tune bare, so that it is right and a little empty. The strings, harp, and
pizzicato belong to the two together. While he lies with half a bird there is no music at all, only her steps,
softly, before she is seen (`SEEN`). When the thumbs meet again the two sound one short chord, and nothing sounds
beside the line about her other hand (`HIDDEN`). Needs what `motionmix.py` needs.
"""

from __future__ import annotations

import importlib
import subprocess
import sys
from pathlib import Path

import makeroom
import numpy as np
import soundfile
from finalmix import RATE, deliver, fetch_at
from foley import Foley
from motionmix import git, shelved
from v139 import lay, stretch

SEAT = "04-motion-designer"
COMMIT = "ff5c7593"
SECONDS = 29.9
HOOK = 7.42
SINK = 17.2
SEEN = 18.6
MEET = 20.35
HIDDEN = (20.82, 22.7)


def built(work: Path) -> Path:
    """The maker's sources with the voice and `cues.json` made under `work`; returns the card's folder."""
    subprocess.run(["tar", "x", "-C", work], input=git("archive", COMMIT, "moody/sprint", ":!moody/sprint/work/*/media"),
                   check=True)
    base = work / "moody/sprint/work" / SEAT
    folder = base / "motion/V156"
    python = "/opt/moody-tools/bin/python"
    for step in ([python, "read_aloud.py", folder / "script.txt", "--out", folder / "voice", "--voice", "af_bella",
                  "--speed", "1.18", "--gap", "0.14"],
                 [python, "pause.py", folder],
                 ["cutroom", "motion", "time", folder, "--voice", folder / "voice.wav", "--script", folder / "script.txt",
                  "--words", folder / "voice.motion.json"],
                 [python, folder / "art.py"]):
        subprocess.run(step, check=True, cwd=base, stdout=subprocess.DEVNULL)
    return folder


def music(band_module) -> np.ndarray:
    """Her tune, his answer, and the two together."""
    band = band_module.Band(bpm=60, seed=156, room=0.4, loose=0.6)
    tune = ("G4", "C5", "D5", "E5", "D5", "C5", "A4", "B4")

    def phrase(name: str, start: float, end: float, loud: float, pan: float, octave: int = 0, step: float = 0.3) -> None:
        notes = [(start + step * i, step * 1.1, tune[i % 8][:-1] + str(int(tune[i % 8][-1]) + octave), loud)
                 for i in range(int((end - start) / step))]
        band.play(name, notes, pan=pan, gain=-5, swell=0.15)

    # her half: a phrase that stops in the air, twice
    phrase("clarinet", 0.0, 1.5, 0.55, -0.2)
    phrase("clarinet", 2.3, 3.55, 0.45, -0.2)
    # his, when the hand sets out: low and unwilling
    band.play("bassoon", [(5.0, 0.5, "G2", 0.45), (5.55, 0.4, "C3", 0.45), (6.2, 0.9, "D3", 0.5)], pan=0.25, gain=-4)
    # hooked: the tune in two voices over strings
    phrase("clarinet", HOOK, 11.4, 0.55, -0.25)
    phrase("bassoon", HOOK, 11.4, 0.45, 0.25, -2)
    band.play("strings", [(HOOK, 11.4 - HOOK, ["C3", "G3", "E4"], 0.35)], gain=-9, swell=0.3)
    band.play("harp", [(HOOK + 0.09 * i, 1.4, n, 0.55) for i, n in enumerate(("C4", "E4", "G4", "C5"))], gain=-3)
    band.play("pizzicato", [(t, 0.3, "C3", 0.5) for t in np.arange(9.3, 11.1, 0.6)], gain=-4)
    # alone, she plays all of it and nobody answers
    phrase("clarinet", 13.55, 16.2, 0.45, -0.2)
    band.play("clarinet", [(16.3, 0.3, "E5", 0.35), (16.65, 0.3, "D5", 0.3), (16.95, 0.35, "C5", 0.25)], pan=-0.2, gain=-5)
    # the thumbs meet: one chord, out of the way of the next line
    band.play("clarinet", [(MEET, HIDDEN[0] - MEET - 0.05, "E5", 0.6)], pan=-0.25, gain=-4)
    band.play("bassoon", [(MEET, HIDDEN[0] - MEET - 0.05, "C3", 0.55)], pan=0.25, gain=-4)
    band.play("harp", [(MEET + 0.06 * i, 0.3, n, 0.55) for i, n in enumerate(("C4", "G4", "C5"))], gain=-3)
    # and together to the end
    phrase("clarinet", HIDDEN[1], 28.9, 0.5, -0.25)
    phrase("bassoon", HIDDEN[1], 28.9, 0.4, 0.25, -2)
    band.play("strings", [(HIDDEN[1], SECONDS - 0.8 - HIDDEN[1], ["C3", "G3", "E4"], 0.35)], gain=-9, swell=0.3)
    band.play("accordion", [(29.0, 0.8, ["C4", "E4", "G4"], 0.5)], gain=-6)
    sound = band.render(SECONDS)
    # a room's tail would carry the last note into the two silences
    clock = np.arange(len(sound)) / RATE
    closed = np.interp(clock, (SINK + 0.1, SINK + 0.4, MEET - 0.05, MEET), (1, 0, 0, 1))
    closed *= np.interp(clock, (HIDDEN[0] - 0.1, HIDDEN[0] + 0.05, HIDDEN[1] - 0.05, HIDDEN[1]), (1, 0, 0, 1))
    return sound * closed[:, None]


def things(sounds: Foley) -> np.ndarray:
    """Every recorded sound that is not an instrument."""
    total = np.zeros((round(SECONDS * RATE), 2))
    for at, name in ((1.45, "cloth1"), (2.55, "cloth3"), (3.0, "cloth2")):  # her half bird drops, he turns over
        lay(total, sounds(f"rpg-audio/{name}", 0.9, 0.45, low=3500), at, -20)
    for k in range(4):  # the two of them flapping
        lay(total, sounds("rpg-audio/cloth4", 1.2, 0.25, low=3000), 9.35 + 0.42 * k, -22)
    # the saw on her plaster, and the halves falling away
    stretch(total, sounds("opengameart/sawing-1", 1.15, low=5000), 11.3, 12.25, -20)
    lay(total, sounds("impact-sounds/impactWood_light_000", 0.8, 0.3, low=3000), 12.35, -20)
    for k in range(4):  # her steps, before she is seen and as she walks in
        lay(total, sounds(f"rpg-audio/footstep0{k}", 1.0, 0.3, low=2500), SEEN - 0.75 + 0.36 * k, -17 + k)
    clock = np.arange(len(total)) / RATE
    total *= np.interp(clock, (HIDDEN[0] - 0.1, HIDDEN[0], HIDDEN[1] - 0.05, HIDDEN[1]), (1, 0, 0, 1))[:, None]
    return total


def main(work: Path) -> None:
    """Write `V156.mp4`, with `voice.wav` and `bed.wav` for `scorecheck.py`."""
    work = work.resolve()
    work.mkdir(parents=True, exist_ok=True)
    folder = built(work)
    (work / "film.mp4").write_bytes(fetch_at(COMMIT, f"moody/sprint/work/{SEAT}/media/V156.mp4"))
    sys.path.insert(0, str(folder.parents[1]))
    notes = music(importlib.import_module("band"))
    length = round(SECONDS * RATE)
    shelved(folder / "voice.wav", work / "said.wav", -2.0, length)
    voice = soundfile.read(work / "said.wav", always_2d=True)[0]
    voice *= 0.6 / np.abs(voice).max()
    bed = notes * 0.55 / np.abs(notes).max() + things(Foley(work))
    # the meeting falls under the last word of a line, where `room` would all but hide it
    chord = notes[round(MEET * RATE) : round(HIDDEN[0] * RATE)]
    makeroom.OVER = [(MEET, chord * 0.14 / np.abs(chord).max())]
    makeroom.CEILING = 0.7
    deliver(work, "V156", voice, bed)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
