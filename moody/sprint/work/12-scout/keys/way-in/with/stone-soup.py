# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""A firelit paper cottage: jointed puppets, pots, and food, every one moved by cued keys.

Every moving kind takes `keys`: `{"at": CUE, "dur": frames, NAME: value}` eases each named number to its value.
World pixels are the frame's at zoom 1; puppets are authored y up, facing right, their feet at the origin.
"""
import math

import cv2
import numpy as np

from motionkit import core
from motionkit import stagecraft as sc
from motionkit.elements import SoundEvent, kind
from motionkit.styles import theater

FIRE = (590, 1400)
DOOR = (70, 770, 345, 1400)
WINDOW = (740, 640, 985, 900)

C = dict(sc.ROLES)
C.update(wall=(84, 118, 116), wall2=(76, 108, 107), beam=(92, 60, 46), wood=(150, 98, 66), wood2=(134, 86, 58), door=(168, 92, 58),
         door2=(143, 76, 49), night=(33, 48, 84), night2=(48, 68, 108), skin=(238, 192, 158), skin2=(222, 150, 124), snow=(236, 240, 244),
         jumper=(224, 168, 62), jumper2=(196, 138, 46), trouser=(92, 74, 82), fox=(214, 104, 50), fox2=(186, 82, 40), bear=(112, 72, 54),
         bear2=(92, 58, 45), muzzle=(196, 150, 112), goose=(248, 245, 236), goose2=(222, 220, 212), beak=(236, 150, 48),
         copper=(206, 122, 78), copper2=(170, 92, 60), iron=(66, 74, 98), iron2=(48, 54, 74), soup=(236, 176, 74), carrot=(240, 132, 40),
         onion=(226, 176, 190), onion2=(196, 136, 160), chair=(196, 58, 48), chair2=(160, 44, 40), rug=(150, 62, 56), rug2=(214, 170, 110),
         flame=(222, 92, 44), flame2=(244, 168, 58), flame3=(255, 232, 160), ink=(40, 34, 38), blue=(66, 104, 156))


# ---------------------------------------------------------------- keys


def ease(name, p):
    p = core.clamp01(p)
    return {"in": p * p, "out": 1 - (1 - p) ** 2, "lin": p}.get(name, p * p * (3 - 2 * p))


class Track:
    """An element's numbers over time, folded from its keys."""

    def __init__(self, el, base):
        self.start = dict(base)
        self.start.update({k: v for k, v in (el.get("from") or {}).items()})
        self.rows = {}
        for k in el.get("keys") or []:
            at, dur = el.cue(k["at"]), max(1, k.get("dur", 10))
            for name, v in k.items():
                if name not in ("at", "dur", "ease"):
                    self.rows.setdefault(name, []).append((at, dur, k.get("ease"), float(v)))
        for name, rows in self.rows.items():
            rows.sort(key=lambda r: r[0])
            v0, done = self.start.get(name, 0.0), []
            for at, dur, e, v in rows:
                done.append((at, dur, e, self._fold(done, v0, at), v))
            self.rows[name] = done
        xs = np.array([self.get("x", f) for f in range(0, 700)])
        self.walk = np.concatenate([[0], np.cumsum(np.abs(np.diff(xs)))])

    @staticmethod
    def _fold(done, v, f):
        for at, dur, e, a, b in done:
            if f >= at:
                v = a + (b - a) * ease(e, (f - at) / dur)
        return v

    def get(self, name, f):
        return self._fold(self.rows.get(name, ()), self.start.get(name, 0.0), f)

    def at(self, f):
        p = {n: self.get(n, f) for n in {*self.start, *self.rows}}
        i = int(max(0, min(698, f)))
        p["phase"] = self.walk[i]
        p["speed"] = core.clamp01((self.walk[i + 1] - self.walk[max(0, i - 1)]) / 6)
        return p


def track(ctx, el, base):
    return ctx.piece(("track", el.id), lambda: Track(el, base))


def key_spans(el, scene):
    return [(el.cue(k["at"]), el.cue(k["at"]) + k.get("dur", 10)) for k in el.get("keys") or []]


def hits(el, scene):
    return [SoundEvent(h["sound"], el.cue(h["at"]), 0, h.get("gain", 0.8)) for h in el.get("hits") or []]


# ---------------------------------------------------------------- paper


def cut(mat, pts, **kw):
    return sc.Cut(np.asarray(pts, np.float32), mat, **kw)


def spline(mat, pts, **kw):
    return cut(mat, sc.smooth_poly(pts), **kw)


def oval(mat, x, y, rx, ry, a=0.0, **kw):
    return cut(mat, sc.turned(sc.ellipse(x, y, rx, ry), a, x, y), **kw)


def band(mat, pts, w, **kw):
    """A ribbon of width `w` along a path."""
    p = np.asarray(pts, np.float32)
    d = np.gradient(p, axis=0)
    n = np.stack([-d[:, 1], d[:, 0]], 1) / (np.hypot(d[:, 0], d[:, 1])[:, None] + 1e-6) * w / 2
    return cut(mat, np.concatenate([p + n, (p - n)[::-1]]), **kw)


def arc(x, y, rx, ry, a0, a1):
    return sc.ellipse(x, y, rx, ry, 14, a0, a1)


def limb(root, goal, l1, l2, bend):
    """Two bones from `root` reaching for `goal`: the middle joint and the end."""
    dx, dy = goal[0] - root[0], goal[1] - root[1]
    d = min(max(math.hypot(dx, dy), abs(l1 - l2) + 2), l1 + l2 - 1)
    base = math.atan2(dy, dx)
    a = math.acos(max(-1, min(1, (l1 * l1 + d * d - l2 * l2) / (2 * l1 * d)))) * bend
    mid = (root[0] + l1 * math.cos(base + a), root[1] + l1 * math.sin(base + a))
    return mid, (root[0] + d * math.cos(base), root[1] + d * math.sin(base))


def head_on(cuts, x, y, turn, side):
    """Head pieces authored round the origin, tilted by `turn`, narrowed or mirrored by `side`, set at the neck."""
    side = side if abs(side) > 0.14 else math.copysign(0.14, side or 1)
    out = []
    for c in cuts:
        p = sc.turned(c.points, turn)
        p[:, 0] = p[:, 0] * side + x
        p[:, 1] += y
        out.append(sc.Cut(p, c.material, c.edge, c.shadow, c.shade))
    return out


def head_point(pt, x, y, turn, side):
    p = sc.turned(np.array([pt], np.float32), turn)[0]
    return (p[0] * side + x, p[1] + y)


def eye(x, y, r, p):
    """An open eye with a glint, or a lid when it blinks or smiles."""
    if p["blink"] or p.get("smile", 0) > 0.6:
        s = 1 if not p["blink"] else -1
        return [band("ink", arc(x, y, r * 1.1, r * s, 10, 170), r * 0.5, edge="clean")]
    k = 1 + 0.45 * p.get("wide", 0)
    out = [oval("white", x, y, r * 1.55 * k, r * 1.7 * k, edge="clean")] if p.get("wide", 0) > 0.3 else []
    return out + [oval("ink", x + r * 0.2, y, r, r * 1.15, edge="clean"), oval("white", x + r * 0.55, y + r * 0.4, r * 0.3, r * 0.3, edge="clean")]


def foot(p, i, stride, lift, base):
    """Where a walking foot is, from the distance covered."""
    a = 2 * math.pi * (p["phase"] / stride + i)
    return base + math.cos(a) * stride * 0.25 * p["speed"], max(0.0, math.sin(a)) * lift * p["speed"]


# ---------------------------------------------------------------- puppets: each returns its cuts and named points


def oldman(p, t):
    sit = p["sit"]
    hip = (0, 250 - 48 * sit + 5 * abs(math.sin(p["phase"] / 25)) * p["speed"])
    lean = math.radians(p["lean"])
    neck = (hip[0] + 165 * math.sin(lean), hip[1] + 165 * math.cos(lean) + 2 * math.sin(t * 2.2))
    sh = (neck[0], neck[1] - 26)
    legs = []
    for i, (bx, sx) in enumerate(((-24, 92), (24, 128))):
        fx, fy = foot(p, i * 0.5, 120, 26, bx + (sx - bx) * sit)
        knee, ank = limb((hip[0] + (6 if i else -10), hip[1]), (fx, fy + 22), 122, 122, 1)
        legs.append([cut("trouser", sc.capsule(hip, knee, 38, 30), shade=0 if i else 0.25), cut("trouser", sc.capsule(knee, ank, 30, 23), shade=0 if i else 0.25, pins=(knee,)),
                     spline("beam", [(fx - 26, fy), (fx - 24, fy + 34), (fx + 12, fy + 34), (fx + 50, fy + 14), (fx + 52, fy)], shade=0 if i else 0.2)])
    el2, h2 = limb((sh[0] + 14, sh[1]), (p["hx2"], p["hy2"]), 100, 100, -1)
    far = [cut("jumper2", sc.capsule(sh, el2, 27, 22)), cut("jumper2", sc.capsule(el2, h2, 22, 17)), oval("skin", *h2, 19, 19)]
    el1, h1 = limb((sh[0] - 8, sh[1]), (p["hx"], p["hy"]), 100, 100, -1)
    near = [cut("jumper", sc.capsule((sh[0] - 8, sh[1]), el1, 30, 24), pins=((sh[0] - 8, sh[1]),)), cut("jumper", sc.capsule(el1, h1, 24, 18), pins=(el1,)),
            oval("jumper2", h1[0] - (h1[0] - el1[0]) * 0.14, h1[1] - (h1[1] - el1[1]) * 0.14, 20, 20), oval("skin", *h1, 20, 20)]
    if p["ladle"] > 0.5:
        a = math.radians(p["la"])
        end = (h1[0] + 135 * math.cos(a), h1[1] + 135 * math.sin(a))
        near = [band("wood", [(h1[0] - 40 * math.cos(a), h1[1] - 40 * math.sin(a)), h1, end], 11), oval("wood", *end, 25, 19)] + near
    ax, ay = math.sin(lean), math.cos(lean)

    def b(u, v):
        return (hip[0] + v * ax + u * ay, hip[1] + v * ay - u * ax)

    body = [spline("jumper", [b(-62, -28), b(-76, 40), b(-58, 128), b(-30, 172), b(34, 172), b(66, 116), b(88, 40), b(66, -28)]),
            band("jumper2", [b(-66, -8), b(0, -16), b(74, -8)], 20, shadow=False)]
    body += [band("jumper2", [b(-68, v), b(10, v - 7), b(76, v)], 7, shadow=False, edge="clean") for v in (34, 66)]
    smile = p["smile"]
    head = [oval("skin", 0, 62, 62, 66), oval("skin2", -20, 54, 13, 18),
            spline("white", [(-64, 76), (-70, 30), (-40, 8), (-34, 40), (-40, 84), (-52, 104)]),
            spline("white", [(-36, 40), (-6, 34), (30, 40), (60, 28), (64, -10), (44, -52), (12, -74), (-18, -50), (-40, -8)]),
            oval("skin2", 24, 50, 16, 10, edge="clean"), oval("skin2", 66, 58, 21, 16)] + eye(34, 80, 7.5, p)
    head += [spline("white", [(28, 46), (52, 52), (72, 40), (56, 30), (40, 32)]),
             band("white", [(20, 100 + 10 * p["wide"]), (36, 106 + 10 * p["wide"]), (52, 99 + 10 * p["wide"])], 11, edge="clean"),
             spline("rug", [(-66, 92), (-58, 134), (-20, 160), (30, 152), (60, 112), (62, 96), (0, 106)]), band("cream", [(-68, 90), (0, 104), (64, 94)], 22), oval("cream", -34, 160, 18, 18)]
    if p["mouth"] > 0.2 or smile > 0.6:
        head.append(oval("ink", 42, 20, 13, 5 + 9 * max(p["mouth"], smile * 0.5), edge="clean"))
    head = head_on(head, neck[0] + 4, neck[1] - 10, p["nod"], p["head"])
    return legs[0] + far + legs[1] + body + head + near, {"hand": h1}


def fox(p, t):
    sit = p["sit"]
    a = math.radians(4 + 50 * sit)
    bob = 6 * abs(math.sin(p["phase"] / 28)) * p["speed"]
    hip = (-70 + 18 * sit, 118 - 62 * sit + bob)
    sh = (hip[0] + 142 * math.cos(a), hip[1] + 142 * math.sin(a) + 2 * math.sin(t * 2.6))
    wag = 12 * math.sin(t * 4 + 1) * (0.5 + p["smile"])
    tail = sc.turned(sc.smooth_poly([(0, 14), (-60, 44), (-140, 62), (-215, 40), (-140, -8), (-60, -28), (0, -18)]), -14 + 34 * p["speed"] * 0.4 + wag * 0.5, 0, 0) + np.array(hip, np.float32)
    tip = sc.turned(sc.smooth_poly([(-150, 62), (-215, 40), (-150, 4), (-168, 24), (-152, 34)]), -14 + 34 * p["speed"] * 0.4 + wag * 0.5) + np.array(hip, np.float32)
    out = [cut("fox2", tail), cut("cream", tip)]
    for i, (root, bx, far) in enumerate(((hip, -78 + 50 * sit, 1), (sh, 62 - 30 * sit, 1), (hip, -58 + 62 * sit, 0), (sh, 84 - 32 * sit, 0))):
        fx, fy = foot(p, (0, 0.5, 0.5, 0)[i], 110, 26, bx)
        mid, end = limb((root[0], root[1] - 10), (fx, fy + 10), 74, 72, -1 if root is hip else 1)
        leg = [cut("fox", sc.capsule(root, mid, 30, 17), shade=0.25 * far), cut("ink", sc.capsule(mid, end, 15, 10)), cut("ink", sc.rounded(end[0] - 12, fy, end[0] + 24, fy + 16, 8))]
        out += leg
        if i == 1:
            out += [cut("fox", sc.capsule(hip, sh, 52, 46), pins=(hip,)), spline("cream", [(sh[0] + 20, sh[1] + 40), (sh[0] + 46, sh[1]), (sh[0] + 14, sh[1] - 48), (sh[0] - 18, sh[1] - 20)])]
    s = p["smile"]
    head = [spline("fox2", [(-26, 34), (-40, 96), (6, 52)]), spline("fox", [(-46, 6), (-34, 48), (6, 58), (44, 40), (106, 6), (100, -8), (40, -28), (-20, -32)]),
            spline("cream", [(8, -30), (46, 6), (104, -2), (98, -14), (44, -32)]), oval("ink", 106, 4, 11, 10), spline("fox", [(-4, 44), (4, 108), (38, 46)]),
            spline("ink", [(8, 66), (8, 94), (24, 60)], shadow=False)]
    head += eye(36, 22, 7, p) + [band("ink", arc(66, -10, 26, 10 + 8 * s, 200, 340), 4, edge="clean")]
    hx, hy = sh[0] + 26, sh[1] + 66
    out += head_on(head, hx, hy, p["nod"], p["head"])
    return out, {"mouth": head_point((92, -18), hx, hy, p["nod"], p["head"])}


def goose(p, t):
    roll = 7 * math.sin(p["phase"] / 16) * p["speed"]
    by = 104 - 44 * p["sit"] + 2 * math.sin(t * 2.4)
    out = []
    for i in (0, 1):
        fx, fy = foot(p, i * 0.5, 64, 20, 8 + 14 * i)
        out += [cut("beak", sc.capsule((4 + 12 * i, by - 40), (fx, fy + 10), 8, 6), shade=0.2 * (1 - i)), spline("beak", [(fx - 14, fy), (fx, fy + 16), (fx + 38, fy + 4), (fx + 36, fy)], shade=0.2 * (1 - i))]
    nx, ny = 92 + p["reach"], by + 176 - abs(p["reach"]) * 0.3
    n = sc.smooth_poly([(52, by + 20), (88, by + 80), (62 + p["reach"] * 0.4, by + 130), (nx - 8, ny)], closed=False)
    body = [spline("goose", [(-140, by + 52), (-90, by + 34), (-20, by + 58), (60, by + 52), (98, by + 10), (62, by - 50), (-30, by - 58), (-96, by - 18)]), band("goose", n, 46),
            spline("goose2", [(-112, by + 26), (-20, by + 38), (34, by + 14), (4, by - 26), (-60, by - 18)])]
    out += [sc.Cut(sc.turned(c.points, roll, 0, 0), c.material, c.edge, c.shadow, c.shade) for c in body]
    k = (74, by + 112)
    sc_ = [spline("blue", [(k[0] - 38, k[1] + 12), (k[0], k[1] + 22), (k[0] + 34, k[1] + 8), (k[0] + 30, k[1] - 16), (k[0] - 4, k[1] - 10), (k[0] - 36, k[1] - 18)]),
           spline("blue", [(k[0] - 30, k[1]), (k[0] - 64, k[1] - 40), (k[0] - 50, k[1] - 66), (k[0] - 12, k[1] - 10)])]
    out += sc_
    jaw = 10 * p["mouth"]
    head = [spline("beak", [(26, -2), (78, -10 - jaw), (74, -18 - jaw), (26, -18)]), spline("beak", [(24, 18), (84, 0), (82, -8), (24, -10)]), oval("goose", 4, 6, 37, 33), oval("rose", 10, -8, 10, 6, edge="clean")] + eye(12, 14, 6.5, p)
    out += head_on(head, nx, ny, p["nod"] + roll, p["head"])
    return out, {"mouth": head_point((80, -12), nx, ny, p["nod"] + roll, p["head"])}


def bear(p, t):
    sit = p["sit"]
    sway = 4 * math.sin(p["phase"] / 34) * p["speed"]
    by = 152 - 14 * sit + 8 * abs(math.sin(p["phase"] / 34)) * p["speed"]
    out, parts = [], []
    for i, (bx, sx) in enumerate(((-52, 96), (48, 138))):
        fx, fy = foot(p, i * 0.5, 150, 30, bx + (sx - bx) * sit)
        root = (-38 + 74 * i, by)
        knee, ank = limb(root, (fx, fy + 26), 80, 80, 1)
        parts.append([cut("bear", sc.capsule(root, knee, 58, 46), shade=0.2 * (1 - i)), cut("bear", sc.capsule(knee, ank, 44, 34), shade=0.2 * (1 - i)), spline("bear2", [(fx - 36, fy), (fx - 36, fy + 36), (fx + 20, fy + 44), (fx + 62, fy + 22), (fx + 60, fy)])])
    br = 3 * math.sin(t * 1.9)
    body = [spline("bear", [(-128 - br, by - 20), (-146 - br, by + 90), (-104, by + 226), (-50, by + 286), (56, by + 286), (104, by + 220), (140 + br, by + 90), (116, by - 24), (0, by - 54)]),
            spline("muzzle", [(20, by - 20), (4, by + 90), (40, by + 196), (92, by + 190), (118 + br, by + 90), (98, by - 6)], shade=0.12)]
    sh1, sh2 = (-72, by + 222), (74, by + 216)
    e2, h2 = limb(sh2, (p["hx2"], p["hy2"]), 112, 104, -1)
    far = [cut("bear2", sc.capsule(sh2, e2, 42, 36)), cut("bear2", sc.capsule(e2, h2, 36, 32)), oval("bear2", *h2, 36, 34)]
    e1, h1 = limb(sh1, (p["hx"], p["hy"]), 112, 104, p["bend"])
    near = [cut("bear", sc.capsule(sh1, e1, 46, 38), pins=(sh1,)), cut("bear", sc.capsule(e1, h1, 38, 33)), oval("bear", *h1, 37, 35)]
    s = p["smile"]
    head = [oval("bear2", -56, 138, 31, 31), oval("muzzle", -56, 136, 16, 16), oval("bear", 0, 72, 96, 86), oval("bear", 42, 146, 31, 31), oval("muzzle", 44, 143, 16, 16),
            spline("muzzle", [(24, 60), (52, 88), (98, 84), (122, 56), (104, 24), (56, 14), (26, 30)]), oval("ink", 108, 76, 19, 14)] + eye(44, 100, 8, p)
    head += [band("bear2", [(28, 122 + 8 * p["wide"]), (44, 128 + 8 * p["wide"]), (58, 122 + 8 * p["wide"])], 8, edge="clean"), band("ink", arc(82, 46, 26, 6 + 14 * s, 190, 350), 5, edge="clean")]
    if p["mouth"] > 0.2:
        head.append(oval("ink", 86, 34, 13, 11 * p["mouth"], edge="clean"))
    hx, hy = 16, by + 262
    scarf = [spline("leaf", [(-86, by + 268), (0, by + 246), (92, by + 262), (84, by + 298), (0, by + 284), (-80, by + 304)]), spline("leaf", [(-30, by + 268), (-58, by + 170), (-18, by + 164), (6, by + 262)])]
    out = parts[0] + far + parts[1] + body if sit < 0.5 else far + body + parts[0] + parts[1]
    out = out + scarf + head_on(head, hx, hy, p["nod"], p["head"]) + near
    if sway:
        out = [sc.Cut(sc.turned(c.points, sway), c.material, c.edge, c.shadow, c.shade, tuple(tuple(sc.turned(np.array([q], np.float32), sway)[0]) for q in c.pins)) for c in out]
    return out, {"hand": h1}


CAST = {"oldman": (oldman, dict(hx=70, hy=190, hx2=60, hy2=180, ladle=0, la=0, stir=0)), "fox": (fox, {}), "goose": (goose, dict(reach=0)),
        "bear": (bear, dict(hx=-90, hy=160, hx2=120, hy2=170, bend=1))}
BASE = dict(x=0, y=1400, face=1, head=1, nod=0, lean=0, sit=0, smile=0, wide=0, mouth=0, hop=0, size=1)


def pose_of(ctx, el, f):
    draw, more = CAST[el["who"]]
    p = track(ctx, el, {**BASE, **more}).at(f)
    p["blink"] = f % (83 + el.seed % 23) in (40, 41, 42, 43) and p["wide"] < 0.3
    if p.get("stir"):
        p["hx"] += 24 * p["stir"] * math.cos(f / 5)
        p["hy"] += 9 * p["stir"] * math.sin(f / 5)
    cuts, points = draw(p, f / ctx.fps)
    return p, cuts, points


def paint(cuts, z):
    return sc.paint_paper(cuts, lambda m: C.get(m, C["charcoal"]), theater.paper_light(z))


def zoomed(ctx):
    return theater.zoom_step(ctx.zoom)


def lay(ctx, el, key, cuts, x, y, face=1.0, angle=0.0, size=1.0, opacity=1.0, only=None):
    """Paint cuts once for `key` and set their origin at a world place; `only` keeps the canvas left of a world x as it was (a jamb in front)."""
    z = zoomed(ctx)
    face = face if abs(face) > 0.1 else math.copysign(0.1, face or 1)

    def make():
        cs = [sc.Cut(np.stack([c.points[:, 0] * face * size * z, -c.points[:, 1] * size * z], 1), c.material, c.edge, c.shadow, c.shade,
                     tuple((q[0] * face * size * z, -q[1] * size * z) for q in c.pins)) for c in (cuts() if callable(cuts) else cuts)]
        pc = paint(cs, z * size)
        return pc.rgba, (-pc.x / pc.rgba.shape[1], -pc.y / pc.rgba.shape[0])

    rgba, anchor = ctx.piece((el.id, key, z), make)
    sx, sy = ctx.to_screen((x, y))
    edge = int(ctx.to_screen((only, 0))[0]) if only is not None else 0
    kept = ctx.canvas[:, :edge].copy() if edge > 0 else None
    box = core.composite(ctx.canvas, rgba, sx, sy, angle=angle, scale=ctx.zoom / z, opacity=opacity, anchor=anchor)
    if kept is not None:
        ctx.canvas[:, :edge] = kept
    ctx.mark(el, box, False)


def behind_wall(el, f):
    """The jamb hiding what is still outside; it lets go over eight frames, so nothing past it jumps into sight."""
    if el.get("indoors") is None or f >= el.cue(el["indoors"]):
        return None
    return DOOR[0] - 100 * core.clamp01((f - el.cue(el["indoors"]) + 8) / 8)


@kind(arrive="none", leave="cut", sound="none", fixed=False, required=("who",), moves=True, events=hits, busy=key_spans)
def puppet(ctx, el):
    """A jointed paper puppet. Fields: `who` (`oldman`, `fox`, `goose`, `bear`); `from` and `keys` (`x`, `y`, `face`, `head`, `nod`, `lean`, `sit`, `smile`, `wide`, `mouth`, `hop`, hands `hx`, `hy`, `hx2`, `hy2`); `indoors` (the cue it is past the door's jamb); `hits` ."""
    p, cuts, _ = pose_of(ctx, el, ctx.ft)
    lay(ctx, el, ctx.ft, cuts, p["x"], p["y"] - p["hop"], p["face"], size=p["size"], only=behind_wall(el, ctx.f))


# ---------------------------------------------------------------- things


def carrot_cuts():
    return [spline("leaf", [(-46, 4), (-92, 34), (-78, 6), (-104, -4), (-74, -10), (-84, -32), (-46, -6)]), spline("carrot", [(-54, 0), (-44, 24), (0, 20), (78, 0), (0, -20), (-44, -24)]),
            band("fox2", [(-24, 20), (-20, 8)], 5, edge="clean"), band("fox2", [(6, -16), (9, -4)], 5, edge="clean")]


def onion_cuts():
    return [spline("onion", [(0, 60), (10, 34), (42, 14), (42, -20), (0, -40), (-42, -20), (-42, 14), (-10, 34)]), band("onion2", [(0, 40), (18, 10), (12, -34)], 4, edge="clean"), band("onion2", [(0, 40), (-18, 10), (-12, -34)], 4, edge="clean")]


def chair_cuts():
    """A sturdy red chair in side view, its seat 140 up, its back to the left; the origin between its feet."""
    return [cut("chair2", sc.rounded(62, 0, 84, 130, 6)), cut("chair2", sc.rounded(-74, 0, -52, 130, 6)), cut("chair2", sc.rounded(-66, 56, 74, 70, 4)),
            spline("chair", [(-96, 392), (-60, 396), (-62, 260), (-56, 120), (-88, 120), (-96, 260)]), cut("chair", sc.rounded(84, 0, 110, 134, 6)), cut("chair", sc.rounded(-96, 0, -70, 134, 6)),
            cut("chair", sc.rounded(-104, 126, 122, 156, 10)), oval("ochre", -78, 340, 9, 12, shadow=False), oval("ochre", -78, 300, 9, 12, shadow=False), oval("ochre", -78, 398, 19, 19)]


THINGS = {"carrot": carrot_cuts, "onion": onion_cuts, "chair": chair_cuts}


@kind(arrive="none", leave="cut", sound="none", fixed=False, required=("thing", "by"), layer=0, moves=True, events=hits)
def carried(ctx, el):
    """A thing a puppet brings: at the puppet's `hold` point until `release`, then on an arc to `to` at `land`. Fields: `thing` (`carrot`, `onion`, `chair`); `grip` (`[x, y]` of the thing at the hand); `angle`, `end_angle`; `rise` (px of the arc)."""
    f = ctx.ft
    who = next(e for e in ctx.scene.elements if e.id == el["by"])
    rel, land = el.cue(el["release"]), el.cue(el["land"])

    def held(at):
        p, _, pts = pose_of(ctx, who, at)
        q = pts[el.get("hold", "mouth")]
        return p["x"] + q[0] * p["face"] * p["size"], p["y"] - p["hop"] - q[1] * p["size"], p["nod"]

    ang = float(el.get("angle", 0))
    x, y, nod = held(min(f, rel))
    size = float(el.get("size", 1))
    g = [v * size for v in el.get("grip", [0, 0])]
    a = math.radians(ang)
    x, y = x - (g[0] * math.cos(a) - g[1] * math.sin(a)), y + (g[0] * math.sin(a) + g[1] * math.cos(a))
    if f > rel:
        k = core.clamp01((f - rel) / max(1, land - rel))
        tx, ty = el["to"]
        x, y = x + (tx - x) * k, y + (ty - y) * k - 4 * k * (1 - k) * float(el.get("rise", 0))
        ang += (float(el.get("end_angle", ang)) - ang) * k
    lay(ctx, el, round(ang), lambda: [sc.Cut(sc.turned(c.points, ang), c.material, c.edge, c.shadow, c.shade) for c in THINGS[el["thing"]]()], x, y, size=size, only=behind_wall(who, ctx.f))


POTS = {"small": (90, 136, "copper", "copper2"), "big": (158, 178, "iron", "iron2")}


def pot_cuts(which, p, t):
    """A round-bellied pot, base at the origin: its open mouth, what floats in it, its belly, and its rim."""
    w, h, m, dark = POTS[which]
    ry = w * 0.17
    out = []
    out.append(oval(dark, 0, h, w, ry, shade=0.35))
    if p["soup"] > 0.05:
        out.append(oval("soup", 0, h - 5 - (1 - p["soup"]) * 12, w * 0.88, ry * 0.8, edge="clean"))
    bob = 4 * math.sin(t * 3)
    for name, x, a, k in (("carrot", -0.34, -62, 0.72), ("onion", 0.36, 14, 0.78)):
        if p[name] > 0.5:
            for c in THINGS[name]():
                q = sc.turned(c.points * k * (1.25 if which == "big" else 1), a + 2 * bob) + np.array([x * w, h + 14 + bob * (1 if x > 0 else -1)], np.float32)
                q[:, 1] = np.maximum(q[:, 1], h - 8)
                out.append(sc.Cut(q, c.material, "clean" if c.edge == "clean" else "cut"))
    front = arc(0, h, w, ry, 180, 360)
    out.append(cut(m, np.concatenate([front, sc.smooth_poly([(w, h), (w * 1.1, h * 0.55), (w * 0.72, 4), (0, 0), (-w * 0.72, 4), (-w * 1.1, h * 0.55), (-w, h)], closed=False)])))
    out.append(band(dark if which == "small" else "copper", arc(0, h, w, ry, 180, 360), 14))
    if which == "big":
        for s in (-1, 1):
            out.append(band("copper", arc(s * w * 1.06, h * 0.62, 26, 26, 0, 340), 10))
        out.append(band("iron2", arc(0, h * 0.3, w * 0.94, ry, 190, 350), 7, shadow=False))
    out.append(band("cream", arc(-w * 0.5, h * 0.52, w * 0.32, h * 0.3, 130, 200), 7, edge="clean", shade=0.25))
    return out


@kind(arrive="none", leave="cut", sound="none", fixed=False, moves=True, events=hits, busy=key_spans)
def pot(ctx, el):
    """A pot, `which` `small` (on its chain) or `big`. Keys: `x`, `y` (its middle), `ang`, `soup` (0 to 1), `carrot`, `onion` (0 or 1), `pour` (0 to 1), `steam`."""
    which = el["which"]
    w, h, _, _ = POTS[which]
    f = ctx.ft
    p = track(ctx, el, dict(x=0, y=0, ang=0, soup=1, carrot=0, onion=0, pour=0, steam=0)).at(f)
    t = f / ctx.fps
    x, y, ang = p["x"], p["y"], p["ang"]
    if which == "small":
        ang += 1.6 * math.sin(t * 1.7) * (1 - p["pour"])
        links = [oval("iron2", 0, 28 + i * 30, 6 if i % 2 else 10, 18) for i in range(34)]
        lay(ctx, el, "chain", links, x, y - 170)
        b = math.radians(ang)
        ears = [(q * w * math.cos(b) + (h / 2 - 6) * math.sin(b), -q * w * math.sin(b) + (h / 2 - 6) * math.cos(b)) for q in (-1, 1)]
        lay(ctx, el, ("bail", f), [band("iron2", [ears[0], (-34, 164), (0, 178), (34, 164), ears[1]], 8)], x, y)
        lay(ctx, el, "hook", [oval("copper2", 0, 0, 15, 15)], x, y - 178)
    if p["pour"] > 0.02:
        a = math.radians(ang)
        lx, ly = x + w * math.cos(a) + h / 2 * math.sin(a), y + w * math.sin(a) - h / 2 * math.cos(a)
        end, k = float(el["into"]), p["pour"]
        wob = 5 * math.sin(f * 1.3)
        lay(ctx, el, ("stream", f), [spline("soup", [(-18, 8), (16, 12), (26 * k + wob, -60), (20 * k, ly - end), (-20 * k, ly - end), (-16 * k + wob, -60)])], lx - 6, ly)
    lay(ctx, el, f, lambda: [sc.Cut(sc.turned(c.points - np.array([0, h / 2], np.float32), -ang), c.material, c.edge, c.shadow, c.shade) for c in pot_cuts(which, p, t)], x, y)
    for i in range(6):
        if p["steam"] <= 0.02:
            break
        k = (t * 0.42 + i / 6) % 1
        px, py = x + 34 * math.sin(k * 5 + i * 2.1) + (i % 3 - 1) * w * 0.42, y - h / 2 - 20 - k * 260 * (0.6 + p["steam"] * 0.4)
        lay(ctx, el, ("puff", i % 3), [spline("white", [(-30, -6), (-20, 22), (6, 26), (32, 10), (26, -16), (-4, -22)])], px, py, size=0.7 + 0.3 * (i % 3), opacity=0.42 * p["steam"] * math.sin(math.pi * k))


@kind(arrive="none", leave="cut", sound="none", fixed=False, moves=True)
def splash(ctx, el):
    """Drops thrown up at `place` from its cue. Fields: `n` (9), `power` (260), `color` (`soup`)."""
    r, k = ctx.rng(el), ctx.age(el) / ctx.fps
    x, y = ctx.place(el["place"])
    for _i in range(int(el.get("n", 9))):
        vx, vy, _s = r.uniform(-190, 190), r.uniform(0.6, 1.1) * float(el.get("power", 330)), r.uniform(0.5, 1.1)
        lay(ctx, el, "drop", [oval(el.get("color", "soup"), 0, 0, 13, 13)], x + vx * k, y - vy * k + 900 * k * k, size=1, opacity=1 if k < 0.55 else 0)


# ---------------------------------------------------------------- the room


@kind(arrive="none", leave="cut", sound="none", fixed=False, moves=True, layer=-3)
def cottage(ctx, el):
    """The room: a snowy night through the door and the window, the wall, the floor, and one of everything on the shelf."""
    z = 1.5

    def outside():
        cs = [cut("night", sc.rect(0, 0, 1000, 900))]
        cs += [spline("night2", [(-40, 640), (120, 560), (330, 610), (560, 540), (820, 600), (1040, 560), (1040, 960), (-40, 960)]), spline("snow", [(-40, 740), (160, 700), (330, 735), (600, 690), (1040, 740), (1040, 960), (-40, 960)])]
        cs += [cut("moss", [(x, 730), (x + 45, 560), (x + 90, 730)], shade=0.45) for x in (150, 232)]
        cs.append(oval("cream", 800, 120, 34, 34))
        return paint([sc.Cut(c.points * z, c.material, c.edge, c.shadow, c.shade) for c in cs], z)

    def room():
        r = np.random.default_rng(4)
        x0, y0, x1, y1 = DOOR
        a0, b0, a1, b1 = WINDOW
        cs = [cut("wall", sc.rect(-80, -80, 1160, 1390), holes=(sc.rect(*DOOR), sc.rect(*WINDOW)))]
        for x in range(-60, 1160, 122):
            for lo, hi in ([(-80, 1390)] if not (x1 > x - 6 > x0 - 20 or a0 - 20 < x < a1 + 20) else [(-80, y0 - 20)] if x < 400 else [(-80, b0 - 20), (b1 + 20, 1390)]):
                cs.append(band("wall2", [(x, lo), (x + 2, (lo + hi) / 2), (x, hi)], 9, shadow=False))
        cs += [cut("wood", sc.rect(-80, 1376, 1160, 2010))]
        for i, y in enumerate((1412, 1462, 1524, 1600, 1692, 1800, 1920)):
            cs.append(band("beam", [(-80, y), (540, y + 2), (1160, y)], 4 + i * 0.6, shadow=False, edge="clean", shade=0.1))
            cs += [band("beam", [(x, y), (x + (x - 540) * 0.05, y + 50 + i * 11)], 4, shadow=False, edge="clean", shade=0.1) for x in r.uniform(-60, 1140, 2)]
        cs += [cut("beam", sc.rect(-80, 1352, x0 - 20, 1384)), cut("beam", sc.rect(x1 + 20, 1352, 1160, 1384))]
        cs += [oval("rug", 540, 1590, 520, 118), oval("rug2", 540, 1590, 478, 100), oval("rug", 540, 1590, 446, 88)]
        cs += [cut("beam", sc.rect(x0 - 28, y0 - 34, x0, y1)), cut("beam", sc.rect(x1, y0 - 34, x1 + 28, y1)), cut("beam", sc.rect(x0 - 40, y0 - 40, x1 + 40, y0)), cut("wood2", sc.rect(x0 - 28, y1 - 8, x1 + 28, y1 + 14))]
        cs += [cut("beam", sc.rect(a0 - 26, b0 - 26, a1 + 26, b0)), cut("beam", sc.rect(a0 - 26, b0, a0, b1)), cut("beam", sc.rect(a1, b0, a1 + 26, b1)), cut("wood", sc.rect(a0 - 44, b1, a1 + 44, b1 + 26)),
               cut("beam", sc.rect((a0 + a1) / 2 - 7, b0, (a0 + a1) / 2 + 7, b1)), cut("beam", sc.rect(a0, 762, a1, 776))]
        cs += [spline("rug", [(a0 - 40, b0 - 20), (a0 + 60, b0 - 20), (a0 + 40, b0 + 110), (a0 - 6, b0 + 200), (a0 - 44, b0 + 210)]), spline("rug", [(a1 + 40, b0 - 20), (a1 - 60, b0 - 20), (a1 - 40, b0 + 110), (a1 + 6, b0 + 200), (a1 + 44, b0 + 210)]), cut("wood", sc.rounded(a0 - 66, b0 - 38, a1 + 66, b0 - 20, 8))]
        cs += [cut("wood", sc.rect(400, 880, 550, 898)), cut("beam", sc.rect(416, 898, 430, 928)), cut("beam", sc.rect(520, 898, 534, 928)),
               cut("cream", np.concatenate([sc.ellipse(452, 838, 40, 42, 16, 0, 180)])), cut("blue", sc.rounded(505, 838, 540, 880, 6)), band("blue", arc(540, 858, 11, 13, -90, 90), 6)]
        cs += [cut("beam", sc.rect(-80, 196, 1160, 262)), cut("wood2", sc.rect(-80, 184, 1160, 204))]
        for i in range(6):
            cs += [oval("cream" if i % 2 else "onion", 1030 + (8 if i % 2 else -8), 300 + i * 38, 22, 24)]
        return paint([sc.Cut(c.points * z, c.material, c.edge, c.shadow, c.shade, (), tuple(q * z for q in c.holes)) for c in cs], z)

    def put(pc, wx, wy):
        sx, sy = ctx.to_screen((wx + pc.x / z, wy + pc.y / z))
        core.composite(ctx.canvas, pc.rgba, sx, sy, scale=ctx.zoom / z, anchor=(0, 0))

    put(ctx.piece("outside", outside), 30, 620)
    r = np.random.default_rng(9)
    for x, y, s, d in zip(r.uniform(40, 1000, 70), r.uniform(0, 820, 70), r.uniform(4, 9, 70), r.uniform(70, 130, 70)):
        yy = 620 + (y + d * ctx.ft / ctx.fps) % 800
        xx = x + 16 * math.sin(ctx.ft / 22 + y)
        if (DOOR[0] < xx < DOOR[2] and yy > DOOR[1]) or (WINDOW[0] < xx < WINDOW[2] and yy < WINDOW[3]):
            sx, sy = ctx.to_screen((xx, yy))
            cv2.circle(ctx.canvas, (int(sx), int(sy)), int(s * ctx.zoom * 0.8), (236, 240, 244), -1, cv2.LINE_AA)
    pc = ctx.piece("room", room)
    put(pc, 0, 0)
    ctx.mark(el, core.Box(0, 0, ctx.W, ctx.H), False)


@kind(arrive="none", leave="cut", sound="none", fixed=False, layer=-2, events=hits, busy=key_spans)
def door(ctx, el):
    """The door leaf, hinged on the left. Keys: `open` (degrees). `knocks`: cues it jumps on, each with marks beside it."""
    x0, y0, x1, y1 = DOOR
    f = ctx.ft
    p = track(ctx, el, dict(open=0)).at(f)
    k = math.cos(math.radians(p["open"]))
    k = k if abs(k) > 0.06 else 0.06
    w, h = x1 - x0, y1 - y0
    jolt = 0
    for c in el.get("knocks") or []:
        d = ctx.f - el.cue(c)
        if 0 <= d < 6:
            jolt = (6 - d) * 1.6
            marks = [band("cream", [(math.cos(a) * 64, math.sin(a) * 64), (math.cos(a) * 104, math.sin(a) * 104)], 11) for a in np.radians((-50, 0, 50))]
            lay(ctx, el, "marks", marks, x1 + 6, 1080)
    sk = 26 * math.sin(math.radians(p["open"]))
    pl = lambda a, b: [(w * a * k, -sk * a), (w * b * k, -sk * b), (w * b * k, h + sk * b), (w * a * k, h + sk * a)]
    cs = [cut("door", pl(0, 1))] + [cut("door2", pl(a, a + 0.025), shadow=False) for a in (0.25, 0.5, 0.75)]
    cs += [cut("iron2", [(0, y), (w * 0.7 * k, y), (w * 0.7 * k, y + 26), (0, y + 26)]) for y in (110, h - 130)] + [oval("ochre", w * 0.88 * k, h * 0.46, 15 * max(0.3, abs(k)), 15)]
    lay(ctx, el, round(p["open"], 1), cs, x0 + jolt, y1)


@kind(arrive="none", leave="cut", sound="none", fixed=False, layer=-1, moves=True)
def fire(ctx, el):
    """The fire, its logs, and the iron stand over it."""
    f, t = ctx.ft, ctx.ft / ctx.fps
    x, y = FIRE
    lay(ctx, el, "hearth", [oval("stone", 0, 2, 215, 30, shade=0.25)] + [oval("stone", a, -8, 36, 24, shade=0.1 * (i % 3)) for i, a in enumerate(range(-180, 200, 60))], x, y + 4)
    lay(ctx, el, "stand0", [cut("iron2", sc.capsule((-95, 50), (-120, -8), 7, 7)), cut("iron2", sc.capsule((95, 50), (120, -8), 7, 7))], x, y)
    cs = []
    for m, s, n in (("flame", 1.0, 5), ("flame2", 0.68, 4), ("flame3", 0.36, 3)):
        for i in range(n):
            u = (i - (n - 1) / 2) * 200 / n * (0.6 + 0.4 * s)
            hh = s * (190 - abs(u) * 0.75) * (0.84 + 0.2 * math.sin(t * 9 + i * 2.3 + s * 5))
            sw = 16 * math.sin(t * 7 + i * 1.7)
            cs.append(spline(m, [(u - 34 * s, 8), (u - 38 * s, hh * 0.35), (u + sw * 0.4 - 12, hh * 0.68), (u + sw, hh), (u + 22, hh * 0.6), (u + 38 * s, hh * 0.3), (u + 30 * s, 8)], shadow=False))
    lay(ctx, el, f, cs, x, y)
    lay(ctx, el, "logs", [cut("beam", sc.capsule((-110, 6), (70, 34), 19, 17)), cut("wood2", sc.capsule((110, 6), (-70, 32), 19, 17)), oval("wood", 110, 6, 13, 16), oval("wood", -110, 6, 13, 16)], x, y)
    lay(ctx, el, "stand", [cut("iron2", sc.rounded(-122, 42, 122, 54, 5)), cut("iron2", sc.capsule((-112, 46), (-138, -14), 8, 8)), cut("iron2", sc.capsule((112, 46), (138, -14), 8, 8))], x, y)


@kind(arrive="none", leave="cut", sound="none", fixed=False, layer=4, moves=True)
def firelight(ctx, el):
    """The dusk of the room, and the fire's warm light flickering over everything."""
    t, n = ctx.t, 12
    h, w = ctx.H // n, ctx.W // n
    sx, sy = ctx.to_screen((FIRE[0], FIRE[1] - 110))
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32) * n
    r = 640 * ctx.zoom * (1 + 0.02 * math.sin(t * 11) + 0.015 * math.sin(t * 17 + 1))
    g = np.exp(-(((xx - sx) ** 2 + ((yy - sy) * 0.85) ** 2) / (r * r)))[..., None]
    lit = np.array((0.74, 0.75, 0.86), np.float32) + g * np.array((0.42, 0.33, 0.1), np.float32)
    ctx.canvas *= cv2.resize(lit, (ctx.W, ctx.H), interpolation=cv2.INTER_LINEAR)
    np.clip(ctx.canvas, 0, 255, out=ctx.canvas)
    ctx.mark(el, core.Box(0, 0, ctx.W, ctx.H), False)


@kind(arrive="from-above", leave="fade", sound="slide", fixed=True, text=True, required=("text",), layer=6)
def line(ctx, el):
    """A storybook line on a torn strip across the top. Fields: `text`; `italic`; `dy`."""
    pc = ctx.piece(("line", el.id), lambda: theater.caption_piece(str(el["text"]), "paper", ctx.size, el.seed, el.get("size"), bool(el.get("italic", False))))
    ctx.put(el, pc, ctx.W / 2, ctx.safe.y0 + 40 + pc.shape[0] / 2 + float(el.get("dy", 0)), angle=0.9 * core.signed("tilt", el.id))


def build_world(scene, size):
    return core.PlainWorld(size, C["wall"])


def problems(scene):
    return []


def overlay(ctx, canvas, f):
    return None


KINDS = {"puppet": puppet, "carried": carried, "pot": pot, "splash": splash, "cottage": cottage, "door": door, "fire": fire, "firelight": firelight, "line": line}
