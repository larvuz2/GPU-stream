# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V03's final sound: the maker's water, in a wet room, with a deeper impact and a soft phrase, still a loop.

    /opt/moody-tools/bin/python v03.py MAKE.py DRAFT.mp4 OUT.mp4

`MAKE.py` is the maker's `v03/make.py`: its sound events hang on the shader's times and wrap over the loop's end,
so they are used as they are. Everything added wraps the same way, and the reverb runs over three turns of which
the middle one is kept, so its tail at the end is already sounding at the start. Nothing fades.
"""

from __future__ import annotations

import importlib.util
import sys
import tempfile
from pathlib import Path

import numpy as np
import soundfile
import synth
from mix import master
from synth import RATE, hz


def wrapped(bus: np.ndarray, sound: np.ndarray, at: float, gain: float) -> None:
    """Adds a sound at `at` seconds, its tail carrying over the loop's end into its start."""
    np.add.at(bus, (round(at * RATE) + np.arange(len(sound))) % len(bus), gain * sound)


def main() -> None:
    """Build the loop, master it, and put it on the draft's picture."""
    script, video, out = (Path(a).resolve() for a in sys.argv[1:4])
    spec = importlib.util.spec_from_file_location("maker", script)
    maker = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(maker)
    water = synth.stereo(maker.sound())
    # The droplets fall across the picture, so each is heard again, faintly, to one side.
    for i, (at, size) in enumerate(maker.thrown()):
        drop = maker.tone(0.25, 2300 - 1100 * size, 0.035, 2.2)
        wrapped(water, synth.stereo(drop, -0.8 if i % 2 else 0.8), at + 0.09, 0.08)
    music = np.zeros_like(water)
    wrapped(music, synth.boom(48, 2.2), maker.HIT, 0.5)
    # One bell every 2.5 seconds, eight to the loop, which is where the ear learns that it has come round.
    for i, note in enumerate(("A4", "E5", "B4", "E5", "C#5", "E5", "B4", "F#5")):
        wrapped(music, synth.bell(hz(note), 3.5, 0.4 * (-1) ** i), i * 2.5 + 0.35, 0.13)
    length = len(water)
    turns = np.tile(water + music, (3, 1))
    mixed = synth.room(turns, 0.75, 0.22)[length : 2 * length]
    with tempfile.TemporaryDirectory() as folder:
        premix = Path(folder) / "premix.wav"
        soundfile.write(premix, mixed, RATE, subtype="FLOAT")
        lufs, peak = master(premix, out, ["-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart"], video)
    print(f"{out}: {lufs:.1f} LUFS, {peak:.1f} dBTP")


if __name__ == "__main__":
    main()
