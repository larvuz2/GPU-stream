# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V78's final sound: two raindrops race on a car window, and a child calls it.

    /opt/moody-tools/bin/python v78.py MAKE.py READ_ALOUD.py BED.flac DRAFT.mp4 OUT.mp4

`MAKE.py` is the shader artist's script, whose `LINES` are read without running it, so the voice keeps the times
its captions were set to. Under it is `V78-bed`, whose turns the drops already move to, with rain on the car's
glass, a squeak of a finger where the child points, and a small knock as each drop arrives.
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
import synth
from bandbeds import band
from mix import finish, load, under
from morebeds import noise
from pedalboard import HighpassFilter
from v55 import swept
from v63 import constants

LENGTH = 18.0


def speak(source: Path, reader: Path) -> np.ndarray:
    """The maker's lines at the maker's times, in stereo."""
    sys.path.insert(0, str(reader.parent))
    import read_aloud
    from kokoro_onnx import Kokoro

    kokoro = Kokoro(str(read_aloud.timed_model()), str(read_aloud.MODEL / "voices-v1.0.bin"))
    voice = np.zeros((round(LENGTH * synth.RATE), 2))
    for start, line, _ in constants(source)["LINES"]:
        audio, _ = read_aloud.speak(kokoro, [line], "af_heart", 1.0, 0.0, "en-us", 1)
        times = np.arange(round(len(audio) / read_aloud.RATE * synth.RATE)) / synth.RATE
        synth.place(voice, synth.stereo(np.interp(times, np.arange(len(audio)) / read_aloud.RATE, audio)), start)
    voice = synth.filtered(voice, HighpassFilter(75))
    return voice * 0.6 / np.max(np.abs(voice))


def main() -> None:
    """Speak, lay the bed and the glass under it, and put both on the picture."""
    source, reader, bed, video, out = (Path(a).resolve() for a in sys.argv[1:6])
    spoken = speak(source, reader)
    rest = np.zeros_like(spoken)
    band.place(rest, load(bed), 0.0)
    synth.place(rest, noise(LENGTH, 1500, 8000, 781), 0.0, 0.012)
    for i, at in enumerate((7.7, 12.35)):
        synth.place(rest, swept(900 + 200 * i, 1500 + 200 * i, 0.22, 0.2), at, 0.07)
    for at, pitch, gain in ((2.55, 1.6, -18), (10.55, 1.0, -20), (14.9, 1.9, -14)):
        band.place(rest, band.hit("perc_snap", pitch, 0.15), at, gain)
    finish(video, out, spoken, under(rest, spoken, 8.0))


if __name__ == "__main__":
    main()
