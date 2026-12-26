# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V97's one kind, `blindspot`: a cat and a mouse on a mantel, and an eye cut open, in cut paper.

The viewer is asked to shut the left eye and look at the cat, so the layout is the experiment: the cat's face sits at
the left, the mouse, small and on a thread spool, about 665 px to the right of its nose, which on a phone about 7 cm wide is 12 to 17 degrees
from the gaze at about 14 to 20 cm, where the right eye's blind spot is. She sits level with the cat's nose or a little
below it, as the spot does, and is small enough to fit inside it. While the viewer tries, nothing moves but the tail.
The paper shapes and their shadows are `dragon.py`'s `Stage`. The eye is drawn from above: the right eye's optic
nerve leaves on the nose side, at the left, where the picture of something on the right falls.
"""

import math
import sys
from pathlib import Path

import cv2
import numpy as np
from motionkit.elements import Ctx, Element, kind

sys.path.insert(0, str(Path(__file__).parent))
from dragon import H, W, Stage, ease, mix, oval, place, spline, spring, tube  # noqa: E402

WALL = (233, 214, 178)
WALL_DOT = (214, 188, 150)
WOOD = (128, 82, 62)
WOOD_DARK = (92, 56, 50)
HEARTH = (62, 40, 52)
BRICK = (168, 96, 78)
GINGER = (220, 136, 62)
GINGER_DARK = (176, 92, 46)
CREAM = (250, 236, 208)
PLUM = (112, 86, 118)
PLUM_LIGHT = (160, 132, 160)
BERRY = (204, 66, 112)
PINK = (232, 140, 158)
INK = (40, 26, 40)
NIGHT = (40, 30, 56)
MANTEL = 885
MOUSE = (900.0, 780.0)
LEVEL = 820.0


def span(t: float, start: float, seconds: float) -> float:
    """Eased progress of a move that starts at `start`."""
    return ease((t - start) / seconds)


def poly(stage: Stage, pairs, color, **kw) -> None:
    """A sheet with smooth sides."""
    stage.sheet(spline(pairs), color, **kw)


def room(stage: Stage, t: float) -> None:
    """The wall, its frames and clock, the hearth, and the mantel."""
    stage.sheet([(-100, -300), (W + 100, -300), (W + 100, H), (-100, H)], WALL, shadow=0, edge=0)
    for row in range(12):
        for col in range(8):
            x, y = 70 + col * 150 + (row % 2) * 75, 90 + row * 140
            # No dot near the mouse: the hole the eye leaves there must close on plain paper.
            if y < MANTEL - 40 and math.hypot(x - MOUSE[0], y - MOUSE[1]) > 260:
                stage.flat(oval(x, y, 9, 9, n=12), WALL_DOT)
    for x, y, w, h, c in ((110, -70, 200, 170, (120, 150, 150)), (350, -40, 130, 190, (168, 96, 78))):
        stage.sheet([(x, y), (x + w, y), (x + w, y + h), (x, y + h)], WOOD)
        stage.sheet([(x + 14, y + 14), (x + w - 14, y + 14), (x + w - 14, y + h - 14), (x + 14, y + h - 14)], c, shadow=0)
        stage.flat(oval(x + w / 2, y + h / 2 + 8, w * 0.2, h * 0.16), CREAM)
    stage.sheet(oval(610, 30, 92, 92), WOOD)
    stage.sheet(oval(610, 30, 74, 74), CREAM, shadow=0.2)
    for k in range(12):
        stage.flat(oval(610 + 58 * math.sin(k * math.pi / 6), 30 - 58 * math.cos(k * math.pi / 6), 5, 5, n=10), WOOD_DARK)
    stage.line([(610, 30), (610, -14)], INK, 7)
    stage.line([(610, 30), (642, 44)], INK, 9)
    stage.sheet([(0, MANTEL + 40), (W, MANTEL + 40), (W, H), (0, H)], BRICK)
    for row in range(14):
        y = MANTEL + 80 + row * 76
        stage.line([(0, y), (W, y)], (196, 130, 104), 5)
        for col in range(8):
            x = col * 165 + (row % 2) * 80
            stage.line([(x, y), (x, y + 76)], (196, 130, 104), 5)
    arch = [(170, H)] + [tuple(p) for p in oval(540, 1400, 370, 300, a0=180, a1=360)] + [(910, H)]
    stage.sheet(arch, HEARTH, drop=16)
    for i, (x, s) in enumerate(((430, 1.0), (540, 1.35), (655, 0.9))):
        flick = 1 + 0.06 * math.sin(t * 7 + i * 2)
        for k, c in ((1.0, (214, 92, 52)), (0.6, (244, 168, 66))):
            poly(stage, [(x - 55 * s * k, 1680), (x - 20 * s * k, 1590), (x, 1680 - 190 * s * k * flick), (x + 28 * s * k, 1585), (x + 55 * s * k, 1680)], c, shadow=0.2)
    stage.sheet([(380, 1670), (705, 1700), (700, 1745), (375, 1715)], WOOD_DARK)
    stage.sheet([(0, MANTEL), (W, MANTEL), (W, MANTEL + 46), (0, MANTEL + 46)], WOOD, drop=18, shadow=0.45)
    stage.sheet([(0, MANTEL + 46), (W, MANTEL + 46), (W, MANTEL + 72), (0, MANTEL + 72)], WOOD_DARK)
    # A thread spool lifts the mouse to the height of the cat's nose, where the eye's blind spot lies.
    x = MOUSE[0]
    stage.sheet([(x - 30, 846), (x + 30, 846), (x + 30, MANTEL), (x - 30, MANTEL)], (120, 150, 150), shadow=0.25, drop=5)
    for y in (842, MANTEL - 8):
        stage.sheet([(x - 42, y), (x + 42, y), (x + 42, y + 10), (x - 42, y + 10)], WOOD, shadow=0.25, drop=4)


def cat(stage: Stage, t: float, look=(1.0, 0.1), lid: float = 1.0, paw: float = 0.0) -> None:
    """The cat on the mantel, its face at the left, its tail hanging in front of the hearth."""
    swing = math.sin(t * 2.1)
    tail, _, _ = tube([(130, 850), (60, 930), (80 + 25 * swing, 1070), (150 + 95 * swing, 1180), (245 + 130 * swing, 1150 - 20 * swing)], [40, 36, 32, 28, 20])
    stage.sheet(tail, GINGER_DARK, drop=14)
    poly(stage, [(60, 885), (65, 760), (130, 660), (260, 650), (345, 740), (360, 885), (230, 900)], GINGER)
    poly(stage, [(170, 885), (190, 780), (260, 740), (320, 790), (320, 885)], CREAM, shadow=0.15)
    for dy in (0, 42, 84):
        poly(stage, [(68 - dy * 0.05, 735 + dy), (135, 750 + dy), (70, 770 + dy)], GINGER_DARK, shadow=0.1, drop=4)
    for x in (250, 322):
        poly(stage, [(x - 36, 888), (x - 26, 850), (x + 8, 844), (x + 34, 866), (x + 34, 888)], CREAM)
        stage.line([(x, 868), (x, 886)], GINGER_DARK, 4)
    hx, hy = 235, 686
    for side in (-1, 1):
        twitch = 8 * max(0.0, math.sin(t * 1.3 + side)) ** 8
        stage.sheet([(hx + side * 60, hy - 105), (hx + side * 150 + twitch, hy - 215), (hx + side * 150, hy - 40)], GINGER)
        stage.sheet([(hx + side * 82, hy - 105), (hx + side * 137 + twitch, hy - 176), (hx + side * 137, hy - 65)], PINK, shadow=0)
    poly(stage, [(hx - 160, hy + 10), (hx - 135, hy - 90), (hx, hy - 140), (hx + 135, hy - 90), (hx + 165, hy + 15), (hx + 110, hy + 105), (hx, hy + 130), (hx - 112, hy + 102)], GINGER, drop=14)
    for x, y in ((-42, -128), (0, -136), (42, -128)):
        stage.sheet([(hx + x - 13, hy + y), (hx + x + 13, hy + y), (hx + x, hy + y + 52)], GINGER_DARK, shadow=0.08, drop=3)
    for side in (-1, 1):
        ex, ey = hx + side * 66, hy - 22
        stage.sheet(oval(ex, ey, 40, 44 * max(0.06, lid)), CREAM, shadow=0.2, drop=4)
        if lid > 0.3:
            stage.flat(oval(ex + look[0] * 14, ey + look[1] * 14, 17, 30 * lid), INK)
            stage.flat(oval(ex + look[0] * 14 - 6, ey + look[1] * 14 - 12, 6, 6), (255, 255, 255))
        else:
            stage.line(oval(ex, ey - 8, 36, 16, a0=20, a1=160), INK, 6)
    poly(stage, [(hx - 62, hy + 60), (hx - 30, hy + 30), (hx, hy + 44), (hx + 30, hy + 30), (hx + 62, hy + 60), (hx + 34, hy + 96), (hx, hy + 88), (hx - 34, hy + 96)], CREAM, shadow=0.18, drop=5)
    stage.sheet([(hx - 20, hy + 36), (hx + 20, hy + 36), (hx, hy + 58)], BERRY, drop=3)
    stage.line([(hx, hy + 58), (hx, hy + 72)], INK, 4)
    for side in (-1, 1):
        stage.line(spline([(hx, hy + 72), (hx + side * 16, hy + 84), (hx + side * 34, hy + 74)], closed=False), INK, 4)
        for k in (-1, 0, 1):
            stage.line([(hx + side * 58, hy + 62 + k * 12), (hx + side * 196, hy + 52 + k * 34)], (255, 250, 236), 3)
    if paw > 0:
        end = (mix(322, 520, paw), mix(866, 846, paw))
        leg, _, _ = tube([(296, 830), (mix(318, 430, paw), mix(862, 816, paw)), end], [36, 30, 27])
        stage.sheet(leg, GINGER, drop=14)
        for k in (0.55, 0.7):
            x, y = mix(318, end[0], k), mix(838, end[1], k) - 6
            stage.line([(x - 6, y - 20), (x + 6, y + 20)], GINGER_DARK, 10)
        stage.sheet(oval(end[0] + 14, end[1] + 2, 40, 31), CREAM)


def mouse(stage: Stage, x: float, y: float, s: float, t: float, cover: float = 0.0, wave: float = 0.0, grin: float = 0.3, lift: float = 0.0) -> None:
    """The mouse, sitting up; `(x, y)` is her middle and `s` 1 is about 190 px tall."""

    def at(pairs):
        return place(pairs, (x, y - lift), sx=s, sy=s)

    breath = math.sin(t * 3) * 2
    tail, _, _ = tube([at((40, 70)), at((86, 82)), at((92, 40)), at((70, 24))], [8 * s, 7 * s, 5 * s, 3 * s])
    stage.sheet(tail, PINK, drop=5)
    stage.sheet(spline(at([(-54, 82), (-60, 20), (-30, -20 - breath), (30, -20 - breath), (60, 20), (54, 82), (0, 90)])), PLUM)
    stage.sheet(spline(at([(-28, 80), (-30, 30), (0, 8), (30, 30), (28, 80)])), PLUM_LIGHT, shadow=0.1)
    for side in (-1, 1):
        stage.sheet(at(oval(side * 30, 84, 22, 10)), PINK, drop=4)
        stage.sheet(at(oval(side * 52, -76, 34, 34)), PLUM)
        stage.sheet(at(oval(side * 52, -76, 21, 21)), PINK, shadow=0.1, drop=3)
    stage.sheet(spline(at([(-56, -46), (-40, -80), (0, -90), (40, -80), (56, -46), (28, -10), (0, 4), (-28, -10)])), PLUM)
    stage.sheet(at([(-40, -12), (40, -12), (30, 6), (-30, 6)]), BERRY, drop=3)
    stage.sheet(at([(16, 0), (38, 2), (34, 44), (18, 36)]), BERRY, drop=3)
    for side in (-1, 1):
        stage.flat(at(oval(side * 20, -50, 9, 11)), INK)
        stage.flat(at(oval(side * 20 - 3, -54, 3, 3)), (255, 255, 255))
        for k in (-1, 1):
            stage.line(at([(side * 18, -26 + k * 3), (side * 68, -30 + k * 14)]), INK, 2)
    stage.sheet(at(oval(0, -28, 10, 8)), BERRY, shadow=0.2, drop=2)
    stage.line(at(oval(0, -20, 14, 6 + 7 * grin, a0=20, a1=160)), INK, 3 * s)
    # Her left paw goes over her left eye, showing what to do; her right one waves.
    for side, up in ((1, cover), (-1, wave)):
        hand = (side * 30, 36)
        if side == 1:
            hand = mix(hand, (20.0, -50.0), up)
        else:
            hand = mix(hand, (-78.0 - 8 * math.sin(t * 11), -34.0), up)
        arm, _, _ = tube([at((side * 44, 14)), at((mix(side * 46, side * 62, up), mix(36, 4, up))), at(hand)], [11 * s, 9 * s, 8 * s])
        stage.sheet(arm, PLUM, drop=4)
        stage.sheet(at(oval(hand[0], hand[1], 14 + 5 * up * (side == 1), 13 + 5 * up * (side == 1))), PINK, drop=3)


def patch(stage: Stage, u: float, edge: float) -> None:
    """Wall paper closing over the mouse from a ring inward, as the eye fills its hole; `edge` 0 leaves no seam."""
    if u <= 0:
        return
    cx, cy, R = MOUSE[0] + 4, MOUSE[1] - 8, 150.0
    inner = R * (1 - u)
    mask = np.zeros((H, W), np.uint8)
    p = stage.pts((cx, cy))
    cv2.circle(mask, (int(p[0]), int(p[1])), int(R * stage.zoom), 255, -1, cv2.LINE_AA)
    if inner > 1:
        cv2.circle(mask, (int(p[0]), int(p[1])), int(inner * stage.zoom), 0, -1, cv2.LINE_AA)
    bare = Stage(*stage.eye, stage.zoom)
    room(bare, 0.0)
    a = mask.astype(np.float32)[..., None] / 255.0
    stage.c += (bare.c - stage.c) * a
    if edge > 0:
        if inner > 1:
            stage.line(oval(cx, cy, inner, inner, n=60), WOOD, 5, edge)


def dashed(stage: Stage, x, y, r, u: float, color=BERRY) -> None:
    """A dashed ring drawn around, as far as `u`."""
    for k in range(int(20 * u + 0.5)):
        stage.line(oval(x, y, r, r, a0=k * 18 - 90, a1=k * 18 - 90 + 11, n=8), color, 9)


def brain(stage: Stage, x: float, y: float, t: float, hand) -> None:
    """The brain on a string, with a brush whose head is at `hand`."""
    stage.line([(x, -20), (x, y - 70)], WOOD_DARK, 4)
    for dx, dy, r in ((-62, 0, 54), (-30, -38, 56), (28, -40, 58), (64, -2, 52), (26, 30, 56), (-32, 30, 54)):
        stage.sheet(oval(x + dx, y + dy, r, r), PINK, drop=10, shadow=0.25)
    for a, b in (((-70, -12), (-18, -44)), ((-6, -66), (8, -8)), ((30, -30), (80, 0)), ((-60, 30), (-10, 20)), ((20, 36), (66, 30))):
        mid = (x + (a[0] + b[0]) / 2 + 14, y + (a[1] + b[1]) / 2 - 12)
        stage.line(spline([(x + a[0], y + a[1]), mid, (x + b[0], y + b[1])], closed=False), BERRY, 7)
    for side in (-1, 1):
        stage.sheet(oval(x + side * 28, y + 2, 20, 23), CREAM, drop=3)
        stage.flat(oval(x + side * 28 + 5, y + 8, 9, 11), INK)
    stage.line(oval(x, y + 34, 18, 10, a0=20, a1=160), INK, 5)
    arm, _, _ = tube([(x + 30, y + 58), (mix(x, hand[0], 0.4) + 40, mix(y, hand[1], 0.4) + 30), (mix(x, hand[0], 0.66), mix(y, hand[1], 0.66))], [13, 10, 9])
    stage.sheet(arm, BERRY, drop=6)
    grip = (mix(x, hand[0], 0.66), mix(y, hand[1], 0.66))
    stage.line([grip, hand], WOOD, 16)
    stage.sheet(oval(hand[0], hand[1], 34, 24, turn=40), WOOD_DARK, drop=4)
    stage.sheet(oval(hand[0] - 14, hand[1] + 14, 30, 20, turn=40), WALL, drop=4)


STROKES = tuple((MOUSE[0] - 130 + 8 * (i % 2), MOUSE[1] - 130 + i * 40, MOUSE[0] + 112 - 8 * (i % 2), MOUSE[1] - 120 + i * 40) for i in range(6))


def painted(stage: Stage, u: float) -> tuple[float, float]:
    """Wall-colored brush strokes over the mouse, up to `u`, and where the brush is."""
    mask = np.zeros((H, W), np.uint8)
    done = u * len(STROKES)
    tip = STROKES[0][:2]
    for i, (x0, y0, x1, y1) in enumerate(STROKES):
        v = min(1.0, max(0.0, done - i))
        if v <= 0:
            break
        a, b = (x0, y0), (x1, y1)
        if i % 2:
            a, b = b, a
        tip = mix(a, b, v)
        p, q = stage.pts(a), stage.pts(tip)
        cv2.line(mask, (int(p[0]), int(p[1])), (int(q[0]), int(q[1])), 255, int(62 * stage.zoom), cv2.LINE_AA)
    bare = Stage(*stage.eye, stage.zoom)
    room(bare, 0.0)
    rim = cv2.dilate(mask, np.ones((7, 7), np.uint8))
    stage.c *= 1 - 0.10 * (np.clip(rim.astype(np.float32) - mask, 0, 255) / 255.0)[..., None]
    stage.c += (bare.c - stage.c) * (mask.astype(np.float32)[..., None] / 255.0)
    return tip


def mantel(t: float, at: dict) -> np.ndarray:
    """The cat and the mouse: the hook, the experiment, what happened, and the brain's answer."""
    # From just before the call to look until the viewer is told what happened, only the tail moves.
    still = at["look"] <= t < at["gone"]
    calm = at["look"] if still else t
    close = 0.0
    if t < 3.0:
        close = span(t, 0.35, 0.55) - span(t, 1.9, 0.4)
    elif at["gone"] <= t < at["the"]:
        close = span(t, at["gone"] + 1.0, 0.8)
    # The eye sits above the wall's middle, so the room hangs lower than the frame's and the cat clears the captions.
    zoom, x, y = 1.0, W / 2, LEVEL
    if t >= at["what"] - 0.2:
        u = span(t, at["what"], 3.5)
        zoom, x, y = 1.06 + 0.03 * u, mix(560.0, 556.0, u), mix(LEVEL, 800.0, u)
    elif t >= at["so"] - 0.3:
        zoom, x, y = 1.06, 560.0, LEVEL
    elif t < at["shut"]:
        u = 1 - span(t, at["shut"] - 0.5, 0.5)
        zoom, x, y = 1 + 0.06 * u, mix(W / 2, 560.0, u), LEVEL
    stage = Stage(x, y, zoom)
    room(stage, calm if still else t)
    blink = 1.0 if still else 1.0 - max(0.0, 1 - abs((t % 3.7) - 3.3) / 0.12)
    look = (1.0, 0.35)
    paw = 0.0
    wave = 0.0
    cover = 0.0
    lift = 0.0
    grin = 0.3
    if t < at["shut"]:
        wave = (1 - span(t, 0.3, 0.25)) + span(t, 2.2, 0.25)
        lift = 26 * max(0.0, math.sin(min(1.0, max(0.0, (t - 2.15) / 0.45)) * math.pi))
        grin = span(t, 2.1, 0.3)
    elif t < at["gone"]:
        cover = spring((t - at["shut"]) / 0.9) * (1 - span(t, at["look"] - 0.3, 0.3))
    if t >= at["what"]:
        paw = span(t, at["what"] + 2.4, 0.6) - 0.35 * span(t, at["what"] + 3.6, 0.5) + 0.3 * span(t, at["open"] + 0.6, 0.4)
        wave = span(t, at["what"] + 0.9, 0.3)
        grin = 1.0
        look = (mix(0.2, 1.0, span(t, at["what"] + 0.5, 0.3)), 0.35)
    elif t >= at["so"] - 0.3:
        look = (mix(1.0, 0.3, span(t, at["so"] + 1.3, 0.3)), mix(-0.6, 0.35, span(t, at["so"] + 1.3, 0.3)))
    cat(stage, calm if not still else t, look, blink, paw)
    hop = span(t, at["what"] + 0.25, 0.7) if t >= at["what"] else 0.0
    if t >= at["what"]:
        again = span(t, at["open"] + 0.35, 0.8)
        lift = 150 * math.sin(math.pi * hop) + 120 * math.sin(math.pi * again) + 14 * abs(math.sin((t - at["what"]) * 5)) * (hop >= 1) * (again in (0, 1))
    mouse(stage, *MOUSE, 0.69, calm, cover, wave, grin, lift)
    if t < at["the"]:
        patch(stage, close, 1.0 if close < 0.999 else 0.0)
    ring = span(t, at["look"] - 0.05, 0.5) * (1 - span(t, at["now"] - 0.1, 0.35))
    if ring > 0:
        dashed(stage, 235, 734, 52, ring)
    if at["gone"] <= t < at["the"]:
        dashed(stage, MOUSE[0] + 4, MOUSE[1] - 8, 162, span(t, at["gone"], 0.7))
    if at["so"] - 0.3 <= t:
        u = span(t, at["so"] + 0.45, 1.5)
        # Once she is out, the paint falls with the paper she tore through.
        tip = STROKES[-1][2:]
        if t < at["what"] + 0.25:
            tip = painted(stage, u)
        else:
            v = span(t, at["what"] + 0.25, 0.8)
            for side in (-1, 1):
                cx, cy = MOUSE[0] + side * (70 + 110 * v), MOUSE[1] - 20 + 700 * v * v
                if v < 1:
                    stage.sheet(place([(-66, -110), (62, -96), (20 * side, -30), (58, 40), (-50, 100), (-18, 10)], (cx, cy), side * 110 * v, side), WALL, drop=12)
        down = spring((t - at["so"] + 0.3) / 0.8)
        hand = mix((720.0, 560.0), tip, span(t, at["so"] + 0.2, 0.3))
        hand = mix(hand, (690.0, 610.0), span(t, at["so"] + 2.0, 0.4))
        hand = mix(hand, (700.0, 720.0), span(t, at["what"] - 0.4, 0.5))
        # It comes down farther when the longer card of the invitation arrives.
        lower = 120 * span(t, at["what"] - 0.4, 0.5)
        brain(stage, 560 + 6 * math.sin(t * 2), mix(-200.0, 500.0, down) + lower, t, (hand[0], hand[1] - (1 - down) * 500))
    return stage.c


CENTER = (540.0, 1150.0)
PUPIL = (540.0, 815.0)
SPOT_ANGLE = 150.0


def retina(angle: float, r: float = 312.0) -> tuple[float, float]:
    """A point on the back of the eye, in screen degrees: 90 is the bottom."""
    return CENTER[0] + r * math.cos(math.radians(angle)), CENTER[1] + r * math.sin(math.radians(angle))


def beam_from(angle: float) -> tuple[float, float]:
    """Where a thing must stand for its light, through the pupil, to land at `angle`."""
    bx, by = retina(angle)
    k = (PUPIL[1] - 560.0) / (by - PUPIL[1])
    return PUPIL[0] + (PUPIL[0] - bx) * k, 560.0


def eye(t: float, at: dict) -> np.ndarray:
    """The right eye from above, cut open: light catchers along the back, and the gap where the nerve leaves."""
    near = span(t, at["except"] + 0.2, 1.0)
    zoom = mix(1.14 + 0.05 * span(t, at["the"], 2.0), 1.6, near)
    stage = Stage(mix(525.0, 390.0, near), mix(845.0, 1140.0, near), zoom)
    stage.sheet([(-300, -300), (W + 300, -300), (W + 300, H + 300), (-300, H + 300)], NIGHT, shadow=0, edge=0)
    nerve, _, _ = tube([retina(SPOT_ANGLE, 270), retina(SPOT_ANGLE, 400), (80, 1430), (-80, 1640)], [52, 60, 64, 66])
    stage.sheet(nerve, (236, 184, 96), drop=18, shadow=0.5)
    stage.sheet(oval(*CENTER, 392, 392, n=90), CREAM, drop=22, shadow=0.55)
    stage.sheet(oval(540, 800, 190, 92, a0=180, a1=360), (156, 198, 204), shadow=0.2)
    stage.sheet(oval(*CENTER, 342, 342, n=90), BERRY, shadow=0.3)
    stage.sheet(oval(*CENTER, 290, 290, n=90), (96, 46, 72), shadow=0.45, drop=14)
    stage.sheet(oval(540, 830, 118, 48), (176, 220, 228), drop=8)
    for side in (-1, 1):
        stage.sheet(oval(540 + side * 165, 838, 66, 24, turn=side * 20), (110, 130, 150), drop=6)
    nerve_in, _, _ = tube([retina(SPOT_ANGLE, 284), retina(SPOT_ANGLE, 396)], [48, 54])
    stage.sheet(nerve_in, (236, 184, 96), shadow=0)
    # The mouse walks until her picture falls where no catcher is.
    slide = span(t, at["except"] - 0.1, 1.4)
    where = mix(119.0, SPOT_ANGLE, slide)
    # Light catchers: little cups all along the back, none over the nerve.
    for i, angle in enumerate(np.arange(8, 176, 7.6)):
        if abs(angle - SPOT_ANGLE) < 9:
            continue
        wake = span(t, at["the"] + 0.35 + (i % 23) * 0.05, 0.25)
        x, y = retina(angle, 314)
        hit = max(0.0, 1 - abs(angle - where) / 12) * wake
        color = mix(mix((150, 70, 104), (252, 208, 112), wake), (255, 250, 214), hit)
        color = tuple(int(c) for c in color)
        stage.sheet(oval(x, y, 24, 15, turn=angle), color, shadow=0.2, drop=4)
        if hit > 0:
            stage.glow(x, y, 46, (255, 226, 150), 0.6 * hit)
    sx, sy = retina(SPOT_ANGLE, 316)
    if t >= at["except"]:
        dashed(stage, sx, sy, 72, span(t, at["except"], 0.6), CREAM)
    mx, my = beam_from(where)
    bx, by = retina(where, 306)
    reach = span(t, at["the"] + 0.15, 0.7)
    for start, end, color in (((540.0, 560.0), retina(90.0, 306), (255, 184, 92)), ((mx, my), (bx, by), (196, 170, 255))):
        first = mix(start, PUPIL, min(1.0, reach * 2))
        stage.line([start, first], color, 9, 0.85)
        if reach > 0.5:
            stage.line([PUPIL, mix(PUPIL, end, reach * 2 - 1)], color, 9, 0.85)
    # Her picture on the back of the eye, upside down, gone on the nerve.
    out = span(t, at["except"] + 0.95, 0.35)
    if reach >= 1 and out < 1:
        px, py = retina(where, 248)
        s = 0.5 * (1 - out)
        mouse(stage, px, py, -s, t, grin=0.0)
    # Cat and mouse outside the eye, small.
    stage.sheet([(300, 612), (880, 612), (880, 630), (300, 630)], WOOD)
    poly(stage, [(450, 610), (455, 560), (500, 540), (545, 560), (550, 610)], GINGER)
    for side in (-1, 1):
        stage.sheet([(500 + side * 14, 500), (500 + side * 44, 468), (500 + side * 46, 525)], GINGER)
    stage.sheet(oval(500, 525, 50, 42), GINGER)
    for side in (-1, 1):
        stage.flat(oval(500 + side * 18, 520, 8, 10), INK)
    mouse(stage, mx + 4, 568, 0.55, t, wave=1.0 - out, grin=1.0 - out)
    if t >= at["except"] + 1.5:
        stage.glow(sx, sy, 70, (130, 90, 200), 0.25 + 0.1 * math.sin(t * 5))
    return stage.c


def draw(t: float, at: dict) -> np.ndarray:
    """The whole picture at `t` seconds; the eye slides in as a sheet and out again."""
    into, out = at["the"] - 0.25, at["so"] - 0.35
    if into <= t < into + 0.4 or out <= t < out + 0.4:
        entering = t < out
        u = span(t, into if entering else out, 0.4)
        a, b = (mantel(t, at), eye(t, at)) if entering else (eye(t, at), mantel(t, at))
        cut = int(H * (1 - u))
        frame = a.copy()
        if cut < H:
            frame[max(0, cut - 40) : cut] *= np.linspace(1.0, 0.55, cut - max(0, cut - 40), dtype=np.float32)[:, None, None]
            frame[cut:] = b[: H - cut]
    elif into < t < out:
        frame = eye(t, at)
    else:
        frame = mantel(t, at)
    return np.clip(frame, 0, 255)


@kind(arrive="cut", sound="none", moves=True)
def blindspot(ctx: Ctx, el: Element) -> None:
    """V97's picture. Field: `cues`, the named moments as word cues."""
    at = {name: ctx.cue(value) / ctx.fps for name, value in el.get("cues").items()}
    ctx.canvas[:] = draw(ctx.f / ctx.fps, at)


KINDS = {"blindspot": blindspot}
