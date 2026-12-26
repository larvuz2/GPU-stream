# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The sound of "No GPS satellite knows where you are": four notes that are a tune once they agree.

    /opt/moody-tools/bin/python score.py      # writes music.wav and effects.wav beside this file

**Players.** Harp, clarinet, a bowed contrabass, and one percussionist between a celesta and a vibraphone.

**Tune.** Each clock owns one note: amber is E on the celesta, rose is B on the harp, mint is A on the vibraphone, and pale
blue is F sharp on the clarinet. In the hook the harp plays three of them and waits for the fourth, which does not come. Over
the Earth all four sound, each whenever its clock beats. On the map they gather one by one, never quite together, while
the bass climbs under them by half steps, B, C, C sharp. On "fits" it reaches D, all land at once, and the same four notes are a
chord of home. In the quiet after it they are heard as a tune for the first time, each player with one note, and the
last is the lamp. From there the tune belongs to the walk: the dot blinks it, the clarinet carries it over the
finished map, and it ends on the bright window with a borrowed minor chord just before.

**Harmony.** The tune hardly changes; the bass gives it a new meaning each time. Over C (the sky, and later the street) its F sharp is
strange, over G it is far away, and over D it is home. Where the ground is missing, so are the four notes: a B flat, and then nobody.

**Time.** All times are seconds, taken from the picture. `SKY` holds the beats of the four clocks and `DOT` the blinks of the dot, as
the picture computes them, and `walk` counts the walker's steps, which slow down a little toward the last chord.

**Place.** Wind on a ridge: recorded surf, slowed and heard through two wandering openings, with a little grass in it. It
thins out above the Earth and in the view from above. At the end a loon calls across the sea of fog. Its two notes are a
minor third apart; slowed a little they are B and D, and the D comes with the last chord.

**Objects.** The dog's one bark is a raven's croak, slowed and cut short, with the hills answering twice.

Used: MuseScore General (MIT; S. Christian Collins, Frank Wen, and others) for all instruments. Sonic Pi's samples `tabla_re`,
`tabla_ke2`, and `tabla_te1` (CC0; dio_333), `perc_till` (CC0; Zott820), and `ambi_sauna` and `perc_door` (CC0; hullum). US
National Park Service (public domain, nps.gov) `ocean` (Ocean, Olympic National Park), `loon`, `raven`, and `fire` (Maple Fire, Yellowstone).
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from scipy.signal import butter, istft, sosfilt, stft

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "tools"))
from band import FIELD, RATE, Band, Note, hit, mix, place, read  # noqa: E402

SECONDS = 28.8
SKY = {"amber": (4.0, 5.3), "rose": (3.65, 4.7, 5.75), "mint": (3.66, 4.78, 5.9), "blue": (3.9, 5.45)}
"""When each clock sends a ring while all four are seen over the Earth."""

DOT = (14.88, 15.5, 16.12, 16.74)
"""When the dot on the empty page blinks, in the colors of the four clocks in turn."""

STEPS = [(0, 21.58), (5, 24.49), (8, 26.3), (10, 27.5)]
"""Steps of the walk and the seconds they fall on; between two of them the pace is even."""


def walk(notes: list[Note]) -> list[Note]:
    """Notes in steps of the walk, as seconds of the film."""
    def when(step: float) -> float:
        return float(np.interp(step, *zip(*STEPS, strict=True)))
    return [(when(at), when(at + long) - when(at), what, strength) for at, long, what, strength in notes]


def run(start: float, seconds: float, notes: str, soft: float, loud: float, bend: float = .85) -> list[Note]:
    """Fingers over neighboring strings, a little quicker toward the end, from `soft` to `loud`; every string rings on."""
    names = notes.split()
    return [(start + seconds * (n / (len(names) - 1)) ** bend, 1.1, name, soft + (loud - soft) * n / (len(names) - 1)) for n, name in enumerate(names)]


def music() -> np.ndarray:
    """The piece, as long as the picture, without its clarinet."""
    band = Band(bpm=60, seed=20, loose=.8, room=.5)
    band.play("harp", [
        # Three notes, and a wait for the fourth.
        (.02, 2.2, ["E2", "B2", "E3"], .62), (.66, 1.4, "B3", .5), (1.3, 1.6, "A3", .54), (2.05, 1.2, "E3", .36),
        # Up through the fog, on strings that thin out.
        *run(2.4, .5, "E3 G3 B3 D4 E4 F#4 G4 B4 D5", .52, .42), *run(3.0, .58, "D6 E6 G6 B6", .34, .2),
        # Rose over the Earth, and what lies under her.
        (3.62, 2.2, ["C2", "G2", "C3"], .5), *[(at, 1.0, "B3", touch) for at, touch in zip(SKY["rose"], (.52, .46, .4), strict=True)],
        # Two rings come down, and each sends a line back to its clock: the second is longer.
        (6.02, 1.6, ["G2", "D3"], .44), (6.86, .9, ["E3", "B3"], .4), *run(7.35, .46, "G3 A3 B3 D4 E4", .34, .5),
        (7.18, .6, "D3", .3), (8.08, .9, ["A2", "E3", "B3"], .5), *run(8.43, .56, "A2 C#3 E3 F#3 A3 B3 C#4 E4 A4 B4 E5 A5", .34, .54, 1.0), (9.02, .8, "B5", .56),
        # On the map: the bass in steps, and rose again each time that somebody joins.
        (9.2, .9, ["B1", "B2"], .5), (9.62, .7, "F#3", .28), (10.12, .7, ["C2", "C3", "B3"], .54), (10.94, .6, ["C#2", "C#3", "B3"], .5), (11.67, .4, "B3", .5),
        # It fits.
        (12.3, 2.4, ["D2", "A2", "D3", "F#3", "B3"], .88),
        (12.72, .9, "D4", .4), (12.86, .9, ["A3", "E5"], .42), (13.16, 1.2, ["D4", "B5"], .86), (13.75, 1.4, ["D2", "A2", "F#3"], .5), (14.0, .5, "A3", .32),
        # Four bars, four fingers that stop their strings.
        (14.55, .1, "F#3", .5), (14.8, .1, "E3", .46), (15.05, .1, "D3", .42), (15.3, .12, "B2", .46),
        (15.52, 1.2, ["G2", "D3"], .3), (16.14, .9, "B3", .24), (16.62, .5, ["D4", "A4"], .28),
        # A chord from somewhere else, and a step onto nothing.
        (17.0, .5, ["Bb2", "G3"], .4), (17.2, .16, "D3", .34), (17.36, .1, "E4", .36),
        # The page fills, and the hills with it.
        *run(19.15, .74, "G2 B2 D3 F#3 G3 B3 D4 E4", .34, .56), *run(19.98, .42, "D6 E6 F#6 A6", .3, .36),
        (20.46, .7, ["A2", "E3", "G3"], .44), (20.9, .5, "C#4", .34), (21.08, .5, ["A2", "D4"], .36),
        # The walk: a low string for one foot, two fingers for the other.
        *walk([
            (0, 1.6, ["D2", "D3"], .56), (.52, .8, "A2", .3), (1, .8, ["F#3", "B3"], .4), (1.5, .5, "A2", .3),
            (2, 1.6, ["C2", "C3"], .56), (2.5, .8, "G2", .32), (3, .8, ["E3", "B3"], .42), (3.52, .5, "D4", .32),
            (4, 1.2, ["B1", "B2"], .52), (4.5, .6, "G3", .34), (5, 1.0, ["A2", "E3"], .48), (5.42, .6, "B3", .36),
            (6, 1.8, ["D2", "A2", "F#3"], .5), (6.6, .8, "A3", .32), (7.1, .8, ["D3", "B3"], .34), (7.6, .6, "A3", .28),
            (8, 1.3, ["G2", "D3", "B3"], .46),
        ]),
        # The last time round, over a borrowed Bb, onto the window.
        (26.92, .8, ["F#4", "B5"], .74), (27.18, .4, ["Bb3", "D4"], .4),
        (27.5, 3, ["D2", "A2", "D3", "A3", "D4"], .74), (27.78, 2, "F#4", .4), (27.96, 2, "B4", .42), (28.16, 2, "E5", .4), (28.4, 2, "A5", .34),
    ], gain=0.0, pan=.22)
    band.play("celesta", [
        # Amber, whenever his ring comes by.
        (.42, 1, "E6", .52), (1.2, .7, "E6", .3), (2.07, .8, "E6", .44),
        *[(at, 1, "E6", touch) for at, touch in zip(SKY["amber"], (.56, .46), strict=True)],
        (5.98, .6, "E6", .34), (6.86, .8, "E6", .6), (7.86, .9, ["E6", "B6"], .46),
        (9.2, 1, "E6", .54), (10.2, .7, "E6", .44), (10.88, .6, "E6", .46), (11.59, .4, "E6", .5),
        (12.3, 1.2, ["E6", "B6"], .72), (12.86, 1, ["E5", "E6"], .62),
        # The dot.
        *[(at, .9, note, touch) for at, note, touch in zip(DOT, ("E6", "B6", "A6", "F#6"), (.4, .38, .36, .4), strict=True)],
        # The window, and the hill at foot's pace.
        (19.84, 1, ["E6", "B6"], .5), (21.08, .6, "F#6", .3),
        *walk([(0, .9, "E6", .5), (1, .5, "B6", .42), (1.5, .5, "A6", .4), (2, 1.2, "F#6", .5), (3.5, .5, "D6", .3), (4, .6, "E6", .44), (4.5, .5, "F#6", .36), (5, .8, "D6", .42)]),
        (26.6, .9, ["E5", "E6"], .52), (27.5, 2, ["E6", "B6"], .5),
    ], gain=2.5, pan=-.3)
    band.play("vibraphone", [
        # Mint.
        *[(at, 1.0, "A3", touch) for at, touch in zip(SKY["mint"], (.46, .42, .34), strict=True)],
        (6.9, 1.0, "D4", .26), (8.1, .8, "C#4", .28),
        (10.8, .7, "A3", .54), (11.76, .3, "A3", .5), (12.3, 1.0, ["A3", "D4"], .66), (13.45, 1.3, ["F#4", "A5"], .8), (13.78, .7, "D4", .3),
        (16.74, .5, ["B3", "F#4"], .3),
        (19.84, .9, ["F#3", "B3"], .42), (20.47, .6, ["D4", "G4"], .36), (21.09, .5, ["C#4", "E4"], .32),
        *walk([(2, 1.2, ["F#3", "B3"], .3), (5.4, .7, ["D4", "G4"], .32), (6.05, .9, "D4", .28)]),
        (27.2, .3, ["D4", "A5"], .68), (27.5, 2, ["F#4", "A4"], .46),
    ], gain=3.0, pan=-.42)
    band.play("contrabass", [
        # These bows need a sixth of a second to speak, so they start that much ahead.
        (.1, 2.3, ["E2", "B2"], .4), (2.5, 1.05, "D3", .36), (3.6, 2.3, ["C2", "G2"], .5),
        (6.0, 2.0, ["G2", "D3"], .42), (8.05, 1.05, ["A2", "E3"], .42),
        (9.2, .92, "B2", .42), (10.12, .82, "C3", .48), (10.94, 1.0, "C#3", .56),
        (12.3, 2.1, ["D2", "D3"], .5), (15.5, 1.4, "G2", .28), (17.0, .5, "Bb2", .36),
        (19.2, 1.22, ["G2", "D3"], .44), (20.42, 1.1, "A2", .44),
        *walk([(0, 1.95, "D3", .42), (2, 1.95, "C3", .44), (4, .98, "B2", .42), (5, .98, "A2", .42), (6, 1.95, ["D2", "A2"], .42), (8, 1.4, ["G2", "D3"], .42)]),
        (27.12, .4, ["G2", "Bb2"], .42), (27.48, 4, ["D2", "A2"], .42),
    ], gain=1.0, pan=0, swell=.25, lay=-150)
    return band.render(SECONDS)


def reed() -> np.ndarray:
    """The clarinet, some way off in the fog, which keeps the edge of its high notes to itself."""
    band = Band(bpm=60, seed=6, loose=.8, room=.55)
    band.play("clarinet", [
        # Pale blue: low while somebody speaks.
        (3.9, 1.1, "F#3", .4), (5.45, .7, "F#3", .36), (11.5, .54, "F#3", .56), (12.3, .5, "F#3", .56),
        # The fourth note at last.
        (13.75, .66, "F#5", .95),
        # The dog has its doubts.
        (17.7, .13, "E4", .3), (17.82, .3, "Eb4", .34),
        # The tune whole, over the finished map.
        (20.16, .3, "E4", .46), (20.46, .32, "B4", .56), (20.78, .3, "A4", .54), (21.08, .3, "F#4", .46),
        # Beside the walk, one step up at a time, and in through the door.
        *walk([(0, 1.9, "A3", .38), (2, 1.9, "B3", .42), (4, .9, "D4", .42), (5, .42, "C#4", .4)]),
        (24.74, .3, "B4", .44), (25.04, .5, "A4", .44), (25.6, .9, "F#3", .3),
        (27.5, 1.6, "F#5", .9),
    ], pan=.08, swell=.3, lay=-35)
    return sosfilt(butter(4, 1000, fs=RATE, output="sos"), band.render(SECONDS), axis=0)


def ride(sound: np.ndarray) -> np.ndarray:
    """The group with a hand on the fader: closer while the four clocks sound under a voice, a little back when it has gone."""
    turns = [(0, 1), (.4, 3.5), (2.3, 3), (2.45, -2), (2.95, -2), (3.5, 4), (5.8, 4), (6.0, 1), (6.7, 3), (7.3, 3), (7.6, 0), (8.1, 2), (8.9, 0), (9.15, 0), (9.5, 4), (12.0, 5),
             (12.28, 1), (14.2, 0), (14.6, 3), (16.4, 3), (16.7, 1), (19.1, 2), (20.1, 0), (21.2, 0), (21.7, 4), (24.4, 3), (24.75, -1), (25.4, 0), (25.7, 4), (26.3, 3), (26.7, 0)]
    return sound * 10 ** (np.interp(np.arange(len(sound)) / RATE, *zip(*turns, strict=True)) / 20)[:, None]


def held(sound: np.ndarray, points: list[tuple[float, float]]) -> np.ndarray:
    """The sound, first set to an RMS of 0 dBFS, at the loudness in dBFS that `(second, dB)` points draw."""
    now = np.arange(len(sound)) / RATE
    return sound / np.sqrt(np.mean(sound ** 2)) * 10 ** (np.interp(now, *zip(*points, strict=True)) / 20)[:, None]


def openings(source: np.ndarray, bands: list[tuple[float, float, float]], spread: float, seed: int) -> np.ndarray:
    """A recording heard through a few openings `(Hz, width as a part of it, strength)` that stray by `spread` octaves about every second."""
    rng, sides = np.random.default_rng(seed), []
    for side in (0, 1):
        where, when, grains = stft(source[:, side], RATE, nperseg=2048, noverlap=1536)
        mask = np.zeros(grains.shape)
        for middle, width, strength in bands:
            knots = rng.normal(0, spread, int(when[-1]) + 3)
            center = middle * 2 ** np.interp(when, np.arange(len(knots)), knots)
            mask += strength * np.exp(-.5 * ((where[:, None] - center) / (center * width)) ** 2)
        sides.append(istft(grains * mask, RATE, nperseg=2048, noverlap=1536)[1])
    return np.stack(sides, axis=1)


def slower(sound: np.ndarray, pace: float) -> np.ndarray:
    """A recording played `pace` times as fast, and as much higher."""
    return np.stack([np.interp(np.arange(0, len(sound) - 1, pace), np.arange(len(sound)), sound[:, c]) for c in (0, 1)], axis=1)


def ridge() -> np.ndarray:
    """The wind on the ridge, the grass in it, the fire behind the door, and the loon."""
    need, over = round(SECONDS * RATE), RATE
    surf = slower(read(FIELD / "ocean.mp3")[RATE : 6 * RATE], .58)
    ramp, turned, loop = np.linspace(0, 1, over)[:, None] ** .5, surf[::-1], surf
    while len(loop) < need + RATE:   # forward and backward by turns, so that no gust comes back the same way
        loop = np.concatenate([loop[:-over], loop[-over:] * ramp[::-1] + turned[:over] * ramp, turned[over:]])
        turned = turned[::-1]
    air = held(sosfilt(butter(6, 1000, fs=RATE, output="sos"), openings(loop, [(300, .32, 1.0), (620, .26, 1.0)], .3, 6)[:need], axis=0), [
        (0, -33), (.5, -32), (1.4, -36), (2.5, -35), (3.3, -34), (4.2, -44), (5.8, -44), (6.4, -37), (9.1, -37), (9.8, -43), (12.0, -40), (12.7, -38), (13.4, -33),
        (14.1, -35), (16.8, -35), (17.6, -32), (18.5, -29), (19.1, -31), (20.5, -36), (24.6, -37), (26.3, -36), (26.9, -33), (28.8, -33)])
    grass = np.concatenate([hit("ambi_sauna")[RATE // 2 : 8 * RATE]] * 5)[:need]
    grass = held(openings(grass, [(2300, .3, 1.0), (3600, .2, .5)], .2, 9)[:need], [
        (0, -45), (.55, -39), (1.3, -48), (2.2, -43), (2.9, -90), (13.2, -90), (13.9, -45), (14.6, -90), (16.9, -90), (17.5, -46), (18.6, -42), (19.3, -90),
        (21.2, -90), (21.7, -46), (24.5, -48), (24.9, -90), (28.8, -90)])
    hearth = np.zeros((need, 2))
    place(hearth, sosfilt(butter(2, [500, 7000], "bandpass", fs=RATE, output="sos"), read(FIELD / "fire.mp3")[39 * RATE : 42 * RATE], axis=0), 24.7)
    hearth = held(hearth, [(0, -90), (24.75, -90), (25.2, -48), (26.2, -48), (26.8, -90), (28.8, -90)])
    lake = sosfilt(butter(3, [900, 1330], "bandpass", fs=RATE, output="sos"), slower(read(FIELD / "loon.mp3")[round(17.9 * RATE) : round(20.1 * RATE)], .785), axis=0)
    lake *= np.interp(np.arange(len(lake)) / RATE, [0, .2, 2.2, 2.8], [0, 1, 1, 0])[:, None]
    call = np.zeros((need, 2))
    for late, gain in ((0, 0), (.31, -9), (.67, -15)):
        place(call, lake[:, ::-1] if late else lake, 26.55 + late, gain - 25 - 20 * np.log10(np.max(np.abs(lake))))
    return air + grass + hearth + call


def carve(source: np.ndarray, seconds: float, bands: list[tuple[float, float, float, float]], shape: list[tuple[float, float]] | np.ndarray,
          pan: tuple[float, float] = (0.0, 0.0)) -> np.ndarray:
    """`seconds` cut out of a recording, with its loudest moment at 0 dBFS.

    Each of `bands` is `(Hz at the start, Hz at the end, width as a part of it, strength)`, `shape` holds
    `(part of the length, loudness)` points or a loudness for every sample, and `pan` runs from its first to its second value.
    """
    need = round(seconds * RATE)
    where, when, grains = stft(source.mean(axis=1)[:need], RATE, nperseg=512, noverlap=384)
    part, mask = np.clip(when / seconds, 0, 1), np.zeros(grains.shape)
    for first, last, width, strength in bands:
        center = first * (last / first) ** part
        mask += strength * np.exp(-.5 * ((where[:, None] - center) / (center * width)) ** 2)
    sound = istft(grains * mask, RATE, nperseg=512, noverlap=384)[1]
    sound = np.pad(sound, (0, max(0, need - len(sound))))[:need]
    sound *= shape if isinstance(shape, np.ndarray) else np.interp(np.linspace(0, 1, need), *zip(*shape, strict=True))
    angle = np.pi / 4 * (1 + np.linspace(*pan, need))
    return np.stack([np.cos(angle), np.sin(angle)], axis=1) * sound[:, None] / np.max(np.abs(sound))


def creak(seconds: float, rates: list[tuple[float, float]], pitch: float, seed: int, side: float = 0.0) -> np.ndarray:
    """A hinge or a handle that sticks and slips: one recorded tap, repeated as often a second as `rates`, `(part of the length, rate)`, says."""
    rng, tap = np.random.default_rng(seed), hit("tabla_re", pitch, .045)[round(.01 * RATE) :]
    total, now = np.zeros((round((seconds + .1) * RATE), 2)), 0.0
    while now < seconds:
        part = now / seconds
        place(total, tap, now, 20 * np.log10(np.sin(np.pi * (.06 + .88 * part)) * rng.uniform(.5, 1)))
        now += rng.uniform(.88, 1.14) / np.interp(part, *zip(*rates, strict=True))
    total = sosfilt(butter(2, [240, 2800], "bandpass", fs=RATE, output="sos"), total, axis=0) * [np.sqrt(1 - side), np.sqrt(1 + side)]
    return total / np.max(np.abs(total))


def bark() -> np.ndarray:
    """One bark, tiny and far below, and the hills that give it back twice."""
    croak = slower(read(FIELD / "raven.mp3")[round(3.93 * RATE) : round(4.13 * RATE)], .62)[: round(.21 * RATE)]
    croak = sosfilt(butter(2, [380, 1700], "bandpass", fs=RATE, output="sos"), croak, axis=0)
    croak *= np.interp(np.linspace(0, 1, len(croak)), [0, .12, .4, 1], [0, .8, 1, 0])[:, None]
    croak /= np.max(np.abs(croak))
    total = np.zeros((RATE, 2))
    for late, gain, left, right in ((0, 0, 1, 1), (.29, -10, .3, 1), (.57, -17, 1, .3)):
        place(total, sosfilt(butter(1, 1700 - 1400 * late, fs=RATE, output="sos"), croak, axis=0) * [left, right], late, gain)
    return total


def click(pitch: float) -> np.ndarray:
    """A small catch that lets go: the first tooth of an old till with a little body under it."""
    tooth = hit("perc_till", pitch)[round(.022 / pitch * RATE) :][: round(.05 * RATE)].copy()
    tooth *= np.exp(-np.linspace(0, 6, len(tooth)))[:, None]
    place(tooth, hit("tabla_ke2", 1.5 * pitch), 0, -2)
    tooth = sosfilt(butter(2, 5200, fs=RATE, output="sos"), tooth, axis=0)
    return tooth / np.max(np.abs(tooth))


def shake() -> np.ndarray:
    """A wet dog: ears that slap nine times a second, slower at the end, with water in the coat."""
    need = round(.96 * RATE)
    along = np.linspace(0, 1, need)
    turn = (np.cumsum(9.6 - 2.6 * along ** 2) / RATE) % 1
    flap = (.16 + np.exp(-5 * turn)) * np.interp(along, [0, .08, .55, .85, 1], [0, .8, 1, .5, 0])
    coat = carve(hit("ambi_sauna")[RATE:], .96, [(420, 380, .4, 1.6), (1300, 1100, .35, 1.0), (3000, 2600, .25, .35)], flap, (-.1, .1))
    rng = np.random.default_rng(3)
    for n in range(14):   # drops on the leaves
        place(coat, hit("tabla_te1", rng.uniform(2.2, 3.6), .05) * [rng.uniform(.3, 1), rng.uniform(.3, 1)], .22 + .05 * n + rng.uniform(0, .03), -17 - rng.uniform(0, 6))
    return coat


def effects() -> np.ndarray:
    """What the lamp, the dog, the phone, the feet, and the door do, each on its frame."""
    total = np.zeros((round(SECONDS * RATE), 2))
    crackle = read(FIELD / "fire.mp3")[37 * RATE : 48 * RATE]
    crackle = crackle * np.abs(crackle).max(axis=1, keepdims=True) ** .5
    door = sosfilt(butter(2, 1500, fs=RATE, output="sos"), hit("perc_door", 1.1, .7), axis=0)
    for sound, at, gain in (
        (creak(.2, [(0, 60), (.5, 95), (1, 70)], 2.1, 2, -.2), .8, -21), (creak(.24, [(0, 85), (1, 55)], 1.9, 4, -.2), 2.44, -21),
        (bark(), 5.02, -14),
        *[(click(pitch), at, -13) for at, pitch in zip((14.55, 14.8, 15.05, 15.3), (1.2, 1.08, .97, .8), strict=True)],
        (carve(crackle[RATE:], .3, [(700, 1000, .4, 1), (2100, 2700, .35, .8)], [(0, 0), (.1, 1), (.4, .3), (.55, .7), (1, 0)], (-.5, -.3)), 17.66, -16),
        (hit("tabla_te1", .9, .12), 19.12, -11),
        (creak(.44, [(0, 26), (.5, 44), (1, 30)], 1.0, 7, .35), 24.72, -17), (door * [.6, 1], 24.55, -21),
        (shake(), 25.28, -11),
    ):
        place(total, sound, at, gain)
    for n in range(5):   # boots on gravel, and the dog's nails between them
        step = carve(crackle[round((3 + 1.1 * n) * RATE) :], .17, [(620, 480, .4, 1.3), (1900, 1500, .4, 1)], [(0, 0), (.1, 1), (.3, .45), (.5, .6), (1, 0)], (-.4, -.35))
        place(total, step, 21.555 + .5818 * n, -16 - (n % 2))
        for late in (.13, .29, .46):
            nail = sosfilt(butter(2, 5000, fs=RATE, output="sos"), hit("tabla_ke2", 2.7 + .2 * ((n + round(late * 10)) % 3)), axis=0)
            place(total, nail * [.8 - .1 * n, .5 + .12 * n], 21.6 + .5818 * n + late, -27 + 1.2 * n)
    return total


def main() -> None:
    """Write both layers beside the film."""
    group = music()
    place(group, reed(), 0, -8.5)
    mix(HERE / "music.wav", ride(group), ridge())
    mix(HERE / "effects.wav", effects())


if __name__ == "__main__":
    main()
