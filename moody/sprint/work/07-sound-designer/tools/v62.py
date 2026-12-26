# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V62's final sound: a thirsty crow in the desert, then four rooks in a lab.

    /opt/moody-tools/bin/python v62.py VOICE.wav VOICE.motion.json SCENE.json DRAFT.mp4 OUT.mp4

`SCENE.json` is what the maker's `layout.py` writes from the voice's word times; its `k` holds the second of every
turn, and each stone's fall here uses the offsets `motion/styles/rooks.py` draws it with. The desert's own events
are read back through that style's time map. A hot wind and a slow plucked line carry the fable; every stone
plops a step higher than the last as the water climbs; the wind stops at the lab, where the room is quiet and the
line turns light and even; a chime marks each try, a rising pair the right tube, a low one the wrong.
"""

from __future__ import annotations

import json
import sys
import tempfile
from pathlib import Path

import numpy as np
import synth
from mix import duck, finish, load, under
from pedalboard import HighpassFilter
from synth import RATE, hz
from v55 import flap, noise, swept

LENGTH = 19.6
# The desert's own seconds against the video's, as `rooks.WARP` draws them.
WARP = ((0, 0), (0.8, 1.2), (1.05, 3.35), (1.45, 4.2), (1.75, 4.6), (2.0, 5.0), (2.25, 5.41), (2.25, 7.36), (2.45, 7.5),
        (2.55, 7.62), (2.6, 7.7), (2.82, 7.86), (3.05, 8.33), (3.4, 9.4), (3.75, 10.13), (4.0, 10.9), (4.7, 12.75),
        (5.0, 13.4), (5.3, 13.9), (6.4, 15.0))
SCALE = ("C5", "D5", "E5", "G5", "A5", "C6", "D6", "E6")


def shown(desert: float) -> float:
    """The video second at which the desert's `desert` second is drawn."""
    return float(np.interp(desert, [b for _, b in WARP], [a for a, _ in WARP]))


def plop(sounds: np.ndarray, at: float, step: int, gain: float = 0.3) -> None:
    """A stone dropping into water: a short rising drop, pitched by how high the water stands, and its splash."""
    pitch = hz(SCALE[step % len(SCALE)]) / 2
    synth.place(sounds, swept(pitch, pitch * 2.2, 0.09), at, gain)
    splash = noise(0.12, 900, 5000, 700 + step) * np.exp(-synth.seconds(0.12) / 0.03)[:, None]
    synth.place(sounds, splash, at, gain * 0.7)


def main() -> None:
    """Build the music and effects on the picture's turns and put them, with the voice, on the draft."""
    voice, words, scene, video, out = (Path(a).resolve() for a in sys.argv[1:6])
    said = json.loads(words.read_text(encoding="utf-8"))
    k = json.loads(scene.read_text(encoding="utf-8"))["elements"][0]["k"]
    size = round(LENGTH * RATE)
    spoken, music, sounds = (np.zeros((size, 2)) for _ in range(3))
    synth.place(spoken, synth.filtered(load(voice), HighpassFilter(75)), 0)
    spoken *= 0.6 / np.abs(spoken).max()
    t = synth.seconds(LENGTH)
    lab, four, choose, end = k["lab"], k["four"], k["ch"], k["end"]

    # The desert: hot wind, a slow line. The lab: a quiet room, an even light one.
    wind = np.interp(t, [0, lab - 0.4, lab, LENGTH], [1, 1, 0, 0])
    sounds += noise(LENGTH, 250, 1600, 701) * (wind * (0.7 + 0.3 * np.sin(2.1 * t) * np.sin(0.8 * t)))[:, None] * 0.1
    sounds += noise(LENGTH, 120, 600, 702) * np.interp(t, [0, lab, lab + 0.3, LENGTH], [0, 0, 1, 1])[:, None] * 0.012
    for i, at in enumerate(np.arange(0.0, lab - 0.3, 0.42)):
        note = ("E3", "B3", "G3", "A3", "E3", "B3", "D4", "B3")[i % 8]
        synth.place(music, synth.pluck(hz(note), 1.2, -0.2, 710 + i % 8), float(at), 0.38)
    for i, at in enumerate(np.arange(lab, end - 0.2, 0.36)):
        note = ("C4", "G4", "E4", "G4", "A3", "E4", "C4", "E4", "F3", "C4", "A3", "C4", "G3", "D4", "B3", "D4")[i % 16]
        synth.place(music, synth.pluck(hz(note), 0.8, 0.25 * (-1) ** i, 730 + i % 16), float(at), 0.3)
    for i, note in enumerate(("C3", "G3", "E4", "C5")):
        synth.place(music, synth.pluck(hz(note), 2.6, -0.3 + 0.2 * i, 750 + i), end + 0.05 * i, 0.45)
    for note in ("C3", "G3", "E4"):
        synth.place(music, synth.pad(hz(note), LENGTH - end, 0.3, 0.5, 1500), end, 0.14)

    # The crow lands, drops its stones, and drinks.
    synth.place(sounds, flap(760), 0.35, 0.6)
    synth.place(sounds, flap(761), 0.58, 0.6)
    synth.place(sounds, synth.boom(120, 0.25, 762), shown(1.2), 0.3)
    for d in (2.38, 2.72, 3.05):
        synth.place(sounds, synth.tick(int(d * 100)), shown(d), 0.8)
    synth.place(sounds, synth.tick(763), shown(7.62), 0.7)
    for i, d in enumerate([8.33, 9.40, 10.13]):
        plop(sounds, shown(d), i, 0.32)
    for i, d in enumerate(np.linspace(10.98, 12.72, 8)):
        plop(sounds, shown(float(d)), min(3 + i // 2, 7), 0.2)

    # One rook, one tube.
    synth.place(sounds, synth.whoosh(0.5, 764), lab - 0.2, 0.3)
    for i, at in enumerate(k["drops"]):
        plop(sounds, at + 0.24, i + 1, 0.34)
    synth.place(sounds, swept(500, 900, 0.14), k["grab"], 0.2)
    # Four rooks: two stones each, then the worm and its tag.
    synth.place(sounds, synth.whoosh(0.4, 765), four - 0.15, 0.25)
    for n in range(4):
        take = k["take1"] if n < 2 else k["take2"]
        for i, delay in enumerate((0.85, 0.48)):
            plop(sounds, take - delay + 0.08 * (n % 2) + 0.2, 3 + i + n, 0.14)
    for take, note in ((k["take1"], "E6"), (k["take2"], "G6")):
        for lag in (0.0, 0.08):
            synth.place(sounds, synth.bell(hz(note), 0.9, -0.3 + 7.5 * lag), take + lag, 0.26)
    # Sawdust or water.
    synth.place(sounds, synth.whoosh(0.4, 766), choose - 0.15, 0.25)
    plop(sounds, k["pick"] + 0.24, 4, 0.36)
    for i, note in enumerate(("G5", "C6")):
        synth.place(sounds, synth.bell(hz(note), 1.0, 0.3), k["mark"] + 0.09 * i, 0.28)
    synth.place(sounds, swept(330, 160, 0.25, -0.4), k["cross"], 0.2)
    synth.place(sounds, synth.whoosh(0.4, 767), end - 0.15, 0.25)
    synth.place(sounds, swept(380, 760, 0.2), k["hop"], 0.2)
    synth.place(sounds, flap(768), k["hop"] + 0.05, 0.5)

    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        synth.write(work / "key.wav", spoken)
        rest = under(duck(synth.room(music, 0.4, 0.14), work / "key.wav", work, 0.025, 3), spoken, 13)
        rest = rest + under(duck(synth.room(sounds, 0.35, 0.08), work / "key.wav", work, 0.05, 1.8), spoken, 10)
    finish(video, out, spoken, rest, fade=0.3)


if __name__ == "__main__":
    main()
