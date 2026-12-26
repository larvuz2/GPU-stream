# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The sound of "Pull this thread, and Grandpa disappears": a lullaby that is undone, washed, and knitted again.

    /opt/moody-tools/bin/python score.py      # writes music.wav and effects.wav beside this file

**Players.** An upright piano with its felt down, and a cello: the house and Grandpa. Each generation brings one more
voice, a clarinet for the mother, a plucked viola for the child, and a music box for the baby.

**Tune.** D F G F, a leap up to D, C, A, and home to B flat. The leap is the family's eyebrow, and it falls on the frame in which
one is lifted. Under the hook the piano plays it over a red sweater and never gets home: the collar goes on the A. The thread
keeps a note or two of it, the curls put it back for a second, and the washing leaves one held note on the cello. The
mother has it in C and the child in A, a minor third lower; F7 shares its A with the child and leads back to B flat,
where the baby's eyebrow answers and "warm" is the first B flat the tune ever reaches. In the last scene
the cello, which is Grandpa again, plays it once more, one note to a beat, under everybody.

**Time.** All times are seconds, since each phrase hangs on frames. The pulse is a slow three, near 76 to the minute; while Grandma
winds, one turn of her hand is one beat, and the ball sets the last waltz: it lands on its third beat.

**Needles and stitches.** `Rows` is the front that runs along the rows in `film.cpp`, so a stitch pops where and when it does on
screen, from left to right and back. A stitch is a small drum skin touched with a finger, dulled as wool would; a needle is
a stick on the rim of a snare, cut to its first hundredth of a second. They are the only drums.

**Place.** A stove behind the room. Its cracks are held down, because the film has ticks of its own.

Used: MuseScore General (MIT; S. Christian Collins, Frank Wen, and others) for all instruments and the rim. Sonic Pi's samples
(CC0) `tabla_te1`, `tabla_te2`, `tabla_ke1`, and `tabla_ke3` (dio_333), and `ambi_sauna` (hullum). US National Park Service (public
domain, nps.gov) `fire` (Maple Fire, Yellowstone), `mud-bubbles` (Fountain Paint Pot, Yellowstone), and `stream` (Muir Woods).
"""

from __future__ import annotations

import sys
from dataclasses import dataclass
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
TURN = 2 * np.pi / 11
"""How long Grandma's hand takes to go round once."""
WALTZ = 0.593
"""One beat of the last waltz, counted from 23.28."""


def spin(notes: list[Note]) -> list[Note]:
    """Notes in turns of Grandma's hand, counted from the frame on which the camera reaches her."""
    return [(3.98 + at * TURN, turns * TURN, what, strength) for at, turns, what, strength in notes]


def waltz(notes: list[Note]) -> list[Note]:
    """Notes in beats of the last waltz."""
    return [(23.28 + at * WALTZ, beats * WALTZ, what, strength) for at, beats, what, strength in notes]


def rung(notes: list[Note]) -> list[Note]:
    """Notes of a music box, whose teeth nobody damps: each sounds until its own tooth is plucked again, or a second and a half."""
    return [(at, min([1.5, *(later[0] - at - .03 for later in notes if later[2] == what and later[0] > at)]), what, strength) for at, _, what, strength in notes]


def parts() -> dict[str, tuple[str, list[Note], dict[str, float]]]:
    """Every part of the piece: its instrument, its notes, and where the player sits."""
    return {
        "piano": ("felt piano", [
            # The tune, whole but for its last note.
            (.03, 1.25, ["Bb1", "F2"], .5), (.04, .38, "D3", .56), (.42, .38, "F3", .52), (.80, .36, "G3", .58), (1.15, .2, "F3", .42),
            (1.34, .7, ["G2", "D4"], .7), (1.72, .4, "Bb2", .34), (1.78, .32, "C4", .54), (2.08, .9, ["F2", "Eb3"], .44), (2.1, .5, "A3", .56),
            # It comes apart as his face does, one string after another.
            (2.46, .16, "C5", .5), (2.55, .14, "A4", .42), (2.63, .2, "F4", .46), (2.73, .14, "Eb4", .38), (2.80, .2, "C4", .4), (2.92, .3, "A3", .36),
            (3.17, .7, ["G2", "D3"], .42), (3.6, .35, "Bb3", .34),
            # A hand that winds: six notes to three turns.
            *spin([(0, .5, "G2", .46), (.5, .5, "D3", .3), (1, .5, "Bb3", .4), (1.5, .5, "C4", .34), (2, .5, "Bb3", .38), (2.5, .5, "D3", .28),
                   (3, .5, "Eb2", .46), (3.5, .5, "Bb2", .32), (4, .5, "G3", .4), (4.45, .5, "D4", .4)]),
            (6.95, .5, ["C3", "G3"], .36),
            # The curls remember.
            (8.15, 1.0, ["Eb2", "Bb2"], .44), (8.2, .14, "D3", .44), (8.33, .14, "F3", .46), (8.46, .14, "G3", .5), (8.58, .12, "F3", .4), (8.7, .5, "D4", .6),
            (9.14, .5, ["F2", "Eb3"], .4), (9.2, .4, "C4", .46), (9.62, .7, "A3", .5),
            # Three rings on the water, the wool on its peg, and the curls that let go from the top down.
            (10.62, .9, ["Bb1", "F2"], .46), (10.82, .3, "F3", .3), (11.02, .4, "A3", .32), (11.38, .6, "C4", .38), (11.62, .7, ["G1", "D2"], .42), (11.98, .4, "Bb3", .3),
            (12.35, 1.3, ["Eb2", "Bb2"], .4), (12.42, .3, "D4", .42), (12.6, .3, "Bb3", .36), (12.79, .3, "G3", .32), (13.0, .8, "F3", .28),
            # The mother, in C.
            (14.2, .75, ["C2", "G2"], .46), (14.56, .4, "E3", .3), (14.97, .5, ["A1", "E2"], .46), (15.22, .3, "C3", .3), (15.45, .6, ["G1", "F2"], .44), (15.74, .4, "D3", .32),
            # The child, in A, and one chord that turns the corner.
            (16.18, .42, ["A1", "E2"], .5), (16.62, .38, ["D2", "A2"], .46), (16.98, .25, ["E2", "D3"], .4), (17.23, .24, ["F2", "Eb3"], .46),
            # The hat, and a hush.
            (17.5, .9, ["Bb1", "F2"], .46), (17.95, .45, "D3", .3), (18.42, .8, ["Eb2", "Bb2", "G3"], .38), (19.0, .9, "D3", .26),
            # The answer: the whole tune, where Grandpa had it.
            (20.32, .7, "Bb2", .34), (20.32, .2, "D3", .5), (20.5, .2, "F3", .52), (20.68, .2, "G3", .56), (20.87, .17, "F3", .46),
            (21.06, .5, ["G2", "D3", "D4"], .68), (21.55, .42, ["Eb2", "Bb2", "C4"], .56), (21.98, .42, ["F2", "C3", "A3"], .54),
            (22.42, .85, ["Bb1", "F2", "D3", "Bb3"], .66), (22.84, .4, "F4", .38),
            # The waltz of the ball.
            *waltz([(0, .9, ["Eb2", "Bb2"], .5), (1, .7, ["G3", "D4"], .32), (2, .9, "D2", .46), (2.5, .4, "A3", .3), (3, .9, ["G2", "D3"], .48), (3.5, .4, "Bb3", .3),
                    (4, .9, "C2", .46), (4.5, .4, ["G3", "Bb3"], .3), (5, .9, ["F2", "C3"], .48), (5.5, .4, "G3", .3), (6, .74, ["F2", "Eb3"], .44)]),
            # Home; and the eyebrow, once more, to us.
            (27.32, 2.3, ["Bb1", "F2", "D3", "G3", "C4"], .6), (28.24, .22, "F4", .44), (28.42, 1.2, "D5", .58),
        ], {"gain": 0.0, "pan": -.12}),
        "cello": ("cello", [
            (1.34, .74, "Bb2", .4), (2.08, .8, "Eb3", .36), (3.17, .8, "G2", .42), (3.98, 1.68, "Bb2", .4), (5.69, 1.15, "G2", .4), (6.95, .4, "C3", .34),
            (8.15, .95, "Bb2", .44), (9.14, .5, "A2", .42),
            # The held note.
            (10.55, 2.85, "D3", .5),
            (14.2, .74, "C3", .38), (14.97, .46, "A2", .4), (15.45, .6, "G2", .4), (16.18, .98, "A2", .42), (17.2, .3, "F2", .42),
            (17.5, .82, "Bb2", .4), (18.42, 1.75, "Bb2", .4),
            (20.5, .55, "D3", .34), (21.06, .49, "G2", .5), (21.55, .43, "Eb2", .5), (21.98, .44, "F2", .52), (22.42, .76, "Bb2", .54),
            # Grandpa's tune, one note to a beat, home at the end of the row.
            *waltz([(0, .95, "Bb2", .42), (1, .97, "D3", .54), (2, .97, "F3", .54), (3, .97, "G3", .6), (4, .97, "D4", .7), (5, .97, "C4", .6), (6, .8, "A3", .58)]),
            (27.32, 2.3, "Bb3", .56),
        ], {"gain": 0.0, "pan": .2, "swell": .15, "lay": -160}),
        "clarinet": ("clarinet", [
            (14.0, .24, "E3", .44), (14.25, .24, "G3", .48), (14.5, .24, "A3", .52), (14.75, .2, "G3", .44), (14.95, .5, "E4", .62), (15.45, .28, "D4", .54), (15.73, .5, "B3", .5),
            (16.2, .37, "A3", .36), (16.62, .32, "A3", .36), (16.98, .25, "G#3", .34), (17.23, .27, "A3", .36), (17.5, .9, "F3", .34),
            (21.06, .49, "Bb3", .44), (21.55, .43, "G3", .42), (21.98, .44, "Eb3", .4), (22.42, .42, "D3", .42), (22.84, .2, "F4", .4), (23.05, .25, "A4", .42),
            *waltz([(0, .72, "G3", .46), (.72, .4, "Bb3", .44), (1.13, .85, "C4", .52), (2, 1, "A3", .4), (3, 1, "Bb3", .4), (4, .95, "G3", .4), (5, .95, "Bb3", .42)]),
            (26.8, .16, "F4", .4), (26.97, .16, "G4", .42), (27.14, .16, "A4", .44), (27.32, 1.05, "D4", .42), (28.42, 1.2, "F4", .36),
        ], {"gain": 0.0, "pan": -.3, "swell": .25, "lay": -30}),
        "viola": ("pizzicato", [
            # The mustache twitches, and is gone.
            (2.70, .1, "Eb4", .44), (2.84, .1, "E4", .5), (3.0, .3, "F#3", .52),
            # The thread runs away from her hands in curls, is tugged, and jumps back.
            *[(at, .12, note, touch) for at, note, touch in (
                (6.22, "F4", .4), (6.3, "G4", .5), (6.38, "F4", .42), (6.46, "D4", .4), (6.54, "Eb4", .48), (6.62, "D4", .42), (6.71, "Bb3", .4), (6.8, "C4", .46), (6.89, "Bb3", .4), (6.98, "G3", .42),
                (7.28, "D4", .56), (7.38, "G3", .56), (7.46, "D4", .5), (7.55, "G3", .46), (7.66, "C4", .42), (7.79, "G3", .36), (7.95, "Bb3", .32))],
            (8.2, .12, "D3", .3), (8.33, .12, "F3", .32), (8.46, .12, "G3", .34), (8.58, .12, "F3", .3), (8.7, .3, "D4", .42),
            # The child, quick and a little cheeky, throws the thread over its shoulder.
            (16.18, .12, "C#3", .5), (16.29, .12, "E3", .52), (16.4, .12, "F#3", .56), (16.51, .1, "E3", .46), (16.62, .3, "C#4", .68), (16.86, .12, "B3", .5), (16.98, .12, "G#3", .5),
            (17.1, .1, "E4", .46), (17.19, .1, "A4", .5), (17.28, .1, "C5", .52), (17.38, .12, "Eb5", .56),
            (21.3, .2, "F3", .38), (21.55, .2, "G3", .4), (21.77, .2, "Bb3", .38), (22.2, .2, "Eb3", .36), (22.42, .5, ["F3", "D4"], .5),
            # Up with the ball, down with the ball; and a tail that wags twice a second.
            (23.62, .2, "Bb3", .36), (23.95, .25, "D4", .52), (24.47, .25, "D3", .54), (24.77, .2, "A3", .42),
            (25.06, .2, "D3", .4), (25.36, .2, "Bb3", .36), (25.65, .2, "Eb3", .4),
            (25.93, .12, "C4", .46), (26.17, .12, "G3", .4), (26.41, .12, "C4", .44), (26.65, .12, "G3", .38), (26.89, .12, "Eb4", .44), (27.1, .12, "C4", .4), (27.36, .6, ["F3", "D4"], .46),
        ], {"gain": 0.0, "pan": .34, "lay": -12}),
        "music box": ("music box", rung([
            # Round and round, higher and slower, to the bobble.
            (17.5, .2, "F6", .42), (17.6, .2, "G6", .36), (17.71, .2, "D6", .36), (17.83, .2, "G6", .42), (17.96, .2, "Bb6", .36), (18.1, .2, "F6", .38), (18.25, .2, "C7", .42), (18.42, .8, "F7", .46),
            (19.03, .8, "G6", .24),
            (20.32, .2, "D6", .42), (20.5, .2, "F6", .44), (20.68, .2, "G6", .48), (20.87, .2, "F6", .4), (21.06, .5, "D7", .6), (21.55, .4, "C7", .48), (21.98, .4, "A6", .46),
            (22.42, .8, "Bb6", .58), (22.63, .5, "F6", .34), (23.05, .3, "D6", .34),
            *waltz([(0, .5, "G6", .36), (1.13, .5, "D7", .4), (2, .4, "C7", .36), (2.5, .4, "A6", .32), (3.5, .4, "Bb6", .34), (4.5, .5, "G6", .32), (5.5, .4, "C7", .34)]),
            (26.94, .3, "F6", .38), (27.13, .3, "A6", .4), (27.32, 1.0, "Bb6", .46), (27.75, .44, "F6", .3), (28.24, .2, "F6", .42), (28.45, 1.1, "D7", .56), (28.98, .6, "Bb6", .34),
        ]), {"gain": 0.0, "pan": .1}),
    }


LEVELS = {"piano": 0.0, "cello": 0.5, "clarinet": 1.5, "viola": 3.0, "music box": 7.0}
"""What each player is turned up or down by, in dB, so that nobody sits in another's lap."""


def music() -> np.ndarray:
    """The piece, as long as the picture."""
    band = Band(bpm=60, seed=76, loose=0.85, room=0.36)
    for name, (instrument, notes, seat) in parts().items():
        band.play(instrument, notes, **{**seat, "gain": LEVELS[name]})
    return band.render(SECONDS)


def fall() -> np.ndarray:
    """The cello's hand slides down the string while the face lets go: one bowed A that is played back slower and slower, down to the D that is then held."""
    band = Band(bpm=60, seed=3, loose=0, room=0.3)
    band.play("cello", [(0, 1.3, "A3", .5)], pan=.2)
    note = band.render(1.8)
    along = np.linspace(0, 1, round(1.05 * RATE))
    steps = np.interp(along, [0, .16, .8, 1], [0, -.3, -6.6, -7])
    where = np.cumsum(2 ** (steps / 12)) + .06 * RATE
    slid = np.stack([np.interp(where, np.arange(len(note)), note[:, side]) for side in (0, 1)], axis=1)
    return slid * np.interp(along, [0, .08, .5, 1], [0, 1, .8, 0])[:, None] / np.max(np.abs(slid))


@dataclass(frozen=True)
class Rows:
    """The front that eats or makes rows of stitches in `film.cpp`: `sweeps` of them from `start` to `end`, faster toward the end where `power` is over 1."""

    start: float
    end: float
    sweeps: int
    power: float = 1.0

    def when(self, row: float) -> float:
        """The second at which the front has done `row` rows."""
        return self.start + (self.end - self.start) * (row / self.sweeps) ** (1 / self.power)

    def stitches(self, each: int) -> list[tuple[float, float, bool]]:
        """`each` stitches of every row as `(second, side from -1 to 1, whether it ends the row)`."""
        found = []
        for row in range(self.sweeps):
            for n in range(each):
                part = (n + .5) / each
                eased = .5 - np.sin(np.arcsin(1 - 2 * part) / 3)   # the inverse of the front's smoothstep
                found.append((self.when(row + eased), (2 * part - 1) * (1 if row % 2 == 0 else -1), n == each - 1))
        return found


HEM, GIRL, GIRL_OFF = Rows(-.52, 2.36, 11, 1.32), Rows(14.22, 15.75, 12, 1.1), Rows(15.98, 16.75, 8)
CHILD, CHILD_OFF = Rows(16.2, 17.0, 8), Rows(17.22, 17.85, 6)


def sided(mono: np.ndarray, side: float) -> np.ndarray:
    """One channel as two, placed from left (-1) to right (1), with its peak at 0 dBFS."""
    return mono[:, None] * [np.sqrt(1 - .8 * side), np.sqrt(1 + .8 * side)] / np.max(np.abs(mono))


@cache
def skin(which: int) -> np.ndarray:
    """A finger on a small drum, without its slap."""
    return sosfilt(butter(1, [160, 1500], "bandpass", fs=RATE, output="sos"), hit(("tabla_te2", "tabla_te1", "tabla_ke3")[which % 3], 1, .09).mean(axis=1))


def stitch(which: int, pitch: float, side: float) -> np.ndarray:
    """One loop that slips out of the next: soft, round, and gone."""
    tap = skin(which)
    tap = np.interp(np.arange(0, len(tap) - 1, pitch), np.arange(len(tap)), tap)
    tap[:48] *= np.linspace(0, 1, 48)
    return sided(tap, side)


@cache
def rims() -> list[np.ndarray]:
    """A stick on the rim of a snare at four strengths, cut before the drum answers."""
    band = Band(bpm=60, seed=5, loose=0, room=0)
    band.drums([(.1 + n, "rim", touch) for n, touch in enumerate((.3, .42, .54, .66))], lay=0)
    sound, found = band.render(4).mean(axis=1), []
    for n in range(4):
        tick = sound[n * RATE: (n + 1) * RATE]
        first = np.flatnonzero(np.abs(tick) > .02 * np.max(np.abs(tick)))[0]
        found.append(sosfilt(butter(1, [650, 4200], "bandpass", fs=RATE, output="sos"), tick[first: first + RATE // 12]))
    return found


def needle(which: int, hand: int, side: float = 0.0) -> np.ndarray:
    """Wood against wood: the right needle is a little thinner than the left one."""
    pitch = (1.22, 1.46)[hand % 2] * (1 + .03 * np.sin(which * 2.4))
    tick = rims()[which % 4]
    tick = np.interp(np.arange(0, len(tick) - 1, pitch), np.arange(len(tick)), tick)
    return sided(tick * np.exp(-np.arange(len(tick)) / (.011 * RATE)), side)


@cache
def pot() -> np.ndarray:
    """The recording of the mud pot without the rumble of its hill."""
    return sosfilt(butter(2, [150, 4000], "bandpass", fs=RATE, output="sos"), read(FIELD / "mud-bubbles.mp3").mean(axis=1))


def drop(which: int, pitch: float, seconds: float = .2, side: float = 0.0) -> np.ndarray:
    """One pop of the mud pot, `pitch` times as fast; the faster, the smaller the drop."""
    start = round((POPS[which % len(POPS)] - .012) * RATE)
    pop = pot()[start: start + round(seconds * pitch * RATE)]
    pop = np.interp(np.arange(0, len(pop) - 1, pitch), np.arange(len(pop)), pop)
    pop[: RATE // 1000] *= np.linspace(0, 1, RATE // 1000)
    return sided(pop * np.minimum(1, np.linspace(4, 0, len(pop))), side)


def carve(source: np.ndarray, seconds: float, bands: list[tuple[float, float, float, float]], shape: list[tuple[float, float]], side: float = 0.0) -> np.ndarray:
    """`seconds` cut out of a recording, with its loudest moment at 0 dBFS.

    Each of `bands` is `(Hz at the start, Hz at the end, width as a part of it, strength)`, and `shape` holds
    `(part of the length, loudness)` points.
    """
    need = round(seconds * RATE)
    where, when, grains = stft(source.mean(axis=1)[:need], RATE, nperseg=1024, noverlap=768)
    part, mask = np.clip(when / seconds, 0, 1), np.zeros(grains.shape)
    for first, last, width, strength in bands:
        center = first * (last / first) ** part
        mask += strength * np.exp(-0.5 * ((where[:, None] - center) / (center * width)) ** 2)
    sound = istft(grains * mask, RATE, nperseg=1024, noverlap=768)[1]
    sound = np.pad(sound, (0, max(0, need - len(sound))))[:need]
    return sided(sound * np.interp(np.linspace(0, 1, need), *zip(*shape, strict=True)), side)


def washroom(sound: np.ndarray, seconds: float = 1.1) -> np.ndarray:
    """`sound` in a bare room, heard as many short echoes that thin out."""
    rng, total = np.random.default_rng(8), np.zeros((len(sound) + round(seconds * RATE), 2))
    place(total, sound, 0)
    dull = sosfilt(butter(1, 1800, fs=RATE, output="sos"), sound, axis=0)
    for _ in range(260):
        late = seconds * rng.uniform(.02, .95) ** 1.3
        place(total, dull * rng.choice([-1, 1], 2), late, -25 - 26 * late / seconds)
    return total


def sleeper(total: np.ndarray) -> None:
    """The newborn: slow breaths in the rhythm in which it is seen to breathe, and one yawn, mouth and all."""
    steam = hit("ambi_sauna")
    into, out = [(0, 0), (.6, 1), (1, 0)], [(0, 0), (.2, 1), (.55, .5), (1, 0)]
    for start, long, inward, gain in ((18.55, .7, False, -27), (20.6, .8, True, -27), (21.85, .9, False, -27)):
        bands = [(620, 900, .3, 1), (1900, 2300, .2, .35)] if inward else [(800, 520, .3, 1), (2000, 1500, .2, .3)]
        place(total, carve(steam[round((start % 3) * RATE):], long, bands, into if inward else out, .1), start, gain)
    place(total, carve(steam[RATE:], .62, [(520, 1050, .2, 1), (1500, 2100, .16, .7), (3300, 3500, .1, .12)], [(0, 0), (.25, .4), (.7, 1), (1, 0)], .1), 19.42, -20)
    place(total, carve(steam[2 * RATE:], .58, [(1150, 480, .16, 1), (2200, 1300, .14, .6)], [(0, 0), (.2, 1), (.5, .6), (1, 0)], .1), 19.9, -17)
    place(total, drop(3, 3.6, .06, .1), 20.47, -23)


def ball(total: np.ndarray) -> None:
    """A ball of wool on a floorboard: soft touches that follow each other as fast as it rolls, two landings, and its rest."""
    rng, touch, now = np.random.default_rng(12), sosfilt(butter(1, [130, 700], "bandpass", fs=RATE, output="sos"), hit("tabla_ke3", 1.5).mean(axis=1)), 23.62
    while now < 28.6:
        speed = np.interp(now, [23.62, 23.85, 23.95, 23.96, 24.45, 24.78, 25.5, 25.9, 26.45, 26.9, 27.4, 27.8, 28.6], [.2, .8, .8, 0, 0, .9, 1, .15, .12, 1, 1, .3, .08])
        if speed > 0:
            place(total, sided(touch, np.interp(now, [23.6, 25.9, 26.6, 28.6], [-.1, .7, .6, .6])), now, -25 + 8 * np.log2(speed + .2) + rng.uniform(-3, 2))
        now += rng.uniform(.75, 1.25) / (7 + 14 * speed)
    for at, gain, pitch in ((24.47, -12, 1.5), (24.77, -17, 1.7), (28.6, -20, 1.3)):
        thud = hit("tabla_ke3", pitch).mean(axis=1)
        place(total, sided(sosfilt(butter(1, [100, 900], "bandpass", fs=RATE, output="sos"), thud), .2), at, gain)


def effects() -> np.ndarray:
    """What the wool, the needles, the water, and the sleeper do, each on its frame."""
    total, rng = np.zeros((round(SECONDS * RATE), 2)), np.random.default_rng(97)
    # Stitches that go, from the frame on which they go; the last of a row a little rounder.
    for rows, each, gain, low, high in ((HEM, 6, -20, 1.35, 2.2), (GIRL_OFF, 4, -23, 1.6, 2.4), (CHILD_OFF, 4, -24, 1.7, 2.5)):
        for n, (at, side, last) in enumerate(rows.stitches(each)):
            if at >= 0:
                climb = low + (high - low) * n / (rows.sweeps * each)
                place(total, stitch(n, climb * rng.uniform(.92, 1.1), .7 * side), at + rng.normal(0, .004), gain + (3 if last else 0) - rng.uniform(0, 4))
    # His face runs down in ladders: every column a short row of stitches, each lower than the one above.
    for column in np.arange(17):
        start = 2.34 + .36 * rng.random()
        for n in range(6):
            place(total, stitch(column + n, 2.5 - .2 * n, column / 8 - 1), start + .055 * n, -25 - rng.uniform(0, 5))
    for n in range(5):   # and the mustache, wide and low
        place(total, stitch(2, 1.9 - .12 * n, .2 * (-1) ** n), 2.99 + .03 * n, -14 - n)
    # Wool that runs through Grandma's fingers, once a turn.
    steam, water = hit("ambi_sauna"), read(FIELD / "stream.mp3")
    for n in range(4):
        rub = carve(steam[n * RATE // 3:], .42, [(900, 1300, .35, 1), (2100, 2500, .25, .4)], [(0, 0), (.45, 1), (1, 0)], .1)
        place(total, rub, 4.02 + n * TURN, -27 - rng.uniform(0, 2))
    # Into the water, up again, and what runs off.
    deep = np.stack([np.interp(np.arange(0, len(water) - 1, .5), np.arange(len(water)), water[:, side]) for side in (0, 1)], axis=1)
    place(total, carve(deep, .75, [(420, 700, .4, 1), (1300, 1800, .3, .4)], [(0, 0), (.05, 1), (.3, .5), (.6, .3), (1, 0)]), 10.6, -16)
    place(total, washroom(drop(8, .7, .3)), 10.62, -13)
    place(total, drop(6, 1.0, .25, -.2), 10.82, -14)
    place(total, drop(0, 1.2, .2, .2), 11.02, -15)
    place(total, carve(deep[RATE:], .8, [(700, 1200, .4, 1), (2000, 2600, .3, .4)], [(0, 0), (.1, .5), (.33, 1), (.6, .4), (1, 0)]), 11.1, -20)
    for n in range(20):
        place(total, drop(n * 4, rng.uniform(1.8, 3.6), .1, rng.uniform(-.3, .3)), 11.32 + .62 * (n / 20) ** 1.3 + rng.uniform(0, .02), -17 - rng.uniform(0, 6) - .25 * n)
    place(total, sided(hit("tabla_ke1", 1.6).mean(axis=1), 0), 11.6, -15)
    for at, which, pitch, gain in ((11.98, 3, 2.1, -15), (12.32, 5, 2.35, -16), (12.68, 3, 2.0, -15), (13.22, 8, 1.75, -7)):
        place(total, washroom(drop(which, pitch, .16)), at, gain)
    # Needles: one stitch, another, and then rows. They slow down as the hat closes.
    slow = [13.65, 13.8, 14.0, 14.11, 14.2]
    fast = [row.when(n) for row in (GIRL, CHILD) for n in range(1, row.sweeps)]
    hat = [17.5 + .095 * n + .0058 * n * n for n in range(9)]
    people = [23.28 + WALTZ * beat for beat in (1, 1.5, 3, 3.5, 4, 4.5, 5, 5.25, 5.5, 6, 6.25)]
    for times, gain in ((slow, -9), (fast, -15), (hat, -14), (people, -18)):
        for n, at in enumerate(times):
            place(total, needle(n + round(at), n, .25 * (-1) ** n), at + rng.normal(0, .005), gain - (2.5 if n % 2 else 0) - rng.uniform(0, 2.5))
    place(total, stitch(1, 1.25, 0), 18.41, -11)   # the bobble
    place(total, drop(6, 1.9, .1), 18.415, -17)
    sleeper(total)
    ball(total)
    return sosfilt(butter(2, 95, "highpass", fs=RATE, output="sos"), total, axis=0)


RIDE = [(0, 3), (2.4, 3), (2.55, 2), (3.0, 2), (3.15, 0), (6.1, 0), (6.25, 3), (6.6, 3), (6.75, 0), (9.6, 0), (9.75, 3), (10.1, 3), (10.25, 0),
        (12.95, 0), (13.1, 2), (13.6, 0), (14.0, 3), (14.5, 3), (14.65, 0), (16.95, 0), (17.1, 3), (17.3, 3), (17.4, 0), (20.25, 0), (20.4, 3), (22.7, 4),
        (22.9, 3), (23.15, 3), (23.25, 1), (26.7, 1), (26.9, 3), (27.1, 3), (27.2, 0), (28.3, 0), (28.6, 2), (29.6, 4)]
"""The hand on the band's fader as `(second, dB)`: up a little wherever nobody speaks, and under the tune when it comes home."""


def stove() -> np.ndarray:
    """A fire behind an iron door: the breath of it, with every crack bent down to a murmur; lower once we are out in the snow."""
    fire = sosfilt(butter(2, [70, 1500], "bandpass", fs=RATE, output="sos"), field("fire", SECONDS, gain=0, start=16, fade=.01), axis=0)
    calm = np.sqrt(np.mean(fire ** 2))
    fire = np.tanh(fire / (1.6 * calm)) * 1.6 * calm
    level = np.interp(np.arange(len(fire)) / RATE, [0, 9.6, 10.6, 13.0, 13.4, 14.2, 23, 24.4, 28.4, 29.6], [1, 1, .7, .7, 1.2, 1, 1, .6, .6, .8])
    return fire / np.sqrt(np.mean(fire ** 2)) * 10 ** (-39 / 20) * level[:, None]


def main() -> None:
    """Write both layers beside the film."""
    band = music() * 10 ** (np.interp(np.arange(round(SECONDS * RATE)) / RATE, *zip(*RIDE, strict=True)) / 20)[:, None]
    place(band, fall(), 9.68, -17)
    mix(HERE / "music.wav", band, stove())
    mix(HERE / "effects.wav", effects())


if __name__ == "__main__":
    main()
