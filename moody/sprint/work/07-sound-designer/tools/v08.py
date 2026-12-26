# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V08's final sound: one long sink into the sea under the maker's voice, driven by the picture's own depth.

    /opt/moody-tools/bin/python v08.py FOLDER DRAFT.mp4 OUT.mp4

`FOLDER` holds the maker's `v08/make.py` and `v08/table.py`; their `speak` gives the voice on their times, and
`table.depth` the camera's depth at every moment. With depth the drone falls an octave and the water loses its
highs; while the camera moves fast the water rushes. A bell marks each arrival, a step lower each time, with two
echoes. The pull back to the chart climbs a soft chord, a low drum lands Everest, and the chord closes on the end
line.
"""

from __future__ import annotations

import importlib.util
import sys
import tempfile
from pathlib import Path

import numpy as np
import synth
from mix import finish, under
from pedalboard import HighpassFilter, LowpassFilter
from synth import RATE, hz

ARRIVALS = ((0.05, "E6"), (5.2, "D6"), (9.2, "B5"), (12.2, "A5"), (15.2, "G5"), (17.0, "E5"), (20.6, "A4"))


def maker(folder: Path):
    """The maker's render script as a module, reading the repository this file is in."""
    sys.path.insert(0, str(folder))
    spec = importlib.util.spec_from_file_location("v08make", folder / "make.py")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    module.ROOT = Path(__file__).resolve().parents[5]
    return module


def main() -> None:
    """Speak the maker's lines, build the sea under them, and put both on the picture."""
    folder, video, out = (Path(a).resolve() for a in sys.argv[1:4])
    script = maker(folder)
    with tempfile.TemporaryDirectory() as work:
        voice, _ = script.speak(Path(work))
    size = len(voice)
    spoken = synth.stereo(synth.filtered(voice, HighpassFilter(75)))
    spoken *= 0.6 / np.max(np.abs(spoken))
    t = np.arange(size) / RATE
    depth = np.interp(t, t[::480], [script.table.depth(value) for value in t[::480]])
    deep = np.clip(depth / 10935, 0, 1)

    pitch = 110 * 2 ** (-deep)
    drone = synth.sine(pitch, t) + 0.5 * synth.sine(1.502 * pitch, t) + 0.3 * synth.sine(2.003 * pitch, t)
    bed = synth.stereo(drone * np.interp(t, [0, 0.4, script.PULL, script.PULL + 2, script.SECONDS], [0.08, 0.13, 0.13, 0.06, 0.06]))
    random = np.random.default_rng(8)
    bright = 0.0
    for channel in range(2):
        water = random.standard_normal(size)
        high = synth.filtered(water, LowpassFilter(1800), HighpassFilter(150))
        low = synth.filtered(water, LowpassFilter(260))
        rush = np.clip(np.gradient(depth) * RATE / 2500, 0, 1) * (t < 21)
        dark = np.clip(deep * 2, 0, 1)
        bright = high * (1 - dark) * 0.07 + low * dark * 0.16 + high * rush * 0.09
        bed[:, channel] += bright

    marks = np.zeros((size, 2))
    for i, (at, note) in enumerate(ARRIVALS):
        for echo, loud, pan in ((0.0, 1.0, 0.0), (0.27, 0.4, -0.6), (0.55, 0.18, 0.6)):
            synth.place(marks, synth.bell(hz(note), 2.4, pan), at + echo, 0.3 * loud)
        if i:
            synth.place(marks, synth.whoosh(0.8, 60 + i), at - 0.45, 0.2)
    synth.place(marks, synth.whoosh(2.2, 70), script.PULL, 0.45)
    for i, note in enumerate(("A2", "E3", "A3", "C#4")):
        synth.place(marks, synth.pad(hz(note), script.SECONDS - script.PULL - 0.3 * i, 2.0, 0.5, 1500), script.PULL + 0.3 * i, 0.09)
    synth.place(marks, synth.boom(46, 2.0, 71), 25.6, 0.4)
    synth.place(marks, synth.tick(72), 25.9, 0.5)
    synth.place(marks, synth.bell(hz("A5"), 2.0), 26.5, 0.3)
    for i, note in enumerate(("A4", "C#5", "E5", "A5")):
        synth.place(marks, synth.bell(hz(note), 2.4, -0.3 + 0.2 * i), 27.75 + 0.05 * i, 0.18)

    rest = under(bed, spoken, 15) + under(synth.room(marks, 0.8, 0.25, damping=0.7), spoken, 13)
    finish(video, out, spoken, rest, 0.4)


if __name__ == "__main__":
    main()
