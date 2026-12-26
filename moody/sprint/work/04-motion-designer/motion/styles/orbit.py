# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Chart story with planets: orbits that run at their real ratios, a disc that turns, and bars that race it.

Everything is laid in screen pixels. An orbit's period is the planet's year in days divided by `days_per_second`,
and a disc's turn carries one mark around it, hidden while the mark is on the far side.
"""

import cv2
import numpy as np
from motionkit.elements import Ctx, Element, kind

SUN = (240, 172, 40)
PLANETS = (("Mercury", 88, 110, (130, 124, 118), 17), ("Venus", 225, 190, (217, 152, 62), 27),
           ("Earth", 365, 272, (52, 112, 200), 29), ("Mars", 687, 356, (192, 82, 52), 22))
ORBIT = (190, 184, 172)
INK = (32, 30, 34)


def disc(ctx: Ctx, x: float, y: float, r: float, color: tuple) -> None:
    """A shaded ball with a marker outline."""
    cv2.circle(ctx.canvas, (int(x), int(y)), int(r), color, -1, cv2.LINE_AA)
    cv2.circle(ctx.canvas, (int(x), int(y)), int(r), INK, max(2, int(r / 30)), cv2.LINE_AA)


def globe(ctx: Ctx, x: float, y: float, r: float, angle: float) -> None:
    """Venus as a globe whose clouds and one red mark travel across it as it turns by `angle` radians."""
    size = int(r) * 2 + 2
    face = np.zeros((size, size, 3), np.float32) + (226, 170, 84)
    for i in range(8):
        lon = angle + i * np.pi / 4
        if np.cos(lon) > 0:
            cx = int(r + r * 0.95 * np.sin(lon))
            cy = int(r + r * 0.55 * np.sin(i * 2.6))
            cv2.ellipse(face, (cx, cy), (max(2, int(r * 0.3 * np.cos(lon))), int(r * 0.09)), 0, 0, 360, (240, 198, 122), -1, cv2.LINE_AA)
    if np.cos(angle) > 0:
        cx, wide = int(r + r * 0.82 * np.sin(angle)), max(3, int(r * 0.15 * np.cos(angle)))
        cv2.ellipse(face, (cx, int(r)), (wide, int(r * 0.15)), 0, 0, 360, (178, 52, 36), -1, cv2.LINE_AA)
    yy, xx = np.mgrid[0:size, 0:size]
    d = np.hypot(xx - r, yy - r)
    face *= (1.0 - 0.38 * np.clip((xx - r) / r + (yy - r) / r * 0.4, 0, 1))[..., None]
    alpha = np.clip(r - d, 0, 1)[..., None].astype(np.float32)
    x0, y0 = int(x - r), int(y - r)
    roi = ctx.canvas[y0 : y0 + size, x0 : x0 + size]
    roi += (face - roi) * alpha
    cv2.circle(ctx.canvas, (int(x), int(y)), int(r), INK, 6, cv2.LINE_AA)


@kind(arrive="cut", sound="none", moves=True)
def riddle(ctx: Ctx, el: Element) -> None:
    """The riddle as a picture: a globe still short of one turn while a small planet has already gone round its sun."""
    t = (ctx.f - el.at) / ctx.fps
    globe(ctx, 530, 930, 270, t * 1.7 - 0.9)
    cv2.circle(ctx.canvas, (530, 1390), 130, ORBIT, 4, cv2.LINE_AA)
    disc(ctx, 530, 1390, 48, SUN)
    around = min(1.0, t / 2.3)
    a = -np.pi / 2 + 2 * np.pi * around
    if around > 0.02:
        cv2.ellipse(ctx.canvas, (530, 1390), (130, 130), -90, 0, 360 * around, (30, 150, 110), 10, cv2.LINE_AA)
    disc(ctx, 530 + 130 * np.cos(a), 1390 + 130 * np.sin(a), 26, (217, 152, 62))


@kind(arrive="cut", sound="none", moves=True)
def orrery(ctx: Ctx, el: Element) -> None:
    """The inner planets going round. Fields: `center`, `size` (1.0), `days_per_second` (110), and `named`, a
    cue per planet, from which it is ringed."""
    cx, cy = el.get("center", [530, 800])
    k = float(el.get("size", 1.0))
    disc(ctx, cx, cy, 58 * k, SUN)
    cues = el.get("named", [])
    for i, (_, days, radius, color, r) in enumerate(PLANETS):
        a = 2 * np.pi * ctx.t * float(el.get("days_per_second", 110)) / days + i * 1.9
        x, y = cx + radius * k * np.cos(a), cy + radius * k * np.sin(a)
        called = i < len(cues) and ctx.f >= ctx.cue(cues[i])
        cv2.circle(ctx.canvas, (cx, cy), int(radius * k), color if called else ORBIT, 6 if called else 3, cv2.LINE_AA)
        disc(ctx, x, y, r * k * (1.35 if called else 1.0), color)


@kind(arrive="cut", sound="none", moves=True)
def bar(ctx: Ctx, el: Element) -> None:
    """A bar from `x`, `y`, `h` tall, that grows through `grow`, pairs of a cue and a width, over `dur` frames
    each. Fields: `color` (RGB)."""
    x, y, h = el.get("x"), el.get("y"), el.get("h", 46)
    width, dur = 0.0, int(el.get("dur", 18))
    for cue, target in el.get("grow", []):
        p = min(1.0, max(0.0, (ctx.f - ctx.cue(cue)) / dur))
        width += (target - width) * (1 - (1 - p) ** 3)
    if width >= 2:
        cv2.rectangle(ctx.canvas, (x, y), (int(x + width), y + h), tuple(el.get("color", INK)), -1, cv2.LINE_AA)


@kind(arrive="cut", sound="none", moves=True)
def venus(ctx: Ctx, el: Element) -> None:
    """Venus turning, large. Fields: `center`, `r`."""
    x, y = el.get("center", [530, 710])
    globe(ctx, x, y, float(el.get("r", 250)), (ctx.f - el.at) / ctx.fps * 0.9 - 0.6)


@kind(arrive="cut", sound="none")
def mark(ctx: Ctx, el: Element) -> None:
    """A dashed upright line at `x` from `y0` to `y1`: where the year ends."""
    for y in range(el.get("y0"), el.get("y1"), 26):
        cv2.line(ctx.canvas, (el.get("x"), y), (el.get("x"), y + 14), INK, 4, cv2.LINE_AA)


KINDS = {"riddle": riddle, "orrery": orrery, "bar": bar, "venus": venus, "mark": mark}
