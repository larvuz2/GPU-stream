# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V25's track, "One street, six looks": one six-note figure, played by a new instrument for each look.

    /opt/moody-tools/bin/python v25.py OUT.flac

24 s on the film's 120 bpm cut: six looks of three seconds (clay, neon rain, ink, cut paper, blueprint, pixels),
then one look a beat from 18 s, then the end card at 21 s, whose three lines each get a note. A pass-by peaks on
every change of look, and rain falls under the neon one. The times are those of the film's own `make.py`.
"""

from __future__ import annotations

import sys
import tempfile
from collections.abc import Callable
from pathlib import Path

import numpy as np
import soundfile
import synth
from mix import master
from synth import RATE, hz

LENGTH = 24.0


def chip(pitch: float) -> np.ndarray:
    """A square wave with a short decay, the voice of the pixel look."""
    t = synth.seconds(0.3)
    return synth.stereo(np.sign(synth.sine(pitch, t)) * synth.envelope(0.3, 0.002, 0.02, 0.12) * 0.3)


LOOKS: list[tuple[str, Callable[[float], np.ndarray], float]] = [
    ("clay", lambda pitch: synth.bell(pitch, 0.6), 0.8),
    ("neon", lambda pitch: synth.acid(pitch, 0.4, 2600, 0.6), 0.9),
    ("ink", lambda pitch: synth.pluck(pitch, 1.2), 1.5),
    ("paper", lambda pitch: synth.horn(pitch, 0.4, 0.04), 1.0),
    ("blueprint", lambda pitch: synth.bell(pitch * 2, 1.0), 0.6),
    ("pixels", chip, 0.7),
]


def main() -> None:
    """Compose the track and write it at the sprint's loudness."""
    parts: dict[str, np.ndarray] = {}
    figure = ("G4", "B4", "E5", "D5", "B4", "A4")

    def bus(name: str) -> np.ndarray:
        """The part's own bus, made on its first sound."""
        return parts.setdefault(name, np.zeros((round(LENGTH * RATE), 2)))

    for look, (name, instrument, gain) in enumerate(LOOKS):
        for i, note in enumerate(figure):
            synth.place(bus(name), instrument(hz(note)), look * 3 + i * 0.5, gain)
        synth.place(bus(name), instrument(hz(figure[look])), 18 + look * 0.5, gain * 1.2)
    for beat in range(42):
        at = beat * 0.5
        synth.place(bus("low"), synth.kick(0.8), at, 0.35 if at < 18 else 0.6)
        synth.place(bus("hats"), synth.hat(0.025, beat), at + 0.25, 0.7)
        if beat % 2 == 0:
            root = ("E2", "C2", "G1", "D2")[(beat // 6) % 4]
            synth.place(bus("low"), synth.sub(hz(root), 0.9, 0.01, 0.15), at + 0.02, 0.35)
    t = synth.seconds(3.0)
    rain = synth.filtered(np.random.default_rng(25).standard_normal((len(t), 2)),
                          synth.HighpassFilter(1200), synth.LowpassFilter(7000))
    synth.place(bus("rain"), rain * synth.envelope(3.0, 0.05, 0.1)[:, None], 3.0, 0.035)
    for cut in (3, 6, 9, 12, 15, 18, 21):
        synth.place(bus("passes"), synth.whoosh(0.5, cut), cut - 0.25, 0.55)
        synth.place(bus("cuts"), synth.boom(62, 0.7, cut), cut, 0.55)
    for note in ("E2", "B2", "G3", "B3", "F#4"):
        synth.place(bus("end"), synth.pad(hz(note), 3.0, 0.01, 1.6, 2600), 21.0, 0.22)
    synth.place(bus("end"), synth.boom(52, 1.8), 21.0, 0.7)
    for at, note in ((21.0, "E5"), (21.5, "G5"), (22.0, "B5")):
        synth.place(bus("end"), synth.bell(hz(note), 2.0), at, 0.6)
    dry = parts.pop("low")
    sound = dry + synth.room(sum(parts.values()), 0.5, 0.12)
    sound[-round(0.4 * RATE) :] *= np.linspace(1, 0, round(0.4 * RATE))[:, None]
    with tempfile.TemporaryDirectory() as name:
        premix = Path(name) / "premix.wav"
        soundfile.write(premix, sound * 0.3, RATE, subtype="FLOAT")
        lufs, peak = master(premix, Path(sys.argv[1]), ["-c:a", "flac", "-sample_fmt", "s16"])
    print(f"{sys.argv[1]}: {lufs:.1f} LUFS, {peak:.1f} dBTP")


if __name__ == "__main__":
    main()
