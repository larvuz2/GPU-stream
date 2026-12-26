# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The sound of "This starlight is as old as you": one note that waits ten seconds to come home.

    /opt/moody-tools/bin/python score.py      # writes music.wav and effects.wav beside this file

**Players.** One person at a music box, a piano, and a celesta; a cello; and a wet finger on the rim of a glass, with a
violin very softly behind it. A few low strings come in when the light has landed.

**The grain** is the glass. It starts on E when Vega flares and does not stop. In D major an E wants to fall one step, and every
chord under it gives it another reason to wait: ninth, fourth, third, sixth. When the grain goes in through the
pupil everything else has stopped, and the E falls to D. At the end a new grain leaves, so the E is back, over a
chord that has come home without it: that light is still on its way.

**Tune.** A, up to D, C sharp, then F sharp and E: it stops where the glass is. The music box has it at the cradle. The piano has it for the
first steps, in the rhythm of the child: up on D, a wobble around C sharp, one note for each foot, and a wrong chord for the
bump. The cello takes it out of the door. On "moody.tools" it ends E, D for the first time.

**Harmony.** A borrowed C major with a sharp fourth is the snow, a G minor sixth puts out the lamp, and the same chord opens the last cadence.

**Counting.** The music box has 25 teeth for 25 candles. On the chart a string's pitch is its length, as on a real string: Sirius,
Vega, and Arcturus are 8.6, 25, and 36.7 light-years long, which is as near as nothing D4, G2, and C2, two pure
fifths and an octave; the cello plucks them. A celesta says each name on the same letter, higher up.

**Place.** Crickets on the hill, which are quiet in the snow and inside the eye. Leaves are a recorded rain and the small cracks of a fire,
opened only for the gusts. A river lies in the valley.

**Time.** All times are seconds of the film. The pulse is a slow three near 72 to the minute, bent to the feet of the child and of the one who leaves.

Used: MuseScore General (MIT; S. Christian Collins, Frank Wen, and others) for all instruments. Sonic Pi's samples (CC0)
`ambi_glass_rub` (ani_music), `ambi_sauna` and `perc_door` (hullum), `perc_till` (Zott820), `drum_tom_lo_soft` (menegass), `tabla_ke2` and
`tabla_te_ne` (dio_333). US National Park Service (public domain, nps.gov) `crickets`, `rain`, `stream` (Muir Woods), and `fire` (Maple Fire, Yellowstone).
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from scipy.ndimage import uniform_filter1d
from scipy.signal import butter, fftconvolve, istft, sosfilt, stft

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "tools"))
from band import FIELD, RATE, Band, Note, field, hit, mix, place, read  # noqa: E402

SECONDS = 899 / 30
LANDING = 10.75
CANDLES = [12.35 + n * (14.9 - 12.35) / 24 for n in range(25)]
WINDOWS = [21.55 + n * (23.4 - 21.55) / 15 for n in range(16)]
FEET = [6.52 + n * .39 for n in range(5)]

TEETH = "D6 E6 F#6 A6 B6 E6 F#6 A6 B6 D7 F#6 A6 B6 D7 E7 A6 B6 D7 E7 F#7 B6 D7 E7 F#7 A7".split()
"""One tooth of the music box for each candle: five a wave, and every wave starts one step higher."""


def snow(seed: int, start: float, end: float, count: int, soft: float) -> list[Note]:
    """Single teeth of the music box that fall, thick at first and then thinner, as the golden grains do."""
    rng = np.random.default_rng(seed)
    names = "A7 F#7 E7 D7 B6 A6 F#6 E6".split()
    when = start + (end - start) * np.sort(rng.uniform(0, 1, count)) ** 1.35
    return [(float(at), 1.2, names[int(np.clip(round(7 * ((n * 3 % 8) / 8) + rng.normal(0, .8)), 0, 7))], soft * float(rng.uniform(.6, 1.1)))
            for n, at in enumerate(when)]


def keys(band: Band) -> None:
    """The one at the keyboards and the box."""
    band.play("music box", [
        # The cradle.
        (.22, 2, "A6", .56), (.24, 2, "D6", .36), (1.12, 2, "D7", .62), (1.72, 1, "A6", .24), (2.28, 1, "C#7", .46),
        (2.7, 1, "F#6", .44), (3.3, 1, "E6", .32),
        # Snow, on a sharp fourth.
        (5.32, 2, "B6", .4), (5.6, 2, "E7", .3), (5.86, 2, "F#6", .36), (6.12, 2, "D7", .24),
        # The first window again, tiny, in the shine of the eye.
        (11.02, 2, "A6", .56), (11.32, 2, "D7", .64), (11.68, 1, "C#7", .4),
        *[(at, .9, tooth, .3 + .012 * n + (.1 if n % 5 == 0 else 0)) for n, (at, tooth) in enumerate(zip(CANDLES, TEETH, strict=True))],
        (15.1, 2, ["D7", "A7"], .5),
        *snow(12, 20.97, 23.7, 17, .42),
        # The tune once more, and what still falls.
        (23.96, 2, "A6", .5), (24.95, 2, "D7", .62), (25.5, 1, "A6", .22), (26.12, 1, "C#7", .44), (26.74, 1, "E6", .44),
        (27.52, 3, "D6", .5), (28.3, 3, ["F#6", "D7"], .48), (28.86, 2, "A6", .32), (29.2, 2, "E7", .24),
    ], gain=4, pan=-.22)
    band.play("celesta", [
        (16.1, 2, "D7", .6), (17.36, 2, "G6", .6), (18.72, 2, "C7", .58),
        (18.92, 3, "E6", .46), (19.02, 3, "G6", .48), (19.14, 3, "B6", .5), (19.26, 3, "D7", .54), (19.95, 2, "G7", .34),
        (21.0, 2, ["E6", "B6"], .3),
    ], gain=-1, pan=.2)
    band.play("piano", [
        # The lamp.
        (.22, 2.4, ["D2", "A2", "D3"], .42), (1.12, 1.4, "F#3", .26), (1.72, 1, "A3", .2),
        # Up, a wobble, one foot, the other foot, and down.
        (2.7, 1.5, ["B1", "F#2", "D3"], .4), (2.98, .4, "A3", .42), (3.28, .5, "D4", .54), (3.6, .12, "C#4", .3), (3.72, .12, "D4", .26), (3.86, .3, "C#4", .36),
        (4.16, .5, ["G2", "D3", "F#3"], .5), (4.66, .4, ["A2", "C#3", "E3"], .5), (5.08, .3, ["C2", "C#2", "G2"], .46), (5.36, 1.2, ["G2", "E3"], .28), (5.86, .8, "B3", .26),
        # Someone else has the tune now.
        (6.5, .7, ["B1", "F#2"], .4), (6.9, .5, "F#3", .28), (7.18, .8, ["G1", "Bb2"], .42), (7.6, .5, "E3", .26), (7.95, .6, ["A1", "G2"], .3),
        # Up to Vega, a step in the bass for every five or six years.
        (12.35, .7, ["G2", "D3"], .42), (12.99, .7, ["A2", "E3"], .4), (13.63, .7, ["B2", "F#3"], .44), (14.27, .7, ["C#3", "A3"], .46), (14.92, 1.1, ["D2", "D3", "A3"], .54),
        # Windows, one or two at a time.
        *[(at, .8, name, .2 + .018 * n) for n, (at, name) in enumerate(zip(WINDOWS[::2], "B2 E3 G3 B3 A2 E3 G3 B3".split(), strict=True))],
        # Home.
        (23.95, 1, ["F#2", "D3"], .44), (24.4, .6, "A3", .28), (24.95, 1, ["G2", "D3"], .46), (25.38, .6, "B3", .28), (25.78, .4, "D3", .24),
        (26.12, .6, ["A1", "G3"], .42), (26.74, .7, ["G1", "Bb2"], .42), (27.05, .4, "D3", .24),
        (27.5, 3, ["D2", "A2", "F#3"], .5), (28.02, 3, "A3", .32), (28.76, 3, ["D4", "F#4"], .4), (29.05, 3, "A4", .3),
    ], gain=0, pan=.1)


def cellist(band: Band) -> None:
    """The cello: a low string for the hill, the tune on the way out, three plucked strings, and the tune at home."""
    band.play("cello", [
        (2.68, 1.5, "B2", .24), (4.16, .9, "G2", .26), (5.3, 1.1, "C3", .24),
        # Out of the door.
        (6.44, .76, "A3", .56), (7.14, .84, "D4", .62), (7.92, .5, "C#4", .5), (8.4, .46, "F#3", .44), (8.82, 1.0, "E3", .46),
        # At home.
        (23.9, 1.05, "A3", .54), (24.9, 1.2, "D4", .62), (26.05, .66, "C#4", .54), (26.68, .82, "E3", .52), (27.46, 1.75, "D3", .5),
    ], gain=-1, pan=-.12, swell=.32, lay=-40)
    band.play("pizzicato", [
        (16.0, 1.5, "D4", .8), (16.7, 1.5, "G2", .86), (18.3, 2, "C2", .95), (18.32, 2, "C3", .4),
        (18.92, 1, "D3", .34), (19.02, 1, "G3", .34), (19.14, 1, "B3", .34),
    ], gain=4, pan=-.12)


def strings(band: Band) -> None:
    """The low strings, which wait for the landing."""
    band.play("slow strings", [
        (10.82, 1.5, ["D2", "A2", "F#3", "D4"], .6), (10.98, 1.3, ["A3", "F#4", "A4"], .5),
        (12.3, .72, ["G2", "B3", "D4"], .4), (12.95, .72, ["A2", "C#4"], .4), (13.59, .72, ["B2", "D4"], .44), (14.23, .72, ["C#3", "E4"], .48), (14.86, .95, ["D3", "F#3", "D4"], .54),
        (15.95, .8, ["D3", "A3"], .3), (16.68, 1.6, ["G2", "D3", "B3"], .34), (18.26, 2.25, ["C3", "G3", "E4"], .44), (19.1, 1.42, ["B3", "D4"], .44), (19.5, 1.02, ["G4", "B4"], .4),
        (20.95, 1.5, ["E2", "B2", "G3"], .32), (22.4, 1.55, ["A2", "G3", "B3"], .36),
        (23.92, 1.0, ["F#2", "D3"], .36), (24.92, 1.2, ["G2", "B3"], .4), (26.08, .7, ["A2", "G3"], .4), (26.72, .84, ["G2", "Bb2", "D3"], .42),
        (27.46, 1.55, ["D2", "A2", "F#3", "A3"], .42),
    ], gain=2, pan=.05, swell=.3, lay=-60)


def group() -> np.ndarray:
    """Everybody but the glass, as long as the picture."""
    band = Band(bpm=60, seed=25, loose=.9, room=.5)
    keys(band)
    cellist(band)
    strings(band)
    return band.render(SECONDS)


def slower(sound: np.ndarray, pace: float) -> np.ndarray:
    """A recording played `pace` times as fast, and as much higher."""
    return np.stack([np.interp(np.arange(0, len(sound) - 1, pace), np.arange(len(sound)), sound[:, c]) for c in (0, 1)], axis=1)


def rim(seconds: float, hertz: float, seed: int) -> np.ndarray:
    """A finger that goes round the rim for `seconds`, at an RMS of 0 dBFS.

    The recording is three seconds of F sharp. Its turns are kept but made calmer, and pieces from different
    places overlap, so that no turn comes back the same way.
    """
    rng = np.random.default_rng(seed)
    source = slower(hit("ambi_glass_rub")[round(.1 * RATE) : round(3.0 * RATE)], hertz / 739.5)
    turns = np.sqrt(uniform_filter1d(np.mean(source ** 2, axis=1), RATE // 12))
    source /= np.maximum(turns, .1 * turns.max())[:, None] ** .55
    total, over, at = np.zeros((round((seconds + 2) * RATE), 2)), round(.3 * RATE), 0
    while at < seconds * RATE:
        long = round(rng.uniform(.8, 1.15) * RATE)
        first = rng.integers(0, len(source) - long)
        piece = source[first : first + long] * np.minimum(1, np.minimum(np.arange(long), np.arange(long)[::-1]) / over)[:, None] ** .5
        total[at : at + long] += piece
        at += long - over
    total = total[: round(seconds * RATE)]
    return total / np.sqrt(np.mean(total ** 2))


def drawn(sound: np.ndarray, points: list[tuple[float, float]]) -> np.ndarray:
    """The sound with a fader that follows `(second, dB)`."""
    return sound * 10 ** (np.interp(np.arange(len(sound)) / RATE, *zip(*points, strict=True)) / 20)[:, None]


def room(sound: np.ndarray, wet: float = -9.0) -> np.ndarray:
    """The sound with the walls of a hall around it: 1.4 seconds of echoes at random moments, each softer and duller than the last."""
    late = np.arange(round(1.4 * RATE)) / RATE
    walls = np.random.default_rng(8).normal(size=(len(late), 2)) * (np.minimum(1, late / .02) * np.exp(-late / .3))[:, None]
    walls = sosfilt(butter(1, 3500, fs=RATE, output="sos"), walls, axis=0)
    walls *= 10 ** (wet / 20) / np.sqrt(np.sum(walls ** 2, axis=0))
    return sound + fftconvolve(sound, walls, axes=0)[: len(sound)]


def grain() -> np.ndarray:
    """The one held note: two fingers on two glasses and a violin behind them, E until the landing, then D, and a new E at the end."""
    total = np.zeros((round(SECONDS * RATE), 2))
    ways = [(0, 1318.5, LANDING + .1, [(0, -60), (.2, -46), (.42, -34), (1.2, -38), (2.6, -39), (6.2, -39), (8.3, -36), (9.4, -31), (10.0, -28), (LANDING, -26), (LANDING + .1, -60)]),
            (LANDING, 1174.7, 2.6, [(0, -60), (.05, -26), (.5, -30), (1.2, -38), (2.6, -60)]),
            (24.93, 1318.5, SECONDS - 24.93, [(0, -60), (.3, -38), (2.6, -41), (3.6, -38), (5.04, -39)])]
    for at, hertz, seconds, points in ways:
        for seed, cents, side in ((1, 1.5, [1, .55]), (2, -1.5, [.55, 1])):
            place(total, drawn(rim(seconds, hertz * 2 ** (cents / 1200), seed), points) * side, at)
    band = Band(bpm=60, seed=3, loose=.6, room=.6)
    band.play("violin", [
        # A bow has an end: it turns with the bars.
        (.2, 2.45, "E6", .16), (2.66, 2.4, "E6", .15), (5.06, 2.45, "E6", .17), (7.52, 2.1, "E6", .19), (9.6, 1.15, "E6", .24), (LANDING - .03, 1.5, "D6", .2), (24.95, 2.5, "E6", .12), (27.45, 2.4, "E6", .13),
    ], swell=.45)
    # Alone inside the eye, she plays the octave below as well, so that the note has a body.
    band.play("violin", [(9.5, 1.25, "E5", .2), (LANDING - .03, 1.6, "D5", .22)], gain=1, swell=.3)
    bow = sosfilt(butter(2, 5200, fs=RATE, output="sos"), band.render(SECONDS), axis=0)
    total += drawn(bow, [(0, -22), (9.5, -19), (10.1, -9), (11.6, -12), (12.5, -22), (SECONDS, -22)])
    return room(total)


def carve(source: np.ndarray, seconds: float, bands: list[tuple[float, float, float, float]], shape: list[tuple[float, float]], side: float = 0.0) -> np.ndarray:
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


def hill() -> np.ndarray:
    """The night around the house: crickets, the oak, and the river in the valley."""
    song = read(FIELD / "crickets.mp3")[8 * RATE : 24 * RATE]
    ramp = np.linspace(0, 1, RATE)[:, None] ** .5
    song = np.concatenate([song[:-RATE], song[-RATE:] * ramp[::-1] + song[:RATE] * ramp, song[RATE:]])[: round(SECONDS * RATE)]
    song = sosfilt(butter(3, [2500, 6500], "bandpass", fs=RATE, output="sos"), song, axis=0)
    song = drawn(song / np.sqrt(np.mean(song ** 2)), [
        (0, -44), (.3, -39), (4.7, -40), (5.15, -75), (6.0, -75), (6.4, -41), (7.4, -37), (9.2, -38), (9.7, -80), (11.85, -80), (12.4, -43), (15.3, -42), (16, -45), (20.4, -43), (21, -41), (23.5, -43),
        (24, -40), (27.4, -41), (28.8, -37), (SECONDS, -38)])
    leaves = sosfilt(butter(2, [700, 4200], "bandpass", fs=RATE, output="sos"), field("rain", SECONDS, gain=0, fade=.01), axis=0)
    dry = sosfilt(butter(2, [1200, 6000], "bandpass", fs=RATE, output="sos"), read(FIELD / "fire.mp3")[20 * RATE : 20 * RATE + len(leaves)], axis=0)
    leaves = leaves / np.sqrt(np.mean(leaves ** 2)) + .8 * dry / np.sqrt(np.mean(dry ** 2))
    leaves = drawn(leaves, [
        (0, -50), (1.4, -44), (2.7, -49), (4.4, -48), (4.85, -39), (5.25, -52), (5.8, -52), (6.12, -41), (6.6, -50), (7.8, -46), (8.35, -37), (8.9, -46), (9.3, -44), (9.7, -90), (11.9, -90), (12.3, -48),
        (15, -46), (16, -52), (20.5, -50), (21.5, -46), (23.6, -50), (25, -48), (27.4, -46), (28.6, -44), (SECONDS, -48)])
    river = sosfilt(butter(2, [250, 2600], "bandpass", fs=RATE, output="sos"), field("stream", SECONDS, gain=0, fade=.01), axis=0)
    river = drawn(river, [(0, -90), (20.9, -90), (21.8, -41), (22.9, -37), (23.5, -40), (23.95, -90), (SECONDS, -90)])
    return .56 * song + .56 * leaves + .7 * river


def latch(pitch: float) -> np.ndarray:
    """A small catch that lets go: one tooth of an old till with a little wood under it."""
    tooth = hit("perc_till", pitch)[round(.022 / pitch * RATE) :][: round(.05 * RATE)].copy()
    tooth *= np.exp(-np.linspace(0, 6, len(tooth)))[:, None]
    place(tooth, hit("tabla_ke2", 1.5 * pitch), 0, -2)
    tooth = sosfilt(butter(2, 3600, fs=RATE, output="sos"), tooth, axis=0)
    return tooth / np.max(np.abs(tooth))


def effects() -> np.ndarray:
    """Two small feet and a bump, the door, the path, the lamp, the first match, and the breath, each on its frame."""
    total = np.zeros((round(SECONDS * RATE), 2))
    foot, bump = hit("tabla_te_ne", 1.3), sosfilt(butter(2, 900, fs=RATE, output="sos"), hit("drum_tom_lo_soft", 1.25, .3), axis=0)
    door = sosfilt(butter(2, 1700, fs=RATE, output="sos"), hit("perc_door", 1.12, .7), axis=0)
    fire, air = read(FIELD / "fire.mp3")[37 * RATE :], hit("ambi_sauna")[RATE:]
    fire = fire * np.abs(fire).max(axis=1, keepdims=True) ** .5
    for sound, at, gain in (
        (foot, 4.16, -20), (foot * [.9, 1], 4.66, -19), (bump, 5.08, -15), (bump, 5.27, -24),
        (latch(.9), 6.2, -17), (door * [.85, 1], 7.28, -16), (latch(1.25), 7.16, -22),
        # A match, and later one breath for all of them.
        (carve(fire, .42, [(1500, 2400, .5, 1), (3600, 3000, .3, .5)], [(0, 0), (.06, 1), (.3, .5), (.6, .2), (1, 0)], .25), 12.33, -19),
        (carve(air, .5, [(520, 760, .3, 1.2), (1500, 1900, .3, .8), (2900, 2600, .3, .25)], [(0, 0), (.2, .8), (.45, 1), (.8, .4), (1, 0)]), 20.53, -15),
    ):
        place(total, sound, at, gain)
    for n, at in enumerate(FEET):   # shoes on small stones, going away
        step = carve(fire[round((2 + 1.3 * n) * RATE) :], .18, [(560, 430, .4, 1.4), (1700, 1300, .4, 1)], [(0, 0), (.1, 1), (.3, .4), (.5, .6), (1, 0)], .1 + .06 * n)
        place(total, step, at, -16 - 1.5 * n)
    return total


def main() -> None:
    """Write both layers beside the film."""
    played = drawn(group(), [
        (0, 9), (.9, 11), (2.4, 11), (2.75, 5), (4.9, 3), (5.4, 6), (6.2, 4), (7.0, -2), (8.1, -2), (8.5, 7), (9.3, 7), (9.72, -50), (10.72, -50), (10.8, 0), (11.7, 1), (12.0, 0), (12.5, 3),
        (14.8, 3), (15.2, 0), (16, 1), (19.5, 1), (20.3, 2), (20.5, 0), (20.62, -14), (20.95, 4), (23.7, 4), (24.1, 1), (25.3, -1), (26.6, 1), (27.5, 1), (28.6, 1), (29.2, 1), (SECONDS, -5)])
    mix(HERE / "music.wav", played, grain(), hill())
    mix(HERE / "effects.wav", effects())


if __name__ == "__main__":
    main()
