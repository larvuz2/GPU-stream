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


def popped(t: float, km_at: float) -> float:
    """How large a find is on the chart: nothing before the ring reaches `km_at`, then a jump past its size and back."""
    L = cues()[0]
    since = next((i / 30 for i in range(int(L[1] * 30), int(t * 30) + 1) if distance(i / 30) >= km_at), None)
    if since is None:
        return 0.0
    u = min(1.0, (t - since) / 0.35)
    return u * (1 + 1.2 * (1 - u))


def chart_shot(t: float) -> np.ndarray:
    """The sea from above: a ring that only grows, and what it finds."""
    s = Sheet((540.0, 960.0, 1.0), SEA)
    km = distance(t)
    # The view draws back with the ring, which stays large on the screen.
    scale = 420 / float(np.interp(km, [40, 500, 1000, 1500, 2700], [500, 700, 1200, 1700, 2700]))
    for i in range(60):
        x, y = (i * 397) % 1100 - 10, (i * 241) % 1900
        x += 22 * math.sin(t * 2.0 + i)
        s.stroke([(x - 18, y), (x, y - 9), (x + 18, y)], SEA_LIGHT, 5)

    r = km * scale
    s.stroke([(BOAT[0] + r * math.cos(a), BOAT[1] + r * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 90)], WHITE, 11)
    if km >= 420:
        x, y, k = 320 + 14 * math.sin(t * 3), 890, 1.8 * max(0.05, popped(t, 420))
        s.oval(x, y, 72 * k, 36 * k, (60, 70, 106), 6, 5)
        s.poly([(x + 60 * k, y), (x + 112 * k, y + (-36 + 16 * math.sin(t * 7)) * k), (x + 104 * k, y + (28 + 16 * math.sin(t * 7)) * k)], (60, 70, 106), 0, 4)
        s.oval(x - 38 * k, y - 6 * k, 7 * k, 7 * k, WHITE, 0)
        for d in (-18, 0, 18):
            s.stroke([(x - 12 * k, y - 42 * k), (x + (d - 12) * k, y - 78 * k)], WHITE, 7 * k)
    if km >= 900:
        x, y, k = 752, 896 + 8 * math.sin(t * 3), 1.6 * max(0.05, popped(t, 900))
        s.poly([(x - 70 * k, y + 30 * k), (x - 24 * k, y - 56 * k), (x + 6 * k, y - 18 * k), (x + 30 * k, y - 40 * k), (x + 74 * k, y + 30 * k)], (232, 244, 250), 8, 5)
    if km >= 1400:
        x, y, k = 430, 1245 + 10 * math.sin(t * 4), 1.7 * max(0.05, popped(t, 1400))
        for d in range(-2, 3):
            s.stroke([(x + d * 17 * k, y + 16 * k), (x + (d * 30 + 9 * math.sin(t * 6 + d)) * k, y + 52 * k), (x + (d * 24 - 9 * math.sin(t * 6 + d)) * k, y + 76 * k)], (206, 100, 132), 12 * k)
        s.oval(x, y - 6 * k, 42 * k, 46 * k, (206, 100, 132), 6, 5)
        for d in (-15, 15):
            s.oval(x + d * k, y, 10 * k, 12 * k, WHITE, 0, 3)
    if km >= 2680:
        found = span(t, cues()[0][3] + 1.0, 0.25)
        for a in (-90, 150, 30):
            x, y = BOAT[0] + 420 * math.cos(math.radians(a)), BOAT[1] + 420 * math.sin(math.radians(a))
            k = 0.4 + 0.6 * found
            s.oval(x, y, 84 * k, 50 * k, (236, 214, 160), 8, 5, 8)
            s.oval(x + 8 * k, y - 6 * k, 48 * k, 26 * k, (112, 148, 92), 0, 4)
    bx, by = BOAT[0], BOAT[1] + 6 * math.sin(t * 3)
    s.poly([(bx - 130, by), (bx + 130, by), (bx + 80, by + 84), (bx - 86, by + 84)], (190, 74, 60), 10, 6)
    s.rect(bx + 6, by - 34, bx + 112, by, CLOTH, 3, 5)
    s.oval(bx + 58, by - 66, 13, 27, (255, 170, 60), 0, 4)
    look = 1 if math.sin(t * 3.6) > 0 else -1
    s.poly([(bx - 92, by - 40), (bx - 32, by - 40), (bx - 20, by), (bx - 104, by)], MUSTARD, 4, 5)
    s.oval(bx - 62, by - 78, 44, 44, SKIN, 4, 5)
    face(s, bx - 62, by - 72, 42, "soft", t, look)
    s.poly([(bx - 108, by - 96), (bx - 62, by - 146), (bx - 16, by - 96)], HAT, 0, 5)
    shown = 2700 if km > 2680 else int(round(km / 100) * 100)
    if shown >= 100:
        y = BOAT[1] + r
        s.rect(540 - 150, y - 46, 540 + 150, y + 46, CLOTH, 6, 5, 20)
        s.text(f"{shown:,} km", 540, y, 58)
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
    top = y - 690 * up
    s.stroke([(720, y), (720, top - 20)], INK, 22)
    s.stroke([(720, y), (720, top - 20)], WOOD, 12)
    belly = 20 * math.sin(t * 3)
    s.poly([(708, top), (470 - belly, top + 30 * up), (300 - belly, top + 190 * up), (708, top + 200 * up)], CLOTH, 10, 6)
    if up > 0.8:
        s.oval(560 - belly * 0.5, top + 108, 66, 66, WHITE, 0, 6)
        s.oval(560 - belly * 0.5, top + 108, 36, 36, (232, 104, 130), 0, 4)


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
    """The ring stands up on its edge like a wheel and is suddenly small: 400 kilometers, straight up."""
    L = cues()[0]
    stand = span(t, L[6] + 0.1, 0.7)
    small = span(t, L[6] + 0.8, 0.8)
    close = span(t, L[6] + 1.7, 0.6)
    # One scale until the ring has shrunk, then the view closes on it.
    r = float(mix(420.0, 400 * PER_KM, small))
    z = float(mix(1.0, 5.0, close))
    base = np.array((540.0, 1320.0))
    s = Sheet((540.0, 960.0, 1.0), NIGHT)
    stars(s, t)
    water(s, 1330, t, SEA_DARK, 6)
    ry = r * z * float(mix(0.3, 1.0, stand))
    ring = [(base[0] + r * z * math.cos(a), base[1] + ry * math.sin(a)) for a in np.linspace(0, 2 * math.pi, 100)]
    s.stroke(ring, WHITE, 11)
    k = float(mix(1.0, 2.2, close))

    def on_boat(*p) -> list:
        return [(540 + a * k, 1320 + b * k) for a, b in p]

    s.poly(on_boat((-70, 0), (70, 0), (44, 48), (-46, 48)), (190, 74, 60), 8, 5)
    s.poly(on_boat((-22, -2), (22, -2), (16, -26), (-16, -26)), MUSTARD, 0, 4)
    s.oval(540, 1320 - 42 * k, 24 * k, 24 * k, SKIN, 0, 4)
    s.poly(on_boat((-26, -52), (0, -84), (26, -52)), HAT, 0, 4)
    top = base[1] - ry
    if close > 0:
        station(s, 540, top, 0.4 + 0.9 * close)
        s.rect(365, top - 190, 715, top - 76, CLOTH, 6, 5, 24)
        s.text("400 km up", 540, top - 133, 64)
    if small < 0.05:
        s.rect(390, base[1] + 60, 690, base[1] + 150, CLOTH, 6, 5, 20)
        s.text("2,700 km", 540, base[1] + 105, 58)
    near = span(t, L[7] + 0.15, 0.3)
    if near > 0:
        # The land, still off the edge of the picture.
        x = 1340 - 600 * near
        s.rect(x - 200, 1430, x + 210, 1540, (236, 214, 160), 8, 5, 16)
        s.text("land: 2,700 km", x - 30, 1485, 40)
        s.poly([(x + 150, 1462), (x + 192, 1485), (x + 150, 1508)], INK, 0)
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


def wave_shot(t: float) -> np.ndarray:
    """She jumps up and waves; the light goes down behind the sea; then the clock and the oven."""
    L = cues()[0]
    s = Sheet((540.0, 1120.0, 1.3), NIGHT)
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
        # The clock and the stove: there is time for another course.
        s.oval(770, 1000, 96, 96, CLOTH, 8, 7)
        for k in range(12):
            a = k * math.pi / 6
            s.stroke([(770 + 72 * math.cos(a), 1000 + 72 * math.sin(a)), (770 + 82 * math.cos(a), 1000 + 82 * math.sin(a))], INK, 6)
        a = -math.pi / 2 + 2 * math.pi * span(t, L[10], 0.9) * 1.6
        s.stroke([(770, 1000), (770 + 68 * math.cos(a), 1000 + 68 * math.sin(a))], HAT, 9)
        s.stroke([(770, 1000), (728, 1022)], INK, 11)
        s.rect(720, 1130, 890, 1310, (70, 74, 92), 8, 6, 16)
        s.rect(744, 1180, 866, 1270, (255, 160, 60), 0, 5, 12)
        water(s, 1500, t, (24, 70, 98), 24, 2.0)
    else:
        deck(s, t, "happy" if t < L[9] + 0.8 else "soft", (-150, -270), (150, -280) if t < L[9] + 1.1 else (130, -90), 1, hop)
    return s.img


def evening(s: Sheet, t: float, y0: float, since: float, hour: str, food: str, high: float) -> None:
    """One panel of the three: her table at `hour`, the light going over at height `high`, her glass raised."""
    s.rect(70, y0, 950, y0 + 330, (44, 56, 98), 12, 7, 18)
    for i in range(12):
        s.oval(100 + (i * 263) % 820, y0 + 20 + (i * 97) % 150, 3, 3, (210, 214, 236), 0)
    u = span(t, since, 1.0)
    x = 130 + 740 * u
    ly = y0 + 150 - high * math.sin(u * math.pi)
    s.oval(x, ly, 26, 26, (120, 112, 90), 0)
    s.oval(x, ly, 13, 13, GOLD, 0)
    s.rect(78, y0 + 262, 942, y0 + 322, SEA_DARK, 0, 0)
    up = span(t, since + 0.25, 0.3)
    if t >= cues()[0][14]:
        up = 1.0
    hx, hy = 330, y0 + 268
    glass = (150 + 6 * math.sin(t * 3), -70 - 110 * up)
    s.poly([(hx - 50, hy - 110), (hx + 50, hy - 110), (hx + 72, hy), (hx - 72, hy)], MUSTARD, 6, 5)
    s.oval(hx, hy - 162, 58, 58, SKIN, 4, 5)
    face(s, hx, hy - 158, 56, "happy" if up > 0.5 else "soft", t, 1)
    s.poly([(hx - 62, hy - 190), (hx - 36, hy - 236), (hx + 36, hy - 236), (hx + 62, hy - 190)], HAT, 4, 5)
    arm(s, (hx + 44, hy - 90), (hx + glass[0], hy + glass[1]), MUSTARD, 28)
    gx, gy = hx + glass[0], hy + glass[1] - 34
    s.poly([(gx - 20, gy - 28), (gx + 20, gy - 28), (gx + 12, gy + 8), (gx - 12, gy + 8)], (200, 60, 96), 3, 4)
    s.poly([(470, y0 + 236), (840, y0 + 236), (856, y0 + 284), (454, y0 + 284)], CLOTH, 6, 5)
    for cx in (560, 750):
        plate(s, cx, y0 + 234, food)
    s.rect(754, y0 + 18, 926, y0 + 82, CLOTH, 4, 4, 14)
    s.text(hour, 840, y0 + 50, 46)


def evenings_shot(t: float) -> np.ndarray:
    """Three courses, one above the other; in the last, up there, a can is lifted too."""
    L = cues()[0]
    second, third = span(t, L[12] - 0.15, 0.35), span(t, L[13] - 0.15, 0.35)
    view = mix(mix((510, 700, 1.22), (510, 860, 1.18), second), (540, 960, 1.0), third)
    s = Sheet(tuple(view), (22, 28, 56))
    for i, (line, hour, food, high) in enumerate(((11, "19:00", "soup", 120), (12, "20:35", "fish", 60), (13, "22:10", "cake", 45))):
        if t >= L[line] - 0.1:
            evening(s, t, 500 + 352 * i, L[line], hour, food, high)
    if t >= L[14] - 0.05:
        u = span(t, L[14], 0.3)
        r = 330 * (0.6 + 0.4 * u)
        inner = Sheet((540.0, 960.0, 1.0), (150, 158, 176))
        crew(inner, 600, 780, t, "happy", span(t, L[14] + 0.3, 0.45))
        yy, xx = np.mgrid[0 : s.img.shape[0], 0 : s.img.shape[1]]
        s.oval(540, 830, r + 24, r + 24, (214, 218, 228), 16, 8)
        inside = (xx - 540) ** 2 + (yy - 830) ** 2 < r**2
        s.img[inside] = inner.img[inside]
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
        (L[8] - 0.1, wheel_shot), (L[9] - 0.1, window_shot), (L[11] - 0.15, wave_shot), (L[15] - 0.1, evenings_shot),
    )
    shot = next((f for until, f in shots if t < until), supper_shot)
    return np.clip(shot(t) * paper.grain(), 0, 255)


@kind(arrive="cut", sound="none", moves=True)
def nemo(ctx: Ctx, el: Element) -> None:
    """V164's picture."""
    ctx.canvas[:] = draw(ctx.f / ctx.fps)


KINDS = {"nemo": nemo}
