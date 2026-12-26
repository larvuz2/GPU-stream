# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The crow fable and then the rooks' test, as one kind, `rooks`, drawn from the time alone.

The desert half is the Scout's `noon` style (its crow, cut-open jar, stones, and camera), played through a time map
so that its choreography lands on this script's words. The lab half draws the same bird as a rook, with the pale bare
face that marks one, at clear tubes where a worm floats. The element's `k` holds the times, in seconds, that
`layout.py` reads from the voice.
"""

import bisect
import functools
import math

import cv2
import numpy as np

from motionkit import core
from motionkit.elements import SoundEvent, kind
from motionkit.styles import words

# Looser lines: lowercase descenders touch the line below at the phrase kind's own spacing, which has no field
words.fitted = functools.partial(words.fitted, gap=0.36)


def rgb(h):
    return tuple(int(h[i : i + 2], 16) for i in (1, 3, 5))


NIGHT, NIGHT2, NIGHT3, FAR = (
    rgb("#26203F"),
    rgb("#403868"),
    rgb("#5A5088"),
    rgb("#17132B"),
)
CLAY, CLAY_D, CLAY_L, INSIDE = (
    rgb("#C4532D"),
    rgb("#97381E"),
    rgb("#E07F4C"),
    rgb("#6B2A1E"),
)
WATER, WATER_L, WATER_D, CREAM = (
    rgb("#1FB5B8"),
    rgb("#B9F3EA"),
    rgb("#0E8C97"),
    rgb("#FFF1CF"),
)
BEAK, BEAK_D = rgb("#F3A62F"), rgb("#CF7A1C")
STONES = [rgb(c) for c in ("#D9C3A5", "#B7A2A0", "#E8D6B4", "#A98F86", "#C9B8B4")]
JX, BASE, LEDGE = 640, 1560, 1000


# ---- timing
def ease(u):
    u = min(1.0, max(0.0, u))
    return u * u * (3 - 2 * u)


def track(t, keys):
    ts = [k[0] for k in keys]
    i = bisect.bisect_right(ts, t)
    if i == 0:
        return np.array(keys[0][1:], float)
    if i == len(keys):
        return np.array(keys[-1][1:], float)
    a, b = keys[i - 1], keys[i]
    return np.array(a[1:], float) + (
        np.array(b[1:], float) - np.array(a[1:], float)
    ) * ease((t - a[0]) / (b[0] - a[0]))


# ---- the jar and its stones
IN = np.array(
    [
        (905, 88),
        (940, 78),
        (985, 74),
        (1040, 86),
        (1100, 126),
        (1180, 174),
        (1280, 200),
        (1380, 197),
        (1460, 170),
        (1522, 128),
    ],
    float,
)
IN_S = core.catmull_rom(IN, 10)


def half(y):
    return np.interp(y, IN_S[:, 0], IN_S[:, 1])


def pack():
    """Rest every stone at the lowest free spot of the jar."""
    g, out = np.random.default_rng(5), []
    while len(out) < 40:
        r, best = float(g.uniform(47, 57)), None
        for x in np.linspace(-150, 150, 61):
            y = 1522 - r * 0.92
            for ox, oy, o in out:
                d = (o + r) * 0.93
                if abs(x - ox) < d:
                    y = min(y, oy - math.sqrt(d * d - (x - ox) ** 2))
            while y > 1000 and any(
                abs(x) + r * 0.95 * math.cos(a) > half(y + r * 0.95 * math.sin(a))
                for a in (-0.8, -0.4, 0, 0.4, 0.8, 1.1)
            ):
                y -= 3
            if best is None or y > best[1]:
                best = (float(x), y, r)
        if best[1] < 1085:
            break
        out.append(best)
    return out


REST = pack()
N = len(REST)
LAND = [8.33, 9.40, 10.13] + list(np.linspace(10.98, 12.72, N - 3))
FALL = 0.28
PICK = [7.62, 8.78, 9.50]
LEVELS = [1440, 1406, 1364, 1318] + list(np.linspace(1318, 966, N - 2)[1:])


def shape(i, r):
    g = np.random.default_rng(100 + i)
    a = np.sort(
        np.linspace(0, 2 * math.pi, 9, endpoint=False) + g.uniform(-0.2, 0.2, 9)
    )
    q = g.uniform(0.9, 1.08, 9) * r
    return np.stack([np.cos(a) * q, np.sin(a) * q * 0.95], 1)


HEAP = []
for row, (n, x0) in enumerate([(4, -165), (3, -115), (2, -68), (1, -20)]):
    HEAP += [(x0 + k * 96, LEDGE - 44 - row * 80) for k in range(n)]
HEAP_ORDER = HEAP[::-1]


def level(t):
    y = float(LEVELS[0])
    for i, s in enumerate(LAND):
        u = t - s
        if u > 0:
            d = 0.45 if i < 3 else 0.3
            v = ease(u / d) + (
                0.18 * math.sin(u * 16) * math.exp(-u * 6) if i < 3 else 0
            )
            y += (LEVELS[i + 1] - LEVELS[i]) * v
    return y


TILT = [
    (5.72, 0),
    (6.22, 5.2),
    (6.36, 4.4),
    (6.52, 0.6),
    (6.86, 6.6),
    (6.92, 6.4),
    (7.07, 0),
    (7.15, 1.0),
    (7.24, 0),
]

# t, feet x, feet y, lean, head dx, head dy, head angle, beak open, wing spread, facing
POSE = [
    (0.0, -520, 925, 10, 170, -200, 4, 0.0, 1, 1),
    (0.35, -230, 850, 6, 170, -205, 2, 0.7, 1, 1),
    (0.6, -30, 860, 2, 170, -205, 5, 0, 1, 1),
    (1.0, 235, 955, -26, 95, -285, 0, 0.2, 1, 1),
    (1.2, 300, 1000, 14, 150, -215, 20, 0.1, 0.7, 1),
    (1.45, 300, 1000, -2, 110, -272, 0, 0.0, 0, 1),
    (1.75, 300, 1000, 8, 160, -250, 25, 0.3, 0, 1),
    (2.2, 315, 1000, 16, 195, -232, 48, 0, 0, 1),
    (3.35, 325, 1000, 18, 200, -228, 52, 0, 0, 1),
    (3.75, 385, 1000, 30, 235, -205, 75, 0, 0, 1),
    (4.12, 400, 1000, 40, 240, -70, 90, 0, 0, 1),
    (4.4, 400, 1000, 46, 240, 5, 90, 0.6, 0.0, 1),
    (4.6, 400, 1000, 46, 240, 12, 90, 0, 0, 1),
    (4.76, 405, 1000, 50, 235, 38, 90, 0.9, 0, 1),
    (4.95, 405, 1000, 50, 235, 42, 90, 0.1, 0, 1),
    (5.22, 360, 1000, 8, 170, -250, 20, 0.2, 0, 1),
    (5.5, 215, 1000, -4, 105, -262, 0, 0, 0, 1),
    (5.72, 222, 1000, 24, 160, -78, 0, 0, 0, 1),
    (6.22, 258, 1000, 36, 170, -72, -4, 0.1, 0.0, 1),
    (6.52, 222, 1000, 20, 160, -82, 0, 0.4, 0, 1),
    (6.86, 272, 1000, 40, 170, -66, -6, 0, 0.0, 1),
    (7.0, 240, 1000, 10, 150, -140, 0, 0.5, 0.4, 1),
    (7.16, 185, 1000, -22, 45, -285, -22, 0.8, 0.8, 1),
    (7.36, 260, 1000, 0, 100, -268, 10, 0, 0, 1),
    (7.5, 300, 1000, 14, 165, -190, 30, 0.3, 0, -1),
    (7.62, 300, 1000, 32, 205, -95, 45, 0.5, 0, -1),
    (7.7, 300, 1000, 20, 190, -190, 25, 0.45, 0, -1),
    (7.86, 380, 1000, 14, 190, -240, 25, 0.45, 0, 1),
    (8.0, 400, 1000, 26, 222, -200, 80, 0.45, 0, 1),
    (8.1, 400, 1000, 26, 222, -205, 80, 0.9, 0, 1),
    (8.35, 395, 1000, 22, 215, -215, 75, 0, 0, 1),
    (8.52, 380, 1000, 16, 195, -232, 62, 0, 0, 1),
    (8.66, 310, 1000, 14, 165, -190, 30, 0.3, 0, -1),
    (8.78, 300, 1000, 32, 205, -95, 45, 0.5, 0, -1),
    (8.86, 300, 1000, 20, 190, -190, 25, 0.45, 0, -1),
    (9.0, 380, 1000, 14, 190, -240, 25, 0.45, 0, 1),
    (9.1, 400, 1000, 26, 222, -200, 80, 0.45, 0, 1),
    (9.2, 400, 1000, 26, 222, -205, 80, 0.9, 0, 1),
    (9.38, 310, 1000, 14, 165, -190, 30, 0.3, 0, -1),
    (9.5, 300, 1000, 32, 205, -95, 45, 0.5, 0, -1),
    (9.58, 300, 1000, 20, 190, -190, 25, 0.45, 0, -1),
    (9.72, 380, 1000, 14, 190, -240, 25, 0.45, 0, 1),
    (9.83, 400, 1000, 26, 222, -200, 80, 0.45, 0, 1),
    (9.93, 400, 1000, 26, 222, -205, 80, 0.9, 0, 1),
    (10.3, 395, 1000, 20, 210, -222, 70, 0, 0, 1),
    (10.7, 400, 1000, 26, 222, -200, 80, 0.7, 0, 1),
    (12.75, 400, 1000, 26, 222, -200, 80, 0.7, 0, 1),
    (13.05, 385, 1000, 10, 170, -262, 45, 0.5, 0.5, 1),
    (13.4, 385, 1000, 18, 195, -240, 50, 0, 0, 1),
    (13.75, 392, 1000, 34, 205, -128, 66, 0.25, 0, 1),
    (13.9, 392, 1000, 34, 205, -136, 66, 0.05, 0, 1),
    (14.02, 392, 1000, 34, 205, -124, 66, 0.3, 0, 1),
    (14.15, 392, 1000, 34, 205, -128, 66, 0.05, 0, 1),
    (14.45, 378, 1000, -8, 105, -285, -36, 0.15, 0, 1),
    (14.62, 378, 1000, -8, 105, -288, -38, 0.0, 0, 1),
    (14.95, 378, 1000, 0, 118, -270, 0, 0, 0, 1),
]
CAM = [
    (0, 1.12, -450, 800),
    (0.6, 1.12, 40, 770),
    (1.15, 1.0, 420, 1000),
    (1.9, 0.98, 455, 1050),
    (2.6, 1.13, 505, 1075),
    (3.35, 1.17, 515, 1080),
    (3.9, 1.05, 520, 1060),
    (4.7, 1.12, 540, 1070),
    (5.4, 1.0, 455, 1050),
    (7.1, 1.03, 450, 1050),
    (7.5, 1.0, 400, 1050),
    (8.05, 1.08, 470, 1100),
    (8.6, 1.02, 415, 1100),
    (9.2, 1.08, 450, 1110),
    (10.25, 1.1, 480, 1110),
    (10.9, 1.14, 540, 1115),
    (12.3, 1.14, 550, 1095),
    (12.95, 1.24, 560, 1010),
    (13.6, 1.16, 500, 960),
    (15.1, 1.24, 505, 945),
]
FOCUS = (500, 1090)


class Pen:
    """Fills world-space shapes through the camera onto an 8-bit picture."""

    def __init__(self, img, z, wx, wy, shake=(0, 0)):
        self.img, self.z, self.w, self.s = img, z, (wx, wy), shake
        self.rot = None

    def at(self, p):
        p = np.asarray(p, float).reshape(-1, 2)
        if self.rot:
            a, px, py = self.rot
            c, s = math.cos(a), math.sin(a)
            q = p - (px, py)
            p = np.stack(
                [q[:, 0] * c - q[:, 1] * s + px, q[:, 0] * s + q[:, 1] * c + py], 1
            )
        return (p - self.w) * self.z + FOCUS + np.asarray(self.s)

    def fill(self, p, color, par=None, alpha=1.0):
        q = self.at(p) if par is None else p
        q = np.int32(np.round(np.clip(q, -9000, 9000) * 16))
        if alpha >= 1:
            cv2.fillPoly(self.img, [q], color, cv2.LINE_AA, 4)
            return
        x0, y0 = np.maximum(q.min(0) // 16 - 2, 0)
        x1, y1 = q.max(0) // 16 + 3
        roi = self.img[y0:y1, x0:x1]
        if roi.size:
            top = roi.copy()
            cv2.fillPoly(top, [q - np.int32([x0 * 16, y0 * 16])], color, cv2.LINE_AA, 4)
            roi[:] = cv2.addWeighted(top, alpha, roi, 1 - alpha, 0)

    def dot(self, x, y, r, color, ry=None, ang=0):
        a = np.linspace(0, 2 * math.pi, 40, endpoint=False)
        c, s = np.cos(a) * r, np.sin(a) * (ry or r)
        k, m = math.cos(ang), math.sin(ang)
        self.fill(np.stack([x + c * k - s * m, y + c * m + s * k], 1), color)

    def line(self, p, w, color):
        cv2.polylines(
            self.img,
            [np.int32(np.round(self.at(p) * 16))],
            False,
            color,
            max(1, int(round(w * self.z))),
            cv2.LINE_AA,
            4,
        )

    def shadow(self, polys, dx=16, dy=20, dark=0.32):
        h, w = self.img.shape[:2]
        m = np.zeros((h // 4, w // 4), np.uint8)
        for p in polys:
            cv2.fillPoly(
                m,
                [np.int32(np.round((self.at(p) + (dx, dy)) * 4))],
                255,
                cv2.LINE_AA,
                4,
            )
        x, y, bw, bh = cv2.boundingRect(m)
        if not bw:
            return
        x, y, x1, y1 = (
            max(0, x - 6),
            max(0, y - 6),
            min(w // 4, x + bw + 6),
            min(h // 4, y + bh + 6),
        )
        m = cv2.resize(
            cv2.GaussianBlur(m[y:y1, x:x1], (0, 0), 2.6),
            None,
            fx=4,
            fy=4,
            interpolation=cv2.INTER_LINEAR,
        )
        roi = self.img[y * 4 : y1 * 4, x * 4 : x1 * 4]
        k = 1 - m[..., None].astype(np.float32) / 255 * dark * np.array(
            [0.8, 0.95, 0.9], np.float32
        )
        roi[:] = (roi * k).astype(np.uint8)


def smooth(p, n=8):
    return core.catmull_rom(np.asarray(p, float), n, closed=True)


def beyond(pen, wx):
    """Sky, sun, and dunes, each layer drifting at its own share of the camera."""
    img, (H, W) = pen.img, pen.img.shape[:2]
    k = np.linspace(0, 1, H)[:, None] ** 0.8
    img[:] = (np.array(rgb("#F9BE62")) * (1 - k) + np.array(rgb("#FFE3AE")) * k).astype(
        np.uint8
    )[:, None]
    lift = (pen.w[1] - 1050) * -0.35
    sx = 780 - (wx - 470) * 0.12
    for r, c in ((330, "#FBCB7B"), (255, "#FDD78F"), (185, "#FFF0C6")):
        cv2.circle(img, (int(sx), int(720 + lift)), r, rgb(c), -1, cv2.LINE_AA)
    x = np.arange(-20, W + 40, 20)
    for share, y0, amp, wave, c in (
        (0.22, 1050, 60, 520, "#F0A65A"),
        (0.4, 1180, 75, 700, "#E58C48"),
        (0.62, 1330, 60, 880, "#D9743A"),
    ):
        u = (x + wx * share) / wave * 2 * math.pi
        y = (
            y0
            + lift * (1 + share)
            - amp * (np.sin(u) * 0.6 + np.abs(np.sin(u * 0.5 + share * 9)) * 0.8)
        )
        top = np.stack([x, y], 1)
        pen.fill(np.vstack([top - (0, 7), [(W + 40, H), (-20, H)]]), rgb("#FFDDA6"), 1)
        pen.fill(np.vstack([top, [(W + 40, H), (-20, H)]]), rgb(c), 1)


def ground(pen):
    x = np.linspace(-1500, 1700, 80)
    y = 1545 + 12 * np.sin(x / 170)
    pen.fill(np.vstack([np.stack([x, y - 7], 1), [(1700, 2600), (-1500, 2600)]]), CREAM)
    pen.fill(
        np.vstack([np.stack([x, y], 1), [(1700, 2600), (-1500, 2600)]]), rgb("#EFB465")
    )
    y = 1700 + 22 * np.sin(x / 210 + 1)
    pen.fill(
        np.vstack([np.stack([x, y], 1), [(1700, 2600), (-1500, 2600)]]), rgb("#E39C4E")
    )
    ledge = np.array(
        [
            (-300, 1600),
            (-285, 1330),
            (-225, 1240),
            (-235, 1040),
            (-190, 1002),
            (90, 996),
            (470, 1000),
            (478, 1030),
            (420, 1085),
            (395, 1190),
            (352, 1290),
            (362, 1440),
            (330, 1600),
        ],
        float,
    )
    pen.shadow([ledge], 22, 14)
    pen.fill(ledge, rgb("#8E3E2C"))
    pen.fill(
        [
            (-235, 1040),
            (-190, 1002),
            (90, 996),
            (470, 1000),
            (478, 1030),
            (200, 1046),
            (-60, 1038),
        ],
        rgb("#C9704A"),
    )
    for q in (
        [(-225, 1240), (60, 1215), (352, 1290), (120, 1262)],
        [(-285, 1330), (-90, 1370), (362, 1440), (-20, 1420)],
        [(-235, 1130), (20, 1150), (395, 1130), (60, 1178)],
    ):
        pen.fill(q, rgb("#74301F"))


def stone(pen, i, x, y, r, turn=0.0):
    p, c = shape(i, r), STONES[i % len(STONES)]
    k, s = math.cos(turn), math.sin(turn)
    q = np.stack([p[:, 0] * k - p[:, 1] * s + x, p[:, 0] * s + p[:, 1] * k + y], 1)
    pen.fill(q, tuple(int(v * 0.66) for v in c))
    pen.fill((q - (x, y)) * 0.86 + (x - r * 0.07, y - r * 0.1), c)
    pen.fill(
        (q[:4] - (x, y)) * 0.5 + (x - r * 0.22, y - r * 0.32),
        tuple(min(255, int(v * 1.12)) for v in c),
    )


def jar_back(pen, t, lvl, slosh):
    ys = np.linspace(905, 1522, 90)
    h = half(ys)
    wall = np.interp(ys, [905, 1000, 1400, 1522], [30, 30, 34, 26])
    inner = np.vstack([np.stack([JX - h, ys], 1), np.stack([JX + h, ys], 1)[::-1]])
    outer = np.vstack(
        [
            np.stack([JX - h - wall, ys], 1),
            [(JX - 146, BASE), (JX + 146, BASE)],
            np.stack([JX + h + wall, ys], 1)[::-1],
        ]
    )
    a = np.linspace(-1.75, 1.35, 26)
    ring = np.vstack(
        [
            np.stack([JX + 118 + 92 * np.cos(a), 1042 + 82 * np.sin(a)], 1),
            np.stack([JX + 112 + 56 * np.cos(a), 1042 + 48 * np.sin(a)], 1)[::-1],
        ]
    )
    pen.shadow([outer, ring], 26, 12)
    pen.fill(ring, CLAY_D)
    pen.fill(outer, CLAY)
    m = ys < 1535
    pen.fill(
        np.vstack(
            [
                np.stack([JX - h - wall, ys], 1)[m],
                np.stack([JX - h - wall + 11, ys], 1)[m][::-1],
            ]
        ),
        CLAY_L,
    )
    pen.fill(inner, INSIDE)
    pen.fill(
        np.vstack(
            [np.stack([JX - h, ys], 1), np.stack([JX - h + 16, ys + 3], 1)[::-1]]
        ),
        rgb("#4C1A14"),
    )
    # The water, its top moving
    x = np.linspace(-1, 1, 41)
    hw = half(lvl)
    hit = [(t - s) for s in LAND if 0 < t - s < 1.2]
    wave = 2.5 * np.sin(x * 5 + t * 5) + slosh * x * hw
    for u in hit[-3:]:
        wave = wave + 15 * math.exp(-u * 4) * np.cos(np.abs(x) * 8 - u * 22)
    if 13.7 < t < 14.9:
        wave = wave + 7 * math.exp(-max(0, t - 14.15) * 4) * np.cos(
            np.abs(x) * 9 - t * 26
        )
    top = np.stack([JX + x * hw, lvl + wave], 1)
    b = ys[ys > lvl + 6]
    hb = half(b)
    body = np.vstack([top, np.stack([JX + hb, b], 1), np.stack([JX - hb, b], 1)[::-1]])
    pen.fill(body, WATER_D)
    for i, (rx, ry, r) in enumerate(REST):
        u = t - (LAND[i] - FALL)
        if u < 0:
            continue
        y0, hitw = 965 if i < 3 else 955, LEVELS[i] - 20
        if u < FALL:
            x_, y_ = JX + 10, y0 + (hitw - y0) * (u / FALL) ** 1.7
            sway = 0
        else:
            q = ease((u - FALL) / (0.34 if i < 3 else 0.2))
            x_, y_ = JX + 10 + (rx - 10) * q, hitw + (ry - hitw) * q
            sway = q
        stone(pen, i, x_, y_, r, (1 - sway) * 2.2 + i)
    pen.fill(body, WATER, alpha=0.3)
    pen.line(top, 9, WATER_L)
    # Chalk marks: where the water stood before each stone
    for i in [0, 1, 2, 3] + list(range(5, N, 2)):
        if i < N and t > LAND[i] + 0.25:
            y = LEVELS[i]
            w = half(y)
            pen.line(
                [(JX + w - 50 * ease((t - LAND[i] - 0.25) / 0.15), y), (JX + w - 4, y)],
                6,
                CREAM,
            )
    for k in range(3):
        g = (t * 0.5 + k * 0.37) % 1
        gx = -0.6 + 1.0 * ((k * 0.41 + 0.2) % 1)
        gy = lvl + 28 + 16 * k
        if gy < 1500:
            pen.line(
                [(JX + gx * hw, gy), (JX + gx * hw + 46 * math.sin(g * math.pi), gy)],
                6,
                WATER_L,
            )


def jar_front(pen):
    for s in (-1, 1):
        lip = smooth(
            [
                (JX + s * 88, 902),
                (JX + s * 128, 898),
                (JX + s * 142, 920),
                (JX + s * 128, 944),
                (JX + s * 96, 948),
                (JX + s * 78, 930),
            ],
            6,
        )
        pen.fill(lip, CLAY_D)
        pen.fill(
            (lip - (JX + s * 110, 922)) * (0.86, 0.62) + (JX + s * 110, 916), CLAY_L
        )


def splashes(pen, t):
    for k, t0 in enumerate((2.38, 2.72, 3.05)):
        u = (t - t0) / 0.4
        if 0 < u < 1:
            r, a = 62 * math.sin(u * math.pi), np.arange(8) * math.pi / 4 + u * 0.5
            q = np.where(np.arange(8) % 2 == 0, r, r * 0.2)
            pen.fill(
                np.stack(
                    [
                        (585, 700, 635)[k] + q * np.cos(a),
                        (1452, 1476, 1446)[k] + q * np.sin(a),
                    ],
                    1,
                ),
                CREAM,
            )
    for i, s in enumerate(LAND):
        u = t - s
        if 0 < u < 0.55:
            g = np.random.default_rng(i)
            for _ in range(12 if i < 3 else 6):
                vx, vy, r = (
                    g.uniform(-230, 230),
                    g.uniform(-760, -320),
                    g.uniform(6, 13),
                )
                x, y = vx * u, LEVELS[i] + vy * u + 2100 * u * u
                if y < LEVELS[i + 1] and abs(x) < half(y) - 10:
                    pen.dot(JX + x, y, r * (1 - u), WATER_L)
    if t > 14.2:
        for k in range(5):
            u = t - 14.2 - k * 0.11
            if 0 < u < 0.5:
                pen.dot(600 - k * 14, 790 + 60 * u + 900 * u * u, 8, WATER, 11)


def state(t):
    p = track(t, POSE)
    if t > 1.3 and not 5.6 < t < 7.0:
        # Feet that travel leave the rock: a hop, not a slide
        p[1] -= min(
            22, 0.07 * abs(track(t + 0.02, POSE)[0] - track(t - 0.02, POSE)[0]) / 0.04
        )
    if LAND[3] - 0.3 < t < LAND[-1] - 0.1:
        b = 0.5 - 0.5 * math.cos(
            (t - LAND[3] + FALL) / (LAND[4] - LAND[3]) * 2 * math.pi
        )
        p[3] -= 10 * b
        p[4] -= 34 * b
        p[5] -= 14 * b
    return p


def crow(pen, t, p, carry=None, rook=False):
    fx, fy, lean, hx, hy, hang, gape, spread, face = p
    L, s = math.radians(lean), face
    c, n = math.cos(L), math.sin(L)

    def B(q):
        """Body points, leaned about the hip, to the world."""
        q = np.asarray(q, float) - (0, -80)
        return np.stack(
            [fx + s * (q[:, 0] * c - q[:, 1] * n), fy - 80 + q[:, 0] * n + q[:, 1] * c],
            1,
        )

    a = math.radians(hang)
    ca, sa = math.cos(a), math.sin(a)

    def Hd(q):
        q = np.asarray(q, float)
        return np.stack(
            [
                fx + s * (hx + q[:, 0] * ca - q[:, 1] * sa),
                fy + hy + q[:, 0] * sa + q[:, 1] * ca,
            ],
            1,
        )

    air = fy < LEDGE - 25

    def wing(dx, phase, color, lines):
        up = math.sin(t * 2 * math.pi * 2.9 + 1.3 + phase)
        up = up * 0.95 + 0.25
        g = [
            (0, -34),
            (90, -58),
            (200, -60),
            (320, -30),
            (352, 2),
            (300, 22),
            (330, 62),
            (268, 66),
            (292, 112),
            (226, 104),
            (236, 156),
            (160, 134),
            (150, 178),
            (80, 140),
            (0, 120),
        ]
        k = 0.35 + 0.65 * spread
        root = np.array([dx, -168.0])
        q = [
            root + (-0.30 * u * k - v * 0.92 + 30, -u * up * k + v * 0.16) for u, v in g
        ]
        pen.fill(B(q), color)
        if lines:
            for i in (5, 7, 9, 11):
                pen.line(B([root + (-0.1 * 60 * k + 0, -60 * up * k), q[i]]), 5, NIGHT3)

    body = smooth(
        [
            (-128, -112),
            (-40, -186),
            (50, -218),
            (112, -172),
            (96, -110),
            (30, -66),
            (-60, -66),
        ]
    )
    tail = [
        (-80, -140),
        (-262, -86),
        (-240, -68),
        (-268, -50),
        (-236, -40),
        (-246, -16),
        (-80, -76),
    ]
    if not air:
        pen.shadow([B(body), B(tail)], 12, 16, 0.26)
    if spread > 0.15:
        wing(30, 0.25, FAR, False)
    # Legs
    for lx, off in ((-22, -26), (22, 24)):
        hip = B([(lx, -86)])[0]
        foot = np.array([fx + s * off, fy]) if not air else B([(lx - 70, -38)])[0]
        knee = (hip + foot) / 2 + (-s * 12, 0)
        pen.line([hip, knee, foot], 13, BEAK_D)
        if not air:
            pen.line([foot + (-s * 22, 0), foot + (s * 40, 0)], 11, BEAK_D)
    pen.fill(B(tail), FAR)
    # Neck: discs from the shoulder to the head
    sh, hd = B([(58, -160)])[0], np.array([fx + s * hx, fy + hy])
    out = B([(118, -262)])[0]
    mid = (sh + hd) / 2 * 0.55 + out * 0.45 if hy < -150 else (sh + hd) / 2 + (0, -26)
    for u in np.linspace(0, 1, 16):
        q = sh * (1 - u) ** 2 + 2 * mid * u * (1 - u) + hd * u * u
        pen.dot(*q, 66 - 18 * u, NIGHT)
    pen.fill(B(body), NIGHT)
    # Head
    if gape > 0.02:
        pen.fill(Hd([(20, 0), (100, 6), (30, 22)]), rgb("#8F2A22"))
    g = gape * 0.42
    low = np.array([(24, 4), (70, 10), (116, 14), (64, 32), (20, 34)], float) - (24, 4)
    low = np.stack(
        [
            low[:, 0] * math.cos(g) - low[:, 1] * math.sin(g),
            low[:, 0] * math.sin(g) + low[:, 1] * math.cos(g),
        ],
        1,
    ) + (24, 4)
    pen.fill(Hd(low), ROOK_BEAK_D if rook else BEAK_D)
    if carry is not None:
        x, y = Hd([(112, 24)])[0]
        stone(pen, carry, x, y, 46, carry)
    pen.fill(
        Hd(
            core.catmull_rom(
                [
                    (24, -28),
                    (76, -24),
                    (120, -2),
                    (136, 22),
                    (112, 13),
                    (60, 11),
                    (22, 12),
                ],
                6,
            )
        ),
        ROOK_BEAK if rook else BEAK,
    )
    pen.fill(
        Hd(
            smooth(
                [
                    (-52, 6),
                    (-36, -40),
                    (8, -54),
                    (44, -32),
                    (50, 4),
                    (30, 38),
                    (-16, 46),
                ]
            )
        ),
        NIGHT,
    )
    if rook:
        pen.fill(
            Hd(
                smooth(
                    [
                        (8, -30),
                        (38, -26),
                        (50, -6),
                        (46, 22),
                        (28, 34),
                        (12, 16),
                        (26, -6),
                    ]
                )
            ),
            ROOK_FACE,
        )
    pen.fill(Hd([(-20, -46), (-62, -62), (-40, -34), (-78, -34), (-46, -14)]), NIGHT)
    shut = (
        14.3 < t < 14.85
        or abs(t - 3.05) < 0.06
        or abs(t - 8.6) < 0.05
        or (5.95 < t < 6.4)
        or (6.7 < t < 6.95)
    )
    ex, ey = 14, -12
    if shut:
        up = -1 if t > 14 else 1
        pen.line(
            Hd([(ex - 14, ey - 13), (ex + 12, ey), (ex - 14, ey + 13)])
            if 5.9 < t < 7
            else Hd([(ex - 15, ey + 2), (ex, ey + 9 * up), (ex + 15, ey + 2)]),
            7,
            CREAM,
        )
    else:
        e = Hd([(ex, ey)])[0]
        pen.dot(*e, 19, CREAM)
        e = Hd([(ex + 6, ey + 2)])[0]
        pen.dot(*e, 10, FAR)
        pen.dot(e[0] - 3, e[1] - 4, 3.5, CREAM)
    # Near wing
    if spread > 0.15:
        wing(20, 0, NIGHT2, True)
    else:
        fold = [
            (74, -178),
            (40, -200),
            (-50, -172),
            (-150, -112),
            (-214, -66),
            (-160, -76),
            (-176, -46),
            (-116, -66),
            (-120, -38),
            (-62, -66),
            (-50, -44),
            (10, -84),
            (66, -130),
        ]
        pen.fill(B(fold), NIGHT2)
        for q in (
            [(40, -160), (-60, -118), (-150, -80)],
            [(44, -136), (-30, -98), (-108, -66)],
        ):
            pen.line(B(q), 5, NIGHT3)


def dust(pen, t, t0, x, y, n=8):
    u = t - t0
    if 0 < u < 0.5:
        g = np.random.default_rng(int(t0 * 100))
        for i in range(n):
            d = g.uniform(40, 170) * (1 if i % 2 else -1)
            pen.dot(
                x + d * ease(u * 2),
                y - g.uniform(8, 60) * u * 2,
                g.uniform(12, 24) * (1 - u * 2),
                CREAM,
            )


ROOK_BEAK, ROOK_BEAK_D, ROOK_FACE = rgb("#9C98A0"), rgb("#6F6A76"), rgb("#D6D0C4")
WORM, WORM_D = rgb("#F0808A"), rgb("#B8495A")
WOOD, WOOD_D, WOOD_L = rgb("#B9773F"), rgb("#8C5428"), rgb("#DDA263")
INK, WALL, TILE, CARD, DUST, GREEN, RED = (
    rgb(c)
    for c in (
        "#1E1A30",
        "#DCE6D8",
        "#C9D6C6",
        "#F4EFDF",
        "#D8AE6A",
        "#2F8F4E",
        "#B8301C",
    )
)

# video seconds to the desert's own seconds; a repeated video second skips the jar's tipping
WARP = [
    (0, 0),
    (0.8, 1.2),
    (1.05, 3.35),
    (1.45, 4.2),
    (1.75, 4.6),
    (2.0, 5.0),
    (2.25, 5.41),
    (2.25, 7.36),
    (2.45, 7.5),
    (2.55, 7.62),
    (2.6, 7.7),
    (2.82, 7.86),
    (3.05, 8.33),
    (3.4, 9.4),
    (3.75, 10.13),
    (4.0, 10.9),
    (4.7, 12.75),
    (5.0, 13.4),
    (5.3, 13.9),
    (6.4, 15.0),
]


# after the first stone the crow stays at the jar: at this speed its two trips back to the heap would flicker
POSE = [p for p in POSE if not 8.53 < p[0] < 10.65]
POSE += [
    (t, 400, 1000, 26, 222, -200, 80, gape, 0, 1)
    for t, gape in ((8.95, 0.1), (9.15, 0.9), (9.6, 0.1), (9.9, 0.9), (10.35, 0.2))
]
POSE.sort()


def warp(t, keys=WARP):
    i = bisect.bisect_right([k[0] for k in keys], t)
    if i >= len(keys):
        return keys[-1][1]
    a, b = keys[i - 1], keys[i]
    return a[1] + (b[1] - a[1]) * (t - a[0]) / (b[0] - a[0])


def unwarp(d):
    return warp(d, [(b, a) for a, b in WARP])


def desert(img, t):
    z, wx, wy = track(t, CAM)
    j = 0.0
    for s, a in [(1.2, 7)] + [(q, 6) for q in LAND[:3]] + [(q, 3) for q in LAND[3:]]:
        if 0 <= t - s < 0.3:
            j += a * math.exp(-(t - s) * 12) * math.cos((t - s) * 60)
    pen = Pen(img, z, wx, wy, (0, j))
    beyond(pen, wx)
    ground(pen)
    used = sum(t >= p for p in PICK)
    if t > LAND[3] - 0.3:
        used = 3 + int((t - LAND[3] + 0.3) / (LAND[-1] - LAND[3]) * (len(HEAP) - 2))
    for i, (x, y) in list(enumerate(HEAP_ORDER))[::-1]:
        if i >= used:
            stone(pen, i, x, y, 48, i)
    jar_back(pen, t, level(t), 0)
    # the mark the claim needs: where the water stood before the first stone
    u = ease((t - LAND[0]) / 0.25)
    if u > 0:
        y, w = LEVELS[0], half(LEVELS[0]) + 70
        for x in np.arange(-w, -w + 2 * w * u, 44):
            pen.line([(JX + x, y), (JX + min(x + 26, w), y)], 9, RED)
    splashes(pen, t)
    held = next((i for i in range(1) if PICK[i] <= t < LAND[i] - FALL), None)
    crow(pen, t, state(t), held)
    jar_front(pen)
    dust(pen, t, 1.2, 300, LEDGE)


def room(pen):
    """The lab: a tiled wall and a table top at world y 1560."""
    pen.img[:] = WALL
    h, w = pen.img.shape[:2]
    for x in range(60, w, 240):
        cv2.line(pen.img, (x, 0), (x, h), TILE, 5, cv2.LINE_AA)
    for y in range(90, h, 240):
        cv2.line(pen.img, (0, y), (w, y), TILE, 5, cv2.LINE_AA)


def table(pen, x0=-900, x1=1900, depth=1400):
    pen.fill([(x0, 1556), (x1, 1556), (x1, 1556 + depth), (x0, 1556 + depth)], WOOD)
    pen.fill([(x0, 1556), (x1, 1556), (x1, 1596), (x0, 1596)], WOOD_L)


def perch(pen, x0, x1):
    """The box the rook stands on, its top at y 1000."""
    q = [(x0, 1000), (x1, 1000), (x1, 1560), (x0, 1560)]
    pen.shadow([np.array(q, float)])
    pen.fill(q, WOOD)
    pen.fill([(x0, 1000), (x1, 1000), (x1, 1036), (x0, 1036)], WOOD_L)
    for y in (1170, 1340):
        pen.line([(x0, y), (x1, y)], 8, WOOD_D)


def worm(pen, t, x, y, s=1.0):
    a = np.linspace(-1, 1, 22)
    body = np.stack([x + a * 52 * s, y + np.sin(a * 4.2 + t * 9) * 13 * s], 1)
    pen.line(body, 24 * s, WORM_D)
    pen.line(body, 16 * s, WORM)
    pen.dot(body[-1][0], body[-1][1] - 3 * s, 4 * s, INK)


PEBBLES = [
    (-52, 1522),
    (44, 1518),
    (-4, 1462),
    (-58, 1412),
    (52, 1425),
    (6, 1372),
    (-40, 1320),
    (46, 1306),
    (0, 1250),
    (-52, 1210),
    (50, 1190),
    (4, 1140),
]


def tube(pen, t, cx, lvl, stones, sawdust=False, ripple=None):
    """A clear tube on the table, filled to `lvl` with water or sawdust, `stones` of them lying in it."""
    r = 108
    walls = [
        (cx - r, 880),
        (cx - r, 1530),
        (cx - r + 30, 1558),
        (cx + r - 30, 1558),
        (cx + r, 1530),
        (cx + r, 880),
    ]
    pen.fill(walls, rgb("#F2FAF8"), alpha=0.55)
    top = np.array([(cx - r + 8 + i * (2 * r - 16) / 30, lvl) for i in range(31)])
    if not sawdust:
        top[:, 1] += 3 * np.sin(top[:, 0] / 26 + t * 5)
        if ripple is not None and 0 < ripple < 1:
            top[:, 1] += (
                16
                * math.exp(-ripple * 4)
                * np.cos(np.abs(top[:, 0] - cx) / 14 - ripple * 22)
            )
    body = np.vstack(
        [
            top,
            [
                (cx + r - 8, 1528),
                (cx + r - 34, 1550),
                (cx - r + 34, 1550),
                (cx - r + 8, 1528),
            ],
        ]
    )
    pen.fill(body, DUST if sawdust else WATER_D)
    for i, (dx, y) in enumerate(PEBBLES[:stones]):
        stone(pen, i, cx + dx, y, 46, i)
    if sawdust:
        g = np.random.default_rng(3)
        for _ in range(170):
            x, y, a = (
                g.uniform(cx - r + 18, cx + r - 18),
                g.uniform(lvl + 8, 1540),
                g.uniform(0, 3),
            )
            pen.line(
                [(x, y), (x + 13 * math.cos(a), y + 13 * math.sin(a))],
                5,
                (WOOD_D, WOOD_L, CREAM)[int(g.integers(3))],
            )
    else:
        pen.fill(body, WATER, alpha=0.34)
        pen.line(top, 9, WATER_L)
    pen.line(walls, 10, rgb("#6E93A0"))
    pen.line([(cx - r + 24, 910), (cx - r + 24, 1500)], 9, rgb("#FFFFFF"))
    pen.line([(cx - r - 14, 880), (cx - r + 14, 880)], 16, rgb("#6E93A0"))
    pen.line([(cx + r - 14, 880), (cx + r + 14, 880)], 16, rgb("#6E93A0"))


def old_mark(pen, cx, y, u):
    """The dashed line at the water's old level."""
    if u > 0:
        for x in np.arange(-170, -170 + 340 * u, 44):
            pen.line([(cx + x, y), (cx + min(x + 26, 170), y)], 9, RED)


def falling(pen, t, i, t0, cx, lvl, x0=None, y0=870):
    """The stone let go at `t0`, on its way down to `lvl`."""
    u = (t - t0) / 0.24
    if 0 <= u < 1:
        stone(pen, i, (x0 or cx) + 0, y0 + (lvl - y0) * u * u, 44, i + u * 3)


def splash(pen, t, t0, x, y):
    u = t - t0
    if 0 < u < 0.45:
        g = np.random.default_rng(int(t0 * 100))
        for _ in range(9):
            vx, vy = g.uniform(-200, 200), g.uniform(-650, -300)
            pen.dot(
                x + vx * u,
                y + vy * u + 2100 * u * u,
                g.uniform(7, 12) * (1 - u * 2),
                WATER_L,
            )


LOOK = (400, 1000, 16, 195, -232, 58, 0, 0, 1)
OVER = (400, 1000, 26, 222, -205, 80, 0.15, 0, 1)
OPEN = (400, 1000, 26, 222, -205, 80, 0.95, 0, 1)
PICKUP = (370, 1000, 32, 205, -95, 45, 0.5, 0, -1)
DIP = (400, 1000, 34, 205, -128, 66, 0.6, 0, 1)
HELD = (385, 1000, 4, 150, -268, 22, 0.12, 0, 1)


def pose(t, keys):
    return track(t, [(k[0], *k[1]) for k in keys])


def first_trial(img, t, k):
    """One rook, one tube: stone after stone until the worm is in reach."""
    d = k["drops"]
    z, x, y = track(
        t,
        [
            (k["lab"], 1.17, 540, 1050),
            (d[0] - 0.45, 1.17, 540, 1050),
            (d[0] + 0.05, 1.42, 560, 850),
            (d[0] + 0.45, 1.42, 560, 850),
            (d[1] - 0.1, 1.17, 540, 1050),
            (k["grab"] - 0.35, 1.17, 540, 1050),
            (k["grab"] + 0.3, 1.3, 580, 960),
        ],
    )
    pen = Pen(img, z, x - (FOCUS[0] - 540) / z, y - (FOCUS[1] - 1090) / z)
    pen.w, pen.z = (x - (540 - FOCUS[0]) / z, y - (1090 - FOCUS[1]) / z), z
    room(pen)
    table(pen)
    levels = [1330, 1246, 1160, 1074, 990]
    lvl = levels[0]
    for i, at in enumerate(d):
        lvl += (levels[i + 1] - levels[i]) * ease((t - at - 0.24) / 0.3)
    perch(pen, 120, 470)
    used = sum(t >= at - 0.45 for at in d)
    for i, sx in enumerate((195, 135, 250, 165)):
        if i >= used:
            stone(pen, i + 2, sx, 956 - (44 if i == 0 else 0), 44, i)
    landed = sum(t >= at + 0.24 for at in d)
    tube(
        pen,
        t,
        JX,
        lvl,
        landed * 2,
        ripple=next((t - at - 0.24 for at in d[::-1] if t >= at + 0.24), None),
    )
    old_mark(pen, JX, levels[0], ease((t - d[0] - 0.35) / 0.25))
    for i, at in enumerate(d):
        falling(pen, t, i, at, JX, levels[i])
    keys = [
        (k["lab"], LOOK),
        (d[0] - 0.75, LOOK),
        (d[0] - 0.5, PICKUP),
        (d[0] - 0.4, PICKUP),
    ]
    for i, at in enumerate(d):
        if i:
            keys += [(at - 0.55, PICKUP), (at - 0.42, PICKUP)]
        keys += [(at - 0.18, OVER), (at, OPEN), (at + 0.14, OPEN)]
    keys += [
        (k["grab"] - 0.35, LOOK),
        (k["grab"], DIP),
        (k["grab"] + 0.1, DIP),
        (k["grab"] + 0.4, HELD),
    ]
    p = pose(t, keys)
    carry = next((i + 2 for i, at in enumerate(d) if at - 0.42 <= t < at), None)
    if t < k["grab"]:
        worm(pen, t, JX, lvl - 8, 0.95)
    crow(pen, t, p, carry, rook=True)
    if t >= k["grab"]:
        beak_worm(pen, t, p)
    for i, at in enumerate(d):
        splash(pen, t, at + 0.24, JX, levels[i])


def beak_tip(p):
    fx, fy, _, hx, hy, hang, _, _, face = p
    a = math.radians(hang)
    return fx + face * (
        hx + 112 * math.cos(a) - 20 * math.sin(a)
    ), fy + hy + 112 * math.sin(a) + 20 * math.cos(a)


def beak_worm(pen, t, p, s=0.9):
    x, y = beak_tip(p)
    a = np.linspace(0, 1, 18)
    body = np.stack([x + np.sin(a * 5 + t * 11) * 17 * a, y - 8 + a * 100 * s], 1)
    pen.line(body, 24 * s, WORM_D)
    pen.line(body, 16 * s, WORM)


def label(img, text, x, y, u, font, color=INK, size=66):
    """A paper tag that pops in as `u` goes from 0 to 1."""
    if u <= 0:
        return
    piece = core.text_piece(text, font, size, color)
    h, w = piece.shape[:2]
    s = core.ease_out_back(min(1.0, u))
    bw, bh = int((w + 48) * s), int((h + 24) * s)
    cv2.rectangle(
        img,
        (x - bw // 2, y - bh // 2),
        (x + bw // 2, y + bh // 2),
        (255, 255, 255),
        -1,
        cv2.LINE_AA,
    )
    cv2.rectangle(
        img,
        (x - bw // 2, y - bh // 2),
        (x + bw // 2, y + bh // 2),
        color,
        5,
        cv2.LINE_AA,
    )
    canvas = img.astype(np.float32)
    core.composite(canvas, piece, x, y, scale=s)
    img[:] = canvas.astype(np.uint8)


def four(img, t, k, font):
    """Four rooks at four tubes: two have the worm on the first try, then the other two on the second."""
    img[:] = WALL
    for n, (px, py) in enumerate(((297, 820), (727, 820), (297, 1330), (727, 1330))):
        cv2.rectangle(
            img, (px - 207, py - 246), (px + 207, py + 246), CARD, -1, cv2.LINE_AA
        )
        cv2.rectangle(
            img, (px - 207, py - 246), (px + 207, py + 246), WOOD_D, 6, cv2.LINE_AA
        )
        z = 0.55
        pen = Pen(img, z, 445 - (px - FOCUS[0]) / z, 1135 - (py - FOCUS[1]) / z)
        table(pen, 80, 810, 40)
        perch(pen, 120, 470)
        take = k["take1"] if n < 2 else k["take2"]
        lag = 0.08 * (n % 2)
        d = [take - 0.85 + lag, take - 0.48 + lag]
        lvl = (
            1180
            + (990 - 1180)
            * (ease((t - d[0] - 0.2) / 0.2) + ease((t - d[1] - 0.2) / 0.2))
            / 2
        )
        landed = sum(t >= at + 0.2 for at in d)
        tube(pen, t + n, JX, lvl, 4 + landed * 2)
        for i, at in enumerate(d):
            falling(pen, t, i + n, at, JX, lvl)
        keys = [
            (0, LOOK),
            (d[0] - 0.3, LOOK),
            (d[0] - 0.08, OPEN),
            (d[0] + 0.1, OPEN),
            (d[1] - 0.08, OPEN),
            (d[1] + 0.08, OPEN),
            (take - 0.16, LOOK),
            (take + lag, DIP),
            (take + 0.08 + lag, DIP),
            (take + 0.36 + lag, HELD),
        ]
        p = pose(t, keys)
        if t < take + lag:
            worm(pen, t + n, JX, lvl - 8)
        carry = next((i + n for i, at in enumerate(d) if at - 0.3 <= t < at), None)
        crow(pen, t + n * 0.7, p, carry, rook=True)
        if t >= take + lag:
            beak_worm(pen, t + n, p)
        word = "1st try" if n < 2 else "2nd try"
        u = (t - take - lag) / 0.25
        label(img, word, px - 85, py + 185, u, font, GREEN, 60)


def choice(img, t, k):
    """A tube of sawdust and a tube of water, and the rook drops its stone in the water."""
    z = 1.14
    pen = Pen(img, z, 500 - (540 - FOCUS[0]) / z, 1090 - (1170 - FOCUS[1]) / z)
    room(pen)
    table(pen)
    at = k["pick"]
    perch(pen, 418, 602)
    tube(pen, t, 270, 1150, 0, sawdust=True)
    worm(pen, t * 0.2, 270, 1136)
    lvl = 1150 - 75 * ease((t - at - 0.24) / 0.3)
    tube(pen, t, 730, lvl, 6 if t < at + 0.24 else 8, ripple=t - at - 0.24)
    worm(pen, t, 730, lvl - 8)
    left = (508, 1000, 14, 195, -232, 52, 0, 0, -1)
    over = (508, 1000, 26, 222, -205, 80, 0.15, 0, 1)
    opened = (508, 1000, 26, 222, -205, 80, 0.95, 0, 1)
    p = pose(
        t,
        [
            (k["ch"], left),
            (at - 0.55, left),
            (at - 0.25, over),
            (at - 0.05, over),
            (at, opened),
            (at + 0.25, opened),
            (at + 0.6, (508, 1000, 16, 195, -232, 58, 0, 0, 1)),
        ],
    )
    falling(pen, t, 3, at, 730, 1150)
    crow(pen, t, p, 3 if t < at else None, rook=True)
    splash(pen, t, at + 0.24, 730, 1150)
    u = ease((t - k["mark"]) / 0.22)
    if u > 0:
        pen.line([(690, 965), (725, 1005)], 30, GREEN)
        if u > 0.5:
            pen.line([(725, 1005), (795, 920)], 30, GREEN)
    u = ease((t - k["cross"]) / 0.22)
    if u > 0:
        pen.line([(220, 940), (220 + 100 * u, 940 + 100 * u)], 28, RED)
        pen.line([(320, 940), (320 - 100 * u, 940 + 100 * u)], 28, RED)


def ending(img, t, k):
    """The rook with its worm, close."""
    z = 1.32 + 0.1 * ease((t - k["end"]) / 3.0)
    pen = Pen(img, z, 550 - (540 - FOCUS[0]) / z, 885 - (1190 - FOCUS[1]) / z)
    room(pen)
    table(pen)
    perch(pen, 200, 470)
    tube(pen, t, JX, 1000, 10)
    old_mark(pen, JX, 1330, 1.0)
    hop = k["hop"]
    u = (t - hop) / 0.36
    lift = -70 * math.sin(math.pi * u) if 0 < u < 1 else 0.0
    p = pose(
        t,
        [
            (k["end"], HELD),
            (hop - 0.1, HELD),
            (hop + 0.18, (385, 1000, -6, 120, -284, -8, 0.1, 0.6, 1)),
            (hop + 0.5, HELD),
        ],
    )
    p[1] += lift
    crow(pen, t, p, None, rook=True)
    beak_worm(pen, t, p)


def scene_at(ctx, k, t, font):
    img = np.empty((ctx.H, ctx.W, 3), np.uint8)
    if t < k["lab"]:
        desert(img, warp(t))
    elif t < k["four"]:
        first_trial(img, t, k)
    elif t < k["ch"]:
        four(img, t, k, font)
    elif t < k["end"]:
        choice(img, t, k)
    else:
        ending(img, t, k)
    return img


SLIDE = 0.28


def sounds(el, scene):
    F, k = scene.fps, el.get("k")
    ev = [
        ("whoosh", 0.05, 16, 0.7),
        ("whoosh", unwarp(0.4), 12, 0.55),
        ("slap", unwarp(1.2), 0, 0.6),
        ("type", unwarp(4.58), 2, 0.5),
        ("type", unwarp(4.76), 2, 0.5),
    ]
    ev += [("pop", unwarp(s), 0, 1.0 if i < 3 else 0.55) for i, s in enumerate(LAND)]
    ev += [("whoosh", k[n] - 0.05, 10, 0.5) for n in ("lab", "four", "ch", "end")]
    ev += [("pop", at + 0.24, 0, 0.9) for at in k["drops"]]
    ev += [
        ("type", k["grab"], 2, 0.6),
        ("pop", k["take1"], 0, 0.9),
        ("pop", k["take2"], 0, 0.9),
        ("pop", k["pick"] + 0.24, 0, 1.0),
        ("slap", k["mark"], 0, 0.5),
        ("slide", k["cross"], 8, 0.4),
        ("slap", k["hop"] + 0.36, 0, 0.4),
    ]
    return [SoundEvent(a, int(round(b * F)), c, d) for a, b, c, d in ev]


@kind(
    arrive="none", sound="none", moves=True, layer=-50, events=sounds, required=("k",)
)
def rooks(ctx, el):
    """The whole story by the clock; each new picture slides in over the last from the right."""
    t, k, font = ctx.t, el.get("k"), ctx.font(el, "title")
    img = scene_at(ctx, k, t, font)
    for name in ("lab", "four", "ch", "end"):
        u = (t - k[name]) / SLIDE
        if 0 <= u < 1:
            before = scene_at(ctx, k, k[name] - 1e-3, font)
            x = int(ctx.W * (1 - ease(u)))
            before[:, x:] = img[:, : ctx.W - x]
            cv2.line(before, (x, 0), (x, ctx.H), (255, 255, 255), 10)
            img = before
    ctx.canvas[:] = img


KINDS = {"rooks": rooks}
