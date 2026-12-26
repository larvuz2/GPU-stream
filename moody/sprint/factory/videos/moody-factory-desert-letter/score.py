# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The sound of "Dear rainforest, it's the desert": a letter for kalimba, answered by a forest.

    /opt/moody-tools/bin/python score.py      # writes music.wav and effects.wav beside this file

**Players.** Kalimba, cello, marimba, and one hand on a shaker. The kalimba is the desert's pen, the cello is the
distance, and the marimba is the forest, so it stays silent until there is one.

**Tune.** Five notes in six, E D A, C D, which end on a question. The kalimba asks it alone over A. The cello carries it over
the ocean on a low D, slowly. In the forest it comes back a third higher, in C and in gold, two octaves up. Then the feather
falls through a bar that nobody plays, and the kalimba writes the first line again; this time the bass moves under it,
from F through G, and the letter comes home to a C with its sixth and ninth.

**Time.** `EIGHTHS` ties the pulse (72 slow beats of three eighths a minute) to the picture: the ocean, the dust that falls in, the
leaf, the dune at nightfall, and the new line each open a bar, and the last bar slows down into the chord under
"moody.tools". `glints` are the few notes that answer an exact frame, written in seconds.

**Kalimba.** The recorded tines are damped by the hand that holds them. `ring` lifts the tail of each note, which is what a
studio's compressor does to let a small instrument sing.

**Places.** The wind over the dune is recorded surf, slowed and heard through two wandering openings, since no recording
of a desert was at hand. Rain, the ocean, and the birds of a morning are what they say they are.

**Sand.** `STROKES` holds the moments at which the pen in `letters.h` turns, so each scrape is one stroke of the word on screen:
long and full on the way down, light on the way up.

Used: MuseScore General (MIT; S. Christian Collins, Frank Wen, and others) for all instruments. Sonic Pi's samples
`ambi_sauna` (CC0; hullum) and `tabla_te1` (CC0; dio_333). US National Park Service (public domain, nps.gov) `ocean` (Ocean,
Olympic National Park), `rain` (Rain, Denali), `dawn-chorus` (Dawn Chorus, Yellowstone), and `mud-bubbles` (Fountain Paint Pot,
Yellowstone).
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from scipy.signal import butter, istft, sosfilt, stft

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "tools"))
from band import FIELD, RATE, Band, field, hit, mix, place, read  # noqa: E402

SECONDS = 28.8
EIGHTHS = [(0, .04), (42, 11.7), (48, 13.4), (56, 15.6), (60, 16.68), (72, 20.1), (78, 21.62), (84, 23.3), (87, 24.18), (90, 25.12), (93, 26.17), (99, 28.6)]
"""Eighth notes and the seconds they fall on; between two of them the pulse is even."""

STROKES = {
    "Dear rainforest,": [.01, .09, .15, .20, .23, .29, .38, .42, .47, .53, .58, .62, .66, .71, .74, .79, .83, .87, .90, .99, 1.10, 1.19, 1.23, 1.28, 1.31, 1.33,
                         1.38, 1.44, 1.48, 1.54, 1.59, 1.68, 1.75, 1.81, 1.87],
    "Dear moon,": [21.56, 21.63, 21.68, 21.80, 21.84, 21.90, 21.96, 22.03, 22.09, 22.14, 22.18, 22.24, 22.33, 22.38, 22.43, 22.48, 22.53, 22.59, 22.63, 22.70, 22.77,
                   22.83, 22.87, 22.90, 22.97, 23.03, 23.07, 23.09, 23.13, 23.19, 23.27],
}
"""When the pen turns, for each line written in the sand; it goes down first in both."""


class Letter(Band):
    """The players, with their pulse tied to the picture by `EIGHTHS` instead of running on a fixed tempo."""

    def at(self, beat: float) -> float:
        """The second an eighth falls on, with a slow lean of a few milliseconds."""
        return float(np.interp(beat, *zip(*EIGHTHS, strict=True))) + .008 * self.loose * np.sin(beat * .39)


def ring(sound: np.ndarray, ratio: float = 2.4) -> np.ndarray:
    """The sound with each tail lifted toward the attack it came from, so that soft notes stay soft; it peaks at -6 dBFS.

    `follow` falls as fast as a hand compressor lets go, and `struck` remembers the last attack for longer. Their distance,
    divided by `ratio`, is what is left of a note's decay, and no tail is lifted by more than 15 dB.
    """
    step = RATE // 500
    loud = np.sqrt(np.convolve(np.mean(sound ** 2, axis=1), np.ones(step * 5) / (step * 5), "same")[::step])
    follow, struck, now, last = np.zeros(len(loud)), np.zeros(len(loud)), 1e-6, 1e-6
    for n, value in enumerate(loud):
        now, last = max(value, now * 10 ** (-110 / 500 / 20)), max(value, last * 10 ** (-14 / 500 / 20))
        follow[n], struck[n] = now, last
    gain = np.minimum((follow / struck) ** (1 / ratio - 1), 10 ** (15 / 20))
    out = sound * np.interp(np.arange(len(sound)), np.arange(len(loud)) * step, gain)[:, None]
    return out / np.max(np.abs(out)) * .5


def letter() -> np.ndarray:
    """The kalimba: the line in the sand, the light in the grain, the gust, the forest's gold, and the line again."""
    band = Letter(bpm=216, seed=12, loose=.9, room=.5)
    band.play("kalimba", [
        # Dear rain-for-est: the tune, alone, over its own thumb.
        (0, 2, ["A2", "E4"], .66), (2, 1, "D4", .46), (3, 2, "A3", .58), (5, 1, "C4", .46), (6, 3, ["G2", "D4"], .64), (8, 1, "D3", .3),
        # It waits; the parcel shows, and its bow is tied.
        (9.1, 1, "C4", .34), (9.9, 1, "A3", .32), (12.1, 1.5, "A2", .36),
        # Dirt, turning slowly.
        (15, 1, "D3", .34), (16, 1, "A3", .32), (17, 1, "C4", .36), (18, 1.5, ["D3", "E4"], .46), (19.2, .8, "A3", .32),
        # The lamp.
        (20, 3, ["F2", "C3", "A3", "E4"], .54), (22, 1, "C4", .34),
        # Rain takes it, note by note.
        (27, 1.5, ["D3", "F6"], .4), (28.6, 1, "A6", .26), (29.4, 1, "E6", .32), (30.5, 1, ["C3", "D6"], .34), (31.7, 1, "E6", .26), (32.5, 1, ["A#2", "C6"], .28),
        # The wind brings it: every eighth, and louder to the coast.
        *[(34 + n, 1, note, .34 + .022 * n + .1 * (n % 3 == 0)) for n, note in enumerate(["A2", "E3", "A3", "C4", "A3", "D4", "F2", "C3"])],
        *[(41 + n / 2, .5, note, .5 - .06 * n) for n, note in enumerate(["A3", "C4"])],
        # Some falls in.
        (48, 1.5, "A6", .36), (48.9, 1, "E6", .24), (49.6, 1, "G6", .28), (50.5, 1, "D6", .24), (51.3, 1, "E6", .2), (52.3, 1, "C6", .2),
        # A leaf as large as the frame: the same line, a third higher, in gold.
        (60, 2, ["C6", "G6"], .68), (62, 1, "F6", .48), (63, 2, "C6", .56), (65, 1, "E6", .48), (66, 3, "F6", .54), (67.5, 1, "C6", .34),
        # The new line in the sand.
        (78, 2, ["A2", "E4"], .62), (80, 1, "D4", .46), (81, 2, "A3", .56), (83, 1, "C4", .46), (84, 2, ["F2", "D4"], .62),
        (86, 1, "C4", .36), (87, 1.4, ["C3", "A3"], .42), (88.6, 1, "C4", .32),
        (90, 1.5, ["G2", "D4"], .5), (91.2, 1, "B3", .38), (92.1, 1, "D4", .44),
        (93, 4, ["C3", "G3", "D4", "E4"], .68),
    ])
    return ring(band.render(SECONDS))


def glints() -> np.ndarray:
    """What the kalimba and the marimba play on an exact frame, in seconds."""
    band = Band(bpm=60, seed=3, loose=.3, room=.5)
    band.play("kalimba", [
        (3.0, .2, "A3", .28), (3.07, .4, "E4", .36),                                                         # the bow
        (6.47, .3, "C6", .3), (6.68, .3, "E6", .34), (6.9, .3, "G6", .38), (7.12, .6, "B6", .4),             # a seedling stands up
        (15.9, .4, "B6", .34), (16.29, .4, "G6", .36), (16.6, .3, "D6", .36),                                 # from leaf to leaf
        (20.08, .5, "D6", .5), (20.33, .5, "B5", .42), (20.6, .8, "G5", .36),                                # a feather
        *[(24.4 + .19 * n, .5, note, .34 + .05 * np.sin(np.pi * n / 7)) for n, note in enumerate(["C6", "E6", "D6", "G6", "E6", "A6", "B6"])],
        (27.5, .8, "G5", .46), (27.79, .8, "A5", .42), (28.08, .8, "E5", .4),
    ], pan=.12)
    return ring(band.render(SECONDS))


def forest() -> np.ndarray:
    """The marimba and the shaker."""
    band = Letter(bpm=216, seed=21, loose=1.0, room=.42)
    rock = ["C3", "G3", "D4", "E4", "D4", "G3"], ["F2", "C3", "A3", "E4", "C4", "A3"], ["G2", "D3", "B3", "D4", "B3", "E4"]
    band.play("marimba", [
        # The first drops, one by one, and then a breath before the leaf.
        (52.9, 1, "C4", .32), (54.0, 1, "A3", .3), (54.9, 1, "E4", .34),
        (56, 1, ["G2", "D3"], .28), (57, 1, "B3", .24), (58, 1, "D4", .3),
        *[(60 + n, 1, note, (.6, .34, .36, .4, .28, .3)[n]) for n, note in enumerate(rock[0])],
        *[(66 + n, 1, note, (.46, .32, .36, .42, .34)[n]) for n, note in enumerate(rock[1][:5])],
        (72.1, 1, ["G2", "D3", "B3"], .34),
        # The chord that stays.
        (93.05, 1, ["C3", "G3"], .44),
        *[(95.2 + n / 3, .4, ("G3", "C3")[n % 2], .08 + .14 * np.sin(np.pi * (n + 1) / 11)) for n in range(10)],
    ], pan=-.3)
    band.play("marimba", [(68.0 + n * 1.16, .5, note, touch) for n, (note, touch) in enumerate([("E6", .34), ("G6", .36), ("A6", .2)])], gain=-3, pan=.25)
    gust = [(34 + n, "shaker", .16 + .03 * n + .1 * (n % 3 == 0)) for n in range(8)]
    leaves = [(56 + n, "shaker", (.34, .16, .22)[n % 3] + .04 * (n % 6 == 0)) for n in range(4, 15)]
    band.drums([*gust, (41.5, "shaker", .22), *leaves, (61.5, "cabasa", .14), (64.5, "cabasa", .16), (67.5, "cabasa", .14), (70.5, "cabasa", .12)], gain=-3)
    return band.render(SECONDS)


def distance() -> np.ndarray:
    """The cello, which needs a tenth of a second to speak and starts that much ahead."""
    band = Letter(bpm=216, seed=8, loose=.7, room=.45)
    band.play("cello", [
        (14.2, 5.2, "A2", .26), (19.7, 6.4, ["F2", "C3"], .4),
        (26.8, 3.4, "D3", .42), (30.2, 2.1, "C3", .38), (32.3, 1.8, "A#2", .3),
        (34.1, 3.8, ["A2", "E3"], .44), (38, 3.7, ["F2", "C3"], .54),
        # The tune at sea.
        (42, 2.9, "E3", .64), (44.9, 1.3, "D3", .5), (46.2, 2.0, "A2", .56), (48.2, 1.6, "C3", .5), (49.8, 1.9, "D3", .52),
        (51.7, 3.8, ["F2", "C3"], .42), (56, 3.8, ["G2", "D3"], .4),
        (60, 5.9, ["C2", "G2", "E3"], .56), (66, 3.4, ["F2", "C3"], .5), (69.4, 3.4, ["G2", "D3"], .34),
        (84.2, 5.6, ["F2", "C3"], .36), (90, 2.9, ["G2", "D3"], .44), (93, 6.6, ["C2", "G2", "E3"], .45),
    ], pan=.22, swell=.32, lay=-110)
    band.play("cello", [(42.1, 9.4, "D2", .34)], gain=-5, pan=.1, swell=.3, lay=-110)
    return band.render(SECONDS)


def wander(source: np.ndarray, bands: list[tuple[float, float, float]], spread: float, seed: int) -> np.ndarray:
    """A recording heard through a few openings `(Hz, width as a part of it, strength)` that stray by `spread` about every second."""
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


def held(sound: np.ndarray, points: list[tuple[float, float]]) -> np.ndarray:
    """The sound, first set to an RMS of 0 dBFS, at the loudness in dBFS that `(second, dB)` points draw."""
    now = np.arange(len(sound)) / RATE
    return sound / np.sqrt(np.mean(sound ** 2)) * 10 ** (np.interp(now, *zip(*points, strict=True)) / 20)[:, None]


def places() -> np.ndarray:
    """Wind on the dune, rain on leaves, surf under the ribbon, and birds in the morning, each while it is on screen."""
    need, off = round(SECONDS * RATE), -90
    surf = read(FIELD / "ocean.mp3")[RATE : 6 * RATE]
    slow = np.stack([np.interp(np.arange(0, len(surf) - 1, .62), np.arange(len(surf)), surf[:, c]) for c in (0, 1)], axis=1)
    turned, over = slow[::-1], RATE
    ramp = np.linspace(0, 1, over)[:, None] ** .5
    loop = slow
    while len(loop) < need:   # forward and backward by turns, so that no swell comes back the same way
        loop = np.concatenate([loop[:-over], loop[-over:] * ramp[::-1] + turned[:over] * ramp, turned[over:]])
        turned = turned[::-1]
    # A gull calls in the surf at 1.8 kHz once it is slowed; no gull flies over this dune.
    wind = sosfilt(butter(8, 1050, fs=RATE, output="sos"), wander(loop, [(420, .3, 1.0), (850, .24, 1.2)], .28, 4)[:need], axis=0)
    wind = held(wind, [
        (0, -31), (1.2, -34), (2.3, -36), (2.7, -32), (3.7, -33), (3.95, -40), (7.3, -41), (7.6, off), (9.2, off), (9.5, -32), (10.0, -27), (10.6, -28),
        (11.6, -30), (12.0, -44), (14.2, -44), (14.6, off), (20.0, off), (20.3, -35), (20.8, -29), (21.3, -28), (21.7, -34), (24, -37), (26.4, -36),
        (26.8, -31), (27.4, -36), (28.8, -34)])
    drops = field("rain", SECONDS, gain=0, start=.2, fade=.02)
    drops = sosfilt(butter(2, [500, 7000], "bandpass", fs=RATE, output="sos"), drops, axis=0)
    drops = held(drops, [(0, off), (7.3, off), (7.55, -35), (7.75, -34), (8.0, -28), (8.8, -29), (9.35, -31), (9.65, off), (14.4, off), (14.9, -37), (15.6, -35), (16.2, -32), (17.5, -35), (18.2, off), (28.8, off)])
    sea = sosfilt(butter(2, [70, 900], "bandpass", fs=RATE, output="sos"), field("ocean", SECONDS, gain=0, start=1, fade=.02), axis=0)
    sea = held(sea, [(0, off), (10.4, off), (10.7, -38), (11.6, -36), (12.2, -34), (13.3, -36), (14.2, -35), (14.7, off), (28.8, off)])
    birds = np.zeros((need, 2))
    place(birds, field("dawn-chorus", 6.0, gain=0, start=9.3, fade=.02), 15.2)
    birds = sosfilt(butter(2, [900, 8500], "bandpass", fs=RATE, output="sos"), birds, axis=0)
    birds = held(birds, [(0, off), (15.3, off), (15.9, -46), (17.8, -42), (18.3, -36), (19.9, -36), (20.4, off), (28.8, off)])
    return wind + drops + sea + birds


def carve(source: np.ndarray, seconds: float, bands: list[tuple[float, float, float, float]], shape: np.ndarray, side: float | np.ndarray = 0.0) -> np.ndarray:
    """`seconds` cut out of a recording, with its loudest moment at 0 dBFS.

    Each of `bands` is `(Hz at the start, Hz at the end, width as a part of it, strength)`, `shape` holds loudness points spread
    evenly over the length, and `side` places the result from left (-1) to right (1), all along or point by point.
    """
    need = round(seconds * RATE)
    where, when, grains = stft(source.mean(axis=1)[:need], RATE, nperseg=512, noverlap=384)
    part = np.clip(when / seconds, 0, 1)
    mask = np.zeros(grains.shape)
    for first, last, width, strength in bands:
        center = first * (last / first) ** part
        mask += strength * np.exp(-.5 * ((where[:, None] - center) / (center * width)) ** 2)
    sound = istft(grains * mask, RATE, nperseg=512, noverlap=384)[1]
    along = np.linspace(0, 1, need)
    sound = np.pad(sound, (0, max(0, need - len(sound))))[:need] * np.interp(along, np.linspace(0, 1, len(shape)), shape)
    angle = np.pi / 4 * (1 + np.interp(along, np.linspace(0, 1, np.size(side)), np.atleast_1d(side)))
    return np.stack([np.cos(angle), np.sin(angle)], axis=1) * sound[:, None] / np.max(np.abs(sound))


def finger(line: str, seed: int) -> tuple[np.ndarray, float]:
    """The scrape of one written line and the second it starts: a rub for each stroke, rough as dry sand is."""
    turns, rng = STROKES[line], np.random.default_rng(seed)
    start, seconds = turns[0], turns[-1] - turns[0] + .12
    shape = np.zeros(round(seconds * RATE))
    for n, (first, last) in enumerate(zip(turns[:-1], turns[1:], strict=True)):
        a, b = round((first - start) * RATE), round((last - start) * RATE)
        shape[a:b] += (1.0, .5)[n % 2] * rng.uniform(.75, 1) * np.sin(np.linspace(.12, np.pi * .97, b - a)) ** .7
    grit = sosfilt(butter(1, [30, 300], "bandpass", fs=RATE, output="sos"), rng.normal(0, 1, len(shape)))
    shape *= np.clip(1 + .5 * grit / grit.std(), .1, 2.4)
    words = line.split()
    across = np.concatenate([np.linspace(-.5, 0, 10), np.linspace(-.55, .45, 10 * len(words[1]) // 4)])
    return carve(hit("ambi_sauna")[seed * RATE // 3 :], seconds, [(850, 800, .35, .9), (2100, 2000, .3, 1.0), (4300, 4100, .22, .5)], shape, across), start


def drop(pitch: float) -> np.ndarray:
    """One drop on a leaf: a bubble that burst in a mud pool, several times as fast."""
    bubble = read(FIELD / "mud-bubbles.mp3")[round(5.49 * RATE) : round(5.75 * RATE)]
    quick = np.stack([np.interp(np.arange(0, len(bubble) - 1, pitch), np.arange(len(bubble)), bubble[:, c]) for c in (0, 1)], axis=1)
    quick *= np.minimum(1, np.linspace(6, 0, len(quick)))[:, None]
    return quick / np.max(np.abs(quick))


def effects() -> np.ndarray:
    """Sand, grains, drops, and wings, each on its frame."""
    total, steam, rng = np.zeros((round(SECONDS * RATE), 2)), hit("ambi_sauna"), np.random.default_rng(9)
    for (sound, at), gain in ((finger("Dear rainforest,", 1), -12), (finger("Dear moon,", 2), -14)):
        place(total, sound, at, gain)
    scoop = carve(steam[RATE:], .75, [(700, 1500, .35, 1.0), (2600, 3800, .25, .6)], np.array([0, .5, 1, .6, .35, .2, .1, 0]), .1)
    wipe = carve(steam, .95, [(700, 1100, .4, 1.0), (2400, 2900, .3, .6)], np.array([0, .3, .7, 1, .8, .95, .5, .2, 0]), np.array([-.6, .6]))
    for sound, at, gain in ((scoop, 2.33, -15), (wipe, 20.72, -18), (drop(5.2), 15.88, -14), (drop(6.4), 16.28, -20), (drop(4.5), 16.58, -18)):
        place(total, sound, at, gain)
    for n, at in enumerate(3.76 + .95 * np.sort(rng.random(20) ** 1.7)):   # the parcel comes apart in grains
        grain = hit("tabla_te1", rng.uniform(1.3, 2.7), .07) * [1 - .5 * np.sin(n * 2.4), 1 + .5 * np.sin(n * 2.4)]
        place(total, grain, float(at), -19 - .55 * n + rng.uniform(-3, 2))
    for n, at in enumerate((19.01, 19.35, 19.68, 20.0)):   # the parrot's downstrokes
        wing = carve(steam[n * RATE // 2 :], .17, [(520, 330, .4, 1.0), (1500, 900, .3, .35)], np.array([0, .8, 1, .5, .2, .06, 0]), -.4 + .35 * n)
        place(total, wing, at - .03, (-17, -15, -19, -22)[n])
    return total


def main() -> None:
    """Write both layers beside the film."""
    music = np.zeros((round(SECONDS * RATE), 2))
    for part, gain in ((letter(), 2.0), (glints(), -4.0), (forest(), -4.0), (distance(), -6.0)):
        place(music, part, 0, gain)
    mix(HERE / "music.wav", music, places())
    mix(HERE / "effects.wav", effects())


if __name__ == "__main__":
    main()
