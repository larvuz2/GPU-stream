# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V69's final sound: an ant rides a sheet of paper folded forty-two times, past the Moon.

    /opt/moody-tools/bin/python v69.py MAKE.py TABLE.py READ_ALOUD.py DRAFT.mp4 OUT.mp4

`MAKE.py`'s `LINES` are spoken again at their own seconds, and `TABLE.py`'s `FOLDS` place the folds: each is a
rustle of paper and a plucked note a step higher than the last, so the count holding after a named fold is heard
as a held breath. From fold 26 a drum joins and deepens. A climb ends on a deep hit at the forty-second fold, a
long rush carries the Moon down past the ant (16.4 to 18.3 s), a falling glide opens the view back out to the
measure (19 to 19.75 s), and a bright chord lands there.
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
from v55 import swept
from v63 import constants

LENGTH = 21.0


def main() -> None:
    """Speak the voice at its times, build the folds around it, and put both on the picture."""
    make, table, reader, video, out = (Path(a).resolve() for a in sys.argv[1:6])
    sys.path.insert(0, str(reader.parent))
    import read_aloud
    from kokoro_onnx import Kokoro

    kokoro = Kokoro(str(read_aloud.timed_model()), str(read_aloud.MODEL / "voices-v1.0.bin"))
    spoken, music, marks = (np.zeros((round(LENGTH * RATE), 2)) for _ in range(3))
    for start, text, _ in constants(make)["LINES"]:
        audio, _ = read_aloud.speak(kokoro, [text], "af_heart", 1.0, 0.0, "en-us", 1)
        times = np.arange(round(len(audio) / read_aloud.RATE * RATE)) / RATE
        synth.place(spoken, synth.stereo(np.interp(times, np.arange(len(audio)) / read_aloud.RATE, audio)), start)
    spoken = synth.filtered(spoken, HighpassFilter(75))
    spoken *= 0.6 / np.max(np.abs(spoken))

    folds = constants(table)["FOLDS"]
    scale = (0, 2, 4, 7, 9)
    for i, when in enumerate(folds):
        big = max(0, i - 22) / 19
        rustle = 0.16 + 0.3 * big
        synth.place(marks, noise(rustle, 1800 - 1400 * big, 7000 - 3000 * big, 820 + i) * swell(rustle), when, 0.18 + 0.2 * big)
        pitch = 196.0 * 2 ** ((12 * (i // 5) + scale[i % 5]) / 24)
        synth.place(music, synth.pluck(pitch, 0.5, -0.3 + 0.6 * (i % 2), 830 + i % 12), when, 0.22 + 0.15 * big)
        if i >= 26:
            synth.place(marks, synth.boom(100 - 60 * big, 0.5 + 1.2 * big, 850 + i % 5), when, 0.12 + 0.45 * big)
    for note in ("G2", "D3"):
        synth.place(music, synth.pad(hz(note), folds[22] + 0.5, 0.5, 1.0, 900), 0.0, 0.1)
    synth.place(marks, synth.rise(82, 4.5, 860), folds[-1] - 4.5, 0.4)
    synth.place(marks, synth.boom(36, 2.8, 861), folds[-1], 0.8)
    for note in ("D3", "A3", "E4", "A4"):
        synth.place(music, synth.pad(hz(note), LENGTH - folds[-1], 0.8, 0.6, 2400), folds[-1], 0.1)
    # The Moon comes down past the ant.
    synth.place(marks, synth.whoosh(1.9, 862), 16.4, 0.7)
    synth.place(music, swept(330, 165, 1.9, 0.0), 16.4, 0.07)
    synth.place(marks, synth.bell(hz("A5"), 2.0, 0.3), 17.4, 0.2)
    # Back out to the measure.
    synth.place(marks, swept(900, 250, 0.75, -0.1), 19.0, 0.09)
    synth.place(marks, synth.whoosh(0.75, 863), 19.0, 0.4)
    for i, note in enumerate(("D4", "A4", "D5", "F#5")):
        synth.place(music, synth.bell(hz(note), 1.6, -0.3 + 0.2 * i), 19.75 + 0.07 * i, 0.22)
    # The ant waves.
    synth.place(marks, synth.tick(864), 20.2, 0.7)
    synth.place(marks, synth.bell(hz("A6"), 0.6, -0.2), 20.22, 0.12)

    rest = under(synth.room(music, 0.6, 0.18), spoken, 11) + under(synth.room(marks, 0.5, 0.14), spoken, 9)
    finish(video, out, spoken, rest, 0.4)


if __name__ == "__main__":
    main()
