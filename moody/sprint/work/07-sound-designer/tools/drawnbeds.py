# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Final sound for V20, V82, V86, V91 to V93, V95, and V99: voice and music apart, the music turned down under the voice, picture untouched.

    /opt/moody-tools/bin/python drawnbeds.py V20|V82|V86|V91|V92|V93|V95|V99 <empty work folder>

Needs `python3 moody/sprint/tools/setup.py` and the factory's `tools/setup.sh` run once, and a light clone of this
repository at `/tmp/sprint`, from which the maker's code and picture and the factory's tools are read. The result
is `<work>/<card>.mp4`, with `bed.wav` and `voice.wav` beside it for `scorecheck.py`.

V20 had no music: a steel guitar walks, a recorder follows the line across the map, and both stop for the wet
ruler. V82 keeps its maker's score, rain, fire, and voice. V86 had no music: the elephant is a marimba, the child and
the ant a kalimba, low and then high, over an upright bass and the soundfont's surf. V91 had no music: a harp and
an upright bass play the same four seconds, sample for sample, under each of the three pictures, and the same short
figure under each turn of the closing game, so that the music, like the face, adds nothing to one that it does not
add to the others. V92 keeps its maker's sounds, with a few felt piano notes on what is seen. V95 keeps its maker's
effects: a banjo works on the part, and an accordion holds a chord where the picture rests. V93 had no music: an
uneven vibraphone for the star and a held viola for the planet. V99 has none by request: recorded brushes and drums
where the maker had noise and sines.
"""

from __future__ import annotations

import importlib
import json
import os
import subprocess
import sys
import tempfile
from pathlib import Path

import numpy as np
import soundfile
from scipy.signal import butter, resample_poly, sosfilt

from makeroom import main as mix

CLONE = "/tmp/sprint"
# `makeroom` dips: V93's held last chord passes the slow gain under its last word
DIPS = {"V93": ("29.0:-5",)}
SEATS = {"V20": "04-motion-designer", "V82": "05-film-maker", "V86": "03-shader-artist", "V91": "06-demo-maker", "V92": "03-shader-artist", "V93": "03-shader-artist",
         "V95": "06-demo-maker", "V99": "06-demo-maker"}


def checkout(work: Path, card: str) -> tuple[Path, Path, Path]:
    """The maker's folder, the factory's tools, and the maker's film, extracted under `work`."""
    seat = SEATS[card]
    for ref, paths in ((f"origin/claude/sprint-{seat}", ["moody/sprint", ":!moody/sprint/work/*/media"]),
                       ("origin/claude/epic-wozniak-o4tvfa", ["moody/sprint/factory"])):
        folder = work / ref.rsplit("/", 1)[1]
        folder.mkdir(parents=True, exist_ok=True)
        archive = subprocess.run(["git", "-C", CLONE, "archive", ref, *paths], check=True, capture_output=True).stdout
        subprocess.run(["tar", "x", "-C", folder], input=archive, check=True)
    film = work / "film.mp4"
    film.write_bytes(subprocess.run(["git", "-C", CLONE, "show", f"origin/claude/sprint-{seat}:moody/sprint/work/{seat}/media/{card}.mp4"],
                                    check=True, capture_output=True).stdout)
    return (work / f"sprint-{seat}" / "moody/sprint/work" / seat, work / "epic-wozniak-o4tvfa/moody/sprint/factory/tools", film)


def v82(maker: Path, work: Path) -> tuple[np.ndarray, np.ndarray]:
    """The maker's own score, with each spoken line caught apart as `make.score` places it."""
    import band

    sys.path.insert(0, str(maker / "v82"))
    make = importlib.import_module("make")
    place, lines = band.place, []

    def apart(total: np.ndarray, sound: np.ndarray, at: float, gain: float = 0.0) -> None:
        # the maker places speech at unit gain and nothing else that way
        if gain == 0.0 and len(sound) > band.RATE:
            lines.append((sound, at))
        else:
            place(total, sound, at, gain)

    band.place = apart
    make.score(work / "bed.wav", work, work)
    band.place = place
    bed = soundfile.read(work / "bed.wav", always_2d=True)[0]
    voice = np.zeros_like(bed)
    for sound, at in lines:
        place(voice, sound, at)
    if len(lines) != len(make.LINES):
        raise SystemExit(f"caught {len(lines)} lines of {len(make.LINES)}: the maker's score changed")
    return bed, voice


def v86(maker: Path, work: Path) -> tuple[np.ndarray, np.ndarray]:
    """Three walkers on recorded instruments, their pegs on recorded drums, and the maker's voice."""
    import band

    sys.path.insert(0, str(maker / "v86"))
    os.environ["SPRINT_CLONE"] = CLONE
    make = importlib.import_module("make")
    program = work / "coast"
    subprocess.run(["g++", "-O3", "-march=native", "-ffast-math", "-fopenmp", "-std=c++17", maker / "v86/coast.cpp", "-o", program], check=True)
    voice = make.speak(work)[0]
    voice = np.repeat((0.6 * voice / np.abs(voice).max())[:, None], 2, 1)

    band.INSTRUMENTS["seashore"] = 122
    b = band.Band(bpm=60, seed=86, room=0.35)
    b.play("seashore", [(0, 9.8, "C4", 0.5), (17.0, 7.5, "C4", 0.4), (24.5, 5.4, "C4", 0.45)], gain=-16)
    # the elephant: slow and low
    b.play("marimba", [(0.1 + 1.2 * i, 1.0, n, 0.5) for i, n in enumerate("C3 G2 A2 E3 F2".split())], pan=-0.25)
    b.play("upright bass", [(0.1, 2.0, "C2", 0.5), (2.5, 2.0, "A1", 0.5), (4.9, 1.0, "G1", 0.55)])
    # the child: twice as quick
    b.play("kalimba", [(6.0 + 0.45 * i, 0.4, n, 0.4 + 0.02 * i) for i, n in enumerate("C4 E4 D4 G4 E4 A4 G4 C5".split())], pan=0.2)
    b.play("upright bass", [(6.0, 1.6, "F2", 0.5), (7.8, 1.6, "G2", 0.55)])
    # the dive, then the ant: quick and very high, above the voice
    b.play("marimba", [(9.9 + 0.22 * i, 0.3, n, 0.32) for i, n in enumerate("G4 E4 D4 C4 A3 G3 E3 D3".split())], pan=-0.2)
    b.play("kalimba", [(11.6 + 0.21 * i, 0.2, ("C6", "E6", "D6", "G6", "E6", "A6")[i % 6], 0.26 + 0.005 * i) for i in range(24)], pan=0.3)
    b.play("upright bass", [(11.6, 2.4, "A1", 0.5), (14.2, 2.4, "F2", 0.55)])
    # the walks pull straight, one string each
    b.play("marimba", [(17.2, 1.6, "C3", 0.5)], pan=-0.3)
    b.play("kalimba", [(17.7, 1.4, "G4", 0.45), (18.2, 1.4, "E6", 0.45)], pan=0.2)
    for at, low, chord in ((19.1, "F2", ["A3", "C4"]), (20.7, "G2", ["B3", "D4"]), (22.3, "A2", ["C4", "E4"]), (23.6, "G2", ["B3", "D4"]),
                           (24.9, "F2", ["A3", "C4"]), (26.5, "G2", ["B3", "D4"])):
        b.play("upright bass", [(at, 1.2, low, 0.45)])
        b.play("marimba", [(at + 0.05, 0.9, chord, 0.3)], pan=-0.2, gain=-3)
    b.play("upright bass", [(28.2, 1.7, "C2", 0.6)])
    b.play("marimba", [(28.2, 1.7, ["C3", "G3", "E4"], 0.5)])
    b.play("kalimba", [(28.5, 1.3, "C6", 0.4)], pan=0.3)
    bed = b.render(make.SECONDS)
    bed = np.pad(bed, ((0, max(0, len(voice) - len(bed))), (0, 0)))[: len(voice)]

    knocks = [band.level(band.hit(name, pitch, 0.25), -20) for name, pitch in
              (("drum_tom_lo_soft", 1.0), ("drum_tom_mid_soft", 1.8), ("perc_snap", 2.2))]
    last, before = -1.0, (0, 0)
    for index, (kind, steps, _) in enumerate(make.Numbers(program).frames):
        at = index / make.FPS
        if (kind, steps) != before and steps > 0 and at - last >= (0.1 if at > 8 else 0.12):
            band.place(bed, knocks[kind], at, (-3, -7, -16)[kind])
            last = at
        before = (kind, steps)
    return bed, voice


def v91(maker: Path, work: Path) -> tuple[np.ndarray, np.ndarray]:
    """One unchanging figure, the maker's rain, recorded knocks on their cuts, and their lines spoken again."""
    import assemble
    import band

    sys.path.insert(0, str(maker / "src/window"))
    film = importlib.import_module("film")
    count = round(film.END * band.RATE)

    def figure(seconds: float, seed: int, notes: list, low: str) -> np.ndarray:
        """One harp figure over a held bass, faded out at `seconds`."""
        b = band.Band(bpm=60, seed=seed, room=0.3, loose=0.6)
        b.play("harp", notes, pan=0.2)
        b.play("upright bass", [(0.05, seconds - 0.4, low, 0.35)], pan=-0.2)
        sound = b.render(seconds)
        return sound * np.minimum(1.0, (len(sound) - np.arange(len(sound))) / (0.05 * band.RATE))[:, None]

    four = figure(4.0, 91, [(0.05, 0.9, "C3", 0.4), (1.05, 0.9, "G3", 0.3), (2.05, 0.9, "D4", 0.32), (3.05, 0.9, "G3", 0.28)], "C2")
    turn = figure(film.GAME, 93, [(0.02, 0.6, "G3", 0.36), (film.PICTURE, 0.8, "D4", 0.3)], "G1")
    bed = np.zeros((count, 2))
    # the pictures are answered at 0.9, 4.9, and 8.9 s; the same figure runs on until the closing game
    answer = film.OPEN - film.SKIP
    for start in (answer + 4 * i for i in range(6)):
        if start < film.CLOSE:
            band.place(bed, four[: round((film.CLOSE - start) * band.RATE)], start)
    for i in range(len(film.NEW)):
        band.place(bed, turn, film.CLOSE + i * film.GAME)
    opening = band.Band(bpm=60, seed=94, room=0.35)
    opening.play("harp", [(0.0, 0.9, "G3", 0.34)], pan=0.2)
    band.place(bed, opening.render(answer), 0.02)
    last = film.CLOSE + len(film.NEW) * film.GAME
    closing = band.Band(bpm=60, seed=92, room=0.4)
    closing.play("harp", [(0.0, film.END - last - 0.1, ["C3", "G3", "D4"], 0.45)], pan=0.2)
    closing.play("upright bass", [(0.0, film.END - last - 0.1, "C2", 0.45)], pan=-0.2)
    band.place(bed, closing.render(film.END - last), last)

    noise = np.random.default_rng(91).standard_normal((count, 2))
    bed += sosfilt(butter(4, (500, 4000), "bandpass", fs=band.RATE, output="sos"), noise, axis=0) * 0.006

    def knock(at: float, pitch: float, gain: float) -> None:
        band.place(bed, band.level(band.hit("drum_tom_mid_soft", pitch, 0.2), -20), at, gain)

    for pair in range(3):
        knock(answer + pair * 4 + 1.6, 1.1, -5)
        knock(max(film.OPEN, answer + pair * 4), 0.9, -5)
    for at, step, _ in film.STEPS:
        knock(film.TIMELINE + at, 2.4 if step % 2 else 1.7, -3)
    for column in range(3):
        knock(film.TRIPTYCH + 0.25 + column * 0.12, 1.4 + 0.25 * column, -5)
        knock(film.CLOSE + column * film.GAME, 0.9, -5)
        knock(film.CLOSE + column * film.GAME + film.PICTURE, 1.1, -5)

    voice = np.zeros((count, 2))
    lines = {"voice": "af_heart", "speed": 1.05, "lines": [{"at": at, "say": say} for at, say, _ in film.LINES]}
    for line, sound in assemble.spoken(lines, work):
        band.place(voice, np.repeat(sound[:, None], 2, 1) if sound.ndim == 1 else sound, line["at"])
    voice = sosfilt(butter(2, 75, "highpass", fs=band.RATE, output="sos"), voice, axis=0)
    voice *= 0.6 / np.abs(voice).max()
    return bed, voice


def v92(maker: Path, work: Path) -> tuple[np.ndarray, np.ndarray]:
    """The maker's chain, breeze, birds, and crickets, a few felt piano notes, and their voice."""
    import band

    sys.path.insert(0, str(maker / "v92"))
    os.environ["SPRINT_CLONE"] = CLONE
    make = importlib.import_module("make")
    said = make.speak(work)[0]
    unit = (said / np.abs(said).max())[:, None]
    # the maker's `sound` returns its effects with the voice on top at 0.75
    effects = 0.8 * (make.sound(said) - 0.75 * unit)
    b = band.Band(bpm=60, seed=92, room=0.4, loose=0.7)
    b.play("felt piano", [(1.9, 0.6, "E4", 0.34), (2.55, 1.6, "B4", 0.3),
                          (4.8, 1.6, "A4", 0.26),
                          (9.45, 0.5, "C5", 0.3), (9.75, 0.5, "E5", 0.3), (10.05, 2.0, "G5", 0.32),
                          (12.9, 1.4, "E4", 0.3), (14.75, 2.0, ["A2", "E3", "C4"], 0.4),
                          (19.1, 0.7, "G4", 0.3), (19.95, 0.3, "D5", 0.34), (20.25, 1.6, "E5", 0.34),
                          (25.2, 2.3, ["C3", "G3", "E4"], 0.38), (25.9, 1.6, "D5", 0.28)])
    bed = effects + b.render(make.SECONDS)
    return bed, np.repeat(0.6 * unit, 2, 1)


def v95(maker: Path, work: Path) -> tuple[np.ndarray, np.ndarray]:
    """The maker's effects, a banjo and an accordion on what moves, and their lines spoken again."""
    import assemble
    import band

    sys.path.insert(0, str(maker / "src/cradle"))
    film = importlib.import_module("film")
    film.effects(work)
    effects = soundfile.read(work / "effects.wav", always_2d=True)[0]
    b = band.Band(bpm=60, seed=95, room=0.3)
    # the phone does not fit
    b.play("banjo", [(0.05, 0.4, "G3", 0.45), (0.45, 0.5, "D3", 0.4), (1.05, 0.9, "C#3", 0.45),
                     (2.3, 0.6, "G3", 0.3), (3.6, 0.6, "C#4", 0.3),
                     # one number changes, and the walls follow
                     (5.55, 0.3, "D4", 0.45)], pan=0.2)
    b.play("banjo", [(6.9 + 0.35 * i, 0.3, n, 0.3 + 0.015 * i) for i, n in enumerate("G3 A3 B3 D4 E4 G4 A4 B4".split())], pan=0.2)
    b.play("accordion", [(10.6, 2.0, ["G3", "B3"], 0.3), (12.95, 1.8, ["C4", "E4"], 0.32)], pan=-0.25, gain=-7, swell=0.3)
    # a tablet, then a cat: the same climb, each higher
    b.play("banjo", [(15.5 + 0.21 * i, 0.2, ("G3", "B3", "D4", "G4")[i % 4], 0.26 + 0.02 * i) for i in range(8)], pan=0.2)
    b.play("banjo", [(18.7 + 0.2 * i, 0.2, ("B3", "D4", "G4", "B4")[i % 4], 0.3 + 0.02 * i) for i in range(6)], pan=0.2)
    b.play("accordion", [(20.5, 2.4, ["C3", "G3"], 0.3), (23.0, 2.2, ["D3", "A3"], 0.3)], pan=-0.25, gain=-7, swell=0.3)
    b.play("banjo", [(25.4, 0.4, "D4", 0.45), (25.8, 1.4, ["G3", "B3", "G4"], 0.5)], pan=0.2)
    b.play("upright bass", [(0.05, 2.0, "G1", 0.45), (5.55, 1.3, "D2", 0.45), (6.9, 2.8, "G1", 0.5), (12.95, 1.8, "C2", 0.45),
                            (15.5, 1.7, "D2", 0.45), (18.7, 1.4, "E2", 0.45), (25.8, 1.5, "G1", 0.55)], pan=-0.15)
    bed = b.render(film.END)
    bed += effects[: len(bed)]

    voice = np.zeros_like(bed)
    lines = {"voice": "af_heart", "speed": 1.08, "lines": [{"at": at, "say": say} for at, say, _ in film.LINES]}
    for line, sound in assemble.spoken(lines, work):
        band.place(voice, np.repeat(sound[:, None], 2, 1) if sound.ndim == 1 else sound, line["at"])
    voice = sosfilt(butter(2, 75, "highpass", fs=band.RATE, output="sos"), voice, axis=0)
    voice *= 0.6 / np.abs(voice).max()
    return bed, voice


def v93(maker: Path, work: Path) -> tuple[np.ndarray, np.ndarray]:
    """A trembling vibraphone for the star, a held viola for the planet, recorded brushes, and the maker's voice.

    The music says what the picture says: the star's notes come unevenly and never twice as loud, the planet's one
    note stays. The maker's sine crickets are left out, as nothing synthesized may pass for music; their breeze stays,
    quieter.
    """
    import band

    sys.path.insert(0, str(maker / "v93"))
    os.environ["SPRINT_CLONE"] = CLONE
    make = importlib.import_module("make")
    said = make.speak(work)[0]
    random = np.random.default_rng(93)
    b = band.Band(bpm=60, seed=93, room=0.45, loose=0.8)

    def tremble(start: float, end: float, strength: float) -> None:
        """High notes at uneven times and strengths from `start` to `end`."""
        at = start
        while at < end:
            b.play("vibraphone", [(at, 0.25, ("E6", "F#6", "D6")[int(random.integers(3))], strength * random.uniform(0.6, 1.3))], pan=-0.3, gain=-4)
            at += random.uniform(0.12, 0.42)

    tremble(0.05, 2.2, 0.34)
    b.play("viola", [(1.0, 3.4, "D3", 0.3)], pan=0.3, gain=-6, swell=0.35)
    # up into the air, then one thread, thrown about
    b.play("vibraphone", [(4.9 + 0.28 * i, 0.5, n, 0.26 + 0.02 * i) for i, n in enumerate(("A5", "D6", "E6", "A6"))], pan=0.1)
    tremble(7.4, 10.6, 0.3)
    # the planet's many threads: the parts come one at a time and then hold together
    b.play("viola", [(11.1, 5.0, "D3", 0.34), (11.7, 4.4, "A3", 0.3), (12.4, 3.7, "F#3", 0.28)], pan=0.3, gain=-5, swell=0.3)
    tremble(14.1, 15.0, 0.24)
    b.play("viola", [(16.4, 2.8, "B2", 0.34)], pan=0.2, gain=-5, swell=0.3)
    b.play("vibraphone", [(16.7, 1.2, "B5", 0.24), (17.9, 1.2, "F#6", 0.3)], pan=-0.2)
    # tonight: the steady one
    b.play("viola", [(19.4, 4.8, "D3", 0.34), (21.0, 3.2, "A3", 0.3)], pan=0.3, gain=-5, swell=0.35)
    b.play("vibraphone", [(21.05, 2.6, "D6", 0.32)], pan=0.3)
    b.play("vibraphone", [(24.45 + 0.6 * i, 0.5, n, 0.24) for i, n in enumerate(("D6", "E6", "F#6"))], pan=-0.15)
    b.play("vibraphone", [(26.45, 1.6, "A6", 0.3)], pan=0.1)
    b.play("viola", [(27.6, 2.2, "D3", 0.36), (27.6, 2.2, "A3", 0.3), (27.6, 2.2, "F#4", 0.26)], gain=-9, swell=0.2)
    b.play("vibraphone", [(28.05, 1.8, "D5", 0.24), (28.35, 1.5, "A5", 0.22)])
    bed = b.render(make.SECONDS)

    count = len(said)
    t = np.arange(count) / band.RATE
    air = np.convolve(random.standard_normal(count), np.ones(120) / 120, mode="same") * (0.022 + 0.008 * np.sin(2 * np.pi * t / 7))
    bed = np.pad(bed, ((0, max(0, count - len(bed))), (0, 0)))[:count] + air[:, None]
    for at, pitch in ((5.0, 0.8), (16.0, 1.0), (19.3, 0.9)):
        band.place(bed, band.level(band.hit("perc_swash", pitch, 0.9), -20), at, -12)
    voice = np.repeat((0.6 * said / np.abs(said).max())[:, None], 2, 1)
    return bed, voice


def v99(maker: Path, work: Path) -> tuple[np.ndarray, np.ndarray]:
    """No music: the maker's wind, recorded brushes and drums on their cue times, and their lines spoken again."""
    import assemble
    import band

    sys.path.insert(0, str(maker / "src/ridge"))
    film = importlib.import_module("film")
    cue = film.T
    count = round(cue["end"] * band.RATE)
    random = np.random.default_rng(99)
    t = np.arange(count) / band.RATE
    wind = np.convolve(random.standard_normal(count), np.ones(90) / 90, mode="same") * (0.6 + 0.4 * np.sin(1.1 * t)) * 0.09
    bed = np.repeat(wind[:, None], 2, 1)

    def strike(name: str, at: float, pitch: float, seconds: float, gain: float) -> None:
        band.place(bed, band.level(band.hit(name, pitch, seconds), -20), at, gain)

    # the sheets turn, lose a sky, slide, and shut
    for at, name, pitch, seconds in (
        (0.05, "perc_swash", 1.3, 0.4), (cue["open"], "perc_swoosh", 0.9, 0.6), (cue["open"] + 0.5, "perc_swoosh", 0.7, 1.2),
        (cue["cut"], "perc_swash", 0.7, 1.4), (cue["slide"], "perc_swoosh", 1.0, 1.0), (cue["shut"] - 0.2, "perc_swoosh", 0.8, 1.0),
    ):
        strike(name, at, pitch, seconds, -7)
    # what lands
    strike("drum_tom_lo_soft", 0.4, 1.0, 0.4, -2)
    strike("drum_tom_mid_soft", cue["slide"] + 1.15, 1.3, 0.3, -6)
    strike("drum_tom_lo_soft", cue["shut"] + 0.95, 1.2, 0.4, -3)
    for i, at in enumerate((0.0, 0.9, 1.6)):
        strike("perc_snap", cue["app"] + at, 1.2 + 0.15 * i, 0.15, -11)
    for i in range(3):
        strike("drum_tom_mid_soft", cue["swap"] + i, 1.5 + 0.2 * i, 0.3, -6)

    voice = np.zeros((count, 2))
    lines = {"voice": "af_heart", "speed": 1.05, "lines": [{"at": at, "say": say} for at, say, _ in film.LINES]}
    for line, sound in assemble.spoken(lines, work):
        band.place(voice, np.repeat(sound[:, None], 2, 1) if sound.ndim == 1 else sound, line["at"])
    voice = sosfilt(butter(2, 75, "highpass", fs=band.RATE, output="sos"), voice, axis=0)
    voice *= 0.6 / np.abs(voice).max()
    return bed, voice


def v20(maker: Path, work: Path) -> tuple[np.ndarray, np.ndarray]:
    """A walking bed on the maker's words, and their voice spoken and paused as their `remake.sh` does it."""
    import band

    card = maker / "motion/V20"
    say = maker / "read_aloud.py" if (card / "read-aloud").exists() else maker.parents[1] / "tools/say.py"
    subprocess.run([sys.executable, say, card / "script.txt", "--out", card / "voice", "--voice", (card / "voice-name").read_text().strip(),
                    "--speed", (card / "speed").read_text().strip(), "--gap", "0.14"], cwd=maker, check=True, capture_output=True)
    if (card / "pause").exists():
        subprocess.run([sys.executable, "pause.py", "motion/V20"], cwd=maker, check=True, capture_output=True)
    said = {w["w"].lower().strip(".,?!"): w["s"] for w in json.loads((card / "voice.motion.json").read_text())}
    spoken, rate = soundfile.read(card / "voice.wav", always_2d=True)
    spoken = resample_poly(spoken[:, 0], band.RATE, rate)

    seconds = 21.6
    b = band.Band(bpm=60, seed=20, room=0.35)
    ruler, nobody, end = said["rule"], said["nobody"], said["open"]
    step = 0.0
    for i in range(100):
        if step >= ruler - 0.4:
            break
        b.play("steel guitar", [(step, 0.55, ("D3", "A3", "B3", "A3", "G2", "D3", "E3", "D3")[i % 8], 0.5 if i % 2 == 0 else 0.34)], pan=-0.2)
        step += 0.5
    b.play("upright bass", [(0.0, 3.4, "D2", 0.45), (said["from"], 3.0, "G1", 0.5), (said["over"], 2.8, "B1", 0.5),
                            (said["through"], 2.8, "A1", 0.55), (said["about"], 2.0, "D2", 0.55)])
    b.play("recorder", [(said["from"], 0.9, "D6", 0.3), (said["from"] + 1.0, 1.4, "F#6", 0.32), (said["over"], 0.9, "E6", 0.3),
                        (said["over"] + 1.0, 1.2, "A6", 0.34), (said["through"], 1.0, "G6", 0.32), (said["through"] + 1.1, 1.4, "B6", 0.36),
                        (said["about"], 1.6, "A6", 0.34)], pan=0.3, swell=0.3, gain=-6)
    # the ruler: the walk stops, and two low plucks go under the water
    b.play("steel guitar", [(ruler, 1.0, "A2", 0.55), (said["wet"], 1.6, ["F2", "C3"], 0.65)])
    b.play("upright bass", [(said["wet"], 1.6, "F1", 0.6)])
    # the walker sets out again
    for i in range(int((end - nobody) / 0.6)):
        b.play("steel guitar", [(nobody + 0.6 * i, 0.6, ("D3", "A3", "F#3", "A3")[i % 4], 0.42)], pan=-0.2)
    b.play("upright bass", [(nobody, end - nobody, "D2", 0.45)])
    b.play("steel guitar", [(end, seconds - end - 0.1, ["D3", "A3", "D4", "F#4"], 0.55)])
    b.play("recorder", [(end + 0.1, seconds - end - 0.2, "D6", 0.3)], pan=0.3, gain=-8)
    b.play("upright bass", [(end, seconds - end - 0.1, "D2", 0.55)])
    bed = b.render(seconds)
    band.place(bed, band.level(band.hit("perc_swoosh", 0.8, 0.8), -20), 2.3, -6)
    band.place(bed, band.level(band.hit("perc_swash", 1.0, 0.8), -20), said["wet"], -6)
    voice = np.zeros_like(bed)
    band.place(voice, np.repeat((0.6 * spoken / np.abs(spoken).max())[:, None], 2, 1), 0.0)
    return bed, voice


def main(card: str, work: Path) -> None:
    """Build the two layers, then mix them onto the maker's picture."""
    work = work.resolve()
    maker, factory, film = checkout(work, card)
    sys.path.insert(0, str(factory))
    bed, voice = {"V20": v20, "V82": v82, "V86": v86, "V91": v91, "V92": v92, "V93": v93, "V95": v95, "V99": v99}[card](maker, work)
    with tempfile.TemporaryDirectory() as name:
        raw_bed, raw_voice = Path(name) / "bed.wav", Path(name) / "voice.wav"
        soundfile.write(raw_bed, bed, 48000, subtype="FLOAT")
        soundfile.write(raw_voice, voice, 48000, subtype="FLOAT")
        mix(str(film), str(raw_bed), str(raw_voice), str(work / f"{card}.mp4"), *DIPS.get(card, ()))
    soundfile.write(work / "voice.wav", voice, 48000, subtype="FLOAT")
    (work / f"{card}.bed.wav").replace(work / "bed.wav")


if __name__ == "__main__":
    main(sys.argv[1], Path(sys.argv[2]))
