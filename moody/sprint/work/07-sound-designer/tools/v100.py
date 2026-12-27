# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V100's sound: the maker's voice, a quiet night waltz on recorded instruments, and struck objects. No synthesis.

    /opt/moody-tools/bin/python v100.py <empty work folder>

The maker left the music to this seat. A felt piano walks in three under the whole film, and each thing the
picture proves has one sound of its own on its frame: a muted two-note "gone" on the vibraphone when the pea
covers the Moon (1.15 and 19.6 s, the same both times, since it is the same proof), a harp that climbs while the
Moon does (10 to 14.2 s), a celesta that rises with the ring and closes into a chord where it fits (14.9 to
16.9 s), and a soft struck pop when the pea is eaten (26.25 s). The draft's wind, crickets, and pop were made
from noise and sine waves, so they are left out. The music is held under the voice by `makeroom.room`; the
finished sum goes to `makeroom` over a silent bed, so that it only masters it and joins it to the untouched
picture. Needs what `drawnbeds.py` needs.
"""

from __future__ import annotations

import importlib
import os
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile

from makeroom import main as master
from makeroom import room

CLONE = "/tmp/sprint"
SEAT = "03-shader-artist"
# the waltz's chords, a bar each
BARS = (("D2", ["F#3", "A3"]), ("B1", ["F#3", "B3"]), ("G1", ["G3", "B3"]), ("A1", ["E3", "A3"]))


def main(work: Path) -> None:
    """Write `V100.mp4`, with `voice.wav` and `bed.wav` for `scorecheck.py`."""
    work = work.resolve()
    for ref, paths in ((f"origin/claude/sprint-{SEAT}", ["moody/sprint", ":!moody/sprint/work/*/media"]),
                       ("origin/claude/epic-wozniak-o4tvfa", ["moody/sprint/factory"])):
        folder = work / ref.rsplit("/", 1)[1]
        folder.mkdir(parents=True, exist_ok=True)
        archive = subprocess.run(["git", "-C", CLONE, "archive", ref, *paths], check=True, capture_output=True).stdout
        subprocess.run(["tar", "x", "-C", folder], input=archive, check=True)
    film = work / "film.mp4"
    film.write_bytes(subprocess.run(["git", "-C", CLONE, "show", f"origin/claude/sprint-{SEAT}:moody/sprint/work/{SEAT}/media/V100.mp4"],
                                    check=True, capture_output=True).stdout)
    sys.path[:0] = [str(work / "epic-wozniak-o4tvfa/moody/sprint/factory/tools"), str(work / f"sprint-{SEAT}/moody/sprint/work/{SEAT}/v100")]
    os.environ["SPRINT_CLONE"] = CLONE
    make = importlib.import_module("make")
    import band

    rate, seconds = band.RATE, make.SECONDS
    count = round(seconds * rate)
    said = make.speak(work)[0]
    voice = np.repeat((0.6 * said / np.abs(said).max())[:, None], 2, 1)

    beat = 0.55
    b = band.Band(bpm=60 / beat, seed=100, room=0.4)
    parts: dict[tuple[str, float], list] = {}

    def note(who: str, at: float, length: float, what: str | list[str], strength: float, pan: float = 0.0) -> None:
        """Keep a note, given in seconds, for its instrument's part."""
        parts.setdefault((who, pan), []).append((at / beat, length / beat, what, strength))

    for i in range(int(25.0 / beat)):
        low, chord = BARS[(i // 3) % len(BARS)]
        if i % 3 == 0:
            note("felt piano", i * beat + 0.02, beat * 2.6, low, 0.42, -0.15)
        else:
            note("felt piano", i * beat + 0.02, beat * 0.8, chord, 0.26, -0.15)
    for start, names in ((2.75, ("A4", "D5", "F#5")), (4.15, ("D4", "F#4", "A4", "D5")), (21.9, ("F#5", "D5"))):
        for i, name in enumerate(names):
            note("pizzicato", start + 0.3 * i, 0.3, name, 0.4, 0.2)
    for at in (1.15, 19.6):
        note("vibraphone", at, 0.3, "A5", 0.55, 0.2)
        note("vibraphone", at + 0.16, 0.9, "D5", 0.45, 0.2)
    for i, name in enumerate(("D3", "F#3", "A3", "B3", "D4", "E4", "F#4", "A4", "B4", "D5", "E5", "F#5")):
        note("harp", 10.0 + 0.35 * i, 0.9, name, 0.36 + 0.008 * i, 0.15)
    for i, name in enumerate(("D5", "E5", "F#5", "A5", "B5")):
        note("celesta", 14.9 + 0.4 * i, 0.4, name, 0.34, 0.2)
    note("celesta", 16.9, 1.2, ["D6", "F#6"], 0.5, 0.2)
    note("cello", 16.9, 1.6, "D3", 0.35, -0.1)
    # the last words: the tune comes home and is left to ring
    for i, name in enumerate(("F#4", "A4", "D5", "E5", "F#5", "A5")):
        note("felt piano", 25.0 + 0.55 * i, 0.55, name, 0.36, -0.15)
    note("felt piano", 28.35, 1.5, ["D2", "A2", "F#3", "D4"], 0.46, -0.15)
    for (who, pan), notes in parts.items():
        b.play(who, notes, pan=pan)
    music = band.level(b.render(seconds)[:count], -26)
    bed = room(music, voice)

    def strike(name: str, at: float, pitch: float, length: float, loud: float) -> None:
        band.place(bed, band.level(band.hit(name, pitch, length), loud), at)

    strike("perc_swoosh", 7.6, 0.7, 0.9, -34)
    strike("perc_swoosh", 8.75, 1.3, 0.6, -36)
    # the pea goes into the mouth
    strike("drum_tom_hi_soft", 26.25, 1.7, 0.18, -20)

    # three half seconds where a soft word met a note or the swoosh
    clock = np.arange(count) / rate
    for start in (1.0, 8.5, 19.0):
        bed *= 10 ** (np.interp(clock, (start - 0.1, start, start + 0.5, start + 0.65), (0.0, -3.0, -3.0, 0.0)) / 20)[:, None]

    sum_path, silent = work / "sum.wav", work / "silent.wav"
    soundfile.write(sum_path, bed + voice, rate, subtype="FLOAT")
    soundfile.write(silent, np.zeros_like(bed), rate, subtype="FLOAT")
    master(str(film), str(silent), str(sum_path), str(work / "V100.mp4"))
    soundfile.write(work / "voice.wav", voice, rate, subtype="FLOAT")
    soundfile.write(work / "bed.wav", bed, rate, subtype="FLOAT")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
