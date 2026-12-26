# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The sound of "This onion is loaded": a dry little standoff that ends as a lullaby, and then meets a carrot.

    /opt/moody-tools/bin/python score.py      # writes music.wav and effects.wav beside this file

**Players.** Nylon guitar, upright bass, and woodblock, close together in a dry room. A cello joins them at the turn,
with a slide that runs down the lens beside the tears, and stays for the peace.

**Tune.** Four notes, E A C B: a fourth up, a step too far, and a halt on a note that settles nothing. The hook
states them, the mist repeats them over a sinking bass, and the sharp edge turns the C into a C sharp, which makes
the same four notes kind. The sleeping onion has them as a rocking song. The long shadow brings back the C natural
and one low E that rings under the carrot, and "moody.tools" gives the tune its major third and its last chord at last.

**Time.** All times are seconds; `phrase` sets a group of notes on an anchor with a beat of its own, near 84 to the
minute. The bass climbs by half steps while the cells are squeezed and stops with the skin at 8.65. Until the burst at
10.1 there are only crickets, the last threads of the skin, and a drop that swells. On "slow down" the band does.

**Objects.** `carve` opens moving resonances in a recording of water, steam, or fire; `strain` lets one recorded tap stick
and slip, as a stretched skin does; `bubble` cuts single pops out of a mud pot, and played faster they are drops.

**Place.** Crickets at dusk outside the kitchen window, half shut away while we are inside the onion.

Used: MuseScore General (MIT; S. Christian Collins, Frank Wen, and others) for all instruments. Sonic Pi's samples (CC0)
`tabla_re`, `tabla_na`, and `tabla_ghe8` (dio_333), `ambi_sauna` (hullum), and `perc_bell` (AlaskaRobotics). US National Park
Service (public domain, nps.gov) `crickets`, `mud-bubbles`, `stream`, and `fire` (Maple Fire, Yellowstone).
"""

from __future__ import annotations

import sys
from functools import cache
from pathlib import Path

import numpy as np
from scipy.signal import butter, istft, sosfilt, stft

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "tools"))
from band import FIELD, RATE, Band, Note, field, hit, mix, place, read  # noqa: E402

SECONDS = 29.6
POPS = (11.35, 30.39, 38.03, 60.73, 71.92, 78.79, 96.75, 103.62, 114.10)
"""The seconds of clean single pops in the recording of the mud pot."""


def phrase(start: float, beat: float, notes: list[Note]) -> list[Note]:
    """Notes in beats as seconds of the film, counted from `start`."""
    return [(start + at * beat, beats * beat, what, strength) for at, beats, what, strength in notes]


def music() -> np.ndarray:
    """The piece, as long as the picture."""
    band = Band(bpm=60, seed=84, loose=0.9, room=0.24)
    band.play("nylon guitar", [
        # The standoff: four notes and a long look.
        *phrase(.03, .72, [(0, 1.2, ["A2", "E3"], .58), (.5, .6, "A3", .46), (1, .9, "C4", .6), (2, 1.0, "B3", .5), (2.75, .3, "E3", .3)]),
        # Inside the layer: broken chords, plump and a little nervous.
        *phrase(2.3, .725, [
            (0, .9, ["F2", "C3", "A3"], .5), (.5, .5, "E3", .32), (1, .5, "A3", .38), (1.5, .5, "C4", .42), (2, .9, ["D3", "B3"], .46), (2.5, .5, "F3", .3),
            (3, .5, "A3", .38), (3.5, .4, "G#3", .44),
        ]),
        # The squeeze: two fingers on a second that rubs harder and faster.
        *phrase(5.2, .725, [
            (0, .5, ["E3", "B3"], .42), (1, .5, ["F3", "B3"], .42), (1.5, .4, "E3", .3),
            (2, .22, ["F#3", "C4"], .46), (2.25, .2, "B3", .3), (2.5, .22, ["G3", "C4"], .48), (2.75, .2, "B3", .32),
            (3, .2, ["G#3", "C4"], .52), (3.25, .2, "B3", .36), (3.5, .2, ["A3", "D4"], .55), (3.75, .2, "C4", .4), (4, .3, ["E3", "Bb3", "D4"], .6),
            (4.25, .15, "Bb3", .36), (4.42, .15, "Bb3", .4), (4.58, .15, "Bb3", .44),
        ]),
        # The burst: one big chord, and a hand that runs up the neck until the drop fills the lens.
        (10.1, 1.1, ["A2", "E3", "C4", "E4", "B4"], .85),
        *[(10.36 + .092 * n - .0022 * n * n, .2, note, .44 + .036 * n) for n, note in enumerate(["E4", "A4", "C5", "B4", "E5", "A5", "C6", "B5", "E6", "A6"])],
        # The mist: the tune again, fainter, as if nothing had happened.
        *phrase(11.22, .72, [(0, 1, ["F2", "C3"], .42), (.5, .6, "E3", .36), (1, .6, "A3", .42), (1.5, .8, "C4", .46), (2.1, .5, "B3", .4)]),
        # The turn.
        *phrase(14.05, .714, [(0, 1.1, ["A2", "E3"], .44), (.45, .7, "A3", .42), (.95, 1.4, "C#4", .5), (2.15, .6, "B3", .42)]),
        *phrase(15.9, .714, [(0, .9, ["D3", "F#3"], .42), (.5, .5, "A3", .34), (1, .5, "C#4", .4), (1.5, .4, "A3", .3)]),
        (17.85, .5, ["B2", "G#3"], .38), (18.2, .4, "B3", .38), (18.55, .6, "D4", .46), (18.86, .5, ["C#4", "E4"], .5),
        # One stroke, and then slower and slower down to the core.
        (19.35, .5, ["A2", "E3"], .44), (19.72, .4, "A3", .36),
        (20.45, .4, "C#4", .42), (20.72, .4, "A3", .38), (21.02, .4, "F#3", .36), (21.36, .5, "E3", .34),
        # The onion's lullaby.
        *phrase(21.75, .77, [(0, 1.1, ["D3", "F#3"], .38), (.5, .8, "A3", .32), (1, .8, "C#4", .4), (1.62, .6, "B3", .36), (2.05, .7, ["E3", "G#3"], .34)]),
        # A shadow; the old look; and one low string for one small carrot.
        (23.72, .6, ["A2", "E3"], .4), (24.08, .5, "A3", .36), (24.42, .6, ["F2", "C4"], .46), (24.78, 1.9, "E2", .72), (25.15, .5, "B3", .32),
        # Warm again, and home.
        (25.78, .7, ["D3", "F#3"], .42), (26.12, .4, "A3", .36), (26.45, .5, ["E3", "G#3"], .4), (26.8, .4, "E3", .4),
        (27.15, .5, "A3", .44), (27.47, .4, "C#4", .48), (27.8, 1.8, ["A2", "E3", "B3", "C#4"], .56), (28.5, 1.1, "E4", .42), (28.72, .9, "F#4", .38), (28.98, .6, "B4", .44),
    ], gain=2.0, pan=-.16)
    band.play("upright bass", [
        *phrase(.03, .72, [(0, 1.5, "A1", .7), (2, .9, "E2", .5)]),
        *phrase(2.3, .725, [(0, 1.4, "F1", .55), (1.5, .4, "C2", .42), (2, 1.2, "D2", .52), (3.5, .4, "D#2", .48)]),
        *phrase(5.2, .725, [(0, .9, "E2", .55), (1, .9, "F2", .55), (2, .45, "F#2", .58), (2.5, .45, "G2", .6), (3, .45, "G#2", .64), (3.5, .45, "A2", .68), (4, .74, "Bb2", .74)]),
        (10.1, 1.0, "A1", .9),
        *phrase(11.22, .72, [(0, .9, "F1", .52), (1, .9, "E1", .5), (2, .35, "D#2", .4)]),
        *phrase(14.05, .714, [(0, 1.1, "A1", .55), (1.9, .6, "C#2", .4)]),
        *phrase(15.9, .714, [(0, 1.2, "D2", .55)]),
        (17.85, .6, "E2", .5), (18.5, .4, "B1", .42), (18.86, .4, "G#1", .46), (19.35, .9, "A1", .54), (20.45, .5, "F#2", .44), (21.02, .6, "E2", .4),
        *phrase(21.75, .77, [(0, 1.7, "D2", .46), (2.05, .6, "E2", .4)]),
        (23.72, .6, "A1", .5), (24.78, 1.0, "E1", .6), (25.78, .6, "D2", .5), (26.45, .6, "E2", .46), (27.15, .5, "A1", .46), (27.8, 1.8, "A1", .62),
    ], gain=-2.0, pan=.06)
    band.play("cello", [
        # Down the lens with the tears, half step by half step on one bow.
        *[(13.27 + .1 * n, .15, note, .66 - .02 * n) for n, note in enumerate(["C4", "B3", "Bb3", "A3", "Ab3", "G3", "F#3"])],
        (14.05, 1.0, "E3", .4), (15.9, 1.1, ["D3"], .36), (17.85, .95, ["E3"], .36), (18.86, 1.3, "E3", .38),
        # In with the onion's breath, and out with it.
        (22.2, .95, "F#3", .4), (23.1, .85, "E3", .42),
        (25.78, .7, "D3", .4), (26.45, .7, "D3", .38), (27.15, .65, "E3", .42), (27.8, 1.8, ["E3", "C#4"], .46),
    ], gain=-3.0, pan=.24, swell=.35, lay=-60)
    band.play("nylon guitar", [(17.32, 1.2, "E6", .55)], gain=18.0, pan=.85)   # the one drop on the sharp side
    ticks = [(.75, "high", .5), (1.11, "low", .32), (1.85, "high", .34), (2.05, "low", .24),
             (3.4, "low", .3), (3.75, "high", .3), (4.85, "high", .36),
             (5.56, "high", .3), (6.29, "low", .34), (6.65, "high", .38), (7.01, "low", .36), (7.2, "high", .4), (7.38, "low", .4), (7.56, "high", .46),
             (7.74, "low", .44), (7.87, "high", .5), (8.0, "low", .48), (8.1, "high", .6),
             *[(10.42 + .05 * n, ("high", "low")[n % 2], .56 - .025 * n) for n in range(14)],
             (11.95, "low", .32), (12.67, "high", .34),
             (16.27, "high", .26), (18.2, "low", .28), (18.55, "high", .32), (18.72, "low", .3),
             (24.42, "high", .42), (24.6, "low", .32), (26.12, "low", .24), (26.62, "high", .28), (27.82, "high", .5), (29.05, "low", .3)]
    band.drums([(at, f"{which} woodblock", touch) for at, which, touch in ticks], gain=9, lay=0)
    return band.render(SECONDS)


def carve(source: np.ndarray, seconds: float, bands: list[tuple[float, float, float, float]], shape: list[tuple[float, float]],
          pan: tuple[float, float] = (0.0, 0.0)) -> np.ndarray:
    """`seconds` cut out of a recording, with its loudest moment at 0 dBFS.

    Each of `bands` is `(Hz at the start, Hz at the end, width as a part of it, strength)`, `shape` holds
    `(part of the length, loudness)` points, and `pan` runs from its first to its second value.
    """
    need = round(seconds * RATE)
    where, when, grains = stft(source.mean(axis=1)[:need], RATE, nperseg=512, noverlap=384)
    part, mask = np.clip(when / seconds, 0, 1), np.zeros(grains.shape)
    for first, last, width, strength in bands:
        center = first * (last / first) ** part
        mask += strength * np.exp(-0.5 * ((where[:, None] - center) / (center * width)) ** 2)
    sound = istft(grains * mask, RATE, nperseg=512, noverlap=384)[1]
    sound = np.pad(sound, (0, max(0, need - len(sound))))[:need] * np.interp(np.linspace(0, 1, need), *zip(*shape, strict=True))
    angle = np.pi / 4 * (1 + np.linspace(*pan, need))
    return np.stack([np.cos(angle), np.sin(angle)], axis=1) * sound[:, None] / np.max(np.abs(sound))


def strain(seconds: float, rates: list[tuple[float, float]], pitch: float, seed: int, side: float = 0.0) -> np.ndarray:
    """A skin that sticks and slips: one recorded tap, repeated as often a second as `rates`, `(part of the length, rate)`, says."""
    rng, tap = np.random.default_rng(seed), hit("tabla_re", pitch, .045)[round(.01 * RATE):]
    total, now = np.zeros((round((seconds + .1) * RATE), 2)), 0.0
    while now < seconds:
        part = now / seconds
        place(total, tap, now, 20 * np.log10(np.sin(np.pi * (.06 + .88 * part)) * rng.uniform(.45, 1)))
        now += rng.uniform(.82, 1.2) / np.interp(part, *zip(*rates, strict=True))
    total = sosfilt(butter(2, [240, 2800], "bandpass", fs=RATE, output="sos"), total, axis=0) * [np.sqrt(1 - side), np.sqrt(1 + side)]
    return total / np.max(np.abs(total))


@cache
def pot() -> np.ndarray:
    """The recording of the mud pot without the rumble of its hill."""
    return sosfilt(butter(2, [150, 4000], "bandpass", fs=RATE, output="sos"), read(FIELD / "mud-bubbles.mp3").mean(axis=1))


def bubble(which: int, pitch: float, seconds: float = .2, side: float = 0.0) -> np.ndarray:
    """One pop, `pitch` times as fast; the faster, the smaller the drop."""
    start = round((POPS[which % len(POPS)] - .012) * RATE)
    pop = pot()[start: start + round(seconds * pitch * RATE)]
    pop = np.interp(np.arange(0, len(pop) - 1, pitch), np.arange(len(pop)), pop)
    pop[: RATE // 1000] *= np.linspace(0, 1, RATE // 1000)
    pop *= np.minimum(1, np.linspace(4, 0, len(pop)))
    return pop[:, None] * [np.sqrt(1 - side), np.sqrt(1 + side)] / np.max(np.abs(pop))


def rip(seconds: float, start: float, bands: list[tuple[float, float, float, float]], shape: list[tuple[float, float]],
        pan: tuple[float, float]) -> np.ndarray:
    """Fibers that part or a dry peel that moves: the crackle of a recorded fire with its quiet between the cracks pushed down."""
    crackle = read(FIELD / "fire.mp3")[round(start * RATE):][: round((seconds + .1) * RATE)]
    return carve(crackle * np.abs(crackle).max(axis=1, keepdims=True) ** .5, seconds, bands, shape, pan)


def effects() -> np.ndarray:
    """What the skin, the juice, the stone, and the sleeper do, each on its frame."""
    total, rng = np.zeros((round(SECONDS * RATE), 2)), np.random.default_rng(40)
    water, steam = read(FIELD / "stream.mp3"), hit("ambi_sauna")
    slow = np.stack([np.interp(np.arange(0, len(water) - 1, .55), np.arange(len(water)), water[:, c]) for c in (0, 1)], axis=1)
    glass = sosfilt(butter(1, 5200, fs=RATE, output="sos"), hit("tabla_na", 2.35, .3), axis=0)
    glint = sosfilt(butter(2, 9000, fs=RATE, output="sos"), hit("perc_bell", 1.25, 1.1), axis=0) * np.exp(-np.linspace(0, 6, round(1.1 * RATE)))[:, None]
    for sound, at, gain in (
        # The skin complains, and later gives.
        (strain(1.9, [(0, 34), (.35, 22), (.6, 40), (1, 17)], 1.35, 3, .1), .02, -12),
        (strain(1.4, [(0, 16), (.8, 30), (1, 38)], 1.2, 5, -.1), 6.75, -14),
        (rip(.5, 24, [(900, 2300, .4, 1), (2600, 4200, .3, 1)], [(0, 0), (.08, .6), (.4, 1), (.7, .8), (1, 0)], (0, .6)), 8.63, -8),
        (strain(.95, [(0, 15), (.5, 9), (1, 26)], 1.7, 8, .5), 9.12, -21),
        # The burst: a wet pop with a chest, and water in slow motion.
        (hit("tabla_ghe8", 1.1, .5), 10.085, -13), (bubble(8, .8, .3, .15), 10.09, -8), (bubble(6, 1.5, .2, .4), 10.13, -9),
        (carve(slow, 1.12, [(700, 1500, .5, 1), (2400, 3300, .35, .7)], [(0, 0), (.03, 1), (.3, .55), (.75, .5), (.97, .9), (1, 0)], (.3, 0)), 10.1, -9),
        # A drop on the lens, and then nothing but tears.
        (bubble(3, 2.1, .16), 12.94, -9), (glass, 12.945, -15),
        # One stroke on the stone, and what it left on the edge.
        (carve(steam, .78, [(1500, 2300, .22, 1), (3300, 4300, .16, .8), (5200, 6100, .06, .25)], [(0, 0), (.06, .5), (.5, .85), (.85, 1), (1, 0)], (.4, -.4)), 19.34, -12),
        (glint * [.9, .5], 20.12, -19),
        # The papery blanket, and one breath under it.
        (rip(1.0, 33, [(1100, 1500, .4, 1), (3000, 3600, .35, 1.1)], [(0, 0), (.1, .7), (.2, .4), (.38, 1), (.5, .45), (.7, .8), (.85, .3), (1, 0)], (.6, -.2)), 21.55, -13),
        (carve(steam[RATE:], .85, [(380, 620, .3, 1), (1100, 1500, .2, .25)], [(0, 0), (.6, 1), (1, 0)]), 22.25, -25),
        (carve(steam[2 * RATE:], .9, [(620, 330, .35, 1), (1500, 900, .25, .3)], [(0, 0), (.15, 1), (.5, .5), (1, 0)]), 23.1, -21),
        # The leaves of the carrot.
        (rip(.5, 41, [(2600, 3400, .35, 1)], [(0, 0), (.2, .8), (.45, .3), (.65, .7), (1, 0)], (.3, .5)), 25.33, -21),
    ):
        place(total, sound, at, gain)
    for n in range(11):   # the only drop swells: small pops that grow deeper and closer together
        place(total, bubble(n, 3.4 - .19 * n, .1, .45), 9.2 + .87 * (n / 10.5) ** .85, -34 + .9 * n)
    for n in range(26):   # the mist patters down, thinner and thinner
        place(total, bubble(n * 4, rng.uniform(2.2, 4.4), .09, rng.uniform(-.8, .8)), 11.24 + 1.62 * (n / 26) ** 1.25 + rng.uniform(0, .03), -12 - rng.uniform(0, 7) - n * .12)
    for n in range(40):   # forty drops on the left, one every eight thousandths of a second
        place(total, bubble(n * 7, rng.uniform(1.7, 3.6), .1, rng.uniform(-.95, -.45)), 17.18 + .0082 * n, -17 - rng.uniform(0, 5))
    place(total, bubble(2, 2.9, .12, .9), 17.32, -7)
    place(total, bubble(2, 2.9, .12, .9), 17.62, -16)   # and it bounces once, when the forty hang still
    return total


def ride(sound: np.ndarray) -> np.ndarray:
    """The band with a hand on the fader: up a little wherever nobody speaks, and most under the slide on the lens."""
    turns = [(1.9, 0), (2.05, 3), (2.25, 0), (13.3, 0), (13.5, 8), (13.92, 8), (14.05, 0), (15.6, 0), (15.75, 3), (15.9, 0), (18.75, 0), (18.9, 4),
             (19.12, 4), (19.25, 0), (22.85, 0), (23.05, 5), (23.45, 5), (23.6, 0), (28.35, 0), (28.6, 4)]
    return sound * 10 ** (np.interp(np.arange(len(sound)) / RATE, *zip(*turns, strict=True)) / 20)[:, None]


def window() -> np.ndarray:
    """Crickets at dusk; inside the onion they come through the skin, and in the held breath they are all there is."""
    dusk = sosfilt(butter(2, [900, 7000], "bandpass", fs=RATE, output="sos"), field("crickets", 21, gain=0, start=5, fade=.01), axis=0)
    dusk = np.concatenate([dusk, dusk[: round((SECONDS - 21) * RATE) + RATE]])[: round(SECONDS * RATE)]
    level = np.interp(np.arange(len(dusk)) / RATE, [0, 2.3, 3.2, 8.7, 9.2, 10.05, 10.12, 11.2, 11.25, 13.5, 14, 19.1, 19.2, 27.8, 29.6], [1, 1, .6, .6, 1.8, 1.8, .6, .6, 1, 1, .6, .6, 1, 1, 1.3])
    return dusk / np.sqrt(np.mean(dusk ** 2)) * 10 ** (-42 / 20) * level[:, None]


def main() -> None:
    """Write both layers beside the film."""
    mix(HERE / "music.wav", ride(music()), window())
    mix(HERE / "effects.wav", effects())


if __name__ == "__main__":
    main()
