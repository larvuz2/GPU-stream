# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Paper theater with a sack of wind, a kite on a string, a coin that travels, and gusts.

Everything is placed in world pixels from the stage's `center`, so the camera carries it with the puppets. A thing
that travels has `moves`, each `[cue, frames, x, y, angle, arc]`: from the cue it goes from where it is to the new
place in that many frames, `arc` pixels above the straight line at the middle of the way. A `coin` may instead ride
an actor between two cues.
"""

import cv2
import numpy as np
from motionkit import scenery
from motionkit.elements import Ctx, Element, kind
from motionkit.styles import theater

RIM = (250, 244, 228)
INK = (47, 43, 45)
SACK = (201, 160, 104)
ROPE = (119, 69, 55)
RED = (197, 97, 66)
BLUE = (41, 59, 96)
GOLD = (240, 188, 52)
WALL = (240, 233, 219)

# the field's own mill stands cut off at the edge and cannot turn; `windmill` below takes its place
scenery.windmill = lambda seed=0: []


def screen(ctx: Ctx, pts: list) -> np.ndarray:
    """Offsets from the stage's `center` as whole screen pixels."""
    cx, cy = ctx.place("center")
    return np.round(
        ctx.to_screen(np.array([(cx + x, cy + y) for x, y in pts], np.float64))
    ).astype(np.int32)


def paper(ctx: Ctx, pts: list, color: tuple, rim: tuple = RIM) -> None:
    """A cut sheet of paper with a soft shadow under it and a pale edge."""
    edge = screen(ctx, pts)
    lo = np.maximum(edge.min(axis=0) - 30, 0)
    hi = np.minimum(edge.max(axis=0) + 30, (ctx.W, ctx.H))
    if np.any(hi <= lo):
        return
    roi = ctx.canvas[lo[1] : hi[1], lo[0] : hi[0]]
    mask = np.zeros(roi.shape[:2], np.uint8)
    cv2.fillPoly(mask, [edge - lo], 255, cv2.LINE_AA)
    shade = (
        cv2.GaussianBlur(np.roll(mask, 12, axis=0), (0, 0), 8).astype(np.float32)[
            ..., None
        ]
        / 255.0
    )
    roi *= 1.0 - 0.3 * shade
    roi += (np.array(color, np.float32) - roi) * (
        mask.astype(np.float32)[..., None] / 255.0
    )
    cv2.polylines(ctx.canvas, [edge], True, rim, max(2, int(4 * ctx.zoom)), cv2.LINE_AA)


def line(ctx: Ctx, pts: list, color: tuple, width: float) -> None:
    """A round stroke through `pts`."""
    cv2.polylines(
        ctx.canvas,
        [screen(ctx, pts)],
        False,
        color,
        max(2, int(width * ctx.zoom)),
        cv2.LINE_AA,
    )


def travel(ctx: Ctx, el: Element, f: int) -> tuple[float, float, float]:
    """Where a thing that travels is at frame `f`: x, y, and its angle in degrees."""
    x, y = el.get("start")[:2]
    a = el.get("start")[2] if len(el.get("start")) > 2 else 0.0
    for cue, frames, tx, ty, ta, arc in el.get("moves", []):
        begun = ctx.cue(cue)
        if f < begun:
            break
        p = min(1.0, (f - begun) / max(1, frames))
        q = p * p * (3 - 2 * p)
        x, y, a = (
            x + (tx - x) * q,
            y + (ty - y) * q - arc * 4 * q * (1 - q),
            a + (ta - a) * q,
        )
    return x, y, a


def turned(x: float, y: float, a: float, pts: list) -> list:
    """`pts` turned `a` degrees about the origin and set down at (`x`, `y`)."""
    c, s = np.cos(np.radians(a)), np.sin(np.radians(a))
    return [(x + px * c - py * s, y + px * s + py * c) for px, py in pts]


@kind(arrive="cut", sound="none", moves=True)
def sack(ctx: Ctx, el: Element) -> None:
    """A tied sack marked WIND, its belly heaving. Fields: `at_x`; `open`, the cue it is untied and goes flat."""
    x = float(el.get("at_x"))
    gone = min(1.0, max(0.0, (ctx.f - ctx.cue(el.get("open"))) / 20))
    swell = 1.0 + (1 - gone) * 0.05 * np.sin(ctx.t * 7)
    wide, tall = 130 * swell, 270 * (1 - 0.62 * gone) / swell
    belly = [
        (
            x + wide * np.cos(t) * (1.0 if np.sin(t) < 0.3 else 0.9),
            -tall / 2 + tall / 2 * np.sin(t),
        )
        for t in np.linspace(0, 2 * np.pi, 40)
    ]
    neck = -tall + 14
    spread = 30 + 45 * gone
    paper(
        ctx,
        [
            (x - 26, neck + 10),
            (x - spread, neck - 62 + 40 * gone),
            (x, neck - 40 + 20 * gone),
            (x + spread, neck - 66 + 40 * gone),
            (x + 26, neck + 10),
        ],
        SACK,
    )
    paper(ctx, belly, SACK)
    if gone == 0:
        line(ctx, [(x - 36, neck + 8), (x + 36, neck + 8)], ROPE, 16)
    else:
        line(
            ctx,
            [
                (x + 40, neck + 10),
                (x + 100, neck - 30 * (1 - gone) + 60 * gone),
                (x + 130, -10),
            ],
            ROPE,
            10,
        )
    at = screen(ctx, [(x - 96, -tall / 2 + 22 * (1 - 0.6 * gone))])[0]
    mask = np.zeros((ctx.H, ctx.W), np.uint8)
    cv2.putText(
        mask,
        "WIND",
        (int(at[0]), int(at[1])),
        cv2.FONT_HERSHEY_DUPLEX,
        2.1 * ctx.zoom * (1 - 0.2 * gone),
        255,
        max(2, int(6 * ctx.zoom)),
        cv2.LINE_AA,
    )
    ctx.canvas += (np.array(INK, np.float32) - ctx.canvas) * (
        mask.astype(np.float32)[..., None] / 255.0
    )


def curl(x: float, y: float, size: float, turn: float) -> list:
    """A stroke of wind: a straight run that ends in a curl."""
    run = [(x - size * 2.2, y + size * 0.5), (x - size * 0.9, y + size * 0.5)]
    return run + [
        (
            x + size * 0.5 * (1 - t / 9) * np.sin(t * turn),
            y + size * 0.5 * (1 - t / 9) * np.cos(t * turn),
        )
        for t in np.linspace(0, 5.5, 26)
    ]


@kind(arrive="cut", sound="none", moves=True)
def puff(ctx: Ctx, el: Element) -> None:
    """The little wind that was in the sack: a small cloud with one curl that rises from `at_x`, shrinks, and is gone."""
    age = ctx.f - el.at
    if age >= 36:
        return
    x = float(el.get("at_x"))
    size = 105 * min(1.0, (age + 2) / 7) * min(1.0, (36 - age) / 16)
    y = -230 - age * 4.5
    cloud = [
        (
            x + size * 1.3 * (1 + 0.22 * abs(np.sin(4 * t))) * np.cos(t),
            y + size * 0.8 * (1 + 0.22 * abs(np.sin(4 * t))) * np.sin(t),
        )
        for t in np.linspace(0, 2 * np.pi, 60)
    ]
    paper(ctx, cloud, (255, 253, 246), (197, 215, 222))
    line(
        ctx, curl(x + size * 0.3, y - size * 0.1, size * 0.45, 1.0), (125, 165, 180), 9
    )


@kind(arrive="cut", sound="none", moves=True)
def kite(ctx: Ctx, el: Element) -> None:
    """A kite, its string to the girl's `hand`, and a tail. Fields: `start`, `moves`, `hand`, `aloft` (cue of the wind)."""
    x, y, a = travel(ctx, el, ctx.f)
    flying = min(1.0, max(0.0, (ctx.f - ctx.cue(el.get("aloft"))) / 30))
    x += flying * 16 * np.sin(ctx.t * 3.1)
    y += flying * 11 * np.sin(ctx.t * 4.3)
    a += flying * 7 * np.sin(ctx.t * 2.6)
    hx, hy = el.get("hand")
    foot = turned(x, y, a, [(0, 135 * (1 - 0.32 * flying))])[0]
    sag = 130 * (1 - flying) + 30
    mid = (
        (hx + foot[0]) / 2 + 40 * flying,
        max(hy, foot[1]) * (1 - flying) + (hy + foot[1]) / 2 * flying + sag * 0.4,
    )
    string = [
        tuple(
            (1 - t) ** 2 * np.array((hx, hy))
            + 2 * t * (1 - t) * np.array(mid)
            + t**2 * np.array(foot)
        )
        for t in np.linspace(0, 1, 30)
    ]
    line(ctx, string, INK, 5)
    # the tail streams away from the hand, so it never hangs over the girl's face
    side = max(-1.0, min(1.0, (x - hx) / 80))
    tail = [
        (
            foot[0]
            + side * flying * i * 17
            - (1 - flying) * i * 3
            + 14 * np.sin(ctx.t * 8 * flying - i * 0.9),
            min(-8.0, foot[1] + i * 19 - flying * i * 4),
        )
        for i in range(11)
    ]
    line(ctx, tail, ROPE, 6)
    for i in (3, 6, 9):
        bx, by = tail[i]
        paper(
            ctx,
            [
                (bx - 26, by - 16),
                (bx, by),
                (bx + 26, by - 16),
                (bx + 26, by + 16),
                (bx, by),
                (bx - 26, by + 16),
            ],
            GOLD,
        )
    k = 1 - 0.32 * flying

    def at(px: float, py: float) -> tuple:
        return turned(x, y, a, [(px * k, py * k)])[0]

    top, right, left, low = at(0, -150), at(105, -30), at(-105, -30), at(0, 135)
    knot = at(0, -30)
    paper(ctx, [top, right, low, left], RED)
    paper(ctx, [top, knot, left], (231, 163, 151))
    paper(ctx, [knot, right, low], (231, 163, 151))
    line(ctx, [top, low], BLUE, 7)
    line(ctx, [left, right], BLUE, 7)


@kind(arrive="cut", sound="none", moves=True)
def coin(ctx: Ctx, el: Element) -> None:
    """A gold coin. Fields: `start`, `moves`; `follow`, an actor it rides from the cue `taken` to the cue `lost`."""
    x, y, _ = travel(ctx, el, ctx.f)
    taken, lost = ctx.cue(el.get("taken")), ctx.cue(el.get("lost"))
    if ctx.f >= taken:
        other = next(e for e in ctx.scene.elements if e.id == el.get("follow"))
        world = theater.stage_world(ctx)
        act = world.actor(ctx.scene, other)

        def held(f: int) -> tuple[float, float]:
            mf = world.motion_frame(ctx.scene, other, f)
            x = act.x(mf) - ctx.place("center")[0]
            return x + act.facing(mf) * float(el.get("jaw", 175)), float(
                el.get("jaw_y", -175)
            )

        if ctx.f < lost:
            x, y = held(ctx.f)
        else:
            p = min(1.0, (ctx.f - lost) / float(el.get("flight", 40)))
            q = p * p * (3 - 2 * p)
            x0, y0 = held(lost)
            x1, y1 = el.get("home")
            x, y = (
                x0 + (x1 - x0) * q,
                y0 + (y1 - y0) * q - float(el.get("arc", 500)) * 4 * q * (1 - q),
            )
            for i in range(1, 8):
                if 0 < p < 1:
                    r = max(0.0, q - i * 0.035)
                    dot = screen(
                        ctx,
                        [
                            (
                                x0 + (x1 - x0) * r,
                                y0
                                + (y1 - y0) * r
                                - float(el.get("arc", 500)) * 4 * r * (1 - r),
                            )
                        ],
                    )[0]
                    cv2.circle(
                        ctx.canvas,
                        (int(dot[0]), int(dot[1])),
                        max(2, int((13 - i) * ctx.zoom)),
                        RIM,
                        -1,
                        cv2.LINE_AA,
                    )
    spin = (
        1.0
        if ctx.f >= lost + el.get("flight", 40)
        else abs(np.cos(ctx.t * 4)) * 0.45 + 0.55
    )
    r = 40.0 if taken <= ctx.f < lost else 52.0
    disc = [
        (x + r * spin * np.cos(t), y + r * np.sin(t))
        for t in np.linspace(0, 2 * np.pi, 36)
    ]
    paper(ctx, disc, GOLD, (255, 228, 140))
    line(
        ctx,
        [
            (x + r * 0.63 * spin * np.cos(t), y + r * 0.63 * np.sin(t))
            for t in np.linspace(0, 2 * np.pi, 36)
        ],
        ROPE,
        5,
    )
    line(
        ctx,
        [(x - 5 * spin, y - 12), (x + 4 * spin, y - 19), (x + 4 * spin, y + 18)],
        ROPE,
        8,
    )


@kind(arrive="cut", sound="none", moves=True)
def gusts(ctx: Ctx, el: Element) -> None:
    """The real wind: long curls that cross the whole frame from left to right."""
    age = ctx.f - el.at
    thin = min(1.0, max(0.0, (el.until - ctx.f) / 12))
    for i, (y, lag, size) in enumerate(
        ((-640, 0, 80), (-240, 7, 62), (-900, 14, 58), (-420, 24, 70), (-90, 33, 46))
    ):
        run = age - lag
        if run < 0:
            continue
        x = -900 + (run * 34 + i * 90) % 1900
        line(ctx, curl(x, y, size, 1.0), RIM, 13 * thin + 2)


@kind(arrive="cut", sound="none", moves=True)
def windmill(ctx: Ctx, el: Element) -> None:
    """A mill whose four sails stand still until the cue `wind`, then gather speed and turn to the end.

    Fields: `at_x`; `hub`, its height; `wind`.
    """
    x, hub = float(el.get("at_x")), float(el.get("hub"))
    age = max(0.0, (ctx.f - ctx.cue(el.get("wind"))) / 30)
    speed, ramp = 3.0, 2.2
    turn = speed * (age * age / (2 * ramp) if age < ramp else age - ramp / 2)
    paper(
        ctx, [(x - 92, 0), (x + 92, 0), (x + 52, -hub - 10), (x - 52, -hub - 10)], WALL
    )
    paper(ctx, [(x - 74, -hub - 8), (x, -hub - 95), (x + 74, -hub - 8)], RED)
    paper(
        ctx, [(x - 24, 0), (x - 24, -82), (x, -100), (x + 24, -82), (x + 24, 0)], ROPE
    )
    for i in range(4):
        a = np.degrees(turn) + 28 + 90 * i
        paper(
            ctx,
            turned(x, -hub, a, [(45, 0), (245, 0), (245, 66), (45, 66)]),
            (214, 178, 128),
        )
        for u in (90, 140, 190):
            line(ctx, turned(x, -hub, a, [(u, 6), (u, 60)]), ROPE, 5)
        line(ctx, turned(x, -hub, a, [(0, 0), (248, 0)]), ROPE, 13)
    paper(
        ctx,
        [
            (x + 26 * np.cos(t), -hub + 26 * np.sin(t))
            for t in np.linspace(0, 2 * np.pi, 24)
        ],
        INK,
    )


KINDS = {
    "windmill": windmill,
    "sack": sack,
    "puff": puff,
    "kite": kite,
    "coin": coin,
    "gusts": gusts,
}
