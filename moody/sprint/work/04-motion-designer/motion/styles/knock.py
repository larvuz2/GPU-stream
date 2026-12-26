# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V24's one kind, `story`: the whole picture under the captions, drawn every frame from the voice's cues.

Everything is in stage pixels of a 1080x1920 frame, and `Shot` is the camera: the style's own camera stays
still, so a shot can go past the frame's edge to the door. The `cues` field names the moments; each drawing
function reads how long ago its moment was.
"""

import math

import cv2
import numpy as np
from motionkit.elements import Ctx, Element, kind

DARK = (16, 10, 20)
RIM = (255, 168, 92)
GOLD = (255, 196, 70)
HOT = (255, 232, 160)
COLD_RIM = (150, 185, 235)
FLOOR = 1450


def ease(x: float) -> float:
    """Smooth 0 to 1, held at both ends."""
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


class Shot:
    """One frame's canvas seen through a camera looking at `(x, y)` at `zoom`, shaken by `(dx, dy)`."""

    def __init__(self, canvas: np.ndarray, x: float, y: float, zoom: float, dx: float, dy: float):
        self.canvas, self.x, self.y, self.zoom, self.dx, self.dy = canvas, x, y, zoom, dx, dy
        self.h, self.w = canvas.shape[:2]

    def pts(self, pairs) -> np.ndarray:
        """Stage points as screen pixels."""
        p = np.asarray(pairs, np.float64)
        return np.round((p - (self.x, self.y)) * self.zoom + (self.w / 2 + self.dx, self.h / 2 + self.dy)).astype(np.int32)

    def mask(self, pairs, soft: float = 0.0) -> np.ndarray:
        """A polygon as a coverage mask."""
        m = np.zeros((self.h, self.w), np.uint8)
        cv2.fillPoly(m, [self.pts(pairs)], 255, cv2.LINE_AA)
        return cv2.GaussianBlur(m, (0, 0), soft * self.zoom) if soft else m

    def paint(self, mask: np.ndarray, color, alpha: float = 1.0) -> None:
        """A color laid through a mask, only over the mask's own box."""
        bx, by, bw, bh = cv2.boundingRect(mask)
        if not bw or alpha <= 0:
            return
        part = self.canvas[by : by + bh, bx : bx + bw]
        weight = mask[by : by + bh, bx : bx + bw].astype(np.float32)[..., None] * (alpha / 255.0)
        part += (np.array(color, np.float32) - part) * weight

    def poly(self, pairs, color, alpha: float = 1.0, soft: float = 0.0) -> None:
        """A filled polygon."""
        self.paint(self.mask(pairs, soft), color, alpha)

    def line(self, pairs, color, width: float, alpha: float = 1.0) -> None:
        """A round-ended polyline."""
        m = np.zeros((self.h, self.w), np.uint8)
        cv2.polylines(m, [self.pts(pairs)], False, 255, max(1, round(width * self.zoom)), cv2.LINE_AA)
        self.paint(m, color, alpha)

    def oval(self, x, y, rx, ry, color, alpha: float = 1.0, turn: float = 0.0, soft: float = 0.0) -> None:
        """A filled ellipse."""
        self.poly(oval(x, y, rx, ry, turn), color, alpha, soft)

    def glow(self, x: float, y: float, radius: float, color, alpha: float) -> None:
        """A round light screened over the frame."""
        if alpha <= 0:
            return
        sx, sy = self.pts([(x, y)])[0]
        yy, xx = np.ogrid[0 : self.h // 4, 0 : self.w // 4]
        near = np.exp(-(((xx * 4 - sx) ** 2 + (yy * 4 - sy) ** 2) / (radius * self.zoom) ** 2)).astype(np.float32)
        near = cv2.resize(near, (self.w, self.h))[..., None]
        self.canvas += (255.0 - self.canvas) * near * (np.array(color, np.float32) / 255.0) * min(1.0, alpha)

    def sky(self, top, bottom) -> None:
        """A vertical gradient over the whole frame."""
        t = np.linspace(0, 1, self.h, dtype=np.float32)[:, None, None]
        self.canvas[:] = np.array(top, np.float32) * (1 - t) + np.array(bottom, np.float32) * t


def oval(x, y, rx, ry, turn: float = 0.0, a0: float = 0, a1: float = 360, n: int = 48) -> list:
    """An ellipse's outline, or an arc of it, `turn` degrees clockwise."""
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    out = []
    for a in np.radians(np.linspace(a0, a1, n)):
        px, py = rx * math.cos(a), ry * math.sin(a)
        out.append((x + c * px - s * py, y + s * px + c * py))
    return out


def turned(pairs, about, degrees: float) -> list:
    """Points turned about a point."""
    c, s = math.cos(math.radians(degrees)), math.sin(math.radians(degrees))
    ax, ay = about
    return [(ax + c * (x - ax) - s * (y - ay), ay + s * (x - ax) + c * (y - ay)) for x, y in pairs]


def snow(shot: Shot, t: float, box, count: int, seed: int, size: float = 6.0) -> None:
    """Flakes drifting down inside a box."""
    rng = np.random.default_rng(seed)
    x0, y0, x1, y1 = box
    for x, y, v, r in zip(rng.uniform(x0, x1, count), rng.uniform(0, y1 - y0, count), rng.uniform(50, 130, count), rng.uniform(0.5, 1.3, count)):
        fy = y0 + (y + v * t) % (y1 - y0)
        shot.oval(x + 14 * math.sin(t * 1.3 + y), fy, size * r, size * r, (225, 235, 255), 0.85)


def turn(seconds: float, start: float, end: float) -> float:
    """A paper puppet's turn over a fifth of a second: it narrows to its edge and widens the other way."""
    return start + (end - start) * ease(seconds / 0.2)


def girl(shot: Shot, x: float, ground: float, t: float, face: float = 1, mood: str = "calm", rim=RIM, reach: float = 0.0,
         hush: float = 0.0, joy: float = 1.0) -> None:
    """Ada as a silhouette with a ponytail, about 520 tall. `mood` is `calm`, `laugh`, or `gasp`; `reach` lifts the front arm.

    `face` runs from 1 (right) to -1 (left), `hush` from 0 to 1 brings her hand to her chin, and `joy` eases a laugh in.
    """
    bob = -abs(math.sin(t * 9)) * 22 * joy if mood == "laugh" else 3 * math.sin(t * 2.1)
    y = ground + bob

    def at(pairs):
        return [(x + face * px, y + py) for px, py in pairs]

    for leg in (-30, 34):
        shot.line(at([(leg * 0.7, -150), (leg, -8)]), DARK, 30)
        shot.line(at([(leg, -8), (leg + 30, -6)]), DARK, 24)
    shot.poly(at([(-48, -350), (44, -350), (108, -120), (-112, -120)]), DARK)
    swing = 10 * math.sin(t * 3)
    shot.poly(at([(-50, -470), (-118 - swing, -452), (-140 - swing, -350), (-96 - swing, -372), (-60, -420)]), DARK)
    shot.line(at([(-30, -320), (-78, -225)]), DARK, 28)
    hand = (90 + 25 * reach, -250 - 140 * reach)
    hand = (hand[0] + (62 - hand[0]) * hush, hand[1] + (-385 - hand[1]) * hush)
    shot.line(at([(22, -320), (66, -270 - 40 * reach), hand]), DARK, 28)
    head = oval(x + face * 2, y - 432, 80, 82)
    shot.poly(head, DARK)
    shot.poly(at([(70, -450), (100, -415), (72, -400)]), DARK)
    shot.line(at(oval(2, -432, 80, 82, 0, -75, 35, 24)), rim, 5, 0.9)
    shot.line(at([(46, -340), (106, -124)]), rim, 5, 0.9)
    eye = x + face * 40
    if mood == "laugh":
        shot.line(oval(eye, y - 438, 15, 11, 0, 180, 360, 12), rim, 6)
        shot.poly(oval(x + face * 46, y - 402, 20, 16, 0, 0, 180, 16), rim)
    else:
        shot.oval(eye, y - 440, 8 if mood == "calm" else 12, 10 if mood == "calm" else 15, rim)
        if mood == "gasp":
            shot.oval(x + face * 52, y - 397, 10, 14, rim)


def egg_outline(x: float, bottom: float, w: float = 215, h: float = 540, a0: float = 0, a1: float = 360) -> list:
    """An egg: an ellipse narrowed toward its top."""
    out = []
    for a in np.radians(np.linspace(a0, a1, 72)):
        s = math.sin(a)
        out.append((x + w * math.cos(a) * (1 + 0.16 * s), bottom - h / 2 + h / 2 * s))
    return out


def nest(shot: Shot, x: float, ground: float) -> None:
    """A ring of straw under the egg."""
    shot.oval(x, ground - 8, 290, 46, DARK)
    rng = np.random.default_rng(5)
    for px, a, n in zip(rng.uniform(-285, 285, 60), rng.uniform(-0.7, 0.7, 60), rng.uniform(40, 100, 60)):
        start = (x + px, ground - 10 + rng.uniform(-28, 26))
        end = (start[0] + n * math.cos(a), start[1] + n * math.sin(a) * 0.6)
        shot.line([start, end], DARK, 7)
        shot.line([start, end], RIM, 2, 0.35)


def marks(shot: Shot, x: float, y: float, age: float, side: int, color=HOT, big: float = 1.0) -> None:
    """The three curved lines a knock throws out to one side, gone in a third of a second."""
    if not 0 <= age < 0.36:
        return
    fade = 1 - age / 0.36
    mid = 0 if side > 0 else 180
    for i in range(3):
        r = (46 + 44 * i + 150 * age) * big
        shot.line(oval(x, y, r, r, 0, mid - 34, mid + 34, 20), color, 13 * big * fade + 3, fade)


CRACK = [(8, -540), (-28, -488), (30, -442), (-12, -392), (48, -352), (6, -300), (62, -262), (30, -214), (74, -170)]


def egg(shot: Shot, x: float, ground: float, t: float, knocks: list, crack: float = 0.0, eye: float = -1.0, lit: float = 0.0) -> None:
    """The whole egg on its nest, rocking and glowing from inside on each of `knocks` (seconds since each).

    `crack` is how far the split has run, 0 to 1, and `eye` the seconds since it opened.
    """
    hit = max([1 - k / 0.42 for k in knocks if 0 <= k < 0.42], default=0.0)
    side = 1
    for i, k in enumerate(knocks):
        if k >= 0:
            side = 1 if i % 2 == 0 else -1
    lean = side * 9 * hit * math.cos(hit * 9) + 1.2 * math.sin(t * 2.2)
    pivot = (x, ground - 20)

    def lean_pts(pairs):
        return turned(pairs, pivot, lean)

    shot.glow(x, ground - 290, 330, (255, 150, 60), 0.28 + 0.4 * hit + 0.25 * lit)
    body = lean_pts(egg_outline(x, ground - 18))
    shot.poly(body, DARK)
    inside = shot.mask(lean_pts(egg_outline(x, ground - 40, 180, 490)), 14)
    shot.paint(inside, (236, 116, 36), min(0.92, 0.2 + 0.72 * hit + 0.3 * lit))
    if hit > 0:
        fx, fy = x + side * 95, ground - 300
        shot.poly(lean_pts(oval(fx - side * 40, fy + 70, 62, 110, -side * 28)), DARK, 0.75 * hit, 9)
        shot.poly(lean_pts(oval(fx + side * 28, fy, 50, 46)), DARK, 0.9 * hit, 6)
        for d in (-30, 0, 30):
            shot.poly(lean_pts(oval(fx + side * 72, fy + d, 20, 13)), DARK, 0.9 * hit, 4)
    for px, py, r in ((-90, -360, 20), (60, -430, 13), (100, -170, 24), (-60, -150, 15)):
        shot.poly(lean_pts(oval(x + px, ground + py, r, r * 1.3)), (90, 52, 70), 0.55)
    shot.line(lean_pts(egg_outline(x, ground - 18, 215, 540, -70, 75)), RIM, 7)
    if crack > 0:
        path = [(x + px, ground - 18 + py) for px, py in CRACK]
        n = crack * (len(path) - 1)
        i = int(n)
        shown = path[: i + 1]
        if i < len(path) - 1:
            a, b = path[i], path[i + 1]
            shown.append((a[0] + (b[0] - a[0]) * (n - i), a[1] + (b[1] - a[1]) * (n - i)))
        shown = lean_pts(shown)
        shot.line(shown, GOLD, 20, 0.45)
        shot.line(shown, HOT, 8)
        shot.glow(*shown[-1], 60, HOT, 0.7)
        if crack > 0.55:
            branch = lean_pts([(x + 6, ground - 318), (x - 56, ground - 290), (x - 74, ground - 236)])
            shot.line(branch, HOT, 6, ease((crack - 0.55) * 3))
    if eye >= 0:
        opening = ease(eye / 0.35)
        hole = lean_pts([(x - 108, ground - 356), (x - 46, ground - 418), (x + 10, ground - 398), (x + 96, ground - 414),
                         (x + 118, ground - 340), (x + 62, ground - 282), (x + 4, ground - 306), (x - 64, ground - 276)])
        cx, cy = x + 4, ground - 345
        hole = [(cx + (px - cx) * opening, cy + (py - cy) * opening) for px, py in hole]
        shot.poly(hole, (4, 2, 8))
        blink = 0.1 if 0.72 < eye < 0.86 else 1.0
        if opening > 0.5:
            look = 16 * math.sin(max(0.0, eye - 0.3) * 4)
            shot.oval(cx, cy, 72, 46 * blink, GOLD)
            shot.oval(cx + look, cy, 13, 40 * blink, DARK)
            shot.oval(cx + look - 16, cy - 16 * blink, 10, 10 * blink, (255, 252, 230))
            shot.glow(cx, cy, 110, GOLD, 0.4)
        shot.line(hole + hole[:1], HOT, 6)
    for i, k in enumerate(knocks):
        s = 1 if i % 2 == 0 else -1
        marks(shot, x + s * 190, ground - 320, k, s)


def wing(shot: Shot, x: float, y: float, side: int, lift: float) -> None:
    """A small bat wing from the shoulder at `(x, y)`."""
    pts = [(0, 0), (70, -130 - 40 * lift), (190, -150 - 90 * lift), (158, -74 - 60 * lift), (188, -30 - 40 * lift), (120, -34), (108, 24), (50, 6)]
    out = [(x + side * px, y + py) for px, py in pts]
    shot.poly(out, DARK)
    shot.line(out[:5], RIM, 5, 0.9)
    for tip in (2, 4):
        shot.line([out[0], out[1], out[tip]], RIM, 3, 0.45)


def baby(shot: Shot, x: float, ground: float, t: float, age: float, sneeze: float, look: float = 1, happy: bool = False) -> None:
    """The hatchling in the bottom of its shell. `age` is the seconds since it came out, `sneeze` since it sneezed; `look` runs from 1 (facing right) to -1."""
    up = ease(age / 0.3) + 0.12 * math.sin(min(1.0, age / 0.55) * math.pi)
    recoil = 0.0
    if -0.45 <= sneeze < 0:
        recoil = -ease((sneeze + 0.45) / 0.35)
    elif 0 <= sneeze < 0.5:
        recoil = 1.3 * (1 - sneeze / 0.5)
    hx = x + look * (30 + 34 * recoil)
    hy = ground - 250 - 210 * up + 7 * math.sin(t * 3.4) + (26 * recoil if recoil > 0 else 30 * recoil)
    shot.glow(x, ground - 330, 300, (255, 150, 60), 0.3)
    flap = math.sin(t * (13 if happy else 6)) * (1.0 if happy else 0.45)
    wing(shot, x - 60, ground - 260 * up - 40, -1, flap)
    wing(shot, x + 60, ground - 260 * up - 40, 1, flap)
    shot.poly([(x - 110, ground - 100), (x - 70, ground - 270 * up - 60), (hx - 55, hy + 60), (hx + 55, hy + 60),
               (x + 90, ground - 260 * up - 40), (x + 120, ground - 100)], DARK)
    head = [(hx + look * px, hy + py) for px, py in oval(0, 0, 116, 102)]
    shot.poly(head, DARK)
    shot.poly([(hx + look * px, hy + py) for px, py in ((50, -52), (176, -12), (196, 22), (182, 52), (60, 70))], DARK)
    for horn in (((-70, -66), (-108, -176), (-22, -96)), ((-8, -96), (4, -196), (46, -86))):
        shot.poly([(hx + look * px, hy + py) for px, py in horn], DARK)
        shot.line([(hx + look * px, hy + py) for px, py in horn[:2]], RIM, 4)
    shot.line([(hx + look * px, hy + py) for px, py in ((46, -86), (78, -48), (176, -12), (196, 22), (182, 52), (110, 66))], RIM, 6)
    ex, ey = hx + look * 36, hy - 16
    squeeze = -0.3 <= sneeze < 0.3
    if squeeze or happy:
        bend = (0, 180) if squeeze else (180, 360)
        shot.line(oval(ex, ey, 36, 22, 0, *bend, 16), GOLD, 12)
    else:
        shot.oval(ex, ey, 42, 46, GOLD)
        shot.oval(ex + look * 9, ey, 17, 36, DARK)
        shot.oval(ex - 9, ey - 15, 10, 10, (255, 252, 230))
    shot.oval(hx + look * 165, hy + 8, 9, 6, GOLD, 0.8)
    if 0 <= sneeze < 0.9:
        rng = np.random.default_rng(11)
        nx, ny = hx + look * 190, hy + 14
        for a, v, r in zip(rng.uniform(-0.55, 0.55, 46), rng.uniform(100, 330, 46), rng.uniform(9, 22, 46)):
            d = v * (1 - math.exp(-sneeze * 3.5)) / 1.0
            px, py = nx + look * d * math.cos(a), ny + d * math.sin(a) + 130 * sneeze**2
            fade = 1 - sneeze / 0.9
            shot.oval(px, py, r * fade + 2, r * fade + 2, HOT if r > 10 else GOLD, fade)
        shot.glow(nx + look * 120, ny, 190, (255, 150, 50), 0.9 * (1 - sneeze / 0.9))
    base = ground - 18
    rim = [(x - 216, base - 232), (x - 160, base - 196), (x - 108, base - 252), (x - 52, base - 190), (x + 6, base - 246),
           (x + 62, base - 186), (x + 120, base - 250), (x + 172, base - 200), (x + 216, base - 236)]
    under = egg_outline(x, base, 215, 540, 12, 168)
    shot.poly(rim + under, DARK)
    shot.line(rim, HOT, 6)
    shot.line(under, RIM, 6, 0.8)


def cap(shot: Shot, x: float, ground: float, age: float) -> None:
    """The top of the shell, thrown off as the hatchling comes out."""
    if not 0 <= age < 1.2:
        return
    base = ground - 18
    top = egg_outline(x, base, 215, 540, 196, 344) + [(x + 120, base - 300), (x + 40, base - 262), (x - 40, base - 322), (x - 120, base - 280)]
    fall = -1500 * age + 1500 * age**2
    moved = turned([(px - 1100 * age, py + fall) for px, py in top], (x - 1100 * age, base - 420 + fall), -320 * age)
    shot.poly(moved, DARK)
    shot.line(moved + moved[:1], RIM, 5)


WINDOW = (240, 500, 1030, 1150)
DOOR = (-430, 620, -60, FLOOR)


def window_arch() -> list:
    """The window's opening, round-headed."""
    x0, y0, x1, y1 = WINDOW
    cx, r = (x0 + x1) / 2, (x1 - x0) / 2
    return [(x0, y1), *oval(cx, y0 + r * 0.6, r, r * 0.6, 0, 180, 360, 30), (x1, y1)]


def mother(shot: Shot, t: float, age: float) -> None:
    """The window's sky, with the mother's head rising into it from `age` 0 and her eye opening soon after."""
    before = shot.canvas.copy()
    shot.sky((24, 40, 92), (70, 104, 170))
    snow(shot, t, (WINDOW[0], WINDOW[1], WINDOW[2], WINDOW[3]), 40, 3, 4.5)
    if age >= 0:
        rise = 640 * (1 - ease(age / 0.75))
        cx, cy = 750, 740 + rise

        def at(pairs):
            return [(cx + px, cy + py) for px, py in pairs]

        neck = at([(20, 60), (250, -20), (330, 520), (20, 520)])
        head = at([(-200, 70), (-216, 24), (-150, -30), (-96, -112), (10, -158), (130, -138), (210, -60), (240, 50),
                   (180, 150), (40, 176), (-90, 150), (-185, 128)])
        shot.poly(neck, DARK)
        shot.poly(head, DARK)
        for horn in (((80, -130), (270, -300), (170, -80)), ((-10, -152), (80, -330), (90, -135))):
            shot.poly(at(horn), DARK)
            shot.line(at(horn[:2]), COLD_RIM, 8)
        for spike in ((236, 40), (262, 160), (282, 280)):
            px, py = spike
            shot.poly(at([(px - 40, py - 50), (px + 70, py - 40), (px - 10, py + 40)]), DARK)
        shot.line(head[:9], COLD_RIM, 9)
        shot.oval(cx - 185, cy + 40, 15, 9, GOLD, 0.9)
        shot.line(at([(-210, 100), (-90, 112), (20, 92)]), COLD_RIM, 6, 0.8)
        opened = ease((age - 0.65) / 0.3)
        if 2.1 < age < 2.26:
            opened = 0.08
        ex, ey = cx - 5, cy - 30
        down = ease((age - 1.0) / 0.5)
        shot.glow(ex, ey, 210, GOLD, 0.5 * opened)
        shot.oval(ex, ey, 112, 80 * opened + 3, GOLD)
        shot.oval(ex, ey, 84, 62 * opened + 2, HOT)
        shot.oval(ex - 30 * down, ey + 8 * down, 21, 74 * opened + 1, DARK)
        shot.oval(ex - 30 * down - 32, ey - 28 * opened, 15, 14 * opened, (255, 252, 235))
        shot.line(oval(ex, ey, 122, 90 * opened + 8, 0, 188, 352, 30), COLD_RIM, 9)
        for i in range(3):
            puff = (age * 0.9 + i / 3) % 1
            shot.oval(cx - 210 - 150 * puff, cy + 40 - 50 * puff, 14 + 40 * puff, 12 + 30 * puff, (190, 210, 245), 0.45 * (1 - puff), soft=8)
    inside = shot.mask(window_arch()).astype(np.float32)[..., None] / 255.0
    shot.canvas[:] = before + (shot.canvas - before) * inside


def room(shot: Shot, t: float, mother_age: float, shake: float) -> None:
    """Ada's room at night: the window, the fire, and the door, which `shake` (0 to 1) rattles."""
    shot.sky((52, 26, 44), (140, 66, 46))
    for x in range(-600, 1700, 150):
        shot.line([(x, 0), (x, FLOOR)], (30, 14, 26), 6, 0.45)
    flick = 0.5 + 0.2 * math.sin(t * 11) + 0.12 * math.sin(t * 27)
    shot.glow(910, 1300, 560, (255, 132, 44), 0.45 + 0.18 * flick)
    mother(shot, t, mother_age)
    x0, y0, x1, y1 = WINDOW
    shot.line(window_arch() + window_arch()[:1], DARK, 34)
    bars = 1.0 if mother_age < 0 else 1 - ease(mother_age / 0.35)
    shot.line([((x0 + x1) / 2, y0), ((x0 + x1) / 2, y1)], DARK, 18, bars)
    shot.line([(x0, 900), (x1, 900)], DARK, 18, bars)
    shot.poly([(x0 - 44, y1), (x1 + 44, y1), (x1 + 44, y1 + 36), (x0 - 44, y1 + 36)], DARK)
    dx = 16 * shake * math.sin(t * 70)
    a, b, c, d = DOOR
    shot.poly([(a - 30, b - 30), (c + 30, b - 30), (c + 30, d), (a - 30, d)], DARK)
    if shake > 0:
        shot.line([(c + 8, b), (c + 8 + 26 * shake, b + 30), (c + 8, d)], (190, 220, 255), 6 + 26 * shake)
        shot.line([(a + dx, b - 6), (c + dx, b - 6)], (190, 220, 255), 4 + 16 * shake)
    leaf = [(a + dx, b), (c + dx, b), (c + dx, d), (a + dx, d)]
    shot.poly(leaf, (44, 22, 30))
    for px in range(a + 92, c, 92):
        shot.line([(px + dx, b), (px + dx, d)], DARK, 8)
    for py in (b + 120, d - 170):
        shot.line([(a + dx, py), (c + dx, py)], DARK, 30)
    shot.oval(c - 50 + dx, 1060, 20, 20, GOLD, 0.8)
    shot.line([leaf[1], leaf[2]], RIM, 6, 0.9)
    shot.poly([(850, 960), (1400, 960), (1400, FLOOR), (850, FLOOR)], DARK)
    shot.poly([(820, 940), (1400, 940), (1400, 1000), (820, 1000)], DARK)
    shot.poly(oval(990, 1300, 110, 180, 0, 180, 360) + [(1100, FLOOR), (880, FLOOR)], (120, 40, 18))
    for i, (px, h) in enumerate(((910, 150), (960, 230), (1020, 180), (1065, 120))):
        tip = h * (0.85 + 0.25 * math.sin(t * 9 + i * 2.1))
        sway = 22 * math.sin(t * 7 + i)
        shot.poly([(px - 36, FLOOR), (px - 18, FLOOR - tip * 0.55), (px + sway, FLOOR - tip), (px + 24, FLOOR - tip * 0.45), (px + 38, FLOOR)], (255, 140, 36))
        shot.poly([(px - 16, FLOOR), (px + sway * 0.5, FLOOR - tip * 0.55), (px + 18, FLOOR)], HOT)
    shot.line([(875, 1300), (875, FLOOR)], RIM, 6, 0.8)
    shot.poly([(-900, FLOOR), (1900, FLOOR), (1900, 2400), (-900, 2400)], (26, 13, 24))
    shot.line([(-900, FLOOR), (1900, FLOOR)], (168, 82, 50), 6)
    for y in (1540, 1660, 1810):
        shot.line([(-900, y), (1900, y)], (58, 28, 34), 5)


def outside(shot: Shot, t: float, since: float) -> None:
    """The snowy wood where Ada finds the egg, `since` seconds into the shot."""
    shot.sky((14, 24, 66), (92, 128, 196))
    shot.glow(830, 700, 150, (190, 210, 255), 0.7)
    shot.oval(830, 700, 74, 74, (238, 244, 255))
    rng = np.random.default_rng(9)
    for color, base, tall, count in (((52, 76, 134), 1300, 400, 11), ((28, 42, 88), 1380, 520, 6)):
        for x, h in zip(np.linspace(-200, 1300, count) + rng.uniform(-60, 60, count), rng.uniform(0.65, 1.15, count)):
            h = h * tall
            if abs(x - 640) < 220 and base > 1350:
                continue
            for i in range(3):
                top, half = base - h + i * h * 0.24, 60 + i * 38
                shot.poly([(x, top), (x + half, top + h * 0.42), (x - half, top + h * 0.42)], color)
            shot.poly([(x - 14, base - h * 0.2), (x + 14, base - h * 0.2), (x + 14, base + 40), (x - 14, base + 40)], color)
    shot.poly([(-600, 1372), (200, 1340), (640, 1395), (1100, 1350), (1700, 1380), (1700, 2400), (-600, 2400)], (150, 178, 228))
    glint = 0.35 + 0.2 * math.sin(t * 5)
    shot.glow(720, 1270, 190, (255, 170, 70), glint + 0.15)
    shot.poly(egg_outline(720, 1470, 140, 350), DARK)
    shot.poly(egg_outline(720, 1440, 108, 290), (240, 130, 40), glint, 12)
    shot.line(egg_outline(720, 1470, 140, 350, 100, 250), HOT, 6)
    shot.poly(oval(725, 1500, 300, 120, 0, 180, 360), (172, 198, 240))
    for i in range(7):
        shot.oval(330 - 62 * i, 1462 + 16 * i + 14 * (i % 2), 24, 9, (112, 140, 196))
    walk = ease(since / 1.5)
    x = 260 + 150 * walk
    girl(shot, x, 1450 - abs(math.sin(since * 9)) * 16 * (1 - walk), t, 1, "gasp" if since > 1.5 else "calm", COLD_RIM, 0.0)
    lx, ly = (x + 100, 1190) if since <= 1.5 else (x - 110, 1230)
    shot.glow(lx, ly, 170, (255, 190, 100), 0.55)
    shot.line([(lx, ly - 52), (lx, ly - 24)], DARK, 7)
    shot.poly([(lx - 24, ly - 26), (lx + 24, ly - 26), (lx + 20, ly + 30), (lx - 20, ly + 30)], HOT)
    shot.line([(lx - 28, ly - 26), (lx + 28, ly - 26)], DARK, 12)
    shot.line([(lx - 24, ly + 32), (lx + 24, ly + 32)], DARK, 12)
    snow(shot, t, (-300, 250, 1400, 1750), 170, 4, 7)


@kind(arrive="cut", sound="none", moves=True)
def story(ctx: Ctx, el: Element) -> None:
    """V24's picture. Fields: `cues`, the named moments; `camera`, rows of `[cue name, x, y, zoom, seconds]`."""
    t = ctx.t
    f = {name: ctx.cue(value) for name, value in el.get("cues").items()}
    f["start"] = 0

    def since(name: str) -> float:
        return (ctx.f - f[name]) / ctx.fps

    x, y, zoom = 560.0, 1130.0, 1.6
    for name, tx, ty, tz, secs in el.get("camera"):
        if ctx.f >= f[name]:
            u = 1.0 if secs == 0 else ease(since(name) / secs)
            x, y, zoom = x + (tx - x) * u, y + (ty - y) * u, zoom * (tz / zoom) ** u
    zoom *= 1 + 0.012 * math.sin(t * 0.7)
    bangs = [since(n) for n in ("door1", "door2", "door3", "door4")]
    force = (0.55, 1.0, 1.0, 1.0)
    shake = max([p * (1 - k / 0.45) for k, p in zip(bangs, force) if 0 <= k < 0.45], default=0.0)
    jolt = 26 * shake**2
    shot = Shot(ctx.canvas, x, y, zoom, jolt * math.sin(t * 83), jolt * math.cos(t * 67))

    if since("snow") >= 0 and since("hearth") < 0:
        outside(shot, t, since("snow"))
        return
    hatch = since("hatch")
    mum = since("mother")
    room(shot, t, mum, shake)
    for k, p, dy in zip(bangs, force, (1000, 940, 1080, 900)):
        marks(shot, DOOR[2] + 30, dy, k, 1, (200, 225, 255), 0.9 + p)

    ex = 560
    early = since("snow") < 0
    knocks = [since(n) for n in ("in1", "in2", "in3")] if early else [since(n) for n in ("k1", "k2", "k3", "k4")]
    if not early and since("set") < 0.5:
        ex = 560 - 300 * (1 - ease((since("set") + 0.6) / 1.0))
    nest(shot, 560, FLOOR)
    if hatch < 0:
        crack = ease(since("crack") / 1.5) if since("crack") >= 0 and not early else 0.0
        eye = since("eye") if not early else -1.0
        egg(shot, ex, FLOOR, t, knocks, crack, eye, ease(since("crack") / 1.5) if not early else 0.0)
    else:
        look = 1.0
        for name, value in (("laugh", -1.0), ("mother", 1.0)):
            if since(name) >= 0:
                look = turn(since(name), look, value)
        baby(shot, 560, FLOOR, t, hatch, since("sneeze"), look, happy=since("end") >= 0)
        cap(shot, 560, FLOOR, hatch)
        if hatch < 0.25:
            shot.glow(560, FLOOR - 330, 300, HOT, 0.5 * (1 - hatch / 0.25))
    if not early:
        mood, reach = "calm", 0.0
        if since("eye") >= 0:
            mood = "gasp"
        if hatch >= 0.4:
            mood = "calm"
        if 0 <= since("laugh") < 1.3:
            mood = "laugh"
        if since("door1") >= 0:
            mood = "gasp"
        if since("end") >= 0:
            mood = "laugh"
        if 0 <= since("set") < 1.2:
            reach = math.sin(min(1.0, since("set") / 1.2) * math.pi)
        face = 1.0
        for name, value in (("door1", -1.0), ("mother", 1.0)):
            if since(name) >= 0:
                face = turn(since(name), face, value)
        hush = 0.0
        if since("eye") >= 0:
            hush = ease(since("eye") / 0.25) * (1 - ease((since("hatch") - 0.4) / 0.25))
        if since("door1") >= 0:
            hush = ease(since("door1") / 0.25) * (1 - ease(since("end") / 0.25))
        joy = ease(since("end" if since("end") >= 0 else "laugh") / 0.2)
        girl(shot, 170, FLOOR + 40, t, face, mood, reach=reach, hush=hush, joy=joy)


KINDS = {"story": story}
