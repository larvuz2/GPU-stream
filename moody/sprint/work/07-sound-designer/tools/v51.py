# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V51's final sound: the maker's voice over a thin glass bed, a tiny burst, and the burst's slow motion.

    /opt/moody-tools/bin/python v51.py MAKE.py READ_ALOUD.py DRAFT.mp4 OUT.mp4

`MAKE.py` is the shader artist's render script, whose `SCRIPT` is spoken again with `READ_ALOUD.py` as they speak
it, so the draft's voice can be replaced whole. The times are theirs: the cut through the skin from `CUT`, the
burst at `BURST`, the slow motion for `TEAR` seconds, the new bubble at `AGAIN`, and the end card at `END`.
The bed is also written alone to `media/V51-bed.flac`.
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

LENGTH, CUT, BURST, TEAR, AGAIN, END = 23.0, 2.55, 13.6, 3.8, 17.7, 20.2
BED = Path(__file__).parent.parent / "media" / "V51-bed.flac"


def glass(note: str, length: float, pan: float) -> np.ndarray:
    """A rubbed glass rim: two close sines that beat against each other, swelling and dying."""
    t = synth.seconds(length)
    wave = synth.sine(hz(note), t) + synth.sine(hz(note) * 1.004, t) + 0.15 * synth.sine(hz(note) * 2.76, t)
    return synth.stereo(wave * np.sin(np.pi * t / length) ** 2 * 0.3, pan)


def noise(length: float, low: float, high: float, seed: int) -> np.ndarray:
    """Noise between two frequencies."""
    raw = np.random.default_rng(seed).standard_normal(round(length * RATE))
    return synth.filtered(raw, HighpassFilter(low), LowpassFilter(high))


def bed() -> np.ndarray:
    """Almost nothing that climbs as the skin thins, the burst, droplets, and a chord for the new bubble."""
    out = np.zeros((round(LENGTH * RATE), 2))
    for i, (note, at) in enumerate((("E5", 0.0), ("B5", 2.2), ("F#5", 4.6), ("C#6", 6.9), ("E6", 8.9), ("G#6", 10.7))):
        synth.place(out, glass(note, min(3.4, BURST - at), 0.4 * (-1) ** i), at, 0.2 + 0.035 * i)
    for i, note in enumerate(("B5", "D#6", "F#6")):
        synth.place(out, synth.bell(hz(note), 1.2, -0.3 + 0.3 * i), CUT + 0.5 + 0.5 * i, 0.16)
    t = synth.seconds(BURST - 10.0)
    strain = synth.sine(hz("B6") * 2 ** (t / t[-1] / 2), t) * (t / t[-1]) ** 2 * np.minimum(1, (t[-1] - t) / 0.02)
    synth.place(out, synth.stereo(strain), 10.0, 0.1)
    # The burst: a wet snap and a short low knock, small as a bubble is.
    snap = noise(0.12, 1200, 9000, 1) * np.exp(-synth.seconds(0.12) / 0.018)
    synth.place(out, synth.stereo(snap), BURST, 1.3)
    k = synth.seconds(0.3)
    synth.place(out, synth.stereo(synth.sine(90 + 420 * np.exp(-k / 0.02), k) * np.exp(-k / 0.07)), BURST, 0.7)
    s = synth.seconds(TEAR)
    tear = noise(TEAR, 2500, 7000, 2) * (1 - s / TEAR) ** 1.5 * np.minimum(1, s / 0.3)
    synth.place(out, synth.stereo(tear), BURST + 0.1, 0.12)
    rng = np.random.default_rng(3)
    for i, at in enumerate(np.sort(rng.uniform(BURST + 0.2, AGAIN + 0.4, 46))):
        note = ("E6", "F#6", "B6", "C#7")[int(rng.integers(4))]
        synth.place(out, synth.bell(hz(note), 0.35, float(rng.uniform(-0.8, 0.8))), float(at), 0.08 * (1 - i / 60))
    swell = synth.seconds(1.3)
    climb = synth.sine(220 * 2 ** (swell / 1.3), swell) * np.sin(np.pi * swell / 1.3) ** 2
    synth.place(out, synth.stereo(climb), AGAIN, 0.1)
    for i, note in enumerate(("E4", "B4", "G#5", "F#5")):
        synth.place(out, glass(note, LENGTH - AGAIN - 0.4, -0.45 + 0.3 * i), AGAIN + 0.4, 0.22)
    for i, note in enumerate(("E5", "G#5", "B5", "E6")):
        synth.place(out, synth.bell(hz(note), 2.4, -0.3 + 0.2 * i), END + 0.12 * i, 0.25)
    return synth.room(out, 0.7, 0.22)


def main() -> None:
    """Speak the maker's script, write the bed, and mix both onto the draft's picture."""
    make, reader, video, out = (Path(a).resolve() for a in sys.argv[1:5])
    script = next(ast.literal_eval(node.value) for node in ast.parse(make.read_text(encoding="utf-8")).body
                  if isinstance(node, ast.Assign) and getattr(node.targets[0], "id", "") == "SCRIPT")
    spoken = np.zeros((round(LENGTH * RATE), 2))
    music = bed()
    ends = round(0.4 * RATE)
    music[-ends:] *= np.linspace(1, 0, ends)[:, None]
    synth.soundfile.write(BED, music / np.abs(music).max() * 0.7, RATE, subtype="PCM_16")
    with tempfile.TemporaryDirectory() as folder:
        work = Path(folder)
        (work / "script.txt").write_text(script, encoding="utf-8")
        subprocess.run([sys.executable, str(reader), str(work / "script.txt"), "--out", str(work / "voice"), "--gap", "0.3"],
                       check=True, capture_output=True)
        voice = synth.filtered(load(work / "voice.wav"), HighpassFilter(75))
        synth.place(spoken, voice, 0, 0.6 / np.abs(voice).max())
        synth.write(work / "key.wav", spoken)
        rest = under(duck(music, work / "key.wav", work, 0.03, 2), spoken, 13)
    finish(video, out, spoken, rest, fade=0.2)


if __name__ == "__main__":
    main()
