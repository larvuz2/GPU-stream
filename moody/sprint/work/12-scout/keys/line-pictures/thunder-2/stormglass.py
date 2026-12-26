"""The night valley: one world, drawn whole every frame from the time alone."""
from __future__ import annotations
import math
import cv2
import numpy as np
from motionkit import core
from motionkit.elements import Ctx, Element, kind

W, H = 1080, 1920
YOU = (400.0, 1400.0)
HOR, C, LAT = 150.0, 2.952, 430.0
TH = math.radians(13)
NIGHT = np.array([.50, .56, .86], np.float32)
YEL, COR, CRM, INK = (255, 216, 74), (255, 122, 92), (255, 246, 227), (20, 20, 46)

# strike: time, storm ("far"/"near"/"tree"), sound speed in km a second, bolt hold, when its ring is gone
STRIKES = [(-0.034, "far", 1/3, 2.3, 3.0), (3.09, "far", 1/3, .55, 9.0), (9.25, "near", 1/2.04, .5, 12.6),
           (13.29, "far", 3/1.17, .35, 15.0), (15.65, "tree", 2.2, .55, 16.7)]
CAM = [(0, 0, 770, 505, 1190, 2.6), (2.25, 0, 770, 505, 1190, 2.45), (3.0, 540, 960, 540, 960, 1), (4.5, 540, 960, 540, 960, 1.0),
       (5.3, 500, 950, 500, 1075, 1.35), (8.0, 500, 950, 500, 1085, 1.40), (8.9, 540, 960, 540, 960, 1), (15.9, 540, 960, 540, 960, 1.0),
       (17.2, 640, 1340, 560, 1240, 1.38), (18.4, 650, 1330, 560, 1240, 1.45)]


def ss(t, a, b):
    return core.smoothstep(core.clamp01((t - a) / (b - a)))


def g(x, d):
    """A ground point (km across, km away from you) on the flat picture."""
    s = C / (d + C)
    return YOU[0] + x * LAT * s, HOR + (YOU[1] - HOR) * s, s


def road(k):
    return k * math.sin(TH), k * math.cos(TH)


FAR, NEAR, TREE = road(3), road(1), (-.58, -.03)
PLACE = {"far": FAR, "near": NEAR, "tree": TREE}


class Cam:
    def __init__(self, t, shake):
        ks = CAM
        i = max(0, min(len(ks) - 2, sum(k[0] <= t for k in ks) - 1))
        a, b = ks[i], ks[i + 1]
        u = ss(t, a[0], b[0])
        fx = [g(*FAR)[0] if k[1] == 0 else k[1] for k in (a, b)]
        self.z = math.exp(core.lerp(math.log(a[5]), math.log(b[5]), u))
        # the offset is what is blended, so the move has no swing in it
        o = [(k[3] - f * k[5], k[4] - k[2] * k[5]) for k, f in ((a, fx[0]), (b, fx[1]))]
        w = u if abs(a[5] - b[5]) < 1e-6 else (self.z - a[5]) / (b[5] - a[5])
        self.ox = core.lerp(o[0][0], o[1][0], w) + shake * math.sin(t * 97)
        self.oy = core.lerp(o[0][1], o[1][1], w) + shake * math.cos(t * 83)

    def p(self, pts):
        a = np.asarray(pts, np.float32).reshape(-1, 2) * self.z
        return a + np.array([self.ox, self.oy], np.float32)


def poly(im, pts, col):
    cv2.fillPoly(im, [np.round(pts * 16).astype(np.int32)], col, cv2.LINE_AA, 4)


def line(im, pts, col, w, closed=False):
    cv2.polylines(im, [np.round(pts * 16).astype(np.int32)], closed, col, max(1, int(round(w))), cv2.LINE_AA, 4)


def disc(im, p, r, col):
    cv2.circle(im, (int(p[0] * 16), int(p[1] * 16)), max(1, int(r * 16)), col, -1, cv2.LINE_AA, 4)


def mix(a, b, u):
    return tuple(float(x + (y - x) * u) for x, y in zip(a, b))


def make_ground():
    r = np.random.default_rng(5)
    cols = [(74, 128, 104), (92, 146, 104), (62, 112, 108), (112, 152, 98), (82, 134, 122), (128, 148, 96)]
    fields, trees = [], []
    ds = [-1.1, -.72, -.38, .16, .55, .92, 1.38, 1.8, 2.3, 2.9, 3.5, 4.3, 5.3, 6.6, 8.5, 11, 15, 24]
    for i, (d0, d1) in enumerate(zip(ds, ds[1:])):
        span = 1.6 / (C / (d0 + C)) + .5
        x = -span - r.uniform(0, .4)
        while x < span + .6:
            w = r.uniform(.55, 1.15) * (1 + .12 * max(0, d0))
            fields.append((x, x + w, d0, d1, cols[r.integers(len(cols))], i % 2 * .12 - .06, r.random() < .35))
            x += w
    for _ in range(170):
        d = r.uniform(-.8, 7)
        x = r.uniform(-1, 1) * (1.4 / (C / (d + C)))
        rx = d * math.tan(TH)
        if abs(x - rx) < .3 or (-.8 < x < 1.5 and -.35 < d < .35) or (abs(x - rx) < .95 and 1.95 < d < 3.05):
            continue
        trees.append((x, d, r.uniform(.7, 1.2), r.integers(2)))
    return fields, sorted(trees, key=lambda t: -t[1])


GROUND = make_ground()
HAZE = (54, 56, 120)


def hz(col, d):
    return mix(col, HAZE, core.clamp01((d - 2.4) / 9) ** .6)


def ground(im, cam):
    im[:] = HAZE
    fields, trees = GROUND
    for x0, x1, d0, d1, col, sk, rows in fields:
        q = cam.p([g(x0, d0)[:2], g(x1, d0)[:2], g(x1 + sk, d1)[:2], g(x0 + sk, d1)[:2]])
        if q[:, 0].max() < 0 or q[:, 0].min() > W or q[:, 1].min() > H:
            continue
        c = hz(col, d0)
        poly(im, q, c)
        if rows and d0 < 5:
            for u in (.2, .4, .6, .8):
                line(im, np.array([q[0] * (1 - u) + q[1] * u, q[3] * (1 - u) + q[2] * u]), mix(c, (20, 40, 60), .2), 3 * cam.z)
        line(im, q, mix(c, (24, 50, 62), .45), 3 * cam.z, True)
    ks = np.concatenate([np.linspace(-1.1, 0, 6), np.linspace(.05, 3, 24)])
    for wd, col in ((.075, (60, 78, 92)), (.055, (196, 176, 150))):
        L, R = [], []
        for k in ks:
            x, d = road(k)
            L.append(g(x - wd, d)[:2]); R.append(g(x + wd, d)[:2])
        poly(im, cam.p(L + R[::-1]), col)
    # the path to the door
    poly(im, cam.p([(415, 1392), (735, 1398), (775, 1398), (775, 1416), (400, 1416)]), (196, 176, 150))
    for x, d, k, typ in trees:
        px, py, s = g(x, d)
        tree(im, cam, px, py, s * k * .55, typ, d)


def tree(im, cam, px, py, k, typ=0, d=0, col=None):
    c = hz(col or (44, 92, 84), d)
    sh = cam.p([(px + 8 * k, py)])[0]
    cv2.ellipse(im, (int(sh[0]), int(sh[1])), (max(1, int(46 * k * cam.z)), max(1, int(14 * k * cam.z))), 0, 0, 360, mix(c, (16, 30, 50), .5), -1, cv2.LINE_AA)
    line(im, cam.p([(px, py), (px, py - 50 * k)]), hz((92, 70, 66), d), 12 * k * cam.z)
    if typ:
        for j in range(3):
            y = py - (34 + 42 * j) * k
            w = (50 - 11 * j) * k
            poly(im, cam.p([(px - w, y), (px + w, y), (px, y - 72 * k)]), mix(c, (120, 170, 130), .1 * j))
    else:
        for dx, dy, r in ((-26, 66, 30), (26, 64, 30), (0, 96, 36), (-8, 74, 34)):
            disc(im, cam.p([(px + dx * k, py - dy * k)])[0], r * k * cam.z, c)
        disc(im, cam.p([(px - 10 * k, py - 104 * k)])[0], 16 * k * cam.z, mix(c, (120, 170, 130), .3))


def big_tree(im, cam, t):
    """The tree beside you: whole, then split and burning after the last strike."""
    px, py, _ = g(*TREE)
    hit = STRIKES[4][0]
    if t < hit + .08:
        tree(im, cam, px, py, 1.5, 0)
        return []
    u = core.ease_out(core.clamp01((t - hit - .08) / .5))
    for sgn in (-1, 1):
        a = sgn * u * .75
        rot = np.array([[math.cos(a), -math.sin(a)], [math.sin(a), math.cos(a)]])
        o = np.array([px + sgn * 5, py - 20])
        q = lambda pts, rot=rot, o=o: cam.p(np.asarray(pts, float) @ rot.T + o)
        poly(im, q([(-7, 20), (7, 20), (6, -80), (-6, -80)]), (92, 70, 66))
        for dx, dy, r in ((sgn * 22, -84, 40), (sgn * 10, -124, 38), (sgn * 38, -114, 28)):
            disc(im, q([(dx, dy)])[0], r * cam.z, (44, 92, 84))
    return [(px, py - 45)]


def house(im, cam, t):
    x0, x1, y = 690, 925, 1400
    p = lambda *a: cam.p(a)
    poly(im, p((x0 - 10, y + 12), (x1 + 40, y + 12), (x1 + 20, y - 6), (x0, y - 6)), (34, 60, 74))
    poly(im, p((x0, y), (x1, y), (x1, y - 140), (x0, y - 140)), (222, 206, 196))
    poly(im, p((845, y - 170), (845, y - 262), (880, y - 262), (880, y - 170)), (150, 100, 108))
    poly(im, p((x0 - 24, y - 132), (x1 + 24, y - 132), (x1 - 34, y - 236), (x0 + 34, y - 236)), (142, 84, 104))
    poly(im, p((x0 - 24, y - 132), (x1 + 24, y - 132), (x1 + 20, y - 144), (x0 - 20, y - 144)), (112, 64, 88))


DOOR = (712, 780)


def door_and_window(im, cam, t):
    """Laid after the night's light, since the lamp inside is a light of its own."""
    y = 1400
    p = lambda *a: cam.p(a)
    lit = ss(t, 16.35, 16.5)
    dim = (78, 82, 128)
    warm = (255, 200, 110)
    dx0, dx1 = DOOR
    op = ss(t, 16.35, 16.6) * (1 - ss(t, 17.16, 17.38))
    poly(im, p((dx0, y), (dx1, y), (dx1, y - 116), (dx0, y - 116)), mix((44, 40, 74), warm, lit))
    if t > 17.0:
        # in the doorway, already inside
        u = ss(t, 17.0, 17.2)
        if op > .05:
            person(im, cam, 746, 1396, .62, t, "stand")
    w = (dx1 - dx0) * (1 - op * .82)
    skew = 16 * op
    poly(im, p((dx0, y), (dx0 + w, y + skew), (dx0 + w, y - 116 + skew * .3), (dx0, y - 116)), mix((92, 52, 84), (150, 78, 92), .5 + .5 * lit))
    disc(im, p((dx0 + w - 10, y - 54 + skew * .7))[0], 4.5 * cam.z, (240, 210, 130))
    wl = mix(dim, warm, max(ss(t, 17.25, 17.4), .75 * lit))
    poly(im, p((812, y - 42), (898, y - 42), (898, y - 112), (812, y - 112)), wl)
    if t > 17.38:
        u = core.ease_out(core.clamp01((t - 17.38) / .2))
        a = cam.p([(855, y - 78 + 34 * (1 - u))])[0]
        disc(im, a, 15 * cam.z, (92, 60, 74))
        poly(im, p((832, y - 42), (878, y - 42), (870, y - 42 - 24 * u), (840, y - 42 - 24 * u)), (92, 60, 74))
    for q in (((855, y - 42), (855, y - 112)), ((812, y - 77), (898, y - 77))):
        line(im, p(*q), (86, 56, 84), 4 * cam.z)
    line(im, p((812, y - 42), (898, y - 42), (898, y - 112), (812, y - 112)), (86, 56, 84), 6 * cam.z, True)
    return lit


def person(im, cam, x, y, k, t, pose, lit=0.0, face=0):
    """You: a cream raincoat. Poses: stand, point, ears, run."""
    sh = lambda c: mix(tuple(np.array(c) * (.66, .7, .88)), c, lit)
    coat, skin, hair, leg, boot = map(sh, ((255, 240, 212), (196, 138, 104), (52, 36, 52), (64, 74, 128), (40, 44, 84)))
    p = lambda *a: cam.p([(x + dx * k, y + dy * k) for dx, dy in a])
    z = k * cam.z
    cyc = math.sin(t * 24)
    if pose == "run":
        for s in (1, -1):
            a = s * cyc
            line(im, p((0, -62), (a * 20 + 5, -34), (a * 34 - 6, -4 - 16 * max(0, -a))), leg, 15 * z)
            disc(im, p((a * 34 - 2, -4 - 16 * max(0, -a)))[0], 9 * z, boot)
    else:
        for s in (-1, 1):
            line(im, p((s * 11, -62), (s * 13, -6)), leg, 15 * z)
            poly(im, p((s * 13 - 10, 0), (s * 13 + 10, 0), (s * 13 + 8, -14), (s * 13 - 8, -14)), boot)
    lean = 12 if pose == "run" else 0
    poly(im, p((-30, -52), (30, -52), (19 + lean, -122), (-19 + lean, -122)), coat)
    disc(im, p((lean, -120))[0], 19 * z, coat)
    hx = lean * 1.5
    disc(im, p((hx, -152))[0], 25 * z, hair)
    disc(im, p((hx + 2 + face * 5, -147))[0], 20 * z, skin)
    arms = {"stand": [((-20, -116), (-32, -90), (-31, -66)), ((20, -116), (32, -90), (31, -66))],
            "point": [((-20, -116), (-32, -90), (-31, -66)), ((18, -118), (42, -142), (62, -172))],
            "ears": [((-20, -116), (-46, -126), (-24, -150)), ((20, -116), (46, -126), (26, -150))],
            "run": [((lean - 14, -112), (lean - 14 - 24 * cyc, -92), (lean + 4 - 34 * cyc, -80)), ((lean + 14, -112), (lean + 14 + 24 * cyc, -92), (lean + 24 + 30 * cyc, -84))]}[pose]
    for a in arms:
        line(im, p(*a), sh((226, 206, 178)), 13 * z)
        disc(im, p(a[-1])[0], 8 * z, skin)
    for s in (-1, 1):
        disc(im, p((hx + 2 + face * 9 + s * 7, -149))[0], 2.8 * z, (30, 22, 36))
    if pose in ("ears", "run"):
        disc(im, p((hx + 2 + face * 9, -137))[0], 4.2 * z, (90, 40, 50))
    else:
        line(im, p((hx + face * 9 - 3, -138), (hx + face * 9 + 6, -138)), (90, 40, 50), 2.5 * z)


LOBES = [(-.44, .30, .17), (-.24, .46, .24), (.02, .60, .29), (.27, .46, .24), (.45, .28, .16), (-.08, .30, .26), (.14, .28, .25)]


def cloud(im, cam, cx, base, w, t, lit, seed):
    """A storm cloud `w` px wide whose flat underside is at `base`."""
    top, low = mix((112, 116, 172), (255, 244, 206), lit * .75), mix((62, 64, 116), (236, 206, 150), lit * .65)
    for shift, col in ((0, low), (-.055, mix(low, top, .55)), (-.12, top)):
        for i, (dx, dy, r) in enumerate(LOBES):
            br = 1 + .035 * math.sin(t * 2.1 + i * 1.7 + seed)
            rr = r * w * br * (1 if shift == 0 else .9 if shift > -.1 else .7)
            disc(im, cam.p([(cx + dx * w * .98, base - dy * w * .62 + shift * w * .6)])[0], rr * .72 * cam.z, col)
        if shift == 0:
            q = [(cx + sx * w, base + sy * w) for sx, sy in ((-.42, -.24), (.42, -.24), (.54, -.10), (.50, .0), (-.50, .0), (-.54, -.10))]
            poly(im, cam.p(q), col)


def rain(im, cam, cx, base, foot, w, t, seed, a):
    if a <= .02:
        return
    r = np.random.default_rng(seed)
    n = 46
    xs, ph, sp = r.uniform(-.44, .44, n), r.random(n), r.uniform(1.3, 1.9, n)
    lay = im.copy()
    for x, q, s in zip(xs, ph, sp):
        u = (q + t * s) % 1
        y = base + (foot + 14 - base) * u
        X = cx + x * w - 10 * u
        line(lay, cam.p([(X, y), (X - 3, y + .13 * (foot - base))]), (150, 170, 226), 2.2 * cam.z ** .6)
    cv2.addWeighted(lay, .6 * a, im, 1 - .6 * a, 0, im)


def storms(t):
    """Each cloud now: ground x, foot y, width, height over the ground, seed, rain."""
    out = {}
    x, y, s = g(*FAR)
    out["far"] = (x, y, 250, 150, 1, 1.0)
    if 8.1 < t < 13.6:
        x, y, s = g(*NEAR)
        xx = x - 760 * (1 - ss(t, 8.1, 9.15)) + 900 * core.ease_in(core.clamp01((t - 12.8) / .6), 2)
        out["near"] = (xx, y, 340, 215, 2, 1.0)
    if t > 14.75:
        x, y, s = g(*TREE)
        out["tree"] = (400 + 1100 * (1 - ss(t, 14.75, 15.6)), 1400, 900, 420, 3, 1.0)
    return out


def bolt_path(i, x0, y0, x1, y1):
    r = np.random.default_rng(40 + i)
    n = 8
    pts = [(x0, y0)]
    for j in range(1, n):
        u = j / n
        pts.append((x0 + (x1 - x0) * u + (1 if j % 2 else -1) * r.uniform(.05, .11) * (y1 - y0) , y0 + (y1 - y0) * (u + (.05 if j % 2 else -.03))))
    return pts + [(x1, y1)]


def ring_pts(cam, c, rad, n=120):
    a = np.linspace(0, 2 * math.pi, n, endpoint=False)
    d = np.maximum(c[1] + rad * np.cos(a), -1.6)
    return cam.p([g(c[0] + rad * math.sin(q), dd)[:2] for q, dd in zip(a, d)])


def label(ctx, text, x, y, size, color, op=1.0, scale=1.0, on=None):
    if op <= .01:
        return
    pc = ctx.piece(("lab", text, size, color), lambda: core.text_piece(text, "soft-serif", size, color, stroke=max(4, size // 9), stroke_color=(26, 28, 64), margin=14))
    core.composite(ctx.canvas if on is None else on, pc, x, y, opacity=op, scale=scale)


def pop(t, a):
    return core.ease_out_back(core.clamp01((t - a) / .25)) if t > a else 0


@kind(arrive="none", leave="cut", sound="none", moves=True)
def valley(ctx: Ctx, el: Element) -> None:
    """The whole valley, its storms, light, sound, and you. No fields.

    Example: `{"id": "v", "kind": "valley", "at": "start", "until": "end"}`
    """
    t = ctx.t
    hits = [11.31, 14.47, 15.72]
    shake = sum(9 * math.exp(-(t - h) * 9) for h in hits if 0 <= t - h < .7) + (7 * math.exp(-t * 7) if t < .7 else 0)
    cam = Cam(t, shake)
    im = np.zeros((H, W, 3), np.uint8)
    ground(im, cam)
    fires = big_tree(im, cam, t)
    house(im, cam, t)
    flash, on = 0.0, {}
    for i, (ts, who, _v, hold, _gone) in enumerate(STRIKES):
        a = t - ts
        if a >= 0:
            fl = .85 * math.exp(-a * 4.2)
            if a < hold:
                fl = max(fl, .30 + .1 * math.sin(a * 31))
                on[who] = (i, a, hold)
            flash = max(flash, fl)
    mul = NIGHT + (np.array([1.12, 1.06, .92], np.float32) - NIGHT) * flash
    lut = np.clip(np.arange(256)[:, None] * mul[None], 0, 255).astype(np.uint8)[:, None, :]
    im = cv2.LUT(im, lut)
    lamp = door_and_window(im, cam, t)

    # distances: the lit road, its seconds, its posts
    def stretch(a, b, col, w):
        if b > a:
            line(im, cam.p([g(*road(k))[:2] for k in np.linspace(a, b, 20)]), col, w * cam.z)
    if 6.4 < t < 8.7:
        stretch(3 - ss(t, 6.4, 7.2), 3, CRM, 9)
    if 12.0 < t < 13.25:
        stretch(0, ss(t, 12.0, 12.45), CRM, 13)
    if 14.45 < t < 15.45:
        stretch(0, 3 * ss(t, 14.45, 14.75), CRM, 13)

    # sound: coral rings on the ground
    glow = np.zeros((H // 4, W // 4, 3), np.uint8)
    q4 = lambda pts: pts / 4
    for ts, who, v, _hold, gone in STRIKES:
        rad = (t - ts) * v
        if rad <= 0 or t > gone:
            continue
        op = 1 - ss(t, gone - .6, gone)
        c = PLACE[who]
        lay = im.copy()
        poly(lay, ring_pts(cam, c, rad), COR)
        cv2.addWeighted(lay, .13 * op, im, 1 - .13 * op, 0, im)
        lay = im.copy()
        for back, w in ((0, 11), (.10, 6), (.19, 3.5)):
            if rad > back:
                line(lay, ring_pts(cam, c, rad - back), COR, w * (.55 + .45 * cam.z), True)
        cv2.addWeighted(lay, op, im, 1 - op, 0, im)
        line(glow, q4(ring_pts(cam, c, rad)), mix((0, 0, 0), (150, 60, 40), op), 4, True)

    # seconds behind the crawling ring
    ticks = []
    if 3.1 < t < 8.7:
        for n in (1, 2, 3):
            if t > 3.1 + n:
                x, d = road(3 - n / 3)
                q = cam.p([g(x, d)[:2]])[0]
                disc(im, q, 10 * pop(t, 3.1 + n) * cam.z, COR)
                ticks.append((n, g(x - .24, d)[:2], pop(t, 3.1 + n)))
    # posts
    posts = []
    for n, ta in ((2, 7.35), (3, 7.45), (1, 8.95)):
        if t > ta and t < 15.9:
            x, d = road(n)
            gx, gy, s = g(x + .16, d)
            k = pop(t, ta) * (1 - ss(t, 15.5, 15.8))
            hgt = 74 * s ** .5 * k
            line(im, cam.p([(gx, gy), (gx, gy - hgt)]), (120, 92, 96), 7 * cam.z)
            posts.append((n, (gx + 26, gy - hgt), k))

    # you
    x = YOU[0]; y = YOU[1]; pose = "stand"; face = .4; lit = flash
    if 3.12 < t < 8.6: pose = "point" if t < 5.0 else "stand"
    if 9.32 < t < 10.3: pose = "point"
    for h, dur in ((11.31, .75), (14.47, .7), (15.72, .3)):
        if h <= t < h + dur:
            pose = "ears"
            y -= 46 * math.sin(math.pi * core.clamp01((t - h) / .32))
    run = core.clamp01((t - 16.02) / 1.0)
    k = 1.2
    if t > 16.02:
        pose, face = "run", 1
        e = run ** 1.15
        x = core.lerp(400, 746, e); y = 1404 - 5 * abs(math.sin(t * 24)); k = core.lerp(1.2, .68, e)
    # the light's own way to you
    head = (YOU[0] + 4, YOU[1] - 178)
    for ts, who in ((3.09, "far"), (9.25, "near"), (13.29, "far")):
        a = t - ts
        life = 1.25 if ts == 3.09 else .45
        if 0 <= a < life:
            fx, fy, _ = g(*PLACE[who]); fy -= 60
            u = min(1, (a + .034) / .1)
            tip = (core.lerp(fx, head[0], u), core.lerp(fy, head[1], u))
            op = (1 - ss(a, life * .55, life))
            lay = im.copy()
            nx = 17
            poly(lay, cam.p([(fx - nx * .4, fy), (fx + nx * .4, fy), (tip[0] + nx, tip[1]), (tip[0] - nx, tip[1])]), YEL)
            cv2.addWeighted(lay, .8 * op, im, 1 - .8 * op, 0, im)
            line(glow, q4(cam.p([(fx, fy), tip])), mix((0, 0, 0), (190, 150, 50), op), 12)

    if t < 17.02:
        a = cam.p([(x, YOU[1] + 2)])[0]
        cv2.ellipse(im, (int(a[0]), int(a[1])), (int(38 * k * cam.z), int(10 * k * cam.z)), 0, 0, 360, (28, 44, 62), -1, cv2.LINE_AA)
        person(im, cam, x, y, k, t, pose, max(lit, .25), face)

    if posts and t > 8.6:
        lay = im.astype(np.float32)
        for n, at, k in posts:
            # a sign gives way to the storm over it, and to the big figure that says the same
            if n > 1:
                k *= 1 - ss(t, 8.95, 9.1) * (1 - ss(t, 13.15, 13.3)) - ss(t, 15.0, 15.15)
            if (n == 1 and 12.03 < t < 13.25) or (n == 3 and 14.45 < t < 15.3):
                k = 0
            if k > .01:
                q = cam.p([at])[0]
                label(ctx, f"{n} km", q[0] + 26, q[1] - 8, 46, CRM, 1, k, lay)
        im = np.clip(lay, 0, 255).astype(np.uint8)
    # storms and bolts
    for who, (cx, foot, w, alt, seed, ra) in storms(t).items():
        rain(im, cam, cx, foot - alt, foot, w, t, seed, ra)
        lb = 0.0
        if who in on:
            i, a, hold = on[who]
            lb = 1.0 if a < .12 else .55 + .25 * math.sin(a * 37)
            fx, fy, _ = g(*PLACE[who])
            u = min(1, (a + .034) / .067)
            pts = bolt_path(i, cx + (fx - cx) * .4, foot - alt - 14, fx, fy)
            P = cam.p(pts)
            m = max(2, int(math.ceil(len(P) * u)))
            fade = 1 - ss(a, hold - .22, hold)
            wd = w / 250 * 13 * cam.z ** .8 * (.35 + .65 * fade) * (1.15 if a < .1 else 1)
            wd = min(wd, 34)
            if fade > .03:
                line(im, P[:m], YEL, wd); line(im, P[:m], (255, 255, 236), wd * .5)
                j = P[3]; b2 = np.array([j, j + (P[5] - P[3]) * .5 + [60 * cam.z * w / 250, 0], j + (P[5] - P[3]) * .9 + [70 * cam.z * w / 250, 0]], np.float32)
                if who != "tree":
                    line(im, b2, YEL, wd * .45)
                line(glow, q4(P[:m]), mix((0, 0, 0), (230, 180, 80), fade), max(3, wd * .7))
                disc(glow, q4(P[-1:])[0], 14 * cam.z ** .5 * fade, (220, 160, 60))
        cloud(im, cam, cx, foot - alt, w, t, lb, seed)
    for fx, fy in fires:
        for j in range(5):
            h = 34 + 22 * math.sin(t * 19 + j * 2.1)
            X = fx + (j - 2) * 11
            poly(im, cam.p([(X - 11, fy + 6), (X + 11, fy + 6), (X + 4 * math.sin(t * 13 + j), fy - h)]), (255, 176, 70))
        disc(glow, q4(cam.p([(fx, fy)]))[0], 26 * cam.z, (120, 60, 20))
    if lamp > 0:
        a = q4(cam.p([(746, 1345), (855, 1323)]))
        if t < 17.3: disc(glow, a[0], 22 * cam.z * lamp, (110, 74, 26))
        disc(glow, a[1], 20 * cam.z * lamp, (110, 74, 26))
    if t > 15.2:
        # rain over the foreground
        r = np.random.default_rng(9)
        lay = im.copy(); n = 130; op = .42 * ss(t, 15.2, 15.7)
        xs = r.uniform(-40, W + 160, n); ys = r.uniform(0, 1100, n); sp = r.uniform(1700, 2400, n)
        for X, Y, s in zip(xs, ys, sp):
            yy = 940 + (Y + s * t) % 1080
            line(lay, np.array([(X - (yy - 940) * .1, yy), (X - (yy - 940) * .1 - 6, yy + 60)], np.float32), (170, 190, 236), 3)
        cv2.addWeighted(lay, op, im, 1 - op, 0, im)

    out = im.astype(np.float32)
    gl = cv2.GaussianBlur(glow, (0, 0), 9).astype(np.float32) * .9 + cv2.GaussianBlur(glow, (0, 0), 28).astype(np.float32) * 1.1
    out += cv2.resize(gl, (W, H), interpolation=cv2.INTER_LINEAR)
    # a calm dark field behind the caption
    yy = np.arange(H, dtype=np.float32)
    sh = np.clip((575 - yy) / 125, 0, 1)[:, None, None] * .95
    out = out * (1 - sh) + np.array([26, 28, 64], np.float32) * sh
    np.clip(out, 0, 255, out=out)
    ctx.canvas[:] = out

    # words that sit in the world
    if t < 2.5:
        o = 1 - ss(t, 2.2, 2.45)
        label(ctx, "light", 745, 940, 84, YEL, o, pop(t, .06))
        yb = float(ring_pts(cam, FAR, (t + .034) / 3)[:, 1].max()) if t > .1 else 1200
        label(ctx, "sound", 505, min(yb + 52, 1500), 84, COR, o, pop(t, .68))
    o = 1 - ss(t, 8.2, 8.5)
    for n, at, k in ticks:
        q = cam.p([at])[0]
        label(ctx, f"{n} s", q[0] - 14, q[1], 50, COR, o, max(.01, k))
    if 7.2 < t < 8.6:
        q = cam.p([g(road(2.5)[0] + .5, 2.5)[:2]])[0]
        label(ctx, "1 km", q[0] + 60, q[1], 84, CRM, o, pop(t, 7.3))


@kind(arrive="pop", leave="cut", sound="pop", text=True, required=("text",))
def count(ctx: Ctx, el: Element) -> None:
    """A big number or distance, outlined in the night. Fields: `text`; `size` (260); `color` (role); `screen`.

    Example: `{"id": "c", "kind": "count", "at": "start", "until": "end", "screen": [0.2, 0.5], "text": "3"}`
    """
    size = int(el.get("size", 260))
    col = ctx.color(el.get("color", "ink"))
    pc = ctx.piece(("count", el.get("text"), size, col), lambda: core.text_piece(str(el["text"]), "soft-serif", size, col, stroke=max(5, size // 18), stroke_color=(26, 28, 64), margin=20))
    ctx.put(el, pc, *ctx.screen(el), text=True)


@kind(arrive="none", leave="cut", sound="slap")
def strike(ctx: Ctx, el: Element) -> None:
    """The flash a strike throws over the frame, and its clap. Fields: `amount` (0.5).

    Example: `{"id": "s", "kind": "strike", "at": "start", "until": "end"}`
    """
    a = float(el.get("amount", .5)) * math.exp(-ctx.age(el) * .55)
    if a > .01:
        m = a * np.clip((np.arange(H, dtype=np.float32) - 440) / 200, 0, 1)[:, None, None]
        ctx.canvas[:] = ctx.canvas * (1 - m) + np.array([255, 246, 208], np.float32) * m


KINDS = {"valley": valley, "count": count, "strike": strike}
