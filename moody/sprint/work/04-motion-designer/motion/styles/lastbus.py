# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Shadow play at a bus stop: a girl takes the last bus, and her shadow, dozing on the bench, is left behind.

One kind, `stop`, paints the whole film from the clock, in screen pixels of the 1080x1920 frame: sky, shelter wall,
the shadow on the wall, the bench, the people, and the bus, back to front. The voice's lines are placed at fixed
seconds by the card's `pause` file, so the pictures are keyed to seconds here. A person is a jointed profile built
into a mask from a pose (joints measured from the hip); the shadow is the same builder painted thin on the wall, so
"it fits" is true by construction and "it does not" is the shadow's outline against another body's.
"""

import cv2
import numpy as np
from motionkit.elements import Ctx, Element, kind

W, H = 1080, 1920
GROUND = 1420
HIP = 1215
SEAT = 560
CAST = np.array((-215.0, -62.0))
BLACK = (20, 14, 30)
GOLD = (255, 214, 110)
ZOOM = 1.17
CLEAR = 590
"""Where Nell stands, ahead of the second bus, so that it sweeps across them rather than appearing over them."""
BEHIND_BUS = 18.88
"""When the second bus, pulling out, hides both Nell and the bench: Nell sits down behind it."""


def ease(t: float, a: float, b: float) -> float:
    """0 before `a`, 1 after `b`, smooth between."""
    u = min(1.0, max(0.0, (t - a) / (b - a)))
    return u * u * (3 - 2 * u)


def lerp(a, b, u):
    """`a` blended toward `b` by `u`."""
    return np.asarray(a, np.float64) * (1 - u) + np.asarray(b, np.float64) * u


def mix(p: dict, q: dict, u: float) -> dict:
    """Two poses blended joint by joint."""
    return {k: lerp(p[k], q[k], u) for k in p}


def pose(
    chest,
    head,
    elbow,
    hand,
    knee,
    foot,
    elbow2=None,
    hand2=None,
    knee2=None,
    foot2=None,
) -> dict:
    """Joints from the hip; the far arm and leg follow the near ones a little behind unless given."""
    far = np.array((-22.0, -4.0))
    return {
        "chest": np.array(chest, float),
        "head": np.array(head, float),
        "elbow": np.array(elbow, float),
        "hand": np.array(hand, float),
        "knee": np.array(knee, float),
        "foot": np.array(foot, float),
        "elbow2": np.array(elbow2, float) if elbow2 else np.array(elbow, float) + far,
        "hand2": np.array(hand2, float) if hand2 else np.array(hand, float) + far,
        "knee2": np.array(knee2, float) if knee2 else np.array(knee, float) + far,
        "foot2": np.array(foot2, float) if foot2 else np.array(foot, float) + far,
    }


SIT = pose((8, -185), (22, -285), (36, -92), (128, -40), (158, 0), (176, 188))
STAND = pose(
    (4, -195), (12, -298), (-6, -98), (16, -8), (12, 104), (8, 200), foot2=(-34, 200)
)
DOZE = pose((44, -168), (102, -238), (72, -76), (128, -14), (158, 4), (162, 190))
HUG = pose((34, -176), (78, -264), (86, -94), (156, -108), (118, -102), (112, 26))
UP = pose(
    (-6, -196),
    (-2, -298),
    (70, -250),
    (100, -380),
    (20, 102),
    (48, 200),
    (-80, -252),
    (-108, -376),
    (-28, 102),
    (-58, 200),
)
REACH = pose(
    (26, -188),
    (46, -286),
    (110, -170),
    (210, -190),
    (34, 100),
    (52, 200),
    (64, -150),
    (156, -140),
    foot2=(-60, 196),
)
SAG = pose((58, -158), (130, -198), (76, -62), (96, 34), (158, 6), (166, 190))
FOLD = pose((-12, -196), (-8, -300), (60, -84), (138, -112), (164, 6), (186, 188))
LEAN = pose((-44, -188), (-78, -286), (36, -84), (124, -104), (164, 6), (186, 188))
WAVE = pose(
    (0, -188),
    (12, -290),
    (86, -196),
    (116, -318),
    (158, 0),
    (182, 182),
    (-20, -96),
    (70, -36),
)


def walking(base: dict, phase: float, amount: float) -> dict:
    """A standing pose with its feet and arms swinging."""
    p = {k: v.copy() for k, v in base.items()}
    s = np.sin(phase)
    for k, f, side in (("knee", "foot", 1), ("knee2", "foot2", -1)):
        p[f] += np.array((70 * s * side, -26 * max(0.0, np.cos(phase) * side))) * amount
        p[k] += np.array((40 * s * side, -8 * max(0.0, np.cos(phase) * side))) * amount
    for e, h, side in (("elbow", "hand", -1), ("elbow2", "hand2", 1)):
        p[h] += np.array((58 * s * side, 0)) * amount
        p[e] += np.array((28 * s * side, 0)) * amount
    return p


def keyed(t: float, keys: list) -> dict:
    """The pose at `t` from `(start, seconds, pose)` moves, in order."""
    now = keys[0][2]
    for start, dur, to in keys[1:]:
        u = ease(t, start, start + dur)
        if u > 0:
            now = mix(now, to, u)
    return now


def stroke(mask, pts, width) -> None:
    """A round-capped limb."""
    pts = np.round(pts).astype(np.int32)
    for a, b in zip(pts[:-1], pts[1:]):
        cv2.line(mask, a.tolist(), b.tolist(), 255, int(width), cv2.LINE_AA)
    for q in pts:
        cv2.circle(mask, q.tolist(), int(width / 2), 255, -1, cv2.LINE_AA)


def disc(mask, c, rx, ry, angle=0.0, start=0, end=360) -> None:
    """A filled ellipse."""
    cv2.ellipse(
        mask,
        (int(round(c[0])), int(round(c[1]))),
        (max(1, int(rx)), max(1, int(ry))),
        angle,
        start,
        end,
        255,
        -1,
        cv2.LINE_AA,
    )


def poly(mask, pts) -> None:
    """A filled polygon."""
    cv2.fillPoly(mask, [np.round(pts).astype(np.int32)], 255, cv2.LINE_AA)


def figure(
    who: str, p: dict, at, face: float = 1.0, scale=(1.0, 1.0), t: float = 0.0
) -> np.ndarray:
    """The mask of `nell` or `man` in pose `p` with the hip at `at`; `face` is 1 rightward, -1 leftward, between for a turn."""
    mask = np.zeros((H, W), np.uint8)
    sx, sy = scale
    at = np.asarray(at, float)
    flip = face if abs(face) > 0.08 else 0.08

    def pt(q):
        return at + np.asarray(q, float) * (flip * sx, sy)

    nell = who == "nell"
    leg, arm = (46, 34) if nell else (88, 66)
    for knee, foot in (("knee2", "foot2"), ("knee", "foot")):
        stroke(mask, [pt((0, -6)), pt(p[knee]), pt(p[foot])], leg * min(sx, 1.3))
        disc(mask, pt(p[foot] + (22, 6)), 44 * sx, (24 if nell else 30) * sy)
    chest, head = p["chest"], p["head"]
    up = chest / max(1.0, np.linalg.norm(chest))
    side = np.array((-up[1], up[0]))
    if nell:
        low, high = 86, 54
        poly(
            mask,
            [
                pt(-side * low + (0, 24)),
                pt(side * low + (6, 24)),
                pt(chest + side * high),
                pt(chest + up * 24),
                pt(chest - side * high),
            ],
        )
        disc(mask, pt(chest), high * sx, high * 0.8 * sy)
    else:
        disc(mask, pt(chest * 0.34 + (30, 0)), 138 * sx, 128 * sy)
        disc(mask, pt(chest * 0.86 + (-6, 0)), 106 * sx, 98 * sy)
        disc(mask, pt((0, -12)), 108 * sx, 66 * sy)
    stroke(mask, [pt(chest), pt(head + (0, 30))], (38 if nell else 62) * sx)
    for elbow, hand in (("elbow2", "hand2"), ("elbow", "hand")):
        shoulder = chest + (-4, 14)
        stroke(mask, [pt(shoulder), pt(p[elbow]), pt(p[hand])], arm * min(sx, 1.3))
        disc(mask, pt(p[hand]), arm * 0.66 * sx, arm * 0.66 * sy)
    r = 66
    disc(mask, pt(head), r * sx, r * 1.04 * sy)
    if nell:
        poly(mask, [pt(head + (56, -12)), pt(head + (90, 16)), pt(head + (54, 24))])
        disc(mask, pt(head + (-8, -18)), 80 * sx, 76 * sy, 0, 180, 360)
        stroke(mask, [pt(head + (-86, -16)), pt(head + (72, -24))], 26 * min(sx, 1.3))
        stroke(mask, [pt(head + (-20, -88)), pt(head + (-38, -108))], 18)
        disc(mask, pt(head + (-44, -122)), 38 * sx, 38 * sy)
        flap = np.sin(t * 5.0)
        neck = chest + (0, -20)
        stroke(mask, [pt(neck + (-44, 6)), pt(neck + (36, 0))], 40 * min(sx, 1.3))
        stroke(
            mask,
            [
                pt(neck + (-30, 4)),
                pt(neck + (-96, 34 + 8 * flap)),
                pt(neck + (-132, 92 + 18 * flap)),
            ],
            30 * min(sx, 1.3),
        )
        disc(mask, pt(head + (-50, 30)), 34 * sx, 42 * sy)
    else:
        disc(mask, pt(head + (62, 4)), 20 * sx, 18 * sy)
        stroke(
            mask, [pt(head + (30, 36)), pt(head + (72, 26)), pt(head + (94, 38))], 18
        )
        disc(mask, pt(head + (-4, -50)), 66 * sx, 70 * sy, 0, 180, 360)
        stroke(mask, [pt(head + (-100, -48)), pt(head + (96, -52))], 24)
    return mask


def layer(ctx: Ctx, mask: np.ndarray, color, alpha: float = 1.0) -> None:
    """A color laid over the frame through a mask, within its bounding box."""
    x, y, w, h = cv2.boundingRect(mask)
    if not w or not h:
        return
    weight = mask[y : y + h, x : x + w].astype(np.float32)[..., None] * (alpha / 255.0)
    part = ctx.canvas[y : y + h, x : x + w]
    part += (np.array(color, np.float32) - part) * weight


def shape(ctx: Ctx, pts, color, alpha: float = 1.0) -> None:
    """A filled polygon on the frame."""
    mask = np.zeros((H, W), np.uint8)
    poly(mask, pts)
    layer(ctx, mask, color, alpha)


def box(x0, y0, x1, y1) -> list:
    """A rectangle's corners."""
    return [(x0, y0), (x1, y0), (x1, y1), (x0, y1)]


def circle(ctx: Ctx, c, r, color, alpha: float = 1.0) -> None:
    """A filled circle on the frame."""
    mask = np.zeros((H, W), np.uint8)
    disc(mask, c, r, r)
    layer(ctx, mask, color, alpha)


def person(ctx: Ctx, mask: np.ndarray, rim) -> None:
    """A solid silhouette with a thin line of light on the side the lamp is on."""
    lit = cv2.subtract(mask, np.roll(np.roll(mask, -5, axis=1), 5, axis=0))
    layer(ctx, mask, BLACK)
    layer(ctx, lit, rim, 0.9)


def outline(
    ctx: Ctx, mask: np.ndarray, amount: float, dashed: bool, width: int = 8
) -> None:
    """A gold line around a mask: faded in and dashed for a shape not filled, drawn round for one that is."""
    if amount <= 0:
        return
    found, _ = cv2.findContours(
        (mask > 110).astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE
    )
    line = np.zeros((H, W), np.uint8)
    for c in found:
        if len(c) < 80:
            continue
        if dashed:
            crawl = int(ctx.t * 40) % 44
            for i in range(crawl, len(c), 44):
                cv2.polylines(line, [c[i : i + 26]], False, 255, width, cv2.LINE_AA)
        else:
            n = int(len(c) * min(1.0, amount))
            cv2.polylines(line, [c[:n]], n == len(c), 255, width, cv2.LINE_AA)
    layer(ctx, cv2.GaussianBlur(line, (0, 0), 9), GOLD, 0.7 * (amount if dashed else 1))
    layer(ctx, line, (255, 236, 170), amount if dashed else 1)


def dawn_at(t: float) -> float:
    """How far morning has come."""
    return ease(t, 14.1, 16.4)


def backdrop(ctx: Ctx, t: float) -> None:
    """Sky, moon or sun, the town's roofs, and the road."""
    d = dawn_at(t)
    y = np.linspace(0, 1, H, dtype=np.float32)[:, None]
    night = (
        np.array((12, 14, 44), np.float32) * (1 - y[..., None])
        + np.array((64, 54, 108), np.float32) * y[..., None]
    )
    morn = (
        np.array((110, 132, 196), np.float32) * (1 - y[..., None])
        + np.array((255, 178, 130), np.float32) * y[..., None]
    )
    ctx.canvas[...] = night * (1 - d) + morn * d
    rng = np.random.default_rng(3)
    for i in range(90):
        sx, sy, r = rng.uniform(0, W), rng.uniform(0, 700), rng.uniform(1.5, 3.6)
        twinkle = 0.6 + 0.4 * np.sin(t * 3 + i)
        cv2.circle(
            ctx.canvas,
            (int(sx), int(sy)),
            int(round(r)),
            [
                float(v)
                for v in lerp(
                    ctx.canvas[int(sy), int(sx)], (240, 240, 255), twinkle * (1 - d)
                )
            ],
            -1,
            cv2.LINE_AA,
        )
    wait = ease(t, 6.4, 9.4)
    mx = 190 + 3 * t + 560 * wait + 180 * ease(t, 9.4, 15)
    my = 330 - 75 * np.sin(np.pi * min(1.0, mx / 1150)) + 500 * ease(t, 14.0, 16.0)
    sky = [float(v) for v in ctx.canvas[int(min(H - 1, my)), int(min(W - 1, mx))]]
    circle(ctx, (mx, my), 52, (236, 238, 220), 1 - d)
    circle(ctx, (mx + 24, my - 14), 46, sky, 1 - d)
    if d > 0:
        circle(ctx, (1010, 900 - 330 * ease(t, 14.6, 24)), 90, (255, 232, 180), d)
    far = lerp((30, 26, 66), (150, 108, 140), d)
    for x0, top, w in (
        (-20, 960, 190),
        (170, 1060, 130),
        (890, 930, 120),
        (1000, 1020, 140),
    ):
        shape(
            ctx,
            [
                (x0, GROUND),
                (x0, top),
                (x0 + w / 2, top - 80),
                (x0 + w, top),
                (x0 + w, GROUND),
            ],
            far,
        )
    road = lerp((24, 20, 44), (92, 68, 96), d)
    shape(ctx, box(0, GROUND, W, H), road)
    shape(
        ctx, box(0, GROUND, W, GROUND + 10), lerp((132, 100, 120), (255, 208, 170), d)
    )
    for x in range(-60, W, 300):
        shape(
            ctx, box(x, 1650, x + 150, 1668), lerp((110, 96, 120), (230, 190, 170), d)
        )


def shelter(ctx: Ctx, t: float) -> np.ndarray:
    """The stop's lit wall, roof, sign, and lamp; returns the wall's mask."""
    d = dawn_at(t)
    wall = np.zeros((H, W), np.uint8)
    poly(wall, box(70, 650, 880, 1390))
    yy, xx = np.ogrid[0:H, 0:W]
    far = np.sqrt((xx - 560.0) ** 2 + (yy - 760.0) ** 2)
    near = np.clip(
        np.exp(-((far / 640.0) ** 2)) * (1 + 0.03 * np.sin(t * 17) * np.sin(t * 5)),
        0,
        1,
    ).astype(np.float32)[..., None]
    night = (
        np.array((100, 74, 112), np.float32) * (1 - near)
        + np.array((255, 200, 122), np.float32) * near
    )
    morn = (
        np.array((206, 160, 170), np.float32) * (1 - near)
        + np.array((255, 222, 184), np.float32) * near
    )
    lit = night * (1 - d) + morn * d
    x, y, w, h = cv2.boundingRect(wall)
    ctx.canvas[y : y + h, x : x + w] = lit[y : y + h, x : x + w]
    frame = (38, 26, 52)
    for x0 in (56, 872):
        shape(ctx, box(x0, 640, x0 + 22, GROUND), frame)
    shape(ctx, box(56, 1386, 894, 1402), frame)
    shape(ctx, [(30, 660), (60, 596), (890, 596), (920, 660)], frame)
    shape(ctx, box(964, 560, 984, GROUND), frame)
    shape(ctx, box(880, 560, 984, 576), frame)
    shape(ctx, [(856, 576), (912, 576), (930, 622), (838, 622)], frame)
    circle(ctx, (884, 632), 20, (255, 236, 180), 1 - 0.75 * d)
    circle(ctx, (974, 790), 66, frame)
    circle(ctx, (974, 790), 52, (222, 176, 112))
    shape(ctx, box(942, 762, 1006, 808), frame)
    shape(ctx, box(950, 770, 998, 788), (222, 176, 112))
    for wx in (956, 992):
        circle(ctx, (wx, 812), 9, frame)
    return wall


def bench(ctx: Ctx, dip: float) -> None:
    """The bench, sinking `dip` pixels under a heavy sitter."""
    wood = (58, 34, 52)
    top = HIP + 30 + dip
    for x in (200, 760):
        shape(ctx, box(x, top, x + 26, GROUND + 6), wood)
    shape(ctx, box(150, top, 850, top + 34), wood)
    shape(ctx, box(150, top, 850, top + 6), (232, 156, 110))


def bus_x(t: float) -> float:
    """The front of the bus, or far off the frame when there is none."""
    if t < 6:
        return float(
            lerp(770, 735, 1 - (1 - min(1.0, t / 0.4)) ** 2)
            - 2400 * max(0.0, (t - 1.7) / 1.6) ** 2
        )
    if 14.9 < t:
        return float(
            lerp(1280, 735, 1 - (1 - min(1.0, (t - 14.9) / 1.8)) ** 2)
            - 2400 * max(0.0, (t - 18.05) / 1.5) ** 2
        )
    return 4000.0


def door_open(t: float) -> float:
    """How far the bus door stands open."""
    if t < 6:
        return ease(t, -0.15, 0.3) * (1 - ease(t, 1.25, 1.65))
    return ease(t, 16.7, 17.1) * (1 - ease(t, 17.7, 18.05))


def bus(ctx: Ctx, t: float, x: float) -> None:
    """The bus's body, windows, and wheels, its doorway lit inside."""
    if x > W or x + 1500 < 0:
        return
    jolt = 3 * np.sin(t * 34)
    body = np.zeros((H, W), np.uint8)
    pts = [
        (x, 1400),
        (x, 860),
        (x + 30, 776),
        (x + 110, 740),
        (x + 1500, 740),
        (x + 1500, 1400),
    ]
    poly(body, [(a, b + jolt) for a, b in pts])
    layer(ctx, body, (46, 70, 98))
    shape(ctx, box(x, 1240 + jolt, x + 1500, 1270 + jolt), (222, 120, 92))
    shape(ctx, box(x + 34, 826 + jolt, x + 256, 1390 + jolt), (255, 216, 150))
    for wx in range(300, 1300, 270):
        shape(ctx, box(x + wx, 830 + jolt, x + wx + 220, 1080 + jolt), (255, 210, 140))
    circle(ctx, (x + 18, 1180 + jolt), 22, (255, 246, 200))
    beam = np.zeros((H, W), np.uint8)
    poly(beam, [(x + 10, 1170), (x - 330, 1300), (x - 330, 1420), (x + 10, 1200)])
    layer(
        ctx,
        cv2.GaussianBlur(beam, (0, 0), 16),
        (255, 236, 180),
        0.22 * (1 - dawn_at(t)),
    )
    for wx in (420, 1180):
        c = (x + wx, 1396)
        circle(ctx, c, 112, (16, 10, 24))
        circle(ctx, c, 50, (132, 124, 148))
        for k in range(3):
            a = -x / 100 + k * np.pi / 3
            v = np.array((np.cos(a), np.sin(a))) * 46
            cv2.line(
                ctx.canvas,
                np.round(c - v).astype(int).tolist(),
                np.round(c + v).astype(int).tolist(),
                (40, 30, 54),
                9,
                cv2.LINE_AA,
            )


def doors(ctx: Ctx, t: float, x: float) -> None:
    """The two door leaves, drawn over whoever is inside."""
    if x > W or x + 1500 < 0:
        return
    jolt = 3 * np.sin(t * 34)
    leaf = 111 * (1 - door_open(t)) + 8
    for x0, x1 in ((x + 34, x + 34 + leaf), (x + 256 - leaf, x + 256)):
        shape(ctx, box(x0, 826 + jolt, x1, 1390 + jolt), (34, 52, 76))
        if x1 - x0 > 30:
            shape(ctx, box(x0 + 14, 860 + jolt, x1 - 14, 1090 + jolt), (150, 138, 130))


def rider(ctx: Ctx, t: float, x: float) -> None:
    """Nell's head and waving hand in the first window of the departing bus."""
    if not 1.6 <= t < 6:
        return
    at = (x + 400, 1290)
    wave = pose(
        (0, -190),
        (8, -290),
        (70, -230),
        (100 + 26 * np.sin(t * 9), -330),
        (10, 100),
        (10, 200),
        (-10, -100),
        (0, -40),
    )
    mask = figure("nell", wave, at, t=t)
    window = np.zeros((H, W), np.uint8)
    poly(window, box(x + 300, 830, x + 520, 1080))
    layer(ctx, cv2.bitwise_and(mask, window), BLACK)


def nell_now(t: float):
    """Nell's pose, hip, and facing, or `None` while she is out of sight."""
    if t < 1.65:
        go = ease(t, 0.15, 1.15)
        hip = (float(lerp(SEAT, 890, go)), HIP - 8 * abs(np.sin(t * 9)) * (0 < go < 1))
        p = keyed(t, [(0, 0, STAND)])
        return (
            walking(p, t * 9.0, np.sin(np.pi * go) ** 0.5 if 0 < go < 1 else 0.0),
            hip,
            1.0,
        )
    if t < 16.6:
        return None
    if t < BEHIND_BUS:
        go = ease(t, 17.12, 18.02)
        step = 0 < go < 1
        p = walking(
            keyed(t, [(0, 0, STAND)]),
            t * 9.0,
            np.sin(np.pi * go) ** 0.5 if step else 0.0,
        )
        return (
            p,
            (float(lerp(890, CLEAR, go)), HIP - 8 * abs(np.sin(t * 9)) * step),
            -1.0,
        )
    p = keyed(t, [(0, 0, SIT), (22.0, 0.4, WAVE)])
    if t > 20.7:
        swing = 30 * np.sin((t - 20.7) * 6)
        p = {
            k: v
            + ((swing, 0) if k == "foot" else (-swing, 0) if k == "foot2" else (0, 0))
            for k, v in p.items()
        }
    if t > 22.4:
        p["hand"] = p["hand"] + (30 * np.sin((t - 22.4) * 8), 0)
    return p, (float(SEAT), float(HIP)), 1.0


def man_now(t: float):
    """The big man's pose and hip, or `None` while he is away."""
    if not 8.0 < t < 14.9:
        return None
    come, leave = ease(t, 8.0, 9.75), ease(t, 13.25, 14.85)
    x = float(lerp(-330, SEAT, come) + 850 * leave)
    moving = (0 < come < 1) or (0 < leave < 1)
    p = keyed(
        t, [(0, 0, STAND), (9.75, 0.4, FOLD), (12.35, 0.35, LEAN), (12.95, 0.4, STAND)]
    )
    return walking(p, t * 8.0, 0.8 if moving else 0.0), (
        x,
        HIP - 9 * abs(np.sin(t * 8)) * moving,
    )


def shadow_now(t: float):
    """The shadow's pose, hip, width, and height."""
    home = np.array((SEAT, HIP)) + CAST
    p = keyed(
        t,
        [
            (0, 0, SIT),
            (0.7, 1.0, DOZE),
            (4.15, 0.22, UP),
            (5.9, 0.6, SIT),
            (6.7, 0.7, HUG),
            (9.7, 0.3, SIT),
            (10.35, 0.35, FOLD),
            (12.3, 0.4, SAG),
            (14.2, 0.8, DOZE),
            (16.0, 0.3, SIT),
            (16.6, 0.3, UP),
            (17.6, 0.5, SIT),
            (22.0, 0.4, WAVE),
        ],
    )
    hip = home.copy()
    hip[1] -= 62 * np.sin(np.pi * ease(t, 4.15, 4.65)) if 4.15 < t < 4.65 else 0
    if 4.5 <= t < 6.6:
        out = ease(t, 4.6, 5.4) * (1 - ease(t, 5.8, 6.6))
        hip[0] -= 95 * out
        p = walking(p, t * 16, out * 0.7)
    for start, stop_ in ((4.4, 5.9), (16.75, 17.6)):
        arms = ease(t, start, start + 0.2) * (1 - ease(t, stop_ - 0.2, stop_))
        p["hand"] = p["hand"] + (55 * np.sin(t * 14) * arms, 0)
        p["hand2"] = p["hand2"] - (55 * np.sin(t * 14) * arms, 0)
    if 7.4 < t < 9.6:
        p["foot"] = p["foot"] + (16 * np.sin(t * 4), 0)
        p["head"] = p["head"] + (8 * np.sin(t * 2.2), 0)
    if 9.9 < t < 10.5:
        hip[1] -= 110 * np.sin(np.pi * (t - 9.9) / 0.6)
    fat = ease(t, 10.95, 11.45) * (1 - ease(t, 12.05, 12.35))
    wobble = 0.09 * np.sin(t * 24) * fat
    sx, sy = 1 + 0.55 * fat + wobble, 1 + 0.08 * fat - wobble
    if 19.25 < t < 19.7:
        hip[1] -= 70 * np.sin(np.pi * (t - 19.25) / 0.45)
    if t > 20.7:
        swing = 30 * np.sin((t - 20.7) * 6)
        p["foot"] = p["foot"] + (swing, 0)
        p["foot2"] = p["foot2"] - (swing, 0)
    if t > 22.4:
        p["hand"] = p["hand"] + (30 * np.sin((t - 22.4) * 8), 0)
    breathe = 3 * np.sin(t * 2.4)
    for k in ("chest", "head"):
        p[k] = p[k] + (0, breathe)
    turned = ease(t, 4.15, 4.4) * (1 - ease(t, 6.05, 6.3))
    return p, hip, (sx, sy), 1.0 - 2.0 * turned


def sleep_marks(ctx: Ctx, t: float, start: float, stop: float, at) -> None:
    """Letters of sleep drifting up from a dozing head."""
    for i in range(3):
        u = ((t - start) * 0.7 - i / 3) % 1.0
        a = (
            ease(t, start, start + 0.4)
            * (1 - ease(t, stop - 0.3, stop))
            * np.sin(np.pi * u)
        )
        if a <= 0 or (t - start) * 0.7 < i / 3:
            continue
        x, y, s = at[0] + 40 + 60 * u, at[1] - 90 - 150 * u, 16 + 18 * u
        mask = np.zeros((H, W), np.uint8)
        pts = (
            np.array([(x - s, y - s), (x + s, y - s), (x - s, y + s), (x + s, y + s)])
            .round()
            .astype(np.int32)
        )
        cv2.polylines(mask, [pts], False, 255, 10, cv2.LINE_AA)
        layer(ctx, mask, (62, 34, 92), a)


def snow(ctx: Ctx, t: float) -> None:
    """Snow through the night, thinning away at dawn."""
    a = ease(t, 6.2, 7.6) * (1 - dawn_at(t))
    if a <= 0:
        return
    rng = np.random.default_rng(11)
    mask = np.zeros((H, W), np.uint8)
    for _ in range(170):
        x, y, r, v = (
            rng.uniform(0, W),
            rng.uniform(0, H),
            rng.uniform(2.5, 6.5),
            rng.uniform(70, 170),
        )
        px = (x + 26 * np.sin(t * 1.3 + y)) % W
        py = (y + v * t) % H
        cv2.circle(mask, (int(px), int(py)), int(r), 255, -1, cv2.LINE_AA)
    layer(ctx, mask, (236, 238, 255), 0.75 * a)


def sparkle(ctx: Ctx, t: float) -> None:
    """Glints around the pair when the shadow is home again."""
    rng = np.random.default_rng(5)
    for _ in range(16):
        born = 20.0 + rng.uniform(0, 1.6)
        x, y = rng.uniform(170, 720), rng.uniform(690, 1180)
        u = (t - born) / 0.9
        if not 0 < u < 1:
            continue
        r = 24 * np.sin(np.pi * u)
        shape(
            ctx,
            [
                (x, y - r),
                (x + r * 0.22, y - r * 0.22),
                (x + r, y),
                (x + r * 0.22, y + r * 0.22),
                (x, y + r),
                (x - r * 0.22, y + r * 0.22),
                (x - r, y),
                (x - r * 0.22, y - r * 0.22),
            ],
            (255, 244, 196),
        )


@kind(arrive="cut", sound="none", moves=True)
def stop(ctx: Ctx, el: Element) -> None:
    """The whole film's picture at this instant. No fields."""
    t = ctx.t
    backdrop(ctx, t)
    wall = shelter(ctx, t)

    sp, hip, size, look = shadow_now(t)
    shade = figure("nell", sp, hip, look, scale=size, t=t * 0.4)
    tone = lerp((54, 28, 82), (92, 50, 104), dawn_at(t))
    soft = cv2.GaussianBlur(shade, (0, 0), 2.2)
    layer(ctx, cv2.GaussianBlur(shade, (0, 0), 14), tone, 0.3)
    layer(ctx, cv2.bitwise_and(soft, wall), tone, 0.86)
    layer(ctx, cv2.bitwise_and(soft, cv2.bitwise_not(wall)), tone, 0.62)

    head = hip + sp["head"]
    if 1.5 < t < 4.15:
        sleep_marks(ctx, t, 1.5, 4.15, head)
    if 14.6 < t < 16.0:
        sleep_marks(ctx, t, 14.6, 16.0, head)

    man = man_now(t)
    if man and 11.15 < t < 12.95:
        ghost = figure("man", man[0], np.array(man[1]) + CAST, t=t)
        outline(
            ctx, ghost, ease(t, 11.15, 11.45) * (1 - ease(t, 12.6, 12.95)), dashed=True
        )

    x = bus_x(t)
    dip = 14 * ease(t, 9.85, 10.05) * (1 - ease(t, 12.95, 13.2))
    bench(ctx, dip)
    rim = lerp((255, 190, 116), (255, 226, 190), dawn_at(t))
    nell = nell_now(t)
    body = figure("nell", nell[0], nell[1], nell[2], t=t) if nell else None
    leaving = t >= 18.05
    if not leaving:
        bus(ctx, t, x)
        rider(ctx, t, x)
        doors(ctx, t, x)
    if body is not None:
        if 1.15 < t < 6 or 16.6 < t < 17.15:
            leaf = 111 * (1 - door_open(t)) + 8
            gap = np.zeros((H, W), np.uint8)
            if 2 * leaf < 222:
                poly(gap, box(x + 34 + leaf, 0, x + 256 - leaf, H))
            body = cv2.bitwise_and(body, gap)
        person(ctx, body, rim)
    if leaving:
        bus(ctx, t, x)
        doors(ctx, t, x)
    if man:
        person(ctx, figure("man", man[0], (man[1][0], man[1][1] + dip), t=t), rim)

    if t > 19.7:
        fade = 1 - ease(t, 21.6, 22.1)
        if fade > 0:
            drawn = ease(t, 19.7, 20.35)
            for mask in (shade, body):
                under = ctx.canvas.copy()
                outline(ctx, mask, drawn, dashed=False)
                ctx.canvas[...] = under + (ctx.canvas - under) * fade
        sparkle(ctx, t)
    snow(ctx, t)
    closer = np.float32([[ZOOM, 0, (1 - ZOOM) * 600], [0, ZOOM, (1 - ZOOM) * 1200]])
    ctx.canvas[...] = cv2.warpAffine(ctx.canvas, closer, (W, H), flags=cv2.INTER_LINEAR)


KINDS = {"stop": stop}
