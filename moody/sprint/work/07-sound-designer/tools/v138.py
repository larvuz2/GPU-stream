# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V138's sound: music that goes out each time the sun does, over a recorded sea, with two voices for one call.

    /opt/moody-tools/bin/python v138.py <empty work folder>

The maker's lines are spoken by their `speak`. Both calls of "Again!" are replaced by one take, so the two are one
melody: shifted up for the girl, and shifted down, slowed, and shaken for the grandmother. `LIT` holds the seconds the
sun is on the picture, read off its pixels, and the lullaby sounds only inside them, quieter as the sliver shrinks; the
lamp takes over at the end with a music box. The sea is the soundfont's shore, the thumps are struck toms, the door
is the recorded door and two woodblock knocks, and the tuba, a player in the tower and not part of the lullaby, plays one
wrong note under the weight and stops with the light.
"""

from __future__ import annotations

import importlib
import importlib.util
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile
from pedalboard import Pedalboard, PitchShift, time_stretch

import makeroom
from finalmix import RATE, deliver, fit, open_film
from shore import surf
from struck import strike

SEAT = "03-shader-artist"
COMMIT = "4d337c13"
SECONDS = 30.0
LIT = ((0.0, 0.6), (2.2, 9.0), (10.7, 13.2), (15.1, 16.6), (18.3, 22.1), (23.7, 25.45))
"""The sun is on the picture from the first second of each pair to the second."""
CALLS = (0.65, 22.65)


def calls(work: Path) -> tuple[np.ndarray, np.ndarray]:
    """One take of "Again!" as the girl and as the grandmother, each peaking at 0.6."""
    (work / "call.txt").write_text("Again!\n", encoding="utf-8")
    subprocess.run([sys.executable, work / "read_aloud.py", work / "call.txt", "--out", work / "call", "--voice",
                    "af_heart"], check=True, capture_output=True)
    take, rate = soundfile.read(work / "call.wav")
    take = np.interp(np.arange(round(len(take) * RATE / rate)) / RATE, np.arange(len(take)) / rate, take)
    loud = np.flatnonzero(np.abs(take) > 0.02 * np.abs(take).max())
    take = take[max(0, loud[0] - 480) : loud[-1] + 2400].astype(np.float32)[None]
    young = Pedalboard([PitchShift(5)])(take, RATE)[0]
    old = time_stretch(take, RATE, stretch_factor=0.82, pitch_shift_in_semitones=-4)[0]
    clock = np.arange(len(old)) / RATE
    old = old * (1 - 0.3 * (0.5 - 0.5 * np.cos(2 * np.pi * 6.5 * clock)))
    return tuple(np.repeat(0.6 * v[:, None] / np.abs(v).max(), 2, axis=1) for v in (young, old))


def light(clock: np.ndarray) -> np.ndarray:
    """How loud the lullaby is allowed to be: by the sun's height inside each of `LIT`, and nothing outside."""
    total = np.zeros_like(clock)
    for start, end in LIT:
        inside = (clock >= start) & (clock < end)
        through = (clock[inside] - start) / (end - start)
        total[inside] = 0.45 + 0.55 * np.sin(np.pi * (0.25 + 0.7 * through))
    # the lamp's own light, from when it starts to turn
    total[clock >= 26.2] = 1.0
    ramp = RATE // 8
    return np.convolve(total, np.ones(ramp) / ramp, mode="same")


def lullaby(band) -> np.ndarray:
    """Strings, a harp up as the sun comes back, a tune that climbs a step with each row, and a music box."""
    player = band.Band(bpm=60, seed=138, loose=0.6, room=0.5)
    for start, end, chord in ((0.0, 0.8, ["D3", "A3", "F#4"]), (2.2, 9.0, ["G3", "B3", "D4"]), (10.7, 13.2, ["E3", "G3", "B3"]),
                              (15.1, 16.6, ["F3", "A3", "C4"]), (18.3, 22.1, ["G3", "B3", "D4"]),
                              (23.7, 25.5, ["C3", "G3", "C4", "E4"]), (26.2, 29.9, ["C3", "E3", "G3"])):
        player.play("slow strings", [(start, end - start, chord, 0.34)], swell=0.4)
    for at, notes in ((2.3, ("D4", "F#4", "A4", "D5")), (11.2, ("E4", "G4", "B4", "E5")), (15.15, ("F4", "A4", "C5", "F5")),
                      (18.35, ("G4", "B4", "D5", "G5")), (19.6, ("A4", "C5", "E5", "A5")), (23.75, ("C5", "E5", "G5", "C6"))):
        player.play("harp", [(at + 0.14 * i, 1.4, note, 0.5) for i, note in enumerate(notes)], pan=-0.2)
    tune = ((0.02, "A4"), (0.3, "D5"), (3.2, "B4"), (4.0, "D5"), (4.8, "G5"), (5.8, "D5"), (6.8, "B4"), (7.8, "A4"),
            (11.9, "E5"), (12.5, "G5"), (15.8, "F5"), (19.0, "D5"), (19.9, "G5"), (20.8, "B5"), (24.3, "C6"))
    player.play("clarinet", [(at, 0.6, note, 0.4) for at, note in tune], pan=0.2)
    player.play("music box", [(at, 1.0, note, 0.45) for at, note in ((26.3, "C6"), (27.0, "G5"), (27.7, "E6"), (28.5, "G5"),
                                                                     (29.2, "C6"))], pan=0.2)
    return fit(player.render(SECONDS), round(SECONDS * RATE))


def things(band) -> np.ndarray:
    """What is seen: the sea, the rows getting under, the locked door, the tuba, the clap, and the lamp."""
    count = round(SECONDS * RATE)
    total = np.zeros((count, 2))
    place = band.place
    clock = np.arange(count) / RATE
    total += 0.022 * fit(surf(band, SECONDS, 1381), count) * np.minimum(1.0, 0.6 + clock)[:, None]

    under = strike(band, "low tom", 0.65, 0.45)
    for at in (2.9, 10.75, 14.75, 17.95, 19.15, 23.4):
        place(total, under, at, -12)
    knock = strike(band, "low woodblock", 0.7, 0.15)
    place(total, band.hit("perc_door", 0.9, 0.7), 5.85, -17)
    for at in (6.3, 6.55):
        place(total, knock, at, -18)

    tuba = band.Band(bpm=60, seed=1382, room=0.3, loose=0.4)
    # the F sharp is the note that goes wrong under the weight
    tuba.play("tuba", [(at, 0.34, note, 0.6) for at, note in (
        (14.0, "F2"), (14.5, "C2"), (15.0, "F#2"), (15.55, "C2"), (16.0, "F2"), (19.0, "G2"), (19.5, "D2"),
        (20.0, "G2"), (20.5, "D2"), (21.0, "G2"), (21.5, "B1"))], pan=0.3)
    horn = fit(tuba.render(SECONDS), count)
    total += 0.16 * horn / np.abs(horn).max()

    place(total, strike(band, "clap", 1.0, 0.2), 25.4, -18)
    place(total, band.hit("perc_bell", 0.8, 1.2), 26.2, -22)
    return total


def main(work: Path) -> None:
    """Write `V138.mp4`, with `voice.wav` and `bed.wav` for `scorecheck.py`."""
    work = work.resolve()
    home = open_film(work, SEAT, "V138", COMMIT, ["v138"])
    spec = importlib.util.spec_from_file_location("v138_make", home / "v138/make.py")
    maker = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(maker)
    maker.CLONE = "/tmp/sprint"
    # their two calls are left out here and laid from one take below
    maker.LINES = tuple(line for line in maker.LINES if line[1] != "Again!")
    count = round(SECONDS * RATE)
    band = importlib.import_module("band")
    spoken = maker.speak(work)
    voice = np.repeat(0.6 * spoken[:, None] / np.abs(spoken).max(), 2, axis=1)
    voice = fit(voice, count)
    for at, call in zip(CALLS, calls(work)):
        band.place(voice, call, at)
    clock = np.arange(count) / RATE
    bed = 0.6 * lullaby(band) * light(clock)[:, None] + things(band)
    makeroom.TARGET, makeroom.CEILING = -13.6, 0.72
    deliver(work, "V138", voice, bed, dips=((29.3, -7.0),))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
