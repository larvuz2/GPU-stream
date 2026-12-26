# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Map story with drawings that move: a wooden church on wheels, the mine that sent it away, and its new site.

A `plate` is one panel fixed on screen, redrawn every frame as vectors, so wheels can turn, cracks can grow, and a road
can widen. The church is one drawing, `church`, used at every size, so the viewer follows the same building through.
"""

import math
import random

import numpy as np
from motionkit.core import Box
from motionkit.elements import Ctx, Element, kind
from PIL import Image, ImageDraw, ImageFont

W, H = 900, 1000
LEFT, TOP = 50, 545
SS = 2
INK, SHEET, PAPER = (31, 36, 48), (251, 248, 241), (243, 238, 227)
RED, GOLD = (228, 87, 46), (232, 184, 72)
WALL, ROOF, SHINGLE = (168, 62, 46), (104, 46, 38), (72, 32, 28)
SKY, DUSK = (208, 224, 232), (86, 92, 132)
GRASS, STONE, ROAD = (176, 178, 138), (168, 162, 150), (138, 134, 128)
FELL = "/usr/share/fonts/truetype/imfellenglish/IMFeENrm28P.ttf"
BLACK = "/usr/share/fonts/truetype/archivo-black/ArchivoBlack-Regular.ttf"


def ease(p: float) -> float:
    """`p` clipped to 0..1 and eased at both ends."""
    p = min(1.0, max(0.0, p))
    return p * p * (3 - 2 * p)


def pop(p: float) -> float:
    """A size factor that overshoots once on its way from 0 to 1."""
    p = min(1.0, max(0.0, p))
    return 1 + 2.7 * (p - 1) ** 3 + 1.7 * (p - 1) ** 2


class Pen:
    """A drawing on the panel in panel pixels, supersampled, seen through a zoom about a focus point."""

    def __init__(self, ground: tuple):
        self.image = Image.new("RGB", (W * SS, H * SS), ground)
        self.d = ImageDraw.Draw(self.image)
        self.k, self.fx, self.fy = 1.0, W / 2, H / 2

    def at(self, x: float, y: float) -> tuple:
        """The pixel a panel point lands on."""
        return ((W / 2 + (x - self.fx) * self.k) * SS, (H / 2 + (y - self.fy) * self.k) * SS)

    def width(self, w: float) -> int:
        return max(1, round(w * SS))

    def poly(self, points: list, fill: tuple | None = None, line: float = 0, ink: tuple = INK) -> None:
        pts = [self.at(*p) for p in points]
        if fill:
            self.d.polygon(pts, fill=fill)
        if line:
            self.d.line(pts + pts[:2], fill=ink, width=self.width(line), joint="curve")

    def rect(self, x0: float, y0: float, x1: float, y1: float, fill: tuple | None = None, line: float = 0, ink: tuple = INK) -> None:
        self.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], fill, line, ink)

    def disc(self, x: float, y: float, r: float, fill: tuple, line: float = 0) -> None:
        cx, cy = self.at(x, y)
        rr = r * self.k * SS
        self.d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=fill, outline=INK if line else None, width=self.width(line) if line else 0)

    def dashed(self, points: list, w: float, reach: float = 1.0, color: tuple = INK, dash: float = 34, gap: float = 20) -> None:
        """A dashed line along `points`, drawn as far as `reach` of its length."""
        spans = list(zip(points, points[1:]))
        total = sum(math.dist(a, b) for a, b in spans) * reach
        done = 0.0
        for a, b in spans:
            length = math.dist(a, b)
            s = -(done % (dash + gap))
            while s < length:
                s0, s1 = max(0.0, s), min(length, s + dash, total - done)
                if s1 > s0:
                    ends = [self.at(a[0] + (b[0] - a[0]) * t / length, a[1] + (b[1] - a[1]) * t / length) for t in (s0, s1)]
                    self.d.line(ends, fill=color, width=self.width(w))
                s += dash + gap
            done += length

    def text(self, x: float, y: float, words: str, size: float, fill: tuple = INK, face: str = BLACK, halo: tuple | None = None) -> None:
        font = ImageFont.truetype(face, max(4, round(size * SS * self.k)))
        self.d.text(self.at(x, y), words, font=font, fill=fill, anchor="mm", stroke_width=self.width(9) if halo else 0, stroke_fill=halo)


def mix(a: tuple, b: tuple, p: float) -> tuple:
    """The color a fraction `p` of the way from `a` to `b`."""
    return tuple(round(x + (y - x) * p) for x, y in zip(a, b))


def span(ctx: Ctx, el: Element, start: str, frames: float) -> float:
    """How far, eased 0..1, the frame is into the `frames` that begin on the cue in field `start`."""
    return ease((ctx.f - ctx.cue(el.get(start))) / frames)


def window(pen: Pen, x: float, y: float, w: float, h: float, s: float, glow: float) -> None:
    """An arched window with a white frame, its glass going warm by `glow`."""
    glass = mix((96, 116, 134), (255, 208, 112), glow)
    arch = [(x - w / 2, y)] + [(x - w / 2 * math.cos(i * math.pi / 8), y - h + w / 2 - w / 2 * math.sin(i * math.pi / 8)) for i in range(9)] + [(x + w / 2, y)]
    pen.poly(arch, glass, 6 * s, SHEET)
    pen.d.line([pen.at(x, y), pen.at(x, y - h)], fill=SHEET, width=pen.width(4 * s))
    pen.d.line([pen.at(x - w / 2, y - h / 2), pen.at(x + w / 2, y - h / 2)], fill=SHEET, width=pen.width(4 * s))


def church(pen: Pen, x: float, y: float, s: float, glow: float = 0.0) -> None:
    """The red wooden church from the front, its floor's middle at `x`, `y`; 640 wide and 720 tall at `s` 1."""

    def p(a: float, b: float) -> tuple:
        return (x + a * s, y - b * s)

    pen.poly([p(-290, 0), p(290, 0), p(290, 150), p(-290, 150)], WALL, 6 * s)
    for a in range(-270, 290, 30):
        pen.d.line([pen.at(*p(a, 4)), pen.at(*p(a, 146))], fill=ROOF, width=pen.width(3 * s))
    for a in (-235, -165, 165, 235):
        window(pen, *p(a, 30), 44 * s, 96 * s, s, glow)
    roof = [p(-320, 140), p(-78, 480), p(78, 480), p(320, 140)]
    pen.poly(roof, ROOF)
    for row in range(1, 14):
        b = 140 + row * 24.3
        half = 320 - (b - 140) * 242 / 340
        pen.d.line([pen.at(*p(-half, b)), pen.at(*p(half, b))], fill=SHINGLE, width=pen.width(3.5 * s))
        for i in range(int(half * 2 // 30)):
            a = -half + 15 * (row % 2) + 12 + i * 30
            pen.d.line([pen.at(*p(a, b)), pen.at(*p(a, b - 11))], fill=SHINGLE, width=pen.width(2.5 * s))
    pen.poly(roof, None, 6 * s)
    pen.poly([p(-162, 140), p(162, 140), p(0, 420)], (188, 76, 56), 6 * s)
    pen.d.line([pen.at(*p(-180, 134)), pen.at(*p(0, 446)), pen.at(*p(180, 134))], fill=SHEET, width=pen.width(9 * s), joint="curve")
    window(pen, *p(0, 172), 96 * s, 150 * s, s, glow)
    pen.poly([p(-62, 0), p(62, 0), p(62, 104), p(0, 134), p(-62, 104)], (92, 60, 44), 7 * s, SHEET)
    pen.d.line([pen.at(*p(0, 2)), pen.at(*p(0, 130))], fill=INK, width=pen.width(4 * s))
    pen.poly([p(-72, 478), p(72, 478), p(72, 578), p(-72, 578)], WALL, 6 * s)
    for a in (-38, 38):
        window(pen, *p(a, 494), 38 * s, 66 * s, s, glow)
    pen.poly([p(-96, 574), p(96, 574), p(0, 674)], ROOF, 6 * s)
    pen.d.line([pen.at(*p(0, 672)), pen.at(*p(0, 726))], fill=GOLD, width=pen.width(9 * s))
    pen.d.line([pen.at(*p(-20, 708)), pen.at(*p(20, 708))], fill=GOLD, width=pen.width(9 * s))
    for a, b in ((-320, 140), (-200, 309), (200, 309), (320, 140), (-78, 480), (78, 480)):
        pen.poly([p(a - 9, b), p(a + 9, b), p(a, b + 34)], GOLD, 3 * s)
        pen.disc(*p(a, b + 40), 9 * s, GOLD, 2.5 * s)


def bells(pen: Pen, x: float, y: float, s: float) -> None:
    """The free-standing wooden bell tower, its foot's middle at `x`, `y`; 620 tall at `s` 1."""

    def p(a: float, b: float) -> tuple:
        return (x + a * s, y - b * s)

    pen.poly([p(-112, 0), p(112, 0), p(72, 380), p(-72, 380)], ROOF, 6 * s)
    for row in range(1, 14):
        b = row * 27
        half = 112 - b * 40 / 380
        pen.d.line([pen.at(*p(-half, b)), pen.at(*p(half, b))], fill=SHINGLE, width=pen.width(3.5 * s))
    pen.poly([p(-92, 378), p(92, 378), p(92, 398), p(-92, 398)], WALL, 5 * s)
    pen.poly([p(-70, 396), p(70, 396), p(70, 500), p(-70, 500)], WALL, 6 * s)
    for a in (-34, 34):
        pen.poly([p(a - 22, 410), p(a + 22, 410), p(a + 22, 472), p(a, 492), p(a - 22, 472)], INK)
        pen.poly([p(a - 15, 424), p(a - 9, 450), p(a, 458), p(a + 9, 450), p(a + 15, 424)], GOLD)
    pen.poly([p(-100, 496), p(100, 496), p(0, 610)], ROOF, 6 * s)
    pen.d.line([pen.at(*p(0, 606)), pen.at(*p(0, 650))], fill=GOLD, width=pen.width(8 * s))
    pen.disc(*p(0, 655), 11 * s, GOLD, 3 * s)


def trailers(pen: Pen, x: float, y: float, half: float, s: float, rolled: float, count: int) -> None:
    """A deck on many wheels, its top at `y`, 92 deep at `s` 1; the wheels have turned through `rolled` pixels."""
    pen.rect(x - half, y, x + half, y + 34 * s, GOLD, 5 * s)
    step = (half * 2 - 56 * s) / (count - 1)
    for i in range(count):
        cx, cy, r = x - half + 28 * s + i * step, y + 62 * s, 29 * s
        pen.disc(cx, cy, r, INK)
        pen.disc(cx, cy, r * 0.5, STONE, 2 * s)
        turn = rolled / r + i
        for k in range(3):
            a = turn + k * math.pi * 2 / 3
            pen.d.line([pen.at(cx, cy), pen.at(cx + r * 0.46 * math.cos(a), cy + r * 0.46 * math.sin(a))], fill=INK, width=pen.width(4 * s))


def person(pen: Pen, x: float, y: float, s: float, phase: float, coat: tuple) -> None:
    """A walking figure, feet at `y`, 150 tall at `s` 1; `phase` is how far through its stride it is, in radians."""
    swing = math.sin(phase) * 30 * s
    hip = y - 62 * s - abs(math.cos(phase)) * 6 * s
    for side, shade in ((-1, SHINGLE), (1, INK)):
        pen.d.line([pen.at(x, hip), pen.at(x + side * swing, y)], fill=shade, width=pen.width(15 * s))
    pen.d.line([pen.at(x, hip), pen.at(x + 4 * s, hip - 52 * s)], fill=coat, width=pen.width(34 * s))
    pen.d.line([pen.at(x + 4 * s, hip - 46 * s), pen.at(x - swing * 0.6, hip - 6 * s)], fill=INK, width=pen.width(9 * s))
    pen.disc(x + 6 * s, hip - 78 * s, 19 * s, (232, 196, 160), 3 * s)


def town(pen: Pen, shift: float, ground: float, dusk: float = 0.0) -> None:
    """The mine's stepped mountain, pines, and houses behind the road, moved left by `shift` pixels, far slower than near."""
    far = -shift * 0.25
    for i in range(3):
        ox = i * 760 + far % 760 - 760
        peak = [(ox, ground), (ox + 220, ground - 250), (ox + 300, ground - 250), (ox + 330, ground - 222), (ox + 430, ground - 222), (ox + 700, ground)]
        pen.poly(peak, mix((142, 152, 162), DUSK, dusk * 0.6), 4)
        for k in (1, 2, 3):
            pen.d.line([pen.at(ox + 220 - k * 46, ground - 250 + k * 52), pen.at(ox + 330 + k * 72, ground - 250 + k * 52)], fill=mix(SHEET, DUSK, dusk * 0.5), width=pen.width(4))
    mid = -shift * 0.6
    for i in range(7):
        ox = i * 240 + mid % 240 - 240
        for b in range(3):
            pen.poly([(ox + 20, ground - 40 - b * 44), (ox + 58 - b * 10, ground - 40 - b * 44), (ox + 20, ground - 120 - b * 44), (ox - 18 + b * 10, ground - 40 - b * 44)], mix((72, 108, 88), DUSK, dusk * 0.6), 3)
        pen.rect(ox + 14, ground - 42, ox + 26, ground, SHINGLE)
        wall = mix(((214, 164, 72), (238, 232, 218), (168, 62, 46))[(i - int(mid // 240)) % 3], DUSK, dusk * 0.5)
        pen.rect(ox + 70, ground - 92, ox + 190, ground, wall, 4)
        pen.poly([(ox + 58, ground - 90), (ox + 130, ground - 148), (ox + 202, ground - 90)], SHINGLE, 4)
        for wx in (88, 142):
            pen.rect(ox + wx, ground - 70, ox + wx + 30, ground - 36, mix((96, 116, 134), (255, 208, 112), dusk), 3)


def chip(pen: Pen, x: float, y: float, words: str, size: float, fill: tuple = SHEET, ink: tuple = INK, s: float = 1.0) -> None:
    """A label on a card, sized by `s` as it lands."""
    if s <= 0.05:
        return
    wide = ImageFont.truetype(BLACK, round(size)).getlength(words) / 2 + 24
    pen.rect(x - wide * s, y - size * 0.8 * s, x + wide * s, y + size * 0.8 * s, fill, 5)
    pen.text(x, y, words, size * s, ink)


def drive(ctx: Ctx, el: Element) -> Image.Image:
    """The hook: the whole church rolls along a street on its wheels, a worker walking beside it."""
    t = ctx.f / ctx.fps
    pen = Pen(SKY)
    pen.k, pen.fx, pen.fy = 1.06 - 0.06 * ease(t / 2.4), 460, 560
    go = 150 * t
    town(pen, go * 1.6, 800)
    pen.rect(-60, 800, W + 60, H + 60, ROAD)
    for x in range(-200, W + 300, 150):
        lx = x - (go * 1.6) % 150
        pen.rect(lx, 1010, lx + 80, 1012, STONE)
        pen.rect(lx, 952, lx + 80, 968, SHEET)
    bob = math.sin(t * 9) * 2.5
    x = 360 + 62 * min(t, 2.6)
    church(pen, x, 812 + bob, 1.0)
    trailers(pen, x, 812 + bob, 345, 1.0, go * 2, 11)
    person(pen, 790 + 8 * t, 955, 1.2, t * 9, (52, 101, 154))
    return pen.image


def mine(ctx: Ctx, el: Element) -> Image.Image:
    """A slice through the ground: the mine takes the ore level by level, then cracks open and run toward the church.

    Fields: `dig` (the cue the digging starts on) and `crack` (the cue of the first crack).
    """
    pen = Pen(SKY)
    t = (ctx.f - el.at) / ctx.fps
    sag = 34 * span(ctx, el, "crack", 66)
    near = span(ctx, el, "crack", 70)
    pen.k, pen.fx, pen.fy = 1.0 + 0.13 * near, 460 + 55 * near, 500 - 40 * near
    pen.rect(0, 330, W, H, (190, 162, 122))
    for y in (450, 590, 730, 870):
        pen.d.line([pen.at(x, y + 14 * math.sin(x / 90 + y)) for x in range(0, W + 30, 30)], fill=(170, 142, 104), width=pen.width(5))
    ore = [(90, 330), (230, 330), (660, 1000), (400, 1000)]
    pen.poly(ore, (80, 84, 100), 5)
    rng = random.Random(4)
    for _ in range(150):
        q, r = rng.random(), rng.random()
        ox = 90 + q * 310 + r * (140 + q * 120)
        pen.disc(ox + 6, 340 + q * 650, rng.uniform(2, 5), (150, 156, 176))
    dig = ctx.cue(el.get("dig"))
    for i, (y, x1) in enumerate(((440, 232), (560, 308), (680, 385), (800, 462), (915, 535))):
        p = ease((ctx.f - dig + 30 - i * 17) / 20)
        if p <= 0:
            continue
        end = 62 + (x1 + 70 - 62) * p
        pen.rect(62, y - 16, end, y + 16, INK)
        pen.disc(end - 8, y, 13 + 3 * math.sin(t * 12 + i), GOLD)
    pen.rect(46, 330, 78, 935, INK)
    pen.d.line([pen.at(20, 330), pen.at(62, 190), pen.at(106, 330)], fill=INK, width=pen.width(12))
    pen.disc(62, 190, 24, STONE, 6)
    pen.poly([(0, 330), (470, 330), (470, 330 + sag), (330, 330 + sag * 1.3), (210, 330), (0, 330)], SKY)
    pen.d.line([pen.at(0, 330), pen.at(210, 330), pen.at(330, 330 + sag * 1.3), pen.at(470, 330 + sag), pen.at(476, 330), pen.at(W, 330)], fill=INK, width=pen.width(8))
    if sag > 2:
        pen.dashed([(196, 330), (490, 330)], 6, 1.0, SHINGLE, 20, 14)
    for x, wall in ((250, (214, 164, 72)), (372, (238, 232, 218)), (850, (214, 164, 72))):
        base = 330 + (sag if x < 470 else 0)
        pen.rect(x - 40, base - 60, x + 40, base, wall, 4)
        pen.poly([(x - 50, base - 58), (x, base - 104), (x + 50, base - 58)], SHINGLE, 4)
    church(pen, 665, 330, 0.37)
    start = ctx.cue(el.get("crack"))
    for n, path in enumerate((((476, 330), (452, 392), (478, 430), (440, 500), (452, 540), (405, 640)),
                              ((540, 330), (556, 372), (532, 408), (548, 446), (520, 500)),
                              ((250, 330), (272, 366), (254, 402), (282, 450)))):
        p = ease((ctx.f - start - n * 14) / 34)
        if p <= 0:
            continue
        lengths = [math.dist(a, b) for a, b in zip(path, path[1:])]
        left, pts = sum(lengths) * p, [path[0]]
        for a, b, length in zip(path, path[1:], lengths):
            take = min(1.0, left / length)
            pts.append((a[0] + (b[0] - a[0]) * take, a[1] + (b[1] - a[1]) * take))
            left -= length
            if left <= 0:
                break
        pen.d.line([pen.at(*q) for q in pts], fill=RED, width=pen.width(13 - n * 2), joint="curve")
    chip(pen, 650, 840, "IRON ORE", 46, s=pop(t / 0.3))
    chip(pen, 265, 800, "THE MINE", 40, s=pop((t - 0.8) / 0.3))
    pen.text(690, 440, "sketch, not to scale", 34, INK, FELL)
    return pen.image


def lift(ctx: Ctx, el: Element) -> Image.Image:
    """Close on the church as it is raised whole off its stones and wheels roll in beneath it.

    Fields: `year` (the cue for the year's card), `up` (the cue the lifting starts on), `under` (the cue the wheels come).
    """
    t = (ctx.f - el.at) / ctx.fps
    pen = Pen(SKY)
    pen.k, pen.fx, pen.fy = 1.04 + 0.03 * ease(t / 3.5), 460, 560
    town(pen, 0, 790)
    pen.rect(-60, 790, W + 60, H + 60, GRASS)
    rise = 104 * span(ctx, el, "up", 30)
    for x in (150, 300, 460, 620, 770):
        pen.rect(x - 56, 862, x + 56, 900, STONE, 5)
        pen.rect(x - 20, 862 - rise, x + 20, 862, (196, 200, 208), 4)
        pen.rect(x - 34, 852 - rise, x + 34, 866 - rise, INK)
    church(pen, 460, 852 - rise, 0.92)
    come = span(ctx, el, "under", 28)
    if come > 0:
        x = -360 + 820 * come
        trailers(pen, x, 852 - rise + 4, 320, 1.0, 820 * come, 9)
    chip(pen, 232, 150, "BUILT 1912", 46, s=pop((ctx.f - ctx.cue(el.get("year"))) / 9))
    return pen.image


def road(ctx: Ctx, el: Element) -> Image.Image:
    """From above: the church is far wider than the road, then the road opens out from 9 to 24 meters.

    Fields: `wide` (the cue the road starts to widen on).
    """
    t = (ctx.f - el.at) / ctx.fps
    pen = Pen(GRASS)
    p = span(ctx, el, "wide", 20)
    half = 92 + (245 - 92) * p
    pen.rect(460 - half, -20, 460 + half, H + 20, ROAD)
    for x in (460 - half, 460 + half):
        pen.d.line([pen.at(x, -20), pen.at(x, H + 20)], fill=SHEET, width=pen.width(10))
    for y in range(-40, H + 60, 120):
        pen.rect(452, y + (t * 40) % 120, 468, y + 60 + (t * 40) % 120, SHEET)
    for side in (-1, 1):
        for y in (80, 330, 640, 900):
            x = 460 + side * (half + 130)
            pen.rect(x - 55, y - 55, x + 55, y + 55, (214, 164, 72) if y % 660 else (238, 232, 218), 5)
            pen.d.line([pen.at(x - 55, y), pen.at(x + 55, y)], fill=INK, width=pen.width(5))
    if p > 0:
        for x in (368, 552):
            pen.dashed([(x, 0), (x, H)], 7, 1.0, SHINGLE, 30, 22)
    cy = 370 + 24 * t
    pen.rect(186, cy - 216, 734, cy + 250, (60, 56, 50))
    pen.rect(170, cy - 236, 750, cy + 234, WALL, 7)
    corners = [(196, cy - 210), (724, cy - 210), (724, cy + 208), (196, cy + 208)]
    for i in range(4):
        pen.poly([corners[i], corners[(i + 1) % 4], (460, cy)], mix(ROOF, SHEET, (0.0, 0.06, 0.16, 0.1)[i]), 5)
    for k in (0.25, 0.5, 0.75):
        pen.poly([(460 + (x - 460) * k, cy + (y - cy) * k) for x, y in corners], None, 3, SHINGLE)
    pen.rect(412, cy - 48, 508, cy + 48, WALL, 6)
    pen.d.line([pen.at(460, cy - 30), pen.at(460, cy + 30)], fill=GOLD, width=pen.width(10))
    pen.d.line([pen.at(438, cy - 10), pen.at(482, cy - 10)], fill=GOLD, width=pen.width(10))
    y = 800
    a, b = 460 - half, 460 + half
    pen.d.line([pen.at(a, y), pen.at(b, y)], fill=INK, width=pen.width(10))
    for x, side in ((a, 1), (b, -1)):
        pen.poly([(x, y), (x + side * 34, y - 22), (x + side * 34, y + 22)], INK)
    meters = round(9 + 15 * p)
    chip(pen, 460, 880, f"{meters} m", 76, RED if p > 0.98 else SHEET, SHEET if p > 0.98 else INK)
    pen.text(740, 962, "not to scale", 32, INK, FELL, halo=SHEET)
    return pen.image


def pace(ctx: Ctx, el: Element) -> Image.Image:
    """A walker strides past the church, which has hardly left its starting flag."""
    t = (ctx.f - el.at) / ctx.fps
    pen = Pen(SKY)
    town(pen, 0, 720)
    pen.rect(0, 720, W, H, ROAD)
    for x in range(0, W, 150):
        pen.rect(x + 20, 902, x + 100, 916, SHEET)
    creep = 26 * t
    pen.d.line([pen.at(100, 850), pen.at(100, 600)], fill=INK, width=pen.width(9))
    pen.poly([(100, 602), (178, 628), (100, 654)], RED, 5)
    pen.text(100, 884, "start", 36, INK, FELL, halo=SHEET)
    church(pen, 340 + creep, 742, 0.68)
    trailers(pen, 340 + creep, 742, 240, 0.75, creep, 9)
    wx = -40 + 390 * t
    person(pen, wx, 958, 1.45, wx / 38, (52, 101, 154))
    chip(pen, 660, 175, "0.5 km/h", 60, RED, SHEET, pop((t - 0.2) / 0.3))
    pen.text(660, 250, "half a kilometer an hour", 36, INK, FELL, halo=SHEET)
    return pen.image


ROUTE = [(130, 850), (330, 850), (390, 700), (330, 560), (460, 450), (640, 480), (720, 360), (690, 230)]


def along(points: list, p: float) -> tuple:
    """The point a fraction `p` of the way along a line of points."""
    lengths = [math.dist(a, b) for a, b in zip(points, points[1:])]
    left = sum(lengths) * p
    for a, b, length in zip(points, points[1:], lengths):
        if left <= length:
            return (a[0] + (b[0] - a[0]) * left / length, a[1] + (b[1] - a[1]) * left / length)
        left -= length
    return points[-1]


def route(ctx: Ctx, el: Element) -> Image.Image:
    """The five kilometers from above: the church creeps from the old site to the new one, through a night.

    Fields: `count` (the cue the trip starts on) and `two` (the cue of the second day).
    """
    pen = Pen(PAPER)
    start, two = ctx.cue(el.get("count")) - 8, ctx.cue(el.get("two"))
    p = min(1.0, max(0.0, (ctx.f - start) / (two + 14 - start)))
    night = max(0.0, 1 - abs(ctx.f - two + 4) / 9)
    rng = random.Random(9)
    for _ in range(70):
        x, y = rng.uniform(30, 870), rng.uniform(150, 970)
        if min(math.dist((x, y), along(ROUTE, i / 40)) for i in range(41)) > 85 and y < 900:
            if rng.random() < 0.6:
                pen.poly([(x - 16, y + 14), (x, y - 26), (x + 16, y + 14)], (120, 148, 118), 3)
            else:
                pen.rect(x - 24, y - 18, x + 24, y + 18, (222, 206, 176), 4)
    pen.d.line([pen.at(*q) for q in ROUTE], fill=ROAD, width=pen.width(50), joint="curve")
    pen.dashed(ROUTE, 10, p, RED, 30, 0)
    for km in range(6):
        x, y = along(ROUTE, km / 5)
        pen.disc(x, y, 17, RED if p * 5 >= km else SHEET, 5)
    pen.text(150, 920, "old site", 42, INK, FELL, halo=SHEET)
    pen.text(470, 215, "new site", 42, INK, FELL, halo=SHEET)
    x, y = along(ROUTE, p)
    church(pen, x, y + 40, 0.34)
    trailers(pen, x, y + 40, 118, 0.42, p * 1500, 8)
    if night > 0:
        veil = Image.new("RGB", pen.image.size, (38, 44, 84))
        pen.image = Image.blend(pen.image, veil, 0.55 * night)
        pen.d = ImageDraw.Draw(pen.image)
    chip(pen, 215, 110, f"{p * 5:.0f} km", 74)
    chip(pen, 640, 705, "DAY 2" if ctx.f >= two - 4 else "DAY 1", 50, INK, SHEET)
    pen.text(690, 962, "sketch, not the real route", 30, INK, FELL, halo=SHEET)
    return pen.image


def arrive(ctx: Ctx, el: Element) -> Image.Image:
    """The church stands at its new site; its bell tower rolls in and stops beside it, and evening comes.

    Fields: `stop` (the cue the tower comes to rest on) and `evening` (the cue the windows start to light on).
    """
    t = (ctx.f - el.at) / ctx.fps
    dusk = span(ctx, el, "evening", 30)
    pen = Pen(mix(SKY, DUSK, dusk))
    pen.k, pen.fx, pen.fy = 1.0 + 0.04 * ease(t / 6), 460, 590
    town(pen, 0, 800, dusk)
    pen.rect(-60, 800, W + 60, H + 300, mix(GRASS, DUSK, dusk * 0.55))
    church(pen, 305, 884, 0.88, dusk)
    pen.rect(20, 884, 590, 904, mix(STONE, DUSK, dusk * 0.4), 5)
    stop = ctx.cue(el.get("stop"))
    p = min(1.0, max(0.0, (ctx.f - el.at) / (stop - el.at)))
    x = 1070 - 335 * (1 - (1 - p) ** 1.6)
    bells(pen, x, 846, 0.98)
    trailers(pen, x, 846, 128, 0.75, -x, 5)
    return pen.image


SCENES = {"drive": drive, "mine": mine, "lift": lift, "road": road, "pace": pace, "route": route, "arrive": arrive}


@kind(arrive="cut", sound="pop", moves=True, leave="cut")
def plate(ctx: Ctx, el: Element) -> None:
    """One moving drawing on a panel. Fields: `scene` (`drive`, `mine`, `lift`, `road`, `pace`, `route`, `arrive`) and
    the cues that scene reads, as its function names them."""
    art = SCENES[el["scene"]](ctx, el).resize((W, H), Image.LANCZOS)
    mask = Image.new("L", (W, H), 0)
    ImageDraw.Draw(mask).rounded_rectangle((0, 0, W - 1, H - 1), 36, fill=255)
    ImageDraw.Draw(art).rounded_rectangle((3, 3, W - 4, H - 4), 36, outline=INK, width=7)
    a = np.asarray(mask, np.float32)[..., None] / 255
    roi = ctx.canvas[TOP : TOP + H, LEFT : LEFT + W]
    roi += (np.asarray(art, np.float32) - roi) * a


@kind(arrive="cut", sound="slap", leave="cut", text=True)
def headline(ctx: Ctx, el: Element) -> None:
    """The line over the panel, on a strip of paper of one size. Fields: `tag`, `lines` (one or two strings)."""

    def make() -> np.ndarray:
        w, h = 870, 250
        art = Image.new("RGB", (w, h), SHEET)
        d = ImageDraw.Draw(art)
        d.rectangle((3, 3, w - 4, h - 4), outline=INK, width=5)
        small = ImageFont.truetype(BLACK, 30)
        d.text((w / 2, 38), el["tag"], font=small, fill=RED, anchor="mm")
        size = 92
        while size > 40 and max(ImageFont.truetype(FELL, size).getlength(line) for line in el["lines"]) > w - 50:
            size -= 2
        font = ImageFont.truetype(FELL, size)
        step = size * 1.02
        for i, line in enumerate(el["lines"]):
            d.text((w / 2, 150 + (i - (len(el["lines"]) - 1) / 2) * step), line, font=font, fill=INK, anchor="mm")
        return np.asarray(art, np.float32)

    art = ctx.piece(("headline", el.id), make)
    age = ctx.f - el.at
    lift = 0 if el.at == 0 else int(round(26 * (1 - ease(age / 6))))
    y, x = 268 + lift, 70
    h, w = art.shape[:2]
    ctx.canvas[y : y + h, x : x + w] = art
    ctx.mark(el, Box(x + 30, y + 20, x + w - 30, y + h - 20), True)


KINDS = {"plate": plate, "headline": headline}
