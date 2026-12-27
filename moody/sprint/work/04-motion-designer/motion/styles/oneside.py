# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V106's one kind, `ring`: a painter on a paper ring with a half twist, computed, then cut along its middle.

The surface is `P(u, v) = (R + v cos(u/2)) (cos u, sin u, 0) + v sin(u/2) z`. A place on the paper *and a face of it*
is one number `s` in `[0, 4 pi)`: `s` and `s + 2 pi` are the two faces of the same spot, so the paint is simply every
`s` below the painter's `sp`, and each quad shows red or cream by which of its two faces the camera sees. Nothing
about the colors is drawn by hand. Quads are painted far to near (`cv2`), with the painter sorted among them.

The camera follows the painter by rotating the whole ring so that the tangent under their feet points right and the
face they stand on points up, which keeps them upright while the ring turns about them.

The cut along the middle leaves `s` in `[0, 4 pi)` as the length of one band; `opened` carries it from the doubly
wound place to one wide loop with two full twists.
"""

import math
from functools import lru_cache

import cv2
import numpy as np
from motionkit.elements import Ctx, Element, kind

W, H = 1080, 1920
R, HALF, GAP = 1.0, 0.30, 0.025
TAU = 2 * math.pi

CREAM = np.array((246, 232, 204), float)
RED = np.array((216, 58, 44), float)
EDGE = (255, 247, 226)
INK = (40, 30, 40)
MUSTARD = (232, 170, 48)
DENIM = (46, 76, 140)
SKIN = (238, 178, 136)
BLUSH = (222, 120, 100)
SKY = (96, 190, 230)
WOOD = (170, 112, 66)

# Seconds, cut to the voice.
SET_OUT, ROUND_ONE, ON_AGAIN, ROUND_TWO, CUT, OPEN, CTA = 2.9, 6.3, 8.6, 10.2, 12.1, 14.3, 16.5


def ease(x: float) -> float:
    """Smooth 0 to 1, held at both ends."""
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def span(t: float, a: float, b: float) -> float:
    """0 before `a`, 1 after `b`, eased between."""
    return ease((t - a) / (b - a))


def keys(t: float, *pairs) -> float:
    """Eased interpolation through `(time, value)` pairs, held at both ends."""
    if t <= pairs[0][0]:
        return pairs[0][1]
    for (a, va), (b, vb) in zip(pairs, pairs[1:]):
        if t <= b:
            return va + (vb - va) * ease((t - a) / (b - a))
    return pairs[-1][1]


def unit(a: np.ndarray) -> np.ndarray:
    """Vectors scaled to length 1."""
    return a / np.maximum(np.linalg.norm(a, axis=-1, keepdims=True), 1e-9)


# ---- the paper --------------------------------------------------------------------------------------------------


def moebius(u: np.ndarray, v: np.ndarray) -> np.ndarray:
    """Points of the ring."""
    r = R + v * np.cos(u / 2)
    return np.stack([r * np.cos(u), r * np.sin(u), v * np.sin(u / 2)], -1)


def frame(s: float) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """The place, tangent, and face normal under a painter at `s`."""
    u = np.array(s)
    at = moebius(u, np.array(0.0))
    along = np.array((-math.sin(s), math.cos(s), 0.0))
    across = unit(moebius(u, np.array(0.1)) - at)
    return at, along, unit(np.cross(across, along))


def opened(s: np.ndarray, v: np.ndarray, lam: float) -> np.ndarray:
    """The cut band: `lam` 0 lies where it was cut, 1 is one wide loop with two full twists."""
    p = s / 2
    mid = (GAP + HALF) / 2
    z = np.array((0.0, 0.0, 1.0))
    r0 = np.stack([np.cos(s), np.sin(s), 0 * s], -1)
    r1 = np.stack([np.cos(p), np.sin(p), 0 * s], -1)
    w0 = np.cos(p)[..., None] * r0 + np.sin(p)[..., None] * z
    w1 = np.cos(s)[..., None] * r1 + np.sin(s)[..., None] * z
    core = R * (1 - lam) * r0 + 1.45 * R * lam * r1 + (0.5 * math.sin(math.pi * lam) * np.sin(p))[..., None] * z
    core = core + (1 - lam) * mid * w0
    return core + (v - mid)[..., None] * unit((1 - lam) * w0 + lam * w1 + 1e-4 * z)


class View:
    """A rotation, a pivot, a scale in pixels per unit, and where the pivot lands on screen."""

    def __init__(self, rot, pivot, scale, at):
        self.rot, self.pivot, self.scale, self.at = rot, np.asarray(pivot, float), scale, np.asarray(at, float)

    def cam(self, p: np.ndarray) -> np.ndarray:
        """World points as camera points: x right, y up, z toward the eye."""
        return (p - self.pivot) @ self.rot.T

    def pix(self, c: np.ndarray) -> np.ndarray:
        """Camera points as screen pixels, in mild perspective."""
        k = 9.0 / (9.0 - c[..., 2])
        return np.stack([self.at[0] + c[..., 0] * k * self.scale, self.at[1] - c[..., 1] * k * self.scale], -1)

    def blend(self, other: "View", a: float) -> "View":
        """Partway from this view to `other`."""
        u, _, vt = np.linalg.svd(self.rot * (1 - a) + other.rot * a)
        return View(u @ vt, self.pivot * (1 - a) + other.pivot * a, self.scale * (1 - a) + other.scale * a,
                    self.at * (1 - a) + other.at * a)


def follow(s: float, scale: float, at=(540, 1010), lean: float = 52) -> View:
    """The view that keeps the painter at `s` upright at `at`."""
    place_, along, up = frame(s)
    tilt = math.radians(lean)
    f = np.stack([along, up, np.cross(along, up)], 1)
    g = np.stack([(1, 0, 0), (0, math.cos(tilt), math.sin(tilt)), (0, -math.sin(tilt), math.cos(tilt))], 1)
    return View(g @ f.T, place_, scale, at)


def hero(turn: float = 0.0, scale: float = 360, at=(540, 900), tilt: float = -52) -> View:
    """The whole ring, tipped toward the eye."""
    a, b = math.radians(tilt), turn
    rx = np.array(((1, 0, 0), (0, math.cos(a), -math.sin(a)), (0, math.sin(a), math.cos(a))))
    rz = np.array(((math.cos(b), -math.sin(b), 0), (math.sin(b), math.cos(b), 0), (0, 0, 1)))
    return View(rx @ rz, (0, 0, 0), scale, at)


def quads(view: View, grid: np.ndarray, s_of: np.ndarray, sp: float, keep: np.ndarray, double: bool) -> list:
    """Each kept quad of a grid of points as `(depth, draw)`; `s_of` is each quad's `s` on the face that its normal names.

    `double` says that the other face of a quad is at `s + 2 pi` (the whole ring); the cut band is painted all over.
    """
    c = view.cam(grid)
    p = view.pix(c)
    a, b, d, e = c[:-1, :-1], c[1:, :-1], c[1:, 1:], c[:-1, 1:]
    normal = unit(np.cross(e - a, b - a) + np.cross(b - d, e - d))
    centre = (a + b + d + e) / 4
    eye = unit(np.array((0, 0, 9.0)) - centre)
    facing = (normal * eye).sum(-1)
    light = unit(np.array((-0.45, 0.65, 0.62)))
    lit = np.abs(facing) * 0 + (normal * np.sign(facing)[..., None] * light).sum(-1)
    out = []
    for i, j in zip(*np.nonzero(keep)):
        s = s_of[i, j] if facing[i, j] >= 0 or not double else (s_of[i, j] + TAU) % (2 * TAU)
        if not double or s < sp:
            color = RED * (0.72 + 0.34 * max(0.0, lit[i, j]))
            color = color + 90 * max(0.0, lit[i, j]) ** 14
        else:
            color = CREAM * (0.66 + 0.36 * max(0.0, lit[i, j]))
            if (s + TAU) % (2 * TAU) < sp:
                soak = 0.15 if (s + TAU) % (2 * TAU) < 0.7 else 0.0
                color = color * (1 - soak) + RED * soak
        poly = np.array((p[i, j], p[i + 1, j], p[i + 1, j + 1], p[i, j + 1]))
        edges = []
        if j == 0 or not keep[i, j - 1]:
            edges.append((p[i, j], p[i + 1, j]))
        if j == keep.shape[1] - 1 or not keep[i, j + 1]:
            edges.append((p[i, j + 1], p[i + 1, j + 1]))
        out.append((centre[i, j, 2], ("quad", poly, np.clip(color, 0, 255), edges, view.scale)))
    return out


def paint(img: np.ndarray, items: list) -> None:
    """Draw quads and sprites far to near."""
    for _, item in sorted(items, key=lambda x: x[0]):
        if item[0] == "quad":
            _, poly, color, edges, scale = item
            q = np.round(poly * 16).astype(np.int32)
            col = color.tolist()
            cv2.fillConvexPoly(img, q, col, cv2.LINE_AA, 4)
            cv2.polylines(img, [q], True, col, 1, cv2.LINE_AA, 4)
            for e in edges:
                a, b = (np.round(x * 16).astype(np.int32) for x in e)
                cv2.line(img, a, b, EDGE, max(2, int(scale * 0.012)), cv2.LINE_AA, 4)
        else:
            item[1](img)


def ring_items(view: View, sp: float, cut: float = 0.0) -> list:
    """The whole ring, with its middle cut as far round as `cut` of one turn."""
    nu, nv = 220, 10
    u = np.linspace(0, TAU, nu + 1)
    v = np.concatenate([np.linspace(-HALF, -GAP, nv // 2 + 1), np.linspace(GAP, HALF, nv // 2 + 1)])
    grid = moebius(u[:, None], v[None, :])
    um = (u[:-1] + u[1:]) / 2
    keep = np.ones((nu, len(v) - 1), bool)
    keep[um < cut * TAU, nv // 2] = False
    return quads(view, grid, np.repeat(um[:, None], len(v) - 1, 1), sp, keep, True)


def band_items(view: View, lam: float) -> list:
    """The band that the cut leaves, opening out."""
    s = np.linspace(0, 2 * TAU, 441)
    v = np.linspace(GAP, HALF, 4)
    grid = opened(s[:, None] + 0 * v[None, :], v[None, :] + 0 * s[:, None], lam)
    sm = np.repeat(((s[:-1] + s[1:]) / 2)[:, None], 3, 1)
    return quads(view, grid, sm, 0.0, np.ones((440, 3), bool), False)


# ---- cut-outs ---------------------------------------------------------------------------------------------------


def poly(img, pts, color, shadow: bool = True) -> None:
    """One piece of paper with a soft edge and a thin shadow under it."""
    q = np.round(np.asarray(pts, float) * 16).astype(np.int32)
    if shadow:
        cv2.polylines(img, [q + (48, 80)], True, (30, 24, 34), 3, cv2.LINE_AA, 4)
    cv2.fillPoly(img, [q], tuple(map(float, color)), cv2.LINE_AA, 4)


def oval(x, y, rx, ry, turn=0.0, n=36) -> np.ndarray:
    """An ellipse's points."""
    a = np.linspace(0, TAU, n)
    c, s = math.cos(turn), math.sin(turn)
    px, py = rx * np.cos(a), ry * np.sin(a)
    return np.stack([x + px * c - py * s, y + px * s + py * c], 1)


def limb(img, pts, width, color) -> None:
    """A round-ended limb through some joints."""
    q = np.round(np.asarray(pts, float) * 16).astype(np.int32)
    cv2.polylines(img, [q], False, tuple(map(float, color)), max(1, int(width)), cv2.LINE_AA, 4)


def painter(img, foot, h: float, t: float, walk: float = 0.0, look=(0.6, 0.6), puzzled: float = 0.0, stroke: float = 0.0,
            brush: bool = True) -> None:
    """The painter, `h` pixels tall, standing on `foot`, facing right; `walk` 0 to 1 swings the legs."""
    x, y = foot
    k = h / 300
    bob = -abs(math.sin(t * 7)) * 6 * walk * k + math.sin(t * 2.3) * 2 * k
    swing = math.sin(t * 7) * walk

    def at(px, py):
        return (x + px * k, y + py * k + (bob if py < -20 else 0))

    cv2.ellipse(img, (int(x), int(y + 4 * k)), (int(70 * k), int(14 * k)), 0, 0, 360, (70, 40, 44), -1, cv2.LINE_AA)
    for side, shade in ((-1, 0.75), (1, 1.0)):
        fx = side * 22 + side * swing * 38
        lift = max(0.0, side * math.cos(t * 7)) * 18 * walk
        limb(img, [at(side * 14, -104), at(fx * 0.8 + 6, -58), at(fx, -18 - lift)], 30 * k, np.array(DENIM) * shade)
        poly(img, [at(fx - 16, -26 - lift), at(fx + 14, -28 - lift), at(fx + 36, -8 - lift), at(fx + 32, 0 - lift),
                   at(fx - 18, 0 - lift)], np.array((92, 56, 40)) * shade, False)
    # Far arm.
    far = at(-58 - swing * 16, -112) if puzzled < 0.5 else at(-44, -238 + math.sin(t * 9) * 5)
    limb(img, [at(-28, -168), at(-62, -150 - 30 * puzzled), far], 19 * k, (206, 196, 176))
    poly(img, oval(*far, 13 * k, 13 * k), np.array(SKIN) * 0.85, False)
    # Body.
    poly(img, [at(-34, -186), at(10, -190), at(38, -168), at(40, -100), at(-34, -96), at(-42, -150)], (236, 228, 208))
    poly(img, [at(-30, -150), at(30, -154), at(40, -100), at(-36, -96)], DENIM, False)
    for a, b in (((-22, -150), (-28, -184)), ((18, -154), (10, -188))):
        limb(img, [at(*a), at(*b)], 10 * k, DENIM)
        poly(img, oval(*at(*a), 6 * k, 6 * k), MUSTARD, False)
    poly(img, oval(*at(12, -122), 7 * k, 5 * k, 0.4), RED, False)
    limb(img, [at(-6, -188), at(-2, -200)], 20 * k, np.array(SKIN) * 0.82)
    # Head.
    lx, ly = look
    hx, hy = 4 + 5 * lx, -240 + 4 * ly
    tip = 0.1 * ly - 0.18 * puzzled
    poly(img, oval(*at(hx, hy), 50 * k, 52 * k, tip), SKIN)
    poly(img, oval(*at(hx - 40, hy + 6), 12 * k, 16 * k), BLUSH, False)
    for dx, dy, r in ((-46, -14, 17), (-44, 16, 14), (-32, -30, 16)):
        poly(img, oval(*at(hx + dx, hy + dy), r * k, r * k), (96, 56, 40), False)
    blink = (t + 1.0) % 2.7 < 0.11
    for i, ex in enumerate((4, 32)):
        ey = hy - 6 + (i * 2)
        if blink:
            limb(img, [at(hx + ex - 8, ey), at(hx + ex + 8, ey)], 4 * k, INK)
        else:
            poly(img, oval(*at(hx + ex, ey), 9 * k, 11 * k), (255, 252, 244), False)
            poly(img, oval(*at(hx + ex + 4 * lx, ey + 4 * ly), 5 * k, 6 * k), INK, False)
            poly(img, oval(*at(hx + ex + 4 * lx - 2, ey + 4 * ly - 2), 1.8 * k, 1.8 * k), (255, 255, 255), False)
        up = 10 * puzzled * (1 if i else 0.2)
        limb(img, [at(hx + ex - 10, ey - 19 - up), at(hx + ex + 9, ey - 20 - up * 1.4)], 6 * k, (96, 56, 40))
    poly(img, oval(*at(hx + 36, hy + 12), 17 * k, 14 * k, 0.3), (232, 150, 112), False)
    for side in (-1, 1):
        poly(img, oval(*at(hx + 22 + side * 15, hy + 27), 17 * k, 8 * k, side * 0.35), (110, 62, 40), False)
    if puzzled > 0.5:
        poly(img, oval(*at(hx + 20, hy + 40), 6 * k, 7 * k), (130, 50, 50), False)
    # Cap.
    cap = [at(hx - 54, hy - 24), at(hx - 44, hy - 58), at(hx - 6, hy - 74), at(hx + 34, hy - 62), at(hx + 48, hy - 34)]
    poly(img, cap, MUSTARD)
    poly(img, [at(hx + 20, hy - 42), at(hx + 78, hy - 34), at(hx + 72, hy - 24), at(hx + 30, hy - 26)], (204, 140, 30), False)
    poly(img, oval(*at(hx - 10, hy - 72), 9 * k, 7 * k), (204, 140, 30), False)
    # Near arm and brush.
    if brush:
        dip = stroke * (0.5 + 0.5 * math.sin(t * 9))
        hand = at(64 + 14 * dip, -142 + 34 * stroke + 8 * dip)
        head = at(104 + 42 * stroke + 34 * dip, -196 + 172 * stroke + 10 * dip)
        limb(img, [(hand[0] - (head[0] - hand[0]) * 0.55, hand[1] - (head[1] - hand[1]) * 0.55), head], 9 * k, WOOD)
        d = unit(np.subtract(head, hand))
        n = np.array((-d[1], d[0]))
        head = np.asarray(head)
        poly(img, [head - n * 12 * k, head + n * 12 * k, head + d * 16 * k + n * 16 * k, head + d * 16 * k - n * 16 * k],
             (190, 196, 204))
        poly(img, [head + d * 16 * k + n * 17 * k, head + d * 16 * k - n * 17 * k, head + d * 50 * k - n * 13 * k,
                   head + d * 58 * k + n * 3 * k, head + d * 46 * k + n * 17 * k], RED)
        if stroke < 0.3:
            drop = (t * 0.9) % 1
            tipxy = head + d * 52 * k
            poly(img, oval(tipxy[0], tipxy[1] + 14 * k + 90 * k * drop * drop, 6 * k, 9 * k), RED, False)
    else:
        hand = at(66, -120)
    limb(img, [at(24, -170), at(56, -132), hand], 21 * k, (236, 228, 208))
    poly(img, oval(*hand, 15 * k, 14 * k), SKIN)
    poly(img, oval(hand[0] + 6 * k, hand[1] - 9 * k, 6 * k, 10 * k, 0.6), SKIN, False)


def scissors(img, at, angle: float, snip: float, k: float = 1.0) -> None:
    """A pair of scissors whose pivot is at `at`, pointing along `angle`; `snip` opens the blades."""
    for side in (-1, 1):
        a = angle + side * (0.08 + 0.30 * snip)
        d, n = np.array((math.cos(a), math.sin(a))), np.array((-math.sin(a), math.cos(a)))
        p = np.asarray(at, float)
        poly(img, [p - n * 14 * k, p + d * 150 * k - n * 2 * k * side, p + n * 14 * k], (206, 214, 224))
        back = p - d * 120 * k - n * 40 * k * side
        limb(img, [p, back + d * 40 * k], 20 * k, SKY)
        cv2.ellipse(img, (int(back[0]), int(back[1])), (int(48 * k), int(36 * k)), math.degrees(a), 0, 360, SKY,
                    int(20 * k), cv2.LINE_AA)
    poly(img, oval(*at, 10 * k, 10 * k), (80, 84, 96), False)


# ---- the room ---------------------------------------------------------------------------------------------------


@lru_cache(maxsize=1)
def room() -> np.ndarray:
    """A teal wall with a window's light across it, a shelf, and a wooden table."""
    ys, xs = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.clip(np.hypot(xs - 180, (ys - 420) * 0.8) / 1350, 0, 1)[..., None]
    img = np.array((70, 138, 138), np.float32) * (1 - d) + np.array((20, 46, 66), np.float32) * d
    # Window panes of light on the wall.
    for ox, oy in ((70, 300), (300, 260), (110, 640), (340, 600)):
        m = np.zeros((H, W), np.float32)
        cv2.fillConvexPoly(m, np.int32([(ox, oy), (ox + 190, oy - 34), (ox + 250, oy + 260), (ox + 60, oy + 294)]), 1.0)
        img += cv2.GaussianBlur(m, (0, 0), 14)[..., None] * np.array((34, 30, 14), np.float32)
    table = 1480
    img[table:] = np.array((146, 92, 56), np.float32) * (1.06 - 0.5 * ((ys[table:] - table) / 600))[..., None]
    img[table - 6 : table + 8] = (214, 158, 100)
    rng = np.random.default_rng(106)
    for _ in range(70):
        y = int(rng.uniform(table + 24, H))
        x = int(rng.uniform(-100, W))
        cv2.ellipse(img, (x, y), (int(rng.uniform(60, 260)), 3), 0, 0, 360, (112, 68, 44), -1, cv2.LINE_AA)
    # A shelf with jars, a tape roll, and a pencil cup.
    cv2.rectangle(img, (700, 470), (1080, 494), (120, 78, 52), -1)
    for x, w, h, col in ((740, 70, 120, (206, 120, 70)), (836, 90, 80, (222, 200, 150)), (952, 64, 150, (86, 120, 160))):
        cv2.rectangle(img, (x, 470 - h), (x + w, 470), col, -1, cv2.LINE_AA)
        cv2.rectangle(img, (x - 4, 470 - h - 14), (x + w + 4, 470 - h), (70, 52, 46), -1, cv2.LINE_AA)
        cv2.rectangle(img, (x + 10, 470 - h + 12), (x + 20, 462), tuple(min(255, c + 50) for c in col), -1)
    cv2.ellipse(img, (130, 1650), (92, 42), 0, 0, 360, (60, 150, 196), 36, cv2.LINE_AA)
    for dx, col in ((0, (232, 170, 48)), (26, (216, 58, 44)), (52, (246, 232, 204))):
        cv2.line(img, (900 + dx, 1640), (880 + int(dx * 2.2), 1490), col, 18, cv2.LINE_AA)
    cv2.rectangle(img, (870, 1600), (1000, 1760), (58, 92, 120), -1, cv2.LINE_AA)
    img *= 1 + cv2.GaussianBlur(rng.standard_normal((H, W)).astype(np.float32), (0, 0), 0.8)[..., None] * 0.04
    return np.clip(img, 0, 255).astype(np.uint8)


def table_shadow(img, x, y, rx) -> None:
    """A soft contact shadow on the table."""
    m = np.zeros((H // 4, W // 4), np.float32)
    cv2.ellipse(m, (int(x / 4), int(y / 4)), (int(rx / 4), int(rx / 16)), 0, 0, 360, 0.45, -1)
    m = cv2.resize(cv2.GaussianBlur(m, (0, 0), 6), (W, H))
    img[:] = (img * (1 - m[..., None])).astype(np.uint8)


def inset(img, t: float) -> None:
    """How the ring is made, small and in full view: a strip, a half twist, and tape."""
    a = keys(t, (0, 0), (0.35, 0), (1.25, 1), (9, 1))
    bend = keys(t, (0, 0), (1.35, 0), (2.35, 1), (9, 1))
    nu = 100
    u = np.linspace(0, TAU, nu + 1)
    v = np.linspace(-HALF, HALF, 6) * 1.35
    uu, vv = u[:, None] + 0 * v[None], v[None] + 0 * u[:, None]
    th = a * uu / 2
    if bend > 1e-3:
        k = bend / R
        turn = k * R * (uu - math.pi) + math.pi * bend
        along = np.stack([np.sin(k * R * (uu - math.pi)) / k, (1 - np.cos(k * R * (uu - math.pi))) / k], -1)
        along = along + np.array((-2 * (1 - bend) * 0, -R * bend))
        radial = np.stack([np.sin(turn - math.pi * bend), -np.cos(turn - math.pi * bend)], -1)
    else:
        along = np.stack([R * (uu - math.pi), 0 * uu], -1)
        radial = np.stack([0 * uu, -np.ones_like(uu)], -1)
    grid = np.concatenate([along + (vv * np.cos(th))[..., None] * radial, (vv * np.sin(th))[..., None]], -1)
    card = [(202, 522), (880, 508), (890, 852), (192, 862)]
    poly(img, card, (34, 52, 66))
    view = hero(math.pi / 2 * bend, 92 + 58 * bend, (540, 690), tilt=-44)
    view.pivot = np.array((0, 0, 0.0))
    um = np.repeat(((u[:-1] + u[1:]) / 2)[:, None], 5, 1)
    paint(img, quads(view, grid, um, 0.0, np.ones((nu, 5), bool), True))
    if bend > 0.97:
        end = view.pix(view.cam((grid[0, 0] + grid[0, -1]) / 2))
        poly(img, oval(end[0], end[1], 34, 15, -0.5), SKY, False)


# ---- the film ---------------------------------------------------------------------------------------------------


def painted(t: float) -> float:
    """How far round, in `s`, the painter has come."""
    return keys(t, (0, 0.34), (SET_OUT, 0.56), (ROUND_ONE, TAU), (ON_AGAIN, TAU + 0.16), (ROUND_TWO + 0.2, 2 * TAU))


def draw(t: float) -> np.ndarray:
    """The whole picture at `t` seconds."""
    img = room().copy()
    sp = painted(t)
    if t < CUT:
        table_shadow(img, 540, 1560, 380)
        near = follow(sp, keys(t, (0, 1000), (SET_OUT - 0.2, 940), (SET_OUT + 1.4, 430), (ROUND_ONE - 0.5, 430),
                                (ROUND_ONE + 0.5, 800), (ON_AGAIN, 860), (ON_AGAIN + 0.9, 430)),
                      (keys(t, (0, 470), (SET_OUT, 470), (SET_OUT + 1.4, 540), (ROUND_ONE, 540), (ROUND_ONE + 0.5, 470),
                            (ON_AGAIN, 470), (ON_AGAIN + 0.9, 540)), keys(t, (0, 1330), (SET_OUT, 1330), (SET_OUT + 1.4, 1090))),
                      keys(t, (3.8, 52), (4.6, 74), (5.2, 74), (6.0, 52)))
        view = near.blend(hero(-0.4 + 0.2 * (t - ROUND_TWO), 390, (540, 960)), span(t, ROUND_TWO + 0.1, ROUND_TWO + 1.0))
        items = ring_items(view, sp + 0.04)
        stood, _, up = frame(sp)
        foot = view.cam(stood)
        height = view.scale * (0.46 + 0.14 * (1 - span(view.scale, 430, 800)))
        walking = 1.0 if SET_OUT < t < ROUND_ONE - 0.15 or ON_AGAIN + 0.2 < t < ROUND_TWO else 0.0
        stroke = 1.0 if walking or (1.5 < t < SET_OUT) else 0.0
        look = (0.9, -0.1) if walking else (1.0, 0.5)
        puzzled = 0.0
        if t < 1.5:
            look = (1.0, -0.2)
        if ROUND_ONE - 0.1 < t < ON_AGAIN:
            look = keys(t, (ROUND_ONE, 0.6), (ROUND_ONE + 1.2, 0.9), (ROUND_ONE + 1.6, -0.9)), 0.3
        if t > ROUND_TWO + 0.2:
            look, puzzled = (-0.7 if t < 11.2 else 0.8, -0.5), 1.0
        items.append((foot[2] + 0.32 if t > ROUND_TWO + 0.6 else 99.0, ("sprite", lambda im: painter(im, view.pix(foot), height, t, walking, look, puzzled, stroke))))
        # The pin that marks the first stroke goes through the paper, so it shows on both faces.
        base = view.cam(moebius(np.array(0.44), np.array(0.19)))
        if t > SET_OUT:
            def pin(im):
                b = view.pix(base)
                k = view.scale / 430
                limb(im, [b, b + (0, -70 * k)], 7 * k, (60, 50, 60))
                poly(im, [b + (0, -74 * k), b + (58 * k, -58 * k), b + (0, -42 * k)], SKY)
                poly(im, oval(b[0], b[1], 11 * k, 7 * k), (60, 50, 60), False)

            items.append((base[2] + 0.12, ("sprite", pin)))
        paint(img, items)
        if t < SET_OUT + 0.2:
            under = img.copy()
            inset(img, t)
            gone = span(t, SET_OUT - 0.1, SET_OUT + 0.2)
            img = cv2.addWeighted(under, gone, img, 1 - gone, 0)
    elif t < OPEN:
        table_shadow(img, 540, 1560, 420)
        u = t - CUT
        round_ = span(t, CUT + 0.15, OPEN - 0.55)
        view = hero(-0.4 + 0.2 * (CUT - ROUND_TWO) - round_ * 1.2, 390 + 30 * span(t, CUT, OPEN), (540, 930))
        items = ring_items(view, 2 * TAU, round_)
        at = view.pix(view.cam(moebius(np.array(round_ * TAU), np.array(0.0))))
        ahead = view.pix(view.cam(moebius(np.array(round_ * TAU + 0.12), np.array(0.0))))
        angle = math.atan2(*(ahead - at)[::-1])
        paint(img, items)
        if t < OPEN - 0.35:
            scissors(img, at, angle, 0.5 + 0.5 * math.sin(u * 17), 0.9)
        painter(img, (250, 1560), 330, t, 0, (0.8, -0.9), 1.0 if t > 13.4 else 0.0, 0, True)
    else:
        lam = span(t, OPEN + 0.1, OPEN + 1.5)
        table_shadow(img, 540, 1570, 470)
        turn = -0.4 + 0.2 * (CUT - ROUND_TWO) - 1.2 + 0.16 * (t - OPEN)
        view = hero(turn, 420 - 130 * lam, (540, 900 + 110 * lam))
        if t > CTA:
            view = view.blend(hero(turn + 0.5, 295 + 3 * (t - CTA), (540, 1040), tilt=-60), span(t, CTA, CTA + 1.5))
        items = band_items(view, lam)
        paint(img, items)
        # He jumps from the table onto the long loop and runs it, hopping on where its face turns up.
        if t < CTA - 0.5:
            painter(img, (250, 1560), 330, t, 0, (0.9, -0.9), 1.0 if t < 15.4 else 0.0, 0, True)
        else:
            run = (1.0 + 1.25 * (t - CTA)) % (2 * TAU)
            here = view.pix(view.cam(opened(np.array(run), np.array((GAP + HALF) / 2), lam)))
            a = span(t, CTA - 0.5, CTA + 0.3)
            foot = np.array((250, 1560)) * (1 - a) + here * a - (0, 260 * math.sin(math.pi * a))
            painter(img, foot, 330 - 55 * a, t, a, (0.9, 0.2), 0, 0.0)
    return img


@kind(arrive="cut", sound="none", moves=True)
def ring(ctx: Ctx, el: Element) -> None:
    """V106's picture."""
    ctx.canvas[:] = draw(ctx.f / ctx.fps)


KINDS = {"ring": ring}
