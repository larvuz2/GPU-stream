# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V83's final sound: a flat picture that gains one setting at a time, and the music one player with each.

    /opt/moody-tools/bin/python v83.py FILM.py READ_ALOUD.py DRAFT.mp4 OUT.mp4

`FILM.py` is the demo maker's script, whose `LINES` are read without running it, so the voice and the captions
keep their times. It starts on one viola note, as dull as the picture. "Exposure" brings a piano chord, and each
setting after it adds a player and climbs a step, so the ear counts what the eye sees. The wipes have a swoosh,
the original gets the opening back for a moment, and a rolled chord marks the last line. Recorded instruments only.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import synth
from bandbeds import band, players
from mix import finish, under
from pedalboard import HighpassFilter
from v63 import constants

LENGTH = 15.3


def speak(source: Path, reader: Path) -> np.ndarray:
    """The maker's lines at the maker's times, in stereo."""
    sys.path.insert(0, str(reader.parent))
    import read_aloud
    from kokoro_onnx import Kokoro

    kokoro = Kokoro(str(read_aloud.timed_model()), str(read_aloud.MODEL / "voices-v1.0.bin"))
    voice = np.zeros((round(LENGTH * synth.RATE), 2))
    for start, line in constants(source)["LINES"]:
        audio, _ = read_aloud.speak(kokoro, [line], "af_heart", 1.0, 0.0, "en-us", 1)
        times = np.arange(round(len(audio) / read_aloud.RATE * synth.RATE)) / synth.RATE
        synth.place(voice, synth.stereo(np.interp(times, np.arange(len(audio)) / read_aloud.RATE, audio)), start)
    voice = synth.filtered(voice, HighpassFilter(75))
    return voice * 0.6 / np.max(np.abs(voice))


def music() -> np.ndarray:
    """The players, on the picture's seconds."""
    b = players(83, 0.35)
    b.play("viola", [(0.0, 2.6, "D4", 0.3)], swell=0.2)
    b.play("piano", [(1.45, 1.2, "A3", 0.35)])
    steps = ((2.7, ["D3", "A3", "F#4"]), (3.8, ["E3", "B3", "G4"]), (4.9, ["F#3", "C#4", "A4"]),
             (6.0, ["G3", "D4", "B4"]), (7.1, ["A3", "E4", "C#5"]))
    for i, (at, chord) in enumerate(steps):
        b.play("piano", [(at, 1.1, chord, 0.45 + 0.05 * i)])
        b.play(("vibraphone", "nylon guitar", "cello", "french horn", "strings")[i],
               [(at, 8.3 - at, chord[0] if i == 2 else chord[-1] if i == 0 else chord, 0.3 + 0.03 * i)],
               gain=-5, pan=(-0.4, 0.4, -0.2, 0.2, 0.0)[i], swell=0.2)
        b.play("celesta", [(at + 0.25, 0.7, chord[-1], 0.3)], gain=-6, pan=0.3)
    b.play("viola", [(8.4, 2.4, "D4", 0.3)], swell=0.3)
    b.play("piano", [(8.45, 1.2, ["B2", "F#3", "D4"], 0.35), (9.8, 1.0, ["G2", "D3", "B3"], 0.3)])
    b.play("slow strings", [(11.1, 2.3, ["D3", "A3", "F#4", "D5"], 0.45)], swell=0.3, gain=-4)
    b.play("harp", [(11.1 + 0.2 * i, 0.9, n, 0.4) for i, n in enumerate("D4 F#4 A4 D5 F#5 A5".split())], pan=0.3)
    b.play("piano", [(13.45, 1.7, ["D2", "A3", "D4", "F#4", "D5"], 0.6)])
    b.play("celesta", [(13.6, 1.2, "A5", 0.35), (13.9, 1.2, "D6", 0.3)], gain=-4)
    return b.render(LENGTH)


def main() -> None:
    """Speak, play, add the wipes, and put it all on the picture."""
    source, reader, video, out = (Path(a).resolve() for a in sys.argv[1:5])
    spoken = speak(source, reader)
    rest = music()
    for at, long in ((0.75, 1.0), (8.75, 0.6), (10.4, 0.6), (11.0, 0.9), (12.95, 0.65)):
        band.place(rest, band.hit("perc_swoosh", 0.9, long), at, -17)
    finish(video, out, spoken, under(rest, spoken, 8.0))


if __name__ == "__main__":
    main()
