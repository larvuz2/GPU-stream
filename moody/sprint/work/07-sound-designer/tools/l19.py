# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""A bed for the launch film, L19, whose beats fall on its joins and on V25's changes of look.

    /opt/moody-tools/bin/python l19.py

No one tempo lands on `MARKS`, so each stretch between two of them holds a whole number of beats of its own, from
108 to 120 a minute, and starts on a downbeat with a new chord. Under the three parts where someone speaks it is a
plucked figure over a soft bass; from the street on it gains a kick and hats, and each change of look is struck.
After the last mark a chord rings to the end. Writes `media/L19-bed.flac` and `.json`.
"""

from __future__ import annotations

import json
import tempfile
from pathlib import Path

import numpy as np
import soundfile
import synth
from mix import master
from synth import RATE, hz

LENGTH = 50.3
# (second, what the picture does there, beats until the next mark)
MARKS = ((0.0, "V35 starts", 24), (12.8, "join to V37", 22), (25.0, "join to V41", 19), (35.3, "join to the street", 6),
         (38.3, "look changes", 6), (41.3, "look changes", 6), (44.3, "look changes", 3), (45.8, "end card", 0))
CHORDS = (("C2", "G3", "C4", "E4"), ("A2", "A3", "C4", "E4"), ("F2", "A3", "C4", "F4"), ("G2", "G3", "B3", "D4"),
          ("A2", "A3", "C4", "E4"), ("F2", "A3", "C4", "F4"), ("G2", "G3", "B3", "D4"))
STREET, END = 35.3, 45.8
MEDIA = Path(__file__).parent.parent / "media"


def main() -> None:
    """Write the bed and its times."""
    out = np.zeros((round(LENGTH * RATE), 2))
    for number, ((start, _, beats), (end, _, _)) in enumerate(zip(MARKS, MARKS[1:])):
        beat = (end - start) / beats
        root, *notes = CHORDS[number]
        for step in range(beats * 2):
            synth.place(out, synth.pluck(hz(notes[(0, 1, 2, 1)[step % 4]]) * 2, 0.9, 0.3 * (-1) ** step, 600 + step % 8),
                        start + step * beat / 2, 0.6 if step == 0 else 0.45)
        for step in range(beats):
            at = start + step * beat
            strong = 0.3 if step % 2 == 0 else 0.17
            synth.place(out, synth.kick(0.5), at, strong * (1.4 if start >= STREET else 0.8))
            if start >= STREET:
                synth.place(out, synth.hat(0.02, 70 + step % 4), at + beat / 2, 0.45)
        synth.place(out, synth.sub(hz(root), end - start, 0.02, 0.2), start, 0.26)
        for note in notes:
            synth.place(out, synth.pad(hz(note), end - start + 0.2, 0.15, 0.3, 1700), start, 0.11)
        if start:
            synth.place(out, synth.boom(62 if start >= STREET else 52, 1.0, number), start, 0.3 if start >= STREET else 0.2)
    for note in ("C3", "G3", "C4", "E4", "D5"):
        synth.place(out, synth.pad(hz(note), LENGTH - END, 0.02, 0.6, 2600), END, 0.17)
    synth.place(out, synth.boom(52, 1.8, 9), END, 0.4)
    for i, note in enumerate(("E5", "G5", "C6")):
        synth.place(out, synth.bell(hz(note), 2.5), END + 0.4 + i * 0.25, 0.3)
    out = synth.room(out, 0.4, 0.1)
    ends = round(0.4 * RATE)
    out[-ends:] *= np.linspace(1, 0, ends)[:, None]
    flac = MEDIA / "L19-bed.flac"
    with tempfile.TemporaryDirectory() as folder:
        premix = Path(folder) / "premix.wav"
        soundfile.write(premix, out, RATE, subtype="FLOAT")
        lufs, peak = master(premix, flac, ["-c:a", "flac", "-sample_fmt", "s16"])
    facts = {"card": "L19", "title": "Launch film bed", "seconds": LENGTH,
             "turns": [{"at": at, "what": what, "bpm_after": round(60 * beats / (after - at), 1) if beats else None}
                       for (at, what, beats), after in zip(MARKS, [m[0] for m in MARKS[1:]] + [LENGTH])],
             "lufs": lufs, "true_peak_dbtp": peak, "credits": ["Music: synthesized in code by the Sound designer"],
             "remake": "/opt/moody-tools/bin/python moody/sprint/work/07-sound-designer/tools/l19.py"}
    (MEDIA / "L19-bed.json").write_text(json.dumps(facts, indent=2) + "\n", encoding="utf-8")
    print(lufs, peak)


if __name__ == "__main__":
    main()
