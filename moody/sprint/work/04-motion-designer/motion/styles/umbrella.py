# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V136's one kind, `park`: a torn map, a shut umbrella planted in the grass, two pebbles, and a goat.

Cut paper lit from the upper left, drawn with `letter.py`'s `Sheet` and `face`, loaded from beside this file. One
function, `angle`, gives the sun's side of the sky at every second, and every shadow in every shot is built from it, so
the shadows all creep from left (west) to right (east) as the story goes on; the two pebbles lie on the umbrella's
shadow tip at two of those seconds, a hand's width apart, as far as a meter's shadow goes in a quarter of an hour.
Every pebble is set, measured, and joined by the girl herself, kneeling behind them. `draw` picks the shot from the time in seconds, cut to the voice.
"""

import importlib.util
import math
from pathlib import Path

import numpy as np
from motionkit.elements import Ctx, Element, kind

_spec = importlib.util.spec_from_file_location("cutpaper", Path(__file__).with_name("letter.py"))
paper = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(paper)
Sheet, face, span, mix = paper.Sheet, paper.face, paper.span, paper.mix
INK, WHITE, SKIN, WOOD, W, H = paper.INK, paper.WHITE, paper.SKIN, paper.WOOD, paper.W, paper.H

SKY = (184, 222, 232)
HILL = (146, 180, 118)
GRASS = (172, 196, 104)
TUFT = (128, 158, 80)
PLUM = (122, 62, 128)
PLUM2 = (150, 84, 150)
MUSTARD = (240, 178, 42)
BRICK = (192, 78, 56)
COBALT = (58, 98, 176)
CREAM = (248, 236, 198)
CHERRY = (224, 46, 76)
STRAW = (226, 190, 108)
KHAKI = (168, 146, 96)
TAN = (210, 148, 108)
PEBBLE = (252, 250, 244)

# Seconds, cut to the voice.
TEAR, ICE, WHICH, TAKE, STAB, MARK, WHAT, FIGHT, GOAT, LATER, MOVED, AGAIN, FIRST, SECOND, NOON, OFF, FOLLOW, LOST, CHAT, TRIP, TROT, OPEN = (
    0.55, 1.46, 2.88, 4.17, 4.72, 5.49, 7.04, 8.12, 8.99, 10.18, 11.62, 13.48, 14.52, 15.92, 17.17, 19.25, 20.15,
    21.01, 22.39, 23.46, 24.71, 25.76)

# Where the umbrella stands in the wide shots, and how long its shadow is.
FOOT, LONG, FLAT, SMALL = (540.0, 1350.0), 630.0, 0.66, 0.6


def angle(t: float) -> float:
    """The shadow's lean from straight away from us at `t` seconds, in degrees; negative is west."""
    return float(np.interp(t, (0, MARK + 0.9, FIGHT, MOVED + 0.6, AGAIN + 0.5, 30), (-7.1, -6.1, -5.1, 5.9, 6.2, 7.6)))


def tip(t: float, foot=FOOT, long: float = LONG) -> np.ndarray:
    """Where the shadow of a thing standing at `foot` ends."""
    a = math.radians(angle(t))
    return np.array((foot[0] + long * math.sin(a), foot[1] - long * math.cos(a) * FLAT))


P1 = tip(MARK + 0.95)
P2 = tip(AGAIN + 0.55)


def shade(s, foot, long: float, wide: float, t: float, head: float = 0.0) -> None:
    """The shadow something `long` tall throws at `t`, with a round end of radius `head`."""
    end = tip(t, foot, long)
    s.poly([(foot[0] - wide, foot[1]), (foot[0] + wide, foot[1]), (end[0] + wide * 0.45, end[1]), (end[0] - wide * 0.45, end[1])], (112, 142, 78), 0)
    s.oval(end[0], end[1], head or wide * 0.45, (head or wide * 0.45) * 0.55, (112, 142, 78), 0)


def scene(view, t: float, horizon: float = 760) -> Sheet:
    """Sky, clouds, two ranks of hills with trees, and grass with tufts."""
    s = Sheet(view, SKY)
    for x, y, k in ((160, 380, 1.0), (880, 560, 0.7), (560, 200, 0.55)):
        cx = x + (t * 14 * k) % 400 - 100
        for dx, dy, r in ((-70, 10, 48), (0, -18, 70), (74, 8, 54)):
            s.oval(cx + dx * k, y + dy * k, r * 1.3 * k, r * k, (246, 250, 246), 6)
    s.poly([(-400, horizon + 40), (-400, horizon - 70), (60, horizon - 170), (380, horizon - 60), (700, horizon - 200), (1100, horizon - 80), (1500, horizon - 130), (1500, horizon + 40)], HILL, 12)
    for x, y, k in ((110, horizon - 70, 1.0), (176, horizon - 46, 0.7), (930, horizon - 62, 1.1), (1010, horizon - 40, 0.75), (650, horizon - 80, 0.6)):
        sway = math.sin(t * 2 + x) * 4
        s.stroke([(x, y + 30 * k), (x, y - 20 * k)], (112, 78, 54), 14 * k)
        s.oval(x + sway, y - 48 * k, 40 * k, 52 * k, (86, 128, 82), 6)
    s.poly([(-400, horizon), (200, horizon - 30), (620, horizon + 6), (1080, horizon - 34), (1500, horizon), (1500, 2400), (-400, 2400)], GRASS, 12)
    for i in range(90):
        x, y = ((i * 0.6180339 + 0.13 * math.sin(i * 7.1)) % 1) * 1300 - 110, horizon + 60 + ((i * 0.7548776 + 0.09 * math.sin(i * 3.3)) % 1) * (1980 - horizon)
        lean = math.sin(t * 2.6 + i) * 4 + 3
        k = 0.6 + (y - horizon) / 1200
        s.stroke([(x - 12 * k, y), (x - 8 * k + lean, y - 20 * k), (x, y), (x + 6 * k + lean, y - 24 * k), (x + 12 * k, y)], TUFT, 5 * k)
        if i % 9 == 4:
            s.oval(x + 34, y - 10, 9 * k, 9 * k, (WHITE, MUSTARD, (238, 170, 190))[i % 3], 3)
    return s


def limb(s, a, b, c, color, wide: float) -> None:
    """A jointed arm or leg with an inked edge."""
    s.stroke([a, b, c], INK, wide + 9)
    s.stroke([a, b, c], color, wide)


def hand(s, at, k: float, toward, skin=SKIN) -> None:
    """A mitten hand with a thumb."""
    s.oval(at[0], at[1], 25 * k, 23 * k, skin, 0, 3)
    s.oval(at[0] + toward * 17 * k, at[1] - 17 * k, 9 * k, 14 * k, skin, 0, 2.5, toward * 34)


def body(s, x, y, k: float, who: str, mood: str, t: float, hands, look: int = 0, lean: float = 0.0, walk: float = 0.0, hat: bool = True, shadow: bool = True, kneel: bool = False) -> None:
    """A member of the family on `y`, standing or kneeling: `who` is `dad`, `mom`, or `girl`; `hands` are offsets from
    where the feet, or the knees, meet the ground."""
    tall = {"dad": 1.08, "mom": 1.0, "girl": 0.74}[who]
    skin = {"dad": SKIN, "mom": TAN, "girl": TAN}[who]
    if shadow:
        shade(s, (x, y), 400 * k * tall, 34 * k, t, 48 * k)
    hip = (62 if kneel else 150) * k * tall

    def p(px, py):
        return np.array((x + px * k + lean * k * min(1.0, max(0.0, -py / 400)), y + py * k))

    legs = {"dad": (KHAKI, 42), "mom": (TAN, 30), "girl": (MUSTARD, 34)}[who]
    for side in (-1, 1) if kneel else ():
        knee = (x + side * 62 * k, y - 4 * k)
        heel = (x + side * 104 * k, y - 34 * k)
        s.oval(heel[0], heel[1], 27 * k, 19 * k, (64, 74, 96), 3, 3, side * 30)
        limb(s, (x + side * 24 * k, y - hip), knee, heel, legs[0], legs[1] * k)
    for side in () if kneel else (-1, 1):
        lift = max(0.0, math.sin(walk * 9 + (0 if side < 0 else math.pi))) * 34 if walk else 0
        foot = np.array((x + side * 36 * k + (look * lift * 0.8), y - 12 * k - lift * k))
        limb(s, (x + side * 26 * k, y - hip), mix((x + side * 26 * k, y - hip), foot, 0.55) + (side * 8 * k + look * lift * k, 0), foot, legs[0], legs[1] * k)
        s.oval(foot[0] + (look or side) * 14 * k, foot[1] + 4 * k, 38 * k, 17 * k, {"dad": (110, 70, 48), "mom": CHERRY, "girl": (64, 74, 96)}[who], 3, 3)
    shoulder = -hip / k - 140 * tall
    if who == "dad":
        s.poly([p(-64, shoulder), p(64, shoulder), p(58, -hip / k + 8), p(-58, -hip / k + 8)], BRICK, 9, 3)
        s.stroke([p(0, shoulder + 16), p(0, -hip / k - 6)], (232, 196, 160), 6 * k)
        s.poly([p(-30, shoulder), p(0, shoulder + 44), p(30, shoulder)], CREAM, 0, 2.5)
    elif who == "mom":
        s.poly([p(-48, shoulder), p(48, shoulder), p(96, -96), p(34, -82), p(-92, -90)], COBALT, 9, 3)
        for px, py in ((-30, -230), (26, -200), (-8, -148), (48, -124), (-54, -122)):
            s.oval(*p(px, py), 7 * k, 7 * k, CREAM, 0)
    else:
        s.poly([p(-46, shoulder), p(46, shoulder), p(52, -hip / k + 10), p(-52, -hip / k + 10)], (236, 108, 84), 9, 3)
        s.poly([p(-34, shoulder + 58), p(34, shoulder + 58), p(56, -hip / k + 16), p(-56, -hip / k + 16)], MUSTARD, 0, 3)
        for side in (-1, 1):
            s.stroke([p(side * 30, shoulder + 62), p(side * 28, shoulder + 2)], MUSTARD, 14 * k)
            s.oval(*p(side * 28, shoulder + 64), 8 * k, 8 * k, CREAM, 0, 2)
    r = {"dad": 70, "mom": 70, "girl": 66}[who] * k
    s.stroke([p(0, shoulder + 6), p(0, shoulder - 22)], skin, 34 * k)
    head = p(0, shoulder - 80) + (look * 8 * k + lean * k * 0.12, math.sin(t * 2.6 + x * 0.01) * 4 * k)
    hx, hy = head
    hair = {"dad": (92, 58, 40), "mom": (56, 36, 44), "girl": (58, 34, 30)}[who]
    if who == "mom":
        s.oval(hx, hy + 8 * k, r * 1.22, r * 1.22, hair, 8, 3)
        for j in range(4):
            s.oval(hx - (look or 1) * (r * 0.95 + j * 5 * k), hy + (48 + j * 34) * k, (22 - 3 * j) * k, 22 * k, hair, 3, 2.5)
    if who == "girl":
        for side in (-1, 1):
            s.oval(hx + side * r * 0.95, hy - r * 0.62 + math.sin(t * 5 + side) * 4 * k, r * 0.52, r * 0.52, hair, 6, 3)
            s.oval(hx + side * r * 0.7, hy - r * 0.45, 12 * k, 12 * k, CHERRY, 0, 2)
    for side in (-1, 1):
        s.oval(hx + side * r * 0.97, hy + 6 * k, 13 * k, 18 * k, skin, 0, 2.5)
    s.oval(hx, hy, r, r * 1.02, skin, 5, 3)
    s.poly([(hx - r, hy - r * 0.12), (hx - r * 0.82, hy - r * 0.78), (hx, hy - r * 1.08), (hx + r * 0.82, hy - r * 0.78), (hx + r, hy - r * 0.12),
            (hx + r * 0.5, hy - r * 0.62), (hx + r * 0.08, hy - r * 0.5), (hx - r * 0.4, hy - r * 0.7)], hair, 0)
    face(s, hx, hy + 4 * k, r, mood, t, look)
    s.oval(hx - r * 0.55 + look * 6 * k, hy + r * 0.34, 13 * k, 8 * k, (236, 140, 124), 0)
    s.oval(hx + r * 0.55 + look * 6 * k, hy + r * 0.34, 13 * k, 8 * k, (236, 140, 124), 0)
    if who == "dad":
        for side in (-1, 1):
            s.oval(hx + look * 12 * k + side * 21 * k, hy + r * 0.3, 26 * k, 10 * k, hair, 0, 2, side * 18)
    if hat and who != "girl":
        sun_hat(s, hx, hy - r * 0.86, k, who)
    for side, off in zip((-1, 1), hands):
        a = p(side * (54 if who == "dad" else 42), shoulder + 20)
        c = np.array((x + off[0] * k, y + off[1] * k))
        d = c - a
        n = np.array((-d[1], d[0])) / max(1.0, float(np.linalg.norm(d)))
        if n[0] * side < 0:
            n = -n
        b = mix(a, c, 0.5) + n * max(12.0 * k, (230 * k * tall - float(np.linalg.norm(d))) * 0.42)
        limb(s, a, b, mix(a, c, 0.95), skin, 24 * k)
        s.stroke([a, mix(a, b, 0.7)], {"dad": BRICK, "mom": COBALT, "girl": (236, 108, 84)}[who], 40 * k)
        hand(s, c, k, -side, skin)


def sun_hat(s, x, y, k: float, who: str, turn: float = 0.0) -> None:
    """Dad's straw hat or Mom's wide cherry one."""
    brim, crown = (STRAW, STRAW) if who == "dad" else (CREAM, CREAM)
    s.oval(x, y + 6 * k, (96 if who == "dad" else 112) * k, 22 * k, brim, 6, 3, turn)
    a = math.radians(turn)
    cx, cy = x + 26 * k * math.sin(a), y - 26 * k * math.cos(a)
    s.oval(cx, cy, 58 * k, 38 * k, crown, 3, 3, turn)
    s.stroke([(cx - 52 * k, cy + 16 * k), (cx + 52 * k, cy + 16 * k)], BRICK if who == "dad" else CHERRY, 14 * k)


def umbrella(s, x, y, k: float, lean: float = 0.0) -> None:
    """A shut umbrella, tip at `y`: folds, a strap, and a hooked wooden handle."""
    def p(px, py):
        a = math.radians(lean)
        return (x + (px * math.cos(a) - py * math.sin(a)) * k, y + (px * math.sin(a) + py * math.cos(a)) * k)

    s.stroke([p(0, 0), p(0, -50)], INK, 14 * k)
    s.poly([p(0, -34), p(30, -130), p(52, -270), p(46, -350), p(14, -378), p(-14, -378), p(-46, -350), p(-52, -270), p(-30, -130)], PLUM, 10, 4)
    for dx in (-28, 4, 32):
        s.stroke([p(0, -40), p(dx * 1.1, -240), p(dx * 0.8, -368)], PLUM2, 13 * k)
    for dx in (-44, -16, 16, 44):
        s.oval(*p(dx, -352 - (8 if abs(dx) < 20 else 0)), 17 * k, 13 * k, PLUM, 0, 2.5)
    s.stroke([p(-48, -232), p(48, -232)], MUSTARD, 18 * k)
    s.oval(*p(14, -232), 11 * k, 11 * k, CREAM, 0, 2.5)
    hook = [p(0, -372), p(0, -470)] + [p(40 - 40 * math.cos(a), -470 - 40 * math.sin(a)) for a in np.linspace(0, math.pi, 14)] + [p(80, -438)]
    s.stroke(hook, INK, 33 * k)
    s.stroke(hook, (198, 132, 72), 23 * k)


def pebble(s, at, k: float = 1.0, t: float = 9.0, since: float = 0.0) -> None:
    """A white pebble, dropped at `since`."""
    u = span(t, since, 0.22)
    y = at[1] - (1 - u) * 140
    s.oval(at[0], at[1] + 12 * k, 40 * k, 13 * k, (84, 108, 58), 0)
    s.oval(at[0], y, 36 * k, 27 * k, PEBBLE, 5, 4)
    s.oval(at[0] - 10 * k, y - 9 * k, 13 * k, 7 * k, (214, 222, 226), 0)


def goat(s, x, y, k: float, t: float, d: int = 1, chew: bool = True, food: str = "", walk: float = 0.0) -> None:
    """A white goat with horns, a beard, and whatever it has stolen; `y` is the ground."""
    shade(s, (x, y), 150 * k, 60 * k, t, 70 * k)

    def p(px, py):
        return (x + px * k * d, y + py * k)

    for i, dx in enumerate((-84, -48, 44, 80)):
        lift = max(0.0, math.sin(walk * 11 + i * 1.7)) * 24 if walk else 0
        limb(s, p(dx, -100), p(dx + (8 if dx < 0 else -4), -52 - lift / 2), p(dx, -8 - lift), (232, 228, 216), 20 * k)
        s.oval(*p(dx + 4, -7 - lift), 15 * k, 11 * k, INK, 0)
    s.stroke([p(-108, -150), p(-134, -188 + math.sin(t * 9) * 8)], (240, 236, 224), 24 * k)
    s.oval(*p(-10, -130), 118 * k, 66 * k, (244, 240, 228), 9, 4)
    s.oval(*p(-50, -148), 42 * k, 30 * k, (176, 132, 96), 0)
    limb(s, p(70, -140), p(96, -176), p(112, -208), (244, 240, 228), 46 * k)
    bite = math.sin(t * 13) * 5 if chew else 0
    s.poly([p(94, -246), p(150, -244), p(190, -196 + bite), p(176, -176 + bite), p(132, -182), p(96, -200)], (244, 240, 228), 5, 4)
    s.poly([p(128, -182), p(150, -180), p(128, -136)], (210, 204, 190), 0, 3)
    for dx in (0, 24):
        s.stroke([p(104 + dx, -244), p(92 + dx, -286), p(68 + dx, -300)], (156, 132, 100), 15 * k)
    s.oval(*p(88, -222), 34 * k, 14 * k, (214, 180, 160), 0, 3, -28 * d)
    s.oval(*p(132, -224), 13 * k, 13 * k, (240, 196, 62), 0, 3)
    s.stroke([p(124, -224), p(140, -224)], INK, 6 * k)
    s.oval(*p(178, -198 + bite), 5 * k, 4 * k, INK, 0)
    if food == "bread":
        s.poly([p(150, -194), p(232, -206), p(226, -148), p(160, -150)], (214, 160, 88), 4, 4)
        s.stroke([p(156, -172), p(228, -178)], (110, 160, 70), 12 * k)
    elif food == "pop":
        pop(s, *p(212, -186), 0.8 * k, 24 * d)


def pop(s, x, y, k: float, turn: float = 0.0, left: float = 1.0) -> None:
    """An ice pop on its stick; `left` of it is still there."""
    a = math.radians(turn)

    def p(px, py):
        return (x + (px * math.cos(a) - py * math.sin(a)) * k, y + (px * math.sin(a) + py * math.cos(a)) * k)

    s.stroke([p(0, 0), p(0, 74)], (226, 190, 130), 18 * k)
    if left > 0:
        h = 120 * left
        s.poly([p(-36, 8), p(-36, -h + 30), p(-22, -h + 6), p(0, -h), p(22, -h + 6), p(36, -h + 30), p(36, 8)], CHERRY, 5, 3.5)
        s.stroke([p(-16, -6), p(-16, -h + 34)], (250, 150, 166), 11 * k)


def half_map(s, x, y, k: float, side: int, turn: float = 0.0) -> None:
    """One half of the torn map; `side` -1 is the left half. `x`, `y` is the middle of the tear."""
    a = math.radians(turn)

    def p(px, py):
        px *= side
        return (x + (px * math.cos(a) - py * math.sin(a)) * k, y + (px * math.sin(a) + py * math.cos(a)) * k)

    tear = [(0, -170), (26, -122), (-14, -74), (30, -22), (-8, 34), (24, 88), (-12, 126), (8, 170)]
    s.poly([p(px * side, py) for px, py in tear] + [p(250, 160), p(236, 10), p(256, -160)], CREAM, 10, 4)
    s.stroke([p(90, -158), p(78, 160)], (222, 204, 162), 6 * k)
    s.stroke([p(176, -160), p(166, 160)], (222, 204, 162), 6 * k)
    s.stroke([p(8, -90), p(70, -40), p(130, -84), p(214, -30)], (210, 90, 70), 9 * k)
    s.stroke([p(14, 80), p(90, 40), p(150, 92), p(238, 66)], (90, 150, 196), 14 * k)
    for px, py in ((60, 110), (190, 112), (130, 4), (204, -104)):
        s.oval(*p(px, py), 17 * k, 21 * k, (124, 164, 96), 0)


def blanket(s, x, y, t: float, eaten: bool) -> None:
    """The picnic: a checked cloth, a basket, and what the goat has not had yet."""
    s.poly([(x - 190, y), (x - 130, y - 90), (x + 160, y - 90), (x + 200, y)], (232, 104, 90), 8, 3)
    for j in range(1, 4):
        s.stroke([(x - 190 + j * 98, y), (x - 130 + j * 72, y - 90)], CREAM, 10)
    s.stroke([(x - 158, y - 46), (x + 182, y - 46)], CREAM, 10)
    s.stroke([(x + 40, y - 110), (x + 90, y - 190), (x + 140, y - 110)], (140, 94, 52), 14)
    s.rect(x + 26, y - 118, x + 154, y - 38, (184, 128, 70), 7, 3, 14)
    s.stroke([(x + 30, y - 92), (x + 150, y - 92)], (140, 94, 52), 9)
    if not eaten:
        for dx in (-96, -40):
            s.poly([(x + dx - 34, y - 38), (x + dx + 34, y - 46), (x + dx + 6, y - 92)], (222, 170, 96), 4, 3)


def sign_e(s, x, y, t: float, k: float = 1.0) -> None:
    """The ice-pop kiosk: a striped awning, a giant pop on its roof."""
    s.rect(x - 130 * k, y - 210 * k, x + 130 * k, y, (250, 214, 150), 10, 4)
    s.rect(x - 96 * k, y - 190 * k, x + 96 * k, y - 92 * k, (92, 62, 66), 0, 3)
    for j in range(6):
        x0 = x - 160 * k + j * 53.4 * k
        c = CHERRY if j % 2 == 0 else CREAM
        s.poly([(x0 + 8 * k, y - 262 * k), (x0 + 61 * k, y - 262 * k), (x0 + 53.4 * k, y - 196 * k), (x0, y - 196 * k)], c, 6, 2)
        s.oval(x0 + 27 * k, y - 196 * k, 27 * k, 15 * k, c, 0)
    pop(s, x, y - 340 * k, 1.05 * k, math.sin(t * 3) * 7)


# ---- shots -------------------------------------------------------------------------------------------------------


def tug(t: float) -> Sheet:
    """Two grown-ups pull at one map until it tears; the girl looks up from her finished ice pop."""
    s = scene((540, 1110, 1.12 + 0.02 * t), t, 800)
    torn = span(t, TEAR, 0.18)
    wob = math.sin(t * 26) * 7 * (1 - torn)
    gap = 14 * math.sin(t * 9) ** 2 * (1 - torn) + 86 * torn
    recoil = 24 * torn
    mood = "shock" if torn > 0.5 else "angry"
    body(s, 268 - recoil + wob, 1500, 1.22, "dad", mood, t, [(-70, -150 - 130 * torn), ((540 - gap - 222 - 268 + recoil - wob) / 1.22, -276)], 1, -46 - 30 * torn)
    body(s, 812 + recoil + wob, 1500, 1.22, "mom", mood, t, [((540 + gap + 222 - 812 - recoil - wob) / 1.22, -276), (70, -130 - 130 * torn)], -1, 46 + 30 * torn)
    for side in (-1, 1):
        half_map(s, 540 + side * gap + wob, 1150 + torn * 14, 1.0, side, side * 11 * torn)
    if torn > 0 and t < TEAR + 0.5:
        for j in range(12):
            u = (t - TEAR) * 2
            a = j * 2.4
            px, py = 540 + math.cos(a) * u * (60 + 17 * j), 1120 + math.sin(a) * u * 150 + 190 * u * u
            s.poly([(px, py), (px + 30 * math.cos(a + j), py + 14), (px - 6, py + 28)], CREAM, 3, 2)
    for side, skin in ((-1, SKIN), (1, TAN)):
        hand(s, (540 + side * (gap + 222) + wob, 1500 - 276 * 1.22), 1.22, side, skin)
    body(s, 540, 1700, 1.05, "girl", "shock" if torn > 0.5 else "flat", t, [(-90, -150), (86, -196)], 0)
    pop(s, 540 + 90, 1700 - 232, 0.75, 16, 0.0)
    return s


def wish(t: float) -> Sheet:
    """She looks at her bare stick and thinks of the kiosk, and of which side of a compass it lies on."""
    s = scene((540, 1060, 1.04 + 0.03 * (t - ICE)), t, 800)
    body(s, 400, 1650, 1.75, "girl", "soft", t, [(-80, -130), (112, -222)], 1)
    pop(s, 400 + 112 * 1.75, 1650 - 222 * 1.75 - 68, 1.1, 14, 0.0)
    for x, y, r in ((560, 1085, 18), (610, 1030, 28)):
        s.oval(x, y, r, r, WHITE, 6, 4)
    u = span(t, ICE, 0.3)
    s.oval(700, 835, 260 * u, 230 * u, WHITE, 10, 5)
    if u > 0.9:
        sign_e(s, 640, 955, t, 0.62)
        v = span(t, ICE + 0.3, 0.2)
        if v > 0:
            s.text("EAST", 826, 850, 56 * v + 1)
            s.text("?", 826, 930 + math.sin(t * 5) * 6, 76 * v + 1)
    return s


def which(t: float) -> Sheet:
    """Each grown-up points a different way."""
    s = scene((540, 1110, 1.16), t, 800)
    sway = math.sin(t * 7) * 16
    body(s, 270, 1420, 1.15, "dad", "angry", t, [(-230, -330 + sway), (90, -170)], -1)
    half_map(s, 370, 1225, 0.45, -1, -14)
    body(s, 810, 1420, 1.15, "mom", "angry", t, [(-90, -170), (200, -440 - sway)], 1)
    half_map(s, 706, 1225, 0.45, 1, 14)
    body(s, 540, 1640, 1.1, "girl", "flat", t, [(-90, -140), (90, -140)], -1 if int((t - WHICH) * 2.4) % 2 == 0 else 1)
    u = span(t, WHICH + 0.1, 0.25)
    s.text("?", 540, 800 + math.sin(t * 6) * 14, 300 * u + 1, INK, math.sin(t * 4) * 9)
    return s


def plant(t: float) -> Sheet:
    """She lifts the shut umbrella from the picnic and stands it in the ground."""
    s = scene((585, 1170, 1.18), t, 760)
    down = span(t, STAB - 0.02, 0.22)
    lift = span(t, TAKE, 0.35)
    ux = mix(860, FOOT[0], lift)
    uy = mix(1500, FOOT[1] - 150, lift)
    uy = mix(uy, FOOT[1], down)
    ux = float(ux)
    if down > 0.9:
        shade(s, FOOT, LONG, 24, t, 40)
        for j in range(7):
            v = min(1.0, (t - STAB - 0.2) * 3)
            s.oval(FOOT[0] + (j - 3) * 34 * (0.5 + v), FOOT[1] - math.sin(v * 3.1) * 60 + (j % 2) * 8, 10, 8, (146, 112, 72), 0)
    blanket(s, 850, 1560, t, False)
    umbrella(s, ux, float(uy), SMALL + 0.14 * (1 - lift), (1 - lift) * 66)
    gx = float(mix(720, 345, lift))
    grip = ((ux - gx) / 1.2, (float(uy) - 260 * SMALL - 1520) / 1.2)
    body(s, gx, 1520, 1.2, "girl", "happy", t, [(-90, -130), grip], 1, 26 * down)
    return s


def kneeling(s: Sheet, t: float, x: float, hands, mood: str = "happy", look: int = 0, lean: float = 0.0) -> None:
    """The girl on her knees just behind the pebbles; `hands` are the two places in the scene her hands are at."""
    y, k = P1[1] - 34, 0.8
    body(s, x, y, k, "girl", mood, t, [((hx - x) / k, (hy - y) / k) for hx, hy in hands], look, lean, kneel=True)


def mark(t: float) -> Sheet:
    """Close on the end of the shadow: the umbrella beyond, and the girl on her knees setting a pebble on the tip."""
    s = scene((P1[0] + 40, P1[1] - 78, 1.85), t, 690)
    shade(s, FOOT, LONG, 24, t, 40)
    umbrella(s, *FOOT, SMALL)
    u = span(t, MARK + 0.35, 0.55)
    back = span(t, MARK + 1.05, 0.3)
    x = P1[0] + 78
    at = mix((P1[0] + 4, P1[1] - 120), P1, u)
    held = mix(at + (26, -12), (x - 66, P1[1] - 70), back)
    kneeling(s, t, x, [held, (x + 70, P1[1] - 62)], "happy" if t > MARK + 0.95 else "flat", -1, -22 * (1 - back))
    pebble(s, P1 if t > MARK + 0.95 else at)
    if back == 0:
        hand(s, at + (26, -12), 0.8, -1, TAN)
    return s


def watch(t: float) -> Sheet:
    """The family waits around the planted umbrella, she cross-legged beside her pebble."""
    s = scene((540, 1090, 1.0 + 0.02 * (t - WHAT)), t, 760)
    shade(s, FOOT, LONG, 24, t, 40)
    pebble(s, P1)
    umbrella(s, *FOOT, SMALL)
    u = span(t, WHAT, 0.5)
    lean = math.sin(t * 6) * 5
    body(s, float(mix(30, 210, u)), 1480, 1.12, "dad", "shock", t, [(-70, -150), (14, -520 + lean * 3)], 1, 70 * u)
    body(s, float(mix(1050, 880, u)), 1470, 1.12, "mom", "angry", t, [(-190, -250 + lean * 4), (66, -170)], -1, -60 * u)
    body(s, 420, 1640, 1.0, "girl", "happy", t, [(-60, -90), (60, -90)], 1)
    return s


def quarrel(t: float) -> Sheet:
    """The quarter of an hour: hats fly, the goat eats the lunch, the grown-ups sulk, and the shadow walks."""
    s = scene((540, 1080, 1.03 + 0.025 * (t - FIGHT)), t, 760)
    u = t - FIGHT
    sulk = span(t, LATER, 0.35)
    shade(s, FOOT, LONG, 24, t, 40)
    pebble(s, P1)
    umbrella(s, *FOOT, SMALL)
    jab = math.sin(t * 17) * 40 * (1 - sulk)
    for who, x, d in (("dad", 215, 1), ("mom", 865, -1)):
        if sulk < 0.5:
            raised, point = (-150, -450 - jab), (160, -300 + jab * 0.4)
            if who == "mom":
                raised, point = (150, -450 + jab), (-160, -300 - jab * 0.4)
            body(s, x + jab * 0.5, 1340, 1.02, who, "angry", t, [raised, point] if who == "dad" else [point, raised], d, d * 34, hat=u < 0.35)
        else:
            body(s, x, 1340, 1.02, who, "tired", t, [(-20, -205), (20, -190)], -d, -d * 20, hat=False)
        if u >= 0.35:
            v = min(1.0, (u - 0.35) / 1.1)
            hx = x + d * (-60) * v
            hy = 1340 - 470 - 330 * math.sin(v * math.pi) + 510 * v
            sun_hat(s, hx, hy, 1.02, who, d * 600 * (1 - v))
    gx = float(np.interp(t, (FIGHT, GOAT, GOAT + 0.9, 30), (1500, 1080, 900, 900)))
    blanket(s, 690, 1600, t, t > GOAT + 0.5)
    goat(s, gx, 1610, 1.15, t, -1, True, "bread" if t > GOAT + 0.5 else "", t if t < GOAT + 0.9 else 0.0)
    body(s, 270, 1650, 0.95, "girl", "bliss" if t > LATER else "flat", t, [(-60, -90), (60, -90)], 1)
    if t > LATER:
        r = 104 * span(t, LATER, 0.25)
        s.oval(610, 780, r * 1.14, r * 1.14, (198, 132, 72), 10, 4)
        s.oval(610, 780, r, r, WHITE, 0, 3)
        a = -math.pi / 2 + min(1.0, (t - LATER) / 1.25) * math.pi / 2
        for j in range(12):
            s.oval(610 + r * 0.82 * math.cos(j * math.pi / 6), 780 + r * 0.82 * math.sin(j * math.pi / 6), 6, 6, INK, 0)
        s.poly([(610, 780)] + [(610 + r * 0.72 * math.cos(b), 780 + r * 0.72 * math.sin(b)) for b in np.linspace(-math.pi / 2, a, 14)], (246, 184, 120), 0)
        s.stroke([(610, 780), (610 + r * 0.76 * math.cos(a), 780 + r * 0.76 * math.sin(a))], INK, 13)
        s.oval(610, 780, 12, 12, CHERRY, 0)
    return s


def ground(t: float, zoom: float = 1.85) -> Sheet:
    """Close on the pebbles and the shadow tip, seen from a little above."""
    mid = (P1 + P2) / 2
    s = scene((mid[0], mid[1] - 80, zoom), t, 640)
    shade(s, FOOT, LONG, 24, t, 40)
    umbrella(s, *FOOT, SMALL)
    return s


def moved(t: float) -> Sheet:
    """The shadow has left the pebble: she lays her hand in the gap, which is the whole point."""
    s = ground(t, 1.82 + 0.1 * (t - MOVED))
    now = tip(t)
    gap = mix(P1, now, 0.5)
    u = span(t, MOVED + 0.25, 0.4)
    x = float(gap[0]) + 8
    down = mix((x - 66, P1[1] - 80), gap + (-4, -6), u)
    kneeling(s, t, x, [down, (x + 66, P1[1] - 62)], "shock" if u >= 1 else "flat", 0, -10 * u)
    pebble(s, P1)
    hand(s, down, 0.95, 1, TAN)
    return s


def again(t: float) -> Sheet:
    """She sets the second pebble on the new tip."""
    s = ground(t, 1.9)
    u = span(t, AGAIN, 0.5)
    back = span(t, AGAIN + 0.65, 0.3)
    x = P2[0] - 74
    at = mix((P2[0] - 4, P2[1] - 130), P2, u)
    held = mix(at + (-26, -12), (x + 66, P2[1] - 70), back)
    kneeling(s, t, x, [(x - 70, P1[1] - 62), held], "happy" if t > AGAIN + 0.55 else "flat", 1, 22 * (1 - back))
    pebble(s, P1)
    pebble(s, P2 if t > AGAIN + 0.55 else at)
    if back == 0:
        hand(s, at + (-26, -12), 0.8, 1, TAN)
    return s


def line(t: float) -> Sheet:
    """On her knees she scratches the line; West by the first pebble, East by the second; at noon it is only roughly."""
    s = ground(t, 1.82 - 0.08 * span(t, NOON, 0.5))
    u = span(t, FIRST, 0.75)
    a, b = P1 - (38, 0), P2 + (46, 0)
    end = mix(a, b, u)
    fan = span(t, NOON + 0.55, 0.5)
    if fan > 0:
        length = 270.0
        base = math.atan2(P2[1] - P1[1], P2[0] - P1[0])
        arc = [(P1[0] + length * math.cos(base + q), P1[1] + length * math.sin(base + q)) for q in np.linspace(-0.4 * fan, 0.4 * fan, 16)]
        s.poly([tuple(P1)] + arc, (250, 214, 110), 0)
        for q in (arc[0], arc[-1]):
            s.stroke([P1, q], (208, 140, 40), 4)
    s.stroke([a, end], (96, 66, 44), 17)
    s.stroke([a + (0, -2), end + (0, -2)], CHERRY, 9)
    if u >= 1:
        s.poly([b + (-6, -22), b + (34, -1), b + (-6, 22)], CHERRY, 4, 2)
    middle = float(P1[0] + P2[0]) / 2
    grip = end + (6, -40)
    if u < 1:
        x = middle + (float(end[0]) - middle) * 0.5 - 40
        kneeling(s, t, x, [(x - 68, P1[1] - 62), grip], "happy", 1 if u > 0.5 else -1, (float(end[0]) - x) * 0.35)
    elif t > SECOND + 0.35:
        hop = abs(math.sin(t * 9)) * 14 if t < NOON + 0.4 else 0.0
        x = middle
        kneeling(s, t, x, [(x - 100, P1[1] - 230 - hop), (x + 100, P1[1] - 230 - hop)], "bliss")
    else:
        kneeling(s, t, middle, [(middle - 68, P1[1] - 62), (middle + 68, P1[1] - 62)], "happy", 1)
    pebble(s, P1)
    pebble(s, P2)
    if 0 < u < 1:
        pop(s, end[0] + 4, end[1] - 44, 0.6, 186, 0.0)
        hand(s, grip, 0.85, -1, TAN)
    for label, at, since in (("WEST", P1 + (-50, 72), FIRST + 0.1), ("EAST", P2 + (58, 72), SECOND + 0.1)):
        k = span(t, since, 0.2)
        if k > 0:
            w = 72 * k
            s.rect(at[0] - w, at[1] - 29 * k, at[0] + w, at[1] + 29 * k, CHERRY if label == "EAST" else WHITE, 6, 2.5, 12 * k)
            s.text(label, at[0], at[1], 40 * k + 1, WHITE if label == "EAST" else INK)
    noon = span(t, NOON, 0.3)
    if noon > 0:
        x, y, r = float(P2[0]) + 112, float(P2[1]) - 184, 62 * noon
        s.oval(x, y, r * 1.14, r * 1.14, (198, 132, 72), 8, 3)
        s.oval(x, y, r, r, WHITE, 0, 2)
        s.stroke([(x, y), (x, y - r * 0.78)], INK, 10)
        s.stroke([(x, y), (x, y - r * 0.55)], CHERRY, 14)
        s.text("12", x, y + r * 0.45, 40 * noon + 1)
    nose = span(t, NOON + 0.9, 0.5)
    if nose > 0:
        goat(s, 990 - 250 * nose, P1[1] + 340, 0.72, t, -1, True)
    return s


def march(t: float) -> Sheet:
    """She goes east; the grown-ups look at each other, smile, and run after her, each with half a map."""
    s = scene((540, 1150, 1.08), t, 760)
    u = t - OFF
    gx = 600 + 135 * min(u, 1.8)
    gone = span(t, FOLLOW - 0.25, 0.25)
    run = max(0.0, t - FOLLOW)
    for who, x in (("dad", 175), ("mom", 395)):
        look = (1 if who == "dad" else -1) if t < FOLLOW else 1
        px = x + 300 * run
        body(s, px, 1420, 1.05, who, "happy" if gone > 0.5 else "shock", t, [(-60, -160), (100, -250)], look, 40 * gone, walk=run and t)
        half_map(s, px + (112 if who == "dad" else 108), 1155, 0.33, -1 if who == "dad" else 1, 10)
    umbrella(s, gx + 40, 1400, 0.72, 40)
    body(s, gx, 1560, 1.1, "girl", "happy", t, [(-90, -130), (72, -190)], 1, 20, walk=t)
    return s


def kiosk(t: float) -> Sheet:
    """Over the hill: the kiosk, three ice pops, and the goat, who trots in and takes one."""
    s = scene((540, 1130, 1.04 + 0.012 * (t - LOST)), t, 800)
    sign_e(s, 752, 1215, t, 1.1)
    umbrella(s, 905, 1232, 0.55, -20)
    u = span(t, LOST, 1.3)
    hop = abs(math.sin(t * 7)) * 18 * u
    has = t > CHAT
    gx = float(np.interp(t, (LOST, TRIP, TROT, TROT + 0.45, 30), (-330, -330, 390, 390, 380)))
    stolen = t > TROT + 0.42
    xd, xm, xg = 170 + 60 * u, 470 + 30 * u, 700
    grab = math.sin(t * 11) * 34 if stolen else 0.0
    body(s, xd + grab * 0.3, 1470, 1.05, "dad", "shock" if stolen else "bliss" if has else "happy", t, [(-90, -300 - grab) if stolen else (-70, -150), (120 + grab, -230) if stolen else (96, -290 if has else -200)], -1 if stolen else 1, walk=(t if u < 1 else 0))
    body(s, xm, 1450 - (abs(math.sin(t * 8)) * 22 if stolen else 0), 1.05, "mom", "bliss" if stolen else "happy", t, [(-96, -290 if has else -200), (70, -150)], -1 if stolen or has else 1, walk=(t if u < 1 else 0))
    body(s, xg + 130, 1630 - hop * 0.4, 1.12, "girl", "bliss" if has else "happy", t, [(-106, -250), (70, -130)], -1)
    if has:
        if not stolen:
            pop(s, xd + 96 * 1.05, 1470 - 290 * 1.05 - 40, 0.8, 10)
        pop(s, xm - 96 * 1.05, 1450 - 290 * 1.05 - 40, 0.8, -10)
        pop(s, xg + 130 - 106 * 1.12, 1630 - hop * 0.4 - 250 * 1.12 - 40, 0.85, -12, max(0.3, 1 - (t - CHAT) * 0.18))
    if t > TRIP:
        goat(s, gx, 1530, 1.0, t, 1 if t < TROT + 0.45 else -1, True, "pop" if stolen else "", t if t < TROT + 0.45 else 0.0)
    return s


def draw(t: float) -> np.ndarray:
    """The whole picture at `t` seconds."""
    shots = ((ICE - 0.05, tug), (WHICH - 0.05, wish), (TAKE - 0.05, which), (MARK - 0.03, plant), (WHAT - 0.02, mark), (FIGHT - 0.04, watch),
             (MOVED - 0.05, quarrel), (AGAIN - 0.05, moved), (FIRST - 0.03, again), (OFF - 0.05, line), (LOST - 0.05, march))
    for end, shot in shots:
        if t < end:
            return np.clip(shot(t).img * paper.grain(), 0, 255)
    return np.clip(kiosk(t).img * paper.grain(), 0, 255)


@kind(arrive="cut", sound="none", moves=True)
def park(ctx: Ctx, el: Element) -> None:
    """V136's picture."""
    ctx.canvas[:] = draw(ctx.f / ctx.fps)


KINDS = {"park": park}
