# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Shadow play in a bedroom lit by one candle, with a mouse whose shadow is a giant's.

Every kind is drawn in world pixels measured from the stage's `center` place (the middle of the floor line), so the
camera moves them with the puppet. `room` paints the whole wall and floor, the shadow on it, the bed, and the toy
chest; `candle` and `blanket` are laid over the puppet. The candle is one element both read, so the wall's light and
the flame stay in the same place. What has not come out yet, the candle before it is lifted and the mouse before it
has climbed up, is painted by `room` ahead of the chest, so the chest hides it and nothing appears from nothing.
"""

import cv2
import numpy as np
from motionkit.elements import Ctx, Element, kind

DARK = (16, 9, 20)
RIM = (255, 178, 104)
SHADE = (66, 26, 48)
WAX = (226, 208, 170)


def track(ctx: Ctx, pairs: list) -> np.ndarray:
    """The values of `pairs`, each a cue and a list of numbers, eased between their frames."""
    frames = [ctx.cue(cue) for cue, _ in pairs]
    values = np.array([v for _, v in pairs], np.float64)
    i = int(np.clip(np.searchsorted(frames, ctx.f, side="right"), 1, len(frames) - 1))
    a = np.clip((ctx.f - frames[i - 1]) / max(1, frames[i] - frames[i - 1]), 0, 1)
    a = a * a * (3 - 2 * a)
    return values[i - 1] + (values[i] - values[i - 1]) * a


def points(ctx: Ctx, pairs) -> np.ndarray:
    """Offsets from the stage's `center` as screen pixels, rounded for OpenCV."""
    cx, cy = ctx.place("center")
    return np.round(ctx.to_screen(np.asarray(pairs, np.float64) + (cx, cy))).astype(
        np.int32
    )


def paint(ctx: Ctx, mask: np.ndarray, color: tuple, alpha: float = 1.0) -> None:
    """A color laid over the frame through a mask."""
    weight = mask.astype(np.float32)[..., None] * (alpha / 255.0)
    ctx.canvas += (np.array(color, np.float32) - ctx.canvas) * weight


def fill(ctx: Ctx, pairs: list, color: tuple, alpha: float = 1.0) -> None:
    """A polygon in world offsets."""
    mask = np.zeros((ctx.H, ctx.W), np.uint8)
    cv2.fillPoly(mask, [points(ctx, pairs)], 255, cv2.LINE_AA)
    paint(ctx, mask, color, alpha)


def line(
    ctx: Ctx, pairs: list, color: tuple, width: float, closed: bool = False
) -> None:
    """A stroke through world offsets."""
    cv2.polylines(
        ctx.canvas,
        [points(ctx, pairs)],
        closed,
        color,
        max(1, int(width * ctx.zoom)),
        cv2.LINE_AA,
    )


def box(x0: float, y0: float, x1: float, y1: float) -> list:
    """A rectangle's corners."""
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def oval(x: float, y: float, rx: float, ry: float, lean: float = 0.0) -> np.ndarray:
    """An ellipse as a polygon, turned clockwise on screen by `lean` degrees."""
    a = np.linspace(0, 2 * np.pi, 48, endpoint=False)
    t = np.radians(lean)
    ex, ey = rx * np.cos(a), ry * np.sin(a)
    return np.stack(
        [x + ex * np.cos(t) - ey * np.sin(t), y + ex * np.sin(t) + ey * np.cos(t)], 1
    )


def mouse(
    ctx: Ctx,
    x: float,
    y: float,
    u: float,
    raised: float,
    thin: float,
    wash: float = 0.0,
) -> np.ndarray:
    """A sitting mouse's mask, its feet at `(x, y)` and `u` tall.

    `raised` lifts the paws from the chest (0) to over the shoulders (1); `wash` brings them to the face. `thin` is
    how much of a mouse the outline shows: at 0 the shadow is a giant's, its ears drawn up to points like sails, a
    heavy nose and chin in place of the snout, and no tail or whiskers, so the turn is not given away; at 1 it is the
    mouse.
    """
    mask = np.zeros((ctx.H, ctx.W), np.uint8)

    def at(pairs) -> np.ndarray:
        return points(ctx, np.asarray(pairs, np.float64) * u + (x, y))

    def shape(pairs) -> None:
        cv2.fillPoly(mask, [at(pairs)], 255, cv2.LINE_AA)

    def stroke(pairs, width, level: int = 255) -> None:
        cv2.polylines(
            mask,
            [at(pairs)],
            False,
            level,
            max(1, int(width * u * ctx.zoom)),
            cv2.LINE_AA,
        )

    nod = np.array((0.012 * np.sin(ctx.t * 2.6), 0.010 * np.sin(ctx.t * 1.9)))
    twitch = 7 * max(0.0, np.sin(ctx.t * 5.0)) ** 6
    giant = 1 - thin
    shape(oval(0.10, -0.29, 0.27, 0.29))
    shape(oval(-0.01, -0.46, 0.17 + 0.07 * giant, 0.22))
    shape(oval(-0.07, -0.67, 0.165, 0.15) + nod)
    brute = np.array(
        [
            (-0.12, -0.815),
            (-0.235, -0.75),
            (-0.215, -0.705),
            (-0.30, -0.63),
            (-0.215, -0.585),
            (-0.25, -0.515),
            (-0.17, -0.49),
            (-0.06, -0.50),
        ]
    )
    snout = np.array(
        [
            (-0.12, -0.815),
            (-0.22, -0.755),
            (-0.31, -0.71),
            (-0.49, -0.615),
            (-0.485, -0.575),
            (-0.36, -0.555),
            (-0.24, -0.54),
            (-0.08, -0.53),
        ]
    )
    shape(brute * giant + snout * thin + nod)
    if thin > 0.6:
        shape(oval(-0.49, -0.598, 0.028, 0.027) + nod)
    for cx, cy, rx, ry, lean in (
        (0.075, -0.875, 0.115, 0.17, 32 + twitch),
        (-0.145, -0.875, 0.078, 0.14, -8 - twitch),
    ):
        ear = oval(0, 0, rx, ry)
        up = np.clip(-ear[:, 1] / ry, 0, 1)
        ear[:, 0] *= 1 - 0.92 * giant * up**1.5
        ear[:, 1] *= 1 + 0.55 * giant * up**3
        t = np.radians(lean)
        shape(
            ear @ np.array(((np.cos(t), np.sin(t)), (-np.sin(t), np.cos(t))))
            + (cx, cy)
            + nod
        )
    shape(oval(-0.05, -0.035, 0.19, 0.045))
    for near in (0, 1):
        tremble = 0.012 * np.sin(ctx.t * 3.1 + near * 2)
        hand = np.array(
            (
                -0.33 - 0.25 * raised + 0.07 * near,
                -0.34 - 0.42 * raised + 0.13 * near + tremble,
            )
        )
        rub = np.array(
            (-0.37 + 0.04 * near, -0.56 + 0.04 * np.sin(ctx.t * 17 + near * 2.4))
        )
        hand = hand * (1 - wash) + rub * wash
        shoulder = np.array((-0.08, -0.45 + 0.05 * near))
        elbow = np.array((-0.27 - 0.13 * raised, -0.30 - 0.08 * raised + 0.07 * near))
        apart = near * raised * giant
        shoulder += (np.array((0.10, -0.45)) - shoulder) * apart
        elbow += (np.array((0.36, -0.46)) - elbow) * apart
        hand += (np.array((0.44, -0.74 + tremble)) - hand) * apart
        stroke([shoulder, elbow, hand], 0.07)
        shape(oval(hand[0], hand[1], 0.045, 0.045))
        if raised > 0.3 and not wash:
            for finger in (-0.6, 0.0, 0.6):
                a = np.pi * (1.08 + 0.3 * raised) + finger
                reach = np.array((np.cos(a), np.sin(a)))
                reach[0] *= -1 if apart > 0.5 else 1
                stroke([hand, hand + 0.11 * reach], 0.024)
    if thin > 0:
        for dy in (-0.09, 0.0, 0.08):
            stroke(
                [np.array((-0.40, -0.60)) + nod, np.array((-0.60, -0.61 + dy)) + nod],
                0.008,
                int(255 * thin),
            )
    if thin > 0.05:
        flick = 0.035 * np.sin(ctx.t * 4.0)
        tail = np.array(
            [
                (0.32, -0.12),
                (0.47, -0.035),
                (0.60, -0.06),
                (0.66, -0.20 + flick),
                (0.60, -0.32 + flick),
            ]
        )
        stroke(tail[0] + (tail - tail[0]) * thin, 0.038)
    return mask


def behind(x: float, y: float) -> bool:
    """Whether a flame at this offset still has its candle behind the toy chest."""
    return x > 150 and y > -296


def flame_and_wax(ctx: Ctx, x: float, y: float) -> None:
    """A candle in its holder, its flame at this offset."""
    fill(ctx, box(x - 13, y + 18, x + 13, y + 82), WAX)
    fill(ctx, box(x - 34, y + 80, x + 34, y + 96), DARK)
    lean = 4 * np.sin(ctx.t * 11) + 2 * np.sin(ctx.t * 23)
    for wide, tall, color in (
        (17, 46, (255, 150, 60)),
        (10, 32, (255, 214, 120)),
        (5, 18, (255, 250, 226)),
    ):
        flame = [
            (x - wide, y + 6),
            (x - wide * 0.7, y - tall * 0.3),
            (x + lean * tall / 46, y - tall),
            (x + wide * 0.7, y - tall * 0.3),
            (x + wide, y + 6),
            (x, y + 17),
        ]
        fill(ctx, flame, color)


def climber(ctx: Ctx, out: float, wash: float) -> None:
    """The mouse itself, climbing up from behind the chest over the half second after `out` turns zero."""
    up = min(1.0, out / 15)
    mx, my = 265, -198 + 190 * (1 - up * up * (3 - 2 * up))
    body = mouse(ctx, mx, my, 165, 0.0, 1.0, wash)
    halo = cv2.GaussianBlur(body, (0, 0), 7 * ctx.zoom)
    paint(ctx, halo, (255, 214, 150), 0.55)
    paint(ctx, body, (112, 100, 108))
    head = np.array((mx, my))
    fill(ctx, oval(0.075, -0.875, 0.075, 0.12, 32) * 165 + head, (214, 138, 134))
    fill(
        ctx,
        oval(-0.19, -0.70, 0.024, 0.030 if not wash else 0.008) * 165 + head,
        DARK,
    )
    fill(ctx, oval(-0.49, -0.598, 0.033, 0.032) * 165 + head, (222, 120, 122))


@kind(arrive="cut", sound="none", moves=True)
def room(ctx: Ctx, el: Element) -> None:
    """The wall, the shadow on it, the floor, the bed, and the toy chest, with what hides behind it.

    Fields: `shadow`, pairs of a cue and `[x, y, u, raised, thin]`; `light`, the candle's `path`; `mouse`, the cue
    it comes out on; `wash`, the cue it starts washing.
    """
    lx, ly = track(ctx, el.get("light"))
    cx, cy = ctx.place("center")
    sx, sy = ctx.to_screen(np.array((cx + lx, cy + ly)))
    yy, xx = np.ogrid[0 : ctx.H, 0 : ctx.W]
    far = np.sqrt((xx - sx) ** 2 + ((yy - sy) * 0.82) ** 2) / ctx.zoom
    flicker = 1 + 0.035 * np.sin(ctx.t * 13) + 0.025 * np.sin(ctx.t * 29 + 1)
    near = np.clip(np.exp(-((far / 1020.0) ** 2)) * flicker, 0, 1).astype(np.float32)[
        ..., None
    ]
    ctx.canvas[...] = (
        np.array((38, 24, 56), np.float32) * (1 - near)
        + np.array((246, 160, 82), np.float32) * near
    )
    stripes = np.zeros((ctx.H, ctx.W), np.uint8)
    for x in range(-1105, 1100, 130):
        cv2.fillPoly(stripes, [points(ctx, box(x, -2400, x + 40, 0))], 255, cv2.LINE_AA)
    paint(ctx, stripes, (40, 16, 40), 0.10)

    for frame in (
        box(-305, -735, -55, 0),
        box(-278, -705, -82, -420),
        box(-278, -385, -82, -40),
    ):
        line(ctx, frame, (58, 28, 44), 11, True)
    fill(ctx, oval(-90, -360, 16, 16), (58, 28, 44))
    fill(ctx, box(-500, -900, -330, -620), (28, 38, 84))
    fill(ctx, oval(-440, -820, 34, 34), (232, 236, 214))
    line(ctx, box(-500, -900, -330, -620), DARK, 14, True)
    line(ctx, [(-415, -900), (-415, -620)], DARK, 9)

    x, y, u, raised, thin = track(ctx, el.get("shadow"))
    out = ctx.since(el.get("mouse"))
    wash = float(np.clip(ctx.since(el.get("wash")) / 8, 0, 1))
    shade = mouse(ctx, x, y, u, raised, thin, wash if out >= 0 else 0.0)
    soft = max(1.2, u / 110.0) * ctx.zoom
    shade = cv2.GaussianBlur(shade, (0, 0), soft)
    floor_y = int(points(ctx, [(0, 0)])[0][1])
    shade[max(0, floor_y) :] = 0
    paint(ctx, shade, SHADE, 0.88)

    fill(ctx, box(-1200, 0, 1200, 900), (50, 26, 38))
    for row, y_ in enumerate((0, 70, 170, 310)):
        line(
            ctx,
            [(-1200, y_), (1200, y_)],
            (112, 62, 52) if row == 0 else (32, 15, 26),
            6 if row == 0 else 4,
        )

    fill(ctx, box(-530, -135, -95, -55), DARK)
    for leg in (-520, -130):
        fill(ctx, box(leg, -60, leg + 26, 30), DARK)
    fill(
        ctx,
        [(-530, -135), (-530, -360), (-495, -385), (-450, -360), (-450, -135)],
        DARK,
    )
    fill(ctx, oval(-400, -150, 66, 30), (196, 168, 160))
    line(ctx, [(-450, -137), (-95, -137)], RIM, 3)

    if behind(lx, ly):
        glow = np.zeros((ctx.H, ctx.W), np.uint8)
        cv2.fillPoly(glow, [points(ctx, oval(lx, -215, 75, 60))], 255, cv2.LINE_AA)
        paint(ctx, cv2.GaussianBlur(glow, (0, 0), 24 * ctx.zoom), (255, 232, 170), 0.8)
        flame_and_wax(ctx, lx, ly)
    if out >= 0:
        climber(ctx, out, wash)

    fill(ctx, box(165, -175, 400, 25), DARK)
    fill(ctx, box(150, -200, 415, -168), DARK)
    line(ctx, [(150, -200), (415, -200)], RIM, 4)
    line(ctx, box(188, -148, 377, 2), (74, 36, 40), 6, True)
    fill(ctx, oval(282, -95, 16, 20), (130, 74, 50))


@kind(arrive="cut", sound="none", moves=True)
def candle(ctx: Ctx, el: Element) -> None:
    """The candle once it is out from behind the chest. Fields: `light`, pairs of a cue and the flame's world offset then."""
    x, y = track(ctx, el.get("light"))
    if not behind(x, y):
        flame_and_wax(ctx, x, y)


@kind(arrive="cut", sound="none", moves=True)
def blanket(ctx: Ctx, el: Element) -> None:
    """The bed's blanket and base over the puppet's legs. Fields: `pull`, pairs of a cue and `[height]` of its top edge."""
    top = float(track(ctx, el.get("pull"))[0])
    edge = [
        (-430, -150),
        (-385, -150 - top * 0.55),
        (-315, -150 - top),
        (-230, -150 - top * 0.82),
        (-160, -150 - top * 0.35),
        (-95, -160),
    ]
    fill(ctx, [*edge, (-90, -70), (-430, -80)], (92, 40, 70))
    line(ctx, edge, RIM, 5)
    fill(ctx, box(-530, -84, -95, 40), DARK)
    line(ctx, [(-505, -40), (-120, -40)], (74, 36, 40), 6)


KINDS = {"room": room, "candle": candle, "blanket": blanket}
