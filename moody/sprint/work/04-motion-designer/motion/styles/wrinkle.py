# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V123's one kind, `soak`: a bather, their hand, and the crew inside one fingertip, in cut paper, drawn every frame.

The paper is V87's (`Stage`, loaded from `dragon.py` beside this file). There are three sets: the hand close up,
the bath (with a glass front while the message runs to the hand under water and while the hand
comes out), and the inside of a fingertip, where the blood vessels stand as the poles that hold the skin up and the
crew, a picture of the nerves, cinches them. `draw` chooses the set from the moments on the voice (the `cues`
field); a change of set opens as a growing circle of paper.
"""

import importlib.util
import math
from pathlib import Path

import cv2
import numpy as np
from motionkit.elements import Ctx, Element, kind

_SPEC = importlib.util.spec_from_file_location("v87_paper", Path(__file__).with_name("dragon.py"))
_P = importlib.util.module_from_spec(_SPEC)
_SPEC.loader.exec_module(_P)
Stage, ease, spring, mix, spline, tube, oval, place, grain = (
    _P.Stage, _P.ease, _P.spring, _P.mix, _P.spline, _P.tube, _P.oval, _P.place, _P.grain,
)

W, H = 1080, 1920
TEAL = (38, 98, 112)
TEAL_DARK = (24, 62, 82)
CREAM = (246, 238, 220)
TUB = (232, 222, 206)
WATER = (92, 168, 180)
SKIN = (232, 162, 122)
SKIN_SHADE = (184, 104, 98)
SKIN_LIT = (250, 196, 158)
SKIN_FOLD = (204, 128, 108)
RED = (190, 58, 76)
RED_LIT = (228, 108, 112)
FLESH = (112, 48, 70)
MUSTARD = (236, 178, 48)
ROPE = (232, 192, 112)
HAIR = (80, 42, 52)
INK = (44, 28, 46)
WHITE = (252, 250, 244)

FINGERS = (
    ((-102, -262), -9.0, 250, 43),
    ((-32, -285), -2.0, 286, 44),
    ((42, -280), 5.0, 262, 42),
    ((108, -248), 14.0, 200, 36),
    ((-112, -96), -52.0, 214, 50),
)
"""Base, lean in degrees from upright, length, and radius of the four fingers and the thumb, from the wrist."""


def union(stage: Stage, polys, color, shadow: float = 0.3, drop: int = 10, edge: float = 0.2) -> None:
    """Several polygons as one sheet of paper, so no seam shows where they overlap."""
    m, box = stage._mask(polys, 3 * drop + 6)
    if m is None:
        return
    under = stage.c[box]
    if shadow > 0:
        moved = cv2.warpAffine(m, np.float32([[1, 0, drop * 0.5], [0, 1, drop]]), (m.shape[1], m.shape[0]))
        under *= 1.0 - shadow * cv2.GaussianBlur(moved, (0, 0), drop * 0.55 + 0.5)[..., None]
    face = np.array(color, np.float32) * grain()[box]
    if edge > 0:
        lit = np.clip(m - cv2.warpAffine(m, np.float32([[1, 0, 3], [0, 1, 5]]), (m.shape[1], m.shape[0])), 0, 1)[..., None]
        face = face + (255.0 - face) * lit * edge
    under += (face - under) * m[..., None]


def finger_line(index: int, wiggle: float, t: float):
    """The three joints of a finger in hand coordinates, and its direction at the tip."""
    base, lean, length, _ = FINGERS[index]
    bend = wiggle * 11 * math.sin(t * 9 + index * 1.7)
    a, b = math.radians(lean), math.radians(lean + bend)
    mid = (base[0] + math.sin(a) * length * 0.55, base[1] - math.cos(a) * length * 0.55)
    tip = (mid[0] + math.sin(b) * length * 0.45, mid[1] - math.cos(b) * length * 0.45)
    return base, mid, tip, lean + bend


def hand(stage: Stage, wrist, size: float, t: float, wrinkle: float, faces: float = 0.0, wiggle: float = 0.0, reach: float = 520.0,
         angle: float = 0.0, arm_path=None) -> list:
    """An open hand, palm forward, fingers up, turned `angle` degrees clockwise about the wrist.

    The arm runs straight down for `reach`, or along `arm_path` (stage points from the shoulder to the wrist).
    Returns the five fingertips on the stage.
    """

    def at(pairs):
        return place(pairs, wrist, angle, size, size)

    palm = spline([(-96, 30), (-132, -90), (-146, -240), (-100, -292), (10, -310), (132, -268), (146, -170), (112, -40), (92, 30)])
    web = spline([(-132, -168), (-104, -190), (-70, -60), (-88, 24), (-116, -20)])
    polys, lines = [at(palm), at(web)], []
    for i, (_, _, _, r) in enumerate(FINGERS):
        base, mid, tip, lean = finger_line(i, wiggle, t)
        outline, _, _ = tube([base, mid, tip], [r * 1.08, r * 0.9, r * 0.96, r * 0.86])
        polys += [at(outline), at(oval(tip[0], tip[1], r * 0.86, r * 0.86))]
        lines.append((base, mid, tip, lean, r))
    if arm_path is None:
        arm = at(tube([(0, -40), (6, 200), (26, reach)], [94, 90, 132])[0])
    else:
        arm = tube([*arm_path, tuple(at([(0, -40)])[0])], [128 * size, 98 * size, 92 * size])[0]
    union(stage, [*polys, arm], SKIN)
    stage.sheet(at(spline([(-118, -70), (-120, -180), (-66, -200), (-30, -120), (-50, -30)])), SKIN_LIT, 0.0, 1, 0.0, 0.25)
    for arc in ([(-60, -40), (-96, -140), (-70, -228)], [(-112, -222), (-20, -205), (110, -222)], [(-70, 14), (10, 24), (80, 12)]):
        stage.line(at(spline(arc, closed=False)), SKIN_SHADE, 5 * size, 0.55)
    tips = []
    for i, (base, mid, tip, lean, r) in enumerate(lines):
        stage.line(at(place([(-r * 0.62, 0), (0, 5), (r * 0.62, 0)], mid, lean)), SKIN_SHADE, 4.5 * size, 0.6)
        if i < 4:
            stage.line(at(place([(-r * 0.7, 0), (0, 7), (r * 0.7, 0)], base, lean)), SKIN_SHADE, 4.5 * size, 0.5)
        if wrinkle > 0.01:
            for k, (x, top, low) in enumerate(((-0.5, -0.25, 1.1), (-0.17, -0.62, 0.8), (0.19, -0.45, 1.45), (0.52, -0.2, 0.9))):
                y = np.linspace(top * r, low * r, 16)
                wave = x * r + np.sin(y * 0.07 + k * 1.9 + i) * r * 0.04 - x * r * 0.35 * np.clip(-y / r, 0, 1) ** 2
                groove = at(place(np.stack([wave, y], 1), tip, lean))
                # A fold, not a stroke: a wide soft valley, its narrow crease, and the lit ridge beside it.
                depth = min(1.0, wrinkle) * (1 - 0.45 * faces)
                stage.line(groove, SKIN_FOLD, 12 * wrinkle * size, 0.45 * depth)
                stage.line(groove[2:-2], SKIN_SHADE, (1.5 + 2.5 * wrinkle) * size, 0.75 * depth)
                stage.line(groove[2:-2] + (8 * size, 0), SKIN_LIT, 5 * wrinkle * size, 0.75 * depth)
        if faces > 0.01:
            old_face(stage, at(place([(0, r * 0.35)], tip, lean))[0], r * size, t + i * 0.63, faces)
        tips.append(at([tip])[0])
    return tips


def old_face(stage: Stage, c, r: float, t: float, alpha: float) -> None:
    """A tiny old man on a fingertip: white brows, blinking eyes, and a drooping mustache."""
    x, y = c
    for k in (0, 1):
        brow = y - r * (0.86 + 0.24 * k)
        stage.line(spline([(x - r * 0.45, brow + 4), (x, brow - r * 0.08), (x + r * 0.45, brow + 4)], closed=False), SKIN_SHADE, r * 0.09, alpha)
    blink = 0.15 if (t % 1.9) < 0.14 else 1.0
    frown = max(0.0, math.sin(t * 4.3)) * r * 0.14
    chew = math.sin(t * 9.0) * r * 0.1 * max(0.0, math.sin(t * 2.7))
    for s in (-1, 1):
        stage.flat(oval(x + s * r * 0.33, y - r * 0.22, r * 0.14, r * 0.16 * blink + 1), INK, alpha)
        stage.line([(x + s * r * 0.12, y - r * 0.5 + frown), (x + s * r * 0.34, y - r * 0.62), (x + s * r * 0.6, y - r * 0.44 - frown)], WHITE, r * 0.17, alpha)
        stage.flat(spline([(x, y + r * 0.17), (x + s * r * 0.34, y + r * 0.12 - chew), (x + s * r * 0.74, y + r * 0.56 + s * chew), (x + s * r * 0.36, y + r * 0.42), (x + s * r * 0.08, y + r * 0.42 + chew)]), WHITE, alpha)
    stage.flat(oval(x, y + r * 0.04, r * 0.16, r * 0.2), SKIN_SHADE, alpha)


def tiles(stage: Stage, t: float) -> None:
    """The bathroom wall: teal tiles, a warm lamp's light from the upper left, a few drops running."""
    stage.c[:] = TEAL_DARK
    rng = np.random.default_rng(123)
    for row in range(-2, 17):
        for col in range(-2, 9):
            x, y = col * 180 + (row % 2) * 90, row * 140
            shade = rng.uniform(0.9, 1.08)
            stage.sheet([(x + 4, y + 4), (x + 174, y + 4), (x + 174, y + 134), (x + 4, y + 134)], tuple(v * shade for v in TEAL), 0.0, 1, 0.12)
    stage.glow(80, 420, 620, (255, 196, 128), 0.38)
    for x, y0, speed in ((214, 500, 26), (872, 300, 18), (940, 900, 33)):
        y = y0 + (t * speed) % 500
        stage.line([(x, y - 34), (x, y)], (150, 205, 214), 4, 0.5)
        stage.flat(oval(x, y + 3, 7, 10), (190, 228, 232), 0.9)


def foam(stage: Stage, x0: float, x1: float, y: float, t: float, seed: int, r0: float = 62) -> None:
    """A bank of bath foam: overlapping paper rounds that breathe."""
    rng = np.random.default_rng(seed)
    for row, dy in enumerate((0, 46, 96)):
        for x in np.arange(x0 + row * 26, x1, r0 * 0.95):
            r = r0 * rng.uniform(0.62, 1.12)
            bob = 6 * math.sin(t * 2.1 + x * 0.02 + row)
            stage.sheet(oval(x + rng.uniform(-14, 14), y + dy + rng.uniform(-18, 18) + bob, r, r * 0.86), tuple(v - row * 7 for v in CREAM), 0.2, 8, 0.45)
    for x, p, r in zip(rng.uniform(x0, x1, 9), rng.uniform(0, 1, 9), rng.uniform(9, 24, 9)):
        rise = (p + t * 0.16) % 1
        cx, cy = x + 20 * math.sin(t * 1.7 + p * 9), y - 40 - rise * 300
        stage.line(oval(cx, cy, r, r), (214, 240, 244), 3, 0.8 * (1 - rise))
        stage.flat(oval(cx - r * 0.35, cy - r * 0.35, r * 0.2, r * 0.2), WHITE, 1 - rise)


def water(stage: Stage, y: float, t: float, alpha: float = 0.96) -> None:
    """The bath's surface with a moving edge."""
    xs = np.linspace(-200, 1280, 60)
    top = np.stack([xs, y + 12 * np.sin(xs * 0.018 + t * 2.6) + 6 * np.sin(xs * 0.043 - t * 3.3)], 1)
    stage.sheet(np.vstack([top, [(1280, 2200), (-200, 2200)]]), WATER, 0.25, 10, 0.5, alpha)
    for k in range(4):
        yy = y + 90 + k * 110
        stage.line(np.stack([xs, yy + 9 * np.sin(xs * 0.02 + t * 2 + k)], 1)[6 + k * 5 : 22 + k * 7], (160, 214, 220), 6, 0.55)


def question(stage: Stage, x: float, y: float, size: float, color, alpha: float = 1.0) -> None:
    """A paper question mark."""
    if size <= 4:
        return
    hook = spline([(-0.3, -0.32), (-0.1, -0.55), (0.26, -0.48), (0.3, -0.2), (0.02, 0.0), (0.0, 0.2)], closed=False)
    stage.line(hook * size + (x, y), color, size * 0.17, alpha)
    stage.flat(oval(x, y + size * 0.45, size * 0.1, size * 0.1), color, alpha)


def old_hand(stage: Stage, t: float, at: dict) -> None:
    """The opening: the hand comes up out of the water with five old fingertips; then the water theory."""
    tiles(stage, t)
    rise = spring(0.34 + t * 0.9)
    wrist = (548.0, 1400 + 250 * (1 - rise))
    faces = 1 - ease((t - at["soaked"] + 0.05) / 0.35)
    tips = hand(stage, wrist, 1.34, t, 1.0, faces, wiggle=0.7)
    water(stage, 1452, t)
    for k in range(3):
        u = (t * 0.9 + k / 3) % 1
        stage.line(oval(wrist[0], 1470, 170 + 270 * u, 22 + 40 * u), (200, 234, 238), 5, (1 - u) * (1 - ease((t - 1.6) / 0.6)))
    foam(stage, -60, 340, 1500, t, 3)
    foam(stage, 780, 1140, 1510, t, 4)
    for i, tip in enumerate(tips):
        u = t - at["soaked"] - 0.06 * i
        if u > 0:
            # Water drops fly at the fingertips and bounce off: the guess that does not stick.
            side = -1 if i in (0, 1, 4) else 1
            start = np.array((tip[0] + side * 260, tip[1] - 150))
            hit = tip + (side * 46, -30)
            p = mix(tuple(start), tuple(hit), ease(u / 0.45)) if u < 0.45 else (hit[0] + side * (u - 0.45) * 190, hit[1] - 120 * (u - 0.45) + 600 * (u - 0.45) ** 2)
            stage.sheet(spline([(p[0], p[1] - 34), (p[0] + 19, p[1] + 6), (p[0], p[1] + 22), (p[0] - 19, p[1] + 6)]), (150, 222, 236), 0.3, 7, 0.5)
    q = spring((t - at["soaked"] - 0.45) / 0.5)
    question(stage, 880, 610, 210 * q, MUSTARD)


class Face:
    """What the bather's face does at one moment."""

    def __init__(self, look=(0.0, 0.0), lid=1.0, brow=0.0, mouth=0.0, smile=0.5, blush=0.0, tip=0.0):
        self.look, self.lid, self.brow, self.mouth = look, lid, brow, mouth
        self.smile, self.blush, self.tip = smile, blush, tip


def bather(stage: Stage, x: float, y: float, f: Face, t: float) -> None:
    """The bather's head and neck, the hair wrapped in a striped towel. `(x, y)` is the middle of the face."""

    def at(pairs):
        return place(pairs, (x, y), f.tip)

    neck, _, _ = tube([(0, 90), (4, 400)], [66, 84])
    stage.sheet(at(neck), SKIN_SHADE, 0.3, 10, 0.0)
    stage.sheet(at(oval(150, 10, 34, 46, 12)), SKIN, 0.3, 8)
    stage.line(at(oval(150, 12, 17, 27, 12, 250, 470)), SKIN_SHADE, 6)
    face = at(spline([(-140, -70), (-146, 30), (-108, 112), (-30, 162), (48, 158), (118, 100), (150, 20), (140, -80), (0, -130)]))
    stage.sheet(face, SKIN, 0.35, 14, 0.25)
    for s in (-1, 1):
        stage.flat(at(oval(s * 90, 52, 34, 22)), (232, 104, 104), 0.3 + 0.6 * f.blush)
        if f.blush > 0.3:
            for k in range(3):
                stage.line(at([(s * 90 - 22 + k * 18, 64), (s * 90 - 12 + k * 18, 40)]), (190, 60, 78), 5, f.blush)
    for s in (-1, 1):
        ex, ey = s * 54 - 2, -12
        if f.lid > 0.15:
            stage.flat(at(oval(ex, ey, 30, 25 * f.lid)), WHITE)
            stage.flat(at(oval(ex + f.look[0] * 11, ey + f.look[1] * 9 * f.lid, 15, min(16, 25 * f.lid))), INK)
            stage.flat(at(oval(ex + f.look[0] * 11 - 5, ey + f.look[1] * 9 - 5, 5, 5 * f.lid)), WHITE)
        stage.line(at(oval(ex, ey, 32, 26 * f.lid + 1, 0, 195, 345)), HAIR, 8)
        stage.line(at([(ex - 30, ey - 44 + s * f.brow * 4), (ex, ey - 56 - f.brow * 14), (ex + 30, ey - 46 - s * f.brow * 4)]), HAIR, 11)
    stage.line(at(spline([(2, 0), (-8, 46), (8, 56), (24, 50)], closed=False)), SKIN_SHADE, 8)
    if f.mouth > 0.08:
        stage.flat(at(oval(4, 102, 30 - 6 * f.mouth, 8 + 30 * f.mouth)), (112, 42, 62))
        stage.flat(at(oval(4, 108 + 18 * f.mouth, 16, 9 * f.mouth)), (214, 96, 104))
    else:
        lift = 22 * f.smile
        stage.line(at(spline([(-34, 104 - lift * 0.5), (2, 100 + lift * 0.7), (40, 102 - lift * 0.5)], closed=False)), (150, 60, 76), 10)
    towel = spline([(-160, -62), (-172, -170), (-90, -256), (36, -290), (140, -250), (184, -160), (166, -68), (70, -108), (-40, -114)])
    stage.sheet(at(towel), MUSTARD, 0.35, 14, 0.3)
    for a, b, c in (((-150, -140), (-30, -196), (110, -268)), ((-90, -108), (50, -150), (176, -196))):
        stage.line(at(spline([a, b, c], closed=False)), CREAM, 20, 0.95)
    stage.sheet(at(spline([(20, -276), (66, -348), (148, -340), (132, -264)])), MUSTARD, 0.3, 10, 0.35)
    stage.line(at(spline([(-148, -48), (-164, 6), (-158, 52), (-140, 74)], closed=False)), HAIR, 8)


def tub(stage: Stage) -> None:
    """The front of the tub, below the foam."""
    stage.sheet(spline([(-60, 1500), (90, 1484), (540, 1500), (990, 1484), (1140, 1500), (1060, 1800), (540, 1880), (20, 1800)]), TUB, 0.4, 18, 0.35)
    stage.line(spline([(-40, 1508), (540, 1532), (1120, 1508)], closed=False), WHITE, 34)
    stage.line(spline([(-30, 1542), (540, 1568), (1110, 1542)], closed=False), (190, 172, 164), 6, 0.7)
    for x in (150, 930):
        stage.sheet(spline([(x - 60, 1810), (x + 60, 1806), (x + 30, 1876), (x + 62, 1920), (x - 62, 1920), (x - 26, 1874)]), MUSTARD, 0.4, 10, 0.3)


def duck(stage: Stage, x: float, y: float, t: float) -> None:
    """A rubber duck that bobs."""
    y += 9 * math.sin(t * 2.6)
    lean = 5 * math.sin(t * 2.6 + 1)
    for pts, color in (
        (spline([(-70, -20), (-20, -46), (30, -30), (78, -58), (66, 12), (10, 34), (-48, 22)]), MUSTARD),
        (oval(-38, -68, 40, 38), MUSTARD),
        (spline([(-70, -76), (-112, -62), (-72, -52)]), (232, 112, 60)),
    ):
        stage.sheet(place(pts, (x, y), lean), color, 0.3, 8, 0.3)
    stage.flat(place(oval(-46, -76, 7, 8), (x, y), lean), INK)


def bath_room(stage: Stage, t: float, f: Face, head=(330.0, 1080.0), hand_at=(790.0, 1150.0), wrinkle=1.0, wiggle=0.0) -> list:
    """The bather in the tub, one arm raised. Returns the fingertips."""
    tiles(stage, t)
    bather(stage, head[0], head[1], f, t)
    tips = hand(stage, hand_at, 0.66, t, wrinkle, wiggle=wiggle, reach=940.0)
    water(stage, 1440.0, t)
    foam(stage, -40, 1140, 1350.0, t, 9, 74)
    duck(stage, 180, 1330.0, t)
    tub(stage)
    return tips


SURFACE = 1215.0
"""The water line of the tub seen from the side, where its front is glass."""


def glass_bath(stage: Stage, t: float, f: Face, lift: float) -> list:
    """The bath with a glass front: the arm and hand lie under water, and `lift` from 0 to 1 raises them out.

    The bather's body stays behind a bank of foam. Returns the fingertips.
    """
    tiles(stage, t)
    bather(stage, 330.0, 1000.0, f, t)
    wrist = (mix(690.0, 760.0, lift), mix(1598.0, 1085.0, lift) + 5 * math.sin(t * 2.2))
    elbow = (mix(520.0, 610.0, lift), mix(1668.0, 1420.0, lift))
    angle = mix(26.0, 4.0, lift)
    water(stage, SURFACE, t, 0.72)
    tips = hand(stage, wrist, 0.82, t, 1.0, wiggle=0.25 * (1 - lift), angle=angle, arm_path=[(300.0, 1400.0), elbow])
    water(stage, SURFACE, t, 0.17)
    foam(stage, -60, 420, SURFACE - 20, t, 9, 76)
    foam(stage, -60, 300, SURFACE + 110, t, 11, 88)
    foam(stage, -60, 190, SURFACE + 240, t, 12, 96)
    duck(stage, 92, SURFACE - 92, t)
    # The tub's rim round the glass, so the window reads as the bath and not as the room.
    rim = spline([(-20, SURFACE - 40), (10, 1700), (130, 1812), (540, 1836), (950, 1812), (1070, 1700), (1100, SURFACE - 40)], closed=False, steps=24)
    stage.sheet(np.vstack([rim, [(1300, SURFACE - 40), (1300, 2200), (-220, 2200), (-220, SURFACE - 40)]]), TUB, 0.3, 14, 0.3)
    stage.line(rim, WHITE, 30)
    stage.line([(930, 1250), (985, 1330), (1000, 1470)], WHITE, 14, 0.5)
    for x in (150, 930):
        stage.sheet(spline([(x - 60, 1852), (x + 60, 1848), (x + 30, 1900), (x + 62, 1950), (x - 62, 1950), (x - 26, 1896)]), MUSTARD, 0.4, 10, 0.3)
    return tips


def belly_thought(stage: Stage, u: float, t: float) -> None:
    """A thought bubble holding one smooth, round belly."""
    s = spring(u / 0.6)
    if s <= 0.02:
        return
    for x, y, r in ((452, 790, 18), (506, 752, 28)):
        stage.sheet(oval(x, y, r * s, r * s), CREAM, 0.3, 8)
    c = np.array((660.0, 650.0 + 6 * math.sin(t * 2)))

    def at(pairs):
        return np.asarray(pairs, np.float64) * s + c

    union(stage, [at(oval(dx, dy, r, r, n=30)) for dx, dy, r in ((-120, 10, 125), (0, -55, 155), (125, 0, 125), (0, 65, 135))], CREAM)
    torso = spline([(-92, -172), (92, -172), (74, -70), (100, 40), (118, 150), (-118, 150), (-100, 40), (-74, -70)])
    stage.sheet(at(torso), SKIN, 0.3, 10)
    stage.line(at(spline([(-44, -140), (0, -118), (44, -140)], closed=False)), SKIN_SHADE, 8 * s, 0.7)
    stage.line(at([(0, -104), (0, -30)]), SKIN_SHADE, 5 * s, 0.5)
    stage.flat(at(oval(0, 44, 15, 24)), (128, 62, 76))
    stage.line(at(oval(0, 40, 26, 30, 0, 200, 340)), SKIN_SHADE, 8 * s)
    stage.glow(c[0] - 46 * s, c[1] - 6 * s, 40 * s, (255, 238, 214), 0.85)
    for k, x in enumerate(np.linspace(-132, 132, 8)):
        stage.sheet(at(oval(x, 146 + 12 * (k % 2), 30, 28)), WHITE, 0.15, 5, 0.3)
    q = spring((u - 0.45) / 0.5)
    question(stage, c[0] + 275, c[1] - 160, 160 * q, MUSTARD)


def message(stage: Stage, x: float, y: float, size: float, t: float) -> None:
    """The message: a sealed paper envelope with a light around it."""
    stage.glow(x, y, size * 1.3, (255, 210, 90), 0.75)
    turn = 9 * math.sin(t * 11)
    box = [(-size, -size * 0.66), (size, -size * 0.66), (size, size * 0.66), (-size, size * 0.66)]
    stage.sheet(place(box, (x, y), turn), CREAM, 0.35, 8, 0.3)
    stage.line(place([(-size, -size * 0.66), (0, size * 0.14), (size, -size * 0.66)], (x, y), turn), INK, size * 0.11)
    stage.flat(oval(x, y + size * 0.08, size * 0.17, size * 0.17), RED)


def wide_message(stage: Stage, t: float, at: dict) -> None:
    """The bath: the belly is thought of, then a message runs down the arm to the fingers under water."""
    sent = t - at["message"]
    look = (0.1, -0.8) if sent < 0 else (0.9, 0.7)
    f = Face(look=look, lid=0.25 if (t % 2.3) < 0.1 else 1.0, brow=1.0 if sent < 0 else 0.3, smile=-0.2 if sent < 0 else 0.4, mouth=0.18 if sent < 0 else 0.0)
    tips = glass_bath(stage, t, f, 0.0)
    belly_thought(stage, (t - at["then"]) * (1 if t < at["message"] - 0.25 else 0), t)
    if sent > -0.1:
        # Down from behind the head, along the arm under water, and into the middle finger.
        u = ease(sent / 1.55)
        path = message_path(tips[1])
        n = max(2, int(u * (len(path) - 1)) + 1)
        for p in path[: n : 5]:
            stage.glow(p[0], p[1], 20, (255, 214, 110), 0.9)
            stage.flat(oval(p[0], p[1], 8, 8), (255, 236, 170))
        head = path[n - 1]
        message(stage, head[0], head[1], 54, t)


def message_path(tip) -> np.ndarray:
    """The message's way from behind the head to a fingertip of the hand under water."""
    return spline([(330, 1186), (316, 1290), (330, 1410), (520, 1665), (690, 1590), (755, 1470), tuple(tip)], closed=False, steps=24)


def worker(stage: Stage, x: float, floor: float, side: int, pull: float, hands, t: float, seed: int, rest: float) -> None:
    """One of the crew: a mustard cap, teal overalls, both mittens on the rope. `rest` is 0 working, 1 sitting back."""
    lean = side * (8 + 24 * pull)
    heave = 5 * math.sin(t * 8 + seed) * pull
    hip = np.array((x + side * 34 * pull, floor - 92 + 30 * rest))
    up = np.array((math.sin(math.radians(lean)), -math.cos(math.radians(lean))))
    chest = hip + up * 84
    head = hip + up * 152 + (0, heave)
    for k, dx in enumerate((-46, 22)):
        foot = (x + dx - side * 34, floor - 8)
        leg, _, _ = tube([tuple(hip), (x + dx * 0.5 - side * 6, floor - 62 - 8 * k), foot], [25, 18, 15])
        stage.sheet(leg, TEAL_DARK if k == 0 else TEAL, 0.3, 7)
        stage.sheet(oval(foot[0] - side * 12, floor - 8, 30, 15), INK, 0.3, 6)
    body, _, _ = tube([tuple(hip), tuple(chest)], [37, 31])
    union(stage, [body, oval(chest[0], chest[1], 31, 31), oval(hip[0], hip[1], 37, 37)], (64, 150, 160), 0.3, 8)
    stage.sheet(oval(head[0], head[1], 40, 42), SKIN_LIT, 0.35, 9)
    stage.sheet(oval(head[0] + side * 36, head[1] + 4, 10, 14), SKIN, 0.2, 4)
    face = head + (-side * 12, 0)
    for s in (-1, 1):
        if pull > 0.75:
            stage.line([(face[0] + s * 15 - 8, face[1] - 3), (face[0] + s * 15 + 8, face[1] - 3 + s * 3)], INK, 5)
        else:
            stage.flat(oval(face[0] + s * 15, face[1] - 4, 6, 7), INK)
    if rest > 0.5:
        stage.line(oval(face[0], face[1] + 9, 14, 10, 0, 20, 160), INK, 5)
    else:
        stage.flat(oval(face[0], face[1] + 17, 9, 4 + 6 * pull), (120, 48, 64))
    stage.sheet(oval(head[0], head[1] - 14, 45, 36, 0, 180, 360), MUSTARD, 0.3, 6, 0.35)
    stage.line([(head[0] - side * 16, head[1] - 14), (head[0] - side * 62, head[1] - 10)], MUSTARD, 13)
    for k, hand_pos in enumerate(hands):
        shoulder = chest + (0, 12 * k - 4)
        elbow = (shoulder + hand_pos) / 2 + (side * 6, 30 - 16 * pull + 10 * k)
        arm, _, _ = tube([tuple(shoulder), tuple(elbow), tuple(hand_pos)], [17, 13, 11])
        stage.sheet(arm, (64, 150, 160), 0.25, 6)
        stage.sheet(oval(hand_pos[0], hand_pos[1], 17, 15), SKIN_LIT, 0.3, 5)
        stage.sheet(oval(hand_pos[0] - side * 4, hand_pos[1] - 14, 7, 11, -side * 30), SKIN_LIT, 0.15, 3)


POLES = (260, 455, 640, 835)
GROUND = 1440


def skin_top(xs: np.ndarray, pull: float, creased: float) -> np.ndarray:
    """The skin's height across the fingertip: a smooth dome that sinks as the poles come in, and `creased` between them."""
    u = (xs - 547) / 452
    dome = 1130 - 560 * np.sqrt(np.clip(1 - u * u, 0, 1))
    between = np.cos((xs - POLES[0]) / 193 * 2 * math.pi)
    fold = (0.5 - 0.5 * between) ** 0.6 * 150 + 34 * (0.5 - 0.5 * np.cos(xs / 62 * 2 * math.pi)) ** 2
    return dome + 70 * pull + creased * fold * np.clip(1.25 - np.abs(u) ** 3, 0, 1)


def chamber(stage: Stage, t: float, pull: float, rest: float, arrive: float, creased: float) -> None:
    """Inside a fingertip: the skin held up by four blood vessels, and the crew with a rope round each."""
    stage.c[:] = TEAL_DARK
    for k in range(14):
        stage.glow(60 + k * 83, 280 + 190 * (k % 3), 90, (90, 170, 180), 0.12)
    xs = np.linspace(96, 998, 240)
    top = skin_top(xs, pull, creased)
    edge = np.stack([xs, top], 1)
    body = np.vstack([edge, [(998, 1300), (940, 2200), (154, 2200), (96, 1300)]])
    stage.sheet(body, SKIN, 0.45, 22, 0.35)
    under = np.stack([xs[14:-14], top[14:-14] + 74], 1)
    stage.sheet(np.vstack([under, [(930, 1500), (164, 1500)]]), FLESH, 0.0, 1, 0.0)
    stage.line(edge + (0, 30), SKIN_LIT, 10, 0.8)
    for k in range(5):
        x = 150 + k * 195
        stage.line(oval(x, float(np.interp(x, xs, top)) + 200, 70, 40, 0, 200, 340), (138, 66, 86), 7, 0.6)
    stage.sheet([(150, GROUND), (944, GROUND), (944, 2200), (150, 2200)], (150, 76, 86), 0.4, 14, 0.2)
    trunk, _, _ = tube([(-60, 1530), (300, 1506), (620, 1520), (1140, 1496)], [34, 34, 34, 34])
    stage.sheet(trunk, RED, 0.35, 10)
    thick = 1 - 0.46 * pull
    waist = 1 - 0.74 * pull
    for i, x in enumerate(POLES):
        roof = float(np.interp(x, xs, top)) + 58
        sway = 4 * math.sin(t * 2.3 + i)
        pole, _, _ = tube([(x, 1510), (x + sway, (roof + 1500) / 2), (x, roof + 14)], [46 * thick, 36 * thick * waist, 30 * thick * waist, 36 * thick * waist, 40 * thick])
        stage.sheet(pole, RED, 0.4, 12, 0.3)
        for s in (-1, 1):
            branch, _, _ = tube([(x, roof + 40), (x + s * 34, roof + 6), (x + s * 62, roof - 4)], [17 * thick, 9 * thick, 4])
            stage.sheet(branch, RED, 0.2, 5)
        stage.line(spline([(x - 12 * thick, 1490), (x + sway - 10 * thick, (roof + 1500) / 2), (x - 9 * thick, roof + 30)], closed=False), RED_LIT, 9 * thick, 0.85)
        pulse = (t * 0.55 + i * 0.27) % 1
        stage.glow(x, mix(1490.0, roof + 30, pulse), 26, (255, 170, 160), 0.5 * (1 - 0.7 * pull))
    # Ropes: each worker cinches the two poles beside them.
    for i, (x, side) in enumerate(((190, -1), (547, 1), (880, 1))):
        ties = [p for p in POLES if abs(p - x) < 140]
        yank = 16 * pull * max(0.0, math.sin(t * 6.5 - i * 0.5))
        grip = np.array((x + side * (6 * pull + yank), 1296.0 + 30 * rest + yank))
        for p in ties:
            roof = float(np.interp(p, xs, top)) + 58
            tie = np.array((p, (roof + 1500) / 2 + 14))
            half = 36 * thick * waist + 6
            stage.line([(tie[0] - half, tie[1]), (tie[0] + half, tie[1])], (150, 104, 62), 24)
            stage.line([(tie[0] - half, tie[1]), (tie[0] + half, tie[1])], ROPE, 15)
            slack = 90 * rest + 46 * (1 - pull)
            middle = (tie + grip) / 2 + (0, slack)
            cord = spline([tuple(tie), tuple(middle), tuple(grip)], closed=False, steps=24)
            stage.line(cord, (150, 104, 62), 13)
            stage.line(cord, ROPE, 8)
            for q in range(2, len(cord) - 2, 3):
                stage.line([cord[q] + (-5, -4), cord[q] + (5, 4)], (150, 104, 62), 3)
        hands = [grip + (-16, 2), grip + (17, -3)]
        tug = pull * (1 - 0.3 * max(0.0, math.sin(t * 6.5 - i * 0.5)) * (1 - rest))
        worker(stage, x, GROUND, side, tug, hands, t, i * 2, rest)
    if 0 <= arrive < 1.0:
        p = spline([(60, 2040), (250, 1760), (340, 1520), (368, 1170)], closed=False, steps=30)
        at_p = p[min(len(p) - 1, int(ease(arrive / 0.75) * (len(p) - 1)))]
        message(stage, at_p[0], at_p[1], 74, t)


def tent(stage: Stage, t: float, u: float, fallen: float) -> None:
    """A small paper tent for the comparison: its two poles are drawn down and the canvas folds."""
    s = spring(u / 0.5)
    if s <= 0.02:
        return
    c = np.array((547.0, 482.0))
    s *= 0.85

    def at(pairs):
        return np.asarray(pairs, np.float64) * s + c

    stage.sheet(at([(-290, -170), (290, -170), (290, 160), (-290, 160)]), CREAM, 0.45, 14, 0.3)
    stage.sheet(at([(-264, -146), (264, -146), (264, 136), (-264, 136)]), (70, 92, 140), 0.0, 1, 0.0)
    stage.flat(at(oval(196, -96, 26, 26)), (252, 232, 170))
    stage.sheet(at([(-264, 96), (264, 96), (264, 136), (-264, 136)]), (88, 140, 92), 0.0, 1, 0.0)
    ground = 100.0
    peak = mix(-96.0, 22.0, fallen)
    canvas = [
        (-236, ground), (-176, mix(14, 70, fallen)), (-100, peak), (-50, mix(-42, 78, fallen)), (0, mix(-48, 34, fallen)),
        (50, mix(-42, 86, fallen)), (100, peak + 12 * fallen), (176, mix(14, 66, fallen)), (236, ground),
    ]
    stage.sheet(at(canvas), MUSTARD, 0.3, 8, 0.3)
    for i in range(1, 8):
        stage.line(at([canvas[i], (canvas[i][0] * 1.08, ground)]), (188, 132, 36), 4 * s, 0.35 + 0.6 * fallen)
    stage.sheet(at([(-30, ground), (0, mix(-6, 62, fallen)), (30, ground)]), INK, 0.0, 1, 0.0)
    for x in (-100, 100):
        top = peak - 30 * (1 - fallen) + 6
        stage.line(at([(x, top), (x, max(top + 4, mix(peak, ground + 26, fallen)))]), (120, 76, 52), 11 * s)
        stage.flat(at(oval(x, top, 11, 11)), RED)
        if fallen > 0:
            stage.line(at([(x, -110), (x, -36)]), WHITE, 10 * s, fallen)
            stage.line(at([(x - 24, -62), (x, -34), (x + 24, -62)]), WHITE, 10 * s, fallen)


def inside(stage: Stage, t: float, at: dict) -> None:
    """The crew gets the message, pulls, and the skin folds."""
    u = ease((t - at["narrow"] + 0.05) / 0.8)
    pull = 0.82 * u + 0.18 * ease((t - at["poles"] + 0.1) / 0.45)
    creased = 0.85 * ease((t - at["and"]) / 0.7) + 0.15 * ease((t - at["poles"] + 0.1) / 0.45)
    chamber(stage, t, pull, 0.0, t - at["nerves"] + 0.15, creased)
    tent(stage, t, t - at["like"] + 0.05, ease((t - at["poles"]) / 0.55))


def let_go(stage: Stage, t: float, at: dict) -> None:
    """The crew sits back, the vessels fill, and the skin lifts smooth."""
    u = ease((t - at["stops"] + 0.05) / 0.45)
    full = 1 - ease((t - at["stops"] - 0.1) / 0.9)
    chamber(stage, t, full, u, -1.0, full)


def draining(stage: Stage, t: float, at: dict) -> None:
    """Out of the water: the hand comes up dripping, and the message stops in the arm and is struck out."""
    u = t - at["out"]
    lift = ease((u - 0.05) / 0.8)
    f = Face(look=(0.9, 0.2), brow=0.4, smile=0.3)
    tips = glass_bath(stage, t, f, lift)
    if lift > 0.35:
        for k, i in enumerate((0, 1, 2, 3, 4, 1)):
            v = (t * 1.5 + k * 0.29) % 1
            x, y = tips[i][0] + (k % 3 - 1) * 14, tips[i][1] + 40 + 70 * k % 3
            y += v * v * max(80.0, SURFACE - y)
            stage.sheet(spline([(x, y - 26), (x + 13, y + 4), (x, y + 16), (x - 13, y + 4)]), (176, 232, 244), 0.25, 5, 0.5, min(1.0, lift))
    # The envelope waits halfway down the upper arm, which the rising hand draws up with it.
    x, y = mix(410.0, 455.0, lift), mix(1534.0, 1410.0, lift)
    message(stage, x, y, 66, 0.0)
    v = ease((t - at["message2"] + 0.25) / 0.3)
    if v > 0:
        for dx in (-1, 1):
            stage.line([(x - 92 * dx, y - 72), (x - 92 * dx + 184 * dx * v, y - 72 + 144 * v)], RED, 26)


def smooth_hand(stage: Stage, t: float, at: dict) -> None:
    """The same hand, smooth again, wiggling."""
    tiles(stage, t)
    u = t - at["smooth"] + 0.75
    wrinkle = 1 - ease(u / 0.9)
    hand(stage, (540.0, 1420.0), 1.34, t, wrinkle, wiggle=ease((u - 0.9) / 0.3))
    water(stage, 1560.0, t)
    foam(stage, -60, 1140, 1540, t, 5, 80)
    for i in range(7):
        a = i * 2 * math.pi / 7 + 0.3
        s = spring((u - 0.95 - 0.04 * i) / 0.4) * (0.75 + 0.25 * math.sin(t * 7 + i))
        x, y = 540 + 430 * math.cos(a), 800 + 330 * math.sin(a)
        if s > 0.05:
            stage.flat(spline([(x, y - 40 * s), (x + 8 * s, y - 8 * s), (x + 40 * s, y), (x + 8 * s, y + 8 * s), (x, y + 40 * s), (x - 8 * s, y + 8 * s), (x - 40 * s, y), (x - 8 * s, y - 8 * s)], steps=3), CREAM)


def cartoon_card(stage: Stage, u: float, t: float) -> None:
    """The cartoon that comes out: a framed little film of the same bather sneezing, its foam hat flying."""
    s = spring(u / 0.7)
    if s <= 0.03:
        return
    c = np.array((mix(330.0, 690.0, ease(u / 0.5)), mix(1000.0, 640.0, ease(u / 0.5))))

    def box(w, h):
        return place([(-w, -h), (w, -h), (w, h), (-w, h)], c, -4, s, s)

    stage.sheet(box(236, 236), CREAM, 0.45, 18, 0.3)
    stage.sheet(box(208, 180), (120, 190, 196), 0.0, 1, 0.0)
    beat = (t * 1.3) % 1
    jolt = math.sin(min(1.0, beat / 0.35) * math.pi)

    def small(pairs):
        return place(pairs, c + (0, 10 * s), -4 + 12 * jolt, s, s)

    stage.sheet(small(oval(-30, 40, 88, 86)), SKIN, 0.3, 7)
    stage.sheet(small(oval(-30, -22, 92, 56, 0, 180, 360)), MUSTARD, 0.3, 6)
    for dx in (-60, 0):
        stage.line(small([(dx - 14, 22), (dx, 32 - 6 * jolt), (dx + 14, 22)]), INK, 7 * s)
    stage.flat(small(oval(-30, 80, 14 + 10 * jolt, 8 + 22 * jolt)), (112, 42, 62))
    for k in range(9):
        a = -0.9 + k * 0.22
        r = 60 + 130 * beat
        stage.sheet(small(oval(-20 + r * math.cos(a), 70 + r * math.sin(a) * 0.9 - 40 * beat, 17 - 8 * beat, 15 - 7 * beat)), CREAM, 0.2, 4)
    for k in range(6):
        x = -180 + k * 72
        for y in (-208, 208):
            stage.flat(place([(x - 14, y - 11), (x + 14, y - 11), (x + 14, y + 11), (x - 14, y + 11)], c, -4, s, s), INK, 0.8)


def closing(stage: Stage, t: float, at: dict) -> None:
    """Hiccup, blush, two sneezes, and out comes a cartoon of them."""

    def bump(when: float, length: float = 0.32) -> float:
        x = (t - when) / length
        return math.sin(x * math.pi) if 0 < x < 1 else 0.0

    hic = bump(at["hiccup"])
    red = ease((t - at["blush"]) / 0.3) * (1 - ease((t - at["describe"]) / 0.6))
    wind = bump(at["sneeze"] - 0.2, 0.4) + bump(at["twice"] - 0.1, 0.3)
    blast = bump(at["sneeze"] + 0.2, 0.34) + bump(at["twice"] + 0.2, 0.34)
    after = ease((t - at["comes"]) / 0.3)
    f = Face(
        look=(mix(0.0, 0.8, after), mix(0.0, -0.7, after)),
        lid=0.05 if blast > 0.15 or wind > 0.4 else (1.2 if hic > 0.2 else (0.2 if (t % 2.6) < 0.1 else 1.0)),
        brow=hic + 0.6 * wind - blast,
        mouth=max(hic * 0.6, blast, 0.3 * wind),
        smile=mix(0.3, 1.0, after),
        blush=red,
        tip=-12 * wind + 16 * blast,
    )
    head = (330.0, 1080.0 - 46 * hic - 26 * wind + 34 * blast)
    bath_room(stage, t, f, head=head, hand_at=(800.0, 1160.0), wrinkle=0.0, wiggle=ease((t - at["describe"]) / 0.3) * 0.8)
    if 0 < t - at["hiccup"] < 1.0:
        u = t - at["hiccup"]
        stage.line(oval(470 + 60 * u, 1020 - 260 * u, 30 + 20 * u, 30 + 20 * u), WHITE, 7, 1 - u)
    for when in (at["sneeze"] + 0.25, at["twice"] + 0.25):
        u = (t - when) / 0.7
        if 0 < u < 1:
            rng = np.random.default_rng(int(when * 100))
            for a, v, r in zip(rng.uniform(-0.9, 0.7, 22), rng.uniform(150, 560, 22), rng.uniform(14, 36, 22)):
                p = (head[0] + 30 + math.cos(a) * v * u, head[1] + 110 + math.sin(a) * v * u + 260 * u * u)
                stage.sheet(oval(p[0], p[1], r * (1 - u * 0.6), r * (1 - u * 0.6)), CREAM, 0.15, 5, 0.3)
    if t > at["describe"] and t < at["comes"] + 0.3:
        v = ease((t - at["describe"]) / 0.3)
        union(stage, [oval(690, 640, 190 * v, 96 * v), spline([(560, 690), (450, 860), (640, 725)])], CREAM)
        for k in range(3):
            hop = 12 * max(0.0, math.sin(t * 9 - k))
            stage.flat(oval(630 + k * 60, 642 - hop, 16 * v, 16 * v), TEAL)
    cartoon_card(stage, t - at["comes"], t)


def draw(t: float, at: dict) -> np.ndarray:
    """The whole picture at `t` seconds: the set on screen, and the next one opening over it."""
    sets = (
        (0.0, old_hand, (540, 900)),
        (at["then"] - 0.12, wide_message, (540, 900)),
        (at["nerves"] - 0.3, inside, (780, 900)),
        (at["out"] - 0.1, draining, (540, 960)),
        (at["stops"] - 0.2, let_go, (540, 960)),
        (at["smooth"] - 0.75, smooth_hand, (540, 960)),
        (at["hiccup"] - 0.15, closing, (540, 1000)),
    )
    i = max(k for k, (start, _, _) in enumerate(sets) if t >= start - 1e-9)
    start, scene, centre = sets[i]

    def shot(fn, begun: float) -> np.ndarray:
        # A slow push in keeps every set moving; it starts again with each set.
        zoom = 1.0 + 0.012 * min(5.0, max(0.0, t - begun))
        if fn in (inside, let_go):
            zoom *= 0.93
        stage = Stage(W / 2, H / 2 - (150 if fn in (inside, let_go) else 0), zoom)
        fn(stage, t, at)
        return stage.c

    frame = shot(scene, start)
    u = (t - start) / 0.32
    if i > 0 and u < 1:
        before = shot(sets[i - 1][1], sets[i - 1][0])
        radius = int(ease(u) * 1900) + 1
        mask = np.zeros((H, W), np.uint8)
        cv2.circle(mask, centre, radius, 255, -1, cv2.LINE_AA)
        rim = np.zeros((H, W), np.uint8)
        cv2.circle(rim, centre, radius, 255, 26, cv2.LINE_AA)
        m = (mask / 255.0).astype(np.float32)[..., None]
        frame = before + (frame - before) * m
        frame += (np.array(CREAM, np.float32) - frame) * (rim / 255.0).astype(np.float32)[..., None]
    return np.clip(frame, 0, 255)


@kind(arrive="cut", sound="none", moves=True)
def soak(ctx: Ctx, el: Element) -> None:
    """V123's picture. Field: `cues`, the named moments as word cues."""
    at = {name: ctx.cue(value) / ctx.fps for name, value in el.get("cues").items()}
    ctx.canvas[:] = draw(ctx.f / ctx.fps, at)


KINDS = {"soak": soak}
