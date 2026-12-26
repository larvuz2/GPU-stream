# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V59's final sound: a price on a card, a pencil sketch waiting over it, and five drawn seconds after the press.

    /opt/moody-tools/bin/python v59.py FOLDER DRAFT.mp4 OUT.mp4

`FOLDER` holds the maker's `sound.py`, whose `v59` lines and times are read without running it, and the Scout's
`read_aloud.py`, so the voice is the draft's. The times follow `src/price/stage59.html`: the first second shows
what the press buys, the length is cut at 3.8 s, the press is at 6.9 s, the film fills the screen from 7.3, the
knocks fall at 9.15, 9.6, and 10.05, the lamp lights at 11.1, and the end card arrives at 13.3. The film opens on
the lamp's warm chord and the sea, which drain away with the color; until the press there is only a held,
unresolved tune, a pencil, and small steps; the press opens it all again.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import synth
from mix import finish, under
from pedalboard import HighpassFilter
from synth import RATE, hz
from v56 import lines
from v57 import noise, wood

LENGTH = 16.0
DRAIN, CUT, PRESS, FILM, LAMP, DONE = 1.0, 3.8, 6.9, 7.3, 11.1, 13.3


def main() -> None:
    """Speak the voice, build the rest around it, and put both on the picture."""
    folder, video, out = (Path(a).resolve() for a in sys.argv[1:4])
    sys.path.insert(0, str(folder))
    import read_aloud
    from kokoro_onnx import Kokoro

    kokoro = Kokoro(str(read_aloud.timed_model()), str(read_aloud.MODEL / "voices-v1.0.bin"))
    spoken, music, marks = (np.zeros((round(LENGTH * RATE), 2)) for _ in range(3))
    for at, line in lines(folder / "sound.py", "v59"):
        audio, _ = read_aloud.speak(kokoro, [line], "af_heart", 1.05, 0.0, "en-us", 1)
        loud = np.nonzero(np.abs(audio) > 0.01)[0]
        audio = audio[loud[0] : loud[-1] + 1]
        times = np.arange(round(len(audio) / read_aloud.RATE * RATE)) / RATE
        synth.place(spoken, synth.stereo(np.interp(times, np.arange(len(audio)) / read_aloud.RATE, audio)), at)
    spoken = synth.filtered(spoken, HighpassFilter(75))
    spoken *= 0.6 / np.max(np.abs(spoken))

    # Before the press: a question asked over and over, never answered.
    asking = ("E4", "A4", "B4", "A4", "C4", "A4", "B4", "A4")
    for i, at in enumerate(np.arange(DRAIN + 0.2, PRESS - 0.3, 0.36)):
        synth.place(music, synth.pluck(hz(asking[i % 8]), 0.9, -0.25 + 0.07 * (i % 8), 100 + i % 8), float(at), 0.28)
        if i % 4 == 0:
            synth.place(music, synth.pluck(hz("A2"), 1.4, 0.0, 110), float(at), 0.4)
    # What it buys, for one second: the lamp's chord, which sags as the color drains.
    for note in ("C3", "G3", "E4", "B4"):
        synth.place(music, synth.pad(hz(note), DRAIN + 0.5, 0.02, 0.6, 1600), 0.0, 0.16)
    synth.place(marks, synth.bell(hz("E5"), 1.4), 0.0, 0.3)
    synth.place(marks, synth.bell(hz("B5"), 1.4, 0.3), 0.06, 0.2)
    synth.place(marks, synth.whoosh(0.6, 140), DRAIN - 0.25, 0.35)
    # The press opens it: a full chord, a waltzing figure, warmth at the lamp, and home on the end card.
    for note in ("F2", "C3", "A3", "E4"):
        synth.place(music, synth.pad(hz(note), LAMP - FILM + 0.4, 0.12, 0.6, 1800), FILM, 0.17)
    for note in ("C2", "G2", "E3", "B3"):
        synth.place(music, synth.pad(hz(note), DONE - LAMP + 0.4, 0.3, 0.6, 1500), LAMP, 0.17)
    for note in ("A2", "E3", "C4", "E4"):
        synth.place(music, synth.pad(hz(note), LENGTH - DONE, 0.15, 0.9, 1900), DONE, 0.15)
    rising = ("F4", "A4", "C5", "E5", "A5", "E5", "C5", "A4")
    for i, at in enumerate(np.arange(FILM, DONE - 0.2, 0.25)):
        synth.place(music, synth.pluck(hz(rising[i % 8]), 0.9, 0.3 * (-1) ** i, 120 + i % 8), float(at), 0.2)
    for i, note in enumerate(("A4", "C5", "E5", "A5")):
        synth.place(music, synth.bell(hz(note), 2.6, -0.4 + 0.27 * i), DONE + 0.1 * i, 0.25)

    # The card: the pencil, the walk, the two presses of the menu, the price falling, and the button.
    synth.place(marks, synth.boom(90, 0.5, 120), 0.0, 0.4)
    for i, at in enumerate(np.arange(DRAIN, PRESS - 1.0, 0.52)):
        synth.place(marks, noise(0.06, 150, 900, 130 + i) * np.exp(-synth.seconds(0.06) / 0.018)[:, None], float(at), 0.22)
    for i, at in enumerate(np.arange(DRAIN + 0.1, PRESS - 0.4, 0.9)):
        stroke = noise(0.28, 2500, 6500, 160 + i) * (np.sin(np.pi * synth.seconds(0.28) / 0.28) ** 2)[:, None]
        synth.place(marks, stroke, float(at), 0.07)
    synth.place(marks, synth.tick(180), 3.2, 1.0)
    synth.place(marks, synth.tick(181), CUT, 1.0)
    for i, note in enumerate(("E6", "C6", "A5")):
        synth.place(marks, synth.bell(hz(note), 0.6, 0.2), CUT + 0.05 + 0.08 * i, 0.22)
    synth.place(marks, wood(0.7, 182), PRESS, 0.8)
    synth.place(marks, synth.bell(hz("A5"), 1.4), PRESS, 0.3)
    synth.place(marks, synth.whoosh(0.8, 183), PRESS - 0.1, 0.6)

    # The five seconds: the shore, a knock three times, the lamp.
    t = synth.seconds(LENGTH)
    shore = np.interp(t, [0, DRAIN - 0.2, DRAIN + 0.4, PRESS, FILM + 0.4, DONE, LENGTH], [0.8, 0.8, 0, 0, 1, 0.8, 0.3]) * (0.55 + 0.45 * np.sin(2 * np.pi * t / 3.4) ** 2)
    marks += noise(LENGTH, 120, 1400, 184) * shore[:, None] * 0.09
    synth.place(marks, synth.boom(70, 0.8, 185), FILM, 0.5)
    for i, at in enumerate((9.15, 9.6, 10.05)):
        synth.place(marks, wood(1.0, 190 + i), at, 1.0)
        synth.place(marks, synth.boom(130, 0.2, 193 + i), at, 0.45)
    synth.place(marks, synth.tick(196), LAMP - 0.05, 1.0)
    synth.place(marks, synth.bell(hz("E5"), 1.6), LAMP, 0.3)
    synth.place(marks, synth.bell(hz("B5"), 1.6, 0.3), LAMP + 0.06, 0.2)

    rest = under(synth.room(music, 0.45, 0.14), spoken, 12) + under(synth.room(marks, 0.35, 0.1), spoken, 9)
    finish(video, out, spoken, rest, 0.4)


if __name__ == "__main__":
    main()
