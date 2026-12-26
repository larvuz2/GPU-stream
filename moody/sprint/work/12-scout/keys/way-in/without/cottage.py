# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""One winter kitchen in cut paper: its room, its door, two pots, and four puppets that act on named beats.

Every kind reads `beats`, a list of `{"name", "at", "to", "dur", "sound"}`; a beat's `to` moves the puppet there
(px right of the hearth). Shapes are authored in px at zoom 1, y down, standing on the origin.
"""
import math
import cv2
import numpy as np
from motionkit import core, stagecraft as sc
from motionkit.camera import Pyramid
from motionkit.elements import SoundEvent, kind
from motionkit.styles import theater as th

MAT = {**sc.ROLES, "wall": (143, 163, 140), "wall2": (132, 152, 131), "floor": (186, 137, 96), "floor2": (170, 121, 84), "wood": (138, 88, 60),
       "night": (41, 59, 96), "skin": (238, 192, 158), "nose": (222, 150, 125), "bear": (126, 80, 58), "bear2": (108, 67, 50), "iron": (66, 62, 68),
       "copper": (205, 122, 72), "copper2": (178, 96, 58), "soup": (232, 176, 76), "soup2": (243, 200, 110), "fire": (240, 140, 50), "flame": (252, 206, 92),
       "carrot": (232, 122, 44), "onion": (214, 160, 170), "red": (196, 62, 52)}
C, G = 1620.0, 1498.0
color = lambda m: MAT.get(m, MAT["charcoal"])
E, R, P = sc.ellipse, sc.rounded, sc.poly


def cut(pts, mat, edge="cut", **k):
    return sc.Cut(np.asarray(pts, np.float32), mat, edge, **k)


def dot(x, y, r, mat="charcoal"):
    return cut(E(x, y, r, r, 18), mat, "clean")


def rot(cuts, deg, x, y):
    for c in cuts:
        c.points = sc.turned(c.points, deg, x, y)
    return cuts


def limb(a, b, r0, r1, l, bend, mat):
    """A two-part arm from `a` reaching `b`, its elbow to the `bend` side."""
    a, b = np.array(a, float), np.array(b, float)
    d = b - a
    n = max(1.0, math.hypot(*d))
    if n > 2 * l:
        b, n = a + d / n * 2 * l, 2 * l
    h = math.sqrt(max(0, l * l - n * n / 4))
    e = (a + b) / 2 + np.array([-d[1], d[0]]) / max(1.0, math.hypot(*d)) * h * bend
    m = (r0 + r1) / 2
    return [cut(sc.capsule(a, e, r0, m), mat, pins=(tuple(a),)), cut(sc.capsule(e, b, m, r1), mat, pins=(tuple(e),))], b


def beats(el):
    return {b["name"]: el.cue(b["at"]) for b in el.get("beats", [])}


def events(el, scene):
    return [SoundEvent(b["sound"], scene.cue(b["at"]) + i * 5, 0, b.get("gain", 1.0)) for b in el.get("beats", []) if b.get("sound") for i in range(b.get("times", 1))]


def track(el, f):
    """Where the puppet is and how far into a step: `(x, walking 0..1)`."""
    x, w = float(el.get("x", 0)), 0.0
    for b in el.get("beats", []):
        if "to" in b:
            p = core.progress(f, el.cue(b["at"]), b.get("dur", 18))
            if 0 < p < 1:
                w = math.sin(math.pi * p)
            x = core.lerp(x, b["to"], core.smoothstep(p))
    return x, w


def lay(ctx, el, cuts, x, y, scale=1.0, angle=0.0, tag=0):
    z = th.zoom_step(ctx.zoom)
    k = z * scale

    def make():
        out = [cut(c.points * k, c.material, c.edge, shadow=c.shadow, shade=c.shade, pins=tuple((a * k, b * k) for a, b in c.pins), holes=c.holes) for c in cuts]
        return th.paint_cuts(out, "paper", color, (("day", 1.0),), z)
    got = make()
    if got:
        sx, sy = ctx.to_screen((C + x, G + y))
        core.composite(ctx.canvas, got[0], sx, sy, scale=ctx.zoom / z, angle=angle, anchor=got[1])


# ---------------------------------------------------------------- the room

class Room(th.StageWorld):
    """The kitchen as one picture under the theater's camera and places."""

    def draw(self, canvas, view, f):
        if not hasattr(self, "pyr"):
            self.pyr = Pyramid(room_picture(), MAT['floor2'])
        self.pyr.render(canvas, view._replace(cx=view.cx + 60, cy=view.cy + 60))
        glow = 16 + 5 * math.sin(core.on_twos(f) * 0.9) + 3 * math.sin(core.on_twos(f) * 0.37)
        yy, xx = np.mgrid[0:canvas.shape[0]:8, 0:canvas.shape[1]:8]
        gx, gy = (C - view.cx) * view.zoom + 540, (G - 90 - view.cy) * view.zoom + 960
        g = np.exp(-(((xx - gx) / (460 * view.zoom)) ** 2 + ((yy - gy) / (420 * view.zoom)) ** 2))
        g = cv2.resize(g.astype(np.float32), (canvas.shape[1], canvas.shape[0]))
        for i, a in enumerate((2.2, 1.0, 0.1)):
            canvas[..., i] += g * glow * a


def room_picture():
    cs = [cut(sc.rect(-100, -100, 3340, 2020), "wall", "clean")]
    for i in range(0, 3300, 120):
        cs.append(cut(sc.rect(i, 0, i + 58, G - 60), "wall2", "clean", shadow=False))
    cs.append(cut(sc.rough(sc.rect(-60, G - 60, 3300, 2000), 2, 4), "floor"))
    for i, y in enumerate((1505, 1590, 1690, 1810)):
        cs.append(cut(sc.rect(-50, y, 3290, y + 5), "floor2", "clean"))
        for x in range(-40 + i * 170, 3300, 610):
            cs.append(cut(sc.rect(x, y, x + 5, y + 110), "floor2", "clean"))
    cs += [cut(sc.rough(E(C + 40, 1640, rx, ry, 90), 3, 5), m) for rx, ry, m in ((520, 112, "red"), (470, 96, "cream"), (440, 86, "red"), (250, 46, "ochre"), (225, 39, "red"))]
    cs.append(cut(sc.rect(-60, G - 100, 3300, G - 56), "wood"))
    # the chimney hood over the hearth
    cs += [cut(sc.rough(P((C - 95, -40), (C + 95, -40), (C + 95, 640), (C + 185, 800), (C - 185, 800), (C - 95, 640)), 3, 8), "stone"),
           cut(R(C - 205, 790, C + 205, 836, 8), "wood")]
    # window with a night outside, and a shelf
    wx = C - 440
    cs += [cut(R(wx - 145, 640, wx + 145, 980, 10), "wood"), cut(sc.rect(wx - 118, 666, wx + 118, 954), "night"),
           cut(E(wx + 50, 735, 32, 32), "cream", "clean"), cut(sc.smooth_poly([(wx - 118, 954), (wx - 118, 900), (wx - 40, 870), (wx + 40, 905), (wx + 118, 880), (wx + 118, 954)]), "white"),
           cut(sc.rect(wx - 6, 660, wx + 6, 960), "wood"), cut(sc.rect(wx - 124, 804, wx + 124, 816), "wood"), cut(R(wx - 165, 972, wx + 165, 1000, 6), "wood")]
    # doorway
    dx = C + 430
    cs += [cut(R(dx - 185, 690, dx + 185, G - 40, 14), "wood"), cut(sc.rect(dx - 152, 724, dx + 152, G - 40), "night"),
           cut(sc.rough(sc.smooth_poly([(dx - 152, G - 40), (dx - 152, G - 190), (dx - 40, G - 230), (dx + 70, G - 180), (dx + 152, G - 215), (dx + 152, G - 40)]), 3, 3), "white")]
    cs += [dot(dx + a, b, 5, "white") for a, b in ((-110, 780), (-60, 900), (20, 820), (90, 940), (110, 790), (-90, 1040), (40, 1080), (-20, 990))]
    # herbs and pans on hooks right of the hood
    for x in (C - 250, C + 235):
        cs.append(cut(sc.capsule((x, 820), (x, 900), 3, 3), "charcoal"))
        cs += [cut(sc.capsule((x, 890), (x + a, 975), 6, 13), ("moss", "leaf", "moss")[j]) for j, a in enumerate((-28, 26, 0))]
    p = sc.paint_paper(cs, color, th.paper_light(1.0), clip=(-60, -60, 3300, 1990))
    return p.rgba[..., :3].copy()


def build_world(scene, size):
    return Room(th.stage_of(size), "paper", scene, sc.ROLES["cream"], sc.ROLES["cream"], sc.ROLES["cream"])


def overlay(ctx, canvas, f):
    """Warm, darker corners: the lamp's reach."""
    v = ctx.piece("vignette", lambda: vignette(ctx.W, ctx.H))
    canvas *= v


def vignette(w, h):
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    d = ((xx / w - .5) * 1.5) ** 2 + ((yy / h - .55) * 1.35) ** 2
    k = np.clip(1.03 - 0.46 * np.clip(d - .12, 0, 1), 0, 1.03)
    return np.dstack([k, k ** 1.1, k ** 1.15]).astype(np.float32)


# ---------------------------------------------------------------- things

def carrot():
    return [cut(sc.capsule((0, -48), (a, -88), 6, 9), "leaf") for a in (-22, 20, 0)] + [cut(sc.smooth_poly([(-22, -48), (0, -56), (22, -48), (14, 10), (0, 62), (-14, 10)]), "carrot"),
            cut(sc.rect(-14, -18, 4, -13), "copper2", "clean"), cut(sc.rect(-4, 8, 11, 13), "copper2", "clean")]


def onion():
    return [cut(sc.capsule((0, -34), (a, -84), 6, 7), "leaf") for a in (-18, 16)] + [cut(sc.smooth_poly([(0, -52), (18, -30), (46, 2), (30, 38), (0, 46), (-30, 38), (-46, 2), (-18, -30)]), "onion"),
            cut(sc.capsule((-16, -20), (-20, 26), 2, 2), "cream", "clean"), cut(sc.capsule((14, -20), (18, 26), 2, 2), "cream", "clean")]


def chair():
    """The bear's own chair, far too small, seat at -92."""
    return [cut(R(-52, -210, -36, 0, 5), "copper2", shade=.15), cut(R(36, -210, 52, 0, 5), "copper2", shade=.15)] + [cut(R(-50, y, 50, y + 20, 6), "red") for y in (-202, -164)] + [
        cut(R(-62, -104, 62, -80, 8), "red"), cut(R(-58, -84, -42, 0, 5), "red"), cut(R(42, -84, 58, 0, 5), "red"), cut(sc.smooth_poly([(0, -176), (14, -192), (24, -178), (0, -152), (-24, -178), (-14, -192)]), "cream", "clean")]


def spoon():
    return [cut(sc.capsule((0, 0), (0, -120), 7, 8), "wood"), cut(E(0, -142, 24, 32), "wood"), cut(E(0, -142, 15, 22), "bear2", "clean")]


THINGS = {"carrot": carrot, "onion": onion}


@kind(arrive="none", sound=None, fixed=False, events=events, layer=1)
def door(ctx, el):
    """The door's leaf. `spans`: `[{"at", "shut"}]` it stands open between; `knock` cues shake it. `beats` carry the sounds."""
    f = ctx.ft
    o = 0.0
    for s in el.get("spans", []):
        a, b = el.cue(s["at"]), el.cue(s["shut"])
        o = max(o, core.ease_out(core.progress(f, a, 5)) * (1 - core.smoothstep(core.progress(f, b, 8))))
    k = beats(el).get("knock", 0)
    n = f - k
    jolt = 9 * (1 - (n % 5) / 5) if 0 <= n < 15 else 0
    w = 304 * (1 - o) + 34 * o
    h, sk = 734, 46 * o
    x1 = 582
    q = lambda u, v: (x1 - w * (1 - u), -40 - h * (1 - v) + (sk * (1 - u) * (1 if v > .5 else -1)))
    cs = [cut([q(0, 0), q(1, 0), q(1, 1), q(0, 1)], "terracotta")]
    for u in (.33, .66):
        cs.append(cut([q(u, .01), q(u + .015, .01), q(u + .015, .99), q(u, .99)], "copper2", "clean"))
    cs += [cut([q(0, v), q(1, v), q(1, v + .06), q(0, v + .06)], "copper2") for v in (.12, .8)]
    if o < .7:
        cs.append(dot(*q(.12, .52), 15, "ochre"))
    lay(ctx, el, cs, jolt, 0)
    if 0 <= n < 22:
        for i in range(3):
            if n >= i * 5:
                a = math.radians(205 + i * 22)
                mx, my = 250 + math.cos(a) * 70, -470 + math.sin(a) * 90
                lay(ctx, el, [cut(sc.capsule((0, 0), (math.cos(a) * 58, math.sin(a) * 58), 8, 13), "white")], mx, my)


@kind(arrive="none", sound=None, fixed=False, layer=1)
def table(ctx, el):
    """A small table with one bowl and one spoon on the `one` beat."""
    lay(ctx, el, [cut(R(-88, -230, -66, 0, 5), "wood"), cut(R(66, -230, 88, 0, 5), "wood"), cut(R(-125, -262, 125, -226, 8), "copper2")], -500, 40)
    n = ctx.ft - beats(el)["one"]
    if n >= 0:
        s = core.pop(n)
        lay(ctx, el, [cut(sc.capsule((36, -40), (92, -92), 6, 8), "wood"), cut(E(0, -50, 68, 15), "soup"), cut(sc.smooth_poly([(-70, -50), (70, -50), (44, -8), (24, 0), (-24, 0), (-44, -8)]), "cream"), cut(sc.rect(-56, -34, 56, -26), "deep-blue", "clean")], -500, -222, max(.05, s))


@kind(arrive="none", sound=None, fixed=False, moves=True, layer=3)
def stove(ctx, el):
    """The hearth's iron stove with its fire, and the small pot, whose soup jumps on each `plop` beat."""
    f, hop = ctx.ft, 0
    for name, at in beats(el).items():
        if name.startswith("plop") and 0 <= f - at < 12:
            hop = math.sin((f - at) / 12 * math.pi)
    fl = [math.sin(f * .8 + i * 2) for i in range(3)]
    cs = [cut(R(-120, -170, 120, -16, 14), "iron"), cut(R(-100, -20, -74, 0, 3), "charcoal"), cut(R(74, -20, 100, 0, 3), "charcoal"), cut(R(-76, -132, 76, -44, 24), "charcoal")]
    cs += [cut(sc.smooth_poly([(x - 24, -48), (x - 16, -80), (x + 3 * a, -112 - 9 * a), (x + 18, -78), (x + 24, -48)]), m, "clean") for x, a, m in zip((-34, 34, 0), fl, ("fire", "fire", "flame"))]
    cs.append(cut(R(-135, -184, 135, -164, 6), "charcoal"))
    lay(ctx, el, cs, 0, 0)
    sq = 1 + .03 * math.sin(f * .5) + .06 * hop
    top = -184 - 150 * sq
    pot = [cut(E(0, top, 122, 26), "iron"), cut(E(0, top + 2, 106, 18), "soup")]
    if hop:
        pot += [dot(-60 + 40 * i, top - hop * (50 + 28 * (i % 2)), 11, "soup2") for i in range(4)]
    lay(ctx, el, pot, 0, 0)
    lay(ctx, el, [cut(sc.smooth_poly([(-120, top + 2), (-60, top + 24), (0, top + 29), (60, top + 24), (120, top + 2), (128, -240), (92, -186), (-92, -186), (-128, -240)]), "iron"),
                  cut(E(-134, top + 46, 16, 22), "iron"), cut(E(134, top + 46, 16, 22), "iron"), cut(sc.capsule((-88, top + 52), (-92, -240), 6, 5), "stone", "clean")], 0, 0)


@kind(arrive="none", sound=None, fixed=False, moves=True, layer=5)
def steam(ctx, el):
    """Paper curls rising from `x`, `y` over `spread` px. Fields: `n` (4), `size` (1)."""
    n, size, sp = int(el.get("n", 4)), float(el.get("size", 1)), float(el.get("spread", 60))
    for i in range(n):
        p = ((ctx.ft - el.at) / 62 + i / n) % 1
        x = el["x"] + (i / max(1, n - 1) - .5) * 2 * sp
        pts = np.array([[x + math.sin(u * 5 + p * 6 + i) * 17 * size, el["y"] - p * 210 * size - u * 100 * size] for u in np.linspace(0, 1, 16)])
        pts = ctx.to_screen(pts + np.array([C, G]))
        m = np.zeros((ctx.H, ctx.W), np.uint8)
        for j in range(15):
            cv2.line(m, tuple(int(v) for v in pts[j]), tuple(int(v) for v in pts[j + 1]), 255, max(2, int(20 * size * ctx.zoom * math.sin(math.pi * (j + 1) / 17))), cv2.LINE_AA)
        core.blend_mask(ctx.canvas, m, 0, 0, MAT["white"], .62 * math.sin(math.pi * p) * core.clamp01(ctx.age(el) / 10))


@kind(arrive="none", sound=None, fixed=False, layer=2)
def toss(ctx, el):
    """A `thing` (`carrot`, `onion`) thrown from `start` to `end_at` over its time on screen."""
    p = core.clamp01((ctx.f - el.at) / max(1, el.until - el.at))
    (x0, y0), (x1, y1) = el["start"], el["end_at"]
    lay(ctx, el, rot(THINGS[el["thing"]](), -300 * p, 0, 0), core.lerp(x0, x1, p), core.lerp(y0, y1, p) - 270 * math.sin(math.pi * p) * 1.0)


@kind(arrive="none", sound=None, fixed=False, events=events, moves=True, layer=4)
def bigpot(ctx, el):
    """The bigger pot: pushed in from the left on `push`, set down on `land`."""
    b, f = beats(el), ctx.ft
    p = core.progress(f, b["push"], b["land"] - b["push"])
    x = core.lerp(-1150, 0, core.ease_out(p, 2.2))
    n = f - b["land"]
    wob = 5 * math.exp(-n / 6) * math.cos(n * .9) if n >= 0 else 5 * math.sin(f * 1.1)
    y0 = -350
    back = [cut(E(0, y0, 452, 76), "copper2"), cut(E(0, y0 + 8, 418, 58), "soup")]
    for i, (a, d) in enumerate(((-280, 6), (-120, 34), (60, 22), (230, 32), (330, 4), (-30, -6))):
        bob = 4 * math.sin(f * .16 + i)
        back.append(cut(E(a, y0 + d + bob, 34, 14), "carrot" if i % 2 == 0 else "onion"))
        back.append(cut(E(a, y0 + d + bob, 17, 6), "flame" if i % 2 == 0 else "cream", "clean"))
    front = [cut(E(-468, y0 + 150, 48, 62), "copper2", holes=()), cut(E(468, y0 + 150, 48, 62), "copper2")]
    arc = [(450 * math.cos(t), y0 + 76 * math.sin(t)) for t in np.linspace(math.pi, 0, 30)]
    front.append(cut(arc + [*[(470 * abs(math.cos(t)) ** .55 * (1 if math.cos(t) > 0 else -1), y0 + 160 + 360 * math.sin(t) ** .8) for t in np.linspace(.02, math.pi - .02, 40)]], "copper"))
    band = [(451 * math.cos(t), y0 + 80 * math.sin(t)) for t in np.linspace(math.pi, 0, 30)]
    front.append(cut(band + [(u, v + 40) for u, v in band[::-1]], "copper2"))
    front.append(cut(sc.smooth_poly([(-400, -190), (-372, -185), (-372, -70), (-335, 40), (-364, 34), (-404, -70)]), "soup2", "clean"))
    front += [dot(u, y0 + 98 * math.sqrt(max(0, 1 - (u / 470) ** 2)) + 6, 8, "flame") for u in range(-400, 401, 100)]
    lay(ctx, el, rot(back + front, wob * .35, 0, 170), x, 0)


# ---------------------------------------------------------------- the cast

def eyes(f, pts, r, look=0.0, seed=0, wide=False, happy=False, white=False):
    out = []
    shut = (f + seed * 37) % 84 < 4
    for x, y in pts:
        if happy:
            out.append(cut([(x + r * 1.5 * math.cos(t), y - r * 1.2 * math.sin(t)) for t in np.linspace(0, math.pi, 12)] + [(x + r * .9 * math.cos(t), y - r * .6 * math.sin(t)) for t in np.linspace(math.pi, 0, 12)], "charcoal", "clean"))
        elif shut:
            out.append(cut(sc.rect(x - r * 1.2, y - 2, x + r * 1.2, y + 3), "charcoal", "clean"))
        else:
            k = 1.35 if wide else 1
            if wide or white:
                out.append(dot(x, y, r * 1.9, "white"))
            out.append(dot(x + look * r * .7, y, r * (k if not wide else 1)))
            out.append(dot(x + look * r * .7 + r * .3, y - r * .35, r * .3, "white"))
    return out


def step(el, f):
    x, w = track(el, f)
    s = math.sin(f * .95)
    return x, w, s, -abs(s) * 16 * w


def came(el, ctx):
    """How far a guest has come in from the snow: a scale and a rise."""
    p = core.ease_out(core.clamp01((ctx.ft - el.at + 1) / 10))
    return .78 + .22 * p, -46 * (1 - p) + float(el.get("y", 0)) * core.clamp01((ctx.ft - el.at) / 30)


def up(b, f, amount):
    """Popping up behind the big pot's rim on `rise`, and the glad bounce after."""
    if "rise" not in b or f < b["rise"]:
        return 0.0
    n = f - b["rise"]
    return -amount * core.ease_out_back(core.clamp01(n / 9)) - 11 * abs(math.sin(max(0, n - 9) * .24))


def raised(b, f):
    return core.ease_out_back(core.progress(f, b["cheer"], 8)) if "cheer" in b and f >= b["cheer"] else 0


@kind(arrive="none", sound=None, fixed=False, moves=True, events=events, layer=2)
def oldman(ctx, el):
    """The old man. Beats: `turn`, `soup`, `small` (looks into the pot), `idea`, any with `to`, `rise`, `cheer`."""
    f, b = ctx.ft, beats(el)
    x, w, s, bob = step(el, f)
    T = lambda n: b.get(n, 9999)
    look = 1.0
    wide = T("turn") <= f < T("turn") + 26 or T("bear") <= f < T("bear") + 16
    happy = T("cheer") <= f or T("soup") <= f < T("soup") + 26 or T("idea") <= f < T("idea") + 12
    tilt = -9 if T("small") <= f < T("idea") else (5 if happy else 2 * math.sin(f * .12))
    cs = [cut(sc.capsule((-38, -190), (-42 + 30 * s * w, -22), 38, 28), "charcoal"), cut(sc.capsule((38, -190), (40 - 30 * s * w, -22), 38, 28), "charcoal")]
    cs += [cut(R(-80 + 30 * s * w, -30, 6 + 30 * s * w, 0, 14), "umber"), cut(R(6 - 30 * s * w, -30, 92 - 30 * s * w, 0, 14), "umber")]
    cs.append(cut(sc.smooth_poly([(-70, -480), (0, -500), (72, -480), (118, -340), (118, -180), (60, -140), (-60, -140), (-116, -180), (-112, -340)]), "deep-blue"))
    cs.append(cut(sc.smooth_poly([(-30, -400), (86, -400), (112, -300), (108, -130), (40, -104), (-36, -120), (-52, -280)]), "cream"))
    cs.append(cut(R(4, -250, 72, -190, 12), "stone"))
    k = raised(b, f)
    stir = f * .22
    reach = (238 + 34 * math.cos(stir), -432 + 9 * math.sin(stir))
    if w > .05 or k or T("push") <= f:
        reach = (120, -390 - 14 * s)
    if k:
        reach = (172 + 6 * math.sin(f * .5), -400 - 170 * k)
    hd = [cut(sc.smooth_poly([(-70, -560), (-84, -620), (-50, -690), (20, -704), (76, -670), (88, -610), (70, -545), (0, -510)]), "skin"),
          cut(E(-62, -596, 17, 24), "nose"),
          cut(sc.smooth_poly([(-66, -585), (-30, -566), (18, -560), (62, -572), (90, -590), (96, -520), (62, -440), (20, -396), (-24, -436), (-62, -500)]), "white", "torn"),
          cut(sc.capsule((22, -563), (-16, -548), 13, 5), "cream"), cut(sc.capsule((40, -563), (84, -548), 13, 5), "cream"),
          cut(E(38, -588, 23, 20), "nose")]
    if happy or wide:
        hd.append(cut(E(32, -535, 15, 12 if happy else 15), "umber", "clean"))
    hd += eyes(f, ((4, -622), (62, -622)), 9, look * .6, 1, wide, happy)
    br = 16 if wide else 0
    hd += [cut(sc.capsule((-14, -646 - br), (18, -652 - br), 7, 7), "white"), cut(sc.capsule((48, -652 - br), (80, -646 - br), 7, 7), "white")]
    hd += [cut(sc.smooth_poly([(-88, -640), (-78, -730), (-20, -778), (50, -756), (86, -700), (88, -645), (0, -668)]), "terracotta"),
           cut(sc.capsule((-84, -652), (84, -658), 18, 18), "ochre"), cut(E(-24, -782, 26, 26), "cream", "torn")]
    rot(hd, tilt, 0, -510)
    far, _ = limb((-70, -440), (-118, -270) if not k else (-120, -300), 34, 24, 105, 1, "deep-blue")
    arm, hand = limb((58, -432), reach, 36, 25, 118, 1 if k else -1, "deep-blue")
    tool = spoon()
    if k:
        rot(tool, 8 * math.sin(f * .5), 0, 0)
    else:
        rot(tool, 172, 0, 0)
    for c in tool:
        c.points = c.points * (1.25 if not k else 1) + np.array(hand, np.float32)
    lay(ctx, el, far + cs + hd + tool + arm + [cut(E(hand[0], hand[1], 26, 24), "skin")], x, bob + up(b, f, 40))


@kind(arrive="none", sound=None, fixed=False, moves=True, events=events, layer=4)
def fox(ctx, el):
    """The fox, facing the hearth. Beats: `show` and `toss` its carrot, `turn` round, `rise`, `cheer`."""
    f, b = ctx.ft, beats(el)
    T = lambda n: b.get(n, 9999)
    x, w, s, bob = step(el, f)
    k = raised(b, f)
    happy = bool(k) or T("toss") <= f < T("toss") + 22
    wag = 9 * math.sin(f * .3)
    tail = rot([cut(sc.smooth_poly([(-30, -70), (-110, -60), (-190, -130), (-206, -240), (-160, -290), (-120, -220), (-80, -140), (-20, -120)]), "terracotta"),
                cut(sc.smooth_poly([(-206, -240), (-160, -292), (-132, -240), (-160, -214), (-184, -200)]), "white", "torn")], wag, -30, -90)
    cs = tail + [cut(sc.capsule((-26, -80), (-30 + 26 * s * w, -14), 26, 15), "umber"), cut(sc.capsule((28, -80), (32 - 26 * s * w, -14), 26, 15), "umber")]
    cs += [cut(sc.smooth_poly([(-44, -260), (40, -260), (74, -130), (54, -50), (-54, -50), (-76, -130)]), "terracotta"), cut(sc.smooth_poly([(0, -240), (52, -226), (64, -130), (40, -60), (0, -70), (-14, -140)]), "cream")]
    hd = [cut(P((-70, -350), (-62, -470), (0, -390)), "terracotta"), cut(P((-52, -372), (-52, -436), (-18, -390)), "umber", "clean"), cut(P((14, -390), (64, -474), (78, -350)), "terracotta"), cut(P((30, -388), (58, -440), (64, -366)), "umber", "clean"),
          cut(sc.smooth_poly([(-84, -340), (-60, -396), (10, -408), (74, -386), (96, -330), (156, -292), (140, -270), (60, -248), (-30, -254), (-76, -286)]), "terracotta"),
          cut(sc.smooth_poly([(-30, -252), (20, -300), (80, -308), (156, -292), (142, -268), (60, -244)]), "white"), cut(E(154, -293, 15, 12), "charcoal")]
    hd += eyes(f, ((20, -338), (74, -340)), 9, .7, 2, T("bear") <= f < T("bear") + 18, happy)
    rot(hd, 3 * math.sin(f * .14) + (7 if T("look") <= f < T("rise") else 0), 0, -260)
    scarf = [cut(sc.capsule((-46, -254), (50, -248), 20, 20), "leaf"), cut(sc.capsule((-38, -240), (-58 + wag, -166), 16, 19), "leaf")]
    show = core.ease_out_back(core.progress(f, T("show"), 7)) if f >= T("show") else 0
    reach = (92, -170 - 14 * s * w)
    if f < T("toss"):
        reach = (112, -180 - 200 * show)
    elif f < T("toss") + 8:
        reach = (150, -250)
    if k:
        reach = (120, -230 - 150 * k)
    arm, h = limb((36, -216), reach, 20, 15, 100, -1, "terracotta")
    held = []
    if f < T("toss"):
        held = rot(carrot(), 14 * math.sin(f * .4), 0, 0)
        for c in held:
            c.points = c.points * 1.15 + np.array([h[0] + 10, h[1] - 24], np.float32)
    if k:
        held = [cut(c.points * .85 + np.array(h, np.float32), c.material, c.edge) for c in spoon()]
    side = 1 if f >= T("turn") else -1
    sc_, dy = came(el, ctx)
    mirror(ctx, el, cs + hd + scarf + held + arm + [cut(E(h[0], h[1], 18, 17), "umber")], x, dy + bob + up(b, f, 222), side, sc_)


def mirror(ctx, el, cs, x, y, side, scale=1.0):
    if side < 0:
        for c in cs:
            c.points = c.points * np.array([-1, 1], np.float32)
            c.pins = tuple((-p, q) for p, q in c.pins)
    lay(ctx, el, cs, x, y, scale)


@kind(arrive="none", sound=None, fixed=False, moves=True, events=events, layer=2)
def goose(ctx, el):
    """The goose, facing the hearth. Beats: `show` and `toss` its onion, `look` back, `rise`, `cheer`."""
    f, b = ctx.ft, beats(el)
    T = lambda n: b.get(n, 9999)
    x, w, s, bob = step(el, f)
    k = raised(b, f)
    show = core.smoothstep(core.progress(f, T("show"), 7))
    wad = 6 * s * w
    fl = 26 * abs(math.sin(f * .5)) if (T("toss") <= f < T("toss") + 14 or T("bear") <= f < T("bear") + 14) else 0
    cs = []
    for q, d in ((-26, 1), (24, -1)):
        o = 30 * s * w * d
        cs += [cut(sc.capsule((q, -100), (q + o, -16), 9, 8), "ochre"), cut(P((q + o - 14, -16), (q + o + 50, 0), (q + o - 20, 0)), "ochre")]
    cs.append(cut(sc.smooth_poly([(-190, -250), (-120, -230), (-40, -290), (50, -280), (96, -190), (50, -100), (-60, -88), (-130, -140)]), "white"))
    hx, hy = 62 + 12 * show, -470 - 34 * show + 5 * math.sin(f * .2)
    neck = [cut(sc.smooth_poly([(6, -262), (30, -350), (hx - 40, hy + 10), (hx, hy - 30), (hx + 32, hy + 10), (72, -340), (92, -190), (40, -170)]), "white")]
    hd = [cut(E(hx, hy, 50, 46), "white"), cut(P((hx + 36, hy - 18), (hx + 118, hy + 8), (hx + 36, hy + 14)), "ochre"), cut(P((hx + 34, hy + 10), (hx + 98, hy + 14 + 8 * (k > 0)), (hx + 34, hy + 28)), "copper")]
    hd += [cut(sc.smooth_poly([(hx - 58, hy + 34), (hx - 60, hy - 20), (hx - 20, hy - 62), (hx + 34, hy - 46), (hx + 4, hy - 20), (hx - 14, hy + 30)]), "rose"), cut(P((hx - 20, hy + 36), (hx + 16, hy + 74), (hx - 34, hy + 76)), "rose")]
    hd += [dot(hx - 34, hy - 14, 5, "white"), dot(hx - 22, hy - 40, 5, "white"), dot(hx - 38, hy + 14, 5, "white")]
    hd += eyes(f, ((hx + 18, hy - 8),), 9, .3, 3, T("bear") <= f < T("bear") + 18, bool(k))
    if f < T("toss"):
        hd += [cut(c.points * 1.15 + np.array([hx + 92, hy + 72], np.float32), c.material, c.edge) for c in onion()]
    wing = rot([cut(sc.smooth_poly([(30, -240), (-20, -262), (-110, -230), (-170, -196), (-90, -150), (0, -150)]), "cream", "torn")], fl, 10, -220)
    if k:
        wing = [cut(sc.smooth_poly([(30, -200), (-10, -270), (-60, -330 - 90 * k), (-90, -320 - 90 * k), (-70, -230), (-10, -170)]), "cream", "torn")]
    side = 1 if T("look") <= f else -1
    s_, dy = came(el, ctx)
    mirror(ctx, el, rot(neck + hd + cs + wing, wad, 0, 0), x, dy + bob + up(b, f, 150), side, s_)


@kind(arrive="none", sound=None, fixed=False, moves=True, events=events, layer=2)
def bear(ctx, el):
    """The bear, facing the hearth. Beats: `empty` (shows bare paws), `chair` (lifts it), `set`, `sit`, `cheer`."""
    f, b = ctx.ft, beats(el)
    T = lambda n: b.get(n, 9999)
    x, w, s, bob = step(el, f)
    k = raised(b, f)
    sit = core.smoothstep(core.progress(f, T("sit"), 7))
    n = f - T("sit") - 7
    sq = 1 + (.05 * math.exp(-n / 5) * math.cos(n) if n >= 0 else 0)
    down = 22 * sit
    y = lambda v: v + down
    set_ = core.smoothstep(core.progress(f, T("set"), 7))
    lift = core.ease_out_back(core.progress(f, T("chair"), 7)) if f >= T("chair") else 0
    shrug = core.smoothstep(core.progress(f, T("empty"), 8)) * (1 - core.smoothstep(core.progress(f, T("chair") - 5, 5)))
    legs = []
    for q, d in ((-72, 1), (72, -1)):
        o = 34 * s * w * d
        kx = q * (1 + 1.45 * sit); q = q * (1 + .55 * sit)
        legs += [cut(sc.capsule((q, y(-220)), (kx + o, -44), 74 - 10 * sit, 54), "bear2"), cut(E(kx + o + 14, -26, 66, 28), "bear2")]
    body = [cut(sc.smooth_poly([(-110, y(-640)), (0, y(-668)), (110, y(-640)), (192, y(-420)), (180, y(-220)), (90, y(-140)), (-90, y(-140)), (-180, y(-220)), (-192, y(-420))]) * np.array([sq, 1]), "bear"),
            cut(E(24, y(-350), 118, 158), "copper2"), cut(E(24, y(-350), 104, 144), "ochre", "clean")]
    ny = y(-740) + 5 * math.sin(f * .13)
    hd = [cut(E(-96, ny - 96, 42, 42), "bear"), cut(E(-96, ny - 96, 23, 23), "nose", "clean"), cut(E(92, ny - 100, 42, 42), "bear"), cut(E(92, ny - 100, 23, 23), "nose", "clean"),
          cut(E(0, ny, 142, 124), "bear"), cut(E(48, ny + 42, 78, 58), "cream"), cut(E(62, ny + 14, 27, 19), "charcoal")]
    glad = bool(k) or (T("sit") <= f < T("small")) or T("chair") <= f < T("set")
    hd += eyes(f, ((-10, ny - 26), (96, ny - 26)), 11, .5, 4, False, glad)
    hd.append(cut(E(56, ny + 64, 20, 13 if glad else 4), "umber", "clean"))
    hd += [cut(E(-52, ny + 26, 20, 13), "nose", "clean")] if glad else []
    rot(hd, -3 * shrug * math.sin(f * .2) + (6 if T("small") <= f < T("rise") else 0), 0, y(-640))
    tie = [cut(P((20, y(-622)), (-34, y(-654)), (-34, y(-590))), "red"), cut(P((20, y(-622)), (74, y(-654)), (74, y(-590))), "red"), dot(20, y(-622), 14, "copper2")]
    near = np.array([212.0, y(-330)]); farh = np.array([-212.0, y(-330)])
    near += np.array([60, -170]) * shrug; farh += np.array([-60, -170]) * shrug
    prop, front = [], []
    if T("chair") <= f and sit < 1 or T("chair") <= f:
        held = lift * (1 - set_)
        cx, cy = core.lerp(0, 285, held), core.lerp(0, -505, held)
        ang = 7 * math.sin(f * .5) * held
        prop = [cut(c.points * 1.35 + np.array([cx, cy], np.float32), c.material, c.edge, shade=c.shade) for c in rot(chair(), ang, 0, -100)]
        if held > 0.02:
            near = near + (np.array([cx, cy + 34]) - near) * min(1, held)
            if set_ == 0:
                front, prop = prop, []
    if sit >= 1 and not k:
        near, farh = np.array([110.0, y(-250)]), np.array([-120.0, y(-250)])
    if k:
        near = np.array([222, y(-420) - 95 * k])
        front = [cut(c.points * 1.1 + near.astype(np.float32), c.material, c.edge) for c in spoon()]
    a1, h1 = limb((-140, y(-560)), farh, 56, 44, 165, 1, "bear2")
    a2, h2 = limb((140, y(-560)), near, 56, 44, 165, 1 if k or (f >= T("chair") and set_ < .5) else -1, "bear")
    paws = [cut(E(h1[0], h1[1], 48, 46), "bear2"), cut(E(h2[0], h2[1], 48, 46), "bear")]
    if shrug > .5:
        paws += [cut(E(h[0], h[1] + 6, 22, 18), "nose", "clean") for h in (h1, h2)]
    s_, dy = came(el, ctx)
    mirror(ctx, el, (prop[:4] + prop[7:] + a1 + body + prop[4:7] if sit > 0 else a1 + body + legs + prop) + (legs if sit > 0 else []) + hd + tie + front + a2 + paws, x, dy + bob * 1.2 + up(b, f, 0), -1, s_)


KINDS = {f.__name__: f for f in (door, table, stove, steam, toss, bigpot, oldman, fox, goose, bear)}
