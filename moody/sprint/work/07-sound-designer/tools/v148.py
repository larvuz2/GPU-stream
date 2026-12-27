# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V148's sound: the maker's score, grown into a real crescendo, an applause of hands, and two seconds of nothing.

    /opt/moody-tools/bin/python v148.py <empty work folder>

The maker's `score` is run up to where it lays its applause, so the notes stay theirs: recorded instruments, and no
cymbal. Changed here: from 11.4 s the whole orchestra is raised from 11 dB down to full, which their rendering's
rounding had flattened; the applause is the kit's recorded clap and the recorded snaps of many hands; the electronic
swooshes are paper (a cabasa) where a page turns or the moth takes off; and `HOLE` is zero in every part.
"""

from __future__ import annotations

import importlib
import importlib.util
import inspect
import json
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile

import makeroom
from finalmix import RATE, deliver, fetch_at, fit, open_film
from struck import strike

SEAT = "05-film-maker"
COMMIT = "50405608"
SECONDS = 30.0
HOLE = (16.66, 19.2)


def score(maker) -> np.ndarray:
    """The maker's music alone: their `score` as far as its applause."""
    source = inspect.getsource(maker.score)
    source = source[: source.index("    rng = np.random.default_rng(148)")] + "    return music\n"
    space = dict(maker.__dict__)
    exec(source, space)
    return space["score"](None, None, Path(sys.path[0]), None)


def speak(work: Path, maker) -> np.ndarray:
    """The invitation, read and trimmed as the maker does it, peaking at 0.6."""
    (work / "script.txt").write_text("\n\n".join(words for _, words in maker.LINES) + "\n", encoding="utf-8")
    subprocess.run([sys.executable, work / "read_aloud.py", "script.txt", "--out", "voice", "--speed", "1.1"], cwd=work,
                   check=True, stdout=subprocess.DEVNULL)
    said, rate = soundfile.read(work / "voice.wav")
    said = np.interp(np.arange(round(len(said) * RATE / rate)) / RATE, np.arange(len(said)) / rate, said)
    times = json.loads((work / "voice.words.json").read_text(encoding="utf-8"))["words"]
    speech = said[round(max(0.0, times[0]["start"] - 0.03) * RATE) : round((times[-1]["end"] + 0.12) * RATE)]
    total = np.zeros((round(SECONDS * RATE), 2))
    at = round(maker.LINES[0][0] * RATE)
    speech = speech[: len(total) - at]
    total[at : at + len(speech)] = 0.6 * speech[:, None] / np.abs(speech).max()
    return total


def things(band) -> np.ndarray:
    """The applause, and the paper sounds."""
    total = np.zeros((round(SECONDS * RATE), 2))
    rng = np.random.default_rng(148)
    claps = [strike(band, "clap", pitch, 0.16) for pitch in (0.85, 0.95, 1.05, 1.2)]
    for i in range(420):
        at = float(rng.uniform(21.7, 25.8))
        fade = min(1.0, (at - 21.6) / 0.5, (26.0 - at) / 1.6)
        sound = claps[i % 4] if i % 2 else band.hit("perc_snap", float(rng.uniform(0.7, 1.3)), 0.12)
        side = float(rng.uniform(0.4, 1.0))
        sound = sound * (np.array((side, 1.4 - side)))
        band.place(total, sound, at, -28 + 8 * np.log10(max(fade, 0.05)) + float(rng.uniform(-4, 2)))
    paper = strike(band, "cabasa", 0.7, 0.2)
    for at, gain in ((2.0, -18), (12.9, -16), (27.5, -21)):
        band.place(total, paper, at, gain)
    for i in range(5):  # the moth's wings as it takes off
        band.place(total, paper, 6.0 + 0.07 * i, -25)
    return total


def main(work: Path) -> None:
    """Write `V148.mp4`, with `voice.wav` and `bed.wav` for `scorecheck.py`."""
    work = work.resolve()
    home = open_film(work, SEAT, "V148", COMMIT, ["v148", "v25"])
    (work / "read_aloud.py").write_bytes(
        fetch_at("origin/claude/sprint-12-scout", "moody/sprint/work/12-scout/tools/read_aloud.py"))
    sys.path.insert(0, str(work / "moody/sprint/factory/tools"))
    spec = importlib.util.spec_from_file_location("v148_make", home / "v148/make.py")
    maker = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(maker)
    band = importlib.import_module("band")

    count = round(SECONDS * RATE)
    clock = np.arange(count) / RATE
    music = fit(score(maker), count)
    music *= 10 ** (np.interp(clock, (11.3, 11.4, 16.6, 16.66, 19.2), (0.0, -11.0, 1.5, 0.0, 0.0)) / 20)[:, None]
    voice = speak(work, maker)
    bed = 0.8 * music + things(band)
    bed[(clock >= HOLE[0]) & (clock < HOLE[1])] = 0.0
    makeroom.TARGET, makeroom.CEILING = -12.5, 0.7
    deliver(work, "V148", voice, bed)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
