# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Paper theater with a hill as high as the moon, a pond on a near bank, and a puppet that tumbles.

The hill and the pond are laid in screen pixels, so a scene that uses them holds the camera on the wide shot,
where the puppets' world and the screen agree. The theater has no action that turns a puppet over, so `tumble`
draws the puppet twice, over black and over white, takes its colors and opacity from the difference, and turns
that cut-out about its own middle along a falling path.
"""

import cv2
import numpy as np
from motionkit.elements import Ctx, Element, kind
from motionkit.styles import theater

RIM = (214, 226, 232)
HILL = (132, 101, 86)
BANK = (122, 104, 76)
WATER = (27, 45, 82)
MOON = (246, 238, 214)


def paper(ctx: Ctx, pts: list, color: tuple, rim: tuple = RIM, seed: int = 3) -> None:
    """A torn sheet of paper in screen pixels: a soft shadow, a fiber tooth, and a pale torn edge."""
    r = np.random.default_rng(seed)
    closed = np.array(pts + pts[:1], np.float64)
    torn = []
    for a, b in zip(closed[:-1], closed[1:]):
        for s in np.linspace(0, 1, max(2, int(np.hypot(*(b - a)) / 16)), endpoint=False):
            torn.append(a + (b - a) * s + r.uniform(-3.5, 3.5, 2))
    edge = np.round(np.array(torn)).astype(np.int32)
    mask = np.zeros((ctx.H, ctx.W), np.uint8)
    cv2.fillPoly(mask, [edge], 255, cv2.LINE_AA)
    shade = cv2.GaussianBlur(np.roll(mask, -10, axis=0), (0, 0), 9).astype(np.float32)[..., None] / 255.0
    ctx.canvas *= 1.0 - 0.35 * shade
    weight = mask.astype(np.float32)[..., None] / 255.0
    tooth = ctx.piece(("tooth", ctx.W, ctx.H), lambda: cv2.GaussianBlur(np.random.default_rng(8).normal(0, 9, (ctx.H, ctx.W)).astype(np.float32), (0, 0), 1.2))
    ctx.canvas += (np.array(color, np.float32) + tooth[..., None] - ctx.canvas) * weight
    cv2.polylines(ctx.canvas, [edge], True, rim, 4, cv2.LINE_AA)


@kind(arrive="cut", sound="none")
def hill(ctx: Ctx, el: Element) -> None:
    """The highest hill, its flat top just under the moon."""
    paper(ctx, [(-60, 1990), (110, 1540), (330, 1120), (430, 910), (500, 880), (660, 885), (730, 950), (830, 1180), (990, 1500), (1140, 1990)], HILL)
    paper(ctx, [(-60, 1990), (-60, 1610), (240, 1500), (520, 1640), (830, 1560), (1140, 1660), (1140, 1990)], BANK, seed=5)


def crescent(size: int) -> np.ndarray:
    """The sky's crescent as a mask, turned over as water shows it."""
    mask = np.zeros((size, size), np.uint8)
    h = size // 2
    cv2.circle(mask, (h, h), h - 2, 255, -1, cv2.LINE_AA)
    cv2.circle(mask, (int(size * 0.74), int(size * 0.38)), int(size * 0.43), 0, -1, cv2.LINE_AA)
    return mask[::-1]


@kind(arrive="cut", sound="none", moves=True)
def pond(ctx: Ctx, el: Element) -> None:
    """The near bank and its pond, the moon lying in it. Fields: `broken` and `whole`, the cues it breaks into
    drifting slices and begins to mend."""
    paper(ctx, [(-60, 1240), (220, 1190), (600, 1160), (900, 1185), (1140, 1150), (1140, 1990), (-60, 1990)], BANK, seed=6)
    cx, cy = 640, 1350
    cv2.ellipse(ctx.canvas, (cx, cy), (385, 180), 0, 0, 360, RIM, -1, cv2.LINE_AA)
    cv2.ellipse(ctx.canvas, (cx, cy), (374, 170), 0, 0, 360, WATER, -1, cv2.LINE_AA)
    shattered = 0.0
    if ctx.f >= ctx.cue(el.get("broken")):
        shattered = 1.0 - min(1.0, max(0, ctx.f - ctx.cue(el.get("whole"))) / 40)
        for k in range(3):
            r = ((ctx.f - ctx.cue(el.get("broken"))) * 4 + k * 110) % 330 + 30
            fade = shattered * (1 - r / 360)
            if fade > 0:
                ring = tuple(int(w + (c - w) * fade) for w, c in zip(WATER, RIM))
                cv2.ellipse(ctx.canvas, (cx, cy), (int(r), int(r * 0.45)), 0, 0, 360, ring, 5, cv2.LINE_AA)
    size = 250
    moon = ctx.piece("crescent", lambda: crescent(size))
    offsets = (-190, 120, -90, 205, -160, 70, -215, 150, -60, 180, -130)
    for i, row in enumerate(range(0, size, 23)):
        piece = moon[row : row + (23 if shattered == 0 else max(14, int(23 - 8 * shattered)))]
        sway = offsets[i % len(offsets)] * shattered + 3 * np.sin(ctx.t * 2.2 + i * 0.8)
        x, y = int(cx - size / 2 + sway), cy - size // 2 + row
        roi = ctx.canvas[y : y + len(piece), x : x + size]
        roi += (np.array(MOON, np.float32) - roi) * (piece.astype(np.float32)[..., None] / 255.0)
    for i in range(6):
        y = cy - 110 + i * 46
        x = cx + int(250 * np.sin(i * 2.1 + ctx.t * 0.6))
        cv2.line(ctx.canvas, (x - 45, y), (x + 45, y), (70, 100, 148), 4, cv2.LINE_AA)


@kind(arrive="cut", sound="none", moves=True)
def tumble(ctx: Ctx, el: Element) -> None:
    """A puppet turning over as it falls. Fields: those of `actor`; `from_point`, `to_point` (screen pixels
    of its middle) and `turns` over its time on screen."""
    behind = ctx.canvas
    drawn = []
    for ground in (0.0, 255.0):
        ctx.canvas = np.full_like(behind, ground)
        theater.actor(ctx, el)
        drawn.append(ctx.canvas)
    ctx.canvas = behind
    black, white = drawn
    alpha = np.clip(1.0 - (white - black).mean(axis=2) / 255.0, 0, 1).astype(np.float32)
    ys, xs = np.nonzero(alpha > 0.5)
    if not len(xs):
        return
    middle = (float(xs.min() + xs.max()) / 2, float(ys.min() + ys.max()) / 2)
    p = min(1.0, max(0.0, (ctx.f - el.at) / max(1, el.until - el.at - 1)))
    (x0, y0), (x1, y1) = el.get("from_point"), el.get("to_point")
    spin = cv2.getRotationMatrix2D(middle, -360.0 * float(el.get("turns", 2)) * p, 1.0)
    spin[0, 2] += x0 + (x1 - x0) * p - middle[0]
    spin[1, 2] += y0 + (y1 - y0) * p**1.7 - middle[1]
    color = cv2.warpAffine(black, spin, ctx.size)
    cover = cv2.warpAffine(alpha, spin, ctx.size)[..., None]
    ctx.canvas *= 1.0 - cover
    ctx.canvas += color


KINDS = {"hill": hill, "pond": pond, "tumble": tumble}
