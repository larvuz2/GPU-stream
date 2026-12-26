"""Stormnight: one storm seen from a hill, distance running up the frame, drawn from the time alone."""
from __future__ import annotations
import math
import cv2
import numpy as np
from motionkit import core
from motionkit.elements import Ctx, Element, kind

P = (300.0, 1335.0)                                   # the child's chest
K = [(574.0, 1083.0), (697.0, 924.0), (800.0, 790.0)]  # where 1, 2, 3 km lie
GROUND, HOUSE = 1458.0, 1290.0
YEL, COR, MINT = (255, 224, 102), (255, 122, 89), (127, 227, 196)
SQ = 0.6
# time, center x, center y, zoom
CAM = [(0, 505, 1015, 1.12), (4.6, 500, 1030, 1.18), (6.3, 480, 1130, 1.32), (8.35, 480, 1130, 1.32), (8.95, 444, 1154, 1.62),
       (11.3, 452, 1146, 1.70), (12.2, 525, 1010, 1.12), (15.2, 530, 1005, 1.10),
       (16.8, 1140, 1110, 1.34), (18.4, 1190, 1130, 1.46)]
# strike time, foot, when it dies, top x offset
BOLTS = [(-0.07, K[0], 4.3, 90, 3), (9.2, K[0], 9.95, 70, 5), (13.17, K[2], 15.25, -70, 8), (17.2, (985.0, 1100.0), 17.85, -60, 12)]
# (time, share of the way from the strike to the child) for each sound
RINGS = [(K[0], [(0.0, 0.0), (0.7, 0.03), (2.9, 0.075), (4.8, 0.13), (6.2, 0.2), (8.2, 1.0), (8.7, 1.25)]),
         (K[0], [(9.25, 0.0), (11.2, 1.0), (11.9, 1.36)]),
         (K[2], [(13.2, 0.0), (13.95, 1.0), (14.35, 1.5)])]
RUN = (15.3, 17.0)


def cam(t):
    for a, b in zip(CAM, CAM[1:]):
        if t < b[0]:
            u = core.smoothstep((t - a[0]) / (b[0] - a[0]))
            c = [a[i] + (b[i] - a[i]) * u for i in (1, 2, 3)]
            break
    else:
        c = list(CAM[-1][1:])
    for hit, amp in ((0.0, 9), (8.2, 7), (9.2, 8), (11.2, 6), (13.95, 6), (17.2, 9)):   # shakes
        d = t - hit
        if 0 <= d < 0.4:
            k = amp * (1 - d / 0.4) ** 2
            c[0] += k * math.sin(d * 75); c[1] += k * math.cos(d * 62)
    return c


def scr(p, c):
    return (540 + (p[0] - c[0]) * c[2], 960 + (p[1] - c[1]) * c[2])


def share(keys, t):
    if t < keys[0][0] or t > keys[-1][0]:
        return None
    return float(np.interp(t, [k[0] for k in keys], [k[1] for k in keys]))


def reach(s):
    return math.hypot(P[0] - s[0], (P[1] - s[1]) / SQ)


def flash(t):
    v = 0.0
    for t0, _, _t1, *_ in BOLTS:
        d = t - t0
        if 0 <= d < 0.6:
            v = max(v, (1 - d / 0.6) ** 1.5 * (0.55 if 0.10 < d < 0.16 else 1))
    if 3.02 <= t < 4.6:
        v = max(v, 0.55 * (1 - (t - 3.02) / 1.58))
    if 0.3 < t < 4.3:
        v = max(v, 0.16)
    return v


def mixc(a, b, k):
    return tuple(int(a[i] + (b[i] - a[i]) * k) for i in range(3))


def poly(img, pts, col):
    cv2.fillPoly(img, [np.round(np.asarray(pts, float) * 16).astype(np.int32)], col, cv2.LINE_AA, 4)


def line(img, pts, col, w, closed=False):
    cv2.polylines(img, [np.round(np.asarray(pts, float) * 16).astype(np.int32)], closed, col, max(1, int(round(w))), cv2.LINE_AA, 4)


def ell(img, p, rx, ry, col, w=-1, a0=0, a1=360, turn=0):
    cv2.ellipse(img, (int(p[0] * 16), int(p[1] * 16)), (max(1, int(rx * 16)), max(1, int(ry * 16))), turn, a0, a1, col, w if w < 0 else max(1, int(round(w))), cv2.LINE_AA, 4)


def crest(i, x):
    base, amp, wl = ((1458, 7, 640), (1083, 26, 760), (925, 24, 610), (790, 20, 520))[i]
    foot = 574 if i == 1 else 697 if i == 2 else 800
    return base + 3 * (i == 1) + (amp * (1 - np.cos((x - foot) * 2 * math.pi / wl)) if i else amp * np.sin(x / 95.0))


def bolt_path(foot, dx, seed):
    r = np.random.default_rng(seed)
    top = (foot[0] + dx, 330.0)
    n = 5 + int((foot[1] - 330) / 95)
    u = np.linspace(0, 1, n)
    off = r.uniform(24, 58, n) * np.where(np.arange(n) % 2, 1, -1)
    off[0] = off[-1] = 0
    if foot is K[2]:
        off *= .62
    return np.column_stack([top[0] + (foot[0] - top[0]) * u + off, top[1] + (foot[1] - top[1]) * (u + r.uniform(-.02, .02, n) * (u > 0) * (u < 1))])


def child(img, t, c, lit):
    z = c[2]
    run = RUN[0] < t < RUN[1]
    u = core.clamp01((t - RUN[0]) / (RUN[1] - RUN[0]))
    u = u * u * (1.6 - 0.6 * u)
    x = P[0] + (HOUSE - 10 - P[0]) * u
    if t >= RUN[1] + 0.3:
        return
    ph = t * 17
    y = GROUND - (abs(math.sin(ph)) * 16 if run else 0)
    lean = 20 if run else 0
    jolt = 0
    for h in (8.2, 11.2, 13.95):
        if 0 <= t - h < 0.45:
            jolt = 9 * (1 - (t - h) / 0.45) * math.sin((t - h) * 60)
    W = lambda px, py: scr((x + px + lean * (-py / 200) + jolt * (-py / 200), y + py), c)
    coat, dark = mixc((86, 176, 158), (190, 255, 232), lit), mixc((48, 112, 108), (110, 200, 180), lit)
    skin, boot = mixc((226, 170, 138), (255, 232, 205), lit), (24, 26, 58)
    for s in (0, 1):      # legs
        sw = math.sin(ph + s * math.pi) * 34 if run else (-14 if s else 14)
        lift = max(0, math.cos(ph + s * math.pi)) * 20 if run else 0
        line(img, [W((-12, 12)[s], -62), W(sw, -14 - lift)], boot, 20 * z)
        ell(img, W(sw + 8, -9 - lift), 21 * z, 10 * z, mixc(COR, (255, 190, 150), lit * .6))
    poly(img, [W(-30, -160), W(30, -160), W(52, -50), W(-52, -50)], coat)
    poly(img, [W(-30, -160), W(-8, -160), W(-20, -50), W(-52, -50)], dark)
    line(img, [W(-50, -52), W(50, -52)], dark, 6 * z)
    # the arm: hanging, or up and beating each second while counting
    if run:
        a = math.sin(ph) * 40
        arm = [W(4, -140), W(28 + a * .5, -110), W(46 + a, -118)]
    elif 9.8 < t < 13.0 or 13.3 < t < 15.0:
        k = core.smoothstep(min(1, (t - (9.8 if t < 13 else 13.3)) / 0.25))
        b = 9 * abs(math.sin((t - 9.25) * math.pi / 0.65))
        arm = [W(8, -140), W(8 + 40 * k, -104 - 6 * k), W(12 + 50 * k, -84 - (78 + b) * k)]
    else:
        arm = [W(8, -140), W(20, -106), W(14, -76)]
    line(img, arm, dark, 21 * z)
    ell(img, arm[-1], 12 * z, 12 * z, skin)
    # hood, face, eye toward the storm
    ell(img, W(0, -196), 50 * z, 52 * z, coat)
    poly(img, [W(-46, -212), W(-12, -262), W(20, -240)], coat)
    ell(img, W(13, -194), 34 * z, 37 * z, dark)
    ell(img, W(17, -193), 29 * z, 32 * z, skin)
    blink = t % 3.1 > 2.98 and not lit > .3
    wide = 1.4 if lit > .25 else 1
    for ex in (16, 36):
        ell(img, W(ex, -200), 4.2 * z * wide, (1 if blink else 6 * wide) * z, (24, 26, 58))
    if lit > .25 or 8.2 <= t < 8.7:
        ell(img, W(27, -178), 5 * z, 7 * z, (130, 50, 60))
    else:
        line(img, [W(20, -179), W(27, -176), W(34, -179)], (130, 60, 60), 3 * z)
    ell(img, W(13, -170), 5 * z, 3 * z, mixc(skin, COR, .5))


def panel(img, t, c, lit):
    z = c[2]
    B = lambda px, py: scr((HOUSE + px, GROUND + py), c)
    op = core.smoothstep((t - 16.2) / .4) * (1 - core.smoothstep((t - 17.04) / .16))
    e = 42 - 104 * (1 - op)
    if op < .98:
        poly(img, [B(42, 2), B(42, -272), B(e, -272 - 8 * op), B(e, 2 + 8 * op)], mixc((44, 118, 108), MINT, .35 + .3 * lit))
        ell(img, B(e + 14 * (1 - op), -92), 5 * z, 5 * z, (255, 196, 120))


def house(img, fx, t, c, lit):
    z = c[2]
    B = lambda px, py: scr((HOUSE + px, GROUND + py), c)
    if B(-300, 0)[0] > 1150:
        return
    wall, roof = mixc((62, 72, 142), (140, 152, 220), lit), mixc((34, 40, 92), (90, 100, 170), lit)
    warm = (255, 196, 120)
    poly(img, [B(120, -450), B(165, -450), B(165, -330), B(120, -330)], roof)
    poly(img, [B(-185, 4), B(-185, -305), B(185, -305), B(185, 4)], wall)
    poly(img, [B(-225, -298), B(0, -462), B(225, -298)], roof)
    ell(img, B(0, -360), 25 * z, 27 * z, warm)
    for q in (-1, 1):
        if q < 0:
            continue
        poly(img, [B(75, -200), B(155, -200), B(155, -95), B(75, -95)], warm)
        line(img, [B(115, -200), B(115, -95)], wall, 6 * z)
        line(img, [B(75, -143), B(155, -143)], wall, 6 * z)
    if t > RUN[1] + .3:   # safe inside, at the window
        ell(img, B(115, -138), 29 * z, 32 * z, (60, 140, 125)); ell(img, B(113, -133), 19 * z, 22 * z, (240, 190, 155))
        for ex in (104, 117):
            ell(img, B(ex, -137), 2.6 * z, 4 * z, (24, 26, 58))
        poly(img, [B(80, -95), B(90, -112), B(140, -112), B(150, -95)], (60, 140, 125))
    # the door swings open for the runner and shuts behind
    op = core.smoothstep((t - 16.2) / .4) * (1 - core.smoothstep((t - 17.04) / .16))
    poly(img, [B(-62, 2), B(-62, -272), B(42, -272), B(42, 2)], warm)
    panel(img, t, c, lit)
    if op > 0:
        poly(fx, [B(-62, 2), B(42, 2), B(-10, 60), B(-330, 60)], tuple(int(v * .35 * op) for v in warm))
    poly(fx, [B(75, -200), B(155, -200), B(155, -95), B(75, -95)], (90, 60, 25))


@kind(arrive="none", sound="none", moves=True)
def storm(ctx: Ctx, el: Element) -> None:
    """The whole world: sky, hills, bolt, sound rings, child, house, rain, and cloud. No fields."""
    t, W, H = ctx.t, ctx.W, ctx.H
    c, L = cam(t), flash(t)
    z = c[2]
    top, low = np.array(mixc((13, 18, 51), (52, 58, 128), L), float), np.array(mixc((66, 76, 156), (150, 160, 232), L), float)
    hor = scr((0, 830), c)[1]
    g = np.clip(np.arange(H) / hor, 0, 1)[:, None] ** 1.6
    img = np.repeat((top * (1 - g) + low * g).astype(np.uint8)[:, None, :], W, 1).copy()
    fx = np.zeros_like(img)
    xs = np.arange(-400, 2300, 14.0)
    cols = [(18, 23, 62), (32, 41, 102), (43, 54, 124), (55, 67, 142)]
    lit_by = [(56, 64, 132), (92, 104, 184), (112, 124, 204), (132, 144, 220)]

    def hill(i):
        pts = np.column_stack([540 + (xs - c[0]) * z, 960 + (crest(i, xs) - c[1]) * z])
        poly(img, np.vstack([pts, [[pts[-1][0], H + 900], [pts[0][0], H + 900]]]), mixc(cols[i], lit_by[i], L * .8))
        r = np.random.default_rng(40 + i)
        if i:
            s = (0, 1.0, .62, .42)[i]
            for x in r.uniform(-350, 2250, 46):
                if min(abs(x - k[0]) for k in K) < 75 + 40 * s:
                    continue
                y, h = crest(i, x) + 6, r.uniform(38, 74) * s
                sway = math.sin(t * 2.2 + x) * 3 * s
                q = [scr((x - h * .3, y), c), scr((x + sway, y - h), c), scr((x + h * .3, y), c)]
                if -60 < q[1][0] < W + 60:
                    poly(img, q, mixc(cols[i], lit_by[i], L * .8))
        line(img, pts, mixc(cols[i], lit_by[i], .35 + .65 * L), 3 * z)

    def bolts():
        for t0, foot, t1, dx, seed in BOLTS:
            if not t0 <= t + 1e-6 < t1:
                continue
            grow = min(1, .55 + (t - t0) / .07 * .45)
            fade = core.clamp01((t1 - t) / .45) * (.86 + .14 * math.sin(t * 41))
            pts = core.cut_path(bolt_path(foot, dx, seed), grow)
            s = np.array([scr(p, c) for p in pts])
            far = .8 if foot is K[2] else 1
            line(fx, s, tuple(int(v * .75 * fade) for v in YEL), 40 * far * z)
            line(img, s, YEL, 21 * far * z * fade)
            line(img, s, (255, 252, 232), 9 * far * z * fade)
            for j in (4, 6):
                if j < len(pts) - 1 and grow >= 1 and scr(pts[j], c)[1] > 640 and far == 1:
                    q = pts[j]; sg = -1 if j == 2 else 1
                    br = np.array([scr(p, c) for p in (q, (q[0] + sg * 52, q[1] + 46), (q[0] + sg * 48, q[1] + 84), (q[0] + sg * 98, q[1] + 134))])
                    line(img, br, YEL, 8 * far * z * fade)
            if grow >= 1:
                f = scr(foot, c)
                ell(fx, f, 95 * far * z, 42 * far * z, tuple(int(v * .6 * fade) for v in YEL))

    hill(3)
    far_bolt = any(b[1] is K[2] and b[0] <= t < b[2] for b in BOLTS)
    if far_bolt:
        bolts()
    hill(2); hill(1)
    if not far_bolt:
        bolts()
    hill(0)
    # puddles in the foreground answer the sky
    for px, py, w in ((620, 1560, 150), (250, 1690, 120), (790, 1750, 190), (1020, 1600, 130), (1420, 1640, 170)):
        q = scr((px, py), c)
        ell(img, q, w * z, w * .16 * z, mixc((44, 54, 118), (150, 158, 214), L))
        for j in range(2):
            u = (t * 1.3 + j * .5 + px * .01) % 1
            ell(img, (q[0] + (j - .5) * w * .7 * z, q[1]), w * .35 * u * z, w * .05 * u * z, mixc((120, 134, 206), (44, 54, 118), u), 2)
    house(img, fx, t, c, L)
    # the way from the storm to the child, one straight line up the hills
    a0, _k1, k3 = (345.0, 1379.0), K[0], K[2]
    end = None
    if 6.2 < t < 8.7:
        end, v = core.smoothstep((t - 6.2) / 2.0) * .518, core.clamp01((8.7 - t) / .2)
    elif 11.9 < t < 15.4:
        end, v = core.smoothstep((t - 11.9) / .4) * .518 + core.smoothstep((t - 13.9) / .6) * .482, core.clamp01((15.4 - t) / .2)
    if end:
        tmp = img.copy()
        for q in np.arange(0, end, .036):
            q2 = min(end, q + .02)
            line(img, [scr((a0[0] + (k3[0] - a0[0]) * w, a0[1] + (k3[1] - a0[1]) * w), c) for w in (q, q2)], (255, 246, 227), 7 * z * (1 - .45 * q))
        cv2.addWeighted(img, v, tmp, 1 - v, 0, img)
    # sound: a coral front with echoes behind it
    for s, keys in RINGS:
        u = share(keys, t)
        if u is None:
            continue
        fade = core.clamp01((keys[-1][0] - t) / .4)
        r, o = reach(s) * u, scr(s, c)
        r = max(r, 16 * min(1, (t - keys[0][0]) / .1))
        for j in range(5):
            rj = r - j * min(34, r * .24)
            if rj < 8:
                continue
            wob = 1 + .012 * math.sin(t * 30 + j)
            w = (15, 9, 7, 5, 4)[j] * z * (.55 + .45 * min(1, r / 120))
            k = (1, .75, .55, .38, .25)[j] * fade
            tmp = img.copy() if k < 1 else None
            ell(img, o, rj * z * wob, rj * SQ * z * wob, COR, w)
            if tmp is not None:
                cv2.addWeighted(img, k, tmp, 1 - k, 0, img)
        ell(fx, o, r * z, r * SQ * z, tuple(int(v * .5 * fade) for v in COR), 26 * z)
    lit = L
    # light: across the whole gap in three frames
    if 3.0 <= t < 4.45:
        u = min(1, (t - 3.0) / .1)
        k = 1 if t < 3.6 else 1 - (t - 3.6) / .85
        a, b = scr(K[0], c), scr((P[0] + 45, P[1] - 60), c)
        e = (a[0] + (b[0] - a[0]) * u, a[1] + (b[1] - a[1]) * u)
        n = np.array([-(b[1] - a[1]), b[0] - a[0]]); n = n / np.hypot(*n)
        poly(fx, [a, np.array(e) + n * 85 * u, np.array(e) - n * 85 * u], tuple(int(v * .5 * k) for v in YEL))
        tmp = img.copy(); line(img, [a, e], YEL, 13 * z); cv2.addWeighted(img, k, tmp, 1 - k, 0, img)
        lit = max(lit, k * .9 if u >= 1 else 0)
    child(img, t, c, lit)
    if t > RUN[1]:
        panel(img, t, c, lit)
    # rain
    r = np.random.default_rng(5)
    n = 150
    x0, y0, sp = r.uniform(0, W + 300, n), r.uniform(0, H, n), r.uniform(.7, 1.3, n) * 1700
    yy = (y0 + sp * t) % (H + 160) - 80
    xx = (x0 - yy * .16 - c[0] * .35) % (W + 60) - 30
    rain = np.zeros((H, W), np.uint8)
    for x, y, s in zip(xx, yy, sp / 30):
        cv2.line(rain, (int(x), int(y)), (int(x + s * .16), int(y - s)), 255, 2, cv2.LINE_AA)
    img = cv2.add(img, cv2.merge([(rain * .15).astype(np.uint8), (rain * .18).astype(np.uint8), (rain * .28).astype(np.uint8)]))
    # the cloud holds the words
    shift = -(c[0] - 540) * .25
    low_y = 538
    r = np.random.default_rng(9)
    for layer, (dy, col, hot) in enumerate((((46), (46, 54, 116), (170, 172, 222)), (0, (24, 30, 74), (52, 58, 116)))):
        cc = mixc(col, hot, L)
        cv2.rectangle(img, (0, 0), (W, int(low_y + dy - 40)), cc, -1)
        for x in np.arange(-500, 1700, 150):
            rr = r.uniform(82, 128)
            ell(img, (x + shift * (1 - .3 * layer) + 14 * math.sin(t * .8 + x), low_y + dy - 48), rr * 1.12, rr * .78, cc)
    fx[:int(low_y + 30)] = 0   # nothing in the world shines over the words
    for t0, foot, t1, dx, _ in BOLTS:   # the cloud glows where the bolt leaves it
        if t0 <= t < t1:
            ell(fx, (scr((foot[0] + dx * .7, 0), c)[0], low_y + 60), 130, 26, tuple(int(v * .5 * min(1, (t1 - t) / .4)) for v in YEL))
    small = cv2.GaussianBlur(cv2.resize(fx, (W // 4, H // 4), interpolation=cv2.INTER_AREA), (0, 0), 9)
    img = cv2.add(img, cv2.resize(small, (W, H), interpolation=cv2.INTER_LINEAR))
    ctx.canvas[:] = img.astype(np.float32)


@kind(arrive="none", sound="none", text=True, required=("lines", "times"), leave="fade")
def say(ctx: Ctx, el: Element) -> None:
    """The spoken words in the cloud, each on its frame. Fields: `lines` ([[word, role or null], ...] a line), `times` (seconds, a word each), `size`."""
    size = int(el.get("size", 100))
    lines = el["lines"]
    face = ctx.style.font_role("title")
    sp = .24
    wide = max(sum(core.text_width(w, face, size) for w, _ in ln) + sp * size * (len(ln) - 1) for ln in lines)
    size = int(size * min(1, 850 / wide))
    step, i = size * 1.08, 0
    y0 = 396 - step * (len(lines) - 1) / 2
    tf = ctx.transform(el, 0, 0)
    for n, ln in enumerate(lines):
        ws = [core.text_width(w, face, size) for w, _ in ln]
        x = 495 - (sum(ws) + sp * size * (len(ln) - 1)) / 2
        for (w, role), wd in zip(ln, ws):
            a = (ctx.t - el["times"][i] + .067) / .2
            i += 1
            if a > 0:
                a = min(1, a)
                p = ctx.piece(("say", w, role, size), lambda w=w, role=role: core.text_piece(w, face, size, ctx.color(role or "ink")))
                s = .6 + .4 * core.ease_out_back(a) if role else .86 + .14 * core.ease_out(a)
                ctx.lay(p, tf, (x + wd / 2, y0 + n * step + (1 - a) * 14), scale=s, opacity=min(1, a * 2.5), el=el, text=True)
            x += wd + sp * size


def pin(ctx, el, text, size, xy, fill, ink, pad=(30, 12)):
    """A rounded plate with letters on it, laid at a screen point."""
    def make():
        tp = core.text_piece(text, ctx.style.font_role("title"), size, ctx.color(ink))
        h, w = tp.shape[:2]
        H, Wd = size + 2 * pad[1] + 8, max(w + 2 * pad[0] - 8, size + 2 * pad[1] + 8)
        m = np.zeros((H * 2, Wd * 2), np.uint8)
        cv2.circle(m, (H, H), H - 2, 255, -1, cv2.LINE_AA); cv2.circle(m, (2 * Wd - H, H), H - 2, 255, -1, cv2.LINE_AA)
        cv2.rectangle(m, (H, 2), (2 * Wd - H, 2 * H - 3), 255, -1)
        plate = core.rgba(cv2.resize(m, (Wd, H), interpolation=cv2.INTER_AREA), ctx.color(fill))
        a = tp[..., 3] > (tp[..., 3].max() * .4)
        ys = np.where(a.any(1))[0]; xs = np.where(a.any(0))[0]
        return core.over(plate, tp, int(Wd / 2 - (xs[0] + xs[-1]) / 2), int(H / 2 - (ys[0] + ys[-1]) / 2))
    ctx.put(el, ctx.piece(("pin", el.id, text), make), *xy)


@kind(arrive="pop", sound="pop", text=True, leave="pop", required=("text", "at_world"))
def sign(ctx: Ctx, el: Element) -> None:
    """A plate standing at a spot of the storm's world. Fields: `text`, `at_world` ([x, y]), `fill`, `ink` (roles), `size`."""
    pin(ctx, el, str(el["text"]), int(el.get("size", 54)), scr(el["at_world"], cam(ctx.t)), el.get("fill", "sheet"), el.get("ink", "on-sheet"))


@kind(arrive="pop", sound="none", text=True, moves=True, leave="fade", required=("steps",))
def tally(ctx: Ctx, el: Element) -> None:
    """The count of seconds, a big coral number that beats on each step. Fields: `steps` ([[second, number], ...]), `xy` (screen)."""
    now = [s for s in el["steps"] if s[0] <= ctx.t + 1e-6]
    if not now:
        return
    t0, n = now[-1]
    a = min(1, (ctx.t - t0) / .22)
    face = ctx.style.font_role("title")
    num = ctx.piece(("n", n), lambda: core.text_piece(str(n), face, 290, ctx.color("accent"), stroke=12, stroke_color=ctx.color("on-sheet"), margin=16))
    lab = ctx.piece(("l", n == 1), lambda: core.text_piece("second" if n == 1 else "seconds", face, 72, ctx.color("ink"), stroke=8, stroke_color=ctx.color("on-sheet"), margin=12))
    tf = ctx.transform(el, *el.get("xy", [745, 1230]), arrive="none")
    ctx.lay(num, tf, scale=1.28 - .28 * core.ease_out(a), el=el, text=True)
    ctx.lay(lab, tf, (0, 165), el=el, text=True)


@kind(arrive="none", sound="slap")
def hit(ctx: Ctx, el: Element) -> None:
    """A sound with nothing drawn. Fields: `sound`."""


KINDS = {"storm": storm, "say": say, "sign": sign, "tally": tally, "hit": hit}
