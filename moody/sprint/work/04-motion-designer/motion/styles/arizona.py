# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V79's one kind, `journey`: one numbered stone from London Bridge to Arizona, in cut paper.

The stone is the character and is one drawing, `stone`, at every size, so the viewer follows the same one from the
crane to the ship, the truck, and the new bridge. The bridge is one drawing too, `bridge`, with a gap where the stone
belongs, over the Thames and over the desert lake. The voyage is drawn on Natural Earth's coasts, painted once as paper
land and framed by a camera that follows the ship. Paper shapes and their shadows are `dragon.py`'s `Stage`.
"""

import math
import sys
from functools import lru_cache
from pathlib import Path

import cv2
import numpy as np
from motionkit import naturalearth
from motionkit.elements import Ctx, Element, kind
from PIL import Image, ImageDraw, ImageFont

sys.path.insert(0, str(Path(__file__).parent))
from dragon import H, W, Stage, ease, mix, oval, spline, spring  # noqa: E402

GRANITE, GRANITE_DARK, INK = (214, 204, 188), (160, 148, 142), (42, 30, 44)
RED, CREAM, SAGE, SAGE_DARK = (204, 62, 56), (250, 238, 212), (104, 148, 108), (70, 112, 86)
SAND, SAND_DARK, MESA = (228, 176, 108), (196, 132, 84), (168, 92, 84)
RIVER, RIVER_DARK = (86, 112, 140), (62, 84, 116)
FONT = "/usr/share/fonts/truetype/archivo-black/ArchivoBlack-Regular.ttf"
WATER = 1300


def span(t: float, start: float, seconds: float) -> float:
    """Eased progress of a move that starts at `start`."""
    return ease((t - start) / seconds)


def rect(stage: Stage, x0, y0, x1, y1, color, **kw) -> None:
    """A rectangle of paper."""
    stage.sheet([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], color, **kw)


@lru_cache(maxsize=64)
def lettering(text: str, size: int) -> np.ndarray:
    """A word's coverage, 0 to 1."""
    font = ImageFont.truetype(FONT, size)
    x0, y0, x1, y1 = font.getbbox(text)
    image = Image.new("L", (x1 - x0 + 4, y1 - y0 + 4))
    ImageDraw.Draw(image).text((2 - x0, 2 - y0), text, font=font, fill=255)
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


def stone(stage: Stage, x: float, y: float, s: float, t: float, mood: str = "calm", look=(0.0, 0.0), number: float = 1.0, turn: float = 0.0) -> None:
    """The stone, `(x, y)` its middle and `s` 1 about 320 px wide; `mood` sets brows and mouth, `number` how much is painted."""
    c, si = math.cos(math.radians(turn)), math.sin(math.radians(turn))

    def at(pairs):
        return np.asarray(pairs, np.float64) * s @ np.array([[c, si], [-si, c]]) + (x, y)

    drop = max(2, int(10 * s))
    stage.sheet(at([(-160, -104), (-146, -118), (150, -114), (163, -98), (158, 108), (142, 118), (-150, 114), (-164, 100)]), GRANITE, drop=drop)
    stage.sheet(at([(-160, -104), (-146, -118), (150, -114), (163, -98), (140, -92), (-142, -94)]), (240, 232, 214), shadow=0.1, drop=2)
    stage.sheet(at([(140, -92), (163, -98), (158, 108), (142, 118), (132, 96)]), GRANITE_DARK, shadow=0.1, drop=2)
    for dx, dy, r in ((-120, 60, 7), (-96, 86, 4), (100, -62, 6), (118, 40, 5), (-128, -50, 4), (70, 92, 6), (-40, -70, 3)):
        stage.flat(at(oval(dx, dy, r, r, n=8)), GRANITE_DARK)
    blink = max(0.08, 1.0 - max(0.0, 1 - abs((t % 2.9) - 2.5) / 0.11))
    for side in (-1, 1):
        ex = side * 56
        stage.sheet(at(oval(ex, -30, 34, 38 * blink)), CREAM, shadow=0.25, drop=max(1, int(3 * s)))
        if blink > 0.3:
            stage.flat(at(oval(ex + look[0] * 13, -30 + look[1] * 13, 16, 20 * blink)), INK)
            stage.flat(at(oval(ex + look[0] * 13 - 6, -38 + look[1] * 13, 6, 6, n=10)), (255, 255, 255))
        inner = {"worried": -26, "happy": -8, "calm": 0}[mood]
        stage.line(at([(ex - side * 30, -82 + inner), (ex + side * 30, -82 + (6 if mood == "worried" else 0))]), INK, 10 * s)
    if mood == "happy":
        stage.sheet(at([(-36, 14), (36, 14), (24, 40), (0, 48), (-24, 40)]), INK, shadow=0, drop=1)
    elif mood == "worried":
        stage.line(at(oval(0, 38, 30, 18, a0=200, a1=340)), INK, 9 * s)
    else:
        stage.line(at(oval(0, 14, 28, 15, a0=25, a1=155)), INK, 9 * s)
    for side in (-1, 1):
        stage.flat(at(oval(side * 98, 8, 17, 11)), (226, 140, 130), 0.75)
    if number > 0:
        stage.sheet(at([(-60, 58), (60, 56), (62, 108), (-58, 110)]), CREAM, shadow=0.1, drop=1, alpha=min(1.0, number * 3))
        px, py = at([(0, 84)])[0]
        write(stage, px, py, "417"[: max(1, int(number * 3 + 0.01))], 46 * s, RED)


def water(stage: Stage, t: float, top: float, light, dark) -> None:
    """A river or lake from `top` down, with slow paper ripples."""
    rect(stage, -400, top, W + 400, H + 300, light, drop=4)
    for row in range(8):
        y = top + 50 + row * 82
        pts = [(x, y + 12 * math.sin(x * 0.019 + t * 1.8 + row * 2.3)) for x in range(-400, W + 401, 30)]
        stage.line(pts, mix(dark, light, row % 2 * 0.4), 9)
    for k in range(14):
        x, y = (k * 217 + t * 22) % (W + 200) - 100, top + 70 + (k * 131) % 480
        stage.line([(x, y), (x + 56, y)], (206, 220, 232), 7, 0.7)


def london(stage: Stage, t: float) -> None:
    """A pink evening over the city: clouds, roofs, a dome, and a clock tower."""
    stage.c[:] = np.array((150, 140, 176), np.float32)
    for y, color in ((520, (186, 154, 176)), (760, (226, 170, 164)), (960, (244, 196, 156))):
        rect(stage, -400, y, W + 400, H, color, shadow=0, edge=0)
    stage.sheet(oval(190, 700, 92, 92), (252, 226, 170), shadow=0.1)
    for x0, y0, sp in ((640, 640, 14), (60, 860, -10), (900, 800, 9)):
        x = x0 + sp * t
        for dx, dy, r in ((0, 0, 44), (50, -16, 56), (108, 4, 40)):
            stage.sheet(oval(x + dx, y0 + dy, r, r * 0.7), (240, 214, 208), shadow=0.12)
    far = (116, 98, 138)
    for i, (x, w, h) in enumerate(((-60, 150, 150), (100, 110, 210), (220, 130, 130), (560, 120, 170), (690, 150, 120), (940, 180, 190))):
        rect(stage, x, WATER - 130 - h, x + w, WATER, far if i % 2 else (132, 112, 150), shadow=0.2)
    stage.sheet(oval(435, WATER - 250, 120, 120, a0=180, a1=360), far)
    rect(stage, 315, WATER - 252, 555, WATER, far)
    rect(stage, 424, WATER - 420, 446, WATER - 360, far)
    rect(stage, 830, WATER - 450, 920, WATER, (104, 86, 128))
    stage.sheet([(820, WATER - 450), (875, WATER - 570), (930, WATER - 450)], (90, 74, 116))
    stage.sheet(oval(875, WATER - 400, 32, 32), CREAM, shadow=0.15)
    stage.line([(875, WATER - 400), (875, WATER - 424)], INK, 5)
    stage.line([(875, WATER - 400), (892, WATER - 392)], INK, 6)


def desert(stage: Stage, t: float, scroll: float = 0.0) -> None:
    """A hot sky, a sun, mesas, sand, and saguaros that pass by as `scroll` grows."""
    stage.c[:] = np.array((104, 168, 196), np.float32)
    for y, color in ((560, (150, 192, 196)), (780, (232, 206, 164)), (940, (248, 196, 128))):
        rect(stage, -400, y, W + 400, H, color, shadow=0, edge=0)
    stage.glow(200, 690, 210, (255, 200, 120), 0.5 + 0.05 * math.sin(t * 2))
    stage.sheet(oval(200, 690, 96, 96), (255, 232, 160), shadow=0.1)
    for x, w, h in ((80, 300, 170), (560, 260, 250), (940, 340, 150), (1460, 300, 220)):
        x = (x - scroll * 0.15) % 1800 - 250
        stage.sheet([(x - 60, 1120), (x + 20, 1120 - h), (x + w - 40, 1120 - h + 14), (x + w + 60, 1120)], MESA)
        stage.line([(x + 10, 1120 - h * 0.55), (x + w - 10, 1120 - h * 0.55)], (196, 122, 98), 14)
    rect(stage, -400, 1100, W + 400, H + 300, SAND)
    stage.sheet(spline([(-400, 1500), (200, 1440), (640, 1530), (1500, 1450), (1500, 2300), (-400, 2300)]), SAND_DARK)
    for x, y, s in ((70, 1180, 0.9), (900, 1150, 0.65), (1330, 1210, 1.05), (640, 1135, 0.4)):
        cactus(stage, (x - scroll * (0.4 + 0.3 * s)) % 1500 - 180, y, s)


def cactus(stage: Stage, x: float, y: float, s: float) -> None:
    """A saguaro standing at `(x, y)`."""
    stage.flat(oval(x + 20 * s, y, 90 * s, 16 * s), (150, 96, 76), 0.5)
    for pts in (((0, 0), (0, -330)), ((0, -130), (-90, -135), (-95, -240)), ((0, -180), (88, -185), (92, -290))):
        line = [(x + a * s, y + b * s) for a, b in pts]
        stage.line(line, SAGE_DARK, 66 * s)
        stage.line([(a - 8 * s, b) for a, b in line], SAGE, 42 * s)
    stage.sheet(oval(x, y - 366 * s, 17 * s, 13 * s), (232, 120, 140), drop=3)


ARCHES = 5
LEFT, RIGHT, DECK = -10, 1090, 1100
SLOT = (540.0, 1172.0)
SLOT_S = 0.6


def bridge(stage: Stage, t: float, gap: float = 0.0, sag: float = 0.0) -> None:
    """Five granite arches with a parapet; `gap` opens the stone's place at the middle, `sag` bends it under load."""
    step = (RIGHT - LEFT) / ARCHES

    def bend(x):
        return sag * math.exp(-(((x - 540) / 260) ** 2))

    top = [(x, DECK + bend(x)) for x in np.linspace(LEFT, RIGHT, 30)]
    under = []
    for i in range(ARCHES - 1, -1, -1):
        cx = LEFT + step * (i + 0.5)
        r = step / 2 - 22
        under += [(cx + step / 2, WATER + 40), (cx + r, WATER + 40)]
        under += [(cx + r * math.cos(a), WATER + 30 - r * 0.92 * math.sin(a) + bend(cx)) for a in np.linspace(0, math.pi, 16)]
        under += [(cx - r, WATER + 40), (cx - step / 2, WATER + 40)]
    stage.sheet(top + under, GRANITE, drop=16, shadow=0.4)
    for i in range(ARCHES):
        cx = LEFT + step * (i + 0.5)
        r = step / 2 - 10
        stage.line([(cx + r * math.cos(a), WATER + 30 - r * 0.95 * math.sin(a) + bend(cx)) for a in np.linspace(0, math.pi, 20)], GRANITE_DARK, 7)
    stage.line([(x, y + 26) for x, y in top], GRANITE_DARK, 8)
    for x, y in top[1::2]:
        stage.line([(x, y - 4), (x, y - 36)], GRANITE, 12)
    stage.line([(x, y - 40) for x, y in top], (240, 232, 214), 16)
    for i in range(1, ARCHES):
        x = LEFT + step * i
        stage.sheet([(x - 28, WATER + 46), (x, WATER - 36), (x + 28, WATER + 46)], GRANITE_DARK)
    if gap > 0:
        x, y = SLOT[0], SLOT[1] + bend(540)
        rect(stage, x - 101, y - 72, x + 101, y + 72, mix(GRANITE, (70, 52, 72), gap), shadow=0, edge=0)


def crane(stage: Stage, x: float, y: float, hook) -> None:
    """A crane's arm from `(x, y)` with a rope down to `hook`."""
    tip = (hook[0] * 0.8 + x * 0.2, 560)
    stage.line([(x, y), (x, 640)], (206, 134, 54), 34)
    stage.line([(x, 640), tip], (228, 156, 60), 26)
    stage.line([(x, 800), (x * 0.5 + tip[0] * 0.5, 600)], (206, 134, 54), 14)
    stage.line([tip, hook], INK, 7)
    stage.sheet(oval(*hook, 17, 17), (228, 156, 60), drop=3)


def hung(stage: Stage, t: float, x: float, y: float, s: float, swing: float, **kw) -> None:
    """The stone hanging from the crane, swinging by `swing` degrees about its hook."""
    top = (x - 240 * math.sin(math.radians(swing)) * s, y - 250 * s)
    crane(stage, 920, WATER + 60, top)
    for side in (-1, 1):
        stage.line([top, (x + side * 140 * s, y - 100 * s)], INK, 7 * s)
    stone(stage, x, y, s, t, turn=swing * 0.5, **kw)


def frame(stage: Stage, x: float, y: float, zoom: float) -> None:
    """Look at `(x, y)` from `zoom` times closer."""
    stage.eye, stage.zoom = np.array((x, y)), zoom


def release(stage: Stage, u: float, leave: float = 0.0) -> None:
    """The crane lets go `u` seconds after the stone is set: the hook rises, the straps fade, and at `leave` it rolls off."""
    top = (SLOT[0], SLOT[1] - 250 * SLOT_S)
    hook = (top[0] + 500 * leave, mix(top[1], 660.0, ease(u / 0.7)))
    crane(stage, 920 + 500 * leave, WATER + 60, hook)
    for side in (-1, 1):
        stage.line([hook, (hook[0] + side * 140 * SLOT_S, hook[1] + 150 * SLOT_S)], INK, 5, 1.0 - u / 0.35)


def scene_leaving(stage: Stage, t: float, at: dict) -> None:
    """The stone swings over the river, then goes back to show its place in the bridge."""
    back = span(t, at["it"] - 0.1, 1.1)
    frame(stage, 540, mix(1000.0, 1060.0, back), mix(1.1, 1.35, back))
    london(stage, t)
    water(stage, t, WATER, RIVER, RIVER_DARK)
    bridge(stage, t, gap=1.0 - span(t, at["it"] + 1.0, 0.2))
    swing = 17 * math.cos(t * 2.6) * math.exp(-t * 0.35)
    x = mix(540 + 190 * math.sin(t * 2.6) * math.exp(-t * 0.35), SLOT[0], back)
    y = mix(880.0, SLOT[1], back)
    s = mix(1.5, SLOT_S, back)
    look = (-math.sin(t * 2.6), 0.4)
    if t < at["it"] + 1.0:
        hung(stage, t, x, y, s, swing * (1 - back), mood="worried" if t < 1.6 else "calm", look=look)
    else:
        release(stage, t - at["it"] - 1.0)
        stone(stage, *SLOT, SLOT_S, t, mood="happy", number=0.0)
        u = span(t, at["it"] + 1.1, 0.5)
        for k in range(20):
            stage.line(oval(*SLOT, 100, 100, a0=k * 18, a1=k * 18 + 10, n=6), CREAM, 8, u)


def bus(stage: Stage, x: float, y: float, t: float, s: float = 1.0) -> None:
    """A red double-decker with its wheels on `y`."""
    y -= 4 * abs(math.sin(t * 9 + x * 0.05))
    rect(stage, x - 90 * s, y - 165 * s, x + 90 * s, y - 20 * s, RED)
    for row in (-145, -82):
        for k in range(4):
            rect(stage, x + (-78 + 42 * k) * s, y + row * s, x + (-46 + 42 * k) * s, y + (row + 38) * s, (206, 232, 236), shadow=0, drop=1)
    for k in (-52, 52):
        stage.sheet(oval(x + k * s, y - 16 * s, 24 * s, 24 * s), INK, drop=3)
        stage.sheet(oval(x + k * s, y - 16 * s, 9 * s, 9 * s), GRANITE, drop=1)


def scene_heavy(stage: Stage, t: float, at: dict) -> None:
    """Traffic piles on, the bridge sags, and then it is tagged as sold."""
    frame(stage, 540, 1060, 1.35)
    london(stage, t)
    water(stage, t, WATER, RIVER, RIVER_DARK)
    load = span(t, at["which"] + 0.4, 1.6)
    sag = 38 * load + 3 * math.sin(t * 17) * load * (t < at["so"])
    bridge(stage, t, sag=sag)
    for k, (start, stop) in enumerate(((-150, 360), (-380, 160), (1230, 700), (1450, 900))):
        u = span(t, at["which"] - 0.6 + 0.25 * k, 2.0)
        x = mix(start, stop, u)
        bus(stage, x, DECK + sag * math.exp(-(((x - 540) / 260) ** 2)) - 40, t * (u < 1 or t < at["so"]), 0.9)
    stone(stage, SLOT[0], SLOT[1] + sag, SLOT_S, t, mood="worried" if t > at["which"] + 0.5 else "calm", look=(0, -1), number=0.0)
    if at["which"] + 1.3 < t:
        for k in range(10):
            u = ((t * 0.9 + k * 0.137) % 1.0)
            x = 450 + (k * 53) % 200
            stage.sheet(oval(x, 1200 + sag + 150 * u, 9 * (1 - u) + 3, 9 * (1 - u) + 3, n=8), GRANITE_DARK, drop=3, alpha=1 - u)
    if t >= at["so"]:
        down = spring((t - at["so"] - 0.1) / 0.9)
        y = mix(150.0, 862.0, down)
        sway = 6 * math.sin((t - at["so"]) * 5) * math.exp(-(t - at["so"]))
        stage.line([(540, -40), (540 + sway, y - 140)], INK, 6)
        stage.sheet(spline([(540 + sway - 250, y - 70), (540 + sway, y - 150), (540 + sway + 250, y - 70), (540 + sway + 240, y + 130), (540 + sway - 240, y + 130)], steps=2), CREAM, drop=16)
        stage.sheet(oval(540 + sway, y - 110, 18, 18), INK, drop=2)
        write(stage, 540 + sway, y - 20, "SOLD", 130, RED)
        write(stage, 540 + sway, y + 82, "1968", 72, INK)


def buyer(stage: Stage, x: float, y: float, t: float, point: float) -> None:
    """A man in a hat and a blue suit, feet on `(x, y)`, one arm rising to point by `point`."""
    stage.flat(oval(x + 30, y + 4, 110, 18), (150, 96, 76), 0.5)
    for side, lean in ((-1, -8), (1, 14)):
        stage.line([(x + side * 24, y - 190), (x + side * 30 + lean, y - 12)], (52, 60, 98), 38)
        stage.sheet(oval(x + side * 30 + lean + 14, y - 10, 34, 16), INK, drop=3)
    stage.sheet(spline([(x - 62, y - 360), (x, y - 384), (x + 66, y - 352), (x + 52, y - 180), (x - 54, y - 176)], steps=6), (68, 92, 138), drop=12)
    stage.sheet([(x - 18, y - 372), (x + 20, y - 372), (x + 2, y - 300)], CREAM, drop=2)
    stage.sheet([(x - 7, y - 362), (x + 9, y - 362), (x + 6, y - 296), (x - 4, y - 296)], RED, drop=2)
    stage.line([(x - 52, y - 340), (x - 90, y - 270), (x - 60, y - 206)], (68, 92, 138), 34)
    stage.sheet(oval(x - 58, y - 198, 18, 20), (224, 164, 124), drop=3)
    hand = (mix(x + 98, x + 176, point), mix(y - 214, y - 420, point))
    stage.line([(x + 54, y - 340), (mix(x + 94, x + 124, point), mix(y - 280, y - 336, point)), hand], (68, 92, 138), 34)
    stage.sheet(oval(*hand, 19, 19), (224, 164, 124), drop=3)
    stage.line([(x + 4, y - 372), (x + 6, y - 400)], (196, 132, 100), 34)
    stage.sheet(oval(x + 8, y - 438, 52, 60), (232, 174, 132), drop=8)
    blink = max(0.1, 1.0 - max(0.0, 1 - abs((t % 3.1) - 2.0) / 0.1))
    for side in (-1, 1):
        stage.flat(oval(x + 14 + side * 19, y - 444, 7, 9 * blink), INK)
        stage.line([(x + 14 + side * 19 - 12, y - 464), (x + 14 + side * 19 + 12, y - 468)], (110, 78, 62), 7)
    stage.line(oval(x + 16, y - 418, 20, 12, a0=20, a1=160), INK, 5)
    stage.sheet(oval(x + 6, y - 484, 92, 17), (120, 82, 66), drop=6)
    stage.sheet(spline([(x - 44, y - 488), (x - 36, y - 552), (x + 6, y - 540), (x + 46, y - 554), (x + 58, y - 488)], steps=6), (138, 96, 74), drop=4)
    stage.line([(x - 40, y - 500), (x + 54, y - 500)], INK, 10)


def scene_buyer(stage: Stage, t: float, at: dict) -> None:
    """A man, his empty town, and the idea that brings people."""
    u = t - at["an"]
    frame(stage, 540, 1140, 1.15)
    desert(stage, t)
    for k, (x, y) in enumerate(((440, 1250), (640, 1205), (860, 1260), (560, 1370), (800, 1390))):
        rect(stage, x - 70, y - 90, x + 70, y, CREAM if k % 2 else (236, 214, 190))
        stage.sheet([(x - 86, y - 88), (x, y - 156), (x + 86, y - 88)], (170, 84, 74))
        rect(stage, x - 18, y - 56, x + 18, y, (110, 84, 96), shadow=0, drop=1)
    idea = spring((u - 0.8) / 0.8)
    if idea > 0:
        for x, y, r in ((290, 990, 14), (345, 965, 22)):
            stage.sheet(oval(x, y, r * idea, r * idea), CREAM, drop=6)
        stage.sheet(oval(660, 920, 280 * idea, 140 * idea), CREAM, drop=16)
        if idea > 0.6:
            for i in range(5):
                x = 480 + i * 90
                rect(stage, x - 45, 928, x + 45, 956, (110, 96, 104), shadow=0.1, drop=3)
                stage.sheet([(x - 45, 956), (x - 45, 1010), (x - 28, 1010)] + [(x - 28 * math.cos(a), 1010 - 40 * math.sin(a)) for a in np.linspace(0, math.pi, 8)] + [(x + 45, 1010), (x + 45, 956)], GRANITE_DARK, shadow=0.1, drop=3)
            stone(stage, 660, 877, 0.42, t, mood="happy", number=0.0)
    arrive = span(u, 1.7, 1.3)
    for k in range(7):
        x = mix(1250 + 90 * k, 390 + 105 * k, arrive)
        y = 1480 + (k % 2) * 40 - 14 * abs(math.sin(t * 9 + k)) * (arrive < 1)
        person(stage, x, y, k)
    buyer(stage, 190, 1470, t, span(u, 0.5, 0.45))


def person(stage: Stage, x: float, y: float, k: int, s: float = 1.0) -> None:
    """A small paper visitor, feet on `(x, y)`."""
    coat = ((204, 62, 56), (68, 92, 138), (104, 148, 108), (224, 164, 60), (138, 96, 138))[k % 5]
    for side in (-1, 1):
        stage.line([(x + side * 10 * s, y - 40 * s), (x + side * 16 * s, y)], INK, 11 * s)
    stage.sheet([(x - 18 * s, y - 100 * s), (x + 18 * s, y - 100 * s), (x + 30 * s, y - 36 * s), (x - 30 * s, y - 36 * s)], coat, drop=5)
    stage.sheet(oval(x, y - 122 * s, 23 * s, 25 * s), (232, 174, 132) if k % 3 else (150, 100, 78), drop=4)
    stage.sheet(oval(x, y - 138 * s, 25 * s, 13 * s, a0=180, a1=360), INK if k % 2 else (168, 110, 60), drop=2)


def scene_numbers(stage: Stage, t: float, at: dict) -> None:
    """The stones stacked on the quay, and a brush that numbers them."""
    u = t - at["every"]
    frame(stage, 540, 1100, 1.12)
    london(stage, t)
    water(stage, t, WATER, RIVER, RIVER_DARK)
    rect(stage, -400, 1360, W + 400, H + 300, (132, 108, 112), drop=14)
    spots = ((195, 1280, "415"), (885, 1280, "416"), (205, 1118, "418"), (875, 1118, "419"), (225, 956, "420"), (855, 956, "421"))
    for i, (x, y, n) in enumerate(spots):
        drop = max(1, int(8))
        rect(stage, x - 158, y - 80, x + 158, y + 80, GRANITE, drop=drop)
        rect(stage, x - 158, y - 80, x + 158, y - 58, (240, 232, 214), shadow=0.1, drop=2)
        if u > 0.12 + 0.17 * i:
            rect(stage, x - 62, y - 30, x + 62, y + 36, CREAM, shadow=0.1, drop=2)
            write(stage, x, y + 3, n, 54, RED)
    paint = span(u, 0.55, 0.7)
    bx = 540 - 90 + 180 * paint
    stone(stage, 540, 1210, 1.05, t, mood="happy" if paint >= 1 else "calm", look=(2 * paint - 1, 0.9), number=paint)
    lift = span(u, 1.3, 0.4)
    tip = (mix(bx, 880, lift), mix(1210 + 88 * 1.05 + 10 * math.sin(t * 25) * (0 < paint < 1), 820, lift))
    stage.line([tip, (tip[0] + 170, tip[1] + 190)], (150, 92, 60), 30)
    stage.sheet(oval(*tip, 24, 34, turn=-42), RED, drop=5)


ROUTE = ((-0.1, 51.45), (1.3, 51.4), (1.6, 51.0), (-2.5, 49.9), (-7, 49), (-28, 40), (-48, 28), (-63, 19.5), (-68, 18.4), (-72, 15),
         (-79.9, 9.6), (-79.5, 8.8), (-80.2, 6.8), (-86, 9), (-96, 14.5), (-108, 20), (-116, 28.5), (-118.2, 33.7))
PD = 24
WEST, NORTH = -150.0, 85.0


def sheet_point(lon: float, lat: float) -> tuple[float, float]:
    """A place on the painted world, in its pixels."""
    return (lon - WEST) * PD, (NORTH - lat) * PD


@lru_cache(maxsize=1)
def world() -> np.ndarray:
    """The Atlantic and the Americas as paper land on a paper sea, painted once."""
    size = (int((NORTH + 40) * PD), int((60 - WEST) * PD))
    mask = np.zeros(size, np.uint8)
    layer = naturalearth.layer("land10")
    for i in range(len(layer.feature)):
        ring = np.asarray(layer.ring(i))
        if ring[:, 0].max() < WEST or ring[:, 0].min() > 60:
            continue
        pts = np.stack([(ring[:, 0] - WEST) * PD, (NORTH - ring[:, 1]) * PD], 1).astype(np.int32)
        cv2.fillPoly(mask, [pts], 0 if layer.hole[i] else 255, cv2.LINE_AA)
    art = np.zeros((*size, 3), np.float32)
    art[:] = (112, 160, 176)
    for reach in (34, 66):
        near = cv2.dilate(mask, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (reach, reach)))
        rings, _ = cv2.findContours(near, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
        cv2.drawContours(art, rings, -1, (150, 190, 198), 3, cv2.LINE_AA)
    shade = cv2.GaussianBlur(cv2.warpAffine(mask, np.float32([[1, 0, 10], [0, 1, 18]]), (size[1], size[0])), (0, 0), 9)
    art *= 1.0 - 0.34 * (shade.astype(np.float32) / 255.0)[..., None]
    a = (mask.astype(np.float32) / 255.0)[..., None]
    art += (np.array((236, 216, 170), np.float32) - art) * a
    rings, _ = cv2.findContours(mask, cv2.RETR_LIST, cv2.CHAIN_APPROX_SIMPLE)
    cv2.drawContours(art, rings, -1, (130, 104, 92), 3, cv2.LINE_AA)
    rng = np.random.default_rng(79)
    fine = cv2.GaussianBlur(rng.standard_normal(size).astype(np.float32), (0, 0), 1.0)
    soft = cv2.resize(rng.standard_normal((size[0] // 24, size[1] // 24)).astype(np.float32), size[::-1], interpolation=cv2.INTER_CUBIC)
    art *= (1.0 + fine * 0.07 + soft * 0.03)[..., None]
    return art


def along_of(i: int) -> float:
    """The fraction of the way at which `ROUTE` point `i` lies."""
    pts = [np.array(sheet_point(*p)) for p in ROUTE]
    lengths = [float(np.linalg.norm(b - a)) for a, b in zip(pts, pts[1:])]
    return sum(lengths[:i]) / sum(lengths)


def along(u: float) -> tuple[tuple[float, float], list]:
    """The ship's place a fraction `u` of the way, and the path behind it, in world pixels."""
    pts = [np.array(sheet_point(*p)) for p in ROUTE]
    lengths = [float(np.linalg.norm(b - a)) for a, b in zip(pts, pts[1:])]
    left = u * sum(lengths)
    done = [tuple(pts[0])]
    for a, b, n in zip(pts, pts[1:], lengths):
        if left <= n:
            p = a + (b - a) * (left / n)
            return tuple(p), [*done, tuple(p)]
        left -= n
        done.append(tuple(b))
    return tuple(pts[-1]), done


def scene_sea(stage: Stage, t: float, at: dict) -> None:
    """The voyage: the camera goes with the ship, and comes in close on the canal."""
    canal = along_of(11)
    named, start = at["panama"], at["sailed"] - 0.2
    # Over the ocean fast, through the canal slowly, while its name is said.
    if t < named:
        u = mix(0.3, canal - 0.025, ease((t - start) / (named - start)))
    elif t < named + 0.7:
        u = mix(canal - 0.025, canal + 0.035, (t - named) / 0.7)
    else:
        u = mix(canal + 0.035, 0.9, ease((t - named - 0.7) / max(0.2, at["and"] - named - 0.7)))
    ship, done = along(u)
    near = span(t, start, named - start)
    zoom = mix(0.62, 1.2, near)
    cx, cy = ship[0] + 60, ship[1] - 40
    m = np.float32([[zoom, 0, W / 2 - cx * zoom], [0, zoom, 1050 - cy * zoom]])
    stage.c = cv2.warpAffine(world(), m, (W, H), flags=cv2.INTER_LINEAR, borderValue=(112, 160, 176)).astype(np.float32)

    def screen(p):
        return (p[0] * zoom + m[0, 2], p[1] * zoom + m[1, 2])

    line = [screen(p) for p in done]
    for a, b in zip(line, line[1:]):
        n = int(math.dist(a, b) // 36) + 1
        for k in range(n):
            p, q = k / n, (k + 0.55) / n
            stage.line([(mix(a[0], b[0], p), mix(a[1], b[1], p)), (mix(a[0], b[0], q), mix(a[1], b[1], q))], RED, 11)
    lx, ly = screen(sheet_point(-0.1, 51.5))
    stage.sheet(oval(lx, ly, 15, 15), RED, drop=4)
    write(stage, lx - 90, ly - 40, "LONDON", 40, INK)
    show = span(t, named - 0.45, 0.35)
    if show > 0:
        px, py = screen(sheet_point(-79.7, 9.2))
        for k in range(16):
            stage.line(oval(px, py, 74, 74, a0=k * 22.5, a1=k * 22.5 + 13, n=6), INK, 6, show)
        rect(stage, px + 20, py - 190, px + 390, py - 112, CREAM, alpha=show)
        write(stage, px + 205, py - 151, "PANAMA CANAL", 36, INK, show)
    x, y = screen(ship)
    y += 6 * math.sin(t * 6)
    stage.sheet([(x - 122, y - 6), (x + 128, y - 6), (x + 92, y + 52), (x - 90, y + 52)], (120, 72, 60), drop=12)
    stone(stage, x - 8, y - 62, 0.5, t, mood="happy", look=(-1, 0.3))
    stage.line([(x + 98, y - 6), (x + 98, y - 130)], INK, 8)
    stage.sheet([(x + 98, y - 130), (x + 160, y - 112), (x + 98, y - 92)], RED, drop=4)
    for k in (-1, 0, 1):
        stage.line(spline([(x + k * 90 - 40, y + 62), (x + k * 90, y + 74), (x + k * 90 + 40, y + 62)], closed=False), (232, 242, 244), 8)


def truck(stage: Stage, x: float, y: float, t: float, speed: float, loaded: bool = True, boxes: bool = False) -> None:
    """A flatbed truck, wheels on `y`, carrying the stone when `loaded` or three numbered moving boxes when `boxes`."""
    bounce = 7 * abs(math.sin(t * 8)) * speed
    stage.flat(oval(x, y + 4, 370, 26), (150, 96, 76), 0.55)
    rect(stage, x - 330, y - 130 - bounce, x + 130, y - 72 - bounce, (110, 84, 96))
    if loaded:
        stone(stage, x - 110, y - 262 - bounce * 1.8, 1.05, t, mood="happy", look=(1, 0.1))
    if boxes:
        for i, (dx, size) in enumerate(((-300, 128), (-160, 150), (2, 116))):
            top = y - 130 - size - bounce * (1.6 + 0.3 * i)
            rect(stage, x + dx, top, x + dx + size, y - 128 - bounce, (196, 146, 96), drop=8)
            rect(stage, x + dx + size * 0.4, top, x + dx + size * 0.6, top + size * 0.24, CREAM, shadow=0, drop=1)
            write(stage, x + dx + size / 2, top + size * 0.62, str(i + 1), size * 0.52, RED)
    stage.sheet([(x + 140, y - 330 - bounce), (x + 268, y - 330 - bounce), (x + 320, y - 220 - bounce), (x + 372, y - 205 - bounce), (x + 376, y - 70 - bounce), (x + 140, y - 70 - bounce)], (68, 126, 132), drop=14)
    stage.sheet([(x + 170, y - 300 - bounce), (x + 256, y - 300 - bounce), (x + 292, y - 222 - bounce), (x + 170, y - 222 - bounce)], (206, 232, 236), drop=3)
    for dx in (-250, -110, 260):
        stage.sheet(oval(x + dx, y - 56, 62, 62), INK, drop=6)
        stage.sheet(oval(x + dx, y - 56, 24, 24), GRANITE, drop=2)
        a = x / 55.0 + t * 11 * speed
        stage.line([(x + dx - 20 * math.cos(a), y - 56 - 20 * math.sin(a)), (x + dx + 20 * math.cos(a), y - 56 + 20 * math.sin(a))], INK, 7)


def scene_truck(stage: Stage, t: float, at: dict) -> None:
    """The road into Arizona, with a sign that comes by."""
    u = t - at["and"]
    desert(stage, t, scroll=u * 420)
    rect(stage, -400, 1340, W + 400, 1500, (108, 92, 100), drop=10)
    for k in range(9):
        x = (k * 200 - u * 640) % 1800 - 300
        rect(stage, x, 1412, x + 100, 1430, CREAM, shadow=0, drop=1)
    sx = mix(1350, 800, span(u, 0.1, 0.8))
    stage.line([(sx, 1340), (sx, 800)], (120, 82, 66), 22)
    rect(stage, sx - 190, 700, sx + 190, 840, SAGE_DARK)
    write(stage, sx, 770, "ARIZONA", 60, CREAM)
    truck(stage, mix(470, 590, span(u, 0.0, 2.0)), 1470, t, 1.0)


def scene_home(stage: Stage, t: float, at: dict) -> None:
    """The bridge over a desert lake: the stone drops into its place, and people cross."""
    u = t - at["in"]
    frame(stage, 540, 1100, 1.22)
    desert(stage, t)
    water(stage, t, WATER, (70, 140, 164), (48, 110, 142))
    rect(stage, -400, 1560, W + 400, H + 300, SAND_DARK, drop=16)
    cactus(stage, 110, 1640, 0.85)
    cactus(stage, 960, 1700, 0.7)
    landed = span(u, 0.9, 0.55)
    bridge(stage, t, gap=1.0 - (u > 1.45))
    if u < 1.45:
        hung(stage, t, SLOT[0] + 70 * math.sin(u * 3) * (1 - landed), mix(900.0, SLOT[1], landed), mix(0.9, SLOT_S, landed), 8 * math.sin(u * 3) * (1 - landed), mood="happy")
    else:
        release(stage, u - 1.45, span(u, 2.6, 1.2))
        wink = 0.2 < (t - at["no"]) % 3.0 < 0.45 and t > at["no"]
        stone(stage, *SLOT, SLOT_S, 2.5 if wink else t, mood="happy", look=(math.sin(t * 1.4), -0.6))
    opened = span(u, 1.5, 0.4)
    if opened > 0:
        for k in range(8):
            x = (k * 150 + (u - 1.5) * 75) % 1240 - 80
            person(stage, x, DECK - 44 - 5 * abs(math.sin(t * 7 + k)), k, 0.72 * opened)
        for k in range(70):
            start = (k * 0.37) % 1.0
            fall = (u - 1.5 - start * 0.7) * 430
            if 0 < fall < 1100:
                x = 40 + (k * 173) % 1000 + 30 * math.sin(t * 4 + k)
                color = (RED, (248, 196, 70), CREAM, (104, 148, 108))[k % 4]
                stage.sheet(oval(x, 540 + fall, 12, 7, turn=t * 200 + k * 40, n=8), color, shadow=0.15, drop=3)
        rect(stage, 390, 780, 690, 900, CREAM, alpha=opened)
        write(stage, 540, 840, "1971", 92, RED, opened)
    if t > at["no"]:
        v = t - at["no"]
        bx, by = 850 - 50 * math.sin(v * 0.7), 970 - 16 * v
        stage.line([(bx - 30, by + 70), (bx - 14, by + 128)], INK, 3)
        stage.line([(bx + 30, by + 70), (bx + 14, by + 128)], INK, 3)
        stage.sheet(oval(bx, by, 72, 86), RED, drop=14)
        stage.sheet(oval(bx, by, 28, 86), (248, 196, 70), shadow=0.1, drop=2)
        rect(stage, bx - 22, by + 126, bx + 22, by + 160, (150, 92, 60))
    drive = span(t, at["no"] - 0.1, 2.4)
    if drive > 0:
        rect(stage, -400, 1640, W + 400, 1690, (108, 92, 100), drop=4)
        truck(stage, mix(-500, 540, drive), 1668, t, max(0.3, 1.0 - drive), loaded=False, boxes=True)


def draw(t: float, at: dict) -> np.ndarray:
    """The whole picture at `t` seconds; each new scene slides up over the last like a sheet."""
    order = [(0.0, scene_leaving), (at["which"], scene_heavy), (at["an"], scene_buyer), (at["every"], scene_numbers),
             (at["sailed"], scene_sea), (at["and"], scene_truck), (at["in"], scene_home)]

    def shot(i):
        stage = Stage()
        order[i][1](stage, t, at)
        return stage.c

    i = max(k for k, (start, _) in enumerate(order) if t >= start - 0.2 or k == 0)
    frame = shot(i)
    u = span(t, order[i][0] - 0.2, 0.35) if i else 1.0
    if u < 1:
        under = shot(i - 1)
        cut = int(H * (1 - u))
        under[max(0, cut - 40) : cut] *= np.linspace(1.0, 0.55, cut - max(0, cut - 40), dtype=np.float32)[:, None, None]
        under[cut:] = frame[: H - cut]
        frame = under
    return np.clip(frame, 0, 255)


@kind(arrive="cut", sound="none", moves=True)
def journey(ctx: Ctx, el: Element) -> None:
    """V79's picture. Field: `cues`, the named moments as word cues."""
    at = {name: ctx.cue(value) / ctx.fps for name, value in el.get("cues").items()}
    ctx.canvas[:] = draw(ctx.f / ctx.fps, at)


KINDS = {"journey": journey}
