# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The sound of "This traffic jam is a ghost": four notes that climb with the cars and slide back down with the jam.

    /opt/moody-tools/bin/python score.py      # writes music.wav and effects.wav beside this file

**Players.** Four people: one plucks a small string group, one bows a saw, one changes between bassoon and clarinet, and one has a
woodblock, a brush, and a triangle.

**Tune.** D F A B, always upward: that is the cars, and they are plucked. The ghost has the same four notes the other way, B A F D, on
the saw and in one long slide. The hook has both at once. On the rewind the saw runs its slide backward into a lamp. In the quiet
second after "backward" the two meet: each note up in the strings is a note down in the saw. At the gap the cars play D F A and
leave the fourth note out; the saw reaches up for it, does not find it, and falls through the whole tune one last time, into breath.

**Harmony.** D minor with a natural sixth, which is sly rather than sad. From the robot car on, the F is an F sharp, and the same tune is
kind. On "moody.tools" the strings climb it once more, the fourth note comes after all, and the ghost hums its own in major, asleep.

**Counting.** Twenty-two even plucks stand for the twenty-two cars. A woodblock taps on every car that brakes, and it is quiet from the
moment the yellow car keeps its distance.

**The saw.** No set has one, so its part is played on its nearest relative, a wine glass that is rubbed until it sings. `loop` lays
pieces of the recording end to end, and `saw` plays them faster and slower along a drawn line, with the shake of a knee under the blade.

**Place.** Noon on dry ground: insects in the grass, tires on asphalt (surf, narrowed), and small engines (a bee, played slower). In the
evening the crickets come closer and the engines go home.

**Time.** All times are seconds of the film, taken from the picture. The picture runs for 30.7 seconds, and a film may not pass 30, so
the film uses its first 899 frames: `ffmpeg -i picture.mp4 -c copy -frames:v 899 picture-30.mp4`.

Used: MuseScore General (MIT; S. Christian Collins, Frank Wen, and others) for plucked strings, bassoon, clarinet, woodblock, brush, and
triangle. Sonic Pi's samples (CC0) `ambi_glass_rub` (ani_music), `ambi_sauna` (hullum), `perc_till` (Zott820), and `tabla_ghe1`, `tabla_ke2`,
`tabla_re`, `tabla_te1`, and `tabla_tun1` (dio_333). US National Park Service (public domain, nps.gov) `crickets`, `bee` (Yosemite), and
`ocean` (Olympic National Park).
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from scipy.ndimage import gaussian_filter1d, uniform_filter1d
from scipy.signal import butter, istft, sosfilt, stft

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "tools"))
from band import FIELD, RATE, Band, Note, hit, mix, number, place, read  # noqa: E402

SECONDS = 899 / 30
NEED = round(SECONDS * RATE)
CARS = [4.12 + n * .1341 for n in range(22)]
"""One pluck for each car of the first test."""

PINGS = (21.8, 22.67, 23.54)
"""When a ring leaves the robot car, as the picture computes it."""

LAST_GHOSTS = (24.72, 24.88, 25.02, 25.17, 25.38)
"""When the small ghosts on the highways go out."""

Points = list[tuple[float, float]]


def steps(start: float, long: float, notes: str, strengths: list[float], ring: float = 1.6) -> list[Note]:
    """Even plucks from `start`, one each `long` seconds; a dot is a rest."""
    return [(start + n * long, long * ring, name, touch) for n, (name, touch) in enumerate(zip(notes.split(), strengths, strict=True)) if name != "."]


def plucked(band: Band) -> None:
    """The cars: always upward."""
    band.play("pizzicato", [
        # Four and four, a brake tap on every second pluck, and a halt when the ghost looks up.
        (0, .9, ["D2", "D3", "A3"], .74), *steps(.35, .35, "F3 A3 B3 D3 F3", [.46, .52, .56, .5, .42]),
        (2.12, .5, "D6", .5), (2.8, .5, ["D2", "A2"], .46), (3.12, .3, "F3", .38),
        # Gone, into one lamp.
        (4.1, .5, "D6", .56),
        # Twenty-two cars, a little too even.
        *[(at, .22, note, .4 + .05 * (n % 4 == 0) + .006 * n) for n, (at, note) in enumerate(zip(
            CARS, "D3 F3 A3 B3 E3 G3 B3 C4 F3 A3 C4 D4 G3 B3 D4 E4 A3 C4 E4 F#4 B4 D5".split(), strict=True))],
        (4.12, 1.0, "D2", .52), (5.19, 1.0, "F2", .48), (6.27, .8, "A2", .5),
        # One slows, one slows more, one stops: the same climb, each time later and heavier.
        (7.1, .5, "D2", .4), *steps(7.44, .24, "D3 F3 A3 B3", [.46, .38, .36, .3]),
        *steps(8.5, .3, "C#3 E3 G3", [.54, .44, .4]), (8.5, .8, "A2", .4),
        (9.36, .5, ["A2", "G3", "Bb3"], .68), (9.9, .25, ["A2", "C#3"], .74),
        (10.49, .2, "A2", .34), (11.08, .2, "A2", .3),
        # Forward: twelve steps up the ring, and on through the quiet, where they are heard alone with the saw.
        *steps(11.654, .2957, "D2 F2 A2 B2 D3 F3 A3 B3 D4 F4 A4 B4", [.54, .46, .5, .5, .54, .48, .5, .5, .62, .62, .64, .7]),
        (11.36, .5, ["D2", "A2"], .5), (14.02, .8, ["D2", "D3"], .5), (14.61, .6, "A2", .42),
        # Closer: it feeds.
        (15.12, .5, ["D2", "A2"], .6), (15.45, .3, "F2", .38), (15.75, .5, ["Bb1", "Bb2"], .5), (16.15, .3, "D3", .34), (16.42, .3, "F3", .36),
        (16.7, .5, ["G#2", "D3"], .6), (17.45, .2, ["A2", "C#3"], .56),
        # A gap, one note wide.
        *steps(17.92, .3, "D3 F3 A3 .", [.44, .4, .44, 0], .8), *steps(19.12, .3, "D3 F3 A3 .", [.34, .3, .32, 0], .8),
        # Evening: the F is an F sharp.
        *steps(21.22, .29, "D3 F#3 A3 B3 G2 D3 E3 B3 A2 E3 A3 C#4", [.58, .44, .46, .46, .54, .42, .42, .44, .52, .42, .46, .5]),
        (21.22, .9, "D2", .56), (23.88, .5, ["F#4", "A4"], .4), (24.12, .3, "C#3", .34),
        # What the robot leaves behind it goes out from the top.
        *[(at, .3, note, touch) for at, note, touch in ((22.52, "B6", .4), (22.8, "A6", .36), (23.12, "F#6", .32), (23.46, "D6", .28))],
        # Dusk, and one last small terror.
        *steps(24.41, .29, "B2 D3 F#3 A3", [.52, .42, .44, .46]), (24.41, .8, "B1", .44),
        (25.95, .4, ["E2", "Bb2"], .5),
        # Warm under the invitation.
        *steps(26.45, .29, "G2 D3 F#3 B3", [.54, .42, .44, .46]),
        # Left, right, a shrug, and two hops home.
        (27.5, .3, "E4", .42), (27.91, .3, "C#5", .5), (28.13, .45, ["A2", "G3"], .5), (28.46, .15, "C#4", .44),
        (28.64, 1.9, ["D2", "D3"], .6), (28.83, 1.8, ["A2", "F#3"], .5), (29.03, 1.7, "A3", .52), (29.25, 1.5, ["D3", "F#3", "B3"], .64),
    ], gain=3.0, pan=-.22)


def reeds(band: Band) -> None:
    """A bassoon until the evening, then a clarinet; the bassoon is needed once more."""
    band.play("bassoon", [
        # The ghost's four notes, creeping, against the cars.
        (.05, .55, "B2", .44), (.72, .55, "A2", .4), (1.42, .5, "F2", .4), (2.86, .42, "D2", .42),
        (4.14, 1.0, "D3", .3), (5.2, 1.0, "C3", .3), (6.28, .7, "E3", .32),
        (7.44, .22, "E3", .4), (8.5, .62, "C#3", .46), (9.36, .5, "Bb2", .6),
        (11.36, 1.1, "D3", .32), (12.54, 1.1, "C3", .34), (13.72, 1.25, ["D2"], .42),
        # Creeping up on its dinner.
        (15.12, .2, "B2", .46), (15.42, .2, "A2", .44), (15.74, .42, "F2", .5), (16.2, .12, "E2", .44), (16.42, .12, "F2", .46), (16.72, .6, "D2", .5),
        # It takes a breath, shows its teeth, and shakes.
        *[(25.6 + .062 * n, .07, note, .5 + .05 * n) for n, note in enumerate(["D2", "F2", "G#2", "B2", "D3"])],
        (25.94, .52, "Bb1", .95), *[(26.47 + .1 * n, .07, ("B1", "Bb1")[n % 2], .44 - .035 * n) for n in range(8)],
        (28.15, .3, "A2", .36), (28.64, 2.2, "D2", .4),
    ], gain=-3.0, pan=.2, swell=.2, lay=-25)
    band.play("clarinet", [
        (20.95, .3, "A3", .34), (21.22, .95, "D4", .44), (22.1, .5, "B3", .4), (22.67, .6, "D4", .44), (23.25, .3, "C#4", .4),
        # The cars' last three steps, out in the open.
        (23.56, .28, "E4", .44), (23.82, .28, "A4", .56), (24.1, .36, "B4", .58), (24.44, .9, "D4", .4), (25.3, .4, "C#4", .34),
        (26.45, .82, "B3", .42), (27.3, .42, "A3", .38), (28.13, .5, "E3", .36), (28.64, 2.2, "F#3", .44),
    ], gain=-1.0, pan=.26, swell=.3, lay=-30)


def struck(band: Band) -> None:
    """Woodblock for each car that brakes, a brush for the road, a triangle for the robot."""
    band.drums([
        (0, "low woodblock", .4), (.7, "high woodblock", .5), (1.4, "low woodblock", .44), (2.1, "high woodblock", .48), (2.8, "low woodblock", .42),
        (7.44, "low woodblock", .34), (8.5, "low woodblock", .48), (9.36, "high woodblock", .6), (9.95, "high woodblock", .46), (10.54, "low woodblock", .36), (11.13, "low woodblock", .28),
        (15.75, "high woodblock", .5), (16.7, "low woodblock", .54),
    ], gain=7.0, lay=0)
    band.drums([
        *[(4.12 + .5364 * n, "brush", (.2, .3)[n % 2]) for n in range(6)],
        *[(11.95 + .5914 * n, "brush", (.32, .22)[n % 2]) for n in range(5)],
        *[(21.22 + .29 * n, "brush", (.34, .14, .26, .16)[n % 4]) for n in range(15) if n not in (5, 11)],
        *[(26.45 + .29 * n, "brush", (.28, .12, .2, .12)[n % 4]) for n in range(4)], (28.64, "brush", .26), (28.98, "brush", .16),
    ], kit="brush", gain=2.0)
    band.drums([(at, "triangle", touch) for at, touch in zip(PINGS, (.34, .3, .26), strict=True)], gain=1.0, lay=0)


def music() -> np.ndarray:
    """The four players without the saw."""
    band = Band(bpm=60, seed=22, loose=.8, room=.4)
    plucked(band)
    reeds(band)
    struck(band)
    return band.render(SECONDS)


def filtered(sound: np.ndarray, kind: str, hertz: float | list[float], order: int = 2) -> np.ndarray:
    """The sound through a filter."""
    return sosfilt(butter(order, hertz, kind, fs=RATE, output="sos"), sound, axis=0)


def drawn(sound: np.ndarray, points: Points) -> np.ndarray:
    """The sound, first set to an RMS of 0 dBFS, at the loudness in dBFS that `(second, dB)` points draw."""
    now = np.arange(len(sound)) / RATE
    return sound / np.sqrt(np.mean(sound ** 2)) * 10 ** (np.interp(now, *zip(*points, strict=True)) / 20)[:, None]


def loop(source: np.ndarray, need: int, long: float, over: float, seed: int) -> np.ndarray:
    """`need` samples of pieces from anywhere in `source`, about `long` seconds each and `over` seconds into one another."""
    rng, total, lap, at = np.random.default_rng(seed), np.zeros((need + 4 * RATE, 2)), round(over * RATE), 0
    while at < need:
        size = min(round(long * rng.uniform(.85, 1.15) * RATE), len(source) - 1)
        first = rng.integers(0, len(source) - size)
        edge = np.minimum(1, np.minimum(np.arange(size), np.arange(size)[::-1]) / lap)[:, None] ** .5
        total[at : at + size] += source[first : first + size] * edge
        at += size - lap
    return total[:need]


def saw(line: Points, loud: Points, seed: int = 5) -> np.ndarray:
    """A bowed saw along `line`, `(second, note)`, at the loudness `loud`, `(second, dB)`.

    The recorded glass sings at 739 Hz. Its strokes are evened out and laid end to end once; then a reading point runs
    through them as fast as the pitch asks, so a slide is a slide of the recording and not a row of notes. The hand rounds the
    corners of the line, and its shake grows where a note is held.
    """
    now = np.arange(NEED) / RATE
    pitch = gaussian_filter1d(np.interp(now, *zip(*line, strict=True)), .045 * RATE)
    held = np.exp(-uniform_filter1d(np.abs(np.gradient(pitch) * RATE), RATE // 5) / 7)
    rng = np.random.default_rng(seed)
    stray = np.interp(now, np.arange(64) / 2, rng.normal(0, 1, 64))
    shake = (.1 + .26 * held) * np.sin(2 * np.pi * np.cumsum(5.5 + .35 * stray) / RATE)
    pace = 440 * 2 ** ((pitch + shake + .05 * stray - 69) / 12) / 739.0
    source = hit("ambi_glass_rub")[round(.1 * RATE) : round(3.0 * RATE)]
    strokes = np.sqrt(uniform_filter1d(np.mean(source ** 2, axis=1), RATE // 12))
    source = source / np.maximum(strokes, .1 * strokes.max())[:, None] ** .8
    where = np.cumsum(pace)
    glass = loop(source, int(where[-1]) + RATE, 1.0, .3, seed)
    sound = np.stack([np.interp(where, np.arange(len(glass)), glass[:, c]) for c in (0, 1)], axis=1)
    sound = filtered(sound / np.sqrt(np.mean(sound ** 2)), "lowpass", 4200)
    return sound * 10 ** (gaussian_filter1d(np.interp(now, *zip(*loud, strict=True)), .02 * RATE) / 20)[:, None]


def ghost() -> np.ndarray:
    """The saw's whole part."""
    def n(name: str) -> float:
        return float(number(name))
    line = [
        # Down past the cars, one eye open, and on down.
        (0, n("F6")), (.5, n("F6")), (1.5, n("D6")), (1.98, n("D6")), (2.15, n("F6")), (2.62, n("E6")), (2.86, n("C6")),
        (2.95, n("B5")), (3.08, n("A5")), (3.2, n("F5")), (3.32, n("D5")), (3.42, n("D5")), (4.05, n("D7")), (4.1, n("D7")),
        # The yawn.
        (9.9, n("A4")), (10.38, n("A4")), (10.68, n("B5")), (10.84, n("B5")), (11.06, n("F5")), (11.28, n("D4")), (11.4, n("D4")),
        # Backward.
        (11.6, n("F6")), (12.4, n("F6")), (13.2, n("D6")), (13.75, n("D6")), (14.0, n("B5")), (14.24, n("B5")), (14.32, n("A5")), (14.53, n("A5")),
        (14.62, n("F5")), (14.82, n("F5")), (14.93, n("D5")), (15.12, n("D5")), (15.3, n("D4")),
        # Fed, and fatter.
        (15.6, n("D4")), (15.8, n("C#4")), (16.1, n("E4")), (16.35, n("C#4")), (16.62, n("E4")), (16.9, n("D4")), (17.4, n("D4")),
        # One thin arm.
        (18.2, n("C6")), (18.45, n("C6")), (19.3, n("E6")), (19.55, n("E6")), (19.72, n("D6")), (19.84, n("B5")), (20.1, n("B5")), (20.24, n("A5")), (20.44, n("A5")),
        (20.6, n("F5")), (20.78, n("F5")), (20.98, n("D5")), (21.2, n("D5")),
        # It deflates; it dreams.
        (27.95, n("F#6")), (28.12, n("F#6")), (28.65, n("C6")), (28.9, n("B4")), (29.36, n("B4")), (29.45, n("A4")), (29.56, n("A4")), (29.66, n("F#4")), (30, n("F#4")),
    ]
    loud = [
        (0, -36), (.12, -31), (1.6, -33), (1.98, -34), (2.15, -28), (2.6, -31), (2.9, -23), (3.3, -22), (3.42, -26), (3.6, -25), (4.0, -33), (4.08, -70),
        (10.32, -70), (10.42, -26), (10.7, -16), (10.95, -17), (11.2, -25), (11.32, -70),
        (11.62, -70), (11.95, -34), (12.4, -30), (13.6, -28), (13.98, -20), (14.1, -17), (14.9, -17), (15.08, -24), (15.12, -70),
        (15.7, -70), (15.8, -33), (16.1, -28), (16.6, -28), (16.95, -70),
        (18.33, -70), (18.55, -36), (19.35, -29), (19.55, -28), (19.86, -23), (20.1, -22), (20.5, -26), (20.85, -33), (21.12, -70),
        (28.02, -70), (28.14, -33), (28.6, -40), (28.68, -70), (29.18, -70), (29.34, -26), (30, -25),
    ]
    return saw(line, loud) * [.92, 1.08]


def carve(source: np.ndarray, seconds: float, bands: list[tuple[float, float, float, float]], shape: Points, side: float = 0.0) -> np.ndarray:
    """`seconds` cut out of a recording, with its loudest moment at 0 dBFS.

    Each of `bands` is `(Hz at the start, Hz at the end, width as a part of it, strength)`, and `shape` holds `(part of the length, loudness)`.
    """
    need = round(seconds * RATE)
    where, when, grains = stft(source.mean(axis=1)[:need], RATE, nperseg=512, noverlap=384)
    part, mask = np.clip(when / seconds, 0, 1), np.zeros(grains.shape)
    for first, last, width, strength in bands:
        center = first * (last / first) ** part
        mask += strength * np.exp(-.5 * ((where[:, None] - center) / (center * width)) ** 2)
    sound = istft(grains * mask, RATE, nperseg=512, noverlap=384)[1]
    sound = np.pad(sound, (0, max(0, need - len(sound))))[:need] * np.interp(np.linspace(0, 1, need), *zip(*shape, strict=True))
    return np.sqrt([1 - side, 1 + side]) * sound[:, None] / np.max(np.abs(sound))


def slower(sound: np.ndarray, pace: float) -> np.ndarray:
    """A recording played `pace` times as fast, and as much higher."""
    return np.stack([np.interp(np.arange(0, len(sound) - 1, pace), np.arange(len(sound)), sound[:, c]) for c in (0, 1)], axis=1)


def road() -> np.ndarray:
    """The desert around the ring: insects, tires, and small engines, nearer when the camera is."""
    grass = filtered(loop(read(FIELD / "crickets.mp3")[4 * RATE : 26 * RATE], NEED, 6, 1, 1), "bandpass", [2500, 7000], 3)
    grass = drawn(grass, [(0, -44), (3.4, -45), (7, -45), (15, -44), (17.8, -44), (19.9, -39), (20.9, -39), (21.3, -45), (24, -44), (25.8, -40), (28.3, -40), (30, -37)])
    tires = filtered(loop(slower(read(FIELD / "ocean.mp3")[RATE : 6 * RATE], .8), NEED, 2.2, .8, 2), "bandpass", [160, 1100])
    tires = drawn(tires, [(0, -37), (3.3, -38), (4.2, -46), (6.2, -46), (7.2, -38), (9.3, -37), (9.95, -46), (11.1, -46), (12.2, -47), (15.05, -46), (15.15, -38), (17.4, -38),
                          (19.8, -35), (21.0, -34), (21.3, -46), (24, -47), (25.8, -43), (26.2, -41), (30, -39)])
    motors = filtered(loop(slower(read(FIELD / "bee.mp3")[round(.5 * RATE) : round(2.4 * RATE)], .62), NEED, 1.1, .35, 3), "bandpass", [90, 1300])
    motors = drawn(motors, [(0, -42), (3.3, -42), (3.45, -52), (4.1, -39), (6.2, -38), (7.2, -38), (9.4, -41), (9.95, -45), (11.3, -45), (12, -48), (15.05, -48), (15.15, -43), (17.5, -42),
                            (20, -39), (21.1, -39), (21.3, -50), (24, -48), (25.2, -60), (30, -60)])
    return grass + tires[:, ::-1] + motors


def effects() -> np.ndarray:
    """What the picture touches, each on its frame."""
    total, steam, wood = np.zeros((NEED, 2)), hit("ambi_sauna"), hit("tabla_ke2")
    tooth = hit("perc_till", .9)[round(.024 * RATE) :][: round(.05 * RATE)] * np.exp(-np.linspace(0, 6, round(.05 * RATE)))[:, None]
    rubber, rng, now = np.zeros((round(.6 * RATE), 2)), np.random.default_rng(4), 0.0
    while now < .46:   # a tire that sticks and slips
        place(rubber, hit("tabla_re", 2.3, .03)[round(.004 * RATE) :], now, 20 * np.log10(np.sin(np.pi * (.08 + .85 * now / .46)) * rng.uniform(.6, 1)))
        now += rng.uniform(.9, 1.1) / np.interp(now, [0, .46], [150, 70])
    for sound, at, gain in (
        (filtered(rubber, "bandpass", [500, 2600]) * 3, 9.42, -16),
        # Two gulps.
        (filtered(hit("tabla_ghe1", .95, .32), "lowpass", 1300), 15.93, -13), (filtered(hit("tabla_ghe1", 1.12, .3), "lowpass", 1300), 16.38, -14),
        # The warm air takes it.
        (carve(steam[RATE // 2 :], 1.25, [(700, 1300, .35, 1), (1700, 2900, .3, .5)], [(0, 0), (.35, 1), (.6, .7), (1, 0)], -.3), 19.85, -29),
        # The street lamp.
        (tooth, 24.62, -20), (tooth * .5, 25.33, -20),
        *[(filtered(hit("tabla_tun1", pitch, .12), "lowpass", 2600) * side, at, -20) for at, pitch, side in zip(
            LAST_GHOSTS, (2.5, 2.25, 2.0, 1.8, 1.5), ([1, .4], [.4, 1], [1, .5], [.5, 1], [.8, .8]), strict=True)],
        # Two hops, and down.
        (filtered(wood, "lowpass", 2500), 28.62, -15), (filtered(wood, "lowpass", 2000), 28.82, -18),
        # Asleep: one breath in, one out.
        (carve(steam[RATE:], .5, [(900, 1200, .3, 1)], [(0, 0), (.6, 1), (1, 0)], .3), 29.28, -31), (carve(steam[2 * RATE :], .55, [(800, 500, .3, 1)], [(0, 0), (.25, 1), (1, 0)], .3), 29.7, -29),
    ):
        place(total, sound, at, gain)
    return total


def ride(sound: np.ndarray) -> np.ndarray:
    """The group with a hand on the fader: closer while somebody speaks, since the mix takes it back there, and as it is in between."""
    turns = [(0, 0), (.5, 5), (1.5, 4), (1.8, 6), (2.6, 4), (2.9, 1), (3.6, 2), (4.1, 6), (5, 2), (5.5, 6), (6.3, 2), (6.5, 3), (7.1, 5), (9.3, 5), (10, 2), (11.2, 0),
             (11.5, 6), (12.3, 2), (12.9, 4), (13.2, 7), (13.7, 1), (14, 3), (15.1, 0), (15.5, 6), (16.9, 4), (17.3, 5), (17.45, -1), (17.7, 0), (17.9, 8), (19.4, 7), (19.7, 1), (21.2, 0),
             (21.5, 7), (22.2, 5), (23.3, 6), (23.6, 3), (24.3, 1), (24.6, 7), (25.5, 7), (25.9, 3), (26.4, 3), (26.6, 8), (27.5, 7), (28, 3), (28.6, 8), (28.9, 4), (29.4, 4), (29.6, 5), (30, 6)]
    return sound * 10 ** (np.interp(np.arange(len(sound)) / RATE, *zip(*turns, strict=True)) / 20)[:, None]


def main() -> None:
    """Write both layers beside the film."""
    mix(HERE / "music.wav", ride(music()), ghost(), road())
    mix(HERE / "effects.wav", effects())


if __name__ == "__main__":
    main()
