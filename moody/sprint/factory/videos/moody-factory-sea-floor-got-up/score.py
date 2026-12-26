# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The sound of "The bottom of the sea got up last night": a ping in the dark, and the chord that was in it all the time.

    /opt/moody-tools/bin/python score.py      # writes music.wav and effects.wav beside this file

**Players.** Felt piano, cello, a low clarinet, and a contrabass.

**Tune.** Four rising notes, E flat, F, A flat, C. The hook asks the first three and leaves the last one out. In the wall of
eyes they come up again, one with each thing the eyes do, and the C lands on the frame where color runs out. The ride climbs
them, one a beat. Beside the person at the rail the clarinet waits on the third, and the C comes with "moody.tools". Then the
lights sink, and the music box sings the tune downward.

**Harmony.** The ping is a C. In the echoes it is the fifth of F minor, over a bass that will not leave it: whatever is true
stays on C, and the false floor climbs over it by half steps, C sharp, D, E flat, E, until the chord breaks off. Where it wants F
minor it gets half a second of water, and then A flat major, in which the same C is the warm note in the middle. The sun is a
bare C major, the dusk goes back through F minor, and the last cadence borrows a minor chord.

**Answers.** Each ping is answered by the piano when the ring in the picture arrives: high and early from what is swimming,
low and late from the true floor, always the same low C.

**Time.** All times are seconds of the film. `BEATS` holds the beats of the scenes in color, which breathe with the cuts.

**Place.** The sea, from under it and from its surface: recorded surf, slowed, heard through a few wandering openings, with
lapping at a hull out of the same recording. In the sonar room it stays outside, as a hum in the plates, with a small stove.

**Objects.** The ping is struck metal, never a tone: a vibraphone's bar with a small bell and one tongue of a music box
behind it, and the sea gives it back three times. Every fish that rings back is a tongue of the music box.
The eyes are single bubbles out of a mud pot. The pencil is steam from a sauna, cut into the strokes of the drawn line.

Used: MuseScore General (MIT; S. Christian Collins, Frank Wen, and others) for all instruments, the bar, and the music box. Sonic
Pi's samples `perc_bell2` and `ambi_sauna` (CC0; hullum), `perc_till` (CC0; Zott820), and `tabla_ke2` (CC0; dio_333). US National
Park Service (public domain, nps.gov) `ocean` (Ocean, Olympic National Park), `thunder`, `mud-bubbles` (Fountain Paint Pot,
Yellowstone), and `fire` (Maple Fire, Yellowstone).
"""

from __future__ import annotations

import sys
from functools import cache
from pathlib import Path

import numpy as np
from scipy.signal import butter, istft, sosfilt, stft

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "tools"))
from band import FIELD, RATE, Band, Note, hit, mix, place, read  # noqa: E402

SECONDS = 30.6
BEATS = [(0, 11.4), (4, 15.15), (8, 18.6), (12, 21.62), (15, 23.88)]
"""Beats of the scenes in color and the seconds they fall on: the turn, the day, the ride, the slice, and the surface."""

LOW = ((5.76, "C#3", 6.15), (6.55, "D3", 6.92), (7.31, "Eb3", 7.72))
"""The three pings of the second dive: when the false floor answers and with which note, and when the true one does."""


SAID = ((.2, 2.5), (3.05, 5.4), (5.75, 8.18), (9.8, 11.24), (11.75, 14.52), (15.3, 18.25), (18.75, 21.13), (21.75, 23.32), (24.0, 27.47), (28.0, 29.37))
"""When somebody speaks, as `assemble.py --voice-only` prints it."""

LEAN = 5.0
"""How much closer everybody comes then, in dB."""


def tide(notes: list[Note]) -> list[Note]:
    """Notes in beats of the scenes in color, as seconds of the film."""
    def when(beat: float) -> float:
        return float(np.interp(beat, *zip(*BEATS, strict=True)))
    return [(when(at), when(at + long) - when(at), what, strength) for at, long, what, strength in notes]


def run(start: float, seconds: float, notes: str, soft: float, loud: float, bend: float = .85) -> list[Note]:
    """Fingers over the keys with the pedal down, a little quicker toward the end, from `soft` to `loud`."""
    names = notes.split()
    return [(start + seconds * (n / (len(names) - 1)) ** bend, 1.3, name, soft + (loud - soft) * n / (len(names) - 1)) for n, name in enumerate(names)]


def music() -> np.ndarray:
    """The piece, as long as the picture."""
    band = Band(bpm=60, seed=31, loose=.85, room=.55)
    band.play("felt piano", [
        # The first answer, then grains that run off it; the second comes sooner and higher.
        (.3, 2.0, ["C2", "C3"], .66), (.56, .9, "Ab3", .3), (.8, .8, "F3", .26), (1.32, .8, ["F2", "C3"], .34),
        (2.1, 1.0, ["C#2", "C#3"], .62), (2.3, .6, "Ab3", .3),
        # Three notes of the tune, and none after them.
        (2.5, .5, "Eb4", .44), (2.68, .5, "F4", .5), (2.85, .3, "Ab4", .54),
        # The room: a bass that goes down while the pencil goes up.
        (3.02, .8, ["F2", "C3", "Ab3"], .5), (3.46, .5, "C3", .28), (3.82, .5, ["Eb2", "G3"], .4), (4.1, .4, "C3", .3), (4.38, .34, ["C#2", "F3"], .44), (4.96, .5, "C2", .34),
        # What swims answers first, what is true answers after it.
        *[(at, .9, [note, "Ab3"], .46 + .05 * n) for n, (at, note, _) in enumerate(LOW)], *[(deep, 1.1, ["C2", "G2"], .5) for _, _, deep in LOW],
        (8.2, .7, ["E3", "Bb3"], .5), (8.46, .45, "C#4", .46), (8.68, .24, "E4", .52),
        # The eyes, then color.
        (10.4, .7, "Eb3", .32), (10.74, .6, "F3", .4), (11.06, .4, ["Ab2", "Ab3"], .5),
        (11.4, 1.7, ["Ab1", "Eb2", "Ab2", "C3", "C4"], .95), *run(11.46, .28, "Eb4 Ab4 C5 Eb5", .6, .5),
        *tide([
            (.5, 1, "Eb3", .4), (1, 1, ["Eb2", "Bb3"], .42), (1.5, .8, "G3", .36), (2, 1.2, ["Db2", "Ab2", "F3"], .52), (2.5, .9, "C4", .44), (3, 1, ["Eb2", "Bb2"], .46), (3.24, .7, "F3", .36),
            (3.5, .6, ["Ab3", "C4"], .46), (3.74, .3, "Eb4", .5),
            # The sun, and a crowd that dives from it.
            (4, 1.3, ["C2", "G2", "C3", "E3"], .82),
            (4.95, 1, ["B1", "E3"], .36), (5.45, .7, ["F2", "C3", "Ab3"], .52), (5.95, .6, "D3", .34),
            (6.2, 1, ["Db2", "Ab2"], .54), (6.62, .7, "Db3", .34), (6.9, .7, "F3", .38), (7.14, .6, "Ab3", .42), (7.36, .6, "C4", .46),
        ]), *run(18.18, .38, "Eb3 Bb3 Eb4 G4 Bb4 Eb5", .46, .7),
        *tide([
            # The ride: two fingers a beat, then three, then four.
            (8, 1, ["Ab1", "Ab2"], .62), (8.33, .6, "Eb3", .38), (8.66, .6, "C4", .42), (9, 1, ["Bb1", "Bb2"], .6), (9.33, .6, "F3", .42), (9.66, .6, "Db4", .44),
            (10, 1, ["C2", "C3"], .66), (10.25, .5, "Eb3", .44), (10.5, .5, "Ab3", .48), (10.75, .5, "C4", .5),
            (11, .9, ["Db2", "Db3"], .72), (11.25, .4, "Ab3", .52), (11.42, .4, "C4", .55), (11.58, .4, ["Eb2", "Eb4"], .66), (11.76, .4, ["F4", "Ab4"], .72),
            # The floor from the first second, alive.
            (12, 1.2, ["Ab1", "Eb2", "Ab2", "Eb3", "C4"], 1.0), (12.5, .6, "Ab3", .5), (13, 1, ["Db2", "Ab2", "F3"], .68), (13.5, .6, "C4", .5),
            (14, .8, ["Eb2", "Bb2", "Ab3"], .66), (14.36, .5, ["Eb4", "C5"], .66), (14.66, .3, ["F4", "Bb4"], .6),
        ]),
        # The surface: one hand.
        (24.02, 1.1, ["F2", "C3", "Ab3"], .36), (24.52, .8, "Eb3", .26), (25.0, 1.1, ["Db2", "Ab2", "F3"], .38), (25.52, .7, "C4", .28),
        (26.0, .9, ["C2", "Ab2", "Eb3"], .36), (26.46, .5, "C4", .26), (26.94, .8, ["Db2", "Ab2", "E3", "Bb3"], .38), (27.5, .5, ["Eb2", "Db3", "G3"], .38), (27.74, .4, "Bb3", .34),
        # Home.
        (28.0, 2.6, ["Ab1", "Eb2", "Ab2", "C3", "Eb3"], .66), (28.42, 2.1, "Ab3", .34), (28.9, 1.7, "Bb3", .28), (29.44, 1.2, ["C4", "Eb4"], .42), (29.68, .9, "Ab4", .34),
    ], gain=2.0, pan=-.12)
    band.play("piano", [
        # The top of the keys: light on the water, out of the way of a voice.
        (11.42, 1.2, ["C6", "Eb6"], .4), *run(15.15, .52, "E7 C7 G6 E6 D6 C6", .8, .4, 1.0), (17.36, .6, "F6", .16), (17.62, .6, "Ab6", .2), (17.86, .6, "C7", .24),
        *tide([(8.5, .7, "Eb6", .2), (9.5, .7, "F6", .24), (10.5, .7, "Ab6", .28), (11.5, .4, "C7", .32), (12, 1.3, ["C6", "Eb6", "Ab6"], .5), (13.25, .7, "F6", .26), (13.75, .7, "Ab6", .26), (14.25, .7, "C7", .32)]),
        # A hand goes up.
        (24.94, .8, "F6", .22), (25.2, .8, "Ab6", .25), (25.48, 1, "C7", .24),
        # The fish answers.
        (26.44, .5, "Eb6", .24), (26.94, .4, "F6", .2),
    ], gain=4.0, pan=.2)
    band.play("cello", [
        (0, .95, ["C3"], .5), (.95, .55, "C#3", .46), (1.46, .5, "D3", .52), (1.95, .48, "Eb3", .56), (2.42, .56, "F3", .6),
        (3.05, 1.6, ["F2", "C3"], .3),
        (5.7, .84, "C#3", .42), (6.52, .78, "D3", .48), (7.28, .86, "Eb3", .52), (8.12, .84, "E3", .7),
        (10.38, .36, "Eb3", .4), (10.72, .35, "F3", .5), (11.05, .37, "Ab3", .62),
        *tide([(0, 1.45, "C4", .66), (1.45, .55, "Bb3", .46), (2, .98, "Ab3", .5), (3, .55, "G3", .48), (3.52, .5, "Eb4", .56),
               (4, .95, ["C3", "G3"], .56), (4.95, .5, "E3", .4), (5.45, .75, "Ab3", .48), (6.2, 1.1, "F3", .44), (7.3, .7, "G3", .5),
               (8, 1, "Eb3", .6), (9, 1, "F3", .66), (10, 1, "Ab3", .72), (11, .55, "C4", .8), (11.55, .45, "Eb4", .84),
               (12, 1, ["Ab2", "C4"], .76), (13, 1, ["Db3", "Ab3"], .66), (14, .34, "Bb3", .62), (14.34, .33, "C4", .7), (14.67, .33, "Eb4", .7)]),
        (26.9, .62, ["Db3", "E3"], .3), (27.52, .46, "Eb3", .34), (28.0, 2.35, ["Ab2", "Eb3"], .42),
    ], gain=1.5, pan=.24, swell=.3, lay=-70)
    band.play("clarinet", [
        # Up with the pencil, and no further.
        (3.6, .28, "D3", .3), (3.88, .24, "Eb3", .34), (4.12, .21, "E3", .38), (4.33, .17, "F3", .42), (4.5, .13, "F#3", .46), (4.63, .11, "G3", .5),
        (8.2, .72, "Bb3", .56),
        (10.72, .33, "C3", .3), (11.05, .35, "Eb3", .42),
        *tide([(0, 1.5, "Eb3", .4), (2, 1, "F3", .38), (3.35, .28, "Ab4", .56), (3.64, .36, "C5", .62), (4, .32, "E5", .56), (5.4, .8, "D3", .34), (6.2, 1.1, "Ab3", .36),
               (8, 1, "C4", .44), (9, 1, "Db4", .48), (10, 1, "Eb4", .5), (11.3, .32, "Ab4", .6), (11.62, .36, "Bb4", .64), (12, .42, "C5", .72), (13, 1, "F3", .44),
               (14.3, .34, "Ab4", .56), (14.64, .34, "F4", .5)]),
        # The tune again, up to its third note, which waits for the last.
        (25.66, .5, "Eb3", .4), (26.17, .54, "F3", .42), (26.72, 1.2, "Ab3", .44), (28.0, 1.95, "C4", .5),
    ], gain=-2.0, pan=.05, swell=.3, lay=-30)
    band.play("contrabass", [
        (0, 1.0, "F2", .4), (.98, 1.1, "C2", .5), (2.08, .88, "C#2", .58), (3.05, 1.6, "F2", .3),
        (5.66, 1.7, "C2", .46), (7.3, 1.64, "C2", .6),
        *tide([(0, 1.95, "Ab1", .6), (2, .98, "Db2", .52), (3, .95, "Eb2", .5), (4, .95, "C2", .56), (4.95, .5, "B1", .46), (5.45, .75, "F2", .48), (6.2, 1.1, "Db2", .52), (7.3, .68, "Eb2", .54),
               (8, 1, "Ab1", .6), (9, 1, "Bb1", .62), (10, 1, "C2", .66), (11, .55, "Db2", .7), (11.55, .45, "Eb2", .72), (12, 1, "Ab1", .78), (13, 1, "Db2", .68), (14, .95, "Eb2", .64)]),
        (28.0, 2.0, "Ab1", .4),
    ], gain=1.0, pan=-.05, swell=.2, lay=-110)
    return band.render(SECONDS)


def points(shape: list[tuple[float, float]]) -> np.ndarray:
    """A factor for every sample out of `(second, dB)` points."""
    return 10 ** (np.interp(np.arange(round(SECONDS * RATE)) / RATE, *zip(*shape, strict=True)) / 20)[:, None]


def ride(sound: np.ndarray) -> np.ndarray:
    """The group with a hand on the fader; the cut to the wall of grains takes the room's ring away with it."""
    return sound * points([(0, 2), (2.4, 1), (2.55, 2), (3.0, 3), (5.6, 2), (8.1, 2), (8.3, 1), (8.93, 2), (9.06, -40), (10.3, -40), (10.36, 2), (11.3, 1), (11.37, 1), (11.385, 10), (11.5, 9), (11.64, 7.5), (11.8, 1), (14.4, 0), (14.6, 2.5), (15.1, 2.5),
                           (15.4, 0), (18.2, 0), (18.3, 2), (18.6, 0), (21.3, 1), (22.7, 0), (23.2, -4), (23.5, 3), (23.88, 3), (24.0, 7), (27.0, 5), (27.5, 5), (28.0, 2), (29.3, 3), (30.6, 1)])


def lean(sound: np.ndarray) -> np.ndarray:
    """The players and the sea a little closer while somebody speaks: the mix ducks them there, and they should be felt, not lost."""
    shape = [(0.0, LEAN)]
    for start, end in SAID:
        shape += [(max(start - .06, .001), 0.0), (start + .12, LEAN), (end - .25, LEAN), (end - .02, 0.0)]
    return sound * points(shape[1:])


def held(sound: np.ndarray, shape: list[tuple[float, float]]) -> np.ndarray:
    """The sound, first set to an RMS of 0 dBFS, at the loudness in dBFS that `(second, dB)` points draw."""
    return sound / np.sqrt(np.mean(sound ** 2)) * points(shape)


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


def endless(piece: np.ndarray) -> np.ndarray:
    """A short recording as long as the film, forward and backward by turns, so that no wave comes back the same way."""
    need, over = round(SECONDS * RATE) + RATE, RATE
    ramp, turned, loop = np.linspace(0, 1, over)[:, None] ** .5, piece[::-1], piece
    while len(loop) < need:
        loop = np.concatenate([loop[:-over], loop[-over:] * ramp[::-1] + turned[:over] * ramp, turned[over:]])
        turned = turned[::-1]
    return loop


def filtered(sound: np.ndarray, kind: str, hz: float | list[float], order: int = 2) -> np.ndarray:
    """The sound through a Butterworth filter."""
    return sosfilt(butter(order, hz, kind, fs=RATE, output="sos"), sound, axis=0)


def sea() -> np.ndarray:
    """The sea below, the water at the hull, and the sonar room."""
    need, surf = round(SECONDS * RATE), read(FIELD / "ocean.mp3")
    deep = held(filtered(openings(endless(slower(surf[RATE : 6 * RATE], .5)), [(170, .4, 1.0), (430, .3, .9)], .35, 4)[:need], "lowpass", 900, 4), [
        (0, -33), (2.9, -33), (3.0, -41), (5.55, -41), (5.7, -33), (8.9, -33), (9.0, -31), (10.4, -32), (11.4, -35), (15.1, -35), (18.6, -34), (23.8, -34), (24.0, -38), (27.7, -37), (28.5, -34), (30.6, -31)])
    # Small waves against a hull: they come about every second and a half, never evenly.
    now, rng, laps = np.arange(need) / RATE, np.random.default_rng(12), np.zeros(need)
    at = 0.1
    while at < SECONDS:
        rise, fall = rng.uniform(.09, .16), rng.uniform(.28, .5)
        laps += rng.uniform(.5, 1) * np.where(now < at, np.exp(-(((now - at) / rise) ** 2)), np.exp(-(now - at) / fall))
        at += rng.uniform(.8, 1.7)
    hull = openings(endless(slower(surf[RATE : 6 * RATE], .8)), [(620, .3, 1.0), (1250, .25, .5)], .3, 8)[:need] * (.12 + laps)[:, None]
    hull = held(filtered(hull, "lowpass", 3200), [
        (0, -38), (1.2, -40), (2.95, -44), (3.0, -80), (21.6, -80), (21.7, -44), (23.8, -42), (23.95, -32), (27.6, -32), (27.8, -36), (29.4, -34), (30.0, -31), (30.6, -31)])
    stove = np.zeros((need, 2))
    place(stove, filtered(read(FIELD / "fire.mp3")[30 * RATE : 33 * RATE], "bandpass", [160, 2600]), 2.95)
    return deep + hull + held(stove, [(0, -90), (2.98, -90), (3.04, -47), (5.5, -47), (5.66, -90), (30.6, -90)])


def carve(source: np.ndarray, seconds: float, bands: list[tuple[float, float, float, float]], shape: list[tuple[float, float]] | np.ndarray,
          pan: tuple[float, float] = (0.0, 0.0)) -> np.ndarray:
    """`seconds` cut out of a recording, with its loudest moment at 0 dBFS.

    Each of `bands` is `(Hz at the start, Hz at the end, width as a part of it, strength)`, `shape` holds
    `(part of the length, loudness)` points or a loudness for every sample, and `pan` runs from its first to its second value.
    """
    need = round(seconds * RATE)
    where, when, grains = stft(source.mean(axis=1)[:need], RATE, nperseg=1024, noverlap=768)
    part, mask = np.clip(when / seconds, 0, 1), np.zeros(grains.shape)
    for first, last, width, strength in bands:
        center = first * (last / first) ** part
        mask += strength * np.exp(-.5 * ((where[:, None] - center) / (center * width)) ** 2)
    sound = istft(grains * mask, RATE, nperseg=1024, noverlap=768)[1]
    sound = np.pad(sound, (0, max(0, need - len(sound))))[:need]
    sound *= shape if isinstance(shape, np.ndarray) else np.interp(np.linspace(0, 1, need), *zip(*shape, strict=True))
    angle = np.pi / 4 * (1 + np.linspace(*pan, need))
    return np.stack([np.cos(angle), np.sin(angle)], axis=1) * sound[:, None] / np.max(np.abs(sound))


GLASS = (0, 3, 5, 8, 12, 15)
"""The notes that fish ring back, in half steps above the ping: C, and with it the chord and the tune."""


@cache
def struck() -> dict[tuple[str, int], np.ndarray]:
    """Small pieces of metal, struck once each and left to ring: a bar for the ping and the tongues of a music box for the fish."""
    result = {}
    for metal, strength in (("vibraphone", .62), ("music box", .55)):
        band = Band(bpm=60, seed=1, loose=0, room=.3)
        band.play(metal, [(3 * n, 2.6, 84 + step, strength) for n, step in enumerate(GLASS)])
        sound = band.render(3 * len(GLASS))
        for n, step in enumerate(GLASS):
            one = sound[3 * n * RATE : (3 * n + 3) * RATE]
            first = max(0, int(np.argmax(np.abs(one).max(axis=1) > .05 * np.max(np.abs(one)))) - RATE // 500)
            result[metal, step] = one[first:] / np.max(np.abs(one))
    return result


def bell(step: int, seconds: float, top: float = 3800) -> np.ndarray:
    """One tongue of the music box, `step` half steps above the ping, dying away within `seconds`; `top` takes the edge off it."""
    sound = filtered(struck()["music box", step], "lowpass", top)[: round(seconds * RATE)]
    sound = sound * np.exp(-np.linspace(0, 4.6, len(sound)))[:, None]
    return sound / np.max(np.abs(sound))


def ping() -> np.ndarray:
    """One ping: a bar with a small bell and a music box behind it, and the sea that gives it back later, duller, and from both sides."""
    once = np.zeros((round(1.8 * RATE), 2))
    place(once, struck()["vibraphone", 0], 0)
    place(once, bell(0, 1.4), .006, -9)
    place(once, filtered(hit("perc_bell2", .651, 1.2), "bandpass", [700, 3000]), 0, -17)
    once *= np.interp(np.arange(len(once)) / RATE, [0, .5, 1.8], [1, .6, 0])[:, None]
    total = np.zeros((round(2.6 * RATE), 2))
    for late, gain, left, right, top in ((0, 0, 1, 1, 4200), (.19, -11, .4, 1, 1900), (.34, -14, 1, .5, 1600), (.57, -18, .6, 1, 1400)):
        place(total, filtered(once, "lowpass", top) * [left, right], late, gain)
    return total / np.max(np.abs(total))


@cache
def pot() -> np.ndarray:
    """The recording of the mud pot, read once."""
    return read(FIELD / "mud-bubbles.mp3")


def bubble(at: float, seconds: float, pitch: float = 1.0) -> np.ndarray:
    """One bubble that opens, from `at` in the recording of the mud pot, peak at 0 dBFS."""
    sound = slower(filtered(pot()[round((at - .06) * RATE) : round((at + .25) * RATE)], "highpass", 280, 3), pitch)[: round(seconds * RATE)]
    first = max(0, int(np.argmax(np.abs(sound).max(axis=1) > .25 * np.max(np.abs(sound)))) - RATE // 400)
    sound = sound[first:].copy()
    sound *= np.interp(np.arange(len(sound)), [0, 60, len(sound) * .4, len(sound)], [0, 1, .7, 0])[:, None]
    return sound / np.max(np.abs(sound))


POPS = (16.26, 77.51, 58.60, 45.54, 90.42, 60.73)
"""Clean single bubbles in the recording, in seconds."""


def eyes(total: np.ndarray) -> None:
    """The first eye opens, shuts, and opens for good; a few follow, then a wave of them runs outward to both sides."""
    rng = np.random.default_rng(5)
    place(total, bubble(16.26, .16, 1.25), 9.42, -14)
    place(total, bubble(77.51, .1, .95), 9.63, -21)
    place(total, bubble(16.26, .16, 1.35), 9.8, -15)
    times = [(at, -21.0) for at in (9.98, 10.06, 10.15, 10.2, 10.3)] + [(10.38 + .54 * rng.beta(1.6, 1.5), -22.0) for _ in range(46)]
    for at, gain in times:
        side = np.clip((at - 9.9) * 1.1, 0, .95) * rng.choice((-1, 1))
        place(total, bubble(POPS[rng.integers(len(POPS))], .09, rng.uniform(1.3, 2.6)) * [np.sqrt(1 - side), np.sqrt(1 + side)], at, gain + rng.uniform(-6, 2))


def glints(total: np.ndarray, start: float, seconds: float, count: int, gain: float, seed: int, falls: float = 0.0) -> None:
    """Fish that ring back while a ring goes by: tongues of a music box on the notes of the chord."""
    rng = np.random.default_rng(seed)
    for n in range(count):
        part = (n + rng.uniform(0, .8)) / count
        step = GLASS[int(np.clip(rng.integers(6) - falls * part, 0, 5))]
        side = rng.uniform(-.8, .8)
        place(total, bell(step, rng.uniform(.35, .8), 3800) * [np.sqrt(1 - side), np.sqrt(1 + side)], start + seconds * part, gain + rng.uniform(-7, 0) - 4 * part)


def pencil() -> np.ndarray:
    """The pencil on the paper recorder, as loud as the drawn line is quick, brighter as it climbs, and dead at its stop."""
    seconds, now = 1.75, 3.0 + np.arange(round(1.75 * RATE)) / RATE
    line = 7 * np.sin(now * 9) + 5 * np.sin(now * 23 + 1) + 4 * np.sin(now * 41)
    climb = np.clip((now - 3.05) / 1.7, 0, 1)
    pace = np.abs(np.gradient(line, 1 / RATE)) / 200 + 1.6 * climb * (1 - climb) + .22
    grain = np.interp(now, np.arange(3, 5, .012), np.random.default_rng(3).uniform(.45, 1, len(np.arange(3, 5, .012))))
    shape = pace ** .8 * grain * np.interp(now, [3.0, 3.03, 4.735, 4.75], [0, 1, 1, 0])
    return carve(hit("ambi_sauna")[RATE:], seconds, [(900, 1500, .35, .9), (2300, 3600, .3, 1.0)], shape, (.25, .4))


def effects() -> np.ndarray:
    """The pings, the floor that gets up, and what the animals and the people do, each on its frame."""
    total, surf = np.zeros((round(SECONDS * RATE), 2)), slower(read(FIELD / "ocean.mp3")[RATE:], .6)
    place(total, ping(), -.004, -11)
    place(total, ping(), 1.75, -13)
    # Before the cut the ping is in the operator's headphones.
    place(total, filtered(ping(), "bandpass", [700, 1500]), 5.27, -16)
    place(total, ping(), 6.05, -13)
    place(total, ping(), 6.83, -12)
    heave = slower(read(FIELD / "thunder.mp3")[round(4.0 * RATE) : round(6.5 * RATE)], .8)
    place(total, carve(heave, 2.12, [(85, 120, .5, 1.0), (260, 380, .4, 1.3)], [(0, 0), (.25, .6), (.55, 1), (.75, .5), (.97, .3), (1, 0)]), .88, -12)
    place(total, pencil(), 3.0, -14)
    place(total, filtered(hit("tabla_ke2", 1.7), "lowpass", 4000) * [.7, 1], 4.748, -13)
    eyes(total)
    glints(total, 11.78, 1.2, 17, -14, 2, 2)
    glints(total, 14.07, 1.0, 13, -16, 6, 2)
    for at, side in ((12.71, .5), (13.73, -.6)):   # the squid pumps
        place(total, carve(surf[round(at * RATE) % RATE :], .5, [(420, 230, .4, 1.0), (900, 520, .3, .4)], [(0, 0), (.12, 1), (.4, .5), (1, 0)], (side, side - .5)), at - .05, -14)
    # The hunter: water that a large body pushes ahead of it.
    place(total, carve(surf, 1.9, [(130, 90, .5, 1.0), (330, 210, .35, .8)], [(0, 0), (.45, 1), (.65, .8), (1, 0)], (-.9, .9)), 15.45, -15)
    # The first eye's own sound, for the same eye.
    place(total, bubble(77.51, .1, 1.0), 26.43, -20)
    place(total, bubble(77.51, .1, 1.15), 26.93, -21)
    # The lights sink: the tune from its last note to its first, and a few bells around it.
    for at, step, gain in ((28.36, 12, -19), (28.78, 8, -19), (29.2, 5, -20), (29.62, 3, -19)):
        place(total, bell(step, 1.3, 3400), at, gain)
    glints(total, 28.3, 1.6, 9, -27, 9, 4)
    # The switch in the boat.
    switch = hit("perc_till", .9)[round(.022 / .9 * RATE) :][: round(.05 * RATE)] * np.exp(-np.linspace(0, 6, round(.05 * RATE)))[:, None]
    place(total, filtered(switch, "lowpass", 4200) / np.max(np.abs(switch)), 30.0, -12)
    return total


def main() -> None:
    """Write both layers beside the film."""
    mix(HERE / "music.wav", lean(ride(music()) + sea()))
    mix(HERE / "effects.wav", effects())


if __name__ == "__main__":
    main()
