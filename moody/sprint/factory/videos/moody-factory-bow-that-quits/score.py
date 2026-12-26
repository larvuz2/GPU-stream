# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The sound of "Does your bow point at your toes?": a walking tune for two guitars, a bass, and brushes.

    /opt/moody-tools/bin/python score.py      # writes music.wav and effects.wav beside this file

**Players.** Upright bass, brushes, and two nylon guitars: one sits left and one right, as the two shoes do. The left
one walks the first half with only the bass and a tap. The right one comes in with the second strand of the cross, turns it over, and stays.

**Tune.** A cross is three notes, D B A. In the weak knot both crosses go the same way, so the tune falls twice (D B A,
C A G). After the flip the second one goes against the first (D B A, A B E), and the tune lies level. The small shoes have the same
crosses far up the neck, in C: theirs falls when they step in, and rises when the big lace has turned it.

**Harmony.** G with a sixth and a ninth. A bass that climbs by half steps lifts the heel, E flat holds the slow
motion, and a borrowed C minor opens the door before the last chord, which rings on the address.

**Time.** `BEATS` ties the pulse to the picture: 104 to the minute while somebody walks, a foot on every beat; slower for the two
cracks of the lace; free in front of the doorstep; quicker while the lace ties itself. Only a brush stirs while both feet are in the air.

**Objects.** `splash` cuts water out of the recording of a stream, with the quick start and the long fall of a real one, and the
drops after it are single pops of a mud pot, played faster. A shoe on wet stone is a muted drum with a little of that water.

**Place.** A street after rain: robins at dusk, and a gutter that still runs. They are alone when the lace lies open.

Used: MuseScore General (MIT; S. Christian Collins, Frank Wen, and others) for all instruments and brushes. Sonic Pi's samples
(CC0) `tabla_te_ne`, `tabla_ke1`, and `tabla_re` (dio_333), `drum_tom_lo_soft` (menegass), `perc_snap` (SoundCollectah), and
`guit_e_slide` (Suva). US National Park Service (public domain, nps.gov) `robins` (American Robin, Yellowstone), `stream`
(Stream, Muir Woods), and `mud-bubbles` (Fountain Paint Pot, Yellowstone).
"""

from __future__ import annotations

import sys
from pathlib import Path

import numpy as np
from scipy.signal import butter, sosfilt

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parents[1] / "tools"))
from band import DRUMS, FIELD, RATE, Band, field, hit, mix, place, read  # noqa: E402

SECONDS = 29.2
BEATS = [(0, .08), (5, 2.96), (7, 4.2), (9, 5.42), (11, 6.57), (14, 8.55), (15, 9.35), (16, 10.18), (19, 11.91), (21, 13.35), (25, 15.65), (26, 16.35),
         (27, 16.95), (29, 17.88), (30, 18.4), (34, 20.62), (35, 21.1), (37, 22.32), (38, 22.98), (39, 23.55), (41, 24.61), (42, 25.2), (43, 25.8), (44, 26.45), (48, 29.4)]
"""Beats and the seconds they fall on; between two of them the pulse is even."""

DRUMS["swirl"] = 40
"""The brush that turns on the skin, in the brush kit only."""

POPS = (11.35, 38.03, 71.92, 78.79, 103.62)
"""The seconds of clean single pops in the recording of the mud pot."""


class Street(Band):
    """The band, with its pulse tied to the picture by `BEATS` instead of running on a fixed tempo."""

    def at(self, beat: float) -> float:
        """The second a beat falls on, with the swing of the off-beat and a slow lean of a few milliseconds."""
        late = self.swing * 0.5 * self.beat if 0.4 < beat % 1 < 0.6 else 0.0
        return float(np.interp(beat, *zip(*BEATS, strict=True))) + late + 0.006 * self.loose * np.sin(beat * 0.39)


def music() -> np.ndarray:
    """The piece, as long as the picture."""
    band = Street(bpm=104, seed=104, swing=0.24, loose=0.95, room=0.28)
    band.play("upright bass", [
        # A walk, one note to a foot, until the bow points at the toes.
        (0, .9, "G2", .62), (1, .9, "F#2", .5), (2, .9, "E2", .56), (3, .9, "D2", .48), (4, .8, "C#2", .48), (5, .6, "D2", .46), (6, .8, "D#2", .42),
        (7, .4, "E2", .3), (7.6, .4, "F2", .3), (8, .4, "F#2", .42), (8.5, .35, "G#2", .5), (9, .9, "A1", .5), (10, .4, "C#2", .42), (10.5, .4, "E2", .48),
        (11, 1.2, ["D2", "A2"], .66), (12.6, .4, "F#2", .36), (13.2, .5, "E2", .34),
        # Slow motion: the bass alone, and a slide from string to string.
        (14, .95, ["D#2", "A#2"], .72), (15, .6, ["C2", "G2"], .68), (15.6, .4, "A#1", .52),
        (16, .9, "A1", .56), (17, .8, "C2", .4), (18, .7, "D2", .55),
        (21, 3.2, "D2", .5), (24.4, .5, "F#2", .36), (25.1, .8, "D2", .46),
        # The cross has turned over: everybody walks again.
        (26, .9, "G2", .62), (27, .45, "E2", .46), (27.5, .45, "D2", .42), (28, .45, "C2", .5), (28.5, .45, "C#2", .5), (29, .8, "D2", .5),
        (30, .9, "G2", .42), (31, .9, "E2", .52), (32, .9, "A2", .58), (33, .5, "D2", .52), (33.5, .4, "F#2", .42),
        (35, .9, "C2", .74), (36, .5, "F2", .52), (36.5, .4, "F#2", .46), (37, .9, "G2", .5),
        (38, 1.4, "C2", .46), (39.5, .45, "G2", .34), (40, .9, "A1", .44), (41, .9, "D2", .5), (42, .5, "G2", .42),
        (43, .9, "C2", .34), (44, 8, "G1", .5),
    ], gain=-5)
    band.play("nylon guitar", [
        # Two crosses that go the same way.
        (0, .5, ["G3", "D4"], .62), (.5, .5, "B3", .46), (1, .9, "A3", .54), (2, .5, ["E3", "C4"], .58), (2.5, .5, "A3", .42), (3, .8, "G3", .5),
        # It points at the toes and quivers.
        (4, .9, ["G3", "A#3", "E4"], .48), (4.5, .25, "A#3", .28), (4.75, .25, "G3", .24),
        # The bow strains to turn, and springs back.
        *[(5.7 + n * .16, .16, note, .24 + .045 * n) for n, note in enumerate(["B3", "B3", "C4", "C4", "C#4", "C#4", "D4", "D#4"])],
        (7, 1.4, ["B2", "G#3", "E4"], .34), (8.5, .4, "D3", .34),
        (9, .9, ["A2", "G3", "C#4"], .42), (10.5, .4, "E3", .34), (11, .9, ["A2", "F#3", "C4"], .68),
        # The seven falls apart.
        *[(12 + n * .19, .3, note, .46 - .04 * n) for n, note in enumerate(["D4", "C4", "A3", "F#3", "D#3", "C3", "A2"])],
        # Two strides, and the tune loses its end.
        (16, .5, ["F#3", "D4"], .56), (16.5, .5, "B3", .42), (17, .8, "A3", .38), (18, .3, "C4", .48), (18.25, .2, "A3", .42), (18.45, .2, "F3", .36), (18.65, .2, "D3", .3),
        (18.85, .4, "A#2", .26),
        # One strand, one cross, and the question.
        (21, 2.2, "D3", .46), (23.25, .5, "D4", .54), (23.75, .5, "B3", .44), (24.25, .7, "A3", .5),
        # The turn, from this side.
        (26, .9, ["G2", "D3", "B3"], .46),
        *[(27 + n * .25, .3, note, .36 + .03 * n) for n, note in enumerate(["D3", "G3", "A3", "B3", "E3", "A3", "C4", "D4"])][::2],
        (29, .4, ["C3", "F#3", "B3"], .5), (29.42, .2, "C#4", .2),
        # Level: the second cross goes against the first.
        (30, .5, ["B3", "D4"], .4), (30.5, .5, "B3", .54), (31, .9, ["G3", "A3"], .5), (32, .5, "G3", .42), (32.5, .5, "C4", .36), (33, .7, ["F#3", "C4"], .46),
        (35, .5, ["E3", "D4", "D5"], .8), (35.5, .4, ["B3", "B4"], .56), (36, .5, ["D#3", "A3", "A4"], .62), (36.5, .4, "A4", .44), (37, .4, ["D4", "B4"], .56),
        (37.42, .8, ["B3", "E4"], .5),
        # The big lace leans over.
        (38, .5, ["E3", "G3"], .38), (38.5, .5, "D4", .32), (39, .5, "B3", .34), (39.5, .4, "G3", .32), (39.9, .4, "A3", .38), (40.3, .4, "C4", .42),
        (40.7, .5, "E4", .5), (41, .8, ["F#3", "C4"], .44), (42, .5, ["G3", "B3"], .44), (42.5, .4, "D4", .24),
        (43, 1, ["D#3", "A3", "D4"], .3), (44, 8, ["G2", "D3", "B3", "E4"], .5), (46.9, 6, "G3", .3),
    ], gain=2, pan=-.42)
    band.play("nylon guitar", [
        # The other strand, and its first words: go right over left.
        (21.12, 2.2, "A3", .42), (24.9, .55, "A3", .5), (25.54, .4, "B3", .56), (26.02, .9, ["G3", "E4"], .58),
        *[(27 + n * .25, .3, note, .36 + .03 * n) for n, note in enumerate(["D3", "G3", "A3", "B3", "E3", "A3", "C4", "D4"])][1::2],
        (29.05, .4, ["A3", "E4"], .46), (29.7, .2, "D#4", .22),
        (30.5, .4, ["D3", "G3"], .34), (31.5, .5, "A3", .46), (32, .5, "B3", .52), (32.5, 1.2, "E4", .62), (33.5, .4, "A3", .34),
        (35, .6, ["G3", "B3", "E4"], .62), (35.75, .3, "G3", .32), (36.5, .4, ["C4", "D#4"], .42), (37, .8, ["B3", "D4"], .4),
        (39.5, .5, "E3", .26), (40, .9, ["G3", "C4"], .32), (41.5, .4, "A3", .3),
        (43.5, .6, ["G3", "C4"], .4), (44.05, 8, ["A3", "D4"], .4),
        (45.95, .4, "A4", .36), (46.2, .4, "B4", .42), (46.48, 6, ["B4", "E5"], .54),
    ], gain=2, pan=.42)
    band.play("nylon guitar", [
        (38, .5, "G6", .42), (38.56, .5, "E6", .36), (39.05, .9, "D6", .34), (41, .5, "D6", .42), (41.5, .5, "E6", .44), (42, 1.1, "A6", .44),
    ], gain=5, pan=.2)
    band.drums([
        (1, "brush", .3), (3, "brush", .34), (3.5, "brush", .14), (5, "brush", .32), (8.5, "brush", .22), (8.75, "brush", .3), (9, "kick", .36), (10, "brush", .26),
        (10.75, "brush", .3), (11, "kick", .55), (11, "brush", .5), (17, "brush", .2), (19, "brush", .22), (19.6, "swirl", .42), (20.4, "swirl", .34),
        (24.6, "swirl", .3), (25.6, "brush", .2), (26, "kick", .26), (26, "brush", .4), (26.5, "brush", .16), (27, "brush", .32),
        (28, "brush", .34), (28.5, "brush", .22), (28.75, "brush", .28), (29, "brush", .38), (30, "kick", .2), (30, "swirl", .4), (30.5, "brush", .16), (31, "brush", .42),
        (31.5, "brush", .18), (32, "swirl", .4), (32, "kick", .26), (32.5, "brush", .14), (33, "brush", .44), (33.5, "brush", .2), (33.75, "brush", .26),
        (34.75, "brush", .22), (35, "kick", .6), (35, "brush", .56), (35.5, "brush", .2), (36, "brush", .42), (36.5, "brush", .22), (37, "swirl", .36),
        (39, "swirl", .28), (40, "brush", .24), (41, "swirl", .3), (41.5, "brush", .13), (42, "brush", .3), (43, "swirl", .34), (44, "swirl", .26),
    ], kit="brush", gain=0)
    return band.render(SECONDS)


def splash(seconds: float, start: float, low: float, high: float, fall: float) -> np.ndarray:
    """Water thrown up by a shoe: `seconds` of the stream from `start` between two pitches, at its loudest after 12 ms."""
    water = read(FIELD / "stream.mp3")[round(start * RATE):][: round(seconds * RATE)]
    water = sosfilt(butter(2, [low, high], "bandpass", fs=RATE, output="sos"), water, axis=0)
    t = np.arange(len(water)) / RATE
    water *= (np.minimum(1, t / .012) * (np.exp(-t / fall) + .16 * np.exp(-t / fall / 4)) * np.minimum(1, (seconds - t) / .08))[:, None]
    return water / np.max(np.abs(water))


def drops(total: np.ndarray, times: tuple[float, ...], gain: float) -> None:
    """Single drops that fall back into the wet, each one a pop of the mud pot at a pitch of its own."""
    mud = read(FIELD / "mud-bubbles.mp3")
    for n, at in enumerate(times):
        pop = mud[round(POPS[n % len(POPS)] * RATE):][: RATE // 3]
        places = np.arange(0, len(pop) - 1, 3.2 + .9 * ((n * 2) % 5) / 2)
        pop = np.stack([np.interp(places, np.arange(len(pop)), pop[:, c]) for c in (0, 1)], axis=1) * np.linspace(1, 0, len(places))[:, None] ** 2
        side = np.array([1.0, .6]) if n % 2 else np.array([.6, 1.0])
        place(total, pop / np.max(np.abs(pop)) * side, at, gain - 1.5 * (n % 3))


def effects() -> np.ndarray:
    """The shoes, the water, and the lace, on their frames."""
    total = np.zeros((round(SECONDS * RATE), 2))
    left, right = np.array([1.0, .62]), np.array([.62, 1.0])
    shoe, sole = hit("tabla_te_ne", .72), hit("drum_tom_lo_soft", .8, .34)
    for n, (at, side, gain) in enumerate(((.08, left, -13), (.66, right, -16), (1.23, left, -14), (1.81, right, -17), (2.39, left, -13), (2.96, right, -18),
                                          (10.18, left, -13), (10.76, right, -16), (11.33, left, -13), (11.91, right, -15))):
        place(total, shoe * side, at, gain)
        place(total, splash(.34, .5 + .31 * n, 500, 5200, .05) * side, at, gain - 5)
    for at, gain, start, fall in ((5.42, -16, 3.2, .1), (6.57, -9, 2.4, .2), (21.1, -11, 1.7, .26)):
        place(total, sole, at, gain)
        place(total, shoe, at, gain - 2)
        place(total, splash(1.3, start, 380, 6200, fall), at, gain - 1)
    drops(total, (5.78, 5.93, 6.9, 7.03, 7.2), -20)
    drops(total, (21.5, 21.62, 21.71, 21.88, 22.07), -17)
    for at, gain, pitch in ((8.55, -14, .8), (9.35, -12, .7)):   # the ends crack, slowed as the picture is
        place(total, hit("perc_snap", pitch), at, gain)
    place(total, hit("guit_e_slide", 1.5, .42) * left, 17.62, -24)   # the cord pulled tight
    place(total, hit("tabla_re", 1.5), 18.1, -20)
    for at, side in ((22.98, left), (23.3, right)):   # two small feet
        place(total, hit("tabla_te_ne", 1.35) * side, at, -14)
    place(total, hit("tabla_ke1", 1.2), 24.45, -15)
    return total


def main() -> None:
    """Write both layers beside the film."""
    street = np.zeros((round(SECONDS * RATE), 2))
    robins = field("robins", SECONDS, gain=-33, start=6, fade=.5)
    place(street, sosfilt(butter(4, [1500, 6500], "bandpass", fs=RATE, output="sos"), robins, axis=0), 0)
    gutter = field("stream", SECONDS, gain=-41, start=.5, fade=.05)
    place(street, sosfilt(butter(2, [300, 3500], "bandpass", fs=RATE, output="sos"), gutter, axis=0), 0)
    mix(HERE / "music.wav", music(), street)
    mix(HERE / "effects.wav", effects())


if __name__ == "__main__":
    main()
