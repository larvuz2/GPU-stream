# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Map story with drawings that move: a house on a border, enclaves inside enclaves, a land deal, and a street.

A `plate` is one panel fixed on screen, redrawn every frame as vectors, so a door can slide, patches can appear, and
a view can close in on one of them without scaling pixels. Belgium is always the accent and the Netherlands the blue.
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
BE, NL = (228, 87, 46), (52, 101, 154)
BE_PALE, NL_PALE = (246, 193, 170), (178, 200, 224)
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


def facade(pen: Pen, door: float, lift: float = 0.0) -> None:
    """A house astride the border, painted in the color of the side its door stands on; `door` is the door's middle."""
    side, pale = (BE, BE_PALE) if door < 460 else (NL, NL_PALE)
    pen.rect(0, 800, 460, H, BE)
    pen.rect(460, 800, W, H, NL)
    pen.text(235, 868, "BELGIUM", 58, SHEET)
    pen.text(690, 868, "NETHERLANDS", 46, SHEET)
    pen.rect(120, 380, 800, 800, pale, 8)
    pen.poly([(70, 390), (460, 140), (850, 390)], side, 8)
    pen.rect(660, 185, 720, 310, side, 7)
    for x in (165, 645):
        pen.rect(x, 440, x + 110, 560, SHEET, 7)
        pen.d.line([pen.at(x + 55, 440), pen.at(x + 55, 560)], fill=INK, width=pen.width(5))
        pen.d.line([pen.at(x, 500), pen.at(x + 110, 500)], fill=INK, width=pen.width(5))
    pen.dashed([(460, 40), (460, 140)], 10)
    pen.dashed([(460, 390), (460, H)], 10)
    y = 800 - lift
    pen.rect(door - 82, y - 270, door + 82, y, SHEET, 9)
    pen.rect(door - 62, y - 250, door + 62, y - 14, side, 6)
    pen.disc(door + 36, y - 130, 12, SHEET, 4)


def house(ctx: Ctx, el: Element) -> Image.Image:
    """The hook: the door slides across the border and back, and the house changes country with it."""
    t = (ctx.f - el.at) / ctx.fps
    door = 270 + 380 * (ease((t - 0.15) / 0.8) - ease((t - 1.55) / 0.8))
    pen = Pen(SHEET)
    facade(pen, door)
    return pen.image


def carry(ctx: Ctx, el: Element) -> Image.Image:
    """The door is lifted out of one side and set down on the other."""
    t = (ctx.f - el.at) / ctx.fps
    p = ease((t - 0.5) / 1.3)
    lift = 190 * math.sin(math.pi * p)
    pen = Pen(SHEET)
    facade(pen, 650 - 380 * p, lift)
    if 0.02 < p < 0.98:
        for i in range(3):
            x = 650 - 380 * p + 120 + i * 34
            pen.d.line([pen.at(x, 650 - lift + i * 45), pen.at(x + 70, 650 - lift + i * 45)], fill=INK, width=pen.width(7))
    return pen.image


def numbers(ctx: Ctx, el: Element) -> Image.Image:
    """Close on a front door that the border runs through, and the house number each side gives it."""
    t = (ctx.f - el.at) / ctx.fps
    pen = Pen(SHEET)
    pen.k, pen.fx, pen.fy = 1.0 + 0.03 * ease(t / 8), 460, 500
    pen.rect(0, 0, 460, 850, BE_PALE)
    pen.rect(460, 0, W, 850, NL_PALE)
    for row in range(17):
        y = row * 50
        pen.d.line([pen.at(-40, y), pen.at(W + 40, y)], fill=SHEET, width=pen.width(5))
    pen.rect(0, 850, 460, H, BE)
    pen.rect(460, 850, W, H, NL)
    pen.text(230, 920, "BELGIUM", 58, SHEET)
    pen.text(668, 920, "NETHERLANDS", 44, SHEET)
    pen.rect(260, 160, 660, 850, SHEET, 10)
    swing = ease((ctx.f - ctx.cue(el.get("open"))) / 36)
    edge, tall = 625 - 190 * swing, 46 * swing
    if swing > 0:
        pen.rect(295, 195, 460, 830, BE)
        pen.rect(460, 195, 625, 830, NL)
    pen.poly([(295, 195), (edge, 195 + tall), (edge, 830 - tall), (295, 830)], (116, 82, 58), 8)
    wide = (edge - 295) / 330
    for y0, y1 in ((235, 470), (520, 790)):
        pen.rect(295 + 40 * wide, y0 + tall * wide, 295 + 290 * wide, y1 - tall * wide, (140, 102, 74), 6)
    pen.disc(295 + 265 * wide, 495, 20, (226, 180, 80), 5)
    pen.dashed([(460, 0), (460, 195), (460, H)] if swing == 0 else [(460, 0), (460, 195)], 13, ease(t / 0.9))
    if swing > 0:
        pen.dashed([(460, 195), (460, H)], 13)
    for x, label, color, cue in ((135, "2", BE, "first"), (785, "19", NL, "second")):
        s = pop((ctx.f - ctx.cue(el.get(cue))) / 10)
        if s > 0.05:
            pen.rect(x - 100 * s, 340 - 100 * s, x + 100 * s, 340 + 100 * s, color, 9)
            pen.rect(x - 84 * s, 340 - 84 * s, x + 84 * s, 340 + 84 * s, None, 5, SHEET)
            pen.text(x, 340, label, 116 * s, SHEET)
    return pen.image


def blob(x: float, y: float, r: float, seed: int, wobble: float = 0.32) -> list:
    """An irregular closed outline around a point."""
    rng = random.Random(seed)
    n = 11
    return [(x + r * (1 + rng.uniform(-wobble, wobble)) * math.cos(i * 2 * math.pi / n),
             y + r * (1 + rng.uniform(-wobble, wobble)) * math.sin(i * 2 * math.pi / n)) for i in range(n)]


PIECES = [(465, 560, 150)] + [
    (x, y, r) for x, y, r in (
        (150, 250, 70), (310, 215, 48), (455, 270, 64), (615, 225, 52), (770, 265, 76), (170, 410, 56), (300, 355, 40),
        (690, 400, 62), (820, 455, 44), (125, 570, 66), (255, 510, 36), (720, 570, 58), (815, 660, 52), (160, 730, 50),
        (295, 705, 78), (450, 790, 48), (590, 775, 70), (750, 800, 46), (260, 865, 34), (640, 895, 40), (420, 915, 36),
    )
]
HOLES = [(415, 525, 40), (525, 600, 34), (470, 645, 22)]


def patchwork(ctx: Ctx, el: Element) -> Image.Image:
    """Belgian pieces appear one by one in Dutch land and are counted; then the view closes in on Dutch land inside one.

    Fields: `by` (the cue on which all twenty-two are out), `dive` (the cue on which the view starts to close in).
    """
    by, dive = ctx.cue(el.get("by")), ctx.cue(el.get("dive"))
    pen = Pen(NL_PALE)
    z = ease((ctx.f - dive + 4) / 30)
    pen.k = 1 + 1.9 * z + 0.45 * max(0.0, ctx.f - dive - 24) / 90
    pen.fx, pen.fy = 460 + 5 * z, 500 + 72 * z
    shown = 0
    for i, (x, y, r) in enumerate(PIECES):
        born = el.at + (by - el.at) * i / len(PIECES)
        s = pop((ctx.f - born) / 8)
        if s > 0.05:
            shown += 1
            swell = 1 + 0.07 * math.sin(ctx.f / ctx.fps * 5 - i * 0.7) * (1 - z)
            pen.poly(blob(x, y, r * s * swell, i + 3), BE, 5 / max(1.0, pen.k * 0.6))
    for i, (x, y, r) in enumerate(HOLES):
        s = pop((ctx.f - dive - 12 - i * 9) / 10)
        if s > 0.05:
            pen.poly(blob(x, y, r * s, i + 71), NL_PALE, 2.5)
            pen.text(x, y, "NL", r * 0.55 * s, NL)
    pen.k, pen.fx, pen.fy = 1.0, W / 2, H / 2
    if z < 0.3:
        pen.text(460, 90, str(shown), 150, BE, halo=SHEET)
    else:
        pen.text(460, 80, "Belgium, with holes", 58, INK, FELL, halo=SHEET)
    pen.text(690, 966, "sketch, not to scale", 34, INK, FELL, halo=SHEET)
    return pen.image


def deals(ctx: Ctx, el: Element) -> Image.Image:
    """Parcels of land fly from a duke and a lord into one field, until it is a patchwork of the two."""
    t = (ctx.f - el.at) / ctx.fps
    pen = Pen(PAPER)
    for x, color, who, title in ((200, BE, "Brabant", "the Duke of"), (720, NL, "Breda", "the Lord of")):
        pen.poly([(x - 120, 80), (x + 120, 80), (x + 120, 230), (x, 330), (x - 120, 230)], color, 9)
        pen.poly([(x - 66, 200), (x - 66, 130), (x - 33, 165), (x, 115), (x + 33, 165), (x + 66, 130), (x + 66, 200)], SHEET, 5)
        pen.text(x, 385, title, 46, INK, FELL)
        pen.text(x, 450, who, 68, INK, FELL)
    order = list(range(30))
    random.Random(5).shuffle(order)
    owner = random.Random(11)
    mine = [owner.random() < 0.5 for _ in order]
    pen.rect(70, 545, 850, 965, SHEET, 6)
    for n, cell in enumerate(order):
        p = ease((t - 0.1 - n * 0.075) / 0.45)
        if p <= 0:
            continue
        col, row = cell % 6, cell // 6
        tx, ty = 135 + col * 130, 587 + row * 84
        sx = 200 if mine[cell] else 720
        x, y = sx + (tx - sx) * p, 530 + (ty - 530) * p
        rng = random.Random(cell)
        corners = [(x - 65, y - 42), (x + 65, y - 42), (x + 65, y + 42), (x - 65, y + 42)]
        pen.poly([(a + rng.uniform(-9, 9) * p, b + rng.uniform(-9, 9) * p) for a, b in corners], BE if mine[cell] else NL_PALE, 4)
    return pen.image


def street(ctx: Ctx, el: Element) -> Image.Image:
    """A street from above; the border draws itself through the road, a cafe's tables, and two homes."""
    t = (ctx.f - el.at) / ctx.fps
    pen = Pen((226, 220, 200))
    pen.k, pen.fx, pen.fy = 1.12 - 0.12 * ease(t / 2.5), 460, 500
    pen.rect(-80, 420, W + 80, 600, (170, 168, 160))
    for x in range(-40, W + 60, 110):
        pen.rect(x, 503, x + 60, 517, SHEET)
    for x0, y0, x1, y1, roof in ((60, 100, 350, 360, (150, 112, 96)), (420, 130, 860, 370, (128, 130, 140)),
                                 (70, 660, 420, 930, (140, 122, 100)), (520, 650, 850, 900, (160, 100, 82))):
        pen.rect(x0, y0, x1, y1, roof, 7)
        mid = (y0 + y1) / 2
        pen.d.line([pen.at(x0, mid), pen.at(x1, mid)], fill=INK, width=pen.width(5))
        pen.rect(x1 - 90, y0 + 30, x1 - 50, y0 + 80, SHEET, 4)
    for x, y in ((120, 395), (240, 395), (700, 625), (800, 625)):
        ring = [(x + 44 * math.cos(i * math.pi / 4), y + 44 * math.sin(i * math.pi / 4)) for i in range(8)]
        for i in range(8):
            pen.poly([(x, y), ring[i], ring[(i + 1) % 8]], SHEET if i % 2 else (214, 164, 72))
        pen.poly(ring, None, 4)
        pen.disc(x, y, 7, INK)
    pen.text(345, 396, "CAFÉ", 34, INK, halo=SHEET)
    line = [(230, -20), (230, 240), (560, 240), (560, 470), (330, 470), (330, 780), (690, 780), (690, 1020)]
    reach = ease((t - 0.05) / 1.7)
    pen.dashed(line, 30, reach, SHEET, 40, 22)
    pen.dashed(line, 16, reach, BE, 40, 22)
    for x, y, words, color, at in ((110, 210, "NL", NL, 0.5), (400, 180, "B", BE, 0.7), (190, 800, "B", BE, 1.2), (590, 700, "NL", NL, 1.5)):
        s = pop((t - at) / 0.3)
        if s > 0.05:
            pen.disc(x, y, 58 * s, color, 6)
            pen.text(x, y, words, 52 * s, SHEET)
    pen.k, pen.fx, pen.fy = 1.0, W / 2, H / 2
    pen.text(690, 966, "sketch, not to scale", 34, INK, FELL, halo=SHEET)
    return pen.image


SCENES = {"house": house, "carry": carry, "numbers": numbers, "patchwork": patchwork, "deals": deals, "street": street}


@kind(arrive="cut", sound="pop", moves=True, leave="cut")
def plate(ctx: Ctx, el: Element) -> None:
    """One moving drawing on a panel. Fields: `scene` (`house`, `carry`, `numbers`, `patchwork`, `deals`, `street`),
    and the cues that scene reads (`first`, `second`, and `open`, or `by` and `dive`)."""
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
        d.text((w / 2, 38), el["tag"], font=small, fill=BE, anchor="mm")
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
