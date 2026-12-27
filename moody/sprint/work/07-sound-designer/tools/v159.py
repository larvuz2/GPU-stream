# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V159's sound: seven notes for the seven shapes, each a little less bassoon and a little more clarinet.

    /opt/moody-tools/bin/python v159.py <empty work folder>

The maker's tune is kept where it follows the story, played from their own `play`. `SEVEN` sounds as the row stands,
and again one note at a time as the flower travels (`HANDS`). Nothing sounds in the breath before the click
(`QUIET`). Needs fluidsynth and the FluidR3 soundfont.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import numpy as np
from finalmix import RATE, deliver, fit, open_film, speak
from foley import Foley
from v139 import lay

SEAT = "06-demo-maker"
COMMIT = "9a1f1960"
SECONDS = 30.0
QUIET = (7.3, 7.6)
SEVEN = (58, 60, 62, 63, 65, 67, 69)
HANDS = (12.55, 13.05, 13.95, 14.85, 15.75, 16.65, 17.55)
"""When the flower leaves the round one, then reaches each of the six after him."""


def music(maker, work: Path) -> np.ndarray:
    """The two voices, the row, the flower's journey, and the portrait."""
    T = maker.T
    low = [(0.05 + i * 0.12, 41 + i * 2, 84, 0.12) for i in range(7)] + [(1.5 + i * 0.75, (46, 41, 43, 45)[i % 4], 66, 0.4)
                                                                         for i in range(6)]
    high = [(0.62, 81, 96, 0.3)] + [(3.0 + i * 0.5, 70 + i, 60, 0.45) for i in range(5)]
    climb = [(T["five"] + i * 0.24, SEVEN[i + 1], 90, 0.35) for i in range(5)]
    born = [(T["page"] + 0.1 + i * 0.2, SEVEN[i + 1] + 12, 62, 0.3) for i in range(5)]
    row = [(11.15 + i * 0.16, key, 86, 0.4) for i, key in enumerate(SEVEN)]
    travel = [(at, key, 88, 0.75) for at, key in zip(HANDS, SEVEN)]
    for i, (at, key, loud, held) in [*enumerate(row), *enumerate(travel)]:
        # the seventh is all clarinet and the first all bassoon
        if i < 6:
            low.append((at, key, round(loud * (1 - i / 7)), held))
        if i > 0:
            high.append((at, key, round(loud * (0.3 + 0.7 * i / 6)), held))
    away = [(T["leave"] + 1.1 + i * 0.3, 77 - i * 2, 62, 0.25) for i in range(8)]
    home = [(T["portrait"] + i * 0.48, (70, 74, 77, 82, 81, 77, 79, 74, 75, 79, 82, 81, 77, 72, 70, 74)[i], 58, 0.6)
            for i in range(16)]
    bass = [(T["pass"] + i * 0.9, (46, 51, 53, 46)[i % 4], 50, 0.5) for i in range(11)]
    return (maker.play(work, "bassoon", 70, low) + maker.play(work, "clarinet", 71, high + away)
            + maker.play(work, "marimba", 12, climb + born + travel) + maker.play(work, "pizz", 45, bass)
            + maker.play(work, "celesta", 8, home)
            # the circle stretching into the square, before there are any steps
            + maker.play(work, "harp", 46, [(T["click"] + 0.1 + i * 0.11, key, 56, 0.6) for i, key in enumerate(SEVEN)]))


def things(maker, sounds: Foley) -> np.ndarray:
    """Every recorded sound that is not a note."""
    T = maker.T
    total = np.zeros((round(SECONDS * RATE), 2))
    lay(total, sounds("rpg-audio/cloth1", 1.2, 0.4, low=3500), 0.5, -16)  # she starts
    for k in range(7):  # he rolls in
        lay(total, sounds(f"impact-sounds/footstep_carpet_00{k % 5}", 1.3, 0.15, low=2500), 0.08 + 0.12 * k, -22)
    lay(total, sounds("ui-audio/mouseclick1"), T["click"], -9)
    for k in range(5):  # the five hop in
        lay(total, sounds(f"impact-sounds/footstep_carpet_00{k}", 1.1, 0.2, low=2500), T["page"] + 0.1 + 0.2 * k, -18)
    for k, at in enumerate((18.5, 18.85, 19.2)):  # hats tipped
        lay(total, sounds(f"rpg-audio/cloth{2 + k}", 1.3, 0.25, low=3500), at, -19)
    for k in range(9):  # and off they go
        lay(total, sounds(f"impact-sounds/footstep_carpet_00{k % 5}", 1.4, 0.12, low=2500),
            T["leave"] + 1.1 + 0.22 * k, -24 - k * 0.6)
    lay(total, sounds("impact-sounds/impactWood_light_000", 0.8, 0.3, low=3000), T["portrait"], -15)  # the frame
    return total


def main(work: Path) -> None:
    """Write `V159.mp4`, with `voice.wav` and `bed.wav` for `scorecheck.py`."""
    work = work.resolve()
    home = open_film(work, SEAT, "V159", COMMIT, ["src/blend"])
    spec = importlib.util.spec_from_file_location("v159_film", home / "src/blend/film.py")
    maker = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(maker)

    length = round(SECONDS * RATE)
    notes = fit(music(maker, work), length)
    voice = fit(speak(work, [line for line in maker.LINES if line[1]], "bf_emma", 1.05), length)
    bed = notes * 0.4 / np.abs(notes).max() + things(maker, Foley(work))
    clock = np.arange(length) / RATE
    bed *= np.interp(clock, (QUIET[0] - 0.1, QUIET[0], QUIET[1] - 0.03, QUIET[1]), (1, 0, 0, 1))[:, None]
    deliver(work, "V159", voice, bed)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
