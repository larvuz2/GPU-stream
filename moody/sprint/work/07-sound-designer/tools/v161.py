# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V161's sound: one D that climbs as the prints shrink, and comes back down on the horn when the giant is seen.

    /opt/moody-tools/bin/python v161.py <empty work folder>

The first print is the lowest D; each smaller print answers an octave higher on a lighter instrument (`PRINTS`), and
the thumb is the highest and smallest. The horn in the girl's memory and the one under his return play the first
note again. While the new snow falls (`SNOW`) there is only wind. Snow, door, drips, and needles are recordings.
Needs what `v160.py` needs.
"""

from __future__ import annotations

import importlib
import subprocess
import sys
from pathlib import Path

import numpy as np
from finalmix import RATE, deliver, fetch_at, fit, open_film
from foley import Foley
from v139 import lay, stretch

SEAT = "05-film-maker"
COMMIT = "dcf480b6"
SECONDS = 30.0
SPOKEN_AT = 24.2
PRINTS = ((5.6, "cello", "D3"), (7.5, "clarinet", "D4"), (9.2, "flute", "D5"), (10.6, "music box", "D6"))
THUMB = 12.1
SNOW = (23.5, 25.0)


def music(band_module) -> np.ndarray:
    """The score, in seconds of the film."""
    band = band_module.Band(bpm=60, seed=161, room=0.45)
    parts: dict[str, list] = {}

    def note(instrument: str, at: float, seconds: float, what, strength: float) -> None:
        parts.setdefault(instrument, []).append((at, seconds, what, strength))

    def run(instrument: str, at: float, step: float, notes: str, strength: float, long: float = 0.0) -> None:
        for i, what in enumerate(notes.split()):
            note(instrument, at + i * step, long or step * 0.9, what, strength)

    note("contrabass", 0.0, 2.4, "D2", 0.75)  # the first print
    note("timpani", 0.0, 1.0, "D2", 0.75)
    note("slow strings", 0.3, 2.2, ["A2", "F3"], 0.3)
    run("pizzicato", 2.6, 0.375, "D2 A2 D2 A2 D2 A2 F2 A2", 0.5)  # they set off
    for at, instrument, what in PRINTS:
        note(instrument, at, 1.1, what, 0.6)
        run("pizzicato", at + 0.5, 0.3, "D2 A2 F2", 0.35)
    note("music box", THUMB, 0.6, "D7", 0.45)
    note("slow strings", THUMB + 0.3, 1.2, ["C#3", "G3", "E4"], 0.25)
    run("harp", 13.55, 0.09, "D4 F#4 A4 D5 F#5", 0.5, 1.2)  # the door
    run("music box", 14.4, 0.34, "F#5 E5 D5 A4", 0.45, 0.7)
    note("slow strings", 15.9, 2.0, ["G2", "D3", "B3"], 0.35)
    run("flute", 16.45, 0.45, "D5 E5 A5", 0.33, 0.8)  # she looks up
    note("french horn", 18.0, 1.6, "D2", 0.7)  # the first print's note
    note("timpani", 18.0, 1.0, "D2", 0.55)
    run("french horn", 19.6, 0.4, "D3 F#3 A3 D4 E4", 0.4)  # down the mountain, smaller
    note("strings", 19.6, 2.0, ["D2", "A2", "F#3"], 0.3)
    run("clarinet", 21.8, 0.11, "D4 F#4 A4 D5", 0.4)  # fork to needle
    note("french horn", SNOW[1], 2.2, "D2", 0.75)  # he rises
    note("contrabass", SNOW[1], 2.2, "D2", 0.6)
    note("slow strings", SNOW[1] + 0.2, SECONDS - SNOW[1] - 0.5, ["G2", "D3", "B3", "F#4"], 0.36)
    run("harp", SNOW[1] + 0.3, 0.1, "G3 B3 D4 G4 B4 D5", 0.45, 1.4)  # the mittens
    run("music box", 26.5, 0.45, "D5 G5 B5 A5 F#5 A5 D6", 0.34, 0.8)
    for instrument, notes in parts.items():
        band.play(instrument, notes)
    sound = band.render(SECONDS)
    clock = np.arange(len(sound)) / RATE
    return sound * np.interp(clock, (SNOW[0] - 0.1, SNOW[0] + 0.3, SNOW[1] - 0.05, SNOW[1]), (1, 0.05, 0.05, 1))[:, None]


def things(sounds: Foley) -> np.ndarray:
    """Every recorded sound."""
    total = np.zeros((round(SECONDS * RATE), 2))
    wind = sounds("opengameart/wind-1", low=2000)
    stretch(total, wind, 0.0, 13.5, -27)
    stretch(total, wind, 18.0, 21.8, -25)
    stretch(total, wind, SNOW[0], SECONDS, -28)
    for k in range(14):  # four men and a dog set off
        lay(total, sounds(f"impact-sounds/footstep_snow_00{k % 5}", 1.0, 0.25, low=3500), 2.65 + 0.19 * k, -22 - k % 3)
    for at, _, _ in PRINTS:  # one of them tries the print
        lay(total, sounds("impact-sounds/footstep_snow_002", 0.8, 0.35, low=3000), at - 0.08, -17)
    lay(total, sounds("rpg-audio/creak1", 1.1, 0.7), 13.45, -16)  # the door
    for k, at in enumerate((19.6, 19.95, 20.25, 20.6, 21.0)):  # he melts
        lay(total, sounds(f"freesound/drip-{1 + k % 4}", 1.0, 0.3), at, -19)
    for k in range(7):  # the needles
        lay(total, sounds("ui-audio/rollover1", 1.5 + 0.1 * (k % 2), 0.08, low=6000), 22.5 + 0.14 * k, -18)
    lay(total, sounds("rpg-audio/cloth3", 0.7, 0.8, low=2500), SNOW[1] + 0.2, -17)  # the mittens
    return total


def main(work: Path) -> None:
    """Write `V161.mp4`, with `voice.wav` and `bed.wav` for `scorecheck.py`."""
    work = work.resolve()
    open_film(work, SEAT, "V161", COMMIT, ["v161"])
    (work / "read_aloud.py").write_bytes(
        fetch_at("origin/claude/sprint-12-scout", "moody/sprint/work/12-scout/tools/read_aloud.py"))
    (work / "script.txt").write_text("Ever found odd tracks? Describe the tracks in a chat. A cartoon finds the maker.\n",
                                     encoding="utf-8")
    subprocess.run([sys.executable, "read_aloud.py", "script.txt", "--out", "voice", "--speed", "1.05"], cwd=work,
                   check=True, stdout=subprocess.DEVNULL)
    band = importlib.import_module("band")
    said = band.read(work / "voice.wav")
    length = round(SECONDS * RATE)
    voice = np.zeros((length, 2))
    start = round(SPOKEN_AT * RATE)
    said = said[: length - start]
    voice[start : start + len(said)] = said.reshape(len(said), -1) * 0.6 / np.abs(said).max()
    notes = fit(music(band), length)
    deliver(work, "V161", voice, notes * 0.45 / np.abs(notes).max() + things(Foley(work)))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
