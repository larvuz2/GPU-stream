# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The end of a mix that has its parts apart: the music and objects held under the voice, mastered, and joined.

A card's own script fetches the maker's sources with `open_film`, builds `voice` and `bed` as stereo arrays on one
scale (voice peaking near 0.6), and hands them to `deliver`, which leaves the maker's picture untouched and writes
`voice.wav` and `bed.wav` beside the film for `scorecheck.py`. Needs `factory/tools/setup.sh`'s packages.
"""

from __future__ import annotations

import importlib
import sys
from pathlib import Path
from types import ModuleType

import numpy as np
import soundfile
from scipy.signal import butter, sosfilt

from makeroom import main as master
from makeroom import room
from v90 import unpack

RATE = 48000


def open_film(work: Path, seat: str, card: str, commit: str, folders: list[str]) -> Path:
    """The maker's folders and passed video under `work`, the factory's tools on the path; returns the seat's folder.

    `commit` is the one the video passed at, and the video is fetched from it, not from the branch's head.
    """
    home = f"moody/sprint/work/{seat}"
    unpack(f"sprint-{seat}", [f"{home}/{folder}" for folder in folders], work)
    unpack("epic-wozniak-o4tvfa", ["moody/sprint/factory/tools"], work)
    sys.path.insert(0, str(work / "moody/sprint/factory/tools"))
    (work / "film.mp4").write_bytes(fetch_at(commit, f"{home}/media/{card}.mp4"))
    return work / home


def fetch_at(commit: str, path: str) -> bytes:
    """A file as it stands at one commit of the light clone."""
    import subprocess

    return subprocess.run(["git", "-C", "/tmp/sprint", "show", f"{commit}:{path}"], check=True, capture_output=True).stdout


def speak(work: Path, lines: list[tuple], voice: str, speed: float) -> np.ndarray:
    """The maker's lines, `(second, said, ...)`, spoken as the factory's `assemble.py` speaks them, peaking at 0.6."""
    assemble: ModuleType = importlib.import_module("assemble")
    film = {"lines": [{"at": at, "say": say} for at, say, *_ in lines], "voice": voice, "speed": speed}
    said = assemble.spoken(film, work)
    total = np.zeros((max(round(line["at"] * RATE) + len(sound) for line, sound in said), 2))
    for line, sound in said:
        start = round(line["at"] * RATE)
        total[start : start + len(sound)] += sound
    total = sosfilt(butter(2, 75, "highpass", fs=RATE, output="sos"), total, axis=0)
    return total * 0.6 / np.abs(total).max()


def fit(sound: np.ndarray, count: int) -> np.ndarray:
    """`sound` cut or padded with silence to `count` samples."""
    out = np.zeros((count, 2))
    out[: min(count, len(sound))] = sound[:count]
    return out


def deliver(work: Path, card: str, voice: np.ndarray, bed: np.ndarray, dips: tuple[tuple[float, float], ...] = ()) -> None:
    """Write `<card>.mp4`, `voice.wav`, and `bed.wav`.

    A sound that starts suddenly can pass `room`'s slow gain, so each `(second, dB)` of `dips` turns the bed down for
    half a second more, after `room` has held it.
    """
    held = room(bed, voice)
    clock = np.arange(len(held)) / RATE
    for at, level in dips:
        held = held * 10 ** (np.interp(clock, (at - 0.1, at, at + 0.5, at + 0.7), (0.0, level, level, 0.0)) / 20)[:, None]
    soundfile.write(work / "sum.wav", held + voice, RATE, subtype="FLOAT")
    soundfile.write(work / "silent.wav", np.zeros_like(bed), RATE, subtype="FLOAT")
    soundfile.write(work / "voice.wav", voice, RATE, subtype="FLOAT")
    soundfile.write(work / "bed.wav", held, RATE, subtype="FLOAT")
    master(str(work / "film.mp4"), str(work / "silent.wav"), str(work / "sum.wav"), str(work / f"{card}.mp4"))
