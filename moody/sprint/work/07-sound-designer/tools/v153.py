# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V153's sound: SoundCraft's six notes, bare, with overtones a phone can play, and a snail that is heard to stop.

    /opt/moody-tools/bin/python v153.py <empty work folder>

The bounces are not in the maker's branch, and no line or music shares a half second with them, so each is cut out of
the passed film's own sound (`HEARD`, the maker's table). The groan is the song eight times as slow, so most of it
lies under what a phone plays: `voiced` adds harmonics of the notes that are there, the same way on every bounce, and
no note of its own. The snail sings on at the edge of the hearing from the girl's last try until its eyes open at
`EYES`, where its song is cut in the middle of a note. The bounces are laid over the finished balance, so that
nothing turns them down; the celesta that ends the film plays the same six notes under the invitation.
"""

from __future__ import annotations

import importlib
import subprocess
import sys
from pathlib import Path

import makeroom
import numpy as np
from finalmix import RATE, deliver, fit, open_film, speak
from scipy.signal import butter, sosfilt

SEAT = "06-demo-maker"
COMMIT = "86313e12"
SECONDS = 30.0
HEARD = ((0.0, 2.4), (7.0, 2.4), (11.0, 2.0), (14.1, 2.58), (18.0, 2.58), (22.5, 3.0))
"""The second and length of each bounce: the groan at its four speeds, then her answer at its first and last."""
SNAIL, EYES = 20.6, 23.55
NOTES = (("G5", 0.24), ("B5", 0.24), ("D6", 0.36), ("B5", 0.24), ("E6", 0.48), ("D6", 0.54))
LINES = ((2.55, "Something in the wall is groaning."), (4.7, "What is it?"), (5.85, "Twice as fast."),
         (9.55, "Twice as fast again."), (13.05, "And again."), (17.0, "A snail!"), (21.0, "So she slows it down."),
         (25.65, "Describe your eeriest noise in a chat; a cartoon snail hums it back."))


def soundtrack(film: Path) -> np.ndarray:
    """The film's sound, mono, at 48 kHz."""
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", film, "-vn", "-ac", "1", "-ar", str(RATE), "-f", "f32le", "-"],
                         check=True, capture_output=True).stdout
    return np.frombuffer(raw, np.float32).astype(np.float64)


def cut(heard: np.ndarray, at: float, seconds: float) -> np.ndarray:
    """`seconds` of `heard` from `at`, mono, peaking at 1, with no click at either end."""
    part = heard[round(at * RATE) : round((at + seconds) * RATE)].copy()
    part[:240] *= np.linspace(0, 1, 240)
    part[-960:] *= np.linspace(1, 0, 960)
    return part / np.abs(part).max()


def voiced(part: np.ndarray) -> np.ndarray:
    """`part` with harmonics of its own notes between 300 and 3,500 Hz, mono in, stereo out, peaking at 0.6."""
    bent = np.tanh(3.5 * part + 0.6 * part**2)
    bright = sosfilt(butter(2, (300, 3500), "bandpass", fs=RATE, output="sos"), bent)
    total = part + 0.7 * bright * np.sqrt(np.mean(part**2) / np.mean(bright**2))
    total *= 0.6 / np.abs(total).max()
    return np.stack([total, total], axis=1)


def snail(song: np.ndarray) -> np.ndarray:
    """The snail's own singing from `SNAIL` to `EYES`, small and to the right, where it sits."""
    count = round((EYES - SNAIL) * RATE)
    part = np.tile(song, (count // len(song) + 1, 1))[:count].copy()
    part[:4800] *= np.linspace(0, 1, 4800)[:, None]
    part[-96:] *= np.linspace(1, 0, 96)[:, None]
    under = np.interp(SNAIL + np.arange(count) / RATE, (22.2, 22.5), (0.5, 1.0))  # the line at 21 s stays clear
    part *= under[:, None]
    return part * np.array([0.18, 0.34])


def main(work: Path) -> None:
    """Write `V153.mp4`, with `voice.wav` and `bed.wav` for `scorecheck.py`."""
    work = work.resolve()
    open_film(work, SEAT, "V153", COMMIT, ["src/thing"])
    heard = soundtrack(work / "film.mp4")
    bounces = [voiced(cut(heard, at, seconds)) for at, seconds in HEARD]
    makeroom.OVER.extend((at, bounce) for (at, _), bounce in zip(HEARD, bounces))
    makeroom.OVER.append((SNAIL, snail(bounces[3])))

    band_module = importlib.import_module("band")
    band = band_module.Band(bpm=60, seed=153, room=0.3, loose=0.2)
    when, notes = 25.65, []
    for name, seconds in NOTES:
        notes.append((when, seconds + 0.3, name, 0.45))
        when += seconds + 0.08
    band.play("celesta", notes, pan=0.2)
    count = round(SECONDS * RATE)
    voice = fit(speak(work, list(LINES), "bf_emma", 1.05), count)
    deliver(work, "V153", voice, fit(band.render(SECONDS), count))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
