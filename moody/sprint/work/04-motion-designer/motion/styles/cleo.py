# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V89's one kind, `ropeofyears`: a queen on one rope of years, a Moon rocket above her and a pyramid below, in cut paper.

The rope is time drawn to one scale, so the picture is the proof: the Moon landing (1969) at the top, the Great
Pyramid (about 2560 BC) at the bottom, the queen's plank at her own years, and a knot every 500 years counted from
her. Two beetles leave her at once and climb at one speed, so the one with the shorter way is home first. The paper
shapes and their shadows are `dragon.py`'s `Stage`.
"""

import math
import sys
from functools import lru_cache
from pathlib import Path

import numpy as np
from motionkit.elements import Ctx, Element, kind
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).parent))
from dragon import H, W, Stage, ease, mix, oval, spline, spring, tube  # noqa: E402

FONT = "/usr/share/fonts/truetype/archivo-black/ArchivoBlack-Regular.ttf"
NIGHT, NIGHT_LOW, DUSK = (36, 34, 74), (72, 56, 104), (166, 98, 112)
SAND, SAND_DARK, STONE, STONE_DARK = (222, 170, 104), (184, 124, 86), (236, 194, 122), (176, 130, 98)
CREAM, INK, RED, GOLD = (248, 236, 208), (38, 26, 44), (224, 70, 50), (240, 186, 66)
TURQ, TURQ_DARK = (48, 162, 160), (30, 112, 122)
SKIN, SKIN_DARK, BLUSH = (190, 122, 82), (150, 88, 64), (212, 112, 92)
HAIR, WHITE, ROPE, ROPE_DARK = (34, 28, 52), (244, 240, 232), (214, 178, 120), (150, 112, 76)

X = 660.0
MOON_Y, PYRAMID_Y = 590.0, 1500.0
YEAR = (PYRAMID_Y - MOON_Y) / (1969 + 2560)
HER = MOON_Y + (1969 + 50) * YEAR
KNOT = 500 * YEAR
SPEED = 2 * (HER - MOON_Y) / 8.4


def span(t: float, start: float, seconds: float) -> float:
    """Eased progress of a move that starts at `start`."""
    return ease((t - start) / seconds)


@lru_cache(maxsize=64)
def lettering(text: str, size: int) -> np.ndarray:
    """A word's coverage, 0 to 1."""
    font = ImageFont.truetype(FONT, size)
    left, top, right, bottom = font.getbbox(text)
    image = Image.new("L", (right - left + 4, bottom - top + 4))
    ImageDraw.Draw(image).text((2 - left, 2 - top), text, 255, font=font)
    return np.asarray(image, np.float32) / 255.0


def write(stage: Stage, x: float, y: float, text: str, size: float, color, alpha: float = 1.0) -> None:
    """Ink a word centered on a stage point."""
    px = int(size * stage.zoom)
    if px < 7 or alpha <= 0:
        return
    m = lettering(text, px)
    cx, cy = stage.pts((x, y)).astype(int)
    h, w = m.shape
    x0, y0 = cx - w // 2, cy - h // 2
    a, b, c, d = max(0, x0), max(0, y0), min(W, x0 + w), min(H, y0 + h)
    if c <= a or d <= b:
        return
    part = stage.c[b:d, a:c]
    part += (np.array(color, np.float32) - part) * (m[b - y0 : d - y0, a - x0 : c - x0] * alpha)[..., None]


def box(stage: Stage, x0, y0, x1, y1, color, **kw) -> None:
    """A rectangle of paper."""
    stage.sheet([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], color, **kw)


def tag(stage: Stage, x: float, y: float, text: str, size: float, alpha: float = 1.0, color=CREAM, ink=INK) -> None:
    """A paper label with its words."""
    if alpha <= 0:
        return
    half = lettering(text, int(size)).shape[1] / 2 + 18
    box(stage, x - half, y - size * 0.8, x + half, y + size * 0.8, color, alpha=alpha, drop=8)
    write(stage, x, y, text, size, ink, alpha)


def sky(stage: Stage, t: float) -> None:
    """Night falling to dusk, stars, dunes, and the pyramid."""
    for k in range(9):
        c = mix(NIGHT, NIGHT_LOW, k / 6) if k < 7 else mix(NIGHT_LOW, DUSK, (k - 6) / 2)
        top = -700 + k * 230 if k else -900
        wave = [(x, top + 26 * math.sin(x / 190 + k * 1.7)) for x in range(-500, W + 700, 120)]
        stage.sheet([*wave, (W + 600, H + 500), (-500, H + 500)], c, shadow=0.1, drop=6, edge=0.05)
    for i in range(46):
        x, y = (i * 277) % 1180 - 50, 120 + (i * 131) % 1100
        r = 4 + 3 * max(0.0, math.sin(t * 2.3 + i * 1.9))
        stage.flat([(x, y - r * 2), (x + r * 0.5, y - r * 0.5), (x + r * 2, y), (x + r * 0.5, y + r * 0.5), (x, y + r * 2), (x - r * 0.5, y + r * 0.5), (x - r * 2, y), (x - r * 0.5, y - r * 0.5)], CREAM, 0.75)
    stage.sheet(spline([(-300, 1640), (100, 1520), (420, 1610), (760, 1680), (1100, 1560), (1400, 1650), (1400, 2500), (-300, 2500)], steps=8), SAND_DARK, drop=14)
    stage.sheet([(X, PYRAMID_Y), (X + 320, 1800), (X - 360, 1800)], STONE, drop=16)
    stage.sheet([(X, PYRAMID_Y), (X + 320, 1800), (X + 90, 1800)], STONE_DARK, shadow=0, edge=0.1)
    for k in range(1, 7):
        y = PYRAMID_Y + k * 42
        stage.line([(X - (y - PYRAMID_Y) * 1.2, y), (X + (y - PYRAMID_Y) * 1.06, y)], STONE_DARK, 4, 0.7)
    stage.sheet(spline([(-300, 1790), (200, 1700), (520, 1790), (900, 1740), (1400, 1800), (1400, 2500), (-300, 2500)], steps=8), SAND, drop=14)


def moon(stage: Stage, t: float) -> None:
    """A crescent Moon on the rope's top and the rocket that lands on it."""
    cx, cy = X, MOON_Y - 6
    outer = oval(cx, cy - 92, 150, 110, a0=10, a1=170, n=36)
    inner = oval(cx, cy - 112, 148, 68, a0=165, a1=15, n=36)
    stage.sheet(np.vstack([outer, inner]), (232, 228, 208), drop=16)
    for dx, dy, r in ((-90, -34, 12), (30, -12, 16), (96, -42, 9)):
        stage.flat(oval(cx + dx, cy + dy, r, r * 0.6), (192, 188, 182))
    # The rocket flies in from the side, so it is seen from the first frame under a caption that covers the sky above.
    land = span(t, -0.3, 1.8)
    x, y = mix(cx + 320, cx - 30, land), mix(cy - 62, cy - 92, land) - 46 * math.sin(math.pi * land)
    lean = math.radians(-72 * (1 - ease((land - 0.55) / 0.45)))
    spin = np.array(((math.cos(lean), math.sin(lean)), (-math.sin(lean), math.cos(lean))))
    middle = np.array((x, y - 50))

    def turned(points) -> np.ndarray:
        return (np.asarray(points, np.float64) - middle) @ spin + middle

    if land < 1:
        flick = 1 + 0.25 * math.sin(t * 40)
        stage.sheet(turned(spline([(x - 18, y + 4), (x, y + 74 * flick), (x + 18, y + 4)])), RED, shadow=0.1, drop=4)
        stage.flat(turned(spline([(x - 8, y + 6), (x, y + 44 * flick), (x + 8, y + 6)])), GOLD)
    for side in (-1, 1):
        stage.sheet(turned([(x + side * 20, y - 40), (x + side * 46, y + 10), (x + side * 20, y - 4)]), RED, drop=5)
    stage.sheet(turned(spline([(x - 26, y), (x - 28, y - 62), (x, y - 118), (x + 28, y - 62), (x + 26, y)])), WHITE, drop=9)
    stage.sheet(turned(oval(x, y - 64, 13, 13)), TURQ_DARK, drop=3)
    flag = span(t, 2.3, 0.5)
    if flag > 0:
        fx = cx + 70
        stage.line([(fx, cy - 2), (fx, cy - 2 - 74 * flag)], INK, 5)
        wave = 5 * math.sin(t * 5)
        stage.sheet([(fx, cy - 76 * flag), (fx + 50 * flag, cy - 68 * flag + wave), (fx, cy - 44 * flag)], RED, drop=4)


def rope(stage: Stage, t: float, lit_up: int, lit_down: int) -> None:
    """The rope, its twist, and a knot every 500 years from her; the counted ones carry their number."""
    stage.line([(X, MOON_Y), (X, PYRAMID_Y + 4)], ROPE_DARK, 20)
    stage.line([(X - 3, MOON_Y), (X - 3, PYRAMID_Y + 4)], ROPE, 12)
    for k in range(int((PYRAMID_Y - MOON_Y) / 30)):
        y = MOON_Y + 14 + k * 30
        stage.line([(X - 8, y + 8), (X + 6, y - 6)], ROPE_DARK, 4)
    for side, count, lit in ((-1, 4, lit_up), (1, 5, lit_down)):
        for k in range(1, count + 1):
            y = HER + side * k * KNOT
            on = lit >= k
            stage.sheet(oval(X, y, 24, 17, turn=-20), GOLD if on else ROPE, drop=6)
            stage.line([(X - 14, y + 6), (X + 14, y - 8)], ROPE_DARK, 4)
            if on:
                stage.sheet(oval(X + 62, y, 30, 30), CREAM, drop=6)
                write(stage, X + 62, y, str(k), 38, RED)


def beetle(stage: Stage, x: float, y: float, s: float, t: float, color, heading: float, walking: float, carry: str = "") -> None:
    """A scarab seen from above: six walking legs, a split shell, two eyes; `heading` is 1 up and -1 down."""
    step = math.sin(t * 22) * walking
    for side in (-1, 1):
        for i, ly in enumerate((-18, 4, 24)):
            swing = 9 * step * (1 if (i + (side > 0)) % 2 else -1)
            knee = (x + side * 40 * s, y + (ly + swing) * s)
            stage.line([(x + side * 20 * s, y + ly * s), knee, (x + side * 48 * s, y + (ly + swing - 12 * heading) * s)], INK, 7 * s)
    h = -heading
    stage.sheet(oval(x, y + h * 34 * s, 20 * s, 17 * s), INK, drop=5)
    for side in (-1, 1):
        stage.line([(x + side * 8 * s, y + h * 44 * s), (x + side * 22 * s, y + h * (60 + 4 * step) * s)], INK, 4 * s)
        stage.sheet(oval(x + side * 10 * s, y + h * 40 * s, 8 * s, 8 * s), WHITE, shadow=0.1, drop=2)
        stage.flat(oval(x + side * 10 * s, y + h * 43 * s, 4 * s, 4 * s), INK)
    stage.sheet(oval(x, y, 30 * s, 36 * s), color, drop=9)
    stage.line([(x, y - 30 * s), (x, y + 30 * s)], INK, 4 * s)
    stage.flat(oval(x - 13 * s, y - 14 * s, 7 * s, 12 * s, turn=20), (255, 255, 255), 0.5)
    if carry == "flag":
        stage.line([(x + 24 * s, y), (x + 24 * s, y - 70 * s)], INK, 5 * s)
        stage.sheet([(x + 24 * s, y - 70 * s), (x + 62 * s, y - 58 * s), (x + 24 * s, y - 44 * s)], RED, drop=4)
    elif carry == "stone":
        box(stage, x - 22 * s, y - 24 * s, x + 22 * s, y + 6 * s, STONE, drop=7)


def hand(stage: Stage, x: float, y: float, turn: float, grip: bool = False) -> None:
    """A small hand: a palm with a thumb, closed around the rope when `grip`."""
    stage.sheet(oval(x, y, 20, 25 if not grip else 22, turn=turn), SKIN, drop=6)
    if grip:
        for k in (-10, 2, 14):
            stage.line([(x - 4, y + k), (x + 16, y + k - 2)], SKIN_DARK, 4)
        stage.sheet(oval(x - 6, y - 20, 8, 15, turn=55), SKIN, shadow=0.2, drop=3)
    else:
        stage.sheet(oval(x - 17, y - 8, 8, 16, turn=-40 + turn), SKIN, shadow=0.2, drop=3)


def queen(stage: Stage, t: float, look, mouth: str, arm: float) -> None:
    """The queen on her plank, one hand on the rope; `look` moves head and eyes, `arm` raises the free hand."""
    py = HER
    sway = 4 * math.sin(t * 1.7)
    cx = 400 + sway
    kick = math.sin(t * 2.4)
    for side, ph in ((-1, kick), (1, -kick)):
        leg, _, _ = tube([(cx + side * 34, py - 8), (cx + side * 52, py + 30), (cx + side * 50 + ph * 14, py + 138)], [24, 18, 11])
        stage.sheet(leg, SKIN, drop=10)
        foot = (cx + side * 54 + ph * 14, py + 148)
        stage.sheet(oval(foot[0] + side * 8, foot[1], 26, 13, turn=side * 15), SKIN, drop=5)
        stage.line([(foot[0] - 14, foot[1] + 12), (foot[0] + side * 30, foot[1] + 10)], GOLD, 8)
        stage.line([(foot[0] - 6, foot[1] - 10), (foot[0] + side * 10, foot[1] + 8)], GOLD, 5)
    box(stage, 210, py - 4, X + 34, py + 24, (132, 84, 66), drop=16)
    stage.line([(230, py + 8), (X + 20, py + 8)], (98, 62, 54), 4)
    # The skirt folds over the plank's front.
    stage.sheet(spline([(cx - 50, py - 120), (cx + 50, py - 120), (cx + 82, py + 4), (cx + 62, py + 58), (cx + 20, py + 40), (cx - 30, py + 62), (cx - 84, py + 30), (cx - 78, py - 10)], steps=6), WHITE, drop=12)
    for dx in (-40, -8, 30):
        stage.line(spline([(cx + dx * 0.4, py - 104), (cx + dx, py - 30), (cx + dx * 1.3, py + 40)], closed=False), (200, 196, 204), 4)
    box(stage, cx - 52, py - 134, cx + 52, py - 108, GOLD, drop=5)
    box(stage, cx - 14, py - 112, cx + 14, py - 30, TURQ, drop=4)
    tilt = look[0] * 7
    hx, hy = cx + look[0] * 10, py - 300 + look[1] * 14 + 3 * math.sin(t * 2.1)
    # Hair behind the neck and face.
    stage.sheet(spline([(hx - 96, hy - 40), (hx - 40, hy - 108), (hx + 50, hy - 106), (hx + 100, hy - 30), (hx + 112, hy + 92), (hx + 62, hy + 108), (hx, hy + 40), (hx - 66, hy + 110), (hx - 112, hy + 88)], steps=8), HAIR, drop=14)
    torso = [(cx - 62, py - 216), (cx - 24, py - 232), (cx + 24, py - 232), (cx + 62, py - 216), (cx + 46, py - 128), (cx - 46, py - 128)]
    stage.sheet(spline(torso, steps=5), WHITE, drop=10)
    stage.sheet([(hx - 20, hy + 46), (hx + 20, hy + 46), (cx + 24, py - 212), (cx - 24, py - 212)], SKIN_DARK, shadow=0.15, drop=4)
    stage.sheet(np.vstack([oval(cx, py - 224, 78, 62, a0=0, a1=180), oval(cx, py - 226, 30, 18, a0=180, a1=0)]), TURQ, drop=8)
    stage.line(oval(cx, py - 224, 58, 46, a0=8, a1=172), GOLD, 9)
    stage.line(oval(cx, py - 226, 40, 29, a0=8, a1=172), RED, 7)
    # Her left arm reaches to the rope; the free arm rests or lifts.
    reach, _, _ = tube([(cx + 56, py - 204), (cx + 140, py - 160), (X - 18, py - 190)], [19, 15, 11])
    stage.sheet(reach, SKIN, drop=10)
    hand(stage, X - 4, py - 192, 80, grip=True)
    end = mix((cx - 116, py - 70), (cx - 150, py - 262), arm)
    free, _, _ = tube([(cx - 56, py - 204), (cx - 128, py - 156 - 20 * arm), end], [19, 15, 11])
    stage.sheet(free, SKIN, drop=10)
    stage.line(oval(mix(cx - 118, cx - 143, arm), mix(py - 92, py - 232, arm), 15, 7), GOLD, 8)
    hand(stage, end[0], end[1] + mix(14, -14, arm), mix(10, -20, arm))
    stage.sheet(spline([(hx - 66, hy - 30), (hx - 40, hy - 70), (hx + 40, hy - 70), (hx + 68, hy - 28), (hx + 56, hy + 30), (hx + 24, hy + 62), (hx, hy + 70), (hx - 26, hy + 62), (hx - 58, hy + 30)], steps=8), SKIN, drop=8)
    blink = 0.12 if (t % 3.1) < 0.12 else 1.0
    for side in (-1, 1):
        ex, ey = hx + side * 29 + tilt, hy - 6
        stage.sheet(spline([(ex - 21, ey), (ex, ey - 13 * blink), (ex + 21, ey - 2), (ex, ey + 11 * blink)], steps=8), WHITE, shadow=0.05, drop=2)
        if blink > 0.5:
            stage.flat(oval(ex + look[0] * 8, ey + look[1] * 5, 8.5, 9.5), INK)
            stage.flat(oval(ex + look[0] * 8 - 3, ey + look[1] * 5 - 4, 3, 3), (255, 255, 255))
        stage.line(spline([(ex - 22, ey + 1), (ex, ey - 14 * blink), (ex + 21, ey - 3), (ex + side * 34, ey - 6 if side > 0 else ey + 2)] if side > 0 else [(ex - 34, ey - 6), (ex - 21, ey - 2), (ex, ey - 14 * blink), (ex + 22, ey + 1)], closed=False), INK, 6)
        stage.line(spline([(ex - 20, ey - 26 - look[1] * 3), (ex, ey - 32 - look[1] * 3), (ex + 20, ey - 26 - look[1] * 3)], closed=False), HAIR, 6)
        stage.flat(oval(hx + side * 40, hy + 24, 15, 9), BLUSH, 0.5)
    stage.line(spline([(hx + tilt + 1, hy - 2), (hx + tilt + 6, hy + 22), (hx + tilt - 4, hy + 25)], closed=False), SKIN_DARK, 4)
    my = hy + 44
    if mouth == "open":
        stage.flat(spline([(hx - 18 + tilt, my - 3), (hx + tilt, my + 18), (hx + 18 + tilt, my - 3), (hx + tilt, my)]), (112, 40, 52))
    else:
        stage.line(spline([(hx - 17 + tilt, my - 1), (hx + tilt, my + (8 if mouth == "smile" else 3)), (hx + 17 + tilt, my - 3)], closed=False), (156, 50, 58), 7)
    # Straight fringe, side locks, headband, and the little cobra.
    stage.sheet(spline([(hx - 72, hy - 34), (hx - 46, hy - 90), (hx + 46, hy - 90), (hx + 72, hy - 34), (hx + 40, hy - 46), (hx, hy - 48), (hx - 40, hy - 46)], steps=6), HAIR, drop=4)
    for side in (-1, 1):
        stage.sheet(spline([(hx + side * 58, hy - 48), (hx + side * 86, hy - 20), (hx + side * 96, hy + 90), (hx + side * 70, hy + 96), (hx + side * 62, hy + 20)], steps=6), HAIR, drop=5)
        for k in (44, 62, 80):
            stage.line([(hx + side * 70, hy + k), (hx + side * 92, hy + k)], GOLD, 5)
    stage.line(spline([(hx - 76, hy - 50), (hx, hy - 70), (hx + 76, hy - 50)], closed=False), GOLD, 13)
    stage.line(spline([(hx, hy - 68), (hx + 9, hy - 92), (hx - 2, hy - 108)], closed=False), GOLD, 8)
    stage.sheet(oval(hx - 4, hy - 111, 9, 11), GOLD, drop=3)
    stage.flat(oval(hx, hy - 66, 6, 6), RED)


def fold(stage: Stage, t: float, at: dict) -> None:
    """The two ways laid side by side from her years: the upper one flips down, and the gap is what it lacks."""
    start = at["to"]
    if t < start or t >= at["know"]:
        return
    grow = span(t, start, 0.5)
    lower, upper = PYRAMID_Y - HER, HER - MOON_Y
    box(stage, 772, HER, 830, HER + lower * grow, STONE, drop=10)
    flip = span(t, at["half"] - 1.0, 0.8)
    a, b = HER - upper * grow, HER
    top, bottom = mix(a, HER, flip), mix(b, HER + upper, flip)
    x = mix(772.0, 852.0, flip)
    box(stage, x, top, x + 58, bottom, (206, 216, 236), drop=10)
    for k in range(1, 5):
        if k * KNOT < lower * grow:
            stage.line([(772, HER + k * KNOT), (830, HER + k * KNOT)], INK, 4)
        if flip >= 1:
            stage.line([(852, HER + k * KNOT), (910, HER + k * KNOT)], INK, 4)
    if flip >= 1:
        gap = span(t, at["half"] - 0.2, 0.4)
        y0, y1 = HER + upper, HER + lower
        box(stage, 852, y0, 852 + 58 * gap, y1, RED, drop=6)
        stage.line([(766, y1), (916, y1)], RED, 8, gap)
        tag(stage, 832, y1 + 52, "500 more", 36, gap, RED, CREAM)
    tag(stage, 800, HER - 34, "to her", 34, grow)


def draw(t: float, at: dict) -> np.ndarray:
    """The whole picture at `t` seconds."""
    # The Moon clears a three-line caption, and the pyramid's numbers clear the foot of the screen where apps write.
    WHOLE_ROPE = (540, 877, 0.8)
    leave = at["up"]
    far_up, far_down = HER - MOON_Y, PYRAMID_Y - HER
    went = max(0.0, t - leave) * SPEED
    y_up = MOON_Y + abs(far_up - min(went, 2 * far_up))
    y_down = PYRAMID_Y - abs(far_down - min(went, 2 * far_down))
    home_up = leave + 2 * far_up / SPEED
    home_down = leave + 2 * far_down / SPEED

    # The camera: the whole rope, or close on whoever the line is about.
    shots = [(0.0, WHOLE_ROPE), (at["no"], (450, 720, 1.5)), (leave - 0.1, WHOLE_ROPE),
             (leave + 3.2, (470, 660, 1.7)), (leave + 4.7, (500, 1600, 1.8)), (leave + 6.1, WHOLE_ROPE),
             (home_up - 0.5, (540, 720, 1.3)), (at["four"] - 0.1, WHOLE_ROPE), (at["know"] - 0.1, (500, 560, 1.2))]
    i = max(k for k, (start, _) in enumerate(shots) if t >= start)
    x, y, z = shots[i][1]
    u = t - shots[i][0]
    z *= 1.0 + 0.012 * min(u, 4.0)
    stage = Stage(x, y, z)
    sky(stage, t)
    moon(stage, t)
    lit_up = int(np.clip((t - at["four"]) / 0.22 + 1, 0, 4)) if t >= at["four"] else 0
    lit_down = int(np.clip((t - at["five"]) / 0.2 + 1, 0, 5)) if t >= at["five"] else 0
    if t >= at["know"]:
        lit_up = lit_down = 0
    rope(stage, t, lit_up, lit_down)

    tag(stage, 300, MOON_Y - 80, "Moon, 1969", 40, span(t, at["moon"] - 0.1, 0.25))
    tag(stage, 400, PYRAMID_Y - 10, "about 2560 BC", 40, span(t, at["pyramid"] - 0.1, 0.25))

    look, mouth, arm = (0.0, 0.0), "smile", 0.0
    if at["moon"] - 0.4 < t < at["pyramid"] - 0.5:
        look, mouth = (0.7, -1.0), "open"
    elif at["pyramid"] - 0.5 <= t < at["no"]:
        look, mouth = (0.8, 1.0), "open"
    elif at["no"] <= t < leave:
        look, mouth, arm = (-0.6, 0.2), "smile", span(t, at["no"] + 0.2, 0.3)
    elif leave <= t < home_up:
        first = t < at["down"]
        look = (0.8, -1.0) if first else (0.8, 1.0)
    elif home_up <= t < at["four"]:
        look, mouth, arm = (0.6, 0.1), "open", spring((t - home_up) * 1.6)
    elif at["four"] <= t < at["to"]:
        look = (0.8, -1.0) if t < at["five"] else (0.8, 1.0)
    elif at["to"] <= t < at["know"]:
        look, mouth = (0.9, 0.8), "open" if t > at["half"] else "smile"
    elif t >= at["know"]:
        look, arm = (0.0, -0.1), span(t, at["race"] - 0.2, 0.25) * (1 - span(t, at["race"] + 0.6, 0.4))
        mouth = "open" if t > at["race"] else "smile"
    queen(stage, t, look, mouth, arm)
    # In the close look down her name would peek out from under the caption.
    if stage.eye[1] < 1200:
        tag(stage, 250 if stage.zoom < 1.5 else 292, HER + 66, "Cleopatra", 36)

    green, blue = (64, 156, 104), (70, 118, 190)
    if t < leave:
        # Both pop up on the plank beside her, then walk along it to the rope.
        born = spring((t - at["no"] - 0.25) * 2.2)
        if born > 0:
            go = span(t, at["no"] + 1.0, leave - at["no"] - 1.0)
            for k, c in enumerate((green, blue)):
                bx = mix(228 + k * 66, X - 26 + k * 52, go)
                by = mix(HER - 34, HER - 30 + k * 60, go) - 6 * abs(math.sin(t * 9 + k * 2)) * (go < 1)
                beetle(stage, bx, by, 0.85 * born, t, c, 1 - 2 * k, float(go > 0))
    elif t < at["know"]:
        walking_up, walking_down = float(t < home_up), float(t < home_down)
        beetle(stage, X - 26, min(y_up, HER - 30), 0.95, t, green, 1 if went < far_up else -1, walking_up,
               "flag" if went >= far_up else "")
        beetle(stage, X + 26, max(y_down, HER + 30), 0.95, t, blue, -1 if went < far_down else 1, walking_down,
               "stone" if went >= far_down else "")
    else:
        run = max(0.0, t - at["race"]) * SPEED * 1.6
        beetle(stage, X - 26, max(HER - 30 - run, MOON_Y + 20), 0.95, t, green, 1, float(t > at["race"]), "flag")
        beetle(stage, X + 26, min(HER + 30 + run, PYRAMID_Y - 20), 0.95, t, blue, -1, float(t > at["race"]), "stone")
    if home_up <= t < at["four"]:
        tag(stage, X + 90, HER - 100, "1st!", 54, spring((t - home_up) * 2), GOLD)
    fold(stage, t, at)
    if t >= at["open"]:
        u = spring((t - at["open"]) / 0.5)
        front = Stage()
        front.c = stage.c
        tag(front, 540, 660, "moody.tools", 62 * min(1.08, u), min(1.0, u * 2), INK, CREAM)
    return np.clip(stage.c, 0, 255)


@kind(arrive="cut", sound="none", moves=True)
def ropeofyears(ctx: Ctx, el: Element) -> None:
    """V89's picture. Field: `cues`, the named moments as word cues."""
    at = {name: ctx.cue(value) / ctx.fps for name, value in el.get("cues").items()}
    ctx.canvas[:] = draw(ctx.f / ctx.fps, at)


KINDS = {"ropeofyears": ropeofyears}
