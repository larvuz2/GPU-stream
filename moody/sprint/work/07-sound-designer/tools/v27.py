# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V27's final sound: the rain and city bed, the taxi's engine, an event for all the picture does, and a slow tune.

    /opt/moody-tools/bin/python v27.py DRAFT.mp4 OUT.mp4

The times are the ones the maker's `v27/make.py` and `taxi.cpp` give: windows go dark at `WINDOWS`, two honks,
the house door at 7 s, the dog's steps to 10.4 s and its barks, the taxi's door at 10.95 s, the drive off at
11.6 s, the riding shot at 12.8 s, and the end card at 13.4 s. The taxi splashes to a stop from 0.45 s. The bed is `media/V27-bed.flac`, which dips a little for the
barks. The tune is in A minor while nobody comes, and turns to C when the door opens.
"""

from __future__ import annotations

import sys
import tempfile
from pathlib import Path

import numpy as np
import soundfile
import synth
from mix import load, master
from pedalboard import HighpassFilter, LowpassFilter
from synth import RATE, hz

LENGTH = 17.0
WINDOWS = (1.8, 3.3, 4.5, 5.4, 6.1)
HONKS = (0.9, 1.25, 6.35)
BARKS = (9.15, 9.42, 15.9)
BED = Path(__file__).parent.parent / "media" / "V27-bed.flac"


def honk() -> np.ndarray:
    """A car horn: two reeds a third apart, short and flat-topped."""
    t = synth.seconds(0.28)
    reeds = synth.saw(370, t) + synth.saw(466, t, 0.3)
    return synth.stereo(synth.filtered(reeds, LowpassFilter(2600), HighpassFilter(300)) * synth.envelope(0.28, 0.008, 0.04) * 0.4)


def bark(pitch: float) -> np.ndarray:
    """A small dog: a falling buzz and breath through a throat's band."""
    t = synth.seconds(0.16)
    fall = pitch * (1.0 - 1.9 * t)
    breath = np.random.default_rng(int(pitch)).standard_normal(len(t))
    wave = synth.filtered(synth.saw(fall, t) + 0.5 * breath, HighpassFilter(450), LowpassFilter(2400))
    return synth.stereo(wave * np.sin(np.pi * t / 0.16) * 0.8, 0.2)


def creak() -> np.ndarray:
    """A door on its hinge: a slow, uneven rasp."""
    t = synth.seconds(0.8)
    pitch = 90 + 60 * t + 25 * np.sin(31 * t)
    wave = synth.filtered(synth.saw(pitch, t), HighpassFilter(500), LowpassFilter(2200))
    return synth.stereo(wave * np.sin(np.pi * t / 0.8) * 0.3, -0.2)


def engine() -> np.ndarray:
    """The taxi idling, rolling in, revving as it leaves at 11.6 s, then cruising inside the riding shot."""
    t = synth.seconds(LENGTH)
    pitch = np.interp(t, [0, 0.85, 11.5, 12.5, 12.8, LENGTH], [80, 44, 44, 115, 68, 68])
    level = np.interp(t, [0, 0.85, 11.4, 11.9, 12.7, 12.8, LENGTH], [0.8, 0.35, 0.35, 1.0, 1.0, 0.5, 0.35])
    wave = synth.saw(pitch, t) * (1 + 0.35 * np.sin(2 * np.pi * np.cumsum(pitch / 4) / RATE))
    return synth.stereo(synth.filtered(wave, LowpassFilter(320), LowpassFilter(700)) * level)


def tune() -> np.ndarray:
    """A few late-night notes over held chords, resolving as the passenger turns out to be a dog."""
    music = np.zeros((round(LENGTH * RATE), 2))
    for start, held, root, chord in ((0.0, 3.6, "A1", ("A3", "C4", "E4")), (3.6, 3.4, "F1", ("A3", "C4", "E4")),
                                     (7.0, 4.6, "C2", ("G3", "C4", "E4")), (11.6, 1.8, "G1", ("G3", "B3", "D4")),
                                     (13.4, 3.6, "C2", ("G3", "C4", "E4", "D5"))):
        synth.place(music, synth.sub(hz(root) * 2, held, 0.08, 0.6), start, 0.18)
        for note in chord:
            synth.place(music, synth.pad(hz(note), held + 0.4, 0.5, 0.7, 1300), start, 0.09)
    for i, (at, note) in enumerate(((0.15, "E5"), (1.3, "C5"), (2.0, "D5"), (2.7, "A4"), (3.6, "C5"), (5.0, "B4"),
                                    (5.7, "A4"), (7.4, "G4"), (7.7, "C5"), (8.0, "E5"), (8.3, "G5"),
                                    (11.6, "D5"), (11.9, "G5"), (12.8, "B4"))):
        synth.place(music, synth.pluck(hz(note), 1.8, 0.3 * (-1) ** i, 270 + i), at, 0.28)
    for i, note in enumerate(("C5", "E5", "G5", "C6")):
        synth.place(music, synth.bell(hz(note), 2.4), 13.4 + i * 0.14, 0.3)
    return synth.room(music, 0.55, 0.16)


def events() -> np.ndarray:
    """Everything the picture does, at its time."""
    effects = np.zeros((round(LENGTH * RATE), 2))
    for at in WINDOWS:
        synth.place(effects, synth.tick(int(at * 10)), at, 0.9)
        synth.place(effects, synth.boom(120, 0.2, int(at * 10)), at, 0.22)
    for at in HONKS:
        synth.place(effects, honk(), at, 0.5)
    wet = synth.seconds(0.7)
    spray = synth.filtered(np.random.default_rng(12).standard_normal(len(wet)), HighpassFilter(700), LowpassFilter(5000))
    synth.place(effects, synth.stereo(spray * np.sin(np.pi * wet / 0.7) * np.exp(-wet * 3), 0.3), 0.45, 0.6)
    synth.place(effects, creak(), 7.0)
    for i, at in enumerate(np.arange(8.0, 10.4, 0.16)):
        synth.place(effects, synth.tick(100 + i), at, 0.22 + 0.06 * (i % 2))
    for at, pitch in zip(BARKS, (620, 660, 600)):
        synth.place(effects, bark(pitch), at, 0.75)
    synth.place(effects, synth.boom(72, 0.45, 5), 10.95, 0.75)
    synth.place(effects, synth.tick(6), 10.93, 0.7)
    synth.place(effects, synth.whoosh(1.3, 27), 11.65, 0.8)
    return synth.room(effects, 0.3, 0.12)


def main() -> None:
    """Sum the bed, engine, tune, and events, and master them onto the draft's picture."""
    video, out = (Path(a).resolve() for a in sys.argv[1:3])
    size = round(LENGTH * RATE)
    t = np.arange(size) / RATE
    dips = np.ones(size)
    for at in BARKS:
        dips -= 0.4 * np.exp(-(((t - at - 0.08) / 0.15) ** 2))
    mixed = (load(BED)[:size] * 0.45 + tune() + engine() * 0.07) * dips[:, None] + events()
    fade = round(0.3 * RATE)
    mixed[-fade:] *= np.linspace(1, 0, fade)[:, None]
    with tempfile.TemporaryDirectory() as work:
        premix = Path(work) / "premix.wav"
        soundfile.write(premix, mixed, RATE, subtype="FLOAT")
        lufs, peak = master(premix, out, ["-c:a", "aac", "-b:a", "192k", "-movflags", "+faststart"], video)
    print(f"{out}: {lufs:.1f} LUFS, {peak:.1f} dBTP")


if __name__ == "__main__":
    main()
