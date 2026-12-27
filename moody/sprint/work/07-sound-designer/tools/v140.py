# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V140's sound: the maker's score and line, the trumpet and the hammer let through, and a sound for each vehicle.

    /opt/moody-tools/bin/python v140.py <empty work folder>

The maker's `bed.py` is run as far as its band, without its two trumpet blasts and without its snaps and swooshes. The
blasts are rendered apart and laid after the music is held under the voice, both at one level, so that the trumpet is
the loudest player both times alike and the line still stands over it. The hammer is laid the same way, with the music
silent around it. No vehicle is recorded here, so each is played: the van by a door, low congas as its engine, and two
notes of an accordion as its horn; the train by shaker-like chuffs and two flutes as its whistle; the ship by a tuba
and the soundfont's shore. The pen is a short guiro.
"""

from __future__ import annotations

import runpy
import subprocess
import sys
from pathlib import Path
from types import ModuleType

import numpy as np
import soundfile

import makeroom
from finalmix import RATE, deliver, fit, open_film
from shore import surf
from struck import strike

SEAT = "04-motion-designer"
COMMIT = "0f90a674"
SECONDS = 28.7
BLASTS = (0.0, 21.45)
"""The seconds the trumpet starts, matching the maker's `BLAST`."""
HAMMER = (10.95, 11.09, 11.23)
TRUMPET_UNDER = 10.0
"""How far the trumpet stays under the voice's spoken level, in dB."""


def speak(card: Path) -> np.ndarray:
    """The maker's take, made as their `remake.sh` makes it, peaking at 0.6; leaves the word times beside it."""
    seat = card.parents[1]
    subprocess.run([sys.executable, seat / "read_aloud.py", "script.txt", "--out", "voice", "--voice",
                    (card / "voice-name").read_text().strip(), "--speed", (card / "speed").read_text().strip(),
                    "--gap", "0.14"], cwd=card, check=True, stdout=subprocess.DEVNULL)
    subprocess.run([sys.executable, seat / "pause.py", card], check=True, stdout=subprocess.DEVNULL)
    name = card.relative_to(seat)
    subprocess.run(["cutroom", "motion", "time", name, "--voice", name / "voice.wav", "--script", name / "script.txt",
                    "--words", name / "voice.motion.json"], cwd=seat, check=True, stdout=subprocess.DEVNULL)
    said, rate = soundfile.read(card / "voice.wav")
    spoken = np.interp(np.arange(round(len(said) * RATE / rate)) / RATE, np.arange(len(said)) / rate, said)
    return fit(np.repeat(0.6 * spoken[:, None] / np.abs(spoken).max(), 2, axis=1), round(SECONDS * RATE))


def score(card: Path) -> tuple[np.ndarray, ModuleType]:
    """The maker's music without the blasts, and the `band` module it was played with."""
    source = (card / "bed.py").read_text(encoding="utf-8")
    source = source[: source.index("talking = np.zeros")]
    lines = [line for line in source.splitlines() if not ('"trumpet"' in line and "BLAST" in line)]
    assert len(source.splitlines()) - len(lines) == 2
    (card / "music.py").write_text("\n".join(lines) + "\n", encoding="utf-8")
    sys.path.insert(0, str(card.parents[1]))
    made = runpy.run_path(str(card / "music.py"), run_name="__main__")
    return made["music"], sys.modules["band"]


def peaked(sound: np.ndarray) -> np.ndarray:
    """`sound` scaled to peak at 1."""
    return sound / np.abs(sound).max()


def played(band: ModuleType, instrument: str, notes: list, seconds: float, seed: int) -> np.ndarray:
    """A short phrase on one instrument, in seconds, peaking at 1."""
    player = band.Band(bpm=60, seed=seed, room=0.25, loose=0.2)
    player.play(instrument, notes)
    return peaked(player.render(seconds))


def things(band: ModuleType) -> np.ndarray:
    """The recordings, each on the second of what it is seen to be, on the scale of a voice peaking at 0.6."""
    total = np.zeros((round(SECONDS * RATE), 2))
    place = band.place
    band.DRUMS["short guiro"] = 73
    wood = strike(band, "low woodblock", 0.6, 0.3)
    frame = strike(band, "low tom", 1.0, 0.3)
    cabasa = strike(band, "cabasa", 0.6, 0.12)
    pen = strike(band, "short guiro", 1.3, 0.12)
    engine = strike(band, "low conga", 0.55, 0.09)

    for at in (0.34, 0.75, 0.85):
        place(total, wood, at, -13)
        place(total, frame, at + 0.02, -17)

    place(total, band.hit("perc_door", 1.2, 0.5), 3.45, -17)
    for i in range(14):
        place(total, engine, 3.68 + 0.085 * i, -13 - 3 * (i % 2))
    honk = played(band, "accordion", [(0.0, 0.1, ["A4", "C#5"], 0.7), (0.16, 0.18, ["A4", "C#5"], 0.75)], 0.6, 1401)
    place(total, honk, 3.72, -15)
    for i in range(6):
        place(total, cabasa, 4.86 + 0.1 * i, -13 - 3 * (i % 2))
    whistle = played(band, "flute", [(0.0, 0.34, ["E5", "G5"], 0.85)], 0.6, 1402)
    place(total, whistle, 4.9, -14)
    sea = peaked(surf(band, 1.3, 1403)) * np.sin(np.pi * np.linspace(0, 1, round(1.3 * RATE)) ** 0.6)[:, None] ** 2
    place(total, sea, 5.4, -11)
    horn = played(band, "tuba", [(0.0, 0.6, "A1", 0.9)], 0.9, 1404)
    place(total, horn, 5.45, -10)

    place(total, wood, 6.65, -11)
    for at in (9.45, 9.6, 9.75, 10.1, 10.25):
        place(total, pen, at, -15)
    place(total, strike(band, "low tom", 0.8, 0.4), 12.72, -9)
    place(total, cabasa, 13.5, -17)
    for at in (17.75, 18.05, 18.35):
        place(total, strike(band, "mid tom", 1.2, 0.18), at, -17)
    place(total, cabasa, 20.4, -20)
    place(total, wood, 22.3, -16)
    place(total, frame, 22.32, -19)
    for i, at in enumerate((22.75, 22.9, 23.05, 23.5, 23.65, 24.2, 24.35, 24.5, 25.0, 25.15)):
        place(total, pen, at, -18 - i % 2)
    place(total, cabasa, 25.85, -15)

    for i in range(4):
        place(total, cabasa, 26.85 + 0.11 * i, -19)
    place(total, whistle, 26.9, -21)
    place(total, horn, 27.6, -18)
    place(total, band.hit("perc_bell", 1.5, 0.7), 28.3, -20)
    return total


def over_the_hold(band: ModuleType, voice: np.ndarray) -> list[tuple[float, np.ndarray]]:
    """The trumpet and the hammer, which the music's slow hold must not lower."""
    said = makeroom.levels(voice, 3)
    spoken = 10 * np.log10(np.mean(10 ** (said[said > -40] / 10)))
    blast = played(band, "trumpet", [(0.02, 0.22, "G4", 0.95), (0.27, 0.22, "G4", 0.95), (0.52, 0.9, "D5", 1.0)], 1.9, 1405)
    # the long note eases, so that the line starting over it is heard
    blast = blast * 10 ** (np.interp(np.arange(len(blast)) / RATE, (0.6, 0.85), (0.0, -4.0)) / 20)[:, None]
    loud = makeroom.levels(blast[: round(1.4 * RATE)], 3)
    body = 10 * np.log10(np.mean(10 ** (loud / 10)))
    blast = blast * 10 ** ((spoken - TRUMPET_UNDER - body) / 20)
    nail = strike(band, "claves", 0.75, 0.12) * 10 ** (-14 / 20) + strike(band, "low woodblock", 0.8, 0.12) * 10 ** (-11 / 20)
    return [(at, blast) for at in BLASTS] + [(at, nail) for at in HAMMER]


def main(work: Path) -> None:
    """Write `V140.mp4`, with `voice.wav`, `bed.wav`, and `bed-all.wav` (the bed with what is laid over it)."""
    work = work.resolve()
    home = open_film(work, SEAT, "V140", COMMIT, ["motion/V140", "band.py", "read_aloud.py", "pause.py"])
    card = home / "motion/V140"
    voice = speak(card)
    music, band = score(card)
    count = round(SECONDS * RATE)
    music = fit(music, count) * 0.8
    clock = np.arange(count) / RATE
    # the hammer is the turn of the story: nothing else sounds while it falls
    music *= np.interp(clock, (10.7, 10.85, 11.4, 11.6), (1.0, 0.0, 0.0, 1.0))[:, None]
    makeroom.OVER[:] = over_the_hold(band, voice)
    makeroom.TARGET, makeroom.CEILING = -13.5, 0.66
    # with noise substitution the encoder puts a spike over -1 dBTP on the "t" of "tools"
    makeroom.ENCODER[:] = ["-aac_pns", "0"]
    deliver(work, "V140", voice, music + things(band))
    everything = soundfile.read(work / "bed.wav", always_2d=True)[0].copy()
    for at, sound in makeroom.OVER:
        band.place(everything, sound, at)
    soundfile.write(work / "bed-all.wav", everything, RATE, subtype="FLOAT")


if __name__ == "__main__":
    main(Path(sys.argv[1]))
