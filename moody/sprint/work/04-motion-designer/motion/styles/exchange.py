# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Map story with drawings that move: a brick office block turned on rollers, and one telephone operator inside it.

A `plate` is one panel fixed on screen, redrawn every frame as vectors. The building is one drawing, `block`, a box
turned about its upright axis and seen from above, so every picture of it is the same building at some angle. The
operator is one drawing, `desk`, whose window shows a panorama, `outside`: turning the building is sliding that
panorama past the window, which is why the first view and the last one differ and nothing else at the desk does.
"""

import math

import numpy as np
from motionkit.core import Box
from motionkit.elements import Ctx, Element, kind
from PIL import Image, ImageDraw, ImageFont

W, H = 900, 1000
LEFT, TOP = 50, 545
SS = 2
INK, SHEET, PAPER = (31, 36, 48), (251, 248, 241), (243, 238, 227)
RED, GOLD, BLUE = (228, 87, 46), (232, 184, 72), (52, 101, 154)
BRICK, DARK, ROOF = (176, 92, 68), (128, 66, 52), (196, 186, 168)
SKY, GRASS, STONE, ROAD = (208, 224, 232), (176, 178, 138), (168, 162, 150), (138, 134, 128)
SKIN, HAIR, DRESS, WOOD = (236, 200, 164), (84, 52, 40), (62, 98, 110), (150, 104, 68)
LIT, GLASS = (255, 214, 128), (110, 128, 146)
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


def mix(a: tuple, b: tuple, p: float) -> tuple:
    """The color a fraction `p` of the way from `a` to `b`."""
    return tuple(round(x + (y - x) * p) for x, y in zip(a, b))


class Pen:
    """A drawing in panel pixels, supersampled, seen through a zoom about a focus point."""

    def __init__(self, ground: tuple):
        self.image = Image.new("RGB", (W * SS, H * SS), ground)
        self.d = ImageDraw.Draw(self.image)
        self.k, self.fx, self.fy = 1.0, W / 2, H / 2

    def at(self, x: float, y: float) -> tuple:
        """The pixel a panel point lands on."""
        return ((W / 2 + (x - self.fx) * self.k) * SS, (H / 2 + (y - self.fy) * self.k) * SS)

    def width(self, w: float) -> int:
        return max(1, round(w * SS * self.k))

    def poly(self, points: list, fill: tuple | None = None, line: float = 0, ink: tuple = INK) -> None:
        pts = [self.at(*p) for p in points]
        if fill:
            self.d.polygon(pts, fill=fill)
        if line:
            self.d.line(pts + pts[:2], fill=ink, width=self.width(line), joint="curve")

    def line(self, points: list, w: float, fill: tuple = INK) -> None:
        self.d.line([self.at(*p) for p in points], fill=fill, width=self.width(w), joint="curve")

    def rect(self, x0: float, y0: float, x1: float, y1: float, fill: tuple | None = None, line: float = 0, ink: tuple = INK) -> None:
        self.poly([(x0, y0), (x1, y0), (x1, y1), (x0, y1)], fill, line, ink)

    def disc(self, x: float, y: float, r: float, fill: tuple | None, line: float = 0, ink: tuple = INK) -> None:
        cx, cy = self.at(x, y)
        rr = r * self.k * SS
        self.d.ellipse((cx - rr, cy - rr, cx + rr, cy + rr), fill=fill, outline=ink if line else None, width=self.width(line) if line else 0)

    def text(self, x: float, y: float, words: str, size: float, fill: tuple = INK, face: str = BLACK, halo: tuple | None = None) -> None:
        font = ImageFont.truetype(face, max(4, round(size * SS * self.k)))
        self.d.text(self.at(x, y), words, font=font, fill=fill, anchor="mm", stroke_width=self.width(9) if halo else 0, stroke_fill=halo)


def chip(pen: Pen, x: float, y: float, words: str, size: float, fill: tuple = SHEET, ink: tuple = INK, s: float = 1.0) -> None:
    """A label on a card, sized by `s` as it lands."""
    if s <= 0.05:
        return
    wide = ImageFont.truetype(BLACK, round(size)).getlength(words) / 2 + 24
    pen.rect(x - wide * s, y - size * 0.8 * s, x + wide * s, y + size * 0.8 * s, fill, 5)
    pen.text(x, y, words, size * s, ink)


def person(pen: Pen, x: float, y: float, s: float, phase: float, coat: tuple) -> None:
    """A walking figure, feet at `y`, 150 tall at `s` 1; `phase` is how far through its stride it is, in radians."""
    swing = math.sin(phase) * 30 * s
    hip = y - 62 * s - abs(math.cos(phase)) * 6 * s
    for side, shade in ((-1, DARK), (1, INK)):
        pen.line([(x, hip), (x + side * swing, y)], 15 * s, shade)
    pen.line([(x, hip), (x + 4 * s, hip - 52 * s)], 34 * s, coat)
    pen.line([(x + 4 * s, hip - 46 * s), (x - swing * 0.6, hip - 6 * s)], 9 * s)
    pen.disc(x + 6 * s, hip - 78 * s, 19 * s, SKIN, 3 * s)


class Turn:
    """A turned view from above: maps building coordinates (`x` across, `y` up, `z` toward the viewer) to the panel."""

    def __init__(self, cx: float, ground: float, angle: float, tilt: float = 0.46, s: float = 1.0):
        self.cx, self.ground, self.s = cx, ground, s
        self.c, self.n = math.cos(angle), math.sin(angle)
        self.up, self.depth = math.cos(tilt), math.sin(tilt)

    def at(self, x: float, y: float, z: float) -> tuple:
        rx, rz = x * self.c - z * self.n, x * self.n + z * self.c
        return (self.cx + rx * self.s, self.ground + (rz * self.depth - y * self.up) * self.s)


WIDE, DEEP, TALL = 232, 140, 470


def faces() -> list:
    """The four walls as (outward normal, left foot, right foot, windows across)."""
    a, b = WIDE, DEEP
    return [((0, 1), (-a, b), (a, b), 8), ((1, 0), (a, b), (a, -b), 5), ((0, -1), (a, -b), (-a, -b), 8), ((-1, 0), (-a, -b), (-a, b), 5)]


def block(pen: Pen, view: Turn, t: float, mark: bool = False) -> tuple:
    """The eight-story building with lit windows and people at them; returns where the operator's window is.

    With `mark` that window is ringed in gold. The returned point is `None` while the window faces away.
    """
    seat = None
    for i, ((nx, nz), (x0, z0), (x1, z1), across) in enumerate(faces()):
        if nx * view.n + nz * view.c <= 0.02:
            continue
        light = 0.5 + 0.5 * (nx * view.c - nz * view.n)

        def p(u: float, y: float, x0: float = x0, z0: float = z0, x1: float = x1, z1: float = z1) -> tuple:
            return view.at(x0 + (x1 - x0) * u, y, z0 + (z1 - z0) * u)

        pen.poly([p(0, 0), p(1, 0), p(1, TALL), p(0, TALL)], mix(DARK, BRICK, light), 6)
        for floor in range(8):
            y = 22 + floor * 55
            for k in range(across):
                u0, u1 = (k + 0.24) / across, (k + 0.76) / across
                on = (i * 7 + floor * 5 + k * 3) % 11
                pen.poly([p(u0, y), p(u1, y), p(u1, y + 34), p(u0, y + 34)], LIT if on > 3 else GLASS, 3, SHEET)
                if on in (5, 8):
                    hx, hy = p((u0 + u1) / 2 + 0.008 * math.sin(t * 3 + k + floor), y + 15)
                    pen.disc(hx, hy, 7 * view.s, INK)
                    pen.line([(hx, hy + 6 * view.s), (hx, hy + 17 * view.s)], 12 * view.s)
            pen.line([p(0, y - 9), p(1, y - 9)], 3, mix(DARK, SHEET, 0.3))
        pen.line([p(0, TALL - 12), p(1, TALL - 12)], 12, mix(ROOF, DARK, 0.3))
        if i == 0:
            seat = p(5.5 / 8, 22 + 4 * 55 + 17)
    top = [view.at(x, TALL, z) for x, z in ((-WIDE, DEEP), (WIDE, DEEP), (WIDE, -DEEP), (-WIDE, -DEEP))]
    pen.poly(top, ROOF, 6)
    for x, z in ((-110, -40), (90, 30)):
        base = [view.at(x + dx, TALL, z + dz) for dx, dz in ((-34, 30), (34, 30), (34, -30), (-34, -30))]
        lid = [view.at(x + dx, TALL + 40, z + dz) for dx, dz in ((-34, 30), (34, 30), (34, -30), (-34, -30))]
        for j in range(4):
            pen.poly([base[j], base[(j + 1) % 4], lid[(j + 1) % 4], lid[j]], STONE, 4)
        pen.poly(lid, ROOF, 4)
    if mark and seat:
        pen.disc(*seat, 30 * view.s, None, 9, GOLD)
    return seat


def outside(pen: Pen, box: tuple, turned: float) -> None:
    """The street seen through a window: a church at `turned` 0, a water tower and trees at `turned` 1."""
    x0, y0, x1, y1 = box
    wide, tall = x1 - x0, y1 - y0
    view = Image.new("RGB", (round(wide * SS), round(tall * SS)), SKY)
    sub = Pen.__new__(Pen)
    sub.image, sub.d = view, ImageDraw.Draw(view)
    sub.k, sub.fx, sub.fy = 1.0, W / 2, H / 2
    ground = tall * 0.86
    shift = turned * wide * 2
    for i in range(-1, 14):
        ox = i * wide / 4 - shift
        h = tall * (0.2, 0.3, 0.16, 0.26)[i % 4]
        sub.rect(ox, ground - h, ox + wide / 4.6, ground, ((196, 170, 130), (170, 120, 100), (150, 160, 170), (204, 196, 180))[i % 4], 4)
        for wy in range(2):
            sub.rect(ox + wide / 24, ground - h + 16 + wy * 36, ox + wide / 12, ground - h + 38 + wy * 36, GLASS)
    c = wide * 0.62 - shift
    sub.rect(c - 62, ground - tall * 0.44, c + 62, ground, (232, 226, 210), 5)
    sub.poly([(c - 72, ground - tall * 0.44), (c, ground - tall * 0.82), (c + 72, ground - tall * 0.44)], (86, 110, 130), 5)
    sub.line([(c, ground - tall * 0.82), (c, ground - tall * 0.92)], 7)
    sub.line([(c - 16, ground - tall * 0.885), (c + 16, ground - tall * 0.885)], 7)
    sub.disc(c, ground - tall * 0.3, 24, SHEET, 5)
    t = wide * 0.66 + wide * 2 - shift
    for leg in (-60, 60):
        sub.line([(t + leg, ground), (t + leg * 0.5, ground - tall * 0.5)], 10)
    sub.line([(t - 48, ground - tall * 0.2), (t + 42, ground - tall * 0.36)], 6)
    sub.rect(t - 66, ground - tall * 0.74, t + 66, ground - tall * 0.48, RED, 5)
    sub.poly([(t - 74, ground - tall * 0.74), (t, ground - tall * 0.9), (t + 74, ground - tall * 0.74)], DARK, 5)
    for dx in (-190, -140, 130):
        sub.line([(t + dx, ground), (t + dx, ground - tall * 0.2)], 14, DARK)
        sub.disc(t + dx, ground - tall * 0.28, tall * 0.13, (86, 128, 92), 5)
    sub.rect(-10, ground, wide + 10, tall + 10, ROAD)
    pen.image.paste(view, (round(x0 * SS), round(y0 * SS)))


def desk(pen: Pen, t: float, turned: float) -> None:
    """The operator at a switchboard, on a call, in front of a window onto the street."""
    pen.rect(-20, -20, W + 20, H + 20, (222, 208, 184))
    outside(pen, (120, 70, 780, 560), turned)
    pen.rect(120, 70, 780, 560, None, 18, WOOD)
    pen.line([(450, 70), (450, 560)], 12, WOOD)
    pen.rect(96, 560, 804, 592, WOOD, 6)
    bob = math.sin(t * 2.2) * 4
    x, y = 300, 540 + bob
    pen.poly([(x - 150, 900), (x - 112, y + 150), (x - 46, y + 96), (x + 56, y + 96), (x + 124, y + 150), (x + 160, 900)], DRESS, 7)
    pen.poly([(x - 30, y + 96), (x + 6, y + 150), (x + 42, y + 96)], SHEET, 5)
    pen.disc(x - 14, y - 6, 112, HAIR, 7)
    pen.disc(x + 8, y + 12, 86, SKIN, 5)
    pen.poly([(x - 80, y - 20), (x - 50, y - 80), (x + 30, y - 88), (x + 92, y - 30), (x + 30, y - 46)], HAIR)
    pen.disc(x + 44, y + 2, 9, INK)
    pen.line([(x + 30, y - 24), (x + 62, y - 26)], 6)
    mouth = 5 + 11 * abs(math.sin(t * 7.3)) * (1 if math.sin(t * 1.9) > -0.6 else 0.1)
    pen.poly([(x + 36, y + 50), (x + 68, y + 46), (x + 56, y + 50 + mouth)], (150, 62, 58), 3)
    pen.d.arc([pen.at(x - 110, y - 126), pen.at(x + 80, y + 70)], 170, 340, fill=INK, width=pen.width(14))
    pen.disc(x - 62, y + 6, 30, INK)
    pen.line([(x - 62, y + 24), (x - 14, y + 92), (x + 62, y + 78)], 9)
    pen.disc(x + 68, y + 76, 17, INK)
    pen.rect(520, 620, 870, 900, DARK, 8)
    for row in range(4):
        for col in range(5):
            px, py = 560 + col * 68, 656 + row * 62
            pen.disc(px, py, 14, INK)
            pen.disc(px, py - 27, 7, LIT if (row * 3 + col + int(t * 2.5)) % 7 == 0 else STONE, 2)
    reach = (ease(math.sin(t * 2.6) * 2) if math.sin(t * 2.6) > 0 else 0)
    hx, hy = 520 + 108 * reach, 800 - 82 * reach
    pen.line([(x + 110, y + 190), (470, 850), (hx, hy)], 44, DRESS)
    pen.line([(628, 940), (640, 880), (hx + 20, hy)], 7, RED)
    pen.disc(hx, hy, 24, SKIN, 5)
    pen.rect(-20, 900, W + 20, H + 20, WOOD, 7)


def ring(pen: Pen, x: float, y: float, t: float) -> None:
    """Arcs leaving a voice, one after another."""
    for i in range(3):
        p = (t * 1.3 + i / 3) % 1
        r = 24 + 80 * p
        pen.d.arc([pen.at(x - r, y - r), pen.at(x + r, y + r)], -55, 25, fill=mix(INK, (222, 208, 184), p * 0.7), width=pen.width(8))


def ground_plan(pen: Pen, horizon: float) -> None:
    """Sky, a row of low neighbors, and the lot with its two streets."""
    for i in range(8):
        x = i * 130 - 30
        h = (90, 150, 70, 120)[i % 4]
        pen.rect(x, horizon - h, x + 112, horizon, mix(((196, 170, 130), (150, 160, 170), (170, 120, 100), (204, 196, 180))[i % 4], SKY, 0.35), 4)
    pen.rect(-60, horizon, W + 60, H + 60, GRASS)
    pen.rect(-60, 935, W + 60, H + 60, ROAD)
    for x in range(0, W, 150):
        pen.rect(x + 20, 964, x + 100, 976, SHEET)


def turning(ctx: Ctx, el: Element) -> Image.Image:
    """The hook: the lit building swings round on its rollers while a circle shows the operator still on her call."""
    t = ctx.f / ctx.fps
    pen = Pen(SKY)
    pen.k, pen.fx, pen.fy = 1.07 - 0.07 * ease(t / 2.5), 450, 520
    ground_plan(pen, 640)
    angle = -0.12 + 0.2 * t
    view = Turn(480, 700, angle)
    for k in range(9):
        x = -WIDE + k * WIDE / 4
        for z in (DEEP, -DEEP):
            px, py = view.at(x, -12, z)
            pen.disc(px, py, 17, INK)
            pen.disc(px, py, 7, STONE)
    block(pen, view, t)
    for r, a0 in ((372, 20),):
        a = a0 + math.degrees(angle) * 1.6
        pen.d.arc([pen.at(480 - r, 700 - r * 0.45), pen.at(480 + r, 700 + r * 0.45)], a, a + 48, fill=RED, width=pen.width(17))
        end = math.radians(a + 48)
        ex, ey = 480 + r * math.cos(end), 700 + r * 0.45 * math.sin(end)
        tx, ty = -math.sin(end), 0.45 * math.cos(end)
        n = math.hypot(tx, ty)
        tx, ty = tx / n, ty / n
        pen.poly([(ex + tx * 46, ey + ty * 46), (ex - ty * 30, ey + tx * 30), (ex + ty * 30, ey - tx * 30)], RED)
    inset = Pen((222, 208, 184))
    inset.k, inset.fx, inset.fy = 1.0, W / 2, H / 2
    desk(inset, t, 0.02 * t)
    face = inset.image.crop((130 * SS, 350 * SS, 530 * SS, 750 * SS)).resize((300 * SS, 300 * SS), Image.LANCZOS)
    mask = Image.new("L", face.size, 0)
    ImageDraw.Draw(mask).ellipse((0, 0, face.width - 1, face.height - 1), fill=255)
    pen.k, pen.fx, pen.fy = 1.0, W / 2, H / 2
    pen.image.paste(face, (30 * SS, 660 * SS), mask)
    pen.disc(180, 810, 150, None, 10, GOLD)
    chip(pen, 740, 885, "ON THE PHONE", 26, GOLD)
    pen.text(790, 40, "sped up", 32, INK, FELL, halo=SHEET)
    chip(pen, 250, 90, "ABOUT 600 STAFF", 36, SHEET, INK, pop((t - 0.9) / 0.3))
    return pen.image


def call(ctx: Ctx, el: Element) -> Image.Image:
    """Close on the operator, talking and plugging in cords, the church square in the window."""
    t = (ctx.f - el.at) / ctx.fps
    pen = Pen(PAPER)
    pen.k, pen.fx, pen.fy = 1.02 + 0.05 * ease(t / 3), 430, 520
    desk(pen, t + 1.4, 0.0)
    ring(pen, 410, 600, t)
    chip(pen, 260, 955, "\u201cNumber, please?\u201d", 38, s=pop((t - 0.15) / 0.3))
    return pen.image


def stakes(ctx: Ctx, el: Element) -> Image.Image:
    """Why it could not simply come down: a wrecking ball swings at it, and the line to a house telephone would snap.

    Fields: `hit` (the cue the line breaks on).
    """
    t = (ctx.f - el.at) / ctx.fps
    pen = Pen(SKY)
    ground_plan(pen, 700)
    hit = span(ctx, el, "hit", 7)
    start = ctx.cue(el.get("hit"))
    since = max(0.0, (ctx.f - start) / ctx.fps)
    shake = math.sin(since * 22) * math.exp(-since * 2.2) if since else 0.0
    view = Turn(300 + 16 * shake, 760, -0.3, s=0.72)
    block(pen, view, t)
    swing = ease((ctx.f - el.at) / max(1, start - el.at))
    a = 0.3 - 0.73 * swing + 0.2 * math.sin(min(since * 2.4, math.pi * 0.75))
    pivot = (700, -60)
    bx, by = pivot[0] + 520 * math.sin(a), pivot[1] + 520 * math.cos(a)
    pen.line([pivot, (bx, by)], 9)
    pen.disc(bx, by, 62, INK)
    pen.disc(bx - 20, by - 22, 14, STONE)
    pen.line([(905, 760), (712, -52)], 24, GOLD)
    wire = [(455, 740), (520, 830), (630, 866), (712, 806)]
    if hit <= 0:
        pen.line(wire, 10)
        pulse = (t * 0.9) % 1
        i = min(2, int(pulse * 3))
        u = pulse * 3 - i
        pen.disc(wire[i][0] + (wire[i + 1][0] - wire[i][0]) * u, wire[i][1] + (wire[i + 1][1] - wire[i][1]) * u, 17, GOLD, 4)
    else:
        pen.line([wire[0], wire[1], (560 - 30 * hit, 846 + 60 * hit)], 10)
        pen.line([wire[3], wire[2], (590 + 30 * hit, 856 + 60 * hit)], 10)
    pen.rect(696, 740, 872, 900, (232, 226, 210), 6)
    pen.poly([(678, 744), (784, 650), (890, 744)], DARK, 6)
    pen.rect(728, 776, 840, 862, LIT, 5)
    pen.disc(770, 812, 22, SKIN, 4)
    pen.line([(792, 800), (806, 834)], 14)
    if hit > 0:
        s = pop((ctx.f - start) / 9)
        for dx in (-1, 1):
            pen.line([(575 - 56 * s, 850 - 56 * s * dx), (575 + 56 * s, 850 + 56 * s * dx)], 28, RED)
        chip(pen, 560, 180, "NO PHONE", 56, RED, SHEET, s)
    else:
        chip(pen, 660, 955, "a phone across town", 28)
    return pen.image


def span(ctx: Ctx, el: Element, start: str, frames: float) -> float:
    """How far, eased 0..1, the frame is into the `frames` that begin on the cue in field `start`."""
    return ease((ctx.f - ctx.cue(el.get(start))) / frames)


def rollers(ctx: Ctx, el: Element) -> Image.Image:
    """Close at the foot of the wall: jacks push, and the building rides along on steel rollers.

    Fields: `go` (the cue the building starts to move on).
    """
    t = (ctx.f - el.at) / ctx.fps
    pen = Pen(SKY)
    start = ctx.cue(el.get("go"))
    rolled = 84 * max(0.0, ctx.f - start) / ctx.fps
    pen.k, pen.fx, pen.fy = 1.22, 385, 600
    pen.rect(-20, 780, W + 20, H + 20, (190, 162, 122))
    x = 150 + rolled
    pen.rect(x, -20, W + 200, 620, BRICK, 8)
    for row in range(3):
        for col in range(5):
            wx, wy = x + 60 + col * 170, 50 + row * 190
            pen.rect(wx, wy, wx + 96, wy + 130, LIT, 8, SHEET)
            if (row + col) % 3 == 1:
                pen.disc(wx + 48, wy + 76, 24, INK)
                pen.rect(wx + 18, wy + 96, wx + 78, wy + 130, INK)
    pen.rect(x - 16, 620, W + 200, 668, DARK, 7)
    pen.rect(-20, 736, W + 20, 780, STONE, 6)
    for i in range(10):
        cx = x + 30 + i * 104 - rolled / 2
        pen.disc(cx, 702, 34, (112, 118, 128), 7)
        turn = rolled / 68 + i
        pen.line([(cx, 702), (cx + 26 * math.cos(turn), 702 + 26 * math.sin(turn))], 8)
    pen.rect(-20, 600, 62, 780, STONE, 7)
    pen.rect(62, 624, 96 + rolled, 668, (196, 200, 208), 5)
    pen.rect(x - 34, 612, x - 8, 680, INK)
    pump = math.sin(t * 8)
    for px, phase in ((135, 0.0),):
        pen.line([(62, 660), (px + 40, 570 + 46 * pump)], 14, WOOD)
        person(pen, px + 50, 736, 1.35, phase, BLUE)
        pen.line([(px + 50, 600), (px + 40, 570 + 46 * pump)], 16, BLUE)
    chip(pen, 440, 860, "JACKS + ROLLERS", 40, s=pop((t - 0.15) / 0.3))
    if rolled > 0:
        tip = 330 + min(240.0, rolled * 2)
        pen.line([(300, 650), (tip + 40, 650)], 22, RED)
        pen.poly([(tip + 90, 650), (tip + 36, 612), (tip + 36, 688)], RED)
    return pen.image


def pipes(ctx: Ctx, el: Element) -> Image.Image:
    """A slice under the floor: phone, water, and heat lines have slack, and stretch as the building slides away."""
    t = (ctx.f - el.at) / ctx.fps
    pen = Pen(SKY)
    pen.rect(-20, 430, W + 20, H + 20, (190, 162, 122))
    slide = 40 + 210 * ease(t / 3.2)
    x = 190 + slide
    pen.rect(x, -20, x + 620, 400, BRICK, 8)
    for row in range(2):
        for col in range(3):
            wx, wy = x + 60 + col * 190, 50 + row * 180
            pen.rect(wx, wy, wx + 110, wy + 122, LIT, 8, SHEET)
    pen.rect(x - 16, 398, x + 636, 438, DARK, 7)
    for i in range(6):
        pen.disc(x + 40 + i * 108, 470, 30, (112, 118, 128), 6)
    pen.rect(-20, 502, W + 20, 530, STONE, 5)
    for k, (name, color, depth) in enumerate((("PHONE", INK, 640), ("WATER", BLUE, 765), ("HEAT", RED, 890))):
        ax, bx = 130, x + 70 + k * 46
        sag = depth + 70 * (1 - (slide - 40) / 210)
        pts = []
        for i in range(31):
            u = i / 30
            a = ((1 - u) ** 2 * ax + 2 * u * (1 - u) * (ax + bx) / 2 + u * u * bx, (1 - u) ** 2 * depth + 2 * u * (1 - u) * sag + u * u * 512)
            pts.append(a)
        pen.line([(-20, depth), (ax, depth)], 22, color)
        pen.line(pts, 22, color)
        pen.line([(bx, 512), (bx, 436)], 22, color)
        for j in range(3):
            px, py = pts[int(((t * 0.7 + j / 3) % 1) * 30)]
            pen.disc(px, py, 14, GOLD, 4)
        s = pop((t - 0.1 - k * 0.22) / 0.3)
        chip(pen, 120, depth - 48, name, 36, SHEET, color, s)
    pen.text(750, 965, "sketch, not to scale", 30, INK, FELL, halo=SHEET)
    return pen.image


def creep(ctx: Ctx, el: Element) -> Image.Image:
    """A full cup of coffee whose surface stays flat while the floor under it moves fifteen inches in an hour."""
    t = (ctx.f - el.at) / ctx.fps
    pen = Pen((222, 208, 184))
    cx, cy, r = 700, 190, 140
    pen.disc(cx, cy, r, SHEET, 10)
    for i in range(12):
        a = i * math.pi / 6
        pen.line([(cx + r * 0.78 * math.cos(a), cy + r * 0.78 * math.sin(a)), (cx + r * 0.9 * math.cos(a), cy + r * 0.9 * math.sin(a))], 8)
    hour = ease(t / 3.0)
    a = -math.pi / 2 + hour * math.tau
    pen.d.pieslice([pen.at(cx - r * 0.72, cy - r * 0.72), pen.at(cx + r * 0.72, cy + r * 0.72)], -90, -90 + hour * 360, fill=GOLD)
    pen.line([(cx, cy), (cx + r * 0.68 * math.cos(a), cy + r * 0.68 * math.sin(a))], 13)
    pen.disc(cx, cy, 14, INK)
    chip(pen, 700, 385, "1 HOUR", 40)
    pen.rect(-20, 700, W + 20, 752, WOOD, 7)
    pen.rect(120, 752, 160, H + 20, WOOD, 6)
    pen.poly([(170, 440), (450, 440), (420, 700), (200, 700)], SHEET, 9)
    pen.d.arc([pen.at(400, 486), pen.at(530, 616)], -90, 96, fill=INK, width=pen.width(30))
    pen.d.arc([pen.at(406, 492), pen.at(524, 610)], -90, 96, fill=SHEET, width=pen.width(14))
    pen.d.ellipse([pen.at(170, 412), pen.at(450, 468)], fill=SHEET, outline=INK, width=pen.width(9))
    pen.d.ellipse([pen.at(188, 424), pen.at(432, 460)], fill=(110, 68, 44))
    for i in range(3):
        pts = [(250 + i * 60 + 18 * math.sin(k / 2 - t * 4 + i), 395 - k * 16) for k in range(11)]
        pen.line(pts, 9, SHEET)
    move = 340 * hour
    pen.line([(280, 850), (280 + 340, 850)], 10)
    for i in range(16):
        x = 280 + i * 340 / 15
        pen.line([(x, 850), (x, 874 if i % 5 else 892)], 6)
    pen.line([(280, 830), (280 + move, 830)], 24, RED)
    pen.poly([(280 + move + 36, 830), (280 + move - 6, 800), (280 + move - 6, 860)], RED)
    chip(pen, 450, 950, f"{round(15 * hour)} inches", 58, RED if hour > 0.98 else SHEET, SHEET if hour > 0.98 else INK)
    return pen.image


def walk(ctx: Ctx, el: Element) -> Image.Image:
    """Staff step off the fixed sidewalk onto a walkway that is fastened to the building and travels with it."""
    t = (ctx.f - el.at) / ctx.fps
    pen = Pen(SKY)
    pen.k, pen.fx, pen.fy = 1.36, 400, 630
    pen.rect(-20, 850, W + 20, H + 20, GRASS)
    move = 26 * t
    x = 500 + move
    pen.rect(x, -20, W + 200, 720, BRICK, 8)
    for row in range(3):
        wy = 60 + row * 150
        for col in range(2):
            wx = x + 70 + col * 190
            pen.rect(wx, wy, wx + 110, wy + 104, LIT, 8, SHEET)
    pen.rect(x + 50, 520, x + 210, 720, (92, 60, 44), 9, SHEET)
    pen.rect(x - 16, 720, W + 200, 764, DARK, 7)
    for i in range(5):
        cx = x + 40 + i * 110 - move / 2
        pen.disc(cx, 800, 34, (112, 118, 128), 7)
    pen.rect(-20, 836, W + 20, 860, STONE, 5)
    pen.rect(-20, 720, 270, 764, STONE, 7)
    pen.rect(230 + move, 696, x + 60, 728, WOOD, 7)
    for i in range(7):
        px = 250 + move + i * 40
        pen.line([(px, 696), (px, 728)], 4)
    for px in (250 + move, x + 20):
        pen.line([(px, 696), (px, 610)], 10)
    pen.line([(250 + move, 610), (x + 20, 610)], 10)
    for i, coat in enumerate((BLUE, DRESS, DARK)):
        px = 120 + 70 * t + i * 140
        person(pen, px, 720 - 24 * ease((px - 215 - move) / 50), 1.3, px / 24, coat)
    chip(pen, 330, 420, "WALKWAY MOVES TOO", 30, GOLD, INK, pop((t - 0.2) / 0.3))
    pen.line([(330, 790), (540 + move / 2, 790)], 12, RED)
    pen.poly([(575 + move / 2, 790), (535 + move / 2, 766), (535 + move / 2, 814)], RED)
    return pen.image


def quarter(ctx: Ctx, el: Element) -> Image.Image:
    """From straight above: the footprint swings a quarter turn from its old outline, the angle marked as it opens."""
    t = (ctx.f - el.at) / ctx.fps
    pen = Pen(GRASS)
    pen.rect(-20, 850, W + 20, H + 20, ROAD)
    pen.rect(780, -20, W + 20, H + 20, ROAD)
    p = ease((t - 0.15) / 2.0)
    angle = p * math.pi / 2
    cx, cy = 400, 440

    def turned(x: float, y: float, a: float) -> tuple:
        return (cx + x * math.cos(a) - y * math.sin(a), cy + x * math.sin(a) + y * math.cos(a))

    plan = [(-300, -180), (300, -180), (300, 180), (-300, 180)]
    for a, b in zip(plan, plan[1:] + plan[:1]):
        for i in range(0, 12, 2):
            pen.line([(cx + a[0] + (b[0] - a[0]) * i / 12, cy + a[1] + (b[1] - a[1]) * i / 12), (cx + a[0] + (b[0] - a[0]) * (i + 1) / 12, cy + a[1] + (b[1] - a[1]) * (i + 1) / 12)], 9, SHEET)
    pen.poly([turned(x + 16, y + 16, angle) for x, y in plan], (120, 122, 96))
    pen.poly([turned(x, y, angle) for x, y in plan], ROOF, 10)
    pen.poly([turned(x, y, angle) for x, y in ((-300, 130), (300, 130), (300, 180), (-300, 180))], BRICK, 7)
    for x, y in ((-160, -40), (110, 20)):
        pen.poly([turned(x + dx, y + dy, angle) for dx, dy in ((-50, -45), (50, -45), (50, 45), (-50, 45))], STONE, 7)
    pen.disc(*turned(150, 155, angle), 24, GOLD, 6)
    if p > 0.02:
        pen.d.arc([pen.at(cx - 340, cy - 340), pen.at(cx + 340, cy + 340)], 30, 30 + 90 * p, fill=RED, width=pen.width(20))
        end = math.radians(30 + 90 * p)
        ex, ey = cx + 340 * math.cos(end), cy + 340 * math.sin(end)
        tx, ty = -math.sin(end), math.cos(end)
        pen.poly([(ex + tx * 48, ey + ty * 48), (ex - ty * 34, ey + tx * 34), (ex + ty * 34, ey - tx * 34)], RED)
    chip(pen, 450, 905, f"{round(90 * p)}\u00b0", 74, RED if p > 0.98 else SHEET, SHEET if p > 0.98 else INK)
    pen.text(160, 40, "seen from above", 32, INK, FELL, halo=SHEET)
    return pen.image


def after(ctx: Ctx, el: Element) -> Image.Image:
    """The same desk: the street slides past the window and stops on another view, the old one pinned beside it.

    Fields: `look` (the cue the view starts to slide on).
    """
    t = (ctx.f - el.at) / ctx.fps
    pen = Pen(PAPER)
    turned = span(ctx, el, "look", 34)
    pen.k, pen.fx, pen.fy = 1.02, 450, 500
    desk(pen, t + 3.0, turned)
    s = pop((ctx.f - ctx.cue(el.get("look")) - 30) / 9)
    if s > 0.05:
        old = Pen(SKY)
        outside(old, (0, 0, 660, 490), 0.0)
        small = old.image.crop((0, 0, 660 * SS, 490 * SS)).resize((round(230 * s * SS), round(171 * s * SS)), Image.LANCZOS)
        pen.image.paste(small, (round((760 - 115 * s) * SS), round((690 - 85 * s) * SS)))
        pen.rect(760 - 115 * s, 690 - 85 * s, 760 + 115 * s, 690 + 86 * s, None, 9, SHEET)
        chip(pen, 760, 800, "BEFORE", 34, SHEET, INK, s)
        chip(pen, 220, 110, "AFTER", 44, RED, SHEET, s)
    return pen.image


def finish(ctx: Ctx, el: Element) -> Image.Image:
    """The building at rest, a quarter turn from where the film found it, its operator's window ringed."""
    t = (ctx.f - el.at) / ctx.fps
    pen = Pen(SKY)
    pen.k, pen.fx, pen.fy = 1.0 + 0.05 * ease(t / 2.5), 450, 560
    ground_plan(pen, 700)
    view = Turn(450, 790, math.pi / 2 - 0.42 - 0.12 * (1 - ease(t / 1.4)), s=1.05)
    block(pen, view, t + 5)
    for i in range(3):
        px = 90 + 70 * t + i * 260
        person(pen, px, 935, 0.95, px / 24, (BLUE, DRESS, DARK)[i])
    return pen.image


SCENES = {f.__name__: f for f in (turning, call, stakes, rollers, pipes, creep, walk, quarter, after, finish)}


@kind(arrive="cut", sound="pop", moves=True, leave="cut")
def plate(ctx: Ctx, el: Element) -> None:
    """One moving drawing on a panel. Fields: `scene` (a function name in `SCENES`) and the cues that scene reads."""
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
