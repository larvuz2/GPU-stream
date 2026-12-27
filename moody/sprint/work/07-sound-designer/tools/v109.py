# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V109's sound: the maker's voice, with a little kitchen waltz and recorded objects in place of the synthesized draft.

    /opt/moody-tools/bin/python v109.py <empty work folder>

A felt piano and an upright bass walk in F, and a vibraphone takes the tune. The seconds are the maker's `events`:
the spoon rings as it swings in, air rushes at each turn, and a harp climbs while the fingertip comes closer. The
band stops just before 13.35 s, so that the fingertip standing up is heard: a triangle, a low drum, and the whole
band on one chord. Seen from the side, a note sounds as each ray sets out, meets the metal, and crosses, and the
two paper faces get a low and a high pluck.
"""

from __future__ import annotations

import importlib
import importlib.util
import os
import sys
from pathlib import Path

import numpy as np
import soundfile

from finalmix import RATE, deliver, fit, open_film
from struck import strike

COMMIT = "9d30a23d"
BPM = 90
SECONDS = 30.0
UP = 13.35


def waltz(band) -> np.ndarray:
    """The tune, in seconds rather than bars where the picture needs it."""
    players = band.Band(bpm=60, seed=109, room=0.35)
    bar = 3 * 60 / BPM
    chords = [("F2", ["A3", "C4", "F4"]), ("C2", ["G3", "A#3", "E4"]), ("D2", ["A3", "D4", "F4"]), ("A#1", ["A#3", "D4", "F4"])]
    tune = [["A5", "C6"], ["G5", "A#5"], ["F5", "A5"], ["D5", "F5"]]
    bass, keys, bright = [], [], []
    for number in range(int(SECONDS / bar)):
        at = number * bar
        root, chord = chords[number % 4]
        # nothing from the breath before the fingertip stands up until it has been heard, nor over the side view
        if 11.6 < at + bar / 2 < 16.0:
            continue
        thin = 16.0 <= at < 23.4
        bass.append((at, 0.6, root, 0.3 if thin else 0.5))
        if not thin:
            keys += [(at + bar / 3, 0.4, chord, 0.32), (at + 2 * bar / 3, 0.4, chord, 0.25)]
            bright += [(at, 0.9, tune[number % 4][0], 0.4), (at + bar / 2, 0.8, tune[number % 4][1], 0.32)]
    climb = ["C3", "E3", "G3", "A#3", "C4", "E4", "G4", "A#4", "C5", "E5", "G5", "A#5"]
    players.play("harp", [(11.2 + i * 0.16, 0.6, note, 0.3 + 0.035 * i) for i, note in enumerate(climb)], gain=-2)
    players.play("felt piano", keys + [(UP, 2.0, ["F3", "C4", "F4", "A4", "C5"], 0.75), (14.6, 1.2, ["A#3", "D4", "F4"], 0.35)], gain=-2, pan=0.2)
    players.play("upright bass", bass + [(UP, 1.8, "F1", 0.7), (29.0, 0.9, "F2", 0.3)])
    # the rays set out at 16.5 and 16.65 s, meet the metal at 17.6 s, and cross at 18.6 s
    rays = [(16.5, 0.9, "C5", 0.4), (16.65, 0.9, "A4", 0.4), (17.6, 0.9, "E5", 0.45), (17.75, 0.9, "C5", 0.4),
            (18.6, 2.0, ["F5", "A5", "C6"], 0.55)]
    players.play("vibraphone", bright + rays + [(UP, 2.0, ["F5", "A5", "C6", "F6"], 0.8), (29.0, 1.0, ["A5", "C6", "F6"], 0.25)], gain=-3, pan=-0.2)
    players.play("pizzicato", [(20.1, 0.5, ["D3", "F3"], 0.65), (21.8, 0.5, ["A4", "C5"], 0.7)], gain=-1)
    return players.render(SECONDS)


def main(work: Path) -> None:
    """Write `V109.mp4`, with `voice.wav` and `bed.wav` for `scorecheck.py`."""
    work = work.resolve()
    home = open_film(work, "03-shader-artist", "V109", COMMIT, ["v109"])
    band = importlib.import_module("band")
    os.environ["SPRINT_CLONE"] = "/tmp/sprint"
    spec = importlib.util.spec_from_file_location("v109_make", home / "v109/make.py")
    make = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(make)
    count = round(SECONDS * RATE)
    said = make.speak(work)[0]
    voice = fit(np.repeat(said[:, None], 2, axis=1) * 0.6 / np.abs(said).max(), count)

    effects = np.zeros((count, 2))

    def put(sound: np.ndarray, at: float, gain: float) -> None:
        band.place(effects, sound, at, gain)

    put(band.hit("perc_bell", 1.5, 1.4), 0.02, -18)
    for at in (3.75, 7.35, 16.25, 23.6):
        rush = band.hit("perc_swoosh", 1.0, 0.7)
        # the rush is loudest where the spoon is edge on, so it starts as much earlier as its peak is late
        put(rush, at - np.argmax(np.abs(rush).max(1)) / RATE, -14)
    put(strike(band, "low woodblock", 0.8, 0.12), 9.8, -17)
    put(strike(band, "triangle", 1.0, 1.6), UP, -9)
    put(strike(band, "low tom", 0.7, 0.8), UP, -11)
    for at in (13.75, 14.15):
        put(strike(band, "high woodblock", 0.8, 0.1), at, -19)
    put(strike(band, "triangle", 1.25, 1.2), 18.6, -15)
    put(strike(band, "high woodblock", 1.0, 0.1), 25.45, -18)

    deliver(work, "V109", voice, fit(waltz(band), count) * 0.45 + effects)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
