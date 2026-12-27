# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V170's sound: the maker's voice, an accordion's fishing tune, eight and eight, and recorded water.

    SPRINT_CLONE=/tmp/sprint /opt/moody-tools/bin/python v170.py <empty work folder>

The voice is spoken again as `remake.sh` speaks it and set where the passed file has it (`LEAD`). The arms
(`ARMS`) and the sleeves (`SLEEVES`) are counted on the same eight harp notes, each as its number comes up, and the
last one is left ringing. Under the sea (`SEA`) only low strings, a clarinet, and muffled water are left. The last
chord rings to the end. Needs what `v160.py` needs, `cutroom`, and `band.py`'s instruments.
"""

from __future__ import annotations

import importlib
import subprocess
import sys
from pathlib import Path

import makeroom
import numpy as np
from finalmix import RATE, deliver, fit, open_film
from foley import Foley
from v139 import lay, stretch

SEAT = "04-motion-designer"
COMMIT = "db1be505"
SECONDS = 27.43
LEAD = 4 / 30
# when each number comes up in the picture
ARMS = (11.4, 11.65, 11.8, 11.92, 12.08, 12.2, 12.33, 12.48)
SLEEVES = (12.72, 12.9, 13.02, 13.2, 13.32, 13.45, 13.6, 13.72)
EIGHT = ("C4", "D4", "E4", "G4", "A4", "C5", "D5", "E5")
SEA = (7.15, 10.6)


def speak(work: Path, home: Path) -> np.ndarray:
    """The maker's voice, their pauses held, peaking at 0.6 and as late as the passed file has it."""
    film = home / "motion/V170"
    for command in (["read_aloud.py", "motion/V170/script.txt", "--out", "motion/V170/voice", "--voice",
                     (film / "voice-name").read_text().strip(), "--speed", (film / "speed").read_text().strip(),
                     "--gap", "0.14"], ["pause.py", "motion/V170"]):
        subprocess.run([sys.executable, *command], cwd=home, check=True, stdout=subprocess.DEVNULL)
    said = importlib.import_module("band").read(film / "voice.wav")
    said = np.concatenate([np.zeros((round(LEAD * RATE), 2)), said])
    return fit(said, round(SECONDS * RATE)) * 0.6 / np.abs(said).max()


def music(band_module: object) -> np.ndarray:
    """The score, in seconds of the film."""
    band = band_module.Band(bpm=60, seed=170, room=0.3, loose=0.45)
    parts: dict[str, list] = {}

    def note(instrument: str, at: float, seconds: float, what: object, strength: float) -> None:
        parts.setdefault(instrument, []).append((at, seconds, what, strength))

    for i in range(14):  # a plucked bass walks while the socks come up
        note("pizzicato", 0.05 + 0.5 * i, 0.3, ("C2", "G2", "A2", "G2")[i % 4], 0.5)
    note("accordion", 0.0, 2.4, ["C4", "E4"], 0.4)
    note("accordion", 2.45, 4.5, ["D4", "G4"], 0.42)
    for i, what in enumerate(EIGHT[1:]):  # seven more socks
        note("celesta", 2.6 + 0.2 * i, 0.5, what, 0.45)
    note("strings", SEA[0], 3.4, ["A2", "E3", "C4"], 0.3)  # far below
    for at, what, long in ((7.4, "E4", 0.8), (8.35, "D4", 0.8), (9.3, "C4", 1.2)):
        note("clarinet", at, long, what, 0.36)
    note("pizzicato", SEA[1], 0.3, "C3", 0.6)
    for times in (ARMS, SLEEVES):
        for i, (at, what) in enumerate(zip(times, EIGHT, strict=True)):
            note("harp", at, 2.2 if times is SLEEVES and i == 7 else 0.6, what, 0.55 + 0.03 * i)
    note("strings", 14.3, 3.9, ["F3", "A3", "C4"], 0.3)  # off it comes
    note("clarinet", 14.6, 1.2, "A4", 0.34)
    note("strings", 16.5, 1.6, ["D3", "F3", "A3"], 0.32)  # night, and cold
    note("accordion", 18.1, 2.5, ["C4", "E4", "G4"], 0.5)  # eight warm sleeves
    for i in range(12):
        note("celesta", 20.7 + 0.5 * i, 0.6, ("E5", "G5", "A5", "G5")[i % 4], 0.3)
    for i in range(6):
        note("pizzicato", 20.7 + 1.0 * i, 0.3, ("C2", "G2")[i % 2], 0.45)
    note("accordion", 26.4, 1.05, ["E4", "G4", "C5"], 0.45)  # rings on past the last frame
    note("harp", 26.4, 1.05, ["C4", "G4"], 0.45)
    for instrument, notes in parts.items():
        band.play(instrument, notes, swell=0.25 if instrument in ("strings", "accordion") else 0.0)
    return band.render(SECONDS)


def things(sounds: Foley) -> np.ndarray:
    """Every recorded sound."""
    total = np.zeros((round(SECONDS * RATE), 2))

    def place(name: str, at: float, gain: float, pitch: float = 1.0, seconds: float | None = None,
              low: float = 0.0) -> None:
        lay(total, sounds(name, pitch, seconds, low=low), at, gain)

    air = sounds("opengameart/ocean_wave-1", 0.8, low=2500)
    above = np.zeros_like(total)
    stretch(above, air, 0.0, SECONDS, -28)
    clock = np.arange(len(total)) / RATE
    total += above * np.interp(clock, (SEA[0] - 0.1, SEA[0], SEA[1], SEA[1] + 0.1), (1, 0, 0, 1))[:, None]
    place("freesound/drip-2", 0.05, -12, 0.8, 0.5)  # the sock leaves the water
    place("freesound/drip-1", 0.6, -18, 0.9, 0.4)
    for k in range(4):  # seven more, in a hurry
        place(f"freesound/drip-{1 + k}", 2.55 + 0.36 * k, -16, 0.9 + 0.1 * k, 0.3)
    place("opengameart/ocean_wave-2", 4.55, -13, 1.3, 0.9, low=5000)  # the jumper
    place("rpg-audio/cloth1", 5.6, -14, 0.9, 0.6, low=4000)  # warm
    under = sounds("opengameart/ocean_wave-2", 0.6, low=500)
    stretch(total, under, SEA[0], SEA[1], -20)
    for k, at in enumerate((7.6, 8.7, 9.9)):
        place(f"freesound/drip-{2 + k}", at, -24, 0.55, 0.5, low=1500)
    place("opengameart/ocean_wave-2", 10.55, -15, 1.4, 0.7, low=5000)  # up it comes
    place("rpg-audio/cloth2", 14.35, -15, 0.8, 0.9, low=4000)  # off, slowly
    place("opengameart/breath-2", 16.9, -26, 0.8, 0.5, low=2500)  # a shiver
    place("rpg-audio/cloth3", 18.1, -13, 0.8, 0.7, low=3500)  # the sleeves close in
    place("freesound/drip-3", 22.3, -12, 0.7, 0.4)  # a boot
    place("opengameart/ocean_wave-2", 23.6, -18, 1.6, 0.5, low=4000)  # its owner
    place("impact-sounds/impactSoft_medium_001", 26.05, -17, 1.1, 0.25, low=3000)  # the boot's hat lands
    return total


def main(work: Path) -> None:
    """Write `V170.mp4`, with `voice.wav` and `bed.wav` for `scorecheck.py`."""
    work = work.resolve()
    home = open_film(work, SEAT, "V170", COMMIT, ["motion/V170", "read_aloud.py", "pause.py"])
    subprocess.run(["git", "-C", "/tmp/sprint", "archive", "-o", str(work / "say.tar"), COMMIT, "moody/sprint/tools"],
                   check=True)
    subprocess.run(["tar", "xf", "say.tar"], cwd=work, check=True)
    voice = speak(work, home)
    band = importlib.import_module("band")
    notes = fit(music(band), len(voice))
    notes *= 0.45 / np.abs(notes).max()
    count = band.Band(bpm=60, seed=1700, room=0.3, loose=0.2)
    count.play("harp", [(at, 2.0 if at == SLEEVES[-1] else 0.5, what, 0.6)
                        for times in (ARMS, SLEEVES) for at, what in zip(times, EIGHT, strict=True)])
    counted = fit(count.render(SECONDS), len(voice))
    # the count is what the story turns on, so it is heard over the line spoken at the same time
    makeroom.OVER = [(0.0, counted * 0.14 / np.abs(counted).max())]
    deliver(work, "V170", voice, notes + things(Foley(work)), ((17.35, -3.0),))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
