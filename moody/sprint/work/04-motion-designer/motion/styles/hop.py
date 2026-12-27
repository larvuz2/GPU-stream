# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V120's one kind, `shorthop`: a passenger settles in for a long flight on a very short one, in cut paper.

Two pictures run at once. Above, the cabin: the passenger does all that one does on a long flight, while the island in
the window grows each time the next thing is ready. Below, the map: a tiny plane on a line far too short for its label.
The sandwich is just free of its paper when the wheels touch. While the flight is named, a slipper drops into the map's sea and leaves a striped sock behind. Then the plane turns round, and they touch again before
the first bite. The islands are a sketch, not to scale, and the plane carries no livery. The paper shapes are
`dragon.py`'s `Stage`; the lettering is `cleo.py`'s.
"""

import math
import sys
from pathlib import Path

import numpy as np
from motionkit.elements import Ctx, Element, kind

sys.path.insert(0, str(Path(__file__).parent))
from cleo import tag  # noqa: E402
from dragon import Stage, ease, mix, oval, spline, spring, tube  # noqa: E402

CREAM, INK, RED, GOLD = (248, 236, 208), (42, 30, 46), (220, 70, 52), (240, 184, 62)
WALL, WALL_DARK, SEAT, SEAT_DARK = (112, 72, 108), (84, 52, 86), (222, 160, 60), (182, 122, 48)
SKIN, SKIN_DARK, HAIR, CARDI, CARDI_DARK = (232, 172, 132), (182, 112, 88), (92, 52, 40), (58, 128, 126), (40, 96, 98)
SEA, SEA_DARK, SKY, MOSS, MOSS_DARK = (40, 112, 138), (30, 88, 114), (150, 204, 224), (122, 160, 86), (88, 124, 66)
WHITE, PINK, BREAD, CRUST, LEAF = (252, 248, 238), (232, 148, 150), (240, 206, 140), (176, 112, 58), (116, 172, 74)
WEST, PAPA = (290.0, 1452.0), (790.0, 1300.0)


def span(t: float, start: float, seconds: float) -> float:
    """Eased progress of a move that starts at `start`."""
    return ease((t - start) / seconds)


def box(stage: Stage, x0, y0, x1, y1, color, r=30.0, **kw) -> None:
    """A round-cornered rectangle of paper."""
    pts = []
    for cx, cy, a in ((x1 - r, y0 + r, -90), (x1 - r, y1 - r, 0), (x0 + r, y1 - r, 90), (x0 + r, y0 + r, 180)):
        pts.extend(oval(cx, cy, r, r, a0=a, a1=a + 90, n=10))
    stage.sheet(pts, color, **kw)


class Parts(list):
    """Several polygons that are cut as one piece of paper."""


class Cabin(Stage):
    """A stage whose sheets may be `Parts`: their union, where one outline crossing itself would leave holes."""

    def _mask(self, polys, pad: int):
        return super()._mask([q for p in polys for q in (p if isinstance(p, Parts) else [p])], pad)


def sleeve(stage: Stage, joints, radii) -> None:
    """A bending arm in one piece: a disk at every point of its spine, and the strip between each two."""
    _, spine, n = tube(joints, radii)
    r = np.interp(np.linspace(0, 1, len(spine)), np.linspace(0, 1, len(radii)), radii)
    parts = Parts(oval(x, y, w, w, n=20) for (x, y), w in zip(spine, r))
    for i in range(len(spine) - 1):
        a, b = n[i] * r[i], n[i + 1] * r[i + 1]
        parts.append(np.array((spine[i] + a, spine[i + 1] + b, spine[i + 1] - b, spine[i] - a)))
    stage.sheet(parts, CARDI, drop=9)


def island(stage: Stage, x: float, y: float, s: float, house: bool = True) -> None:
    """A low green island with a shore, and a house."""
    shore = [(-125, 8), (-80, -34), (-20, -28), (30, -52), (100, -24), (130, 10), (70, 42), (-10, 34), (-80, 44)]
    stage.sheet(spline([(x + a * s * 1.1, y + b * s * 1.1 + 6 * s) for a, b in shore]), (226, 204, 150), drop=8)
    stage.sheet(spline([(x + a * s, y + b * s) for a, b in shore]), MOSS, drop=6)
    if house and s > 0.3:
        stage.sheet([(x + 20 * s, y - 12 * s), (x + 62 * s, y - 12 * s), (x + 62 * s, y + 14 * s), (x + 20 * s, y + 14 * s)], CREAM, drop=4)
        stage.sheet([(x + 14 * s, y - 12 * s), (x + 41 * s, y - 36 * s), (x + 68 * s, y - 12 * s)], RED, drop=3)


def plane(stage: Stage, x: float, y: float, s: float, face: float, tilt: float, t: float) -> None:
    """A small high-wing propeller plane seen from the side, without any livery."""
    ca, sa = math.cos(tilt), math.sin(tilt)

    def at(p):
        return [(x + s * face * (a * ca - b * sa), y + s * (a * sa + b * ca)) for a, b in p]

    stage.sheet(at([(-70, -8), (-92, -50), (-62, -50), (-38, -10)]), RED, drop=4)
    stage.sheet(spline(at([(-80, -8), (-20, -24), (48, -20), (76, 0), (50, 18), (-30, 18), (-80, 4)])), WHITE, drop=8)
    for k in (-18, 10, 38):
        stage.flat(at(oval(k, -6, 8, 8, n=12)), SEA_DARK)
    stage.sheet(at([(-34, -34), (34, -34), (40, -22), (-30, -22)]), RED, drop=4)
    stage.line(at([(-6, -24), (-6, -14)]), INK, 5 * s)
    for wx in (-16, 34):
        stage.line(at([(wx, 16), (wx, 28)]), INK, 5 * s)
        stage.flat(at(oval(wx, 32, 9, 9, n=12)), INK)
    stage.sheet(at(oval(80, 0, 7, 7 + 30 * abs(math.sin(t * 31)), n=20)), (200, 210, 220), alpha=0.85, drop=2)


def flight(t: float, at: dict) -> tuple[float, float]:
    """Where the plane is from Westray (0) to Papa Westray (1), and the way it faces."""
    if t < at["luckily"]:
        return ease((t - 0.1) / (at["landed"] - 0.1)), 1.0
    return 1 - ease((t - at["back"] + 0.4) / (at["open"] - at["back"] + 0.4)), -1.0


def map_below(stage: Stage, t: float, at: dict) -> None:
    """The sea, the two islands, the short way between them, and the plane on it."""
    box(stage, 40, 1150, 1040, 1800, SEA, 46, drop=18)
    for i in range(16):
        x, y = 90 + (i * 263) % 880, 1180 + (i * 149) % 560
        w = 26 + 8 * math.sin(t * 2 + i)
        stage.line(spline([(x - w, y), (x, y - 8), (x + w, y)], closed=False), SKY, 5, 0.5)
    island(stage, WEST[0] - 40, WEST[1] + 46, 1.45)
    island(stage, PAPA[0] + 40, PAPA[1] + 8, 0.95)
    for k in range(13):
        a, b = k / 13, (k + 0.55) / 13
        stage.line([(mix(WEST[0], PAPA[0], a), mix(WEST[1], PAPA[1], a)), (mix(WEST[0], PAPA[0], b), mix(WEST[1], PAPA[1], b))], CREAM, 8)
    for x, y, name, cue_name in ((270, 1532, "Westray", "westray"), (806, 1392, "Papa Westray", "papa")):
        said = span(t, at[cue_name], 0.25) * (1 - span(t, at[cue_name] + 0.8, 0.25))
        tag(stage, x, y, name, 40 * (1 + 0.3 * said))
    grow = 1 + 0.35 * span(t, at["shortest"], 0.3) * (1 - span(t, at["luckily"] - 0.3, 0.3))
    tag(stage, 530, 1472, "1.7 miles", 40 * grow, 1.0, GOLD)
    tag(stage, 850, 1508, "not to scale", 24, 1.0, SEA_DARK, CREAM)
    p, face = flight(t, at)
    x, y = mix(WEST[0], PAPA[0], p), mix(WEST[1], PAPA[1], p)
    lift = 70 * math.sin(math.pi * min(1.0, max(0.0, p)))
    stage.flat(oval(x, y + 10, 46, 12), SEA_DARK, 0.7)
    plane(stage, x, y - 26 - lift, 0.9, face, -0.29 * face, t)


def sock(stage: Stage, t: float, at: dict) -> None:
    """The bare foot the slipper left, in a striped sock, wiggling."""
    if t < at["orkney"]:
        return
    x, y = 816 + 9 * math.sin(t * 9) * (1 - span(t, at["did"], 0.4)), 1088
    foot = [(x - 34, y - 62), (x + 14, y - 66), (x + 20, y - 18), (x + 56, y - 8), (x + 82, y + 14), (x + 70, y + 40), (x + 24, y + 46), (x - 24, y + 40), (x - 40, y + 12)]
    stage.sheet(spline(foot, steps=6), CREAM, drop=8)
    for dy in (-46, -26, -6):
        stage.line([(x - 34, y + dy), (x + 17, y + dy - 4)], RED, 10)
    stage.sheet(oval(x + 68, y + 18, 17, 22, turn=-20), RED, drop=2)
    stage.sheet(oval(x - 16, y + 28, 21, 15, turn=20), RED, drop=2)


def dropped(stage: Stage, t: float, at: dict) -> None:
    """The slipper that falls past the map's edge into the sea, splashes, and floats there to the end."""
    u = (t - at["orkney"]) / 0.75
    if u < 0:
        return
    if u < 1:
        slipper(stage, mix(826.0, 900.0, u), mix(1100.0, 1650.0, u * u) - 130 * math.sin(math.pi * u), 1)
        return
    v = t - at["orkney"] - 0.75
    x, y = 900, 1650 + 6 * math.sin(v * 3)
    for k in range(3):
        w = v * 1.6 - k * 0.25
        if 0 <= w < 1:
            stage.line(oval(x, 1672, 40 + 110 * w, 14 + 34 * w), WHITE, 7, 1 - w)
    if v < 0.45:
        for k in range(-3, 4):
            stage.flat(oval(x + k * 120 * v, y - (330 - 30 * abs(k)) * v + 700 * v * v, 9, 12, n=12), SKY)
    slipper(stage, x, y, 1)
    stage.line(spline([(x - 66, y + 30), (x - 22, y + 22), (x + 22, y + 34), (x + 66, y + 26)], closed=False), SEA, 16)


def window(stage: Stage, t: float, at: dict) -> None:
    """The cabin's window: sky, sea, and the island ahead, nearer each time it is looked at."""
    box(stage, 66, 560, 384, 960, CREAM, 130, drop=14)
    box(stage, 88, 582, 362, 938, SKY, 112, drop=2, shadow=0)
    stage.sheet([(88, 790), (362, 790), (362, 850), (330, 915), (260, 938), (190, 938), (120, 915), (88, 850)], SEA, shadow=0, drop=2)
    for k in range(3):
        x = 120 + (k * 97 - t * 60) % 210
        stage.line([(x, 850 + 24 * k), (x + 30, 850 + 24 * k)], SKY, 5, 0.6)
    p, face = flight(t, at)
    near = p if face > 0 else 1 - p
    island(stage, 228, 800 + 46 * near, 0.16 + 0.82 * near**1.5, house=True)
    x = 100 + (t * 90) % 250
    stage.flat(oval(x * 0.6 + 80, 650, 40, 15), WHITE, 0.9)


def slipper(stage: Stage, x: float, y: float, side: float) -> None:
    """A fluffy slipper with two long ears."""
    for dx, turn in ((-13, -16), (15, 14)):
        stage.sheet(oval(x + dx, y - 46, 12, 34, turn=turn), PINK, drop=4)
    stage.sheet(oval(x, y, 56, 34), PINK, drop=8)
    for dx in (-13, 15):
        stage.flat(oval(x + dx, y - 6, 6, 7, n=10), INK)
    stage.flat(oval(x + side * 1, y + 9, 9, 6, n=10), RED)


def sandwich(stage: Stage, x: float, y: float, s: float, wraps: int) -> None:
    """A tall sandwich in as many papers as are left on it."""

    def at(p):
        return [(x + s * a, y + s * b) for a, b in p]

    stage.sheet(at([(-78, 30), (78, 30), (66, 56), (-66, 56)]), BREAD, drop=7)
    stage.sheet(at([(-84, 14), (-44, 34), (0, 18), (44, 36), (84, 14), (80, 32), (-80, 32)]), LEAF, drop=4)
    stage.sheet(at([(-80, 2), (80, 2), (76, 22), (-76, 22)]), RED, drop=4)
    stage.sheet(at([(-78, -10), (82, -10), (40, 16), (20, 4)]), GOLD, drop=4)
    stage.sheet(spline(at([(-78, -4), (-72, -40), (0, -62), (72, -40), (78, -4), (0, -8)]), steps=6), BREAD, drop=7)
    stage.line(spline(at([(-68, -38), (0, -60), (68, -38)]), closed=False), CRUST, 8 * s)
    for k in range(wraps):
        g = 8 + 9 * k
        color = (CREAM, (168, 214, 224), WHITE, PINK)[k % 4]
        stage.sheet(at([(-84 - g, -54 - g), (84 + g, -48 - g), (80 + g, 58 + g * 0.6), (-86 - g, 52 + g * 0.6)]), color, drop=7)
    if wraps:
        g = 8 + 9 * (wraps - 1)
        stage.line(at([(0, -54 - g), (0, 56 + g * 0.6)]), RED, 9 * s)
        stage.line(at([(-84 - g, 4), (82 + g, 4)]), RED, 9 * s)
        for side in (-1, 1):
            stage.sheet(at(oval(side * 24, -58 - g, 24, 13, turn=side * 25)), RED, drop=3)


def peeled(stage: Stage, t: float, start: float, k: int) -> None:
    """A paper that has been pulled off, tumbling away."""
    u = (t - start) / 0.9
    if not 0 <= u < 1:
        return
    x, y = 640 + (260 if k % 2 else -200) * u, 950 - 260 * u + 560 * u * u
    a = u * 7 * (1 if k % 2 else -1)
    c, s = math.cos(a), math.sin(a)
    color = (CREAM, (168, 214, 224), WHITE, PINK)[k % 4]
    stage.sheet([(x + c * p - s * q, y + s * p + c * q) for p, q in ((-72, -46), (68, -52), (56, 50), (-66, 40))], color, alpha=1 - u * u, drop=6)


def passenger(stage: Stage, t: float, at: dict) -> None:
    """The seat and the passenger: mask, pillow, slippers, and the sandwich in their hands."""
    hit = max(0.0, 1 - (t - at["landed"]) / 0.6) if t >= at["landed"] else 0.0
    hit2 = max(0.0, 1 - (t - at["open"]) / 0.6) if t >= at["open"] else 0.0
    bump = (hit + hit2) * 26 * math.sin(t * 34)
    x, y = 650.0, 800 + bump + 4 * math.sin(t * 2.2)
    box(stage, 440, 620 + bump * 0.4, 880, 1180, SEAT, 90, drop=20)
    box(stage, 530, 640 + bump * 0.4, 790, 760, SEAT_DARK, 50, drop=6)
    stage.sheet(spline([(x - 150, y + 330), (x - 130, y + 130), (x - 60, y + 66), (x + 60, y + 66), (x + 130, y + 130), (x + 150, y + 330)]), CARDI, drop=14)
    stage.line([(x, y + 90), (x, y + 300)], CARDI_DARK, 8)
    for k in (130, 190, 250):
        stage.flat(oval(x + 18, y + k, 11, 11, n=14), GOLD)
    for side in (-1, 1):
        stage.sheet(oval(x + side * 122, y - 20, 24, 34), SKIN, drop=7)
    stage.sheet(spline([(x - 116, y - 60), (x - 80, y - 122), (x, y - 140), (x + 80, y - 122), (x + 116, y - 60), (x + 108, y + 40), (x + 60, y + 92), (x, y + 104), (x - 60, y + 92), (x - 108, y + 40)]), SKIN, drop=12)
    for dx, lean in ((-28, -26), (0, 2), (30, 30)):
        stage.line(spline([(x + dx, y - 134), (x + dx + lean * 0.3, y - 176), (x + dx + lean, y - 190 + 4 * math.sin(t * 6 + dx))], closed=False), HAIR, 10)
    shock = hit > 0.05 or hit2 > 0.05 or at["landed"] <= t < at["luckily"]
    holding = t >= at["now"]
    look = 1.0 if holding and not shock else 0.0
    blink = 0.12 if (t % 2.9) > 2.78 else 1.0
    glance = span(t, at["orkney"], 0.3) * (1 - span(t, at["orkney"] + 1.8, 0.3))
    for side in (-1, 1):
        ex, ey = x + side * 46, y - 34
        stage.sheet(oval(ex, ey, 29 if shock else 25, (34 if shock else 27) * blink), WHITE, drop=3)
        stage.flat(oval(ex - side * 3 + 13 * glance, ey + 11 * max(look, glance), 9 if shock else 12, (9 if shock else 13) * blink, n=16), INK)
        stage.line(spline([(ex - 26, ey - 46 - 12 * shock), (ex, ey - 54 - 14 * shock), (ex + 26, ey - 46 - 12 * shock)], closed=False), HAIR, 9)
        stage.flat(oval(x + side * 76, y + 30, 22, 13), PINK, 0.6)
    stage.sheet(spline([(x - 6, y - 36), (x + 18, y + 10), (x + 36, y + 30), (x + 8, y + 44), (x - 18, y + 30)]), (222, 150, 116), drop=6)
    biting = (at["landed"] - 0.5 <= t < at["luckily"]) or t >= at["open"] - 0.5
    if biting:
        stage.flat(oval(x + 4, y + 72, 30, 24), (116, 42, 52))
        stage.flat(oval(x + 4, y + 86, 18, 8), PINK)
    else:
        stage.line(spline([(x - 28, y + 64), (x + 4, y + 82), (x + 34, y + 62)], closed=False), (150, 56, 60), 9)
    # The mask: on the forehead, pulled down at take-off, pushed up again for the sandwich.
    down = span(t, 0.35, 0.35) * (1 - span(t, at["now"] - 0.1, 0.3))
    my = mix(y - 108, y - 34, down)
    stage.line([(x - 116, my - 6), (x + 116, my - 6)], INK, 8)
    for side in (-1, 1):
        stage.sheet(oval(x + side * 48, my, 50, 34, turn=side * 6), (72, 62, 128), drop=8)
        stage.line(oval(x + side * 48, my - 6, 26, 14, a0=30, a1=150), CREAM, 6)
    # The pillow round the neck.
    worn = spring((t - at["pillow"] + 0.15) / 0.5)
    if t >= at["pillow"] - 0.15:
        py = y + 112 - 420 * (1 - min(1.1, worn))
        # Two fat halves that meet behind the neck and end, rounded and apart, under the chin.
        for side in (-1, 1):
            half = [(x + side * 122, py - 92), (x + side * 134, py - 30), (x + side * 100, py + 24), (x + side * 44, py + 36)]
            roll, _, _ = tube(half, (26, 40, 44, 36))
            stage.sheet(roll, (108, 152, 214), drop=12)
            stage.sheet(oval(x + side * 44, py + 36, 36, 36), (108, 152, 214), shadow=0.1, drop=3)
            stage.line(spline(half, closed=False), (178, 206, 244), 7)
    # The slippers, up on the seat's edge.
    if t >= at["slippers"] - 0.15:
        u = spring((t - at["slippers"] + 0.15) / 0.5)
        for side in (-1, 1):
            if side < 0 or t < at["orkney"]:
                # Before it drops, the right one rocks on the seat's edge.
                rock = 14 * math.sin(t * 26) * span(t, at["orkney"] - 0.6, 0.3)
                slipper(stage, x + side * 176 + rock * (side > 0), 1100 + bump + 240 * (1 - min(1.1, u)), side)
    start = at["sandwich"] - 0.2
    peel = [mix(start + 0.55, at["landed"] - 0.12, k / 3) for k in range(4)]
    if holding:
        u = spring((t - at["now"]) / 0.6)
        eat = span(t, at["open"] - 0.6, 0.45)
        sy = y + 232 - 112 * eat + 400 * (1 - min(1.0, u)) - 44 * (hit + hit2) * abs(math.sin(t * 20))
        wraps = sum(t < p for p in peel)
        sandwich(stage, x, sy, 1.0, wraps)
        for side in (-1, 1):
            sleeve(stage, [(x + side * 128, y + 140), (x + side * 178, max(sy + 66, y + 222)), (x + side * 92, sy + 22)], (36, 30, 24))
            stage.sheet(oval(x + side * 86, sy + 18, 27, 31, turn=side * 20), SKIN, drop=7)
        for k, p in enumerate(peel):
            peeled(stage, t, p, k)
    else:
        for side in (-1, 1):
            # One arm a side: it lets go of the mask and folds down to rest.
            up = 1 - span(t, 0.7, 0.4)
            hx, hy = mix(x + side * 36, x + side * 118, up), mix(y + 250, y - 40 + 70 * down, up)
            sleeve(stage, [(x + side * 118, y + 140), mix((x + side * 140, y + 250), (x + side * 176, y + 90), up), (hx, hy)], (36, 30, 23))
            stage.sheet(oval(hx, hy, 25, 28), SKIN, drop=7)


def camera(t: float, at: dict) -> tuple[float, float, float]:
    """The zoom and the point in the middle of the screen."""
    whole = (1.0, 540, 960)
    keys = ((0.0, (1.1, 520, 900)), (1.4, whole), (at["sandwich"] - 0.2, (1.2, 510, 900)), (at["landed"] - 0.2, (1.03, 535, 890)),
            (at["westray"] - 0.15, (1.03, 540, 900)), (at["shortest"] - 0.2, (1.08, 540, 920)), (at["luckily"] - 0.2, whole),
            (at["did"] + 0.3, (1.12, 570, 910)), (at["ask"] + 0.6, whole))
    zoom, x, y = keys[0][1]
    for when, goal in keys[1:]:
        u = span(t, when, 0.55)
        zoom, x, y = (mix(p, q, u) for p, q in zip((zoom, x, y), goal))
    return zoom, x, y


def draw(t: float, at: dict) -> np.ndarray:
    """The whole picture at `t` seconds."""
    stage = Cabin()
    zoom, ex, ey = camera(t, at)
    stage.zoom, stage.eye = zoom, np.array((ex, ey))
    stage.sheet([(-600, -600), (1700, -600), (1700, 2600), (-600, 2600)], WALL, shadow=0, edge=0)
    for x in range(-300, 1500, 190):
        stage.line([(x, -300), (x, 2200)], WALL_DARK, 10, 0.55)
    stage.sheet([(-600, 500), (1700, 500), (1700, 530), (-600, 530)], WALL_DARK, drop=8)
    window(stage, t, at)
    passenger(stage, t, at)
    sock(stage, t, at)
    map_below(stage, t, at)
    dropped(stage, t, at)
    if t >= at["open"] - 0.1:
        u = spring((t - at["open"] + 0.1) / 0.5)
        tag(stage, 235, 1060, "moody.tools", 48 * min(1.08, max(0.1, u)), min(1.0, u * 2), INK, CREAM)
    return np.clip(stage.c, 0, 255)


@kind(arrive="cut", sound="none", moves=True)
def shorthop(ctx: Ctx, el: Element) -> None:
    """V120's picture. Field: `cues`, the named moments as word cues."""
    at = {name: ctx.cue(value) / ctx.fps for name, value in el.get("cues").items()}
    ctx.canvas[:] = draw(ctx.f / ctx.fps, at)


KINDS = {"shorthop": shorthop}
