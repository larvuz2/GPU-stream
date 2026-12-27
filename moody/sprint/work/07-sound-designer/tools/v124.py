# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V124's sound: the maker's score and lines, with one flutter of its own for each page.

    /opt/moody-tools/bin/python v124.py <empty work folder>

The maker's `score` is run with its band and its seconds, stopped before it ducks and sums, so that the music, the
voice, and the pages stay apart. No paper was recorded here: a page is three short cabasa strokes, each lower and
softer than the last, the same at the table and again under the child's hand, in place of the maker's swooshes.
The pages are the film's sound, so they are laid over the balance, where the ducking under the lines cannot take
them. The two electronic samples give way to a bongo and a triangle.
"""

from __future__ import annotations

import importlib.util
import sys
from pathlib import Path

import numpy as np
import soundfile

import makeroom
from finalmix import RATE, deliver, fetch_at, fit, open_film
from struck import strike
from v129 import trimmed

COMMIT = "7325f723"
SECONDS = 27.5
PAGES = [5.05 + i * 0.25 + 0.08 for i in range(9)] + [18.05 + i * 0.31 for i in range(10)]


def page(band) -> np.ndarray:
    """One page falling."""
    sound = np.zeros((round(0.2 * RATE), 2))
    for at, pitch, gain in ((0.0, 0.62, 0.0), (0.022, 0.52, -4.0), (0.048, 0.44, -8.0)):
        band.place(sound, strike(band, "cabasa", pitch, 0.1), at, gain)
    return sound / np.abs(sound).max()


def main(work: Path) -> None:
    """Write `V124.mp4`, with `voice.wav` and `bed.wav` for `scorecheck.py`."""
    work = work.resolve()
    home = open_film(work, "05-film-maker", "V124", COMMIT, ["v124", "v25"])
    (work / "read_aloud.py").write_bytes(fetch_at("origin/claude/sprint-12-scout", "moody/sprint/work/12-scout/tools/read_aloud.py"))
    source = (home / "v124/make.py").read_text(encoding="utf-8")
    for synthesized, recorded in (
        ('    knocks += [("perc_swoosh", 2.6, 0.16, 5.05 + i * 0.25 + 0.08, -19) for i in range(9)]\n', ""),
        ('    knocks += [("perc_swoosh", 2.3, 0.18, 18.05 + i * 0.31, -19) for i in range(10)]\n', ""),
        ('("elec_blup", 0.8, 0.3, 16.0, -20), ', ""),
        (', ("elec_ping", 1.5, 0.3, 24.6, -22)', ""),
        ("    music *= duck[:, None]\n", "    return music, voices\n"),
    ):
        assert synthesized in source, synthesized
        source = source.replace(synthesized, recorded)
    (work / "v124_score.py").write_text(source, encoding="utf-8")
    (work / "v124_score.py").rename(home / "v124/score.py")
    spec = importlib.util.spec_from_file_location("v124_make", home / "v124/score.py")
    make = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(make)
    music, voices = make.score(work / "track.wav", work, work / "moody/sprint/factory/tools", work / "read_aloud.py")
    band = importlib.import_module("band")

    count = round(SECONDS * RATE)
    voice = np.zeros((count, 2))
    for speech, start in voices:
        band.place(voice, speech, start)
    scale = 0.6 / np.abs(voice).max()
    bed = fit(music, count) * scale
    band.place(bed, strike(band, "high bongo", 1.1, 0.25), 16.0, -14)
    band.place(bed, strike(band, "triangle", 1.0, 0.8), 24.6, -22)
    pages = np.zeros((count, 2))
    flutter = page(band)
    for at in PAGES:
        band.place(pages, flutter, at, -18)
    makeroom.OVER = [(0.0, pages)]
    makeroom.CEILING = 0.72
    deliver(work, "V124", trimmed(voice * scale), bed)
    soundfile.write(work / "over.wav", pages, RATE, subtype="FLOAT")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
