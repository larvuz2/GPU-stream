# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The sound of "One of your nostrils is on a break": a small woody band, and real air.

    /opt/moody-tools/bin/python score.py      # writes music.wav and effects.wav beside this file

**Players.** Upright bass, marimba, brushes, clarinet, and bassoon; all five sound together only at the swap. The
clarinet is the fast side of the nose and the bassoon the lazy one. The tune is a breath of four notes, A B D B: up on the
way in, down on the way out. The clarinet has it first; the bassoon answers with a sigh. At the swap they trade it; behind the brow
they climb by different roads to one chord; in the morning they play it together in thirds. The harmony is D with
a sixth and a ninth, which borrows G minor and B flat whenever a cushion swells.

**Time.** `BEATS` ties the pulse (84 to the minute) to the picture: the sigh, the wall sliced open, the sun, the two sides
of the test, and the morning each fall on a beat, and the last six beats slow down into the final chord.

**Air.** `air` shapes recorded air (steam and surf) into breaths: a moving set of resonances, as the nose has, over
a recording that keeps its own unevenness. The wide sniff is broad and low; the thin one is two narrow, wandering bands,
which is what a half-closed passage does to air.

**Place.** An open window: crickets at dusk, and from 22.4 s the birds of a morning.

Used: MuseScore General (MIT; S. Christian Collins, Frank Wen, and others) for all instruments and brushes. Sonic
Pi's samples (CC0) `ambi_sauna`, `tabla_te1`, and `perc_bell`. US National Park Service (public domain, nps.gov) `crickets`
(Cricket), `dawn-chorus` (Yellowstone Dawn Chorus), and `ocean` (Ocean, Olympic National Park).
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from scipy.signal import istft, stft

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "tools"))
from band import FIELD, RATE, Band, field, hit, mix, place, read  # noqa: E402

SECONDS = 29.4
BEATS = [(0, 0.03), (3, 2.40), (11, 8.09), (15, 10.95), (31, 22.38), (32, 23.10), (33, 23.84), (34, 24.60), (35, 25.38), (36, 26.18), (37, 27.02), (41, 30.4)]
"""Beats and the seconds they fall on; between two of them the pulse is even."""


class Room(Band):
    """The band, with its pulse tied to the picture by `BEATS` instead of running on a fixed tempo."""

    def at(self, beat: float) -> float:
        """The second a beat falls on, with the swing of the off-beat and a slow lean of a few milliseconds."""
        late = self.swing * 0.5 * self.beat if 0.4 < beat % 1 < 0.6 else 0.0
        return float(np.interp(beat, *zip(*BEATS, strict=True))) + late + 0.006 * self.loose * np.sin(beat * 0.39)


def air(source: np.ndarray, seconds: float, bands: list[tuple[float, float, float, float]], shape: list[tuple[float, float]],
        pan: tuple[float, float], wander: float = 0.0, seed: int = 1) -> np.ndarray:
    """A breath of `seconds` cut from a recording of air, with its loudest moment at 0 dBFS.

    Each of `bands` is a resonance `(Hz at the start, Hz at the end, width as a part of it, strength)`. `shape` holds
    `(part of the breath, loudness)` points, `pan` runs from its first to its second value, and `wander` lets the
    resonances stray by that part, as in a whistling nose. What lies under 200 Hz is wind on a microphone and is left out.
    """
    need = round(seconds * RATE)
    mono = source.mean(axis=1)[:need]
    if len(mono) < need:
        raise ValueError(f"the recording holds {len(mono) / RATE:.2f} s, not {seconds}")
    where, when, grains = stft(mono, RATE, nperseg=1024, noverlap=768)
    part = np.clip(when / seconds, 0, 1)
    rng = np.random.default_rng(seed)
    stray = 1 + wander * np.interp(part, np.linspace(0, 1, 9), rng.normal(0, 1, 9))
    mask = np.zeros(grains.shape)
    for first, last, width, strength in bands:
        center = first * (last / first) ** part * stray
        mask += strength * np.exp(-0.5 * ((where[:, None] - center) / (center * width)) ** 2)
    mask *= np.clip(where[:, None] / 220 - .4, 0, 1)
    sound = istft(grains * mask, RATE, nperseg=1024, noverlap=768)[1]
    sound = np.pad(sound, (0, max(0, need - len(sound))))[:need]
    along = np.linspace(0, 1, need)
    sound *= np.interp(along, *zip(*shape, strict=True)) ** 1.6
    side = np.pi / 4 * (1 + np.linspace(*pan, need))
    both = np.stack([np.cos(side), np.sin(side)], axis=1) * sound[:, None]
    return both / np.max(np.abs(both))


def music() -> np.ndarray:
    """The piece, as long as the picture."""
    band = Room(bpm=84, seed=33, swing=0.16, loose=1.0, room=0.3)
    band.play("upright bass", [
        (0, 1.6, "D2", .55), (2, .8, "A1", .4), (3, 1.0, "G1", .5), (4, .7, "A1", .35),
        # Alone with the viewer's own nose: a few notes, and room to sniff.
        (7.1, .8, "F#2", .42), (7.75, .5, "E2", .32), (9.6, .4, "A1", .38), (10, .5, "A1", .45), (10.5, .4, "A#1", .42),
        (11, 1.4, "B1", .6), (12.5, .5, "F#2", .4), (13, 1.3, "G1", .58), (14, .35, "D2", .38),
        (15, .9, "D2", .62), (16, .5, "A1", .45), (16.5, .5, "B1", .42), (17, .45, "A#1", .42), (18, .5, "F2", .38), (18.5, .5, "A1", .36),
        (19, 3.4, "G1", .42), (22.5, .5, "D#2", .4),
        (23, .9, "E2", .6), (24, .5, "B1", .46), (24.5, .5, "G#1", .42), (25, 1.4, "A1", .56), (26.5, .5, "G1", .44),
        (27, 1.8, "F#1", .48), (29, 1.0, "G1", .42), (30, .9, "A1", .4),
        (31, .9, "B1", .58), (32, .6, "F#2", .44), (32.6, .4, "A1", .4), (33, .9, "G1", .56), (35.4, .6, "A1", .5), (36, .5, "E2", .45),
        (36.5, .4, "C#2", .42), (37, 3.4, ["D2"], .6),
    ], gain=-2.5)
    band.play("marimba", [
        (0, 1, ["F#3", "B3"], .36), (1.5, .5, "A3", .3), (2.5, .5, "D4", .3), (3, 1, ["B2", "D3", "F3"], .34),
        (11, .5, "F#3", .42), (11.5, .5, "A3", .32), (12, .5, "D4", .4), (12.5, .5, "A3", .3),
        (13, .5, "G3", .42), (13.5, .5, "A#3", .36), (14, .5, "D4", .44), (14.5, .25, "A#3", .24), (14.75, .25, "D4", .26),
        (15, .5, ["F#3", "B3"], .5), (15.5, .5, "D4", .34), (16, .5, "A3", .4), (16.5, .5, ["E3", "B3"], .42),
        (17, .5, ["F3", "A3"], .38), (17.5, .5, "D4", .32), (18, .5, "A3", .42), (18.5, .5, ["F3", "C4"], .4),
        (19, 1, ["B2", "D3", "A3"], .26),
        (23, .5, ["G3", "D4"], .40), (23.5, .5, "B3", .28), (24.25, .5, "F#3", .28), (24.5, .5, "B3", .24), (25, .7, ["G3", "C#4"], .31), (26, .5, "F#3", .34),
        (26.5, .5, "B3", .3),
        (27, 1, ["A2", "E3"], .3), (28, 1, ["F#3", "C#4"], .32), (29, 1, ["B3", "D4"], .3), (30, .5, "C#4", .28),
        (31, .5, ["F#3", "D4"], .44), (31.5, .5, "A3", .34), (32, .5, "C#4", .38), (32.5, .5, "A3", .34),
        (33, .5, ["G3", "D4"], .44), (33.5, .5, "B3", .36),
        # The drawing shows: only wood, one small stroke for every line.
        *[(34 + n / 4, .25, note, .3 + .07 * (n % 4 == 0) + .02 * (n % 3))
          for n, note in enumerate(["G3", "A#3", "D4", "E3", "A#3", "D4", "G3"])],
        (35.75, .25, "G3", .3), (36, .5, ["G3", "B3"], .38), (36.5, .5, "C#4", .34), (37, 2, ["A2", "F#3", "B3"], .46),
        (38.55, 1, ["F#4", "A4"], .5), (38.85, 1, ["G4", "B4"], .52), (39.2, 2, ["B4", "D5"], .6),
    ], gain=1.0, pan=.28)
    band.play("clarinet", [
        (.5, .5, "A3", .34), (1, .5, "B3", .4), (1.5, .8, "D4", .46), (2.35, .55, "B3", .36),
        (15, .5, "A3", .46), (15.5, .5, "B3", .5), (16, .7, "D4", .56), (16.75, .35, "B3", .42), (17.1, 1.8, "F3", .27),
        (23, .5, "A3", .37), (23.5, .45, "B3", .40), (24, .75, "D4", .46), (24.8, .3, "B3", .32),
        (27.8, .7, "F#3", .32), (28.5, .5, "A3", .38), (29, .9, "B3", .42), (29.9, .6, "C#4", .42), (30.5, .5, "D4", .4),
        (31, .5, "A3", .4), (31.5, .5, "B3", .44), (32, .9, "D4", .5), (33, .8, "B3", .42),
        (35.3, .6, "B3", .36), (36, .9, "C#4", .4), (37, 2.6, "D4", .44),
    ], gain=-3.5, pan=-.22, swell=.45, lay=12)
    band.play("bassoon", [
        (3, .8, "D3", .42), (3.75, .7, "A#2", .3),
        # The cushion rises like dough, and everybody holds their breath before the sun.
        (12, 1.0, "B2", .32), (13, .7, "D3", .4), (13.7, .6, "E3", .44),
        (17, .5, "A2", .36), (17.5, .5, "A#2", .4), (18, .5, "D3", .42), (18.6, .4, "A#2", .36),
        (19.2, 1.0, "A2", .36), (20.2, 1.0, "B2", .4), (21.2, 1.2, "D3", .42),
        (25.1, .8, "A2", .42), (25.9, .5, "B2", .44), (26.4, .6, "D3", .44),
        (27.4, 1.0, "D3", .34), (28.4, .9, "E3", .38), (29.3, .7, "G3", .4), (30, .5, "A3", .4), (30.5, .5, "F#3", .4),
        (31, .5, "F#3", .4), (31.5, .5, "G3", .42), (32, .9, "B3", .46), (33, .8, "G3", .4),
        (35.3, .6, "G3", .36), (36, .9, "A3", .4), (37, 1.4, "F#3", .4), (38.4, .3, "E3", .3), (38.7, 1.2, "F#3", .38),
    ], gain=-3.0, pan=.14, swell=.4, lay=24)
    brushes = [(11, .22), (12, .3), (12.5, .14), (13, .22), (14, .32), (14.5, .16), (14.75, .2),
               (15, .26), (15.5, .16), (16, .38), (16.5, .18), (17, .28), (17.5, .18), (18, .4), (18.5, .2), (18.75, .16),
               (23, .26), (23.5, .15), (24, .36), (24.5, .18), (25, .22), (26, .3), (26.5, .14)]
    band.drums([(beat, "brush", touch) for beat, touch in brushes] + [(b, "pedal hat", .2) for b in (12, 14, 16, 18, 24, 26)], kit="brush", gain=-4)
    return band.render(SECONDS)


def answers() -> np.ndarray:
    """What the marimba and the bass play on an exact frame, written in seconds: taps, a surprise, leaves, stars, and a flower."""
    band = Band(bpm=60, seed=5, loose=0.25, room=0.3)
    band.play("upright bass", [(3.7, .6, "D2", .4), (6.1, .5, "G#1", .38)])
    mint, anise = ["A6", "D7", "B6", "E7", "F#6", "A6", "D7", "E6", "B6"], ["D4", "B3", "A3", "D4", "F#3", "A3", "B3"]
    band.play("marimba", [
        (6.75, .25, ["G#4", "D5"], .5),
        *[(14.1 + .075 * n, .4, anise[(n * 3) % 7], .2 + .2 * np.sin(np.pi * (n + 1) / 14)) for n in range(13)],
        *[(16.9 + .12 * n, .2, note, .20 + .04 * (n % 3)) for n, note in enumerate(mint)],
        *[(18.7 + .19 * n, .5, note, .36 - .03 * (n % 3)) for n, note in enumerate(anise[:6])],
        (20.8, .8, "E6", .3), (21.1, .8, "C#6", .3), (22.0, 1.4, ["D6", "A6"], .46),
    ], pan=.1)
    return band.render(SECONDS)


def effects() -> np.ndarray:
    """The air, the grains, and the jar, on their frames, around what the band answers."""
    steam, surf = hit("ambi_sauna"), read(FIELD / "ocean.mp3")
    nose = [(420, 700, .38, 1.0), (1150, 1750, .22, .8), (2700, 3300, .2, .5)]
    out = [(620, 380, .4, 1.0), (1500, 950, .25, .5)]
    whistle = [(2050, 2350, .02, 1.0), (3150, 3500, .025, .4), (900, 1100, .3, .05)]
    total = np.zeros((round(SECONDS * RATE), 2))
    for sound, at, gain in (
        (air(steam, 1.42, nose, [(0, .45), (.12, .7), (.75, 1), (.93, .7), (1, 0)], (-.6, 0)), 0.0, -9),
        (air(surf[RATE:], .75, out, [(0, 0), (.15, 1), (.45, .6), (1, 0)], (.35, .3)), 2.42, -13),
        (air(steam, 1.04, nose, [(0, 0), (.1, .75), (.6, 1), (.9, .85), (1, 0)], (-.4, -.1), seed=2), 4.4, -6),
        (air(steam[RATE:], 1.1, whistle, [(0, 0), (.12, .6), (.3, .9), (.42, .55), (.7, 1), (.9, .7), (1, 0)], (.4, .15), .035, 3), 6.42, -13),
        (air(surf[2 * RATE:], .95, [(500, 900, .4, 1.0), (1300, 1900, .25, .5)], [(0, 0), (.5, 1), (.65, .8), (1, 0)], (-.7, .7)), 12.05, -12),
        (air(steam, 1.35, nose, [(0, 0), (.2, .5), (.7, .9), (.9, .6), (1, 0)], (-.3, 0), seed=4), 27.55, -14),
        (hit("perc_bell", 1.9, .45), 15.4, -16),
    ):
        place(total, sound, at, gain)
    for n, bump in enumerate((9.87, 9.94, 10.0, 10.08, 10.2, 10.3, 10.42, 10.55, 10.67)):   # each grain as it meets the slit or the one before it
        place(total, hit("tabla_te1", 1.7 + .5 * ((n * 7) % 5) / 5, .09), bump, -14 + 1.5 * (n % 3))
    return total


def main() -> None:
    """Write both layers beside the film."""
    window = np.zeros((round(SECONDS * RATE), 2))
    place(window, field("crickets", 23.4, gain=-34, start=5, fade=.9), 0)
    place(window, field("dawn-chorus", SECONDS - 22.2, gain=-32, start=2, fade=.9), 22.2)
    window[: RATE // 2] += field("crickets", .5, gain=-40, start=8, fade=.02)
    mix(HERE / "music.wav", music(), window)
    mix(HERE / "effects.wav", effects(), (answers(), 0.0, -4.0))


if __name__ == "__main__":
    main()
