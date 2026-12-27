# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V164's one kind, `nemo`: a table for two on the loneliest water, and the neighbor who passes over it.

The film is a run of shots chosen by the spoken line: the sea close up, a chart whose ring grows until it meets land,
the same ring stood on edge and grown small, a window in the space station, and three evenings stacked. Cues come from
`motion/V164/cues.json`, which `art.py` writes from the voice. The chart is to one scale (420 px for 2,700 km), and the
ring of 400 km is drawn at that scale before the view closes on it, so the two distances are honest to each other.
"""

import importlib.util
import json
import math
from functools import lru_cache
from pathlib import Path

import numpy as np
from motionkit.elements import Ctx, Element, kind

_spec = importlib.util.spec_from_file_location("cutpaper", Path(__file__).with_name("letter.py"))
paper = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(paper)
Sheet, face, span, mix = paper.Sheet, paper.face, paper.span, paper.mix
INK, WHITE, SKIN = paper.INK, paper.WHITE, paper.SKIN

SEA, SEA_DARK, SEA_LIGHT = (52, 132, 146), (32, 92, 118), (112, 184, 186)
DAY, NIGHT = (240, 190, 140), (30, 40, 76)
MUSTARD, HAT, SILVER = (222, 162, 52), (214, 64, 50), (206, 204, 212)
SHIRT, CURLS, GOLD = (68, 110, 178), (44, 32, 40), (255, 222, 120)
WOOD, CLOTH, CHECK = (150, 94, 64), (246, 240, 228), (210, 70, 62)
BOAT = (540.0, 1060.0)
PER_KM = 420 / 2700


@lru_cache(maxsize=1)
def cues() -> tuple[list[float], list[dict]]:
    """The start of each spoken line, and every word."""
    d = json.loads((Path(__file__).parents[1] / "V164" / "cues.json").read_text())
    return d["lines"], d["words"]


def arm(s: Sheet, a, b, color, width: float = 40.0) -> None:
    """A sleeve from shoulder `a` to the hand at `b`, sagging a little, with a round hand and its thumb."""
    m = mix(a, b, 0.5) + (0, 28)
    s.stroke([a, m, b], INK, width + 10)
    s.stroke([a, m, b], color, width)
    s.oval(b[0], b[1], width * 0.62, width * 0.58, SKIN, 0, 4)
    s.stroke([(b[0], b[1] - width * 0.25), (b[0] + width * 0.3, b[1] - width * 0.75)], SKIN, width * 0.28)


def cook(s: Sheet, x, y, t: float, mood: str, left, right, d: int = 1) -> None:
    """Her, from the hips at `y`: mustard sweater, silver bun, round glasses, red knit hat; hands are offsets."""
    s.poly([(x - 72, y - 190), (x + 72, y - 190), (x + 104, y + 20), (x - 104, y + 20)], MUSTARD, 10, 5)
    hy = y - 268 + math.sin(t * 2.6) * 3
    s.oval(x - 78 * d, hy + 16, 40, 38, SILVER, 4, 4)
    s.oval(x, hy, 88, 88, SKIN, 6, 5)
    face(s, x, hy + 6, 84, mood, t, d)
    for side in (-1, 1):
        cx, cy = x + side * 30 + d * 13, hy - 1
        s.stroke([(cx + 25 * math.cos(a), cy + 25 * math.sin(a)) for a in np.linspace(0, 6.3, 24)], INK, 5)
    s.poly([(x - 92, hy - 40), (x - 66, hy - 96), (x, hy - 116), (x + 66, hy - 96), (x + 92, hy - 40)], HAT, 6, 5)
    s.rect(x - 98, hy - 50, x + 98, hy - 26, (170, 44, 40), 3, 4, 10)
    s.oval(x, hy - 122, 22, 22, WHITE, 3, 4)
    for side, hand in ((-1, left), (1, right)):
        if hand is not None:
            arm(s, (x + side * 66, y - 165), (x + hand[0], y + hand[1]), MUSTARD)


def ladle(s: Sheet, x, y, angle: float) -> None:
    """A ladle held at (x, y), its bowl `angle` degrees from upright."""
    a = math.radians(angle - 90)
    tip = (x + 130 * math.cos(a), y + 130 * math.sin(a))
    s.stroke([(x, y), tip], INK, 20)
    s.stroke([(x, y), tip], (190, 196, 206), 11)
    s.oval(tip[0], tip[1], 34, 28, (190, 196, 206), 4, 5)


def plate(s: Sheet, x, y, food: str = "") -> None:
    """A plate seen a little from above, with `food` on it."""
    s.oval(x, y, 62, 20, WHITE, 4, 4)
    s.oval(x, y, 38, 11, (220, 226, 236), 0)
    if food == "soup":
        s.oval(x, y - 2, 36, 10, (226, 110, 54), 0, 3)
    elif food == "fish":
        s.oval(x - 6, y - 8, 36, 13, (150, 168, 190), 0, 4)
        s.poly([(x + 24, y - 8), (x + 48, y - 22), (x + 48, y + 5)], (150, 168, 190), 0, 4)
        s.oval(x - 24, y - 11, 4, 4, INK, 0)
    elif food == "cake":
        s.poly([(x - 30, y), (x - 30, y - 34), (x + 34, y - 18), (x + 34, y)], (240, 190, 150), 0, 4)
        s.poly([(x - 30, y - 34), (x + 34, y - 18), (x + 34, y - 28), (x - 30, y - 46)], (232, 104, 130), 0, 3)


def table(s: Sheet, x, y, t: float, food: str = "") -> None:
    """The set table, its top at `y`: a checked cloth, a candle, and two plates."""
    s.rect(x - 16, y + 20, x + 16, y + 150, WOOD, 6, 5)
    s.poly([(x - 190, y), (x + 190, y), (x + 210, y + 66), (x - 210, y + 66)], CLOTH, 8, 5)
    for k in range(-5, 6, 2):
        s.stroke([(x + k * 34, y + 8), (x + k * 37, y + 58)], CHECK, 18)
    plate(s, x - 112, y - 4, food)
    plate(s, x + 112, y - 4, food)
    s.rect(x - 10, y - 74, x + 10, y - 2, (250, 232, 190), 3, 4, 4)
    f = math.sin(t * 17) * 3
    s.oval(x + f, y - 92, 11, 20, (255, 170, 60), 0, 3)
    s.oval(x + f * 0.5, y - 86, 5, 10, GOLD, 0)


def hull(s: Sheet, x, y) -> None:
    """The little boat, its deck at `y`."""
    s.poly([(x - 330, y), (x + 330, y), (x + 230, y + 130), (x - 240, y + 130)], (190, 74, 60), 14, 6)
    s.rect(x - 340, y - 8, x + 340, y + 22, WOOD, 4, 5, 12)
    for k in (-150, 0, 150):
        s.oval(x + k, y + 70, 22, 22, (240, 236, 226), 0, 5)


def water(s: Sheet, y, t: float, color, amp: float = 30.0, shift: float = 0.0) -> None:
    """A band of sea whose crests run sideways, from `y` down."""
    xs = np.arange(-600, 1721, 30)
    top = [(x, y + amp * math.sin(x / 110 + t * 2.2 + shift)) for x in xs]
    s.poly([*top, (1720, 2900), (-600, 2900)], color, 10, 5)


def great_wave(s: Sheet, x, y, height: float) -> None:
    """A wave taller than a house, curling over to the right."""
    k = height / 800
    shape = [(-560, 0), (-420, -430), (-250, -690), (-30, -800), (190, -760), (300, -640), (250, -560), (130, -620),
             (30, -560), (10, -420), (90, -230), (300, 0)]
    s.poly([(x + a * k, y + b * k) for a, b in shape], SEA_DARK, 18, 7)
    for i, (a, b) in enumerate(((-60, -790), (60, -795), (170, -760), (255, -695), (290, -620), (-160, -755))):
        s.oval(x + a * k, y + b * k, (44 - 3 * i) * k, (34 - 2 * i) * k, WHITE, 0, 4)
    s.stroke([(x - 390 * k, y - 160 * k), (x - 250 * k, y - 480 * k), (x - 60 * k, y - 670 * k)], SEA_LIGHT, 22 * k)


def stars(s: Sheet, t: float) -> None:
    """Still stars."""
    for i in range(46):
        x, y = (i * 383) % 1180 - 40, (i * 227) % 1100 - 40
        s.oval(x, y, 3 + i % 3, 3 + i % 3, (210, 214, 236), 0)


def station(s: Sheet, x, y, k: float = 1.0, glow: bool = True) -> None:
    """The station as everybody knows it: a body and two pairs of solar panels."""
    if glow:
        s.oval(x, y, 46 * k, 46 * k, (110, 104, 90), 0)
        s.oval(x, y, 28 * k, 28 * k, (190, 172, 110), 0)
    s.stroke([(x - 86 * k, y), (x + 86 * k, y)], WHITE, 9 * k)
    for side in (-1, 1):
        for up in (-1, 1):
            cx = x + side * 66 * k
            s.rect(cx - 17 * k, y + up * 8 * k - (44 * k if up < 0 else 0), cx + 17 * k, y + up * 8 * k + (44 * k if up > 0 else 0), GOLD, 0, 4)
    s.rect(x - 24 * k, y - 15 * k, x + 24 * k, y + 15 * k, WHITE, 0, 4, 10 * k)


def sea_shot(t: float) -> np.ndarray:
    """The wave behind a very small table."""
    s = Sheet((575.0, 1130.0, 1.3), DAY)
    s.oval(810, 700, 120, 120, (250, 222, 160), 0)
    rise = span(t, 0.0, 0.9)
    great_wave(s, 370 + 70 * rise, 1500, 640 + 330 * rise)
    water(s, 1400, t, SEA)
    bob = math.sin(t * 4) * 16
    x, y = 610, 1370 + bob
    cook(s, x, y - 40, t, "shock", (-150, -80 - bob), (92, -96), -1)
    table(s, x + 40, y - 105, t)
    # The soup, hugged above the table so it cannot slide.
    pot(s, x - 140, y - 150)
    hull(s, x, y)
    water(s, 1540, t, SEA_DARK, 26, 2.0)
    return s.img


def pot(s: Sheet, x, y) -> None:
    """Her soup pot with its steam."""
    for k in (-22, 22):
        s.stroke([(x + k, y - 58), (x + k + 14, y - 92), (x + k, y - 122)], WHITE, 8)
    s.rect(x - 62, y - 48, x + 62, y + 30, (100, 150, 168), 6, 5, 22)
    s.rect(x - 72, y - 56, x + 72, y - 36, (130, 180, 196), 0, 5, 8)


def distance(t: float) -> float:
    """How far the chart's ring reaches at `t`, in kilometers."""
    L = cues()[0]
    keys = ((L[1], 40), (L[1] + 0.65, 500), (L[2], 500), (L[2] + 0.7, 1000), (L[2] + 1.1, 1000), (L[2] + 1.6, 1500), (L[3], 1500), (L[3] + 1.0, 2700))
    return float(np.interp(t, [k for k, _ in keys], [v for _, v in keys]))


@lru_cache(maxsize=16)
def reached(km_at: float) -> float:
    """The first moment the ring is `km_at` kilometers out."""
    L = cues()[0]
    return next(i / 30 for i in range(int(L[1] * 30), int(L[4] * 30) + 30) if distance(i / 30) >= km_at)


def passing(t: float, km_at: float) -> tuple[float, float]:
    """A find on the chart: its size, which pops and then dwindles to nothing, and how far it has been left behind."""
    since = t - reached(km_at)
    if since < 0:
        return 0.0, 0.0
    u = min(1.0, since / 0.25)
    left = span(since, 0.55, 0.8)
    return u * (1 + 1.2 * (1 - u)) * (1 - left), left


def crumb(t: float) -> float:
    """How large the boat still is while the view draws back from it."""
    L = cues()[0]
    return float(mix(1.7, 0.27, span(t, L[1] - 0.1, 0.9)))


def top_boat(s: Sheet, x, y, k: float, t: float) -> None:
    """Her boat on the chart, `k` times its drawn size: hull, table, candle, and her red hat."""

    def at(*p) -> list:
        return [(x + a * k, y + b * k) for a, b in p]

    s.poly(at((-130, 0), (130, 0), (80, 84), (-86, 84)), (190, 74, 60), 10 * k, 6 * k)
    s.poly(at((6, -34), (112, -34), (112, 0), (6, 0)), CLOTH, 3 * k, 5 * k)
    s.oval(x + 58 * k, y - 66 * k, 13 * k, 27 * k, (255, 170, 60), 0, 4 * k)
    look = 1 if math.sin(t * 3.6) > 0 else -1
    s.poly(at((-92, -40), (-32, -40), (-20, 0), (-104, 0)), MUSTARD, 4 * k, 5 * k)
    s.oval(x - 62 * k, y - 78 * k, 44 * k, 44 * k, SKIN, 4 * k, 5 * k)
    if k > 0.6:
        face(s, x - 62 * k, y - 72 * k, 42 * k, "soft", t, look)
    s.poly(at((-108, -96), (-62, -146), (-16, -96)), HAT, 0, 5 * k)


def island(s: Sheet, x, y, k: float) -> None:
    """An island with nothing on it but sand and green."""
    s.oval(x, y, 84 * k, 50 * k, (236, 214, 160), 8, 5, 8)
    s.oval(x + 8 * k, y - 6 * k, 48 * k, 26 * k, (112, 148, 92), 0, 4)


def chart_shot(t: float) -> np.ndarray:
    """The sea from above: the boat falls away to a crumb, and a ring runs out to one scale until it meets land."""
    s = Sheet((540.0, 960.0, 1.0), SEA)
    km, k = distance(t), crumb(t)
    far = 0.35 + 0.65 * (k / 1.7)
    for i in range(130):
        x, y = (i * 397) % 1300 - 110, (i * 241) % 2100 - 90
        x, y = 540 + (x - 540) * (0.8 + 0.5 * far), 1060 + (y - 1060) * (0.8 + 0.5 * far)
        x += 22 * math.sin(t * 2.0 + i) * far
        s.stroke([(x - 30 * far, y), (x, y - 15 * far), (x + 30 * far, y)], SEA_LIGHT, 8 * far)
    r = km * PER_KM
    s.stroke([(BOAT[0] + r * math.cos(a), BOAT[1] + r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 90)], WHITE, 9)

    size, left = passing(t, 430)
    if size > 0.05:
        x, y, q = 405 - 190 * left, 1000 - 70 * left, 0.75 * size
        s.oval(x, y, 72 * q, 36 * q, (60, 70, 106), 6, 5)
        s.poly([(x + 60 * q, y), (x + 112 * q, y + (-36 + 16 * math.sin(t * 7)) * q), (x + 104 * q, y + (28 + 16 * math.sin(t * 7)) * q)], (60, 70, 106), 0, 4)
        s.oval(x - 38 * q, y - 6 * q, 7 * q, 7 * q, WHITE, 0)
        for d in (-18, 0, 18):
            s.stroke([(x - 12 * q, y - 42 * q), (x + (d - 12) * q, y - 78 * q)], WHITE, 7 * q)
    size, left = passing(t, 930)
    if size > 0.05:
        x, y, q = 700 + 180 * left, 950 - 90 * left, 0.8 * size
        s.poly([(x - 70 * q, y + 30 * q), (x - 24 * q, y - 56 * q), (x + 6 * q, y - 18 * q), (x + 30 * q, y - 40 * q), (x + 74 * q, y + 30 * q)], (232, 244, 250), 8, 5)
    size, left = passing(t, 1450)
    if size > 0.05:
        x, y, q = 470 - 90 * left, 1250 + 200 * left, 0.8 * size
        for d in range(-2, 3):
            s.stroke([(x + d * 17 * q, y + 16 * q), (x + (d * 30 + 9 * math.sin(t * 6 + d)) * q, y + 52 * q), (x + (d * 24 - 9 * math.sin(t * 6 + d)) * q, y + 76 * q)], (206, 100, 132), 12 * q)
        s.oval(x, y - 6 * q, 42 * q, 46 * q, (206, 100, 132), 6, 5)
        for d in (-15, 15):
            s.oval(x + d * q, y, 10 * q, 12 * q, WHITE, 0, 3)
    if km >= 2250:
        meet = reached(2690)
        found = span(t, meet, 0.25)
        for n, a in enumerate((-90, 150, 30)):
            ca, sa = math.cos(math.radians(a)), math.sin(math.radians(a))
            x, y = BOAT[0] + 420 * ca, BOAT[1] + 420 * sa
            island(s, x, y, 0.55 + 0.55 * found - 0.1 * span(t, meet + 0.25, 0.2))
            ripple = (t - meet - 0.12 * n) % 0.9
            if t >= meet + 0.12 * n:
                q = 60 + 110 * ripple
                s.stroke([(x + q * math.cos(b), y + 0.62 * q * math.sin(b)) for b in np.linspace(0, 2 * math.pi, 40)], WHITE, 7 * (1 - ripple))
    bx, by = BOAT[0], BOAT[1] + 6 * math.sin(t * 3) * k
    top_boat(s, bx, by, k, t)
    shown = 2700 if km > 2680 else int(round(km / 100) * 100)
    if shown >= 100:
        y = max(BOAT[1] + r + 6, BOAT[1] + 175 * min(1.0, k + 0.45))
        s.rect(540 - 140, y - 44, 540 + 140, y + 44, CLOTH, 6, 5, 20)
        s.text(f"{shown:,} km", 540, y, 56)
    return s.img


def plates_shot(t: float) -> np.ndarray:
    """Close on the table: she looks at the plate nobody sits at."""
    L = cues()[0]
    u = span(t, L[4], 1.3)
    s = Sheet(tuple(mix((540, 1050, 1.35), (575, 1035, 1.6), u)), DAY)
    water(s, 1180, t, SEA, 22)
    reach = span(t, L[4] + 0.2, 0.6)
    cook(s, 390, 1150, t, "flat" if t < L[4] + 0.8 else "soft", (-105, -50), None, 1)
    table(s, 540, 1150, t)
    arm(s, (456, 985), tuple(mix((500, 1085), (600, 1128), reach)), MUSTARD)
    s.rect(792, 1090, 826, 1290, WOOD, 6, 5, 14)
    s.rect(734, 1208, 830, 1238, WOOD, 6, 5, 8)
    hull(s, 540, 1300)
    water(s, 1460, t, SEA_DARK, 24, 2.0)
    return s.img


def sail(s: Sheet, y: float, up: float, t: float) -> None:
    """A mast behind her and, over her head, a sail that fills as it rises, with a plate painted on it."""
    top = y - 590 * up
    s.stroke([(720, y), (720, top - 20)], INK, 22)
    s.stroke([(720, y), (720, top - 20)], WOOD, 12)
    belly = 20 * math.sin(t * 3)
    s.poly([(708, top), (470 - belly, top + 30 * up), (300 - belly, top + 190 * up), (708, top + 200 * up)], CLOTH, 10, 6)
    if up > 0.8:
        x = 580 - belly * 0.5
        s.oval(x, top + 112, 66, 66, WHITE, 0, 6)
        s.oval(x, top + 112, 40, 40, (200, 210, 226), 0, 4)
        s.stroke([(x - 96, top + 60), (x - 96, top + 172)], INK, 12)
        for k in (-18, 0, 18):
            s.stroke([(x - 96 + k, top + 54), (x - 96 + k, top + 92)], INK, 8)
        s.stroke([(x - 114, top + 92), (x - 78, top + 92)], INK, 8)


def deck(
    s: Sheet, t: float, mood: str, left, right, d: int = 1, hop: float = 0.0, food: str = "", tool: bool = True, up: float = 0.0
) -> None:
    """The boat at night with her, the table, and, once `up` is over zero, a sail."""
    bob = math.sin(t * 2) * 8
    y = 1340 + bob
    if up > 0:
        sail(s, y, up, t)
    cook(s, 380, y - 70 - hop, t, mood, left, right, d)
    if tool:
        ladle(s, 380 + right[0], y - 70 - hop + right[1], 24 * math.sin(t * 8) if hop else 20)
    table(s, 540, y - 150, t, food)
    hull(s, 540, y)
    water(s, 1500, t, (24, 70, 98), 24, 2.0)


def pass_shot(t: float) -> np.ndarray:
    """A light goes over, too steady for a star."""
    L = cues()[0]
    s = Sheet((540.0, 1100.0, 1.25), NIGHT)
    stars(s, t)
    u = span(t, L[5], L[6] - L[5])
    x, y = 190 + 560 * u, 900 - 150 * math.sin(u * math.pi * 0.75)
    for k in range(1, 8):
        s.oval(x - 30 * k, y + 8 * k, 14 - 1.5 * k, 14 - 1.5 * k, (170, 156, 110), 0)
    s.oval(x, y, 40, 40, (120, 112, 90), 0)
    s.oval(x, y, 20, 20, GOLD, 0)
    water(s, 1360, t, SEA_DARK, 18)
    deck(s, t, "shock", (-130, -60), (150, -90), 1 if x > 380 else -1)
    return s.img


def wheel_shot(t: float) -> np.ndarray:
    """The chart tips over to be seen from the side: the ring stays, and the station is one short step straight up.

    The step, a seventh of the ring's radius, then swings down onto the sea and walks out to the island, so that the
    two distances are measured against each other in one picture.
    """
    L = cues()[0]
    tip = span(t, L[6], 0.8)
    s = Sheet((540.0, float(mix(960, 1118, tip)), float(mix(1.0, 1.25, tip))), tuple(int(v) for v in mix(SEA, SEA_DARK, tip)))
    base = mix(BOAT, (540.0, 1270.0), tip)
    radius, flat = 420.0, float(mix(1.0, 0.13, tip))
    step = radius * 400 / 2700
    # The night comes down from the top once and stops at the ring's far edge: only the station stands in the sky.
    night = float(mix(0, base[1] - radius * flat, span(t, L[6] + 0.25, 0.55)))
    if night > 0:
        s.rect(-20, -20, 1100, night, NIGHT, 0, 0)
        for i in range(46):
            x, y = (i * 383) % 1180 - 40, (i * 227) % 1100 + 120
            if y < night - 12:
                s.oval(x, y, 3 + i % 3, 3 + i % 3, (210, 214, 236), 0)
    bx, by = float(base[0]), float(base[1])
    ring = [(bx + radius * math.cos(a), by + radius * flat * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 100)]
    s.stroke(ring, WHITE, 9)
    for a, k in ((-90, 1.0 - tip), (150, 1.0 - 0.3 * tip), (30, 1.0 - 0.3 * tip)):
        if k > 0.05:
            island(s, bx + radius * math.cos(math.radians(a)), by + radius * flat * math.sin(math.radians(a)), k)
    top_boat(s, bx, by, 0.27, t)
    rise = span(t, L[6] + 0.8, 0.45)
    if rise > 0:
        x, y0 = bx, by - 46
        y1 = y0 - step * rise
        s.stroke([(x, y0), (x, y1)], GOLD, 16)
        for y in (y0, y1):
            s.stroke([(x - 22, y), (x + 22, y)], GOLD, 9)
        bob = 3 * math.sin(t * 5)
        station(s, x, y1 - 40 + bob, 0.74 * min(1.0, rise * 2))
        if rise > 0.9:
            s.rect(x - 190, y1 - 196, x + 190, y1 - 100, CLOTH, 6, 5, 24)
            s.text("400 km up", x, y1 - 148, 56)
    lay = span(t, L[7] - 0.1, 0.45)
    if lay > 0:
        sea = by + 30
        a = -math.pi / 2 * (1 - lay)
        x0 = bx + 30
        s.stroke([(x0, sea), (x0 + step * math.cos(a), sea + step * math.sin(a))], GOLD, 16)
        for k in range(1, 6):
            u = span(t, L[7] + 0.35 + 0.19 * (k - 1), 0.19)
            if u <= 0:
                break
            gap = step + 1.0
            a0 = x0 + gap * k
            a1 = min(a0 + step, bx + radius - 22)
            lift = 44 * math.sin(u * math.pi)
            xa = a0 - gap * (1 - u)
            s.stroke([(xa, sea - lift), (min(xa + step, a1), sea - lift)], GOLD, 16)
            s.stroke([(a0 - 1, sea - 16), (a0 - 1, sea + 16)], INK, 6)
    label = span(t, L[7] + 0.9, 0.25)
    if label > 0:
        y = by + radius * flat + 40 + 80 * label
        s.rect(bx - 230, y - 48, bx + 230, y + 48, (236, 214, 160), 8, 5, 20)
        s.text("land: 2,700 km", bx, y, 52)
    return s.img


def crew(s: Sheet, x, y, t: float, mood: str, lift: float) -> None:
    """Him at his window: black curls, headset, blue shirt, a can of supper and a fork; `lift` raises the can."""
    s.poly([(x - 150, y + 90), (x + 150, y + 90), (x + 230, y + 420), (x - 230, y + 420)], SHIRT, 12, 6)
    s.oval(x, y - 26, 132, 124, CURLS, 6, 6)
    for k in range(9):
        a = math.radians(180 + k * 22.5)
        s.oval(x + 122 * math.cos(a), y - 30 + 112 * math.sin(a), 36, 36, CURLS, 0, 0)
    s.oval(x, y + 6, 104, 106, (178, 118, 86), 4, 5)
    face(s, x, y + 8, 102, mood, t, -1)
    for side in (-1, 1):
        s.oval(x + side * 112, y + 6, 24, 38, (60, 66, 84), 4, 5)
    s.stroke([(x + 114, y + 30), (x + 90, y + 80), (x + 48, y + 80)], (60, 66, 84), 9)
    can = np.array((x - 170, y + 210 - 250 * lift))
    arm(s, (x - 140, y + 140), can + (8, 50), SHIRT, 58)
    s.rect(can[0] - 46, can[1] - 54, can[0] + 46, can[1] + 58, (184, 192, 204), 6, 5, 10)
    s.rect(can[0] - 46, can[1] - 20, can[0] + 46, can[1] + 26, (214, 92, 62), 0, 4)
    s.oval(can[0], can[1] - 54, 46, 12, (120, 126, 140), 0, 4)
    if lift < 0.3:
        bite = 0.5 + 0.5 * math.sin(t * 5)
        fork = np.array(mix((x - 130, y + 150), (x - 44, y + 70), bite))
        arm(s, (x + 140, y + 140), fork + (60, 60), SHIRT, 58)
        s.stroke([fork + (60, 60), fork], (200, 206, 218), 13)
        for k in (-14, 0, 14):
            s.stroke([fork, fork + (k - 28, -26)], (200, 206, 218), 7)


def window_shot(t: float) -> np.ndarray:
    """Up there somebody eats out of a can and looks down at one yellow point in the dark."""
    L = cues()[0]
    u = span(t, L[8], 1.3)
    s = Sheet(tuple(mix((540, 990, 1.06), (540, 980, 1.14), u)), (150, 158, 176))
    for x in (60, 1020):
        s.stroke([(x, -100), (x, 2100)], (118, 126, 146), 26)
    # The window he looks down through.
    s.oval(330, 760, 270, 270, (214, 218, 228), 14, 8)
    s.oval(330, 760, 220, 220, (14, 20, 46), 0, 7)
    s.stroke([(330 + 214 * math.cos(a), 760 + 214 * math.sin(a)) for a in np.linspace(math.radians(215), math.radians(325), 30)], (80, 140, 190), 14)
    glow = 1 + 0.25 * math.sin(t * 7)
    s.oval(300, 800, 34 * glow, 34 * glow, (90, 80, 56), 0)
    s.oval(300, 800, 11, 11, GOLD, 0)
    crew(s, 700, 1080, t, "soft" if t < L[8] + 0.8 else "shock", 0.0)
    return s.img


def clock_and_stove(s: Sheet, t: float, up: float) -> None:
    """The stove with its clock, growing up from the deck: there is time for another course."""
    L = cues()[0]
    k = up * (1 + 0.8 * (1 - up))
    if k < 0.02:
        return
    x, floor = 815.0, 1340.0 + math.sin(t * 2) * 8
    s.rect(x - 68 * k, floor - 140 * k, x + 68 * k, floor, (70, 74, 92), 8, 6, 14 * k)
    s.rect(x - 46 * k, floor - 100 * k, x + 46 * k, floor - 28 * k, (255, 160, 60), 0, 5, 10 * k)
    cy = floor - 214 * k
    s.oval(x, cy, 74 * k, 74 * k, CLOTH, 8, 7)
    for i in range(12):
        a = i * math.pi / 6
        s.stroke([(x + 54 * k * math.cos(a), cy + 54 * k * math.sin(a)), (x + 63 * k * math.cos(a), cy + 63 * k * math.sin(a))], INK, 6 * k)
    run = 1.5 * span(t, L[10] + 0.2, 0.9)
    for turns, start, length, color, width in ((run, -0.25, 54, HAT, 8), (run / 12, 0.42, 36, INK, 12)):
        a = 2 * math.pi * (start + turns)
        s.stroke([(x, cy), (x + length * k * math.cos(a), cy + length * k * math.sin(a))], color, width * k)


def wave_shot(t: float) -> np.ndarray:
    """She jumps up and waves; the light goes down behind the sea; then the clock and the oven."""
    L = cues()[0]
    u = span(t, L[10] - 0.3, 0.6)
    s = Sheet((float(mix(540, 560, u)), 1120.0, float(mix(1.3, 1.16, u))), NIGHT)
    stars(s, t)
    u = span(t, L[9], 1.3)
    x, y = 660 + 320 * u, 760 + 640 * u**2
    s.oval(x, y, 30, 30, (120, 112, 90), 0)
    s.oval(x, y, 15, 15, GOLD, 0)
    water(s, 1360, t, SEA_DARK, 18)
    plan = t >= L[10] - 0.15
    hop = 0.0 if plan or t > L[9] + 1.2 else 70 * abs(math.sin((t - L[9]) * 7))
    if plan:
        deck(s, t, "happy", (-20, -40), (150, -130), 1, tool=False)
        clock_and_stove(s, t, span(t, L[10] - 0.15, 0.4))
    else:
        deck(s, t, "happy" if t < L[9] + 0.8 else "soft", (-150, -270), (150, -280) if t < L[9] + 1.1 else (130, -90), 1, hop)
    return s.img


def evening(t: float, box, since: float, hour: str, food: str, high: float, raised: float) -> np.ndarray:
    """One evening cut to the box `(x0, y0, x1, y1)`: her table at `hour`, the light going over, her glass going up."""
    x0, y0, x1, y1 = box
    w, h = x1 - x0, y1 - y0
    z = min(w / 500, h / 600)
    wx, wy = 505.0, 935.0
    s = Sheet((wx - ((x0 + x1) / 2 - 540) / z, wy - ((y0 + y1) / 2 - 960) / z, z), (44, 56, 98))
    for i in range(70):
        s.oval(-300 + (i * 263) % 1600, 420 + (i * 97) % 560, 3, 3, (210, 214, 236), 0)
    u = span(t, since, 1.6)
    top = wy - 300
    lx, ly = wx - 210 + 420 * u, top + 110 - high * math.sin(u * math.pi)
    station(s, lx, ly, 0.42)
    water(s, 1130, t, SEA_DARK, 14)
    glass = (178 + 4 * math.sin(t * 3), -86 - 130 * raised)
    cook(s, 390, 1090, t, "happy" if raised > 0.5 else "soft", (-80, -70), glass, 1)
    table(s, 520, 1070, t, food)
    gx, gy = 390 + glass[0], 1090 + glass[1] - 40
    s.stroke([(gx, gy + 6), (gx, gy + 34)], WHITE, 7)
    s.poly([(gx - 26, gy - 38), (gx + 26, gy - 38), (gx + 15, gy + 8), (gx - 15, gy + 8)], (200, 60, 96), 3, 4)
    hull(s, 520, 1225)
    water(s, 1330, t, (24, 70, 98), 18, 2.0)
    cx, cy = s.cx + ((x0 + x1) / 2 - 540) / z, s.cy + (y0 - 960) / z
    s.rect(cx - 74 / z, cy + 16 / z, cx + 74 / z, cy + 80 / z, CLOTH, 4, 4, 14 / z)
    s.text(hour, cx, cy + 48 / z, 44 / z)
    return s.img


def paste(s: Sheet, img: np.ndarray, box) -> None:
    """Lay the part of `img` inside `box` onto `s`, with a cut-paper rim round it."""
    x0, y0, x1, y1 = (int(round(v)) for v in box)
    s.rect(x0 - 10, y0 - 10, x1 + 10, y1 + 10, CLOTH, 12, 6, 22)
    a, b, c, d = max(0, x0), max(0, y0), min(1080, x1), min(1920, y1)
    if c > a and d > b:
        s.img[b:d, a:c] = img[b:d, a:c]


def evenings_shot(t: float) -> np.ndarray:
    """Three courses; then the third evening and his window stand side by side, and glass and can rise together."""
    L = cues()[0]
    fish, cake, can = span(t, L[12] - 0.2, 0.35), span(t, L[13] - 0.2, 0.35), span(t, L[14] - 0.15, 0.4)
    lift = span(t, L[14] + 0.2, 0.4)
    s = Sheet((540.0, 960.0, 1.0), (22, 28, 56))
    for i in range(60):
        s.oval((i * 383) % 1100, (i * 227) % 1900, 3 + i % 3, 3 + i % 3, (150, 156, 190), 0)
    full, low = (80, 520, 940, 1530), (80, 910, 940, 1530)
    soup_box = mix(full, (80, 520, 500, 880), fish)
    paste(s, evening(t, soup_box, L[11], "19:00", "soup", 150, span(t, L[11] + 0.3, 0.3)), soup_box)
    if fish > 0:
        fish_box = mix(mix((1100, 910, 1960, 1530), low, fish), (520, 520, 940, 880), cake)
        paste(s, evening(t, fish_box, L[12], "20:35", "fish", 60, span(t, L[12] + 0.2, 0.3)), fish_box)
    if cake > 0:
        cake_box = mix(mix((1100, 910, 1960, 1530), low, cake), (80, 910, 500, 1530), can)
        raised = span(t, L[13] + 0.2, 0.3) * (1 - span(t, L[14] - 0.1, 0.25)) + lift
        paste(s, evening(t, cake_box, L[13], "22:10", "cake", 45, raised), cake_box)
    if can > 0:
        box = mix((1100, 910, 1520, 1530), (520, 910, 940, 1530), can)
        x0, x1 = float(box[0]), float(box[2])
        z = 0.82
        # His own picture: the round window's rim frames him, and the can is on the side nearer to her glass.
        inner = Sheet((700.0 - ((x0 + x1) / 2 - 540) / z, 1140.0 - (1220 - 960) / z, z), (150, 158, 176))
        for x in (460, 940):
            inner.stroke([(x, 300), (x, 2100)], (118, 126, 146), 26)
        inner.oval(590, 915, 115, 115, (214, 218, 228), 10, 7)
        inner.oval(590, 915, 90, 90, (14, 20, 46), 0, 6)
        inner.oval(575, 920, 24, 24, (90, 80, 56), 0)
        inner.oval(575, 920, 10, 10, GOLD, 0)
        crew(inner, 720, 1130, t, "happy", lift)
        paste(s, inner.img, box)
    return s.img


def supper_shot(t: float) -> np.ndarray:
    """Over the invitation: she serves the second plate, and the light comes round again."""
    L = cues()[0]
    s = Sheet(tuple(mix((540, 1070, 1.12), (540, 1085, 1.2), span(t, L[15], 5.0))), NIGHT)
    stars(s, t)
    u = span(t, L[16], 3.6)
    x, y = 130 + 820 * u, 900 - 150 * math.sin(u * math.pi)
    station(s, x, y, 0.7)
    water(s, 1360, t, SEA_DARK, 18)
    pour = span(t, L[15] + 0.2, 0.7) - span(t, L[16] + 0.4, 0.5)
    cheer = t > L[16] + 0.9
    hand = tuple(mix((120, -70), (240, -190), pour))
    up = span(t, L[17] - 0.1, 0.8)
    wave = (150 + 30 * math.sin(t * 7), -250) if t > L[18] else hand
    deck(s, t, "happy" if cheer else "soft", (-150, -200) if cheer else (-30, -40), wave, 1, food="cake", tool=not cheer, up=up)
    return s.img


def draw(t: float) -> np.ndarray:
    """The whole picture at `t` seconds: the shot the spoken line asks for."""
    L = cues()[0]
    shots = (
        (L[1] - 0.1, sea_shot), (L[4] - 0.1, chart_shot), (L[5] - 0.1, plates_shot), (L[6] - 0.1, pass_shot),
        (L[8] - 0.04, wheel_shot), (L[9] - 0.1, window_shot), (L[11] - 0.15, wave_shot), (L[15] + 0.2, evenings_shot),
    )
    shot = next((f for until, f in shots if t < until), supper_shot)
    return np.clip(shot(t) * paper.grain(), 0, 255)


@kind(arrive="cut", sound="none", moves=True)
def nemo(ctx: Ctx, el: Element) -> None:
    """V164's picture."""
    ctx.canvas[:] = draw(ctx.f / ctx.fps)


KINDS = {"nemo": nemo}
