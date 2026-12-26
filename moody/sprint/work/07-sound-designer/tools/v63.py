# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V63's final sound: the maker's voice over Saturn's rings, seen wide, edge on, up close, and as paper.

    /opt/moody-tools/bin/python v63.py MAKE.py READ_ALOUD.py DRAFT.mp4 OUT.mp4

`MAKE.py` is the shader artist's render script, whose `LINES` are spoken again with `READ_ALOUD.py`, each at its
own second, and whose `ZOOM_AT`, `ZOOM_END`, and `TOWN` place the sounds. A wide slow chord stands for the
rings; 22 rising notes count the Earths; the chord falls away to one thin high note as the rings turn edge on;
a falling rush carries the dive and lands on a low stone note at the 10 m slab; a flick of paper opens the town,
and soft steps walk across the model until the end chord.
"""

from __future__ import annotations

import ast
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import synth
from mix import duck, finish, load, under
from pedalboard import HighpassFilter, LowpassFilter
from synth import RATE, hz

LENGTH = 27.0


def constants(make: Path) -> dict[str, object]:
    """The literal module constants of the maker's script."""
    found: dict[str, object] = {}
    for node in ast.parse(make.read_text(encoding="utf-8")).body:
        if not isinstance(node, ast.Assign):
            continue
        target = node.targets[0]
        names = [n.id for n in target.elts] if isinstance(target, ast.Tuple) else [getattr(target, "id", "")]
        try:
            value = ast.literal_eval(node.value)
        except ValueError:
            continue
        found.update(zip(names, value) if isinstance(target, ast.Tuple) else ((names[0], value),))
    return found


def noise(length: float, low: float, high: float, seed: int) -> np.ndarray:
    """Noise between two frequencies, in stereo."""
    raw = np.random.default_rng(seed).standard_normal(round(length * RATE))
    return synth.stereo(synth.filtered(raw, HighpassFilter(low), LowpassFilter(high)))


def bed(zoom_at: float, zoom_end: float, town: float) -> np.ndarray:
    """The music and effects, placed on the picture's turns."""
    out = np.zeros((round(LENGTH * RATE), 2))
    for i, note in enumerate(("D2", "A2", "F#3", "E4")):
        synth.place(out, synth.pad(hz(note), 10.6, 0.25, 2.4, 900 + 300 * i), 0.0, 0.2)
    synth.place(out, synth.bell(hz("A4"), 3.0, -0.2), 0.02, 0.45)
    synth.place(out, synth.bell(hz("E5"), 3.0, 0.2), 0.14, 0.35)
    scale = ("D5", "E5", "F#5", "A5", "B5", "D6", "E6", "F#6")
    for k in range(22):
        synth.place(out, synth.bell(hz(scale[k % 8]), 0.35, -0.7 + 1.4 * k / 21), 4.75 + k / 15, 0.13 + 0.005 * k)
    synth.place(out, synth.bell(hz("A6"), 1.6), 6.25, 0.3)
    synth.place(out, synth.whoosh(1.6), 7.5, 0.35)
    high = synth.seconds(zoom_at - 9.6 + 1.0)
    thin = synth.sine(hz("A6"), high) * np.minimum(1, high / 1.2) * np.minimum(1, (high[-1] - high) / 0.8)
    synth.place(out, synth.stereo(thin), 9.6, 0.05)
    dive = synth.seconds(zoom_end - zoom_at)
    fall = synth.sine(880 * 2 ** (-dive / 1.4), dive)
    shape = np.sin(np.pi * dive / dive[-1]) ** 0.7
    synth.place(out, synth.stereo(fall * shape), zoom_at, 0.09)
    synth.place(out, noise(zoom_end - zoom_at, 150, 1800, 1) * shape[:, None], zoom_at, 0.16)
    synth.place(out, synth.boom(52, 2.4), zoom_end, 0.55)
    for note in ("B1", "F#2", "D3"):
        synth.place(out, synth.pad(hz(note), town - zoom_end + 0.4, 0.4, 0.5, 700), zoom_end, 0.22)
    for k, at in enumerate(np.arange(zoom_end + 0.5, town - 0.3, 0.75)):
        synth.place(out, synth.pluck(hz(("B3", "F#4", "D4", "F#4")[k % 4]), 1.4, -0.3 + 0.2 * (k % 4), 30 + k), float(at), 0.2)
    flick = synth.seconds(0.14)
    synth.place(out, noise(0.14, 2000, 9000, 2) * (np.exp(-flick / 0.03) * np.abs(np.sin(180 * flick)))[:, None], town, 0.8)
    for note in ("G2", "D3", "B3", "F#4"):
        synth.place(out, synth.pad(hz(note), 24.9 - town + 0.6, 0.3, 0.8, 1500), town, 0.17)
    synth.place(out, synth.bell(hz("D5"), 2.0), 22.3, 0.35)
    for k in range(9):
        step = synth.seconds(0.07)
        synth.place(out, noise(0.07, 200, 1600, 40 + k) * np.exp(-step / 0.018)[:, None], 22.5 + 0.3 * k, 0.3)
        synth.place(out, synth.pluck(hz(("G4", "A4")[k % 2]), 0.5, -0.5 + k / 8, 60 + k), 22.5 + 0.3 * k, 0.12)
    for i, note in enumerate(("D4", "A4", "D5", "F#5")):
        synth.place(out, synth.bell(hz(note), 2.6, -0.3 + 0.2 * i), 24.9 + 0.08 * i, 0.3)
    for note in ("D2", "A2", "F#3"):
        synth.place(out, synth.pad(hz(note), LENGTH - 24.9, 0.1, 0.9, 1200), 24.9, 0.2)
    return synth.room(out, 0.75, 0.22)


def main() -> None:
    """Speak the maker's lines at their times, build the bed, and mix both onto the draft's picture."""
    make, reader, video, out = (Path(a).resolve() for a in sys.argv[1:5])
    given = constants(make)
    spoken = np.zeros((round(LENGTH * RATE), 2))
    lines = given["LINES"]
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        for index, (start, text, _) in enumerate(lines):
            (work / f"l{index}.txt").write_text(text + "\n", encoding="utf-8")
            subprocess.run([sys.executable, str(reader), str(work / f"l{index}.txt"), "--out", str(work / f"v{index}")],
                           check=True, capture_output=True)
            line = load(work / f"v{index}.wav")
            end = start + len(line) / RATE
            following = lines[index + 1][0] if index + 1 < len(lines) else LENGTH
            if end > following:
                print(f"line {index} runs into the next: ends {end:.2f}, next {following}")
            synth.place(spoken, line, start)
        spoken = synth.filtered(spoken, HighpassFilter(75))
        spoken *= 0.6 / np.abs(spoken).max()
        synth.write(work / "key.wav", spoken)
        rest = under(duck(bed(given["ZOOM_AT"], given["ZOOM_END"], given["TOWN"]), work / "key.wav", work, 0.03, 2.5),
                     spoken, 12)
    finish(video, out, spoken, rest, fade=0.3)


if __name__ == "__main__":
    main()
