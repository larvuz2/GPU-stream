"""The `noon` style's one kind, `fable`: the crow, the cut-open jar, the stones, and a camera of its own, all drawn from the time alone."""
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
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


NIGHT, NIGHT2, NIGHT3, FAR = rgb("#26203F"), rgb("#403868"), rgb("#5A5088"), rgb("#17132B")
CLAY, CLAY_D, CLAY_L, INSIDE = rgb("#C4532D"), rgb("#97381E"), rgb("#E07F4C"), rgb("#6B2A1E")
WATER, WATER_L, WATER_D, CREAM = rgb("#1FB5B8"), rgb("#B9F3EA"), rgb("#0E8C97"), rgb("#FFF1CF")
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
    return np.array(a[1:], float) + (np.array(b[1:], float) - np.array(a[1:], float)) * ease((t - a[0]) / (b[0] - a[0]))


# ---- the jar and its stones
IN = np.array([(905, 88), (940, 78), (985, 74), (1040, 86), (1100, 126), (1180, 174), (1280, 200), (1380, 197), (1460, 170), (1522, 128)], float)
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
            while y > 1000 and any(abs(x) + r * 0.95 * math.cos(a) > half(y + r * 0.95 * math.sin(a)) for a in (-.8, -.4, 0, .4, .8, 1.1)):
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
    a = np.sort(np.linspace(0, 2 * math.pi, 9, endpoint=False) + g.uniform(-.2, .2, 9))
    q = g.uniform(.9, 1.08, 9) * r
    return np.stack([np.cos(a) * q, np.sin(a) * q * .95], 1)


HEAP = []
for row, (n, x0) in enumerate([(4, -165), (3, -115), (2, -68), (1, -20)]):
    HEAP += [(x0 + k * 96, LEDGE - 44 - row * 80) for k in range(n)]
HEAP_ORDER = HEAP[::-1]


def level(t):
    y = float(LEVELS[0])
    for i, s in enumerate(LAND):
        u = t - s
        if u > 0:
            d = .45 if i < 3 else .3
            v = ease(u / d) + (.18 * math.sin(u * 16) * math.exp(-u * 6) if i < 3 else 0)
            y += (LEVELS[i + 1] - LEVELS[i]) * v
    return y


TILT = [(5.72, 0), (6.22, 5.2), (6.36, 4.4), (6.52, 0.6), (6.86, 6.6), (6.92, 6.4), (7.07, 0), (7.15, 1.0), (7.24, 0)]

# t, feet x, feet y, lean, head dx, head dy, head angle, beak open, wing spread, facing
POSE = [
    (0.0, -520, 925, 10, 170, -200, 4, .0, 1, 1), (.35, -230, 850, 6, 170, -205, 2, .7, 1, 1), (.6, -30, 860, 2, 170, -205, 5, 0, 1, 1),
    (1.0, 235, 955, -26, 95, -285, 0, .2, 1, 1), (1.2, 300, 1000, 14, 150, -215, 20, .1, .7, 1), (1.45, 300, 1000, -2, 110, -272, 0, .0, 0, 1),
    (1.75, 300, 1000, 8, 160, -250, 25, .3, 0, 1), (2.2, 315, 1000, 16, 195, -232, 48, 0, 0, 1), (3.35, 325, 1000, 18, 200, -228, 52, 0, 0, 1),
    (3.75, 385, 1000, 30, 235, -205, 75, 0, 0, 1), (4.12, 400, 1000, 40, 240, -70, 90, 0, 0, 1), (4.4, 400, 1000, 46, 240, 5, 90, .6, .0, 1),
    (4.6, 400, 1000, 46, 240, 12, 90, 0, 0, 1), (4.76, 405, 1000, 50, 235, 38, 90, .9, 0, 1), (4.95, 405, 1000, 50, 235, 42, 90, .1, 0, 1),
    (5.22, 360, 1000, 8, 170, -250, 20, .2, 0, 1), (5.5, 215, 1000, -4, 105, -262, 0, 0, 0, 1),
    (5.72, 222, 1000, 24, 160, -78, 0, 0, 0, 1), (6.22, 258, 1000, 36, 170, -72, -4, .1, .0, 1), (6.52, 222, 1000, 20, 160, -82, 0, .4, 0, 1),
    (6.86, 272, 1000, 40, 170, -66, -6, 0, .0, 1), (7.0, 240, 1000, 10, 150, -140, 0, .5, .4, 1), (7.16, 185, 1000, -22, 45, -285, -22, .8, .8, 1),
    (7.36, 260, 1000, 0, 100, -268, 10, 0, 0, 1),
    (7.5, 300, 1000, 14, 165, -190, 30, .3, 0, -1), (7.62, 300, 1000, 32, 205, -95, 45, .5, 0, -1), (7.7, 300, 1000, 20, 190, -190, 25, .45, 0, -1),
    (7.86, 380, 1000, 14, 190, -240, 25, .45, 0, 1), (8.0, 400, 1000, 26, 222, -200, 80, .45, 0, 1), (8.1, 400, 1000, 26, 222, -205, 80, .9, 0, 1),
    (8.35, 395, 1000, 22, 215, -215, 75, 0, 0, 1), (8.52, 380, 1000, 16, 195, -232, 62, 0, 0, 1),
    (8.66, 310, 1000, 14, 165, -190, 30, .3, 0, -1), (8.78, 300, 1000, 32, 205, -95, 45, .5, 0, -1), (8.86, 300, 1000, 20, 190, -190, 25, .45, 0, -1),
    (9.0, 380, 1000, 14, 190, -240, 25, .45, 0, 1), (9.1, 400, 1000, 26, 222, -200, 80, .45, 0, 1), (9.2, 400, 1000, 26, 222, -205, 80, .9, 0, 1),
    (9.38, 310, 1000, 14, 165, -190, 30, .3, 0, -1), (9.5, 300, 1000, 32, 205, -95, 45, .5, 0, -1), (9.58, 300, 1000, 20, 190, -190, 25, .45, 0, -1),
    (9.72, 380, 1000, 14, 190, -240, 25, .45, 0, 1), (9.83, 400, 1000, 26, 222, -200, 80, .45, 0, 1), (9.93, 400, 1000, 26, 222, -205, 80, .9, 0, 1),
    (10.3, 395, 1000, 20, 210, -222, 70, 0, 0, 1), (10.7, 400, 1000, 26, 222, -200, 80, .7, 0, 1), (12.75, 400, 1000, 26, 222, -200, 80, .7, 0, 1),
    (13.05, 385, 1000, 10, 170, -262, 45, .5, .5, 1), (13.4, 385, 1000, 18, 195, -240, 50, 0, 0, 1), (13.75, 392, 1000, 34, 205, -128, 66, .25, 0, 1),
    (13.9, 392, 1000, 34, 205, -136, 66, .05, 0, 1), (14.02, 392, 1000, 34, 205, -124, 66, .3, 0, 1), (14.15, 392, 1000, 34, 205, -128, 66, .05, 0, 1),
    (14.45, 378, 1000, -8, 105, -285, -36, .15, 0, 1), (14.62, 378, 1000, -8, 105, -288, -38, .0, 0, 1), (14.95, 378, 1000, 0, 118, -270, 0, 0, 0, 1),
]
CAM = [
    (0, 1.12, -450, 800), (.6, 1.12, 40, 770), (1.15, 1.0, 420, 1000), (1.9, .98, 455, 1050), (2.6, 1.13, 505, 1075), (3.35, 1.17, 515, 1080),
    (3.9, 1.05, 520, 1060), (4.7, 1.12, 540, 1070), (5.4, 1.0, 455, 1050), (7.1, 1.03, 450, 1050), (7.5, 1.0, 400, 1050), (8.05, 1.08, 470, 1100),
    (8.6, 1.02, 415, 1100), (9.2, 1.08, 450, 1110), (10.25, 1.1, 480, 1110), (10.9, 1.14, 540, 1115), (12.3, 1.14, 550, 1095), (12.95, 1.24, 560, 1010),
    (13.6, 1.16, 500, 960), (15.1, 1.24, 505, 945),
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
            p = np.stack([q[:, 0] * c - q[:, 1] * s + px, q[:, 0] * s + q[:, 1] * c + py], 1)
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
        cv2.polylines(self.img, [np.int32(np.round(self.at(p) * 16))], False, color, max(1, int(round(w * self.z))), cv2.LINE_AA, 4)

    def shadow(self, polys, dx=16, dy=20, dark=.32):
        h, w = self.img.shape[:2]
        m = np.zeros((h // 4, w // 4), np.uint8)
        for p in polys:
            cv2.fillPoly(m, [np.int32(np.round((self.at(p) + (dx, dy)) * 4))], 255, cv2.LINE_AA, 4)
        x, y, bw, bh = cv2.boundingRect(m)
        if not bw:
            return
        x, y, x1, y1 = max(0, x - 6), max(0, y - 6), min(w // 4, x + bw + 6), min(h // 4, y + bh + 6)
        m = cv2.resize(cv2.GaussianBlur(m[y:y1, x:x1], (0, 0), 2.6), None, fx=4, fy=4, interpolation=cv2.INTER_LINEAR)
        roi = self.img[y * 4:y1 * 4, x * 4:x1 * 4]
        k = 1 - m[..., None].astype(np.float32) / 255 * dark * np.array([.8, .95, .9], np.float32)
        roi[:] = (roi * k).astype(np.uint8)


def smooth(p, n=8):
    return core.catmull_rom(np.asarray(p, float), n, closed=True)


def beyond(pen, wx):
    """Sky, sun, and dunes, each layer drifting at its own share of the camera."""
    img, (H, W) = pen.img, pen.img.shape[:2]
    k = np.linspace(0, 1, H)[:, None] ** .8
    img[:] = (np.array(rgb("#F9BE62")) * (1 - k) + np.array(rgb("#FFE3AE")) * k).astype(np.uint8)[:, None]
    lift = (pen.w[1] - 1050) * -.35
    sx = 780 - (wx - 470) * .12
    for r, c in ((330, "#FBCB7B"), (255, "#FDD78F"), (185, "#FFF0C6")):
        cv2.circle(img, (int(sx), int(720 + lift)), r, rgb(c), -1, cv2.LINE_AA)
    x = np.arange(-20, W + 40, 20)
    for share, y0, amp, wave, c in ((.22, 1050, 60, 520, "#F0A65A"), (.4, 1180, 75, 700, "#E58C48"), (.62, 1330, 60, 880, "#D9743A")):
        u = (x + wx * share) / wave * 2 * math.pi
        y = y0 + lift * (1 + share) - amp * (np.sin(u) * .6 + np.abs(np.sin(u * .5 + share * 9)) * .8)
        top = np.stack([x, y], 1)
        pen.fill(np.vstack([top - (0, 7), [(W + 40, H), (-20, H)]]), rgb("#FFDDA6"), 1)
        pen.fill(np.vstack([top, [(W + 40, H), (-20, H)]]), rgb(c), 1)


def ground(pen):
    x = np.linspace(-1500, 1700, 80)
    y = 1545 + 12 * np.sin(x / 170)
    pen.fill(np.vstack([np.stack([x, y - 7], 1), [(1700, 2600), (-1500, 2600)]]), CREAM)
    pen.fill(np.vstack([np.stack([x, y], 1), [(1700, 2600), (-1500, 2600)]]), rgb("#EFB465"))
    y = 1700 + 22 * np.sin(x / 210 + 1)
    pen.fill(np.vstack([np.stack([x, y], 1), [(1700, 2600), (-1500, 2600)]]), rgb("#E39C4E"))
    ledge = np.array([(-300, 1600), (-285, 1330), (-225, 1240), (-235, 1040), (-190, 1002), (90, 996), (470, 1000), (478, 1030), (420, 1085), (395, 1190), (352, 1290), (362, 1440), (330, 1600)], float)
    pen.shadow([ledge], 22, 14)
    pen.fill(ledge, rgb("#8E3E2C"))
    pen.fill([(-235, 1040), (-190, 1002), (90, 996), (470, 1000), (478, 1030), (200, 1046), (-60, 1038)], rgb("#C9704A"))
    for q in ([(-225, 1240), (60, 1215), (352, 1290), (120, 1262)], [(-285, 1330), (-90, 1370), (362, 1440), (-20, 1420)], [(-235, 1130), (20, 1150), (395, 1130), (60, 1178)]):
        pen.fill(q, rgb("#74301F"))


def stone(pen, i, x, y, r, turn=0.0):
    p, c = shape(i, r), STONES[i % len(STONES)]
    k, s = math.cos(turn), math.sin(turn)
    q = np.stack([p[:, 0] * k - p[:, 1] * s + x, p[:, 0] * s + p[:, 1] * k + y], 1)
    pen.fill(q, tuple(int(v * .66) for v in c))
    pen.fill((q - (x, y)) * .86 + (x - r * .07, y - r * .1), c)
    pen.fill((q[:4] - (x, y)) * .5 + (x - r * .22, y - r * .32), tuple(min(255, int(v * 1.12)) for v in c))


def jar_back(pen, t, lvl, slosh):
    ys = np.linspace(905, 1522, 90)
    h = half(ys)
    wall = np.interp(ys, [905, 1000, 1400, 1522], [30, 30, 34, 26])
    inner = np.vstack([np.stack([JX - h, ys], 1), np.stack([JX + h, ys], 1)[::-1]])
    outer = np.vstack([np.stack([JX - h - wall, ys], 1), [(JX - 146, BASE), (JX + 146, BASE)], np.stack([JX + h + wall, ys], 1)[::-1]])
    a = np.linspace(-1.75, 1.35, 26)
    ring = np.vstack([np.stack([JX + 118 + 92 * np.cos(a), 1042 + 82 * np.sin(a)], 1), np.stack([JX + 112 + 56 * np.cos(a), 1042 + 48 * np.sin(a)], 1)[::-1]])
    pen.shadow([outer, ring], 26, 12)
    pen.fill(ring, CLAY_D)
    pen.fill(outer, CLAY)
    m = ys < 1535
    pen.fill(np.vstack([np.stack([JX - h - wall, ys], 1)[m], np.stack([JX - h - wall + 11, ys], 1)[m][::-1]]), CLAY_L)
    pen.fill(inner, INSIDE)
    pen.fill(np.vstack([np.stack([JX - h, ys], 1), np.stack([JX - h + 16, ys + 3], 1)[::-1]]), rgb("#4C1A14"))
    # The water, its top moving
    x = np.linspace(-1, 1, 41)
    hw = half(lvl)
    hit = [(t - s) for s in LAND if 0 < t - s < 1.2]
    wave = 2.5 * np.sin(x * 5 + t * 5) + slosh * x * hw
    for u in hit[-3:]:
        wave = wave + 15 * math.exp(-u * 4) * np.cos(np.abs(x) * 8 - u * 22)
    if 13.7 < t < 14.9:
        wave = wave + 7 * math.exp(-max(0, t - 14.15) * 4) * np.cos(np.abs(x) * 9 - t * 26)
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
            q = ease((u - FALL) / (.34 if i < 3 else .2))
            x_, y_ = JX + 10 + (rx - 10) * q, hitw + (ry - hitw) * q
            sway = q
        stone(pen, i, x_, y_, r, (1 - sway) * 2.2 + i)
    pen.fill(body, WATER, alpha=.3)
    pen.line(top, 9, WATER_L)
    # Chalk marks: where the water stood before each stone
    for i in [0, 1, 2, 3] + list(range(5, N, 2)):
        if i < N and t > LAND[i] + .25:
            y = LEVELS[i]
            w = half(y)
            pen.line([(JX + w - 50 * ease((t - LAND[i] - .25) / .15), y), (JX + w - 4, y)], 6, CREAM)
    for k in range(3):
        g = (t * .5 + k * .37) % 1
        gx = -.6 + 1.0 * ((k * .41 + .2) % 1)
        gy = lvl + 28 + 16 * k
        if gy < 1500:
            pen.line([(JX + gx * hw, gy), (JX + gx * hw + 46 * math.sin(g * math.pi), gy)], 6, WATER_L)


def jar_front(pen):
    for s in (-1, 1):
        lip = smooth([(JX + s * 88, 902), (JX + s * 128, 898), (JX + s * 142, 920), (JX + s * 128, 944), (JX + s * 96, 948), (JX + s * 78, 930)], 6)
        pen.fill(lip, CLAY_D)
        pen.fill((lip - (JX + s * 110, 922)) * (.86, .62) + (JX + s * 110, 916), CLAY_L)


def splashes(pen, t):
    for k, t0 in enumerate((2.38, 2.72, 3.05)):
        u = (t - t0) / .4
        if 0 < u < 1:
            r, a = 62 * math.sin(u * math.pi), np.arange(8) * math.pi / 4 + u * .5
            q = np.where(np.arange(8) % 2 == 0, r, r * .2)
            pen.fill(np.stack([(585, 700, 635)[k] + q * np.cos(a), (1452, 1476, 1446)[k] + q * np.sin(a)], 1), CREAM)
    for i, s in enumerate(LAND):
        u = t - s
        if 0 < u < .55:
            g = np.random.default_rng(i)
            for _ in range(12 if i < 3 else 6):
                vx, vy, r = g.uniform(-230, 230), g.uniform(-760, -320), g.uniform(6, 13)
                x, y = vx * u, LEVELS[i] + vy * u + 2100 * u * u
                if y < LEVELS[i + 1] and abs(x) < half(y) - 10:
                    pen.dot(JX + x, y, r * (1 - u), WATER_L)
    if t > 14.2:
        for k in range(5):
            u = t - 14.2 - k * .11
            if 0 < u < .5:
                pen.dot(600 - k * 14, 790 + 60 * u + 900 * u * u, 8, WATER, 11)


def state(t):
    p = track(t, POSE)
    if t > 1.3 and not 5.6 < t < 7.0:
        # Feet that travel leave the rock: a hop, not a slide
        p[1] -= min(22, .07 * abs(track(t + .02, POSE)[0] - track(t - .02, POSE)[0]) / .04)
    if LAND[3] - .3 < t < LAND[-1] - .1:
        b = .5 - .5 * math.cos((t - LAND[3] + FALL) / (LAND[4] - LAND[3]) * 2 * math.pi)
        p[3] -= 10 * b
        p[4] -= 34 * b
        p[5] -= 14 * b
    return p



def crow(pen, t, p, carry=None):
    fx, fy, lean, hx, hy, hang, gape, spread, face = p
    L, s = math.radians(lean), face
    c, n = math.cos(L), math.sin(L)

    def B(q):
        """Body points, leaned about the hip, to the world."""
        q = np.asarray(q, float) - (0, -80)
        return np.stack([fx + s * (q[:, 0] * c - q[:, 1] * n), fy - 80 + q[:, 0] * n + q[:, 1] * c], 1)

    a = math.radians(hang)
    ca, sa = math.cos(a), math.sin(a)

    def Hd(q):
        q = np.asarray(q, float)
        return np.stack([fx + s * (hx + q[:, 0] * ca - q[:, 1] * sa), fy + hy + q[:, 0] * sa + q[:, 1] * ca], 1)

    air = fy < LEDGE - 25
    math.sin(t * 2 * math.pi * 2.9 + 1.3)

    def wing(dx, phase, color, lines):
        up = math.sin(t * 2 * math.pi * 2.9 + 1.3 + phase)
        up = up * .95 + .25
        g = [(0, -34), (90, -58), (200, -60), (320, -30), (352, 2), (300, 22), (330, 62), (268, 66), (292, 112), (226, 104), (236, 156), (160, 134), (150, 178), (80, 140), (0, 120)]
        k = .35 + .65 * spread
        root = np.array([dx, -168.0])
        q = [root + (-.30 * u * k - v * .92 + 30, -u * up * k + v * .16) for u, v in g]
        pen.fill(B(q), color)
        if lines:
            for i in (5, 7, 9, 11):
                pen.line(B([root + (-.1 * 60 * k + 0, -60 * up * k), q[i]]), 5, NIGHT3)

    body = smooth([(-128, -112), (-40, -186), (50, -218), (112, -172), (96, -110), (30, -66), (-60, -66)])
    tail = [(-80, -140), (-262, -86), (-240, -68), (-268, -50), (-236, -40), (-246, -16), (-80, -76)]
    if not air:
        pen.shadow([B(body), B(tail)], 12, 16, .26)
    if spread > .15:
        wing(30, .25, FAR, False)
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
    mid = (sh + hd) / 2 * .55 + out * .45 if hy < -150 else (sh + hd) / 2 + (0, -26)
    for u in np.linspace(0, 1, 16):
        q = sh * (1 - u) ** 2 + 2 * mid * u * (1 - u) + hd * u * u
        pen.dot(*q, 66 - 18 * u, NIGHT)
    pen.fill(B(body), NIGHT)
    # Head
    if gape > .02:
        pen.fill(Hd([(20, 0), (100, 6), (30, 22)]), rgb("#8F2A22"))
    g = gape * .42
    low = np.array([(24, 4), (70, 10), (116, 14), (64, 32), (20, 34)], float) - (24, 4)
    low = np.stack([low[:, 0] * math.cos(g) - low[:, 1] * math.sin(g), low[:, 0] * math.sin(g) + low[:, 1] * math.cos(g)], 1) + (24, 4)
    pen.fill(Hd(low), BEAK_D)
    if carry is not None:
        x, y = Hd([(112, 24)])[0]
        stone(pen, carry, x, y, 46, carry)
    pen.fill(Hd(core.catmull_rom([(24, -28), (76, -24), (120, -2), (136, 22), (112, 13), (60, 11), (22, 12)], 6)), BEAK)
    pen.fill(Hd(smooth([(-52, 6), (-36, -40), (8, -54), (44, -32), (50, 4), (30, 38), (-16, 46)])), NIGHT)
    pen.fill(Hd([(-20, -46), (-62, -62), (-40, -34), (-78, -34), (-46, -14)]), NIGHT)
    shut = 14.3 < t < 14.85 or abs(t - 3.05) < .06 or abs(t - 8.6) < .05 or (5.95 < t < 6.4) or (6.7 < t < 6.95)
    ex, ey = 14, -12
    if shut:
        up = -1 if t > 14 else 1
        pen.line(Hd([(ex - 14, ey - 13), (ex + 12, ey), (ex - 14, ey + 13)]) if 5.9 < t < 7 else Hd([(ex - 15, ey + 2), (ex, ey + 9 * up), (ex + 15, ey + 2)]), 7, CREAM)
    else:
        e = Hd([(ex, ey)])[0]
        pen.dot(*e, 19, CREAM)
        e = Hd([(ex + 6, ey + 2)])[0]
        pen.dot(*e, 10, FAR)
        pen.dot(e[0] - 3, e[1] - 4, 3.5, CREAM)
    # Near wing
    if spread > .15:
        wing(20, 0, NIGHT2, True)
    else:
        fold = [(74, -178), (40, -200), (-50, -172), (-150, -112), (-214, -66), (-160, -76), (-176, -46), (-116, -66), (-120, -38), (-62, -66), (-50, -44), (10, -84), (66, -130)]
        pen.fill(B(fold), NIGHT2)
        for q in ([(40, -160), (-60, -118), (-150, -80)], [(44, -136), (-30, -98), (-108, -66)]):
            pen.line(B(q), 5, NIGHT3)


def dust(pen, t, t0, x, y, n=8):
    u = t - t0
    if 0 < u < .5:
        g = np.random.default_rng(int(t0 * 100))
        for i in range(n):
            d = g.uniform(40, 170) * (1 if i % 2 else -1)
            pen.dot(x + d * ease(u * 2), y - g.uniform(8, 60) * u * 2, g.uniform(12, 24) * (1 - u * 2), CREAM)


def sounds(el, scene):
    F = scene.fps
    ev = [("whoosh", 0.05, 16, .7), ("whoosh", .4, 14, .55), ("slap", 1.2, 0, .6), ("slide", 3.85, 10, .5), ("type", 4.58, 2, .5), ("type", 4.93, 2, .5),
          ("slide", 5.8, 14, .7), ("slide", 6.55, 9, .7), ("slap", 7.07, 0, 1.0), ("slide", 13.0, 10, .35), ("pop", 13.8, 0, .7), ("pop", 14.04, 0, .5)]
    ev += [("type", p, 2, .45) for p in PICK]
    ev += [("pop", s, 0, 1.0 if i < 3 else .55) for i, s in enumerate(LAND)]
    return [SoundEvent(a, int(round(b * F)), c, d) for a, b, c, d in ev]


@kind(arrive="none", sound="none", moves=True, layer=-50, events=sounds)
def fable(ctx, el):
    """The whole story: crow, ledge, jar, stones, and water, by the clock."""
    t = ctx.t
    img = np.empty((ctx.H, ctx.W, 3), np.uint8)
    z, wx, wy = track(t, CAM)
    j = 0.0
    for s, a in [(1.2, 7), (7.07, 16)] + [(q, 6) for q in LAND[:3]] + [(q, 3) for q in LAND[3:]]:
        if 0 <= t - s < .3:
            j += a * math.exp(-(t - s) * 12) * math.cos((t - s) * 60)
    pen = Pen(img, z, wx, wy, (0, j))
    beyond(pen, wx)
    ground(pen)
    used = sum(t >= p for p in PICK)
    if t > LAND[3] - .3:
        used = 3 + int((t - LAND[3] + .3) / (LAND[-1] - LAND[3]) * (len(HEAP) - 2))
    for i, (x, y) in list(enumerate(HEAP_ORDER))[::-1]:
        if i >= used:
            stone(pen, i, x, y, 48, i)
    tilt = math.radians(float(track(t, TILT)[0]))
    pen.rot = (tilt, JX + 146, BASE) if tilt else None
    jar_back(pen, t, level(t), -tilt + .09 * math.sin((t - 7.07) * 15) * math.exp(-(t - 7.07) * 3) * (t > 7.07))
    splashes(pen, t)
    pen.rot = None
    p = state(t)
    held = next((i for i in range(3) if PICK[i] <= t < LAND[i] - FALL), None)
    crow(pen, t, p, held)
    pen.rot = (tilt, JX + 146, BASE) if tilt else None
    jar_front(pen)
    pen.rot = None
    dust(pen, t, 1.2, 300, LEDGE)
    dust(pen, t, 7.07, 500, BASE - 5, 10)
    ctx.canvas[:] = img


KINDS = {"fable": fable}
