# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V35's final sound: the draft's voice and effects on their times, over a fuller bed.

    /opt/moody-tools/bin/python v35.py SOUND.py DRAFT.mp4 OUT.mp4

`SOUND.py` is the demo maker's script, read from their branch: it speaks the lines and makes the effects, which
are placed here at the times and levels of their ad, `src/ads/v35.ts`. The bed is new: a plucked figure in C at
96 beats a minute with a bass and a kick, loud enough to carry the stretches where nobody speaks, opening on the
look card, and landing on the end card at 14.6 s.
"""

from __future__ import annotations

import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import synth
from mix import duck, finish, load, under
from synth import RATE, hz

LENGTH = 18.4

# (effect, seconds, gain in dB), as `v35.ts` lists them.
EFFECTS = [("flip", 0.6, -16), ("flip", 1.3, -16), ("typing", 0.1, -24), ("send", 1.95, -14), ("card_up", 2.35, -10),
           ("hover_tick", 3.45, -10), ("flip", 3.4, -13), ("hover_tick", 4.65, -10), ("flip", 4.6, -13),
           ("hover_tick", 5.95, -10), ("flip", 5.9, -13), ("click", 7.6, -9), ("flip", 7.4, -13), ("click", 8.6, -8),
           ("burn", 10.3, -11), ("boom_logo", 14.6, -10), ("click", 16.7, -11)]


def bed() -> np.ndarray:
    """The music under the whole film."""
    music = np.zeros((round(LENGTH * RATE), 2))
    beat = 60 / 96
    chords = [("A2", "A3", "C4", "E4"), ("F2", "A3", "C4", "F4"), ("C2", "G3", "C4", "E4"), ("G2", "G3", "B3", "D4")]
    for bar in range(6):
        start = bar * 4 * beat
        root, *notes = chords[bar % 4]
        for step in range(8):
            if start + step * beat / 2 < 14.5:
                synth.place(music, synth.pluck(hz(notes[(0, 1, 2, 1)[step % 4]]) * 2, 0.9, 0.3 * (-1) ** step, 600 + step),
                            start + step * beat / 2, 0.5)
        for step in range(4):
            at = start + step * beat
            if at < 14.5:
                synth.place(music, synth.kick(0.5), at, 0.3 if step % 2 == 0 else 0.18)
                synth.place(music, synth.hat(0.02, 70 + step), at + beat / 2, 0.35)
        if start < 14.5:
            synth.place(music, synth.sub(hz(root), min(4 * beat, 14.6 - start), 0.02, 0.3), start, 0.3)
            for note in notes:
                synth.place(music, synth.pad(hz(note), min(4 * beat, 14.6 - start) + 0.3, 0.3, 0.5, 1700), start, 0.13)
    for note in ("C3", "G3", "C4", "E4", "D5"):
        synth.place(music, synth.pad(hz(note), LENGTH - 14.6, 0.02, 1.4, 2600), 14.6, 0.17)
    for i, note in enumerate(("E5", "G5", "C6")):
        synth.place(music, synth.bell(hz(note), 2.5), 15.0 + i * 0.25, 0.3)
    return synth.room(music, 0.4, 0.1)


def main() -> None:
    """Make the draft's voice and effects again, and mix them with the bed onto its picture."""
    script, video, out = (Path(a).resolve() for a in sys.argv[1:4])
    spoken, effects = (np.zeros((round(LENGTH * RATE), 2)) for _ in range(2))
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        subprocess.run([sys.executable, "-I", str(script), str(work)], check=True, capture_output=True)
        voice = synth.filtered(load(work / "voice" / "voice.wav"), synth.HighpassFilter(75))
        level = 0.6 / np.abs(voice).max()
        synth.place(spoken, voice, 0, level)
        for name, at, gain in EFFECTS:
            sound = load(work / "sfx" / f"{name}.wav")
            if name == "typing":
                sound = sound[: round(1.8 * RATE)]
            synth.place(effects, sound, at, level * 10 ** (gain / 20))
        key = work / "key.wav"
        synth.write(key, spoken)
        rest = under(duck(bed(), key, work, 0.025, 4), spoken, 13) + duck(effects, key, work, 0.05, 1.8)
    finish(video, out, spoken, rest)


if __name__ == "__main__":
    main()
