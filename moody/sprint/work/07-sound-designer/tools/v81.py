# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V81's final sound: felt piano, cello, and vibraphone at the shore, under the maker's voice.

    python v81.py <maker's moody/sprint/work/03-shader-artist> film.mp4 out.mp4

The chords change where the draft's did, so they fall on the picture's scenes: they darken while the beam loses
its blue and open again on the blue that somebody else gets. A vibraphone note marks each loss, high above the
voice. The surf, at the shore only, is the soundfont's seashore sample. The voice is spoken again by the maker's
own `speak`, at the maker's times.
"""

import importlib
import os
import shutil
import sys
import tempfile
from pathlib import Path

import numpy as np
import soundfile

from bandbeds import band, players, run
from makeroom import main as mix

SECONDS = 25.0


def music() -> np.ndarray:
    """The three players and the surf."""
    b = players(81, room=0.45)
    b.play("seashore", [(0, 4.8, "C4", 0.5), (15.6, 3.4, "C4", 0.4)], gain=-10)
    spans = ((0.0, 7.2, ["A2", "E3"], ["A3", "C4", "E4"]), (7.2, 5.6, ["G2", "D3"], ["A#3", "D4"]),
             (12.8, 5.6, ["F2", "C3"], ["G#3", "C4"]), (18.4, 2.6, ["A2", "E3"], ["C4", "E4"]), (21.0, 4.0, ["C3", "G3"], ["C4", "E4", "G4"]))
    for at, long, low, high in spans:
        b.play("cello", [(at, long, low, 0.36)], swell=0.3, pan=-0.2, gain=-3)
        b.play("felt piano", [(at + 0.05, 2.4, high, 0.4)] + [(at + 2.4, 1.8, high[-1], 0.28)] * (long > 4), pan=0.15)
    b.play("vibraphone", [(0.55, 0.8, "E6", 0.35), (1.05, 0.8, "C6", 0.3)], pan=0.3)
    b.play("vibraphone", run(12.9, 0.55, 0.9, "A6 G6 F6 D#6 C6", 0.42, -0.02), pan=0.3, gain=-3)
    b.play("vibraphone", run(21.1, 0.34, 1.2, "C6 E6 G6 C7", 0.34, 0.03), pan=-0.3, gain=-2)
    b.play("felt piano", [(23.35, 1.6, ["C3", "G3", "E4", "C5"], 0.55)])
    return b.render(SECONDS)


def main(work: Path, film: str, out: str) -> None:
    """Speak the maker's lines, play the music, and join them to the picture."""
    sys.path.insert(0, str(work / "v81"))
    os.environ.setdefault("SPRINT_CLONE", "/tmp/sprint")
    make = importlib.import_module("make")
    with tempfile.TemporaryDirectory() as name:
        folder = Path(name)
        voice = make.speak(folder)[0]
        voice = 0.75 * voice / np.abs(voice).max()
        bed = music()[: len(voice)]
        bed = np.pad(bed, ((0, len(voice) - len(bed)), (0, 0)))
        bed *= 0.3 / np.abs(bed).max()
        soundfile.write(folder / "bed.wav", bed, band.RATE, subtype="FLOAT")
        soundfile.write(folder / "voice.wav", np.repeat(voice[:, None], 2, 1), band.RATE, subtype="FLOAT")
        mix(film, str(folder / "bed.wav"), str(folder / "voice.wav"), out)
        shutil.copy(folder / "voice.wav", Path(out).with_suffix(".voice.wav"))


if __name__ == "__main__":
    main(Path(sys.argv[1]), sys.argv[2], sys.argv[3])
