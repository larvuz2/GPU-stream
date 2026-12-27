# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V166's sound: the two voices, the app's own "say"s and "yes"es, rain at the door, and a newspaper.

    SPRINT_CLONE=/tmp/sprint /opt/moody-tools/bin/python v166.py <empty work folder>

The joke works by ear alone, so the recorded words (`WORDS`) are not made again: they are cut, sample for sample,
from the passed draft, where no music sounded under them, and set back at the draft's own level beside the other
lines, which are spoken again as the maker's clock (`film.py`) has them. The draft's music and drum taps are left
out. The room is recorded rain and paper, both silent while a turned word or its source is heard indoors and from
the app's appearance until it has gone (`SILENT`). Needs what `v160.py` needs.
"""

from __future__ import annotations

import importlib
import subprocess
import sys
from pathlib import Path

import numpy as np
from finalmix import RATE, deliver, fit, open_film
from foley import Foley
from scipy.signal import butter, sosfilt
from v139 import lay, stretch

SEAT = "06-demo-maker"
COMMIT = "c40eedcd"
SECONDS = 30.0
LAG = 192  # samples the passed file's sound runs behind the lines' own times
# where each recorded word sounds in the draft, from just before it to the quiet after it
WORDS = ((7.05, 7.85), (10.13, 10.98), (12.48, 13.3), (15.93, 16.75), (19.73, 20.55), (23.58, 24.3))
SILENT = ((6.95, 7.9), (9.55, 14.05), (15.8, 16.85), (19.6, 20.6))


def draft(work: Path) -> np.ndarray:
    """The passed film's own sound."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", work / "film.mp4", "-vn", "-ac", "2", "-ar", str(RATE), "-f",
                          "f32le", "-"], check=True, capture_output=True).stdout
    return fit(np.frombuffer(raw, np.float32).reshape(-1, 2).astype(np.float64), round(SECONDS * RATE))


def voices(work: Path, clock: object) -> np.ndarray:
    """Every line that is not a recorded word, on `assemble.py`'s own scale."""
    assemble = importlib.import_module("assemble")
    lines = [{"at": at, "say": say, "speed": 1.0, **extra} for at, say, _, extra in clock.LINES
             if not say.startswith("rec:")]
    total = np.zeros((round(SECONDS * RATE), 2))
    for line, sound in assemble.spoken({"lines": lines}, work):
        lay(total, sound, line["at"], 0.0)
    return total


def room(sounds: Foley) -> np.ndarray:
    """Rain at the open door, louder once they stand in it, the newspaper, and the one button that is pressed."""
    total = np.zeros((round(SECONDS * RATE), 2))

    def place(name: str, at: float, gain: float, pitch: float = 1.0, seconds: float | None = None,
              low: float = 0.0) -> None:
        lay(total, sounds(name, pitch, seconds, low=low), at, gain)

    rain = sounds("opengameart/rain-1", low=5000)
    stretch(total, rain, 0.0, 21.2, -24)
    stretch(total, rain, 21.0, SECONDS, -17)
    for k, (at, gain) in enumerate(((0.02, -15), (2.1, -21), (3.9, -21), (5.7, -19), (7.95, -21), (17.0, -13),
                                    (17.45, -18), (18.8, -24))):
        place(f"opengameart/paper-{1 + k % 5}", at, gain, 0.9, 0.5, low=6000)
    ticks = np.arange(len(total)) / RATE
    for start, stop in SILENT:
        total *= np.interp(ticks, (start - 0.12, start, stop, stop + 0.12), (1, 0, 0, 1))[:, None]
    # out in the rain the last "yes" keeps a little of it, or the weather would seem to stop
    total *= np.interp(ticks, (23.45, 23.58, 24.3, 24.42), (1, 0.15, 0.15, 1))[:, None]
    place("ui-audio/click3", 11.55, -20, 0.9, 0.12, low=5000)  # Reverse
    return total


def main(work: Path) -> None:
    """Write `V166.mp4`, with `voice.wav` and `bed.wav` for `scorecheck.py`."""
    work = work.resolve()
    home = open_film(work, SEAT, "V166", COMMIT, ["src/turned"])
    sys.path.insert(0, str(home / "src/turned"))
    clock = importlib.import_module("film")
    said = sosfilt(butter(2, 75, "highpass", fs=RATE, output="sos"), voices(work, clock), axis=0)
    said = np.concatenate([np.zeros((LAG, 2)), said[:-LAG]])
    heard = draft(work)
    # how loud the draft has the spoken lines, read off the invitation, its longest one
    part = slice(round(24.4 * RATE), round(28.6 * RATE))
    scale = float((heard[part] * said[part]).sum() / (said[part] ** 2).sum())
    match = float(np.corrcoef(heard[part].ravel(), said[part].ravel())[0, 1])
    print(f"draft's level of the voice {scale:.2f}, likeness {match:.2f}")
    voice = said * scale
    for start, stop in WORDS:
        cut = slice(round(start * RATE), round(stop * RATE))
        piece = heard[cut].copy()
        ramp = RATE // 200
        piece[:ramp] *= np.linspace(0, 1, ramp)[:, None]
        piece[-ramp:] *= np.linspace(1, 0, ramp)[:, None]
        voice[cut] = piece
    peak = np.abs(voice).max()
    deliver(work, "V166", voice * 0.6 / peak, room(Foley(work)))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
