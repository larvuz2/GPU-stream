# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The voice and the rest of a maker's own score, apart, for `scorecheck.py`: V98, V102, and V105.

    /opt/moody-tools/bin/python apart.py V98|V102|V105 <empty work folder>

The maker's `score` places speech, and nothing else, at unit gain: those calls are caught and laid on a track of
their own, so `bed.wav` is what plays with them and `voice.wav` is what is said, on one scale.
Needs what `drawnbeds.py` needs.
"""

from __future__ import annotations

import importlib
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile

CLONE = "/tmp/sprint"


def main(card: str, work: Path) -> None:
    """Run the maker's score with its speech caught apart."""
    work = work.resolve()
    for ref, paths in (("origin/claude/sprint-05-film-maker", ["moody/sprint", ":!moody/sprint/work/*/media"]),
                       ("origin/claude/epic-wozniak-o4tvfa", ["moody/sprint/factory"])):
        folder = work / ref.rsplit("/", 1)[1]
        folder.mkdir(parents=True, exist_ok=True)
        archive = subprocess.run(["git", "-C", CLONE, "archive", ref, *paths], check=True, capture_output=True).stdout
        subprocess.run(["tar", "x", "-C", folder], input=archive, check=True)
    factory = work / "epic-wozniak-o4tvfa/moody/sprint/factory/tools"
    sys.path[:0] = [str(factory), str(work / "sprint-05-film-maker/moody/sprint/work/05-film-maker" / card.lower())]
    band = importlib.import_module("band")
    make = importlib.import_module("make")
    place, lines = band.place, []

    def apart(total: np.ndarray, sound: np.ndarray, at: float, gain: float = 0.0) -> None:
        if gain == 0.0 and len(sound) > band.RATE // 2:
            lines.append((sound, at))
        else:
            place(total, sound, at, gain)

    band.place = apart
    if card == "V105":
        # its one electronic object, swapped for a struck one (`v105.py`)
        struck = band.hit
        band.hit = lambda name, *rest: struck("drum_tom_mid_soft" if name == "elec_blup" else name, *rest)
    if card in ("V102", "V105"):
        reader = work / "read_aloud.py"
        reader.write_bytes(subprocess.run(["git", "-C", CLONE, "show", "origin/claude/sprint-12-scout:moody/sprint/work/12-scout/tools/read_aloud.py"],
                                          check=True, capture_output=True).stdout)
        make.score(work / "bed.wav", work, factory, reader)
    else:
        make.score(work / "bed.wav", work, factory)
    band.place = place
    if len(lines) != len(make.LINES):
        raise SystemExit(f"caught {len(lines)} lines of {len(make.LINES)}: the maker's score changed")
    voice = np.zeros_like(soundfile.read(work / "bed.wav", always_2d=True)[0])
    for sound, at in lines:
        place(voice, sound, at)
    soundfile.write(work / "voice.wav", voice, band.RATE, subtype="FLOAT")


if __name__ == "__main__":
    main(sys.argv[1], Path(sys.argv[2]))
