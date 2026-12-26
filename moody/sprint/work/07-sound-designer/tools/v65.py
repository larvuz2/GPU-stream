# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V65's final sound: one firefly out of step, its neighbor, and a whole wood that falls into time.

    /opt/moody-tools/bin/python v65.py MAKE.py SIM.py READ_ALOUD.py DRAFT.mp4 OUT.mp4

The voice is the maker's lines at the maker's times, and every note is a blink of the maker's model (`sim.run`),
so ear and eye cannot drift apart. The hero is a low soft chime and its neighbor a higher one: two notes that
close up until they strike together. The rest of the wood is a short grain per blink, rising in as the camera
pulls back: scattered taps that gather into one chord as the flies agree, with no conductor in the sound
either. A wind scatters them at the end, so the last half second leads back into the first.
"""

from __future__ import annotations

import importlib.util
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import synth
from mix import duck, finish, load, under
from pedalboard import HighpassFilter
from synth import RATE, hz
from v55 import noise
from v63 import constants


def bed(sim: Path) -> np.ndarray:
    """The night, the two chimes, the wood's grains, and a swell under each flash of the whole wood."""
    spec = importlib.util.spec_from_file_location("sim", sim)
    model = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(model)
    spots, blinks = model.run()
    # The dozen that open in step with the neighbor, so that ours is heard to be the one out.
    close = set(np.argsort(np.linalg.norm(spots - spots[0], axis=1))[1:13].tolist())
    length = model.SECONDS
    out = np.zeros((round(length * RATE), 2))
    t = synth.seconds(length)
    out += noise(length, 250, 1100, 650) * 0.012
    chirp = np.sin(2 * np.pi * 4300 * t) * (np.sin(2 * np.pi * 27 * t) > 0.3) * (np.sin(2 * np.pi * 1.6 * t) > 0.6)
    out += synth.stereo(chirp, 0.4) * 0.006

    for at in blinks[0]:
        synth.place(out, synth.bell(hz("A4"), 1.0, -0.25), at, 0.34)
    for at in blinks[1]:
        synth.place(out, synth.bell(hz("E5"), 1.0, 0.25), at, 0.28)

    notes = ("A3", "E4", "A4", "C#5", "E5", "A5", "B5", "E6")
    grains = [synth.bell(hz(note), 0.22) for note in notes]
    for i, own in enumerate(blinks[2:]):
        for at in own:
            rise = float(np.interp(at, [0, 8.5, 9.7, 13.5, model.GUST, length], [0, 0.12, 0.35, 1, 1, 0.12]))
            if i + 2 in close and at < 3.0:
                rise = 0.45
            synth.place(out, grains[i % len(grains)], at, 0.022 * rise)
    for at in (13.5, 14.75, 16.0, 17.25, 18.5, 19.75):
        for note in ("A2", "E3", "C#4"):
            synth.place(out, synth.pad(hz(note), 1.0, 0.06, 0.7, 1400), at, 0.12)
        synth.place(out, synth.boom(55, 0.8), at, 0.16)
    for note in ("A1", "E2"):
        synth.place(out, synth.pad(hz(note), 7.6, 2.0, 1.5, 600), 7.0, 0.1)
    synth.place(out, synth.whoosh(1.2, 651), model.GUST - 0.2, 0.3)
    return synth.room(out, 0.8, 0.22)


def main() -> None:
    """Speak the maker's lines at their times, build the bed, and mix both onto the draft's picture."""
    make, sim, reader, video, out = (Path(a).resolve() for a in sys.argv[1:6])
    lines = constants(make)["LINES"]
    rest = bed(sim)
    length = len(rest) / RATE
    spoken = np.zeros_like(rest)
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        for index, (start, text, _) in enumerate(lines):
            (work / f"l{index}.txt").write_text(text + "\n", encoding="utf-8")
            subprocess.run([sys.executable, str(reader), str(work / f"l{index}.txt"), "--out", str(work / f"v{index}")],
                           check=True, capture_output=True)
            line = load(work / f"v{index}.wav")
            end = start + len(line) / RATE
            following = lines[index + 1][0] if index + 1 < len(lines) else length
            if end > following:
                print(f"line {index} runs into the next: ends {end:.2f}, next {following}")
            synth.place(spoken, line, start)
        spoken = synth.filtered(spoken, HighpassFilter(75))
        spoken *= 0.6 / np.abs(spoken).max()
        synth.write(work / "key.wav", spoken)
        rest = under(duck(rest, work / "key.wav", work, 0.03, 2.5), spoken, 12)
    finish(video, out, spoken, rest, fade=0.06)


if __name__ == "__main__":
    main()
