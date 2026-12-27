# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V134's one kind, `doorway`: a shadow play of a wardrobe stuck in a doorway, pushed from both sides.

The paper is V87's (`Stage`, loaded from `dragon.py` beside this file). Puppets and furniture are dark cut-outs
with a colored rim, against screens lit from behind. The house is one world in section: his room left of the wall,
hers right of it, the wardrobe in the opening. Until the end her room is unlit but for a strip along its floor,
where only shoes show under the wardrobe. `draw` picks the shot from the time in seconds.
"""

import importlib.util
import math
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np
from motionkit.elements import Ctx, Element, kind

_SPEC = importlib.util.spec_from_file_location("v87_paper", Path(__file__).with_name("dragon.py"))
_P = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_P)
Stage, ease, spring, mix, spline, tube, oval, place = (
    _P.Stage, _P.ease, _P.spring, _P.mix, _P.spline, _P.tube, _P.oval, _P.place,
)

W, H = 1080, 1920
FLOOR = 1390
INK = (30, 17, 36)
AMBER = (255, 180, 84)
WOOD = (124, 56, 50)
GRAIN = (196, 116, 84)
ROSE = (255, 150, 150)
BLUE = (120, 170, 255)
RED = (214, 62, 66)

# Seconds: the why, her room, the three pushes, the collapse, the doors, and the open house.
WHY, HERS, ONE, TWO, THREE, DOORS, HOUSE = 2.0, 4.1, 5.7, 9.45, 14.6, 19.3, 21.7


def span(t: float, start: float, length: float) -> float:
    """0 before `start`, 1 after `start + length`, eased between."""
    return ease((t - start) / length)


def bump(t: float, start: float, length: float) -> float:
    """A rise and fall between `start` and `start + length`, else 0."""
    u = (t - start) / length
    return math.sin(u * math.pi) if 0 < u < 1 else 0.0


def keys(t: float, *pairs) -> float:
    """Eased interpolation through `(time, value)` pairs, held at both ends."""
    if t <= pairs[0][0]:
        return pairs[0][1]
    for (a, va), (b, vb) in zip(pairs, pairs[1:]):
        if t <= b:
            return mix(va, vb, ease((t - a) / (b - a)))
    return pairs[-1][1]


# ---- the screens -------------------------------------------------------------------------------------------------


@lru_cache(maxsize=4)
def screen(kind_name: str) -> np.ndarray:
    """A backlit screen 2400 by 2200 world pixels, from world (-700, -100): a lamp's glow and a faint wallpaper."""
    ys, xs = np.mgrid[-100:2100:4, -700:1700:4].astype(np.float32)
    inner, outer, lx, ly = {
        "his": ((255, 205, 116), (150, 62, 58), 200, 780),
        "hers": ((255, 196, 176), (124, 58, 112), 900, 780),
        "dark": ((38, 22, 48), (16, 9, 24), 900, 1300),
    }[kind_name]
    d = np.clip(np.sqrt((xs - lx) ** 2 + ((ys - ly) * 0.8) ** 2) / 1050, 0, 1)[..., None]
    img = np.array(inner, np.float32) * (1 - d) + np.array(outer, np.float32) * d
    paper = 1 + 0.05 * (np.abs(((xs + 45 * np.sin(ys / 70)) % 110) - 55) < 9)[..., None] * (ys < FLOOR - 30)[..., None]
    img *= paper if kind_name != "dark" else 1
    rng = np.random.default_rng(134)
    img *= 1 + cv2.GaussianBlur(rng.standard_normal(xs.shape).astype(np.float32), (0, 0), 0.7)[..., None] * 0.035
    return cv2.resize(img, (2400, 2200), interpolation=cv2.INTER_LINEAR)


def backdrop(stage: Stage, name: str, x0: float = -700, x1: float = 1700) -> None:
    """Paint a screen between two world x."""
    z = stage.zoom
    m = np.float32([[z, 0, (-700 - stage.eye[0]) * z + W / 2], [0, z, (-100 - stage.eye[1]) * z + H / 2]])
    part = cv2.warpAffine(screen(name), m, (W, H), borderMode=cv2.BORDER_REPLICATE)
    a, b = (int(np.clip(stage.pts((x, 0))[0], 0, W)) for x in (x0, x1))
    stage.c[:, a:b] = part[:, a:b]


def cut(stage: Stage, pts, rim=AMBER, color=INK, lift: float = 3.0, soft: float = 0.3) -> None:
    """One cut-out: a sliver of lit rim toward the lamp, then the dark card."""
    p = np.asarray(pts, np.float64)
    stage.flat(p + (-lift, -lift), rim, 0.75)
    stage.sheet(p, color, soft, 10, 0.0, 1.0, 0.7)


def rect(x0, y0, x1, y1) -> list:
    """A rectangle's corners."""
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def floor(stage: Stage, x0: float = -700, x1: float = 1700, rim=AMBER) -> None:
    """The floor's edge and the boards below it."""
    stage.flat(rect(x0, FLOOR - 4, x1, FLOOR + 3), rim, 0.8)
    stage.flat(rect(x0, FLOOR, x1, 2300), INK)
    for k in range(-7, 18):
        stage.line([(k * 130, FLOOR + 40), (k * 130 - 70, FLOOR + 560)], (58, 32, 52), 4)
    stage.line([(x0, FLOOR + 150), (x1, FLOOR + 150)], (58, 32, 52), 4)


def lintel(stage: Stage, shake: float = 0.0) -> None:
    """The wall in section above the doorway, with its frame."""
    cut(stage, rect(570, -300, 650, 602 + shake))
    cut(stage, rect(548, 576 + shake, 672, 614 + shake))
    for k in range(9):
        stage.line([(576, 40 + 62 * k), (644, 72 + 62 * k)], (86, 46, 60), 6)


def lamp(stage: Stage, x: float, t: float, swing: float, color=AMBER, top: float = 60) -> None:
    """A lamp that swings on its cord from `top`, and its halo."""
    a = math.radians(swing * math.sin(t * 7))
    end = (x + (420 - top) * math.sin(a), top + (420 - top) * math.cos(a))
    stage.line([(x, top), end], INK, 6)
    stage.glow(end[0], end[1] + 50, 130, color, 0.55)
    cut(stage, place([(-30, -6), (30, -6), (70, 56), (-70, 56)], end, -math.degrees(a)))
    stage.flat(oval(end[0], end[1] + 62, 26, 14), (255, 246, 206))


# ---- furniture ---------------------------------------------------------------------------------------------------


def wardrobe(stage: Stage, x: float, t: float, lean: float = 0.0, bulge: float = 0.0, door: float = 0.0) -> None:
    """The wardrobe in side view, its left end at `x`; `door` swings the left door open."""
    def at(pts):
        return place(np.asarray(pts, np.float64) - (210, 0), (x + 210, FLOOR), lean)

    for lx in (26, 394):
        cut(stage, at([(lx - 24, -122), (lx + 24, -122), (lx + 16, -50), (lx + 30, -8), (lx + 8, 0), (lx - 26, -2), (lx - 8, -52)]), color=WOOD)
    b = 34 * bulge
    cut(stage, at(spline([(0, -760), (100, -764 - b), (320, -764 - b), (420, -760), (424 + b, -460), (420, -116), (320, -110 + b), (100, -110 + b), (0, -116), (-4 - b, -460)], steps=3)), color=WOOD)
    crown = [(-34, -756), (-28, -792), (40, -806), (120, -848), (210, -866), (300, -848), (380, -806), (448, -792), (454, -756)]
    cut(stage, at(crown), color=WOOD)
    for cx, cy, r in ((210, -822, 17), (150, -804, 9), (270, -804, 9)):
        stage.flat(at(oval(cx, cy, r, r)), (255, 208, 120))
    for y0, y1 in ((-718, -450), (-420, -200)):
        for x0 in (40, 228):
            frame = [(x0, y0 + 34), (x0 + 76, y0), (x0 + 152, y0 + 34), (x0 + 152, y1), (x0, y1), (x0, y0 + 34)]
            stage.line(at(frame), GRAIN, 5)
    stage.flat(at(oval(196, -438, 11, 11)), (255, 208, 120))
    stage.flat(at([(192, -430), (200, -430), (204, -400), (188, -400)]), (255, 208, 120))
    stage.line(at([(24, -152), (396, -152)]), GRAIN, 5)
    if door > 0.01:
        w = 190 * math.sin(door * math.pi / 2)
        stage.flat(at(rect(8, -740, 80, -130)), (255, 196, 108))
        cut(stage, at([(8, -740), (8 - w, -766), (8 - w, -96), (8, -130)]), color=WOOD)
        stage.flat(at(oval(30 - w, -430, 10, 10)), (255, 208, 120))


def armchair(stage: Stage, x: float, rim=AMBER) -> None:
    """A new armchair with a ribbon, waiting for its place."""
    cut(stage, spline([(x - 130, FLOOR - 40), (x - 150, FLOOR - 360), (x - 90, FLOOR - 400), (x - 40, FLOOR - 340), (x - 46, FLOOR - 210), (x + 110, FLOOR - 200), (x + 132, FLOOR - 120), (x + 120, FLOOR - 40)], steps=5), rim)
    cut(stage, spline([(x - 20, FLOOR - 250), (x + 120, FLOOR - 270), (x + 150, FLOOR - 220), (x + 110, FLOOR - 190), (x - 10, FLOOR - 190)]), rim)
    for k in (-110, 100):
        cut(stage, [(x + k - 14, FLOOR - 46), (x + k + 14, FLOOR - 46), (x + k + 4, FLOOR)], rim)
    for side in (-1, 1):
        cut(stage, oval(x - 90 + side * 34, FLOOR - 430, 38, 20, side * 28), RED, RED)
    cut(stage, oval(x - 90, FLOOR - 424, 14, 14), RED, RED)


def silhouette(x: float) -> list:
    """The wardrobe's outline from `x`, its crown and its two legs included: what it leaves behind, or is to fill."""
    pts = [(0, -110), (0, -756), (-34, -756), (-28, -792), (120, -848), (210, -866), (300, -848), (448, -792), (454, -756), (420, -756), (420, -110),
           (424, -8), (368, -2), (370, -110), (50, -110), (52, -2), (-4, -8)]
    return [(x + px, FLOOR + py) for px, py in pts]


def patch(stage: Stage) -> None:
    """The paler paper where the wardrobe stood for years, its crown included."""
    shape = silhouette(-300)
    stage.flat(shape, (255, 238, 188), 0.82)
    stage.line(shape + [shape[0]], (132, 66, 56), 6)
    stage.line([(-90, FLOOR - 900), (-90, FLOOR - 882)], INK, 12)
    for k, (dx, r) in enumerate(((-270, 17), (-236, 11), (86, 15), (104, 9))):
        cut(stage, oval(dx, FLOOR - r, r * 1.3, r, k * 20))


def shoes(stage: Stage, x: float, strain: float, boots: float = 0.0) -> None:
    """Her heeled shoes braced against the floor, and later a big pair of boots and a cane behind them."""
    for k, dx in enumerate((0, 112)):
        px, lift = x + dx, 16 * strain * k
        shoe = spline([(-12, -92), (20, -94), (24, -42), (62, -20 - lift), (78, -2 - lift), (20, -2 - lift), (8, -28), (2, -24), (0, 0), (-12, 0), (-14, -44)], steps=3)
        cut(stage, shoe * 1.25 + (px, FLOOR), (255, 190, 110))
        cut(stage, rect(px - 10, FLOOR - 148, px + 17, FLOOR - 105), (255, 190, 110))
    if boots > 0:
        bx = x + 180 + 200 * (1 - boots)
        boot = spline([(-26, -116), (30, -116), (28, -56), (30, -42), (-12, -44), (-66, -30), (-78, 0), (30, 0)], steps=2)
        for dx in (0, 78):
            cut(stage, boot + (bx + dx, FLOOR), (255, 190, 110))
        stage.line([(bx + 130, FLOOR), (bx + 110, FLOOR - 120)], INK, 16)


# ---- puppets -----------------------------------------------------------------------------------------------------


def person(stage: Stage, x: float, who: str, d: int, lean: float, hands, feet, sink: float = 0.0, look: float = 0.0,
           smile: float = 0.0, thumb: bool = False, rim=AMBER, shut: bool = False) -> None:
    """A jointed profile puppet facing `d` (1 right, -1 left).

    `x` is under the hips; `lean` bends the trunk forward in degrees; `hands` are offsets forward and down from
    the shoulder, `feet` forward and up from the floor; `sink` lowers the hips. `who` is `he`, `she`, `gran`, or `gramp`.
    """
    s = {"he": 1.0, "she": 0.93, "gran": 0.8, "gramp": 1.08}[who]
    fat = {"he": 1.0, "she": 1.05, "gran": 1.3, "gramp": 1.5}[who]
    hip = np.array((x, FLOOR - 250 * s + sink * s))
    a = math.radians(lean)
    up = np.array((d * math.sin(a), -math.cos(a)))
    neck = hip + up * 215 * s
    shoulder = hip + up * 180 * s

    def limb(points, radii):
        cut(stage, tube([tuple(p) for p in points], [r * s for r in radii])[0], rim)

    for i, (fx, fy) in enumerate(feet):
        foot = np.array((x + d * fx * s, FLOOR - 12 - fy * s))
        delta = foot - hip
        dist = min(np.linalg.norm(delta), 259 * s)
        bend = math.sqrt(max(0.0, (130 * s) ** 2 - (dist / 2) ** 2))
        normal = np.array((delta[1], -delta[0])) / (np.linalg.norm(delta) + 1e-6)
        if normal[0] * d < 0:
            normal = -normal
        knee = hip + delta / 2 + normal * bend
        limb([hip, knee, foot], [30 * fat if i else 27 * fat, 22, 15])
        cut(stage, spline([(-20, -20), (8, -20), (50, -2), (52, 12), (-22, 12)], steps=3) * (d * s, s) + foot, rim)

    def arm(i):
        hx, hy = hands[i]
        hand = shoulder + np.array((d * hx, hy)) * s
        delta = hand - shoulder
        dist = min(np.linalg.norm(delta), 219 * s)
        bend = math.sqrt(max(0.0, (110 * s) ** 2 - (dist / 2) ** 2))
        normal = np.array((-delta[1], delta[0])) / (np.linalg.norm(delta) + 1e-6)
        if normal[1] < 0:
            normal = -normal
        elbow = shoulder + delta / 2 + normal * bend
        limb([shoulder, elbow, hand], [23 * fat, 17, 12])
        cut(stage, oval(hand[0], hand[1], 21 * s, 17 * s, d * 20), rim)
        if thumb and i == 1:
            # A short, curved thumb with a round tip over a fist with its creases, so it reads as a hand.
            cut(stage, oval(hand[0], hand[1], 31 * s, 29 * s), rim)
            tip = hand + (d * 9 * s, -52 * s)
            limb([hand + (-d * 8 * s, -16 * s), hand + (-d * 5 * s, -36 * s), tip], [14, 11, 9])
            cut(stage, oval(tip[0], tip[1], 10 * s, 11 * s), rim)
            for k in range(3):
                y = hand[1] + (-9 + 12 * k) * s
                stage.line([(hand[0] + d * 2 * s, y), (hand[0] + d * 27 * s, y + 3 * s)], rim, 3.5 * s)

    arm(0)
    if who in ("she", "gran"):
        wide = 100 if who == "gran" else 86
        skirt = spline([hip + (-30 * s, -40 * s), hip + (34 * s, -40 * s), hip + (wide * s, 130 * s), hip + (0, 148 * s), hip + (-wide * s, 130 * s)], steps=5)
        cut(stage, np.minimum(skirt, (4000, FLOOR - 2)), rim)
    limb([hip + up * 8, hip + up * 95 * s, neck - up * 30 * s], [44 * fat, 38 * fat, 40 * fat])
    tilt = d * (lean * 0.25 + look)
    center = neck + up * 62 * s

    def head(pts):
        return place(np.asarray(pts, np.float64) * (d * s, s), center, tilt)

    limb([neck - up * 34 * s, neck + up * 30 * s], [19, 18])
    if who == "she":
        cut(stage, head(oval(-48, -46, 38, 38)), rim)
        cut(stage, head([(-66, -84), (-26, -40), (-18, -48), (-58, -90)]), rim)
    if who == "gran":
        cut(stage, head(spline([(-30, -66), (40, -50), (20, -20), (-60, 40), (-78, -10)])), rim)
    face = [(-56, -10), (-44, -52), (0, -66), (40, -52), (54, -18), (56, -2), (78, 18), (54, 26), (52, 38), (60, 44), (46, 50), (48, 66), (24, 72), (-6, 58), (-44, 38)]
    cut(stage, head(spline(face, steps=4)), rim)
    if who == "he":
        cut(stage, head(spline([(-58, -12), (-58, -60), (-20, -86), (10, -70), (30, -108), (38, -68), (70, -76), (44, -46), (0, -50), (-30, -20)], steps=4)), rim)
    if who == "gramp":
        cut(stage, head(spline([(56, 30), (84, 44), (56, 48), (60, 100), (20, 108), (4, 66), (30, 40)], steps=4)), rim)
        cut(stage, head([(-56, -44), (60, -46), (66, -62), (-52, -72)]), rim)
    eye = (255, 220, 140)
    if shut:
        stage.line(head([(18, -8), (30, -2), (42, -8)]), eye, 5 * s)
    else:
        stage.flat(head(oval(30, -10, 10, 11)), eye)
        stage.flat(head(oval(34, -10, 4, 5)), INK)
    if smile > 0.3:
        stage.line(head(spline([(30, 40), (40, 50), (52, 42)], closed=False)), eye, 5 * s)
    arm(1)


def walking(t: float, speed: float = 1.0) -> list:
    """Feet for a walk."""
    p = t * 8 * speed
    return [(62 * math.sin(p), max(0, 34 * math.cos(p))), (-62 * math.sin(p), max(0, -34 * math.cos(p)))]


# ---- his room ----------------------------------------------------------------------------------------------------


def room(stage: Stage, t: float, shake: float, boots: float = 0.0, strain: float = 0.0, their: bool = False) -> None:
    """His lit room, her unlit one with the strip along its floor, the patch, the chair, and the lamp."""
    backdrop(stage, "his", -700, 610)
    backdrop(stage, "dark", 610, 1700)
    patch(stage)
    for k in range(3):
        stage.glow(720 + 150 * k, FLOOR - 40, 90, AMBER, 0.55)
    z = stage.pts((650, FLOOR - 104))
    low = stage.pts((0, FLOOR))[1]
    y0, y1, a = int(np.clip(z[1], 0, H)), int(np.clip(low, 0, H)), int(np.clip(z[0], 0, W))
    if y1 > y0 and W > a:
        ramp = np.linspace(0.25, 1.0, y1 - y0, dtype=np.float32)[:, None, None]
        stage.c[y0:y1, a:] += (np.array((232, 140, 70), np.float32) - stage.c[y0:y1, a:]) * ramp
    lamp(stage, 250, t, 4 + 22 * shake)
    if their:
        shoes(stage, 772, strain, boots)


def offset(t: float) -> float:
    """How far the wardrobe stands from where it jammed."""
    x = 10 * bump(t, 0.55, 0.5)
    x += keys(t, (6.7, 0), (7.1, 84), (8.3, 84), (8.55, -30), (8.9, 0))
    if TWO + 1.0 < t < THREE:
        x += 46 * math.sin((t - TWO - 1.0) * 3.6) * min(1.0, (t - TWO - 1.0))
    x += keys(t, (THREE + 1.4, 0), (THREE + 2.0, 30), (THREE + 2.5, -30), (THREE + 3.0, 8), (THREE + 3.4, 0))
    return x


def his_shot(stage: Stage, t: float) -> None:
    """Everything seen from his side up to the collapse."""
    hit = bump(t, 0.55, 0.5) + bump(t, 6.7, 0.4) + bump(t, 8.5, 0.5) + bump(t, THREE + 1.4, 1.8)
    x = offset(t)
    boots = span(t, THREE + 1.5, 0.5)
    push_now = TWO <= t < DOORS
    room(stage, t, hit, boots, bump((t * 1.7) % 1, 0, 1), their=t > TWO + 0.6)
    armchair(stage, -90)
    lean = 1.6 * math.sin(t * 40) * hit
    wx = 330 + x
    lintel(stage, 7 * hit * math.sin(t * 46))
    wardrobe(stage, wx, t, lean, bump(t, 0.55, 0.45) + (0.5 + 0.5 * math.sin(t * 17)) * bump(t, THREE + 1.5, 2.6), span(t, 18.8, 0.45))
    # A hanger thrown off the top by the first blow.
    u = span(t, 0.6, 0.7)
    if 0 < u < 1:
        h = (300 - 160 * u, 520 + 840 * u * u)
        stage.line(place([(-60, 24), (0, -6), (60, 24), (-60, 24)], h, 500 * u), INK, 10)
    floor(stage)

    push_feet = [(-30, 0), (-150, 0)]
    if t < WHY:
        px = keys(t, (0.0, 20), (0.5, wx - 110), (0.75, wx - 112), (1.4, 110))
        if t < 0.55:
            person(stage, px, "he", 1, 32, [(-30, 150), (10, 130)], walking(t, 2.0))
        else:
            person(stage, px, "he", 1, keys(t, (0.55, 32), (0.95, -18), (1.7, 4)), [(30, 120), (60, 100)], [(30, 0), (-60, 0)], keys(t, (0.55, 0), (1.0, 40), (1.6, 0)), shut=t < 1.2)
    elif t < HERS:
        px = 120
        turn = -1 if t < WHY + 1.1 else 1
        if turn < 0:
            person(stage, px, "he", -1, -4, [(20, 160), (keys(t, (WHY + 0.2, 20), (WHY + 0.6, 190)), keys(t, (WHY + 0.2, 160), (WHY + 0.6, -40)))], [(30, 0), (-40, 0)], look=-6)
        else:
            person(stage, px, "he", 1, 6, [(20, 160), (200, -6 + 18 * math.sin(t * 14))], [(30, 0), (-40, 0)])
    elif t < TWO:
        px = keys(t, (ONE, 150), (6.5, wx - 190), (7.4, wx - 190), (7.9, 120), (8.5, 120), (8.8, 112), (9.6, 130))
        if t < 6.45:
            person(stage, px, "he", 1, 20, [(-10, 150), (30, 130)], walking(t))
        elif t < 7.45:
            person(stage, px, "he", 1, 46, [(196, 40), (206, -10)], push_feet, 50)
        elif t < 8.6:
            proud = span(t, 7.6, 0.25)
            person(stage, px, "he", 1, -6, [(30, 140), (mix(40, 150, proud), mix(130, -30, proud))], [(30, 0), (-40, 0)], smile=1, thumb=t > 7.7)
        else:
            person(stage, px, "he", 1, keys(t, (8.6, -20), (9.2, 8)), [(60, 70), (90, 60)], [(30, 0), (-60, 0)], look=keys(t, (9.0, 0), (9.4, 14)))
    elif t < THREE:
        # The run-up, then his back against the wardrobe and his heels in the boards.
        if t < TWO + 0.55:
            person(stage, keys(t, (TWO, 130), (TWO + 0.55, -70)), "he", 1, -8, [(20, 150), (40, 140)], walking(t, 1.4))
        elif t < TWO + 1.0:
            person(stage, keys(t, (TWO + 0.55, -70), (TWO + 1.0, wx - 180)), "he", 1, 30, [(-60, 110), (90, 90)], walking(t, 2.6))
        else:
            cheer = bump(t, 12.6, 1.6)
            person(stage, wx - 200, "he", -1, -26, [(mix(-90, 30, cheer), mix(120, -170, cheer)), (-116, 80)], [(60, 0), (128, 0)], 64 + 12 * math.sin(t * 7), smile=cheer)
    elif t < DOORS:
        heave = math.sin((t - THREE) * 7)
        sag = span(t, THREE + 3.4, 0.7)
        gx = keys(t, (THREE, -250), (THREE + 1.3, wx - 292))
        if t < THREE + 1.3:
            person(stage, keys(t, (THREE, 150), (THREE + 1.3, wx - 170)), "he", 1, 18, [(30, 140), (60, 100)], walking(t))
            person(stage, gx, "gran", 1, 16, [(30, 140), (100, 60)], walking(t, 1.1))
        else:
            person(stage, gx + 8 * heave - 40 * sag, "gran", 1, mix(36, 4, sag), [(150, 40), (170, mix(20, 180, sag))], push_feet, mix(40, 170, sag), shut=True)
            person(stage, wx - 172 + 40 * sag, "he", 1 if sag < 0.5 else -1, mix(48 + 4 * heave, -16, sag), [(mix(180, 30, sag), mix(30, 170, sag)), (mix(190, 60, sag), mix(-20, 160, sag))], [(mix(-30, 130, sag), 0), (mix(-150, 90, sag), 0)], mix(60, 180, sag), shut=True)
    if push_now and t < DOORS:
        for k in range(3):
            u = (t * 1.3 + k / 3) % 1
            if hit > 0.05 or TWO + 1 < t < THREE + 3.4:
                stage.flat(oval(wx - 8 - 40 * u + 12 * k, 560 + 24 * k - 30 * u, 5 * (1 - u), 11 * (1 - u), -40), (255, 236, 190), 1 - u)


# ---- her room, the inside, and the open house ---------------------------------------------------------------------


def her_shot(stage: Stage, t: float) -> None:
    """Her side, with nobody in it: the taped outline, the folded clothes, and the wardrobe's far end."""
    backdrop(stage, "hers")
    # The empty place, marked out in tape.
    mark = silhouette(690)
    stage.flat(mark, (255, 236, 224), 0.6)
    pts = np.asarray(mark + [mark[0]], np.float64)
    drawn = span(t, HERS, 0.8) * (len(pts) - 1)
    for i in range(len(pts) - 1):
        count = max(1, int(np.linalg.norm(pts[i + 1] - pts[i]) // 45))
        for k in range(count):
            if i + k / count < drawn:
                stage.line([pts[i] + (pts[i + 1] - pts[i]) * k / count, pts[i] + (pts[i + 1] - pts[i]) * (k + 0.62) / count], (120, 36, 84), 11)
    lamp(stage, 930, t, 3, ROSE)
    cut(stage, rect(570, -300, 650, 602), ROSE)
    wardrobe(stage, 180 + 8 * math.sin((t - HERS) * 5) * bump(t, HERS + 0.4, 1.0), t)
    floor(stage, rim=ROSE)
    # A chair piled with what is to go in.
    cx = 930
    for seg in ([(cx - 70, FLOOR), (cx - 62, FLOOR - 180)], [(cx + 70, FLOOR), (cx + 62, FLOOR - 360)]):
        stage.line(seg, INK, 20)
    cut(stage, rect(cx - 88, FLOOR - 196, cx + 80, FLOOR - 170), ROSE)
    for k, (w, color) in enumerate(((140, (196, 70, 96)), (126, (232, 208, 160)), (134, (90, 120, 190)), (110, (222, 130, 80)))):
        cut(stage, spline([(cx - w / 2, FLOOR - 200 - 44 * k), (cx + w / 2, FLOOR - 204 - 44 * k), (cx + w / 2 + 6, FLOOR - 234 - 44 * k), (cx - w / 2 - 4, FLOOR - 232 - 44 * k)], steps=4), ROSE, color)
    # Her arm, from the doorway of the next room: one more shirt for the pile.
    reach = keys(t, (HERS + 0.15, 0), (HERS + 0.75, 1), (HERS + 1.05, 1), (HERS + 1.5, 0.55))
    down = span(t, HERS + 0.75, 0.25)
    hand = np.array((mix(1330, 1002, reach), mix(FLOOR - 560, FLOOR - 408, reach)))
    sy = mix(hand[1] - 16, FLOOR - 394, span(t, HERS + 0.75, 0.2))
    sx = hand[0] - 66 if t < HERS + 0.95 else cx
    cut(stage, spline([(sx - 64, sy - 18), (sx + 64, sy - 22), (sx + 68, sy + 20), (sx - 62, sy + 22)], steps=4), ROSE, (108, 156, 120))
    cut(stage, tube([(1420, FLOOR - 330), (mix(1360, 1140, reach), FLOOR - 330), tuple(hand + (20, 4))], [58, 34, 19])[0], ROSE)
    wrist = hand + (48, 0)
    stage.line([wrist + (-4, -20), wrist + (8, 24)], (255, 214, 206), 15)
    cut(stage, oval(hand[0], hand[1] + 2, 36, 22, -14 + 20 * down), ROSE)
    cut(stage, tube([tuple(hand + (6, 8)), tuple(hand + (-14, 30)), tuple(hand + (-36, 34))], [13, 10, 8])[0], ROSE)


def coat(stage: Stage, x: float, w: float, h: float, color, swing: float) -> None:
    """A coat on its hanger, seen from the front."""
    def at(pts):
        return place(pts, (x, 560), swing)

    stage.line(at([(0, -16), (0, 30)]), INK, 7)
    cut(stage, at(spline([(-w * 0.2, 24), (0, 44), (w * 0.2, 24), (w * 0.5, 74), (w * 0.42, 190), (w * 0.34, 130), (w * 0.44, h), (-w * 0.44, h), (-w * 0.34, 130), (-w * 0.42, 190), (-w * 0.5, 74)], steps=3)), AMBER, color)
    for k in range(3):
        stage.flat(at(oval(0, 100 + 70 * k, 8, 8)), (255, 214, 130))


def inside_shot(stage: Stage, t: float) -> None:
    """The wardrobe from within: two doors open, the coats part, and two faces meet."""
    u = t - DOORS
    stage.c[:] = (38, 20, 36)
    left = span(u, 0.05, 0.35)
    right = span(u, 0.45, 0.35)
    stage.glow(150, 900, 420, AMBER, 0.15 + 0.75 * left)
    stage.glow(930, 900, 420, ROSE, 0.1 + 0.75 * right)
    part = span(u, 0.75, 0.55)
    stage.line([(-20, 545), (1100, 545)], (150, 90, 70), 20)

    def puppet_head(x, d, who, rim, show, look):
        if show > 0:
            person(stage, x - d * 200 * (1 - show), who, d, 20, [(120, 40), (mix(40, 140, part), mix(160, 10, part))], [(20, -250), (-40, -250)], 90, rim=rim, smile=part, look=look, shut=1.75 < u < 1.9)

    puppet_head(330, 1, "he", AMBER, left, 0)
    puppet_head(760, -1, "she", ROSE, right, 0)
    wob = 3 * math.sin(t * 3)
    for k, (x, w, h, color, move) in enumerate(((110, 190, 560, (96, 40, 66), -190), (330, 230, 660, (44, 48, 92), -300), (540, 220, 590, (120, 62, 48), -450), (750, 230, 640, (50, 76, 74), 320), (975, 200, 570, (90, 44, 84), 230))):
        coat(stage, x + move * part, w, h, color, wob * (1 if k % 2 else -1) + 9 * bump(u, 0.8, 0.6) * (1 if move > 0 else -1))
    stage.flat(rect(-20, 1500, 1100, 1940), INK)
    stage.line([(-20, 1500), (1100, 1500)], (150, 90, 70), 14)


def cup(stage: Stage, p, t: float) -> None:
    """A teacup with steam."""
    x, y = p
    cut(stage, spline([(x - 24, y - 26), (x + 24, y - 26), (x + 16, y + 8), (x - 16, y + 8)], steps=2), ROSE, (244, 226, 200))
    stage.line(spline([(x, y - 34), (x - 12 * math.sin(t * 4), y - 60), (x + 10 * math.sin(t * 4), y - 92)], closed=False), (255, 250, 236), 6, 0.75)


def house_shot(stage: Stage, t: float) -> None:
    """The house cut open, both rooms lit: the wardrobe is the door, and tea goes through it."""
    u = t - HOUSE
    backdrop(stage, "his", -700, 610)
    backdrop(stage, "hers", 610, 1700)
    patch(stage)
    sky = [(-300, -600), (1400, -600), (1400, 385), (1200, 385), (610, 95), (-120, 385), (-300, 470)]
    stage.sheet(sky, (44, 30, 72), 0.0, 1, 0.0)
    rng = np.random.default_rng(21)
    for k, (sx, sy) in enumerate(zip(rng.uniform(-200, 1300, 60), rng.uniform(-300, 320, 60))):
        if sy < 330 - 0.42 * (610 - abs(sx - 610)) - 20:
            stage.flat(oval(sx, sy, 4, 4, n=8), (255, 236, 190), 0.5 + 0.5 * math.sin(t * 3 + k))
    cut(stage, [(-120, 330), (610, 30), (1200, 330), (1200, 385), (610, 95), (-120, 385)])
    # The last joke: the grandmother sends the new armchair after them, and it will not go through.
    chair = keys(u, (4.5, -20), (6.35, 268), (6.5, 236), (6.75, 262))
    jolt = bump(u, 6.35, 0.6)
    lamp(stage, 150, t, 3 + 26 * jolt, top=270)
    lamp(stage, 930, t + 1, 3, ROSE, top=245)
    wx = 330
    # Seen open: the same wardrobe, its middle now lit from both rooms.
    cut(stage, rect(570, 75, 650, 602))
    wardrobe(stage, wx, t)
    inner = [(wx + 26, FLOOR - 4), (wx + 26, FLOOR - 650), (wx + 210, FLOOR - 735), (wx + 394, FLOOR - 650), (wx + 394, FLOOR - 4)]
    stage.sheet(inner, (255, 210, 134), 0.0, 1, 0.0)
    stage.glow(wx + 210, FLOOR - 420, 150, (255, 240, 200), 0.5)
    stage.line([(wx + 26, FLOOR - 640), (wx + 394, FLOOR - 640)], INK, 10)
    for x, color in ((wx + 52, (96, 40, 66)), (wx + 368, (44, 48, 92))):
        sway = 4 * math.sin(t * 2 + x)
        cut(stage, [(x - 14, FLOOR - 634), (x + 14, FLOOR - 634), (x + 26 + sway, FLOOR - 450), (x - 26 + sway, FLOOR - 450)], AMBER, color)
    for side, x0 in ((-1, wx), (1, wx + 420)):
        cut(stage, [(x0, FLOOR - 740), (x0 + side * 70, FLOOR - 766), (x0 + side * 70, FLOOR - 96), (x0, FLOOR - 130)], color=WOOD)
    floor(stage)
    # The grandmother in his new chair, the big grandfather on her side.
    person(stage, 1010, "gramp", -1, 2, [(30, 150), (100, 80 - 40 * bump(u, 4.4, 1.4))], [(40, 0), (-30, 0)], smile=1, rim=ROSE)
    cup(stage, (890, FLOOR - 340 - 40 * bump(u, 4.4, 1.4)), t + 2)
    # They walk in from both sides and meet in the middle, where she holds the cups and he pours.
    he = keys(u, (0.3, 150), (2.2, 438))
    she = keys(u, (0.3, 930), (2.4, 660))
    lift = span(u, 2.3, 0.5)
    sip = span(u, 4.6, 0.6)
    turned = u > 6.55
    face = -1 if turned else 1
    he += 46 * span(u, 6.35, 0.2)
    person(stage, he, "he", face, -8 if turned else 5, [(20, 150), (mix(90, 112, lift), mix(90, 74, lift))], walking(t, 0.8) if 0.3 < u < 2.2 else [(30, 0), (-40, 0)], 10, smile=1, rim=AMBER)
    person(stage, she, "she", -1, mix(4, -4, sip), [(20, 150), (mix(96, 44, sip), mix(84, 10, sip))], walking(t + 0.4, 0.75) if 0.3 < u < 2.4 else [(30, 0), (-40, 0)], smile=1, rim=ROSE, shut=sip > 0.8)
    px, py = he + face * mix(96, 114, lift), FLOOR - 250 - 180 + mix(96, 70, lift)
    tip = 24 * bump(u, 2.9, 1.5)
    cut(stage, place(oval(0, 0, 40, 32), (px, py), tip, face), AMBER, (236, 214, 186))
    stage.line(place([(28, 0), (66, -28)], (px, py), tip, face), (236, 214, 186), 13)
    hand = (she - mix(96, 44, sip) * 0.93, FLOOR - 250 * 0.93 - 168 + mix(84, 10, sip) * 0.93)
    if 3.05 < u < 4.25:
        spout = place([(66, -28)], (px, py), tip)[0]
        stage.line(spline([spout, (spout[0] + 16, spout[1] + 6), (hand[0], hand[1] - 24)], closed=False), (255, 244, 214), 7)
    cup(stage, (hand[0], hand[1] - 12 - 40 * jolt), t)
    armchair(stage, chair)
    if u < 4.2:
        person(stage, -55, "gran", 1, -10, [(80, 110), (110, 70 + 20 * bump(u, 2.6, 1.2))], [(170, 0), (140, 0)], 100, shut=1.5 < u < 1.65, smile=1)
        cup(stage, (30, FLOOR - 250 - 14 * bump(u, 2.6, 1.2)), t)
    else:
        push = span(u, 4.2, 0.4)
        person(stage, chair - 142, "gran", 1, mix(0, 34, push), [(mix(30, 130, push), mix(150, 40, push)), (mix(40, 140, push), mix(150, 70, push))],
               walking(t, 0.8) if u < 6.35 else [(-30, 0), (-90, 0)], smile=0 if turned else 1, shut=u > 6.6)
    if jolt > 0:
        for k in range(5):
            a = math.radians(-160 + 35 * k)
            p0 = (wx - 20 + 60 * math.cos(a), FLOOR - 390 + 60 * math.sin(a))
            stage.line([p0, (p0[0] + 50 * jolt * math.cos(a), p0[1] + 50 * jolt * math.sin(a))], (255, 250, 230), 10, jolt)


# ---- the cut ------------------------------------------------------------------------------------------------------


def draw(t: float) -> np.ndarray:
    """The whole picture at `t` seconds."""
    if t < HOUSE and t >= DOORS:
        u = t - DOORS
        stage = Stage(545, keys(u, (0, 960), (0.8, 960), (1.5, 1000)), keys(u, (0, 1.0), (0.8, 1.05), (1.6, 1.5), (2.4, 1.55)))
        inside_shot(stage, t)
    elif t >= HOUSE:
        u = t - HOUSE
        stage = Stage(keys(u, (0, 520), (1.6, 490)), keys(u, (0, 970), (1.6, 735)), keys(u, (0, 1.25), (1.6, 0.845), (8, 0.875)))
        house_shot(stage, t)
    elif HERS <= t < ONE:
        stage = Stage(720, 940, 1.1 + 0.04 * (t - HERS))
        her_shot(stage, t)
    else:
        if t < WHY:
            cam = (keys(t, (0, 460), (2, 480)), 930, keys(t, (0, 1.22), (0.55, 1.3), (0.62, 1.34), (1.9, 1.25)))
        elif t < HERS:
            cam = (keys(t, (WHY, 360), (WHY + 0.7, -30), (WHY + 1.2, -30), (HERS, 90)), 930, 1.15 + 0.025 * (t - WHY))
        elif t < TWO:
            cam = (keys(t, (ONE, 400), (8.4, 430), (9.9, 450)), 950, 1.2 + 0.02 * (t - ONE))
        elif t < THREE:
            cam = (keys(t, (TWO, 440), (TWO + 1.4, 462)), keys(t, (TWO, 950), (TWO + 1.4, 1010)), keys(t, (TWO, 1.05), (THREE, 1.07)))
        else:
            cam = (keys(t, (THREE, 430), (THREE + 1.6, 440)), 970, 0.97 + 0.008 * (t - THREE))
        if THREE + 1.7 <= t < THREE + 3.2:
            # One close look: two faces straining, and the crown grinding under the lintel.
            cam = (390, 940, 1.75 + 0.06 * (t - THREE - 1.7))
        stage = Stage(*cam)
        his_shot(stage, t)
        shake = 14 * (bump(t, 0.55, 0.3) + bump(t, 8.5, 0.25))
        if shake > 0:
            stage.c = np.roll(stage.c, int(shake * math.sin(t * 70)), axis=0)
    return np.clip(stage.c, 0, 255)


@kind(arrive="cut", sound="none", moves=True)
def doorway(ctx: Ctx, el: Element) -> None:
    """V134's picture."""
    ctx.canvas[:] = draw(ctx.f / ctx.fps)


KINDS = {"doorway": doorway}
