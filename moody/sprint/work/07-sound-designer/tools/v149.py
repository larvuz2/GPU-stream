# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V149's sound: the maker's notes and lines, with real paper for the pages and cardboard for the finger.

    /opt/moody-tools/bin/python v149.py <empty work folder>

The maker's `score` is run as far as its effects, so the notes and the seconds of the flip stay theirs. Changed here:
the four taps are one recorded book set down, dulled, four times the same; each spread and each page turned back is
one recorded page; the flip book is a recorded page per page, slow and then fast, and stops at the gasp, where the
film cuts back to the bench. Under the invitation only the celesta still follows the arm.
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

from finalmix import RATE, deliver, fetch_at, fit, open_film
from foley import Foley

SEAT = "05-film-maker"
COMMIT = "0cb0eec0"
SECONDS = 30.0
GASP = 23.62
"""When the film cuts from the flip to the child's open mouth."""


def score(maker, work: Path) -> tuple[np.ndarray, list[float]]:
    """The maker's music alone, and the second of each page of the flip."""
    source = inspect.getsource(maker.score)
    source = source[: source.index("    for at in (0.3, 0.95, 1.6, 2.25):")] + "    return music, turns\n"
    space = dict(maker.__dict__)
    exec(source, space)
    return space["score"](None, work, work / "moody/sprint/factory/tools", None)


def speak(work: Path, maker) -> np.ndarray:
    """The lines, read and placed as the maker does it, peaking at 0.6."""
    (work / "script.txt").write_text("\n\n".join(words for _, words in maker.LINES) + "\n", encoding="utf-8")
    subprocess.run([sys.executable, work / "read_aloud.py", "script.txt", "--out", "voice", "--speed", "1.1"], cwd=work,
                   check=True, stdout=subprocess.DEVNULL)
    said, rate = soundfile.read(work / "voice.wav")
    said = np.interp(np.arange(round(len(said) * RATE / rate)) / RATE, np.arange(len(said)) / rate, said)
    times = json.loads((work / "voice.words.json").read_text(encoding="utf-8"))["words"]
    total = np.zeros((round(SECONDS * RATE), 2))
    used = 0
    for start, words in maker.LINES:
        line = times[used : used + len(words.split())]
        used += len(line)
        speech = said[round(max(0.0, line[0]["start"] - 0.03) * RATE) : round((line[-1]["end"] + 0.12) * RATE)].copy()
        ramp = np.minimum(1.0, np.arange(len(speech)) / (0.01 * RATE))
        speech *= np.minimum(ramp, ramp[::-1])
        at = round(start * RATE)
        speech = speech[: len(total) - at]
        total[at : at + len(speech)] += speech[:, None]
    return total * 0.6 / np.abs(total).max()


def things(band, paper: Foley, turns: list[float]) -> np.ndarray:
    """The finger, the pages, and the maker's few knocks."""
    total = np.zeros((round(SECONDS * RATE), 2))
    tap = paper("rpg-audio/bookPlace1", 0.85, 0.16, low=1800)
    for at in (0.3, 0.95, 1.6, 2.25):
        band.place(total, tap, at, -10)
    for at, gain in ((6.4, -13), (8.4, -13), (10.2, -13), (14.8, -12), (15.5, -12)):
        band.place(total, paper("opengameart/page_turn-2", 1.2, 0.4), at, gain)
    band.place(total, paper("rpg-audio/cloth2", 0.9), 16.3, -20)  # the hat comes over
    for name, pitch, at, gain in (("perc_snap", 0.5, 7.5, -14), ("perc_snap", 0.6, 12.5, -20)):
        band.place(total, band.hit(name, pitch, 0.15), at, gain)
    pages = [paper(f"rpg-audio/bookFlip{n}", pitch) for n, pitch in ((2, 1.0), (3, 0.9), (2, 1.15), (3, 1.05))]
    flip = [at for at in turns if at < GASP]
    for i, (at, after) in enumerate(zip(flip, flip[1:] + [GASP])):
        page = pages[i % 4][: round(min(0.22, after - at + 0.03) * RATE)].copy()
        page[-RATE // 100 :] *= np.linspace(1, 0, RATE // 100)[:, None]
        band.place(total, page, at - 0.02, -13 if after - at > 0.14 else -15)
    return total


def main(work: Path) -> None:
    """Write `V149.mp4`, with `voice.wav` and `bed.wav` for `scorecheck.py`."""
    work = work.resolve()
    home = open_film(work, SEAT, "V149", COMMIT, ["v149", "v25"])
    (work / "read_aloud.py").write_bytes(
        fetch_at("origin/claude/sprint-12-scout", "moody/sprint/work/12-scout/tools/read_aloud.py"))
    spec = importlib.util.spec_from_file_location("v149_make", home / "v149/make.py")
    maker = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(maker)

    count = round(SECONDS * RATE)
    music, turns = score(maker, work)
    band = importlib.import_module("band")
    music = fit(music, count)
    voice = speak(work, maker)
    bed = music + things(band, Foley(work), turns)
    deliver(work, "V149", voice, bed)


if __name__ == "__main__":
    main(Path(sys.argv[1]))
