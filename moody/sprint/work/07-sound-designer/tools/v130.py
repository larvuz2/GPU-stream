# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V130's sound: the maker's tiptoe and lines, with recordings for every synthesized effect of the draft.

    /opt/moody-tools/bin/python v130.py <empty work folder>

The maker's `music` is run as they wrote it and their lines are spoken again; their `effects`, made from noise and
sine waves, is left out with its night hiss. Each effect sits on the maker's own cue: a swoosh for a photo laid
down, a shaker for the scrape of the slide, a woodblock and a low tom for the click into register, two triangles
for the arm found, a whistle's short notes for the chicks, and a cabasa for the broom. A plucked chord ends it.
"""

from __future__ import annotations

import importlib
import importlib.util
import sys
from pathlib import Path

import numpy as np
import soundfile

from finalmix import RATE, deliver, fit, open_film, speak
from struck import strike

COMMIT = "aef0e48f"


def effects(band, cue: dict, count: int) -> np.ndarray:
    """The recordings, each on the maker's cue."""
    total = np.zeros((count, 2))

    def swoosh(at: float, seconds: float, pitch: float, gain: float) -> None:
        sound = band.hit("perc_swoosh", pitch, seconds)
        # the draft's swishes swell to the middle of their length, and so does a recorded one
        band.place(total, sound, at + seconds / 2 - np.abs(sound).max(1).argmax() / RATE, gain)

    swoosh(cue["photos"], 0.45, 1.3, -20)
    swoosh(cue["second"], 0.45, 1.2, -20)
    swoosh(cue["lay"], 1.3, 0.6, -21)
    scrape = strike(band, "shaker", 0.7, 0.2)
    for index, at in enumerate(np.arange(cue["slide"], cue["click"] - 0.1, 0.22)):
        band.place(total, scrape, at, -25 - 2 * (index % 2))
    band.place(total, strike(band, "low woodblock", 0.7, 0.3), cue["click"], -11)
    band.place(total, band.hit("drum_tom_lo_soft", 0.7, 0.6), cue["click"], -13)
    for at, pitch in ((cue["found"] + 0.3, 1.0), (cue["found"] + 1.2, 1.25)):
        band.place(total, strike(band, "triangle", pitch, 0.5), at, -22)
    band.INSTRUMENTS["whistle"] = 78
    chicks = band.Band(bpm=60, seed=130, room=0.2, loose=0.3)
    chicks.play("whistle", [(at, 0.07, note, 0.5) for at, note in zip((0.55, 0.8, 1.6, 1.75, 2.1), ("F7", "G7", "A7", "G7", "B6"))])
    band.place(total, band.level(chicks.render(3.0), -34), cue["nest"])
    broom = strike(band, "cabasa", 0.6, 0.3)
    for i in range(9):
        band.place(total, broom, cue["sweep"] + 1.05 + i * 0.52, -22)
    for i in range(6):
        band.place(total, broom, cue["cta"] + 0.25 + i * 1.04, -28)
    # the tune stops short of the end; one plucked chord closes the film after the address is said
    close = band.Band(bpm=60, seed=130, room=0.4)
    close.play("pizzicato", [(0.05, 0.6, ["D3", "A3", "D4"], 0.5)])
    band.place(total, band.level(close.render(0.9), -30), cue["end"] - 0.95)
    return total


def main(work: Path) -> None:
    """Write `V130.mp4`, with `voice.wav` and `bed.wav` for `scorecheck.py`."""
    work = work.resolve()
    home = open_film(work, "06-demo-maker", "V130", COMMIT, ["src/statue"])
    band = importlib.import_module("band")
    spec = importlib.util.spec_from_file_location("v130_film", home / "src/statue/film.py")
    film = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(film)
    count = round(film.T["end"] * RATE)
    film.music(work)
    music = fit(soundfile.read(work / "music.wav", always_2d=True)[0], count)
    voice = fit(speak(work, film.LINES, "af_heart", 1.05), count)
    deliver(work, "V130", voice, music * 0.45 + effects(band, film.T, count))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
