# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V167's sound: a bassoon for cold and a clarinet for warm, who quarrel until they sit in one chord.

    SPRINT_CLONE=/tmp/sprint /opt/moody-tools/bin/python v167.py <empty work folder>

The maker's lines are spoken again by their `read_aloud.py`. From the first second the cold one answers him and the
warm one her; they quarrel at the tub and again in the girl's hands. Once both sit in the water (`SAT`) they hold one
chord together, until a finger goes in (`FINGER`) and everything stops for the shiver. The referee's whistle is a
piccolo. Water, snow, and the door's wind are recordings. Needs what `v160.py` needs, and `band.py`'s instruments.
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
COMMIT = "f2c26845"
SECONDS = 28.43
LEAD = 4 / 30  # the draft's render starts its voice this late
SAT = 17.1
FINGER = 20.65
WHISTLE = 25.05
COLD, WARM = "bassoon", "clarinet"


def music(band_module) -> np.ndarray:
    """The score, in seconds of the film."""
    band = band_module.Band(bpm=60, seed=167, room=0.3, loose=0.55)
    parts: dict[str, list] = {}

    def note(instrument: str, at: float, seconds: float, what, strength: float) -> None:
        parts.setdefault(instrument, []).append((at, seconds, what, strength))

    def quarrel(start: float, turns: int, step: float, loud: float) -> None:
        for i in range(turns):
            cold = i % 2 == 0
            what = ("C3", "D3", "E3", "F3")[(i // 2) % 4] if cold else ("B4", "C#5", "D5", "E5")[(i // 2) % 4]
            note(COLD if cold else WARM, start + step * i, step * 0.7, what, loud + 0.02 * (i % 3))
            note("pizzicato", start + step * i, 0.25, "C2" if cold else "G2", loud * 0.8)

    note(COLD, 0.05, 0.7, "C3", 0.6)  # he is blown in
    note(WARM, 0.85, 0.6, "E5", 0.55)  # she is baking
    quarrel(1.8, 3, 0.45, 0.42)  # one tub
    quarrel(3.15, 6, 0.22, 0.6)  # too hot, too cold
    quarrel(4.45, 5, 0.45, 0.45)  # snow against kettle
    note(COLD, 6.9, 0.8, "B2", 0.35)  # nothing changes
    note(WARM, 6.9, 0.8, "F4", 0.3)
    for i, what in enumerate(("E5", "G5", "C6")):  # she waits
        note("celesta", 7.95 + 0.3 * i, 0.8, what, 0.35)
    note(COLD, 9.0, 0.9, "G2", 0.55)  # the hand in the snow
    note(WARM, 10.3, 0.7, "G5", 0.45)  # the hand round the cup
    note(COLD, 12.0, 0.5, "E3", 0.65)  # "Hot!" says the cold one
    note(WARM, 13.3, 0.5, "C5", 0.6)  # "Cold!" says the warm one
    quarrel(14.6, 6, 0.28, 0.4)
    for at, chord, loud in ((SAT, ("C3", "E4"), 0.45), (18.5, ("F3", "A4"), 0.38), (19.45, ("C3", "E4"), 0.32)):
        note(COLD, at, 1.2, chord[0], loud)
        note(WARM, at, 1.2, chord[1], loud)
        note("strings", at, 1.2, ["G3", "C4"], loud * 0.7)
    for i, what in enumerate(("C4", "E4", "G4", "C5", "E5", "G5")):
        note("harp", SAT + 0.08 * i, 1.4, what, 0.45)
    quarrel(22.0, 10, 0.3, 0.38)  # at home again
    note("piccolo", WHISTLE, 0.12, "D7", 0.7)
    note("piccolo", WHISTLE + 0.18, 0.4, "D7", 0.75)
    note(COLD, 26.3, 1.7, "C3", 0.45)  # and one chord again
    note(WARM, 26.34, 1.7, "E4", 0.45)
    note("accordion", 26.3, 1.7, ["G3", "C4"], 0.35)
    note("celesta", 27.5, 0.8, "C6", 0.35)
    for instrument, notes in parts.items():
        band.play(instrument, notes, swell=0.25 if instrument in ("strings", "accordion") else 0.0)
    return band.render(SECONDS)


def things(sounds: Foley) -> np.ndarray:
    """Every recorded sound."""
    total = np.zeros((round(SECONDS * RATE), 2))
    wind = sounds("opengameart/wind-1", low=2500)
    stretch(total, wind, 0.0, 1.6, -11)  # the door flies open
    lay(total, sounds("impact-sounds/impactWood_medium_000", 0.8, 0.35, low=3000), 0.0, -12)
    for k, at in enumerate((2.2, 2.45)):  # a finger each
        lay(total, sounds(f"freesound/drip-{1 + k}", 1.0, 0.3), at, -16)
    lay(total, sounds("impact-sounds/impactSoft_heavy_000", 1.2, 0.25, low=2000), 4.05, -13)  # hand to hand
    for k in range(3):  # snow
        lay(total, sounds(f"impact-sounds/footstep_snow_00{k}", 0.8, 0.35, low=4000), 4.75 + 0.28 * k, -15)
    for k in range(7):  # the kettle
        lay(total, sounds(f"freesound/drip-{1 + k % 4}", 1.1 + 0.1 * (k % 3), 0.25), 5.55 + 0.14 * k, -18)
    lay(total, sounds("impact-sounds/footstep_snow_003", 1.0, 0.3, low=3500), 9.0, -16)
    lay(total, sounds("impact-sounds/impactGlass_light_001", 0.8, 0.3, low=4000), 10.3, -22)  # the cup
    splash = sounds("opengameart/ocean_wave-2", 1.4, 0.55, low=4500)
    lay(total, splash, 11.0, -13)  # both hands go in
    for k in range(5):  # they splash each other
        lay(total, sounds(f"freesound/drip-{1 + k % 4}", 0.9 + 0.12 * (k % 3), 0.25), 14.65 + 0.3 * k, -17)
    lay(total, sounds("opengameart/ocean_wave-2", 1.1, 0.8, low=4000), 16.85, -12)  # in they climb
    lay(total, sounds("freesound/drip-3", 0.8, 0.4), FINGER, -8)  # one finger
    ticks = np.arange(len(total)) / RATE
    total *= np.interp(ticks, (FINGER + 0.35, FINGER + 0.45, 21.7, 21.8), (1, 0.15, 0.15, 1))[:, None]
    return total


def main(work: Path) -> None:
    """Write `V167.mp4`, with `voice.wav` and `bed.wav` for `scorecheck.py`."""
    work = work.resolve()
    home = open_film(work, SEAT, "V167", COMMIT, ["motion/V167", "read_aloud.py"])
    subprocess.run(["git", "-C", "/tmp/sprint", "archive", "-o", str(work / "say.tar"), COMMIT, "moody/sprint/tools"],
                   check=True)
    subprocess.run(["tar", "xf", "say.tar"], cwd=work, check=True)
    film = home / "motion/V167"
    subprocess.run([sys.executable, str(home / "read_aloud.py"), str(film / "script.txt"), "--out", str(work / "said"),
                    "--voice", (film / "voice-name").read_text().strip(), "--speed",
                    (film / "speed").read_text().strip(), "--gap", "0.14"], check=True, stdout=subprocess.DEVNULL)
    band = importlib.import_module("band")
    length = round(SECONDS * RATE)
    said = fit(np.concatenate([np.zeros((round(LEAD * RATE), 2)), band.read(work / "said.wav")]), length)
    voice = said * 0.6 / np.abs(said).max()
    notes = fit(music(band), length)
    ticks = np.arange(length) / RATE
    # the finger: everything stops, and only the shiver is left
    notes *= np.interp(ticks, (FINGER - 0.05, FINGER, 21.9, 22.0), (1, 0, 0, 1))[:, None]
    shiver = band.Band(bpm=60, seed=1670, loose=0.3, room=0.3)
    shiver.play("tremolo strings", [(FINGER + 0.05, 0.95, ["B5", "C6"], 0.55)])
    trembling = fit(shiver.render(SECONDS), length)
    makeroom.OVER = [(0.0, trembling * 0.12 / np.abs(trembling).max())]
    deliver(work, "V167", voice, notes * 0.45 / np.abs(notes).max() + things(Foley(work)),
            ((26.3, -4.0), (27.4, -4.0)))  # the last chord on the address


if __name__ == "__main__":
    main(Path(sys.argv[1]))
