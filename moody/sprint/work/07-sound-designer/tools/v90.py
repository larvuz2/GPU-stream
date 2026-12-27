# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V90's sound: the maker's score and voice, with every electronic sample struck on a recorded drum instead.

    /opt/moody-tools/bin/python v90.py <empty work folder>

The score is run from the maker's own `make.py`, so their notes and seconds stay. Changed here: the tick is a pair of
woodblocks and the blink of the eye a high bongo, since the music must not sound computerized; a cello leans harder
into each of the four holds, so the strain is heard from the first second; and the strings let go at 10.15 s with the
timpani moved onto the slip, which leaves half a second of quiet before the bell; the bell, which no line runs over,
keeps the maker's level. The voice is taken apart from the
rest, the rest is held under it by `makeroom.room`, and the sum goes to `makeroom` over a silent bed, so that it only
masters it and joins it to the untouched picture. Needs `factory/tools/setup.sh`'s packages.
"""

from __future__ import annotations

import importlib
import importlib.util
import subprocess
import sys
from pathlib import Path

import numpy as np
import soundfile

from makeroom import main as master
from makeroom import room
from struck import strike

CLONE = "/tmp/sprint"
SEAT = "05-film-maker"
STRAIN = ((0.55, 4.3, "A2"), (4.3, 6.5, "A#2"), (6.5, 8.7, "B2"), (8.7, 10.15, "C3"))


def fetch(ref: str, path: str) -> bytes:
    """A file as it stands on a fetched branch."""
    return subprocess.run(["git", "-C", CLONE, "show", f"origin/claude/{ref}:{path}"], check=True, capture_output=True).stdout


def unpack(ref: str, paths: list[str], folder: Path) -> None:
    """Folders of a fetched branch, under `folder`."""
    folder.mkdir(parents=True, exist_ok=True)
    archive = subprocess.run(["git", "-C", CLONE, "archive", f"origin/claude/{ref}", *paths], check=True, capture_output=True).stdout
    subprocess.run(["tar", "x", "-C", folder], input=archive, check=True)


def main(work: Path) -> None:
    """Write `V90.mp4`, with `voice.wav` and `bed.wav` for `scorecheck.py`."""
    work = work.resolve()
    seat = f"moody/sprint/work/{SEAT}"
    unpack(f"sprint-{SEAT}", [f"{seat}/v90", f"{seat}/v25"], work)
    unpack("epic-wozniak-o4tvfa", ["moody/sprint/factory/tools"], work)
    (work / "read_aloud.py").write_bytes(fetch("sprint-12-scout", "moody/sprint/work/12-scout/tools/read_aloud.py"))
    (work / "film.mp4").write_bytes(fetch(f"sprint-{SEAT}", f"{seat}/media/V90.mp4"))
    factory = work / "moody/sprint/factory/tools"
    sys.path.insert(0, str(factory))
    band = importlib.import_module("band")
    spec = importlib.util.spec_from_file_location("v90_make", work / seat / "v90/make.py")
    make = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(make)

    woodblocks = {1.0: strike(band, "high woodblock"), 0.8: strike(band, "low woodblock"), 0.7: strike(band, "claves")}
    blink = strike(band, "high bongo", 1.3)
    hit, play, render, place, write = band.hit, band.Band.play, band.Band.render, band.place, soundfile.write
    voices: list[tuple[np.ndarray, float]] = []
    total: list[np.ndarray] = []

    def recorded(name: str, pitch: float = 1.0, seconds: float | None = None) -> np.ndarray:
        """`band.hit`, with the two electronic samples struck instead."""
        if name == "elec_tick":
            return woodblocks[pitch]
        return blink if name == "elec_blup" else hit(name, pitch, seconds)

    def quiet_before_bell(self, instrument, notes, **options) -> None:
        """`Band.play`, ending the strings before the slip and moving the timpani onto it."""
        notes = list(notes)
        if instrument == "timpani":
            notes = [(10.68 / self.beat, beats, what, strength) for _, beats, what, strength in notes]
        if instrument == "tremolo strings":
            notes = [(at, min(beats, 10.15 / self.beat - at), what, strength) for at, beats, what, strength in notes]
        play(self, instrument, notes, **options)

    def strained(self, seconds: float) -> np.ndarray:
        """`Band.render` of the score, with the cello's four leans added to it."""
        if any(program == band.INSTRUMENTS["pizzicato"] for program, *_ in self.parts):
            leans = [(start / self.beat, (end - start) / self.beat, low, 0.3 + 0.07 * i) for i, (start, end, low) in enumerate(STRAIN)]
            play(self, "cello", leans, swell=0.65, gain=-4.0, pan=-0.2)
        return render(self, seconds)

    def keep_voice(into: np.ndarray, sound: np.ndarray, at: float, *gain: float) -> None:
        """`band.place`, noting the placements without a gain, which are the spoken lines."""
        if not gain:
            voices.append((sound, at))
        place(into, sound, at, *gain)

    def capture(path, sound, *args, **options) -> None:
        """`soundfile.write`, keeping the score's finished sum."""
        if Path(path).name == "track.wav":
            total.append(sound.copy())
        write(path, sound, *args, **options)

    band.hit, band.Band.play, band.Band.render, band.place, soundfile.write = recorded, quiet_before_bell, strained, keep_voice, capture
    try:
        make.score(work / "track.wav", work, factory, work / "read_aloud.py")
    finally:
        band.hit, band.Band.play, band.Band.render, band.place, soundfile.write = hit, play, render, place, write

    whole, rate = total[0], make.RATE
    if np.abs(whole).max() >= 1.0:
        raise SystemExit("the score was scaled down, so the voice cannot be taken back out of it")
    voice = np.zeros_like(whole)
    for speech, at in voices:
        band.place(voice, speech, at)
    voice *= np.minimum(1.0, (make.SECONDS - np.arange(len(voice)) / rate) / 0.25)[:, None]
    bed = room(whole - voice, voice)
    # nobody speaks over the bell, so it keeps the maker's own level instead of the one the bed is held to
    clock = np.arange(len(bed)) / rate
    din = np.interp(clock, (10.6, 10.66, 13.2, 13.6), (0.0, 1.0, 1.0, 0.0))[:, None]
    bed = bed * (1 - din) + (whole - voice) * din
    soundfile.write(work / "sum.wav", bed + voice, rate, subtype="FLOAT")
    soundfile.write(work / "silent.wav", np.zeros_like(bed), rate, subtype="FLOAT")
    soundfile.write(work / "voice.wav", voice, rate, subtype="FLOAT")
    soundfile.write(work / "bed.wav", bed, rate, subtype="FLOAT")
    soundfile.write(work / "draft_bed.wav", whole - voice, rate, subtype="FLOAT")
    master(str(work / "film.mp4"), str(work / "silent.wav"), str(work / "sum.wav"), str(work / "V90.mp4"))


if __name__ == "__main__":
    main(Path(sys.argv[1]))
