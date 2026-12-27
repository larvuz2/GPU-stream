# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Shadow play on a bedroom wall: a child counts sheep, and the fourth will not jump.

One kind, `fold`, paints the whole film from the clock, in screen pixels of the 1080x1920 frame: the lamp-lit wall,
the count, the fence and the gate as shadows on it, the sheep, and the child in bed in front. The voice's lines are
placed at fixed seconds by the card's `pause` file, so the pictures are keyed to seconds here (the picture's clock
runs `SKIP` ahead of the film's after the wait). A sheep is one builder
for every pose (standing, trotting, leaping, sitting, looking out at the child), so the flock is one kind of animal
and each change of pose is continuous.
"""

import cv2
import numpy as np
from motionkit.elements import Ctx, Element, kind
from PIL import Image, ImageDraw, ImageFont

W, H = 1080, 1920
GROUND = 1100
LANE = 1300
FENCE = 610
SHADE = (46, 22, 40)
RIM = (255, 196, 120)
FONT = "/usr/share/fonts/truetype/imfellenglish/IMFeENrm28P.ttf"
SLOTS = (
    (235, 1100),
    (80, 1100),
    (165, 985),
    (300, 975),
    (75, 870),
    (215, 850),
    (35, 745),
)
"""Where the sheep that come after the fourth pile up, bottom first."""
ARRIVE = (4.15, 4.85, 5.55, 6.55, 7.45, 8.35, 9.2)
"""When each of them sets out from the left edge."""
SKIP = 0.8
"""Seconds of waiting the picture runs through between 8.6 and 10.2, so the gate opens sooner."""


def ease(t: float, a: float, b: float) -> float:
    """0 before `a`, 1 after `b`, smooth between."""
    u = min(1.0, max(0.0, (t - a) / (b - a)))
    return u * u * (3 - 2 * u)


def lerp(a, b, u):
    """`a` blended toward `b` by `u`."""
    return np.asarray(a, np.float64) * (1 - u) + np.asarray(b, np.float64) * u


def disc(mask, c, rx, ry, angle=0.0) -> None:
    """A filled ellipse."""
    cv2.ellipse(
        mask,
        (int(round(c[0])), int(round(c[1]))),
        (max(1, int(rx)), max(1, int(ry))),
        angle,
        0,
        360,
        255,
        -1,
        cv2.LINE_AA,
    )


def stroke(mask, pts, width) -> None:
    """A round-capped limb."""
    pts = np.round(pts).astype(np.int32)
    for a, b in zip(pts[:-1], pts[1:]):
        cv2.line(mask, a.tolist(), b.tolist(), 255, int(width), cv2.LINE_AA)
    for q in pts:
        cv2.circle(mask, q.tolist(), int(width / 2), 255, -1, cv2.LINE_AA)


def poly(mask, pts) -> None:
    """A filled polygon."""
    cv2.fillPoly(mask, [np.round(pts).astype(np.int32)], 255, cv2.LINE_AA)


def throw(t: float) -> np.ndarray:
    """How the shadows are thrown on the wall: from the shape as built to the frame.

    They are larger than built, as from a near lamp: largest at the open, on the fence, drawn back as the pile needs
    room, and grown again at the close about the feet of the one sheep left.
    """
    near = 1.0 - ease(t, 2.6, 6.0)
    size = 1.25 + 0.2 * near
    at = np.array((lerp(300, 520, near), 1080.0))
    grown = 1.0 + 0.44 * ease(t, 17.4, 19.4)
    shift = grown * (1 - size) * at + (1 - grown) * np.array((510.0, 1355.0))
    return np.float32([[grown * size, 0, shift[0]], [0, grown * size, shift[1]]])


def layer(ctx: Ctx, mask: np.ndarray, color, alpha: float = 1.0) -> None:
    """A color laid over the frame through a mask, within its bounding box."""
    x, y, w, h = cv2.boundingRect(mask)
    if not w or not h:
        return
    weight = mask[y : y + h, x : x + w].astype(np.float32)[..., None] * (alpha / 255.0)
    part = ctx.canvas[y : y + h, x : x + w]
    part += (np.array(color, np.float32) - part) * weight


def cast(ctx: Ctx, mask: np.ndarray, color=SHADE, rim: float = 0.55) -> None:
    """A shadow on the wall: a soft halo, the dark shape, and a thin lit edge that parts one body from the next."""
    mask = cv2.warpAffine(mask, ctx.near, (W, H), flags=cv2.INTER_LINEAR)
    x, y, w, h = cv2.boundingRect(mask)
    if not w or not h:
        return
    x0, y0, x1, y1 = (
        max(0, x - 40),
        max(0, y - 40),
        min(W, x + w + 40),
        min(H, y + h + 40),
    )
    part = np.zeros_like(mask)
    part[y0:y1, x0:x1] = cv2.GaussianBlur(mask[y0:y1, x0:x1], (0, 0), 12)
    layer(ctx, part, color, 0.3)
    layer(ctx, mask, color, 0.97)
    edge = cv2.subtract(mask, np.roll(np.roll(mask, 4, axis=1), 5, axis=0))
    layer(ctx, edge, RIM, rim)


def sheep(
    ctx: Ctx,
    at,
    face: float = 1.0,
    tilt: float = 0.0,
    step: float = 0.0,
    walk: float = 0.0,
    leap: float = 0.0,
    sit: float = 0.0,
    look: float = 0.0,
    wide: float = 0.0,
    tuck: float = 0.0,
    color=SHADE,
) -> None:
    """One sheep with its feet at `at`.

    `face` is 1 rightward and -1 leftward, `tilt` pitches the body in degrees (nose up is positive), `step` and `walk`
    swing the legs, `leap` tucks them out fore and aft, `sit` puts the rump on the ground, `look` turns the head out
    toward the child, `wide` opens the eyes further, `tuck` folds the legs under a sheep lying on others, and `color`
    is its shade.
    """
    mask = np.zeros((H, W), np.uint8)
    at = np.asarray(at, float)
    bob = abs(np.sin(step)) * 8 * walk
    mid = np.array((0.0, -112.0 + 34 * sit - bob))
    a = np.radians(tilt + 30 * sit)
    rot = np.array(((np.cos(a), np.sin(a)), (-np.sin(a), np.cos(a))))

    def pt(q, turned=True):
        q = np.asarray(q, float)
        if turned:
            q = rot @ q + mid
        return at + q * (face, 1.0)

    for i, (hipx, far) in enumerate(((-58, 1), (50, 1), (-38, 0), (70, 0))):
        hind = i in (0, 2)
        hip = pt((hipx, 26))
        swing = np.sin(step + (np.pi if i in (1, 2) else 0)) * walk
        foot = np.array(
            (hipx + 30 * swing, -max(0.0, np.cos(step + i * np.pi)) * 14 * walk)
        )
        knee = None
        if leap > 0:
            out = np.array(((-78, 10) if hind else (78, -6))) + (
                hipx + far * 10,
                mid[1] + 50,
            )
            foot = lerp(foot, out, leap)
        foot_at = at + foot * (face, 1.0)
        if sit > 0 and hind:
            knee = lerp(
                (hip + foot_at) / 2, at + np.array((hipx + 64, -26)) * (face, 1.0), sit
            )
            foot_at = lerp(foot_at, at + np.array((hipx + 26, -6)) * (face, 1.0), sit)
        if tuck > 0:
            foot_at = lerp(foot_at, hip + (8 * face, 22), tuck)
        stroke(mask, [hip, foot_at] if knee is None else [hip, knee, foot_at], 19)
    disc(mask, pt((0, 0)), 92, 62, -face * (tilt + 30 * sit))
    for k in range(13):
        b = k / 13 * 2 * np.pi
        disc(mask, pt((86 * np.cos(b), 54 * np.sin(b))), 30, 30)
    disc(mask, pt((-112, -18)), 22, 20)
    side = pt((126, -52))
    front = pt((88, -44))
    head = lerp(side, front, look)
    stroke(mask, [pt((66, -20)), head], 46)
    disc(mask, head, lerp(48, 52, look), lerp(34, 56, look), face * 22 * (1 - look))
    nose = head + np.array((34 * face, 14)) * (1 - look)
    disc(mask, nose, lerp(24, 4, look), lerp(19, 4, look))
    for s in (-1, 1):
        ear = head + (
            lerp(-30 * face + 6 * s, s * 50, look),
            lerp(-18 + 8 * s, -16, look),
        )
        disc(mask, ear, 26, 11, s * 18 * look - face * 24 * (1 - look))
    disc(mask, head + (-6 * face, -38), 30, 22)
    cast(ctx, mask, color, 0.9)
    seen = head + np.array((10 * face, -8))
    eyes = [lerp(seen, head + (side_, -2), look) for side_ in (-17, 17)]
    for e in eyes:
        e = ctx.near @ (e[0], e[1], 1.0)
        q = (int(e[0]), int(e[1]))
        cv2.circle(
            ctx.canvas, q, int(11 + 4 * wide), (255.0, 240.0, 205.0), -1, cv2.LINE_AA
        )
        cv2.circle(
            ctx.canvas,
            (int(e[0] + 4 * face * (1 - look)), int(e[1] + 2 * look)),
            5,
            (30.0, 14.0, 28.0),
            -1,
            cv2.LINE_AA,
        )


def wall(ctx: Ctx, t: float) -> None:
    """The bedroom wall in lamp light, dimming a little as the child falls asleep, with the floor the shadows stand on."""
    yy, xx = np.ogrid[0:H, 0:W]
    far = np.sqrt((xx - 640.0) ** 2 + ((yy - 920.0) * 0.82) ** 2)
    near = np.exp(-((far / 760.0) ** 2)) * (1 + 0.02 * np.sin(t * 13) * np.sin(t * 3.1))
    near = near.astype(np.float32)[..., None]
    night = ease(t, 15.2, 17.5)
    low = lerp((88, 48, 78), (44, 34, 82), night).astype(np.float32)
    high = lerp((255, 203, 125), (214, 164, 140), night).astype(np.float32)
    ctx.canvas[...] = low + (high - low) * np.clip(near, 0, 1)
    ground = np.zeros((H, W), np.uint8)
    y = float(ctx.near[1] @ (0.0, GROUND + 4, 1.0))
    poly(ground, [(0, y), (W, y), (W, y + 10), (0, y + 10)])
    layer(ctx, ground, SHADE, 0.55)


def fence(ctx: Ctx) -> None:
    """The hurdle the sheep are counted over."""
    mask = np.zeros((H, W), np.uint8)
    for dx in (-57, -19, 19, 57):
        x = FENCE + dx
        poly(
            mask,
            [
                (x - 12, GROUND + 8),
                (x - 12, GROUND - 132),
                (x, GROUND - 156),
                (x + 12, GROUND - 132),
                (x + 12, GROUND + 8),
            ],
        )
    for y in (104, 40):
        stroke(mask, [(FENCE - 70, GROUND - y), (FENCE + 70, GROUND - y)], 16)
    cast(ctx, mask, rim=0.35)


def gate_open(t: float) -> float:
    """How far the gate has swung, with a little bounce at the end."""
    u = ease(t, 11.55, 12.35)
    return u + 0.06 * np.sin((t - 12.35) * 14) * np.exp(-(t - 12.35) * 5) * (t > 12.35)


def gate(ctx: Ctx, t: float) -> None:
    """A garden gate in the near lane, there from the first frame: two posts, a run of rail, and a leaf that swings."""
    mask = np.zeros((H, W), np.uint8)
    top = LANE - 165
    for x in (600, 850):
        stroke(mask, [(x, LANE + 8), (x, top - 20)], 28)
        disc(mask, (x, top - 34), 20, 20)
    for y in (top + 40, LANE - 45):
        stroke(mask, [(850, y), (1090, y)], 15)
    for x in (930, 1010):
        stroke(mask, [(x, LANE + 8), (x, top + 20)], 18)
    cast(ctx, mask, rim=0.35)
    o = gate_open(t) - ease(t, 17.0, 17.7)
    leaf = np.zeros((H, W), np.uint8)
    reach, rise = 232 * (1 - 0.82 * o), -74 * o

    def p(u, y):
        return (850 - reach * u, y + rise * u)

    for y in (top + 14, top + 82, LANE - 28):
        stroke(leaf, [p(0, y), p(1, y)], 17)
    for u in (0.33, 0.66, 1.0):
        stroke(leaf, [p(u, top - 4), p(u, LANE - 12)], 15)
    stroke(leaf, [p(0, LANE - 28), p(1, top + 14)], 13)
    cast(ctx, leaf, rim=0.6)


def leaper(ctx: Ctx, t: float, apex: float) -> None:
    """One of the first three: trots in, clears the hurdle at `apex`, and trots off to the right."""
    off = t - apex
    if not -1.35 < off < 2.2:
        return
    air = 0.45
    if off < -air:
        x, up, tilt, leap = FENCE - 200 + (off + air) * 520, 0.0, 0.0, 0.0
    elif off > air:
        x, up, tilt, leap = FENCE + 200 + (off - air) * 440, 0.0, 0.0, 0.0
    else:
        u = off / air
        x, up = FENCE + 200 * u, 250 * (1 - u * u)
        tilt, leap = -26 * u * (1 - abs(u) ** 4), max(0.0, 1 - u**4)
    sheep(ctx, (x, GROUND - up), tilt=tilt, step=t * 17, walk=1 - leap, leap=leap)


def fourth(ctx: Ctx, t: float) -> None:
    """The one that stops, looks, sits down, and later walks round to the gate."""
    if t < 1.95:
        return
    come = min(1.0, (t - 1.95) / 0.95)
    x = float(lerp(-160, 425, 1 - (1 - come) ** 1.7))
    y, walk, face, tilt = float(GROUND), 1.0 if come < 1 else 0.0, 1.0, 0.0
    tilt = 9 * np.sin(np.pi * ease(t, 2.7, 3.05))
    sit = ease(t, 3.55, 3.95) - ease(t, 10.35, 10.7)
    look = ease(t, 3.2, 3.45) - ease(t, 10.0, 10.25)
    wide = ease(t, 4.6, 4.9) * (1 - ease(t, 5.4, 5.7))
    go = ease(t, 10.75, 11.45)
    if go > 0:
        x, y = float(lerp(425, 468, go)), float(lerp(GROUND, LANE, go))
        walk = 1.0 if go < 1 else 0.0
    x += 34 * np.sin(np.pi * ease(t, 11.45, 11.85))
    if t > 12.0:
        look = ease(t, 12.4, 12.7) - ease(t, 16.7, 16.95)
    push = ease(t, 16.95, 17.7)
    x += 40 * np.sin(np.pi * push)
    if t > 17.8:
        look = ease(t, 17.9, 18.2)
        sit = ease(t, 18.9, 19.5)
    sheep(
        ctx,
        (x, y),
        face=face,
        tilt=tilt,
        step=t * 15,
        walk=walk,
        sit=sit,
        look=look,
        wide=wide,
    )


def flock(ctx: Ctx, t: float, leaving: bool) -> None:
    """The sheep that pile up behind the fourth, then hop down and stroll through the open gate.

    With `leaving` only those on their way out are drawn, in front of the fourth; without it only the pile behind it.
    """
    sway = np.sin(t * 6.5) * 9 * ease(t, 8.3, 9.6) * (1 - ease(t, 11.9, 12.3))
    order = []
    for i, ((sx, sy), start) in enumerate(zip(SLOTS, ARRIVE)):
        if t < start:
            continue
        leave = 12.25 + (6 - i) * 0.5
        come = min(1.0, (t - start) / 0.75)
        x = float(lerp(-170, sx, come))
        climb = GROUND - sy
        y = (
            GROUND
            - climb * ease(come, 0.35, 1.0)
            - 150 * np.sin(np.pi * ease(come, 0.4, 1.0)) * (climb > 0)
        )
        x += sway * climb / 120
        tilt = 18 * np.sin(np.pi * come) * (climb > 0) + (i % 3 - 1) * 5 * (come >= 1)
        walk, leap, depth = 1.0 if come < 1 else 0.0, 0.0, i
        if t > leave:
            down = ease(t, leave, leave + 0.55)
            x = float(lerp(sx, 520, down) + max(0.0, t - leave - 0.55) * 520)
            y = float(lerp(sy, LANE, down) - 90 * np.sin(np.pi * down))
            tilt, walk, depth = 0.0, 1.0, 20 - i
            leap = float(np.sin(np.pi * down)) * 0.6
        if x > W + 180 or (t > leave) != leaving:
            continue
        tuck = ease(come, 0.7, 1.0) * (climb > 0) * (1 - ease(t, leave, leave + 0.3))
        order.append((depth, x, y, tilt, walk, leap, tuck, i))
    for _, x, y, tilt, walk, leap, tuck, i in sorted(order):
        color = SHADE if i % 2 else (82, 42, 62)
        sheep(
            ctx,
            (x, y),
            tilt=tilt,
            step=t * 15 + i * 2,
            walk=walk,
            leap=leap,
            tuck=tuck,
            color=color,
        )


def child(ctx: Ctx, t: float) -> None:
    """The bed and the child in it, who sits up as the pile grows and lies back once the sheep move."""
    up = 0.55 * ease(t, 3.7, 4.4) + 0.45 * ease(t, 6.35, 6.85) - ease(t, 14.2, 15.7)
    startle = 26 * np.sin(np.pi * ease(t, 6.55, 6.95))
    hip = np.array((370.0, 1575.0))
    ang = np.radians(lerp(194, 268, up))
    along = np.array((np.cos(ang), np.sin(ang)))
    chest = hip + along * 150 + (0, -startle)
    head = hip + along * 255 + (0, -startle - 24 * (1 - up))
    bed = np.zeros((H, W), np.uint8)
    stroke(bed, [(36, 1360), (36, 1920)], 56)
    disc(bed, (36, 1340), 46, 46)
    poly(bed, [(36, 1590), (900, 1590), (900, 1920), (36, 1920)])
    disc(bed, (150, 1545), 130, 62)
    body = np.zeros((H, W), np.uint8)
    stroke(body, [hip, chest], 116)
    stroke(body, [chest, head], 56)
    disc(body, head, 84, 82)
    for dx, dy, r in ((-52, -52, 34), (-14, -80, 30), (30, -74, 26), (-76, -12, 28)):
        disc(body, head + (dx, dy), r, r)
    disc(body, head + (80, 6), 17, 14)
    hand = lerp(
        (chest[0] + 110, 1560), head + (20, 30), ease(t, 8.6, 9.0) - ease(t, 11.6, 12.0)
    )
    elbow = (chest + hand) / 2 + (30, 50)
    stroke(body, [chest, elbow, hand], 44)
    disc(body, hand, 30, 30)
    quilt = np.zeros((H, W), np.uint8)
    breath = 5 * np.sin(t * 2.3)
    poly(
        quilt,
        [
            (270, 1575),
            (380, 1500 + breath),
            (560, 1470 + breath),
            (690, 1525),
            (800, 1500),
            (915, 1570),
            (930, 1920),
            (270, 1920),
        ],
    )
    for mask, color in (
        (bed, (30, 16, 40)),
        (body, (20, 10, 28)),
        (quilt, (58, 30, 66)),
    ):
        layer(ctx, mask, color)
        edge = cv2.subtract(mask, np.roll(mask, 6, axis=0))
        layer(ctx, edge, RIM, 0.85)
    shut = ease(t, 15.2, 15.9)
    eye = head + (44, -12)
    big = ease(t, 6.55, 6.85) * (1 - ease(t, 11.9, 12.4))
    half = 0.55 + 0.45 * ease(t, 3.6, 3.9) - 0.5 * ease(t, 13.6, 14.8)
    if shut < 0.95:
        r = 13 + 9 * big
        open_ = max(2, int(r * half * (1 - shut)))
        cv2.ellipse(
            ctx.canvas,
            (int(eye[0]), int(eye[1])),
            (int(r), open_),
            0,
            0,
            360,
            (255.0, 240.0, 205.0),
            -1,
            cv2.LINE_AA,
        )
        look = np.array((4, -5))
        cv2.circle(
            ctx.canvas,
            (int(eye[0] + look[0]), int(eye[1] + look[1] * half)),
            max(2, min(6, open_)),
            (30.0, 14.0, 28.0),
            -1,
            cv2.LINE_AA,
        )
    else:
        cv2.ellipse(
            ctx.canvas,
            (int(eye[0]), int(eye[1])),
            (16, 9),
            0,
            10,
            170,
            (255.0, 220.0, 170.0),
            5,
            cv2.LINE_AA,
        )
    for i in range(3):
        u = ((t - 15.9) * 0.55 - i / 3) % 1.0
        if (t - 15.9) * 0.55 < i / 3:
            continue
        x, y, s = head[0] + 90 + 80 * u, head[1] - 80 - 190 * u, 16 + 22 * u
        z = np.zeros((H, W), np.uint8)
        pts = (
            np.array([(x - s, y - s), (x + s, y - s), (x - s, y + s), (x + s, y + s)])
            .round()
            .astype(np.int32)
        )
        cv2.polylines(z, [pts], False, 255, 11, cv2.LINE_AA)
        layer(ctx, z, (255, 236, 190), float(np.sin(np.pi * u)))


def lamp(ctx: Ctx) -> None:
    """The bedside lamp that throws the shadows."""
    base = np.zeros((H, W), np.uint8)
    poly(base, [(940, 1640), (1080, 1640), (1080, 1920), (940, 1920)])
    disc(base, (1005, 1630), 60, 18)
    stroke(base, [(1005, 1630), (1005, 1520)], 20)
    layer(ctx, base, (30, 16, 40))
    shade = np.zeros((H, W), np.uint8)
    poly(shade, [(945, 1420), (1065, 1420), (1095, 1540), (915, 1540)])
    glow = cv2.GaussianBlur(shade, (0, 0), 40)
    layer(ctx, glow, (255, 214, 140), 0.55)
    layer(ctx, shade, (255, 226, 160))


COUNTS = (
    (0.0, "one"),
    (1.03, "two"),
    (1.95, "three"),
    (13.0, "four"),
    (13.4, "five"),
    (13.8, "six"),
    (14.2, "seven"),
    (14.55, "eight"),
    (14.85, "nine"),
    (15.1, "12"),
    (15.3, "17"),
    (15.45, "26"),
    (15.6, "41"),
    (15.73, "68"),
    (15.85, "104"),
    (15.97, "167"),
)


def count(ctx: Ctx, t: float) -> None:
    """The number on the wall: it lands with each jump, hangs at three, then races away."""
    fade = 1 - ease(t, 16.3, 16.9)
    if fade <= 0:
        return
    start, word = [c for c in COUNTS if c[0] <= t][-1]
    size = 210.0
    size *= 1 + 0.16 * np.exp(-(t - start) * 9) if start > 0 else 1
    dx = 0.0
    for said, loud in ((4.5, 0.6), (6.6, 1.0)):
        if said <= t < 13.0:
            k = np.exp(-(t - said) * 2.6)
            size *= 1 + 0.22 * loud * k
            dx += 16 * loud * k * np.sin((t - said) * 38)
    if word == "three":
        word = "three!" if 6.6 <= t < 8.4 else "three..." if 4.5 <= t < 6.6 else word
    img = Image.new("L", (W, 420), 0)
    ImageDraw.Draw(img).text(
        (500 + dx, 210),
        word,
        font=ImageFont.truetype(FONT, int(size)),
        fill=255,
        anchor="mm",
    )
    text = np.array(img)
    if word.isdigit() and t > 15.4:
        text = cv2.blur(text, (1, int(1 + 50 * ease(t, 15.4, 16.2))))
    mask = np.zeros((H, W), np.uint8)
    mask[185:605] = text
    layer(ctx, cv2.GaussianBlur(mask, (0, 0), 14), (255, 224, 160), 0.6 * fade)
    layer(ctx, mask, SHADE, fade)


@kind(arrive="cut", sound="none", moves=True)
def fold(ctx: Ctx, el: Element) -> None:
    """The whole film's picture at this instant. No fields."""
    t = ctx.t + SKIP * ease(ctx.t, 8.6, 10.2)
    ctx.near = throw(t)
    wall(ctx, t)
    if t < 17.9:
        count(ctx, t)
    fence(ctx)
    for apex in (0.0, 1.07, 1.97):
        leaper(ctx, t, apex)
    flock(ctx, t, False)
    gate(ctx, t)
    fourth(ctx, t)
    flock(ctx, t, True)
    lamp(ctx)
    child(ctx, t)
    push = 1.0 + 0.05 * ease(t, 0, 10.0) - 0.05 * ease(t, 12.0, 14.0)
    m = np.float32([[push, 0, (1 - push) * 420], [0, push, (1 - push) * 1100]])
    ctx.canvas[...] = cv2.warpAffine(
        ctx.canvas, m, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE
    )


KINDS = {"fold": fold}
