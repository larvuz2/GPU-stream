# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V73's final sound: a table that puts itself together, and changes with each thing said to it.

    /opt/moody-tools/bin/python v73.py SOUND.py READ_ALOUD.py DRAFT.mp4 OUT.mp4

`SOUND.py` is the demo maker's draft sound, whose `LINES`, `GAPS`, and `TAIL` are read without running it, so
the voice falls on the same samples and the changes `film.py` starts on its words stay under them. Each leg
lands with a wooden knock a step higher and the top with a heavier one. Every wish is answered: a plane's
stroke as the top turns round, a low warm chord as the evening light comes, a glass ring for the vase, and a
rush for the spin, after which a small turning tick runs on to the end as the table does.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import synth
from mix import finish, under
from morebeds import noise, swell
from pedalboard import HighpassFilter
from synth import RATE, hz
from v57 import wood
from v63 import constants


def main() -> None:
    """Speak the voice at its times, build the rest around it, and put both on the picture."""
    source, reader, video, out = (Path(a).resolve() for a in sys.argv[1:5])
    sys.path.insert(0, str(reader.parent))
    import read_aloud
    from kokoro_onnx import Kokoro

    kokoro = Kokoro(str(read_aloud.timed_model()), str(read_aloud.MODEL / "voices-v1.0.bin"))
    draft = constants(source)
    takes, lines, at = [], [], 0.0
    for gap, line in zip(draft["GAPS"], draft["LINES"]):
        audio, said = read_aloud.speak(kokoro, [line], "af_heart", 1.05, 0.0, "en-us", 1)
        loud = np.nonzero(np.abs(audio) > 0.01)[0]
        cut = loud[0] / read_aloud.RATE
        audio = audio[loud[0] : loud[-1] + 1]
        times = np.arange(round(len(audio) / read_aloud.RATE * RATE)) / RATE
        audio = np.interp(times, np.arange(len(audio)) / read_aloud.RATE, audio)
        at += gap
        takes.append((at, audio))
        lines.append({"from": at, "words": [(w, at + max(a - cut, 0), at + b - cut) for w, a, b in said]})
        at += len(audio) / RATE
    length = round((at + draft["TAIL"]) * 30) / 30
    spoken, music, marks = (np.zeros((round(length * RATE), 2)) for _ in range(3))
    for start, audio in takes:
        synth.place(spoken, synth.stereo(audio), start)
    spoken = synth.filtered(spoken, HighpassFilter(75))
    spoken *= 0.6 / np.max(np.abs(spoken))

    words = [line["words"] for line in lines]
    rounded, evening, vase, spin = words[1][-1][1], words[2][1][1], words[3][-1][1], words[4][0][1]
    call = lines[6]["from"]

    # The parts arrive: a breath of air each, then the knock as it seats.
    for i, (land, pan) in enumerate(((0.31, -0.4), (0.53, 0.4), (0.75, -0.25), (0.97, 0.25))):
        synth.place(marks, synth.whoosh(0.4, 730 + i), land - 0.25, 0.3)
        synth.place(marks, wood(0.55 + 0.07 * i, 734 + i), land, 0.5)
        synth.place(marks, synth.pluck(hz(("A3", "C4", "E4", "A4")[i]), 1.0, pan, 738 + i), land, 0.3)
    synth.place(marks, wood(1.2, 742), 1.6, 0.8)
    synth.place(marks, synth.boom(75, 0.6, 743), 1.6, 0.35)

    # A steady tune that warms when the light does.
    day, dusk = ("A3", "E4", "C4", "E4"), ("F3", "C4", "A3", "C4")
    for i, when in enumerate(np.arange(1.8, length - 0.9, 0.3)):
        notes = day if when < evening else dusk
        synth.place(music, synth.pluck(hz(notes[i % 4]), 0.8, -0.2 + 0.4 * (i % 2), 750 + i % 8), float(when), 0.26)
    synth.place(marks, noise(0.5, 1200, 5000, 760) * swell(0.5), rounded, 0.3)
    synth.place(marks, synth.bell(hz("C5"), 1.2), rounded + 0.2, 0.22)
    for note in ("F2", "C3", "A3", "E4"):
        synth.place(music, synth.pad(hz(note), length - evening, 0.7, 0.6, 1300), evening, 0.11)
    synth.place(marks, synth.bell(hz("A4"), 1.6, -0.2), evening + 0.15, 0.2)
    synth.place(marks, synth.bell(hz("E6"), 1.8, 0.3), vase + 0.1, 0.25)
    synth.place(marks, synth.bell(hz("B6"), 0.9, 0.3), vase + 0.18, 0.1)
    synth.place(marks, wood(0.45, 761), vase + 0.45, 0.25)
    synth.place(marks, synth.whoosh(1.4, 762), spin, 0.55)
    for i, note in enumerate(("A4", "C5", "E5", "A5", "C6")):
        synth.place(music, synth.bell(hz(note), 1.2, -0.6 + 0.3 * i), spin + 0.14 * i, 0.16)
    when, gap = spin + 0.6, 0.34
    while when < length - 0.5:
        synth.place(marks, synth.tick(763), float(when), 0.3)
        when, gap = when + gap, max(0.2, gap * 0.97)
    for i, note in enumerate(("A2", "E3", "C4", "A4")):
        synth.place(music, synth.bell(hz(note) * 2, 2.0, -0.3 + 0.2 * i), call + 0.06 * i, 0.2)

    rest = under(synth.room(music, 0.45, 0.16), spoken, 11) + under(synth.room(marks, 0.35, 0.1), spoken, 8)
    finish(video, out, spoken, rest, 0.4)


if __name__ == "__main__":
    main()
