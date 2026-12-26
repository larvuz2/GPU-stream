"""The crow and the jar as one linocut stage: a posed crow, a jar cut open, stones that push the water up."""
from __future__ import annotations
import math
from functools import lru_cache
import cv2
import numpy as np
from motionkit.elements import Ctx, Element, kind

LEAD = 4 / 30
W, H, TOP = 1080, 1920, 640


def rgb(h):
    return tuple(int(h[i:i + 2], 16) for i in (1, 3, 5))


INK, CREAM = rgb("#1B1620"), rgb("#F6E8CB")
SKY, DUNE1, DUNE2, GROUND, GROUND2 = map(rgb, ("#F2A93B", "#E8902F", "#D9742A", "#8E3B22", "#6E2A1C"))
CLAY, CLAYD, INSIDE, INSIDE2 = map(rgb, ("#BE3A1E", "#8F2714", "#FBD79A", "#F0BF76"))
WATER, WATERL, COOL, SUN = map(rgb, ("#0E8FA5", "#8FDCDD", "#9ED9D3", "#D9431F"))
STONES = [rgb(c) for c in ("#4A4453", "#6B6272", "#3A3542", "#857B86")]
ASH = rgb("#6A6078")


def clamp(x, a=0.0, b=1.0):
    return max(a, min(b, x))


def ss(x):
    x = clamp(x)
    return x * x * (3 - 2 * x)


def keys(table, t):
    """The row of `table` (time first) at `t`, eased between rows."""
    if t <= table[0][0]:
        return table[0][1:]
    for a, b in zip(table, table[1:]):
        if t < b[0]:
            u = ss((t - a[0]) / (b[0] - a[0]))
            return tuple(p + (q - p) * u for p, q in zip(a[1:], b[1:]))
    return table[-1][1:]


CAM = [(1.6, 540, 1230, 1.0), (2.6, 590, 1185, 1.2), (3.5, 592, 1187, 1.22), (4.1, 590, 1155, 1.2), (5.0, 595, 1165, 1.25),
       (5.6, 540, 1230, 1.0), (7.3, 540, 1225, 1.02), (8.2, 575, 1200, 1.14), (10.4, 580, 1195, 1.17),
       (11.2, 610, 1192, 1.29), (13.0, 615, 1190, 1.33), (13.6, 575, 1195, 1.12), (15.8, 540, 1215, 1.04)]
# time, head x, head y (from the feet), beak angle, lean, mouth
HEAD = [(-0.2, 130, -300, 5, 14, 0),
        (0.75, 120, -330, 12, 8, 0),
        (1.15, 90, -375, 5, 4, 0),
        (1.4, 100, -405, 0, 0, 0),
        (1.75, 130, -395, 28, 4, 0),
        (2.4, 210, -385, 52, 12, 0),
        (3.3, 215, -380, 55, 12, 0),
        (3.65, 120, -410, 20, 0, 0.2),
        (4.0, 287, -345, 84, 22, 0),
        (4.6, 297, -300, 88, 27, 0.3),
        (4.95, 299, -292, 89, 28, 0.7),
        (5.4, 60, -400, 0, -4, 0),
        (5.8, 38, -300, 12, 2, 0),
        (6.5, 78, -296, 12, 16, 0),
        (6.8, 80, -294, 14, 17, 0),
        (7.05, 30, -380, -8, -10, 0.7),
        (7.45, 16, -170, 62, 20, 0.5),
        (7.6, 16, -160, 62, 20, 0.1),
        (7.82, 100, -400, 45, 10, 0.1),
        (8.05, 225, -410, 56, 10, 0.1),
        (8.2, 225, -405, 58, 10, 0.1),
        (8.27, 225, -410, 56, 10, 0.8),
        (8.62, 210, -405, 60, 10, 0),
        (8.84, 110, -395, 50, 12, 0.1),
        (9.0, 16, -160, 62, 20, 0.3),
        (9.12, 105, -385, 48, 12, 0.1),
        (9.25, 225, -405, 58, 10, 0.1),
        (9.33, 225, -408, 56, 10, 0.8),
        (9.52, 120, -395, 50, 12, 0.2),
        (9.7, 16, -160, 62, 20, 0.3),
        (9.86, 105, -385, 48, 12, 0.1),
        (9.98, 225, -405, 58, 10, 0.1),
        (10.05, 225, -408, 56, 10, 0.8),
        (10.5, 215, -378, 36, 10, 0.3),
        (12.9, 215, -378, 36, 10, 0.3),
        (13.2, 120, -425, 20, 2, 0),
        (13.55, 287, -350, 84, 22, 0.2),
        (13.8, 295, -298, 87, 27, 0.3),
        (14.35, 295, -300, 87, 27, 0.2),
        (14.75, 70, -420, -42, -5, 0.1),
        (15.3, 74, -424, -38, -5, 0),
        (15.7, 95, -410, -5, 0, 0)]
HITS = [8.45, 9.52, 10.24, 10.75, 11.1, 11.45, 11.75, 12.0, 12.2, 12.38, 12.54, 12.68, 12.82]
CARRY = [(7.55, 8.24), (9.0, 9.3), (9.7, 10.02)]
PROFILE = [(905, 84), (965, 74), (1010, 80), (1060, 112), (1130, 158), (1220, 182), (1310, 178), (1400, 146), (1462, 112)]
JX, BASE = 640, 1492


def half(y):
    return float(np.interp(y, [p[0] for p in PROFILE], [p[1] for p in PROFILE]))


@lru_cache(1)
def smooth_profile():
    ys = np.arange(905, 1463, 6.0)
    raw = np.array([half(y) for y in ys])
    pad = np.pad(raw, 6, mode="edge")
    return ys, np.convolve(pad, np.ones(13) / 13, "valid")


def hw(y):
    ys, ws = smooth_profile()
    return float(np.interp(y, ys, ws))


@lru_cache(1)
def pile():
    """Where each stone rests: dropped one at a time to the lowest free spot between the walls."""
    r = np.random.default_rng(5)
    out = []
    for _i in range(len(HITS)):
        rad = float(r.uniform(44, 56))
        best = None
        for x in np.linspace(-150, 150, 61):
            y = 1462 - rad * .86
            while y > 1000 and (abs(x) + rad * .93 > hw(y) or any(math.hypot(x - a, y - b) < (rad + c) * .9 for a, b, c in out)):
                y -= 4
            if best is None or y > best[1]:
                best = (float(x), y)
        out.append((best[0], best[1], rad))
    return out


@lru_cache(1)
def area():
    ys = np.arange(1462, 904, -1.0)
    return ys, np.cumsum([2 * hw(y) for y in ys])


def level(t):
    """The water's height: its own area never changes, each stone under it adds its own."""
    ys, a = area()
    w0 = float(np.interp(1462 - 78, ys[::-1], a[::-1]))
    full = float(np.interp(992, ys[::-1], a[::-1]))
    st = pile()
    tot = sum(s[2] ** 2 for s in st)
    k = sum(s[2] ** 2 * ss((t - h) / .3) for s, h in zip(st, HITS)) / tot
    return float(np.interp(w0 + (full - w0) * k, a, ys)) + 10 * ss((t - 13.9) / .5)


def spline(pts, n=8, closed=True):
    p = np.asarray(pts, float)
    m = len(p)
    out = []
    for i in range(m if closed else m - 1):
        g = (lambda j: p[j % m]) if closed else (lambda j: p[max(0, min(m - 1, j))])
        a, b, c, d = g(i - 1), g(i), g(i + 1), g(i + 2)
        for u in np.arange(n) / n:
            out.append(.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (3 * b - a - 3 * c + d) * u ** 3))
    if not closed:
        out.append(p[-1])
    return np.array(out)


def rot(deg, about=(0, 0), move=(0, 0)):
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    ax, ay = about
    return np.array([[c, -s, ax - c * ax + s * ay + move[0]], [s, c, ay - s * ax - c * ay + move[1]], [0, 0, 1]])


class Pen:
    """Draws world shapes on an image through a camera and a local turn."""

    def __init__(self, img, cam):
        self.img, self.cam, self.m = img, cam, cam

    def at(self, *mats):
        self.m = self.cam
        for x in mats:
            self.m = self.m @ x
        return self

    def tf(self, pts):
        p = np.asarray(pts, float)
        return p @ self.m[:2, :2].T + self.m[:2, 2]

    def fill(self, pts, col, img=None):
        cv2.fillPoly(self.img if img is None else img, [np.round(self.tf(pts) * 16).astype(np.int32)], col, cv2.LINE_AA, 4)

    def line(self, pts, w0, col, w1=None):
        """A cut stroke, `w0` wide at its start and `w1` at its end."""
        p = np.asarray(pts, float)
        d = np.gradient(p, axis=0)
        n = np.stack([-d[:, 1], d[:, 0]], 1) / (np.linalg.norm(d, axis=1)[:, None] + 1e-6)
        w = np.linspace(w0, w0 if w1 is None else w1, len(p))[:, None] / 2
        self.fill(np.concatenate([p + n * w, (p - n * w)[::-1]]), col)

    def disc(self, x, y, r, col, ry=None):
        a = np.linspace(0, 2 * math.pi, 40, endpoint=False)
        self.fill(np.stack([x + r * np.cos(a), y + (ry or r) * np.sin(a)], 1), col)


def camera(t):
    x, y, z = keys(CAM, t)
    return np.array([[z, 0, 540 - z * x], [0, z, 1235 - z * y], [0, 0, 1]])


def jar_turn(t):
    """The jar's lean: shoved up to the word `heavy`, then dropped back with a rock."""
    if t < 5.9 or t > 8:
        return np.eye(3), 0.0
    if t < 6.85:
        a = 6.5 * ss((t - 5.9) / .6) + (.35 * math.sin(t * 60) if t > 6.35 else 0)
    elif t < 7.0:
        a = 6.5 * (1 - ((t - 6.85) / .15) ** 2)
    else:
        a = -2.2 * math.exp(-(t - 7) * 5) * math.sin((t - 7) * 20)
    return rot(a, (JX + 105, BASE) if a > 0 else (JX - 105, BASE)), a


def stone_shape(i, r):
    g = np.random.default_rng(40 + i)
    a = np.linspace(0, 2 * math.pi, 9, endpoint=False)
    q = r * g.uniform(.88, 1.08, 9)
    return spline(np.stack([q * np.cos(a), q * .9 * np.sin(a)], 1), 5)


def stone(p, i, x, y, r, turn=0, *base):
    p.at(*base, rot(turn, move=(x, y)))
    s = stone_shape(i, r)
    p.fill(s, STONES[i % 4])
    p.line(spline([(-r * .5, -r * .35), (-r * .1, -r * .58), (r * .38, -r * .45)], 6, False), 5, CREAM, 2)
    p.line(spline([(-r * .55, -r * .05), (-r * .45, r * .2)], 4, False), 4, CREAM, 1)


def crow_state(t):
    hx, hy, a, lean, mouth = keys(HEAD, t)
    u = clamp((t + LEAD) / 1.13)
    e = 1 - (1 - u) ** 2
    fx, fy = 115 + 220 * e, 1135 + 55 * u ** 2 - 40 * math.sin(math.pi * u)
    fly = 1 - ss((t - .95) / .25)
    if 4.4 < t < 5.0:
        hy += 5 * math.sin(t * 50)
        fy -= 14 * ss((t - 4.4) / .2) * (1 - ss((t - 4.85) / .15))
    if 13.8 < t < 14.35:
        hy += 7 * math.sin((t - 13.8) * 22)
    if 10.5 < t < 12.95:
        nod = max((math.exp(-((t - h + .2) / .07) ** 2) for h in HITS[3:]))
        hy += 34 * nod
        mouth = .2 + .7 * nod
    hy += 3 * math.sin(t * 3.1)
    return fx, fy, hx, hy, a, lean, mouth, fly


def tip_of(t):
    fx, fy, hx, hy, a, *_ = crow_state(t)
    r = math.radians(a)
    return fx + hx + 150 * math.cos(r) - 14 * math.sin(r), fy + hy + 150 * math.sin(r) + 14 * math.cos(r)


def crow_wing(p, B, t, fly, near):
    if fly > .02:
        f = math.cos((t + LEAD) * 2 * math.pi * 3.3)
        up = (12 + 52 * f) * fly - 34 * (1 - fly) + (0 if near else 16 * fly)
        L = 300 * fly + 215 * (1 - fly)
        M = rot(up, (38, -238))

        def g(u, v):
            return 38 - u * L, -238 + v * (.6 + .4 * fly) - 30 * math.sin(u * 2.6) * fly
        edge = [g(-.08, 12), g(.2, -22), g(.6, -26), g(1.0, -4)]
        for k in range(6):
            q = 1.0 - k * .15
            edge += [g(q + .1 - k * .02, 40 + k * 15), g(q - .07, 26 + k * 13)]
        edge.append(g(.0, 92))
        p.at(B, M)
        p.fill(spline(edge, 4), INK if near else rgb("#352D40"))
        if near:
            for k in range(6):
                q = .92 - k * .15
                p.line([g(q, 4), g(q - .01, 46 + k * 11)], 7, ASH, 2)
    elif near:
        p.at(B)
        p.fill(spline([(62, -262), (72, -190), (20, -118), (-90, -52), (-215, -8), (-150, -90), (-70, -190), (0, -262)], 8), INK)
        for k in range(4):
            p.line(spline([(48 - k * 26, -205 + k * 6), (4 - k * 30, -128 + k * 14), (-80 - k * 28, -70 + k * 14)], 8, False), 7, ASH, 1.5)
        for k in range(4):
            for j in range(3):
                x, y = 34 - k * 21 - j * 12, -238 + j * 20 + k * 5
                p.line(spline([(x, y), (x - 9, y + 11), (x - 20, y + 8)], 4, False), 4.5, ASH, 2)


def crow_body(p, t):
    fx, fy, hx, hy, a, lean, mouth, fly = crow_state(t)
    F = rot(0, move=(fx, fy))
    B = F @ rot(lean - 16 * fly * 0 + 0, (0, -60))
    crow_wing(p, B, t, fly, False)
    p.at(F)
    for dx in (-22, 26):
        if fly > .3:
            p.line([(dx - 10, -90), (dx - 60, -40), (dx - 90, -44)], 13, INK, 8)
        else:
            p.line([(dx - 6, -90), (dx - 12, -42), (dx, 0)], 14, INK, 11)
            for q in ((34, 4), (24, 9), (-22, 5)):
                p.line([(dx, -4), (dx + q[0], q[1])], 10, INK, 4)
    p.at(B)
    p.fill(spline([(-262, 30), (-236, -14), (-120, -120), (-30, -235), (50, -290), (112, -235), (118, -160), (70, -82), (-20, -58),
                   (-110, -46), (-196, 28), (-228, 34)], 8), INK)
    for k in range(3):
        p.line([(-150 - 10 * k, -58 + k * 20), (-232 + k * 6, 14 + k * 9)], 5, ASH, 2)
    crow_wing(p, B, t, fly, True)
    p.at(B)
    for k in range(5):
        x, y = 92 - k * 15, -176 + k * 17
        p.line(spline([(x, y), (x - 8, y + 13), (x - 20, y + 14)], 4, False), 4.5, ASH, 2)


def crow_head(p, t):
    fx, fy, hx, hy, a, lean, mouth, fly = crow_state(t)
    B = rot(lean, (0, -60), (fx, fy))
    S = (B @ np.array([44, -222, 1]))[:2]
    Q = np.array([fx + hx, fy + hy])
    d = Q - S
    mid = S + d * .5 + np.array([-d[1], d[0]]) / (np.linalg.norm(d) + 1) * -26 * (1 if a > 30 else .4)
    u = np.linspace(0, 1, 16)[:, None]
    c = (1 - u) ** 2 * S + 2 * u * (1 - u) * mid + u ** 2 * Q
    p.at()
    p.line(c, 136, INK, 96)
    gd = np.gradient(c, axis=0)
    gd /= np.linalg.norm(gd, axis=1)[:, None]
    ns = np.stack([-gd[:, 1], gd[:, 0]], 1)
    for k, i in enumerate((4, 6, 8, 10)):
        e = c[i] + ns[i] * (52 - k * 4)
        p.fill([e - gd[i] * 16, e + ns[i] * 16 - gd[i] * 24, e + gd[i] * 16 - ns[i] * 4], INK)
        for o in (-20, 6, 30):
            q = c[i] + ns[i] * o
            p.line([q, q - gd[i] * 17 + ns[i] * 4], 5, ASH, 2)
    Hm = rot(a, move=tuple(Q))
    p.at(Hm, rot(mouth * 15, (30, 12)))
    p.fill(spline([(26, 6), (80, 10), (140, 15), (90, 31), (30, 38)], 6), rgb("#3B3346"))
    p.at(Hm, rot(-mouth * 9, (30, 0)))
    p.fill(spline([(24, -34), (78, -26), (126, -6), (152, 16), (110, 13), (30, 15)], 6), rgb("#3B3346"))
    p.line(spline([(50, -17), (88, -11), (120, 0)], 6, False), 6, ASH, 2)
    p.at(Hm)
    p.fill(spline([(56, -8), (38, -42), (0, -56), (-42, -42), (-60, 0), (-42, 44), (4, 52), (44, 32)], 8), INK)
    blink = any(abs(t - b) < .06 for b in (1.9, 5.3, 9.6)) or 13.85 < t < 15.1
    if blink:
        p.line(spline([(2, -8), (16, 0), (32, -8)], 6, False), 6, CREAM, 6)
    else:
        p.disc(17, -10, 17, CREAM)
        p.disc(20, -9, 9, INK)
        p.disc(23, -13, 3, CREAM)


def tale_frame(t):
    cam = camera(t)
    img = np.empty((H, W, 3), np.uint8)
    img[:] = SKY
    p = Pen(img, cam)
    cool = ss((t - 13.78) / .9)
    if cool > 0:
        p.disc(JX, 1000, 1500 * cool, COOL)
    # carved sky strokes
    g = np.random.default_rng(3)
    for k in range(34):
        x, y, l = g.uniform(-60, 1140), g.uniform(560, 1190), g.uniform(50, 150)
        x += 14 * math.sin(t * .8 + k)
        inside = math.hypot(x - JX, y - 1000) < 1500 * cool
        p.line([(x, y), (x + l / 2, y - 3), (x + l, y)], 5, CREAM if inside else rgb("#F8C568"), 1)
    par = Pen(img, np.array([[1 + (cam[0, 0] - 1) * .6, 0, cam[0, 2] * .6], [0, 1 + (cam[1, 1] - 1) * .6, cam[1, 2] * .6], [0, 0, 1]]))
    mix = lambda a, b: tuple(int(q + (r - q) * cool) for q, r in zip(a, b))
    par.fill(np.concatenate([spline([(-400, 1290), (60, 1190), (420, 1270), (840, 1160), (1200, 1230), (1600, 1200)], 10, False), [(1600, 2300), (-400, 2300)]]), mix(DUNE1, rgb("#6FBDB9")))
    par.fill(np.concatenate([spline([(-400, 1330), (200, 1340), (600, 1290), (980, 1350), (1600, 1270)], 10, False), [(1600, 2300), (-400, 2300)]]), mix(DUNE2, rgb("#3E9C9F")))
    p.at()
    p.fill(np.concatenate([spline([(-300, 1452), (100, 1462), (520, 1470), (900, 1458), (1500, 1450)], 10, False), [(1500, 2400), (-300, 2400)]]), GROUND)
    for k in range(40):
        x, y = g.uniform(-60, 1140), g.uniform(1510, 1950)
        l = g.uniform(40, 130) * (y - 1400) / 250
        p.line([(x, y), (x + l / 2, y + 4), (x + l, y - 2)], 8, GROUND2 if k % 3 else rgb("#C4602F"), 1)
    # rock
    p.fill(spline([(92, 1500), (118, 1330), (170, 1206), (250, 1188), (400, 1186), (452, 1212), (470, 1330), (500, 1500), (300, 1530)], 8), GROUND2)
    for a, b in (((150, 1290), (190, 1240)), ((170, 1390), (250, 1270)), ((230, 1420), (320, 1290)), ((330, 1420), (390, 1330)), ((405, 1290), (430, 1245))):
        p.line([a, ((a[0] + b[0]) / 2 - 6, (a[1] + b[1]) / 2), b], 9, rgb("#C4602F"), 2)
    J, ja = jar_turn(t)
    lv = level(t)
    # ground shadow, handles
    p.disc(JX + 40, 1494, 190, GROUND2, 20)
    crow_body(p, t)
    p.at(J)
    for s in (1,):
        p.line(spline([(JX + s * 96, 958), (JX + s * 172, 962), (JX + s * 200, 1020), (JX + s * 168, 1086)], 8, False), 30, CLAYD, 26)
    ys = np.arange(905, 1463, 6.0)
    ws = np.array([hw(y) for y in ys])
    left, right = np.stack([JX - ws, ys], 1), np.stack([JX + ws, ys], 1)
    p.fill(np.concatenate([left, right[::-1]]), INSIDE)
    for k in range(9):
        y = 990 + k * 50
        q = hw(y)
        p.line([(JX + q * .45, y), (JX + q * .95, y - 6)], 6, INSIDE2, 5)
    if t < 7 or t > 7.02:
        crow_head(p, t)
    # stones waiting on the rock, in the beak, falling, resting
    st = pile()
    left_over = 3 - sum(t > c[0] for c in CARRY)
    for i in range(left_over):
        stone(p, 2 - i, (376, 358, 394)[2 - i], (1140, 1172, 1174)[2 - i], 24, 20 * i)
    for i, (c0, c1) in enumerate(CARRY):
        if c0 < t <= c1:
            stone(p, i, *tip_of(t), 36, 30)
    for i, (h, (x, y, r)) in enumerate(zip(HITS, st)):
        t0 = h - .21
        if t <= t0:
            continue
        surf = level(h - .01)
        sx, sy = (JX + 5, 925) if i < 3 else (JX + 10, 922)
        grow = 36 + (r - 36) * ss((t - t0) / .21)
        if t < h:
            u = (t - t0) / .21
            X, Y = sx + x * .5 * u, sy + (surf - sy) * u * u
        else:
            u = ss((t - h) / .28)
            X, Y = JX + x * (.5 + .5 * u), surf + (y - surf) * u
            if y < surf:
                Y = y + (surf - y) * (1 - u)
        stone(p, i, X, Y, grow, (1 - ss((t - t0) / .5)) * 140, J)
    # the water over what is under it
    last = max([h for h in HITS + [2.45, 13.8] if h <= t], default=-9)
    amp = 3 + 15 * math.exp(-(t - last) * 4.5) + abs(ja) * .8
    ys = np.append(np.arange(lv, 1462, 6.0), 1462)
    ws = np.array([hw(y) for y in ys]) + 3
    xs = np.linspace(-1, 1, 30)
    surf = np.stack([JX + xs * ws[0], lv + amp * np.sin(xs * 5 + t * 9) * (1 - .3 * xs ** 2) - xs * ws[0] * math.tan(math.radians(ja))], 1)
    p.at(J)
    body = np.concatenate([surf, np.stack([JX + ws, ys], 1)[1:], np.stack([JX - ws, ys], 1)[:0:-1]])
    over = img.copy()
    p.fill(body, WATER, over)
    cv2.addWeighted(over, .74, img, .26, 0, img)
    p.line(surf, 11, WATERL)
    for k in range(int((1450 - lv) // 46)):
        y = lv + 32 + k * 46
        q = hw(y) * .8
        o = q * .5 * math.sin(k * 2.3 + t * 1.3)
        p.line(spline([(JX + o - 42, y), (JX + o - 14, y - 7), (JX + o + 14, y + 3), (JX + o + 42, y - 4)], 5, False), 6, WATERL, 2)
    # the clay, cut through
    ys = np.arange(905, 1463, 6.0)
    ws = np.array([hw(y) for y in ys])
    ow = ws + 30
    U = np.concatenate([np.stack([JX - ow, ys], 1), [(JX - 122, BASE), (JX + 122, BASE)], np.stack([JX + ow, ys], 1)[::-1], right, left[::-1]])
    p.fill(U, CLAY)
    for s in (-1, 1):
        p.fill(spline([(JX + s * 80, 888), (JX + s * 134, 890), (JX + s * 138, 912), (JX + s * 80, 916)], 5), CLAY)
        for y in range(1000, 1450, 30):
            q = hw(y) + 15
            p.line([(JX + s * (q - 9), y), (JX + s * (q + 9), y - 7)], 6, CREAM, 3)
    # the gap she cannot cross
    ga = ss((t - 4.5) / .2) * (1 - ss((t - 5.15) / .15))
    p.at()
    if ga > 0:
        x, y0 = tip_of(t)
        y0 += 22
        for y in np.arange(y0, y0 + (lv - 20 - y0) * ga, 34):
            p.line([(JX, y), (JX, y + 19)], 9, CLAY)
    # the old level, and how far it has climbed
    ma = ss((t - 11.05) / .35)
    if ma > 0 and t < 13.45:
        y = level(0)
        for x in np.arange(JX - 150, JX - 150 + 420 * ma, 30):
            p.line([(x, y), (x + 17, y)], 7, CREAM)
        if t > 11.4 and y - lv > 60:
            x = JX + 236
            p.line([(x, y - 8), (x, lv + 34)], 17, CREAM)
            p.fill([(x, lv - 8), (x + 31, lv + 42), (x - 31, lv + 42)], CREAM)
    return img


@lru_cache(8)
def jitter(seed):
    """A hand-cut wander for every edge, held for a few frames."""
    g = np.random.default_rng(seed)
    n = [cv2.resize(cv2.GaussianBlur(g.normal(0, 1, (H // 6, W // 6)).astype(np.float32), (0, 0), 1.3), (W, H)) for _ in range(2)]
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    return xx + n[0] * 6, yy + n[1] * 6


@lru_cache(1)
def press():
    """Where the ink missed the paper: small pale flecks and a soft mottle."""
    g = np.random.default_rng(11)
    a = cv2.GaussianBlur(g.normal(0, 1, (H, W)).astype(np.float32), (0, 0), 1.2)
    b = cv2.resize(cv2.GaussianBlur(g.normal(0, 1, (H // 8, W // 8)).astype(np.float32), (0, 0), 3), (W, H))
    v = a / a.std() + b / b.std() * .8
    return (np.clip((v - 2.5) * 1.6, 0, .5) + np.clip(v, 0, 2) * .02)[..., None].astype(np.float32)


@kind(arrive="none", sound="none", moves=True)
def tale(ctx: Ctx, el: Element) -> None:
    """The whole stage: crow, jar, stones, water, sun, and the page over it. No fields."""
    t = ctx.t - LEAD
    img = tale_frame(t)
    # the page and its sun
    e = np.linspace(-20, 1100, 60)
    edge = TOP + 7 * np.sin(e / 71) + 5 * np.sin(e / 23)
    page = Pen(img, np.eye(3))
    page.fill(np.concatenate([np.stack([e, edge], 1), [(1100, -20), (-20, -20)]]), CREAM)
    page.disc(540, -20, 128, SUN)
    for k in range(26):
        a = k * math.pi / 13 + t * .12
        r1 = 205 if k % 2 else 232
        n = np.array([-math.sin(a), math.cos(a)]) * 11
        d = np.array([math.cos(a), math.sin(a)])
        c = np.array([540, -20])
        page.fill([c + d * 146 + n, c + d * r1, c + d * 146 - n], SUN)
    mx, my = jitter(int(ctx.t * 7.5) % 4)
    img = cv2.remap(img, mx, my, cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)
    k = press()
    out = img.astype(np.float32) * (1 - k) + np.array(CREAM, np.float32) * k
    ctx.canvas[:] = out if ctx.canvas.max() > 2 else out / 255


@kind(arrive="none", sound="pop", moves=True)
def splash(ctx: Ctx, el: Element) -> None:
    """Drops thrown up where something meets the water, or dust off the ground. Fields: `dust` (false); `n` (9)."""
    age = ctx.age(el) / ctx.fps
    if age > .5:
        return
    t = ctx.t - LEAD
    dust = bool(el.get("dust", False))
    layer = np.zeros((H, W), np.uint8)
    p = Pen(layer, camera(t))
    r = ctx.rng(el)
    y0 = 1490 if dust else level(t) - 4
    for _k in range(int(el.get("n", 9))):
        vx = r.uniform(-1, 1) * (520 if dust else 300)
        vy = -r.uniform(60, 200) if dust else -r.uniform(240, 560)
        x = JX + (math.copysign(110, vx) if dust else 0) + vx * age
        y = y0 + vy * age + 1500 * age * age * (.3 if dust else 1)
        q = r.uniform(8, 17) * (1 - age / .5) * (1.1 if dust else 1)
        if not dust:
            x = JX + clamp(x - JX, -hw(max(y, 906)) + 12, hw(max(y, 906)) - 12)
        p.disc(x, y, max(q, .5), 255)
    layer[:TOP + 12] = 0
    m = layer[..., None].astype(np.float32) / 255
    col = np.array(rgb('#E3A05C') if dust else rgb("#3FB4C2"), np.float32)
    if ctx.canvas.max() <= 2:
        col = col / 255
    ctx.canvas[:] = ctx.canvas * (1 - m) + col * m


KINDS = {"tale": tale, "splash": splash}
