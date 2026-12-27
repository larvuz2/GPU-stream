# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Shadow play with its own lighthouse, hand lantern, and rising tide, so a light can blink on a word.

Every kind is drawn in world pixels measured from the stage's `center` place (the middle of the ground line),
so the camera moves them with the puppets. A light's `flashes` are cues; each one lights it at once and lets it
die away, which is what reads as a blink with the sound off.

The `sea` setting stands a small lit lighthouse on its far island, which would be a second lighthouse in a story
about one, so loading this style empties that builder. With it gone the moon would rise behind this style's own
lighthouse, so loading also moves every sky's sun or moon to the open left of the frame.
"""

import cv2
import numpy as np
from motionkit import scenery
from motionkit.elements import Ctx, Element, kind

scenery.lighthouse = lambda seed=0: []
_sky_body = scenery.sky_body


def moon_left(sc: scenery.Scenery, look: str) -> tuple[str, float, float, float, float]:
    """The setting's sun or moon, a third of the frame's width in from the left."""
    body, _, y, radius, reach = _sky_body(sc, look)
    return body, sc.w * 0.3, y, radius, reach


scenery.sky_body = moon_left

LIT = (255, 226, 150)
HALO = (255, 190, 110)
DARK = (5, 7, 16)
RIM = (150, 170, 205)
WATER = (13, 25, 54)
FOAM = (150, 180, 215)


def strength(ctx: Ctx, el: Element) -> float:
    """How lit a light is now, 0 to 1: full for `hold` frames from a cue of `flashes`, then dying away.

    From the cue `stay`, where there is one, it comes on and stays on.
    """
    hold, fade = int(el.get("hold", 5)), 6
    best = 0.0
    for cue in el.get("flashes", []):
        age = ctx.f - ctx.cue(cue)
        if 0 <= age < hold + fade:
            best = max(best, 1.0 if age < hold else 1.0 - (age - hold + 1) / (fade + 1))
    if el.get("stay") and ctx.f >= ctx.cue(el.get("stay")):
        best = max(best, min(1.0, (ctx.f - ctx.cue(el.get("stay")) + 1) / 4))
    return best


def points(ctx: Ctx, pairs: list) -> np.ndarray:
    """Offsets from the stage's `center` as screen pixels, rounded for OpenCV."""
    cx, cy = ctx.place("center")
    return np.round(ctx.to_screen(np.array([(cx + x, cy + y) for x, y in pairs], np.float64))).astype(np.int32)


def fill(ctx: Ctx, pairs: list, color: tuple, alpha: float = 1.0, soft: float = 0.0) -> None:
    """A polygon in world offsets painted over the frame, its edge blurred by `soft` screen pixels."""
    mask = np.zeros((ctx.H, ctx.W), np.uint8)
    cv2.fillPoly(mask, [points(ctx, pairs)], 255, cv2.LINE_AA)
    if soft:
        mask = cv2.GaussianBlur(mask, (0, 0), soft)
    weight = mask.astype(np.float32)[..., None] * (alpha / 255.0)
    ctx.canvas += (np.array(color, np.float32) - ctx.canvas) * weight


def glow(ctx: Ctx, at: tuple, radius: float, alpha: float, color: tuple = HALO) -> None:
    """A round light screened over the frame around a world offset."""
    if alpha <= 0:
        return
    x, y = points(ctx, [at])[0]
    yy, xx = np.ogrid[0 : ctx.H, 0 : ctx.W]
    near = np.exp(-(((xx - x) ** 2 + (yy - y) ** 2) / (radius * ctx.zoom) ** 2)).astype(np.float32)[..., None]
    ctx.canvas += (255.0 - ctx.canvas) * near * (np.array(color, np.float32) / 255.0) * alpha


@kind(arrive="cut", sound="none", moves=True)
def tower(ctx: Ctx, el: Element) -> None:
    """The dark lighthouse on its rock, its beam thrown left on each cue of `flashes` and held from `stay`. Fields: `x`, the world offset of its axis."""
    x = float(el.get("x", 260))
    lit = strength(ctx, el)
    lamp = (x, -790)
    if lit:
        fill(ctx, [(x - 40, -815), (x - 1500, -900), (x - 1500, -250), (x - 40, -765)], LIT, 0.34 * lit, 26)
        glow(ctx, lamp, 330, 0.75 * lit)
    body = [(x - 125, 40), (x - 72, -735), (x + 72, -735), (x + 125, 40)]
    rock = [(x - 420, 90), (x - 365, -20), (x - 300, -62), (x + 150, -52), (x + 250, 5), (x + 320, 90)]
    fill(ctx, rock, DARK)
    cv2.polylines(ctx.canvas, [points(ctx, rock[:4])], False, RIM, 3, cv2.LINE_AA)
    fill(ctx, body, DARK)
    fill(ctx, [(x - 100, -735), (x + 100, -735), (x + 100, -755), (x - 100, -755)], DARK)
    cv2.polylines(ctx.canvas, [points(ctx, [(x - 125, -40), (x - 72, -735)])], False, RIM, 3, cv2.LINE_AA)
    room = [(x - 55, -755), (x + 55, -755), (x + 55, -840), (x - 55, -840)]
    fill(ctx, room, (24, 32, 58))
    fill(ctx, room, LIT, lit)
    for bar in (-55, -18, 18, 55):
        cv2.line(ctx.canvas, *points(ctx, [(x + bar, -755), (x + bar, -840)]), DARK, max(2, int(7 * ctx.zoom)), cv2.LINE_AA)
    fill(ctx, [(x - 84, -836), (x, -918), (x + 84, -836)], DARK)
    fill(ctx, [(x - 6, -950), (x + 6, -950), (x + 6, -905), (x - 6, -905)], DARK)
    if lit:
        glow(ctx, lamp, 80, lit, (255, 244, 214))


@kind(arrive="cut", sound="none", moves=True)
def lantern(ctx: Ctx, el: Element) -> None:
    """A hand lantern on a post, shuttered until a cue of `flashes`. Fields: `x`, its world offset."""
    x = float(el.get("x", -120))
    lit = strength(ctx, el)
    glow(ctx, (x, -178), 170, 0.8 * lit)
    fill(ctx, [(x - 9, 20), (x - 7, -132), (x + 7, -132), (x + 9, 20)], DARK)
    fill(ctx, [(x - 38, -132), (x + 38, -132), (x + 38, -146), (x - 38, -146)], DARK)
    glass = [(x - 27, -146), (x + 27, -146), (x + 27, -212), (x - 27, -212)]
    fill(ctx, glass, (112, 82, 52))
    fill(ctx, glass, (255, 240, 196), lit)
    cv2.polylines(ctx.canvas, [points(ctx, glass)], True, DARK, max(2, int(9 * ctx.zoom)), cv2.LINE_AA)
    fill(ctx, [(x - 37, -212), (x, -246), (x + 37, -212)], DARK)
    cv2.polylines(ctx.canvas, [points(ctx, [(x - 16, -240), (x, -268), (x + 16, -240)])], False, DARK, max(2, int(6 * ctx.zoom)), cv2.LINE_AA)


@kind(arrive="cut", sound="none", moves=True)
def tide(ctx: Ctx, el: Element) -> None:
    """The sea in front of the shore, rising. Fields: `rise`, pairs of a cue and the waterline's world offset then
    (negative is higher); `flashes`, the lighthouse's cues, whose light lies on the water.

    It is laid before the lighthouse and the puppets on its rock, so the rock stays dry while the shore goes under.
    """
    keys = [(ctx.cue(cue), float(level)) for cue, level in el.get("rise", [])]
    level = float(np.interp(ctx.f, [k[0] for k in keys], [k[1] for k in keys]))
    xs = np.linspace(-1000, 1000, 160)
    wave = 9 * np.sin(xs / 61 + ctx.t * 3.1) + 5 * np.sin(xs / 23 - ctx.t * 4.3)
    edge = list(zip(xs.tolist(), (level + wave).tolist()))
    fill(ctx, [(-1000, 900), *edge, (1000, 900)], WATER, 0.94)
    cv2.polylines(ctx.canvas, [points(ctx, edge)], False, FOAM, max(2, int(5 * ctx.zoom)), cv2.LINE_AA)
    for row in range(1, 7):
        drift = (ctx.t * (14 + 5 * row) * (-1) ** row) % 190
        for start in np.arange(-900 + drift + 67 * row, 900, 290):
            dash = [(start + d, level + row * 58 + 4 * np.sin(d / 14 + ctx.t * 3)) for d in range(0, 80, 10)]
            cv2.polylines(ctx.canvas, [points(ctx, dash)], False, (56, 84, 130), max(1, int(3 * ctx.zoom)), cv2.LINE_AA)
    lit = strength(ctx, el)
    if lit:
        for row in range(10):
            y, half = level + 26 + row * 34, 70 - row * 4 + 16 * np.sin(row * 2.3 + ctx.t * 9)
            fill(ctx, [(10 - half, y), (10 + half, y), (10 + half, y + 8), (10 - half, y + 8)], LIT, lit * (0.8 - row * 0.065), 1.5)


KINDS = {"tower": tower, "lantern": lantern, "tide": tide}
