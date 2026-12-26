# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The sound of "Tomorrow is sitting on your bed": a farce on tiptoe that turns out to be a lullaby.

    /opt/moody-tools/bin/python score.py      # writes music.wav and effects.wav beside this file

**Players.** A few strings that pluck and later take up their bows, a bassoon, a tuba, and one percussionist who
moves from xylophone to celesta and minds the clock in the lab on a woodblock.

**Tune.** Each guest owns a few notes. The tooth taps twice and grins (D D E), the bill unrolls downward (B A G E), and the
cake wobbles between two neighbors (A B A). In G minor, at 100 to the minute, they get in each other's way. Written
down, each comes back on the celesta. When the drawings lie side by side in the page, so do the three motifs,
and in G major they are one lullaby. A new worry interrupts it before its end; the cake's candle goes out on
its last note.

**Time.** All times are seconds. In the farce a beat lasts 0.6 s from the tooth's landing, so the bill's word and the lamp's
click fall on beats 6 and 10. In the lab a step is half a second, one tick of its clock, which starts and stops with the hand.

**Objects.** `carve` cuts the pencil, the paper, the snore, and the puff out of recorded steam and fire, and `creak` lets
a recorded tap slip many times a second, as wood does.

**Place.** A window onto a pond at night, a little shut while the lab is on screen.

Used: MuseScore General (MIT; S. Christian Collins, Frank Wen, and others) for all instruments. Sonic Pi's samples `perc_till`,
`tabla_re`, and `tabla_ke2` (CC0; Zott820, dio_333), and `ambi_sauna` and `perc_door` (MIT; Sam Aaron). US National Park Service
(public domain, nps.gov) `frogs` (Boreal Chorus Frogs, Yellowstone) and `fire` (Maple Fire, Yellowstone).
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from scipy.signal import butter, istft, sosfilt, stft

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "tools"))
from band import FIELD, RATE, Band, Note, field, hit, mix, place, read  # noqa: E402

SECONDS = 29.4
LAND, BEAT = 0.36, 0.6


def farce(notes: list[Note]) -> list[Note]:
    """Notes in beats of the farce, as seconds of the film."""
    return [(LAND + beat * BEAT, beats * BEAT, what, strength) for beat, beats, what, strength in notes]


def music() -> np.ndarray:
    """The piece, as long as the picture."""
    band = Band(bpm=60, seed=41, loose=0.8, room=0.32)
    band.play("pizzicato", [
        # Tiptoe: a bass that creeps down by half steps, and two fingers after each beat.
        *farce([
            (0, .5, ["G2", "G3"], .62), (.5, .3, ["Bb3", "D4"], .34), (1, .4, "G2", .42), (1.5, .3, ["Bb3", "D4"], .3),
            (2, .4, "F#2", .5), (2.5, .3, ["A3", "D4"], .34), (3, .4, "F#2", .38), (3.5, .3, ["A3", "C4"], .32), (3.75, .2, "D4", .3),
            (4, .4, "F2", .54), (4.5, .3, ["Bb3", "D4"], .4), (5, .4, "E2", .5), (5.5, .3, ["Bb3", "D4"], .4),
            (6, .4, "Eb2", .6), (6.5, .3, ["G3", "C4"], .42), (7, .4, "D2", .5), (7.25, .2, "A2", .36), (7.5, .3, ["F#3", "C4"], .44),
            (7.75, .2, "A2", .36), (8, .3, "Eb2", .56), (8.25, .2, "Bb2", .38), (8.5, .3, ["G3", "C#4"], .48), (8.75, .2, "Bb2", .4),
        ]),
        # The hand comes out of the blanket on its fingertips; the click cuts the question off.
        (5.88, .12, ["D3", "D4"], .4), (6.0, .12, "Eb3", .36), (6.12, .12, "F#3", .42), (6.24, .1, ["A3", "D4"], .5),
        # The lab: a slow rocking, one bass note and one high one to three ticks of its clock.
        (10.84, .8, ["E2", "E3"], .4), (11.9, .8, "C3", .44), (12.9, .5, ["G3", "D4"], .28), (13.4, .8, "B2", .42), (14.4, .5, ["G3", "D4"], .3),
        (14.9, .7, "A2", .42), (15.4, .4, ["G3", "C4"], .3), (15.75, .9, ["G2", "D3"], .42),
        # Only the right one is still awake, and tiptoes back into the farce, up to a hole that belongs to the snore.
        (16.4, .3, "Bb2", .4), (16.65, .2, "D4", .28), (16.9, .3, "A2", .44), (17.15, .2, ["C4", "Eb4"], .36),
        (18.02, .5, "G2", .5),
        # Three drawings hop into a row and pull up the page.
        (18.72, .6, ["G2", "D3"], .42), (19.05, .3, "B3", .4), (19.38, .3, "D4", .42), (19.7, .4, ["G3", "E4"], .46),
        (20.1, .9, "E3", .42), (20.65, .5, ["B3", "D4"], .26), (21.2, .6, "C3", .4), (21.75, .8, "G2", .46),
        # A new worry scurries under the quilt and pops out on a chord that knows no answer.
        *[(22.3 + .1 * n, .1, note, .3 + .035 * n) for n, note in enumerate(["D3", "Eb3", "D3", "F3", "Eb3", "F#3", "F3", "Ab3", "A3"])],
        (23.2, .4, ["D2", "C3", "F#3", "Eb4"], .58),
        # It only wants to be let in.
        (24.0, .7, "C3", .44), (24.4, .4, ["G3", "D4"], .3), (24.8, .7, "B2", .44), (25.2, .4, ["G3", "D4"], .32), (25.55, .5, ["A2", "E3"], .48),
        (25.87, .3, "C4", .3), (26.12, .4, "C3", .4), (26.42, .3, "Eb4", .3), (26.72, .8, ["D2", "D3"], .46), (27.2, .4, ["A3", "E4"], .3),
        (27.66, 1.6, ["G2", "D3", "B3"], .52), (28.5, .9, "D4", .28),
    ], gain=6.0, pan=-.2, lay=-28)
    band.play("bassoon", [
        # Down with the tooth, then the lullaby as nobody would sing it.
        (0.0, .1, "D4", .42), (.09, .1, "Bb3", .44), (.18, .1, "G3", .46), (.27, .1, "Eb3", .5),
        *farce([(1, .3, "D3", .5), (1.5, .3, "D3", .44), (2, .6, "Eb3", .52), (3, .4, "Bb3", .54), (3.5, .4, "A3", .5), (4, .25, "G3", .56), (4.25, .5, "Eb3", .5)]),
        # The bill unrolls.
        (3.95, .08, "Bb3", .56), (4.02, .08, "A3", .52), (4.09, .08, "G3", .52), (4.16, .08, "Eb3", .52), (4.23, .4, "D3", .56),
        (11.9, .95, "E3", .34), (12.9, .4, "D3", .32), (13.4, 1.4, "D3", .36), (14.9, .8, "C3", .36), (15.75, .5, "B2", .3),
        # The right one drops off in the middle of a look.
        (17.92, .1, "Eb3", .46), (18.0, .1, "D3", .42), (18.08, .1, "B2", .38), (18.16, .42, "G2", .4),
        # The bow of the shadow, down and up again.
        (25.85, .27, "D3", .38), (26.12, .3, "A2", .36), (26.42, .24, "C3", .36), (26.72, .9, "D3", .34), (27.66, 1.5, "G2", .34),
    ], gain=-4.5, pan=.16, swell=.3, lay=-15)
    band.play("tuba", [
        (2.5, .25, "D2", .5), (4.72, .2, "A2", .56), (4.92, .2, "Bb2", .52), (5.12, .2, "A2", .52), (5.32, .2, "Bb2", .46), (5.52, .3, "G#2", .44),
        (10.62, .3, "G2", .3),
    ], gain=-3.0, pan=.05, swell=.2)
    band.play("xylophone", [(3.27, .15, "D6", .56), (3.47, .15, "D6", .5), (3.67, .2, "Eb6", .54), (23.45, .12, "C#7", .3), (23.6, .12, "D7", .34)], gain=8.0, pan=-.35)
    band.play("celesta", [
        # Each guest again, on its way into the page.
        (8.7, .22, "D6", .4), (8.97, .3, "D6", .38), (9.25, .7, "E6", .46),
        (9.5, .2, "B5", .46), (9.65, .2, "A5", .44), (9.8, .2, "G5", .44), (9.96, .6, "E5", .5),
        (10.2, .25, "A5", .46), (10.4, .25, "B5", .48), (10.6, 1.4, ["D5", "A5"], .52),
        # The left one falls asleep.
        (15.42, .3, "B6", .34), (15.58, .3, "A6", .32), (15.75, 1.2, ["D6", "G6"], .36),
        # The lullaby, whole.
        (19.05, .28, "D6", .42), (19.38, .4, "D6", .4), (19.7, .5, "E6", .46), (20.1, .9, ["D6", "B6"], .5), (20.65, .5, "A6", .4),
        (21.2, .5, "G6", .44), (21.75, .6, "E6", .4),
        (24.0, .5, "B6", .34), (24.8, .5, "A6", .34), (25.55, .2, "E6", .42), (25.62, .2, "G6", .42), (25.69, .9, "C7", .46),
        (26.72, .4, "A6", .42), (27.05, .4, "B6", .42), (27.38, .3, "A6", .4), (27.66, 1.7, ["B5", "G6"], .52), (28.3, 1.1, "D6", .4), (28.62, .8, ["G5", "A5"], .36),
    ], gain=-1.0, pan=.3)
    band.play("slow strings", [
        # These bows need a fifth of a second to speak, so they start that much ahead; tones two chords share are held through.
        (10.84, .95, ["E3", "B3"], .32), (11.9, 2.75, ["G3", "B3", "D4"], .36), (14.9, .78, ["G3", "C4", "E4"], .38), (15.75, 1.0, ["G3", "B3", "D4"], .32),
        (18.72, 1.2, ["D3", "B3"], .34), (20.1, .95, ["G3", "B3", "D4"], .4), (21.2, .48, ["G3", "A3", "Eb4"], .38), (21.75, .9, ["G3", "B3", "D4"], .34),
        (24.0, 1.42, ["G3", "B3", "D4"], .4), (25.55, .5, ["G3", "C4", "E4"], .44), (26.12, .5, ["G3", "A3", "Eb4"], .42),
        (26.72, .85, ["A3", "C4", "E4"], .4), (27.66, 1.95, ["D3", "B3", "E4"], .42),
    ], gain=-1.0, pan=-.05, swell=.2, lay=-200)
    band.drums([(11.9 + .5 * n, ("high woodblock", "low woodblock")[n % 2], .3 - .08 * (n % 2)) for n in range(13)], gain=-1, lay=0)
    return band.render(SECONDS)


def carve(source: np.ndarray, seconds: float, bands: list[tuple[float, float, float, float]], shape: np.ndarray, side: float = 0.0) -> np.ndarray:
    """`seconds` cut out of a recording, with its loudest moment at 0 dBFS.

    Each of `bands` is `(Hz at the start, Hz at the end, width as a part of it, strength)`, `shape` holds loudness points spread
    evenly over the length, and `side` places the result from left (-1) to right (1).
    """
    need = round(seconds * RATE)
    where, when, grains = stft(source.mean(axis=1)[:need], RATE, nperseg=512, noverlap=384)
    part = np.clip(when / seconds, 0, 1)
    mask = np.zeros(grains.shape)
    for first, last, width, strength in bands:
        center = first * (last / first) ** part
        mask += strength * np.exp(-0.5 * ((where[:, None] - center) / (center * width)) ** 2)
    sound = istft(grains * mask, RATE, nperseg=512, noverlap=384)[1]
    sound = np.pad(sound, (0, max(0, need - len(sound))))[:need] * np.interp(np.linspace(0, 1, need), np.linspace(0, 1, len(shape)), shape)
    angle = np.pi / 4 * (1 + side)
    both = np.stack([np.cos(angle), np.sin(angle)], axis=1) if np.ndim(angle) else np.array([[np.cos(angle), np.sin(angle)]])
    return both * sound[:, None] / np.max(np.abs(sound))


def pencil(seconds: float, strokes: int, seed: int) -> np.ndarray:
    """A pencil that writes: `strokes` short rubs of uneven strength over the tooth of the paper, with the tap of its first touch."""
    rng, need = np.random.default_rng(seed), round(seconds * RATE)
    shape, edges = np.zeros(need), np.cumsum(rng.uniform(.6, 1.4, strokes))
    edges = np.concatenate([[0], edges / edges[-1]]) * need
    for first, last in zip(edges[:-1].astype(int), edges[1:].astype(int), strict=True):
        length = int((last - first) * rng.uniform(.72, .95))
        shape[first : first + length] = rng.uniform(.45, 1) * np.sin(np.linspace(0, np.pi, length)) ** rng.uniform(.5, 1.1)
    tooth = sosfilt(butter(1, [40, 260], "bandpass", fs=RATE, output="sos"), rng.normal(0, 1, need))
    shape *= np.clip(1 + .45 * tooth / tooth.std(), .1, 2.2)
    sound = carve(hit("ambi_sauna")[RATE // 2 + seed * RATE // 3 :], seconds, [(1500, 1700, .3, .7), (2900, 3200, .28, 1), (5200, 5000, .2, .3)], shape, .1)
    place(sound, hit("tabla_ke2", 2.4), 0, -9)
    return sound


def paper(seconds: float, seed: int, folds: int, side: float = 0.0) -> np.ndarray:
    """A sheet that moves: the crackle of a recorded fire, opened in a few uneven gusts."""
    rng = np.random.default_rng(seed)
    points = np.zeros(folds * 6 + 1)
    for fold in range(folds):
        points[fold * 6 + 1 : fold * 6 + 6] = rng.uniform(.4, 1) * np.array([1, .55, .75, .3, .15])
    crackle = read(FIELD / "fire.mp3")[(18 + 3 * seed) * RATE :]
    crackle = crackle * (np.abs(crackle).max(axis=1, keepdims=True) ** .5)
    return carve(crackle, seconds, [(1300, 1700, .4, .8), (3200, 3900, .4, 1.6), (6200, 6000, .2, .6)], points, side)


def creak(seconds: float, low: float, high: float, seed: int, side: float = 0.0) -> np.ndarray:
    """Wood that sticks and slips: one recorded tap, repeated at a rate that climbs from `low` to `high` a second and strays."""
    rng, tap = np.random.default_rng(seed), hit("tabla_re", 1.25, .05)[round(.01 * RATE) :]
    total, now = np.zeros((round((seconds + .1) * RATE), 2)), 0.0
    while now < seconds:
        part = now / seconds
        place(total, tap, now, 20 * np.log10(np.sin(np.pi * (.08 + .88 * part)) ** 1.2 * rng.uniform(.6, 1)))
        now += rng.uniform(.88, 1.12) / (low + (high - low) * np.sin(np.pi * part * .8) ** 2)
    total = sosfilt(butter(2, [260, 2600], "bandpass", fs=RATE, output="sos"), total, axis=0) * [np.sqrt(1 - side), np.sqrt(1 + side)]
    return total / np.max(np.abs(total))


def snore() -> np.ndarray:
    """One soft snore from the left bed: a breath in that flutters on the palate, and a breath out that does not."""
    steam, need = hit("ambi_sauna"), round(.52 * RATE)
    along = np.linspace(0, 1, need)
    flutter = np.exp(-5 * ((np.cumsum(31 - 6 * along) / RATE) % 1))
    into = carve(steam, .52, [(230, 290, .22, 2.2), (560, 680, .2, 1), (1350, 1550, .12, .12)], (.12 + flutter) * np.sin(np.pi * along ** .8) ** .8, -.6)
    out = carve(steam[RATE:], .5, [(600, 420, .3, 1), (1500, 1100, .25, .25)], np.array([0, 1, .6, .3, .1, 0]), -.6)
    total = np.zeros((round(1.2 * RATE), 2))
    place(total, into, 0)
    place(total, out, .62, -13)
    return total


def switch(pitch: float) -> np.ndarray:
    """The lamp's switch: the first catch of an old till, with a small body under it."""
    till = hit("perc_till", pitch)[round(.022 / pitch * RATE) :][: round(.06 * RATE)].copy()
    till *= np.exp(-np.linspace(0, 5, len(till)))[:, None]
    place(till, hit("tabla_ke2", 1.6 * pitch), 0, -3)
    till = sosfilt(butter(2, 7500, fs=RATE, output="sos"), till, axis=0)
    return till / np.max(np.abs(till))


def effects() -> np.ndarray:
    """What the objects do, each on its frame."""
    total = np.zeros((round(SECONDS * RATE), 2))
    mattress = sosfilt(butter(2, 420, fs=RATE, output="sos"), hit("perc_door", .8, .9)[round(.26 * RATE) :], axis=0)
    mattress /= np.max(np.abs(mattress))
    puff = carve(hit("ambi_sauna"), .3, [(900, 500, .4, 1), (2200, 1300, .3, .4)], np.array([0, 1, .5, .25, .1, 0]), .3)
    for sound, at, gain in (
        (mattress, .35, -4), (creak(.3, 45, 85, 3, -.3), .46, -19),
        (paper(.85, 1, 4, .6), .88, -15), (mattress, 2.5, -10),
        (switch(1.0), 6.35, -5),
        (pencil(.9, 12, 1), 7.55, -9), (pencil(.5, 8, 2), 8.75, -8), (pencil(.5, 10, 3), 9.55, -7),
        (creak(.75, 24, 52, 5, -.4), 10.82, -13),
        (snore(), 17.46, -8),
        (paper(.7, 2, 3), 19.75, -14),
        (switch(.86), 21.75, -8),
        (paper(.35, 3, 2, .1), 23.78, -14),
        (puff, 27.64, -19),
    ):
        place(total, sound, at, gain)
    # The alarm clock, whenever it is in the room and nobody plays.
    for start, end in ((6.6, 10.7), (26.8, 29.4)):
        for n, at in enumerate(np.arange(start, end, .25)):
            place(total, sosfilt(butter(2, 900, "highpass", fs=RATE, output="sos"), hit("tabla_ke2", (3.1, 2.6)[n % 2]), axis=0), at, -21 - 2 * (n % 2))
    return total


def pond() -> np.ndarray:
    """Chorus frogs through a window that stands ajar, and is shut in the lab."""
    night = sosfilt(butter(1, [300, 3400], "bandpass", fs=RATE, output="sos"), field("frogs", SECONDS, gain=0, start=8, fade=.02), axis=0)
    level = np.interp(np.arange(len(night)) / RATE, [0, 6.3, 7, 10.7, 11.2, 18.5, 19, 21.7, 22.2, 28, 29.4], [1, 1, 1.4, 1, .5, .5, .8, .8, 1.1, 1.1, 1.3])
    return night / np.sqrt(np.mean(night ** 2)) * 10 ** (-35 / 20) * level[:, None]


def main() -> None:
    """Write both layers beside the film."""
    mix(HERE / "music.wav", music(), pond())
    mix(HERE / "effects.wav", effects())


if __name__ == "__main__":
    main()
