# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V164's sound: a supper waltz that stops at the edge of the sea, one note for the step up, and one clink for two.

    SPRINT_CLONE=/tmp/sprint /opt/moody-tools/bin/python v164.py <empty work folder>

The maker's lines are spoken again by their `read_aloud.py`. While the ring runs out (`EMPTY`) there is only wind and
water, with one thinner sound at each number. The step up is one harp note, and the same note sounds each time the
step is laid down toward land (`LAID`). The glass and the can meet in one clink (`TOAST`), with the music held. The
accordion is hers and the celesta is the light's, as in the maker's draft. Plates, glass, tin, clock, cloth, wind,
and water are recordings. Needs what `v160.py` needs, and `band.py`'s instruments.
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
COMMIT = "37e904ef"
SECONDS = 28.77
EMPTY = (1.2, 6.9)
NUMBERS = ((1.8, "clarinet", "C4", 0.45, 1.1), (3.6, "clarinet", "G4", 0.33, 0.9), (6.2, "harp", "D6", 0.3, 1.0))
UP = 10.45
LAID = (12.23, 12.43, 12.57, 12.70, 12.83, 13.00, 13.15)
TOAST = 21.12
LEAD = 4 / 30  # the draft's render starts its voice this late


def music(band_module) -> np.ndarray:
    """The score, in seconds of the film."""
    band = band_module.Band(bpm=60, seed=164, room=0.4, loose=0.6)
    parts: dict[str, list] = {}

    def note(instrument: str, at: float, seconds: float, what, strength: float) -> None:
        parts.setdefault(instrument, []).append((at, seconds, what, strength))

    chords = (["E3", "G3", "C4"], ["F3", "A3", "C4"], ["D3", "G3", "B3"], ["E3", "G3", "C4"])
    bass = ("C2", "F2", "G2", "C2")

    def waltz(start: float, bars: int, loud: float) -> None:
        for i in range(bars):
            note("pizzicato", start + 1.2 * i, 0.4, bass[i % 4], loud)
            for k in (1, 2):
                note("accordion", start + 1.2 * i + 0.4 * k, 0.28, chords[i % 4], loud * (0.75 if k == 1 else 0.6))

    waltz(0.0, 1, 0.65)
    for at, instrument, what, strength, long in NUMBERS:
        note(instrument, at, long, what, strength)
    waltz(7.0, 1, 0.45)  # the second plate
    for i, what in enumerate(("C6", "E6", "G6", "B6")):  # the light goes over
        note("celesta", 8.45 + 0.27 * i, 0.8, what, 0.5 - 0.05 * i)
    note("strings", 9.6, 4.0, ["C3", "G3", "E4"], 0.28)  # the chart, held
    note("celesta", 13.8, 1.2, "E6", 0.3)  # his window
    for i, what in enumerate(("C4", "E4", "G4", "C5", "E5", "G5")):  # she waves
        note("harp", 15.2 + 0.07 * i, 1.0, what, 0.55)
    note("accordion", 15.25, 0.7, ["C4", "E4", "G4"], 0.55)
    note("celesta", 16.0, 0.8, "B5", 0.3)  # and he is gone
    waltz(17.82, 2, 0.55)  # soup, fish, cake
    note("accordion", 21.45, 0.6, ["F3", "A3", "C4"], 0.35)
    waltz(22.2, 4, 0.5)
    note("celesta", 25.4, 0.8, "G5", 0.4)  # the sail
    note("celesta", 25.75, 1.0, "C6", 0.45)
    note("accordion", 27.0, 1.5, ["C3", "E3", "G3", "C4"], 0.45)
    note("celesta", 27.05, 1.6, "E6", 0.35)
    note("pizzicato", 27.0, 0.6, "C2", 0.5)
    for instrument, notes in parts.items():
        band.play(instrument, notes, swell=0.25 if instrument == "strings" else 0.0)
    return band.render(SECONDS)


def things(sounds: Foley) -> np.ndarray:
    """Every recorded sound but the clink."""
    total = np.zeros((round(SECONDS * RATE), 2))
    sea = sounds("opengameart/ocean_wave-2", 0.9, low=3500)
    wind = sounds("opengameart/wind-1", low=2000)
    lay(total, sea[: round(1.6 * RATE)] * np.linspace(1, 0.1, min(len(sea), round(1.6 * RATE)))[:, None], 0.0, -12)
    stretch(total, wind, EMPTY[0], EMPTY[1] + 0.2, -19)
    stretch(total, sea, EMPTY[0], EMPTY[1] + 0.2, -22)
    stretch(total, wind, 8.3, SECONDS, -30)  # the night
    stretch(total, sea, 9.6, 13.7, -28)
    lay(total, sounds("impact-sounds/impactPlate_light_000", 1.0, 0.45), 7.42, -17)  # two plates
    lay(total, sounds("impact-sounds/impactPlate_light_001", 0.94, 0.45), 7.74, -16)
    for k, at in enumerate((14.05, 14.6)):  # his fork in the can
        lay(total, sounds(f"impact-sounds/impactTin_medium_00{k}", 1.1, 0.2, low=5000), at, -23)
    for k in range(5):  # the oven clock runs on
        lay(total, sounds("opengameart/clock_tick-1", 1.0, 0.15), 16.82 + 0.19 * k, -15)
    for k, at in enumerate((18.4, 19.27, 20.02)):  # a glass for each course
        lay(total, sounds(f"impact-sounds/impactGlass_light_00{k}", 1.0 - 0.06 * k, 0.5), at, -23)
    lay(total, sounds("rpg-audio/cloth3", 0.8, 0.7, low=4000), 25.25, -15)  # the sail unfurls
    return total


def over(band_module, sounds: Foley) -> list[tuple[float, np.ndarray]]:
    """The strikes the picture turns on, laid over the finished balance: the step's note and the clink."""
    band = band_module.Band(bpm=60, seed=1640, loose=0.0, room=0.3)
    band.play("harp", [(at, 0.6, "D6", 0.6) for at in (UP, *LAID)])
    steps = band.render(SECONDS)
    steps *= 0.15 / np.abs(steps).max()
    clink = sounds("impact-sounds/impactGlass_light_003", 1.0, 0.7) * 0.22
    tin = sounds("impact-sounds/impactTin_medium_002", 1.3, 0.25, low=6000) * 0.08
    clink[: len(tin)] += tin
    return [(0.0, steps), (TOAST, clink)]


def main(work: Path) -> None:
    """Write `V164.mp4`, with `voice.wav` and `bed.wav` for `scorecheck.py`."""
    work = work.resolve()
    home = open_film(work, SEAT, "V164", COMMIT, ["motion/V164", "read_aloud.py"])
    subprocess.run(["git", "-C", "/tmp/sprint", "archive", "-o", str(work / "say.tar"), COMMIT, "moody/sprint/tools"],
                   check=True)
    subprocess.run(["tar", "xf", "say.tar"], cwd=work, check=True)
    film = home / "motion/V164"
    subprocess.run([sys.executable, str(home / "read_aloud.py"), str(film / "script.txt"), "--out", str(work / "said"),
                    "--voice", (film / "voice-name").read_text().strip(), "--speed",
                    (film / "speed").read_text().strip(), "--gap", "0.14"], check=True, stdout=subprocess.DEVNULL)
    band = importlib.import_module("band")
    length = round(SECONDS * RATE)
    spoken = band.read(work / "said.wav")
    said = fit(np.concatenate([np.zeros((round(LEAD * RATE), 2)), spoken]), length)
    voice = said * 0.6 / np.abs(said).max()
    sounds = Foley(work)
    notes = fit(music(band), length)
    makeroom.OVER = [(at, sound[:length]) for at, sound in over(band, sounds)]
    deliver(work, "V164", voice, notes * 0.45 / np.abs(notes).max() + things(sounds),
            ((25.7, -4.0), (27.0, -5.0), (27.5, -3.0)))  # celesta and the last chord on the closing lines


if __name__ == "__main__":
    main(Path(sys.argv[1]))
