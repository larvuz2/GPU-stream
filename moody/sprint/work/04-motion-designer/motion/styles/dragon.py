# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V87's one kind, `party`: a paper-cut cave with a dragon, a birthday cake, and a knight, drawn every frame.

Every shape is a sheet of paper (`Stage.sheet`): filled with a fiber grain, lit along its upper edge, and throwing
a soft shadow on what is behind it. The sheets are painted in their plain colors, then `relight` multiplies the whole
stage by the moonlight from the cave mouth plus the warm light of whatever flames burn, so the room's brightness is
the story: taller candles, brighter cave; blown out, blue night. Flames and eyes are painted after the light.
The `cues` field names the moments on the voice; `State` turns them into what every part is doing at one time.
"""

import math
from functools import lru_cache

import cv2
import numpy as np
from motionkit.elements import Ctx, Element, kind

W, H = 1080, 1920
FLOOR = 1420
CAKE_X, CAKE_TOP, CAKE_W = 610, 1190, 290
CANDLES = (-104, -52, 0, 52, 104)

NIGHT = (30, 20, 46)
ROCK = (66, 45, 82)
ROCK_FAR = (92, 66, 108)
JADE = (66, 150, 112)
JADE_DARK = (40, 104, 88)
BELLY = (232, 196, 122)
CREAM = (248, 232, 200)
BERRY = (206, 66, 112)
GOLD = (236, 176, 62)
STEEL = (170, 184, 204)
STEEL_DARK = (104, 116, 144)
SKIN = (226, 160, 118)
INK = (34, 22, 40)


def ease(x: float) -> float:
    """Smooth 0 to 1, held at both ends."""
    x = min(1.0, max(0.0, x))
    return x * x * (3 - 2 * x)


def spring(x: float) -> float:
    """0 to 1 with one overshoot and a settle."""
    if x <= 0:
        return 0.0
    return 1.0 - math.exp(-5.5 * x) * math.cos(8.5 * x)


def mix(a, b, u: float):
    """Between two numbers or two tuples."""
    if isinstance(a, tuple):
        return tuple(mix(p, q, u) for p, q in zip(a, b))
    return a + (b - a) * u


def spline(points, closed: bool = True, steps: int = 10) -> np.ndarray:
    """A smooth curve through the points (Catmull-Rom)."""
    p = np.asarray(points, np.float64)
    if closed:
        p = np.vstack([p[-1:], p, p[:2]])
    else:
        p = np.vstack([p[:1], p, p[-1:]])
    t = np.linspace(0, 1, steps, endpoint=False)[:, None]
    out = []
    for a, b, c, d in zip(p, p[1:], p[2:], p[3:]):
        out.append(0.5 * (2 * b + (c - a) * t + (2 * a - 5 * b + 4 * c - d) * t * t + (3 * b - a - 3 * c + d) * t**3))
    if not closed:
        out.append(p[-2:-1])
    return np.vstack(out)


def tube(points, radii) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """A tapering limb along a smooth line: its outline, and its spine with the normal at each point."""
    spine = spline(points, closed=False, steps=14)
    r = np.interp(np.linspace(0, 1, len(spine)), np.linspace(0, 1, len(radii)), radii)[:, None]
    d = np.gradient(spine, axis=0)
    n = np.stack([-d[:, 1], d[:, 0]], 1) / (np.linalg.norm(d, axis=1)[:, None] + 1e-6)
    return np.vstack([spine + n * r, (spine - n * r)[::-1]]), spine, n


def oval(x, y, rx, ry, turn: float = 0.0, a0: float = 0, a1: float = 360, n: int = 40) -> np.ndarray:
    """An ellipse or an arc of it, `turn` degrees clockwise."""
    a = np.radians(np.linspace(a0, a1, n))
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    px, py = rx * np.cos(a), ry * np.sin(a)
    return np.stack([x + c * px - s * py, y + s * px + c * py], 1)


def place(pairs, at, turn: float = 0.0, sx: float = 1.0, sy: float = 1.0) -> np.ndarray:
    """Local points scaled, turned about the origin, and moved to `at`."""
    p = np.asarray(pairs, np.float64) * (sx, sy)
    c, s = math.cos(math.radians(turn)), math.sin(math.radians(turn))
    return p @ np.array([[c, s], [-s, c]]) + at


@lru_cache(maxsize=1)
def grain() -> np.ndarray:
    """Paper's tooth and fibers as a brightness factor around 1."""
    rng = np.random.default_rng(87)
    fine = cv2.GaussianBlur(rng.standard_normal((H, W)).astype(np.float32), (0, 0), 0.8)
    soft = cv2.resize(rng.standard_normal((H // 24, W // 24)).astype(np.float32), (W, H), interpolation=cv2.INTER_CUBIC)
    fibers = np.zeros((H, W), np.float32)
    for x, y, a, n in zip(rng.uniform(0, W, 2600), rng.uniform(0, H, 2600), rng.uniform(0, math.pi, 2600), rng.uniform(5, 22, 2600)):
        cv2.line(fibers, (int(x), int(y)), (int(x + n * math.cos(a)), int(y + n * math.sin(a))), float(rng.uniform(-1, 1)), 1, cv2.LINE_AA)
    return (1.0 + fine * 0.05 + soft * 0.035 + fibers * 0.07)[..., None]


class Stage:
    """The frame being built, as floats."""

    def __init__(self, x: float = W / 2, y: float = H / 2, zoom: float = 1.0):
        self.c = np.zeros((H, W, 3), np.float32)
        self.eye, self.zoom = np.array((x, y)), zoom

    def pts(self, pairs) -> np.ndarray:
        """Stage points as screen pixels."""
        return (np.asarray(pairs, np.float64) - self.eye) * self.zoom + (W / 2, H / 2)

    def _mask(self, polys, pad: int):
        """Coverage of some polygons over their own box, padded."""
        pts = [np.round(self.pts(p) * 8).astype(np.int32) for p in polys]
        allp = np.vstack(pts) // 8
        x0, y0 = np.maximum(allp.min(0) - pad, 0)
        x1, y1 = np.minimum(allp.max(0) + pad + 1, (W, H))
        if x1 <= x0 or y1 <= y0:
            return None, None
        m = np.zeros((y1 - y0, x1 - x0), np.uint8)
        for p in pts:
            cv2.fillPoly(m, [p - (x0 * 8, y0 * 8)], 255, cv2.LINE_AA, 3)
        return m.astype(np.float32) / 255.0, (slice(y0, y1), slice(x0, x1))

    def sheet(self, pts, color, shadow: float = 0.34, drop: int = 9, edge: float = 0.22, alpha: float = 1.0, texture: float = 1.0) -> None:
        """One piece of paper: its shadow, its grained face, and the light catching its upper edge."""
        m, box = self._mask([pts], 3 * drop + 6)
        if m is None or alpha <= 0:
            return
        under = self.c[box]
        if shadow > 0:
            moved = cv2.warpAffine(m, np.float32([[1, 0, drop * 0.5], [0, 1, drop]]), (m.shape[1], m.shape[0]))
            under *= 1.0 - shadow * alpha * cv2.GaussianBlur(moved, (0, 0), drop * 0.55 + 0.5)[..., None]
        face = np.array(color, np.float32) * (1.0 + (grain()[box] - 1.0) * texture)
        if edge > 0:
            lit = np.clip(m - cv2.warpAffine(m, np.float32([[1, 0, 2], [0, 1, 4]]), (m.shape[1], m.shape[0])), 0, 1)[..., None]
            face = face + (255.0 - face) * lit * edge
        under += (face - under) * (m * alpha)[..., None]

    def flat(self, pts, color, alpha: float = 1.0) -> None:
        """Ink on a sheet: no shadow, no edge."""
        self.sheet(pts, color, 0.0, 1, 0.0, alpha, 0.5)

    def line(self, pts, color, width: float, alpha: float = 1.0) -> None:
        """A round-ended stroke."""
        p = self.pts(pts)
        width *= self.zoom
        pad = int(width) + 4
        lo = np.maximum(p.min(0).astype(int) - pad, 0)
        hi = np.minimum(p.max(0).astype(int) + pad, (W, H))
        if alpha <= 0 or (hi <= lo).any():
            return
        m = np.zeros((hi[1] - lo[1], hi[0] - lo[0]), np.uint8)
        cv2.polylines(m, [np.round((p - lo) * 8).astype(np.int32)], False, 255, max(1, round(width)), cv2.LINE_AA, 3)
        under = self.c[lo[1] : hi[1], lo[0] : hi[0]]
        under += (np.array(color, np.float32) - under) * (m.astype(np.float32)[..., None] * (alpha / 255.0))

    def glow(self, x, y, radius, color, alpha: float) -> None:
        """Light screened over the frame."""
        (x, y), radius = self.pts((x, y)), radius * self.zoom
        if alpha <= 0 or radius <= 1:
            return
        r = int(radius * 2.2)
        x0, y0, x1, y1 = max(0, int(x) - r), max(0, int(y) - r), min(W, int(x) + r), min(H, int(y) + r)
        if x1 <= x0 or y1 <= y0:
            return
        yy, xx = np.ogrid[y0:y1, x0:x1]
        d = ((xx - x) ** 2 + (yy - y) ** 2) / radius**2
        near = np.clip(np.exp(-d.astype(np.float32) * 1.4) - 0.001, 0, 1)[..., None] * min(1.0, alpha)
        part = self.c[y0:y1, x0:x1]
        part += (255.0 - part) * near * (np.array(color, np.float32) / 255.0)

    def relight(self, warmth: float, lights) -> None:
        """Multiply the painted stage by moonlight plus the flames: `lights` are `(x, y, reach, strength)`."""
        ys, xs = np.mgrid[0 : H : 8, 0 : W : 8].astype(np.float32)
        xs, ys = (xs - W / 2) / self.zoom + self.eye[0], (ys - H / 2) / self.zoom + self.eye[1]
        moon = np.array((0.50, 0.60, 0.86), np.float32)
        room = np.array((0.84, 0.70, 0.74), np.float32)
        total = np.ones(xs.shape + (3,), np.float32) * mix(moon, room, min(1.0, warmth))
        mouth = np.exp(-(((xs - 900) / 420) ** 2 + ((ys - 960) / 560) ** 2))
        total += mouth[..., None] * np.array((0.10, 0.24, 0.42), np.float32) * (1.0 - 0.5 * min(1.0, warmth))
        for x, y, reach, strength in lights:
            fall = strength / (1.0 + ((xs - x) ** 2 + (ys - y) ** 2) / reach**2) ** 1.6
            total += fall[..., None] * np.array((0.90, 0.55, 0.22), np.float32)
        total = cv2.resize(total, (W, H), interpolation=cv2.INTER_LINEAR)
        lit = self.c * total
        self.c = np.where(lit > 190, 190 + 65 * (1 - np.exp(-(lit - 190) / 65)), lit).astype(np.float32)


def flame(stage: Stage, x, y, size, t, seed, lean: float = 0.0, still: bool = False) -> None:
    """A paper flame standing on `(x, y)`: three nested tongues."""
    if size <= 2:
        return
    wob = 0.0 if still else 1.0
    a = math.sin(t * 13 + seed * 2.1) * 0.10 * wob + math.sin(t * 29 + seed) * 0.05 * wob + lean
    tall = size * (1 + 0.08 * math.sin(t * 17 + seed * 5) * wob)
    for k, color, ky, kx in ((0, (240, 98, 34), 1.0, 1.0), (1, (255, 172, 40), 0.72, 0.68), (2, (255, 240, 176), 0.42, 0.38)):
        h, w = tall * ky, size * 0.34 * kx
        pts = [(x - w * 0.55, y), (x - w, y - h * 0.28), (x - w * 0.45 + a * h * 0.4, y - h * 0.62), (x + a * h, y - h),
               (x + w * 0.6 + a * h * 0.35, y - h * 0.56), (x + w, y - h * 0.26), (x + w * 0.55, y), (x, y + w * 0.4)]
        stage.sheet(spline(pts), color, 0.0 if k else 0.12, 4, 0.0, 1.0, 0.45)


def backdrop(stage: Stage, t: float) -> None:
    """The cave's back wall, the night through its mouth, and the party strung across it."""
    stage.c[:] = np.array(NIGHT, np.float32)
    stage.c *= grain()
    rng = np.random.default_rng(3)
    for row in range(5):
        for col in range(6):
            x, y = col * 220 - 60 + (row % 2) * 110 + rng.uniform(-40, 40), 300 + row * 250 + rng.uniform(-50, 50)
            stone = oval(x, y, rng.uniform(100, 165), rng.uniform(80, 150), rng.uniform(-30, 30), n=9)
            stage.sheet(stone + rng.uniform(-18, 18, stone.shape), mix(NIGHT, ROCK, rng.uniform(0.3, 0.75)), 0.25, 14, 0.08)
    arch = [(672, 1300), (648, 1020), (668, 800), (742, 640), (862, 580), (990, 628), (1074, 770), (1110, 1000), (1100, 1300)]
    m, box = stage._mask([spline(arch)], 2)
    rows = (np.arange(box[0].start, box[0].stop) - H / 2) / stage.zoom + stage.eye[1]
    ramp = np.clip((rows - 560) / 740, 0, 1).astype(np.float32)[:, None, None]
    sky = np.array((40, 62, 128), np.float32) * (1 - ramp) + np.array((128, 166, 208), np.float32) * ramp
    part = stage.c[box]
    part += (sky * grain()[box] - part) * m[..., None]
    for x, y, r in zip(rng.uniform(690, 1060, 40), rng.uniform(610, 940, 40), rng.uniform(1.5, 4.0, 40)):
        sx, sy = stage.pts((x, y)).astype(int)
        if box[0].start <= sy < box[0].stop and box[1].start <= sx < box[1].stop and m[sy - box[0].start, sx - box[1].start] > 0.9:
            stage.flat(oval(x, y, r, r, n=8), (246, 244, 255), 0.55 + 0.45 * math.sin(t * 2.3 + x))
    stage.sheet(oval(950, 752, 46, 46), (252, 246, 222), 0.0, 4)
    stage.sheet(oval(972, 738, 40, 40), (58, 84, 146), 0.0, 4, 0.0)
    stage.sheet(spline([(640, 1150), (740, 1050), (840, 1096), (952, 984), (1110, 1080), (1110, 1310), (640, 1310)]), (70, 96, 138), 0.2, 8)
    stage.sheet(spline([(640, 1210), (770, 1150), (880, 1184), (1110, 1120), (1110, 1310), (640, 1310)]), (48, 70, 108), 0.25, 8)
    stage.sheet(spline([(876, 1300), (902, 1214), (862, 1160), (898, 1122), (912, 1126), (882, 1160), (930, 1214), (952, 1300)]), (134, 154, 176), 0.0, 3, 0.0)
    rim = spline(arch, closed=False)
    outer = ((rim - (875, 1020)) * (1.17, 1.13) + (875, 1020) + rng.uniform(-14, 14, rim.shape))[::-1]
    for k, color in enumerate((ROCK, ROCK_FAR)):
        rough = rim + (rim - (875, 1000)) * 0.045 * k + rng.uniform(-9, 9, rim.shape)
        if k == 0:
            stage.sheet(np.vstack([rim + rng.uniform(-6, 6, rim.shape), outer]), color, 0.5, 18, 0.14)
        else:
            stage.line(rough, color, 26, 0.75)


def bunting(stage: Stage, t: float) -> None:
    """A string of paper flags, sagging from the roof."""
    xs = np.linspace(-20, 640, 40)
    ys = 565 + 74 * np.sin(np.pi * (xs + 20) / 660)
    stage.line(np.stack([xs, ys], 1), CREAM, 4, 0.8)
    for i, x in enumerate(np.linspace(30, 590, 8)):
        y = 565 + 74 * math.sin(math.pi * (x + 20) / 660)
        sway = 5 * math.sin(t * 1.7 + i)
        stage.sheet([(x - 30, y), (x + 30, y + 4), (x + sway, y + 66)], (BERRY, GOLD, CREAM, (84, 160, 170))[i % 4], 0.3, 7)


def ground(stage: Stage) -> None:
    """The cave floor, its worn stones, the gold the dragon lies on, and the rock table."""
    stage.sheet(spline([(-60, 1310), (200, 1282), (460, 1316), (700, 1290), (900, 1312), (1140, 1286), (1140, 1960), (-60, 1960)]), (100, 70, 92), 0.4, 14)
    stage.sheet(spline([(-60, 1452), (240, 1424), (520, 1462), (820, 1430), (1140, 1452), (1140, 1960), (-60, 1960)]), (84, 56, 80), 0.3, 12)
    rng = np.random.default_rng(12)
    for x, y, r in zip(rng.uniform(0, 1080, 46), rng.uniform(1470, 1880, 46), rng.uniform(8, 30, 46)):
        stage.sheet(oval(x, y, r * 1.6, r * 0.6, rng.uniform(-20, 20), n=9), mix((84, 56, 80), (130, 98, 116), rng.uniform(0, 1)), 0.25, 4)
    stage.sheet(spline([(440, 1338), (610, 1322), (790, 1336), (756, 1380), (700, 1452), (520, 1446), (470, 1384)]), (128, 102, 132), 0.45, 12)
    stage.line([(560, 1362), (590, 1398), (582, 1430)], (86, 64, 96), 4)


def hoard(stage: Stage, t: float) -> None:
    """Coins and a wrapped present in the near corner."""
    rng = np.random.default_rng(21)
    for _ in range(70):
        x = rng.triangular(-60, 60, 470)
        y = rng.uniform(1520, 1660) + max(0, x - 200) * 0.25
        stage.sheet(oval(x, y, 30, 13, rng.uniform(-30, 30), n=14), mix((190, 122, 44), GOLD, rng.uniform(0, 1)), 0.3, 5, 0.4)
    stage.glow(150 + 40 * math.sin(t * 0.9), 1560, 26, (255, 240, 190), max(0.0, math.sin(t * 2.6)) * 0.8)
    stage.sheet([(786, 1520), (938, 1500), (948, 1630), (796, 1650)], (84, 150, 170), 0.4, 12)
    stage.sheet([(776, 1500), (948, 1478), (952, 1520), (780, 1542)], (108, 178, 192), 0.35, 8)
    stage.sheet([(846, 1492), (876, 1488), (890, 1638), (860, 1642)], BERRY, 0.2, 4)
    for turn in (-32, 32):
        stage.sheet(oval(860 + turn, 1470, 34, 18, turn), BERRY, 0.3, 6)


def candle_height(s: "State", i: int) -> float:
    """How tall a candle stands now."""
    tall = s.candle * (1.0, 0.88, 1.1, 0.92, 0.98)[i]
    return tall + (270 * spring((s.relit - 0.5) / 1.2) if i == 2 else 0.0)


def cake(stage: Stage, s: "State") -> None:
    """Two tiers with drips, scorched on the dragon's side after the sigh, and a slice cut out at the end."""
    x0, x1 = CAKE_X - CAKE_W / 2, CAKE_X + CAKE_W / 2
    stage.sheet(oval(CAKE_X, 1336, 196, 30), (214, 204, 220), 0.45, 10)
    stage.sheet(spline([(x0, CAKE_TOP + 4), (CAKE_X, CAKE_TOP - 12), (x1, CAKE_TOP + 4), (x1 + 6, 1326), (CAKE_X, 1346), (x0 - 6, 1326)], steps=6), CREAM, 0.35, 10)
    stage.sheet(spline([(x0 - 3, 1260), (CAKE_X, 1276), (x1 + 3, 1260), (x1 + 3, 1288), (CAKE_X, 1306), (x0 - 3, 1288)], steps=6), BERRY, 0.15, 4)
    icing = [(x0 - 8, CAKE_TOP + 8), (CAKE_X, CAKE_TOP - 24), (x1 + 8, CAKE_TOP + 8)]
    for i, x in enumerate(np.linspace(x1 + 2, x0 - 2, 11)):
        icing.append((x, CAKE_TOP + (26, 62, 30, 48)[i % 4]))
    stage.sheet(spline(icing), (236, 126, 160), 0.3, 6, 0.35)
    for i, x in enumerate(np.linspace(x0 + 22, x1 - 22, 8)):
        stage.sheet(oval(x, 1232 + 9 * (i % 2), 9, 9, n=10), GOLD, 0.3, 4)
    if s.scorch > 0:
        burnt = [(x0 - 9, CAKE_TOP - 2), (CAKE_X - 50, CAKE_TOP - 24), (CAKE_X - 72, 1232), (CAKE_X - 40, 1270), (CAKE_X - 82, 1300), (CAKE_X - 66, 1340), (x0 - 7, 1328)]
        stage.sheet(spline(burnt), (46, 30, 36), 0.0, 4, 0.0, 0.88 * s.scorch)
    if s.cut > 0:
        stage.sheet([(x1 - 76, CAKE_TOP - 8), (x1 + 6, CAKE_TOP + 12), (x1 - 40, 1338)], (150, 92, 70), 0.0, 4, 0.0, s.cut)
        stage.sheet([(x1 - 62, CAKE_TOP + 12), (x1 - 8, CAKE_TOP + 24), (x1 - 39, 1306)], (240, 204, 136), 0.0, 4, 0.0, s.cut)
        stage.line([(x1 - 52, 1262), (x1 - 24, 1266)], BERRY, 12, s.cut)


def slice_of_cake(stage: Stage, at, turn: float, size: float = 1.0) -> None:
    """The cut piece on its own."""
    stage.sheet(place([(-44, -52), (42, -44), (38, 46), (-40, 52)], at, turn, size, size), CREAM, 0.45, 10)
    stage.sheet(place([(-42, -4), (40, 0), (40, 20), (-42, 18)], at, turn, size, size), BERRY, 0.0, 3)
    stage.sheet(place(spline([(-48, -50), (-4, -70), (46, -46), (40, -20), (18, -32), (0, -14), (-22, -34), (-44, -22)]), at, turn, size, size), (236, 126, 160), 0.2, 5)


def candles(stage: Stage, s: "State") -> None:
    """Striped candles with their drips, and each one's smoke once it is out."""
    for i, dx in enumerate(CANDLES):
        x, base = CAKE_X + dx, CAKE_TOP - 6 + abs(dx) * 0.06
        h = candle_height(s, i)
        lean = (0.02, -0.015, 0.008, 0.018, -0.02)[i] * h * min(1.0, h / 300)
        top = (x + lean, base - h)
        outline, spine, _ = tube([(x, base), (x + lean * 0.3, base - h * 0.5), top], [13, 12, 11])
        stage.sheet(outline, CREAM, 0.3, 8, 0.3)
        color = (BERRY, (84, 150, 190), GOLD, (84, 150, 190), BERRY)[i]
        step, y = 34, 12.0
        while y < h - 10:
            k = int(np.clip(y / h * (len(spine) - 1), 0, len(spine) - 2))
            px = spine[k][0]
            stage.line([(px - 11, base - y), (px + 11, base - y - 14)], color, 9)
            y += step
        if h > 150:
            stage.sheet(spline([(top[0] - 16, top[1]), (top[0] + 16, top[1] - 2), (top[0] + 14, top[1] + 22), (top[0] + 9, top[1] + 64), (top[0] + 4, top[1] + 24), (top[0] - 14, top[1] + 18)]), CREAM, 0.2, 5)
        stage.line([top, (top[0], top[1] - 12)], INK, 5)


def smoke(stage: Stage, s: "State") -> None:
    """A curl rising from each blown wick."""
    for i, dx in enumerate(CANDLES):
        age = s.t - s.out[i]
        if not 0 <= age < 3.2:
            continue
        x, y = CAKE_X + dx, CAKE_TOP - 6 - candle_height(s, i) - 14
        rise = min(1.0, age / 1.4)
        ys = np.linspace(0, 190 * rise, 24)
        xs = x + np.sin(ys * 0.045 - s.t * 2.4 + i) * ys * 0.14
        stage.line(np.stack([xs, y - ys], 1), (196, 206, 236), 6, 0.65 * (1 - max(0.0, age - 1.8) / 1.4))


def fires(s: "State") -> list:
    """Each burning wick as `(x, y, size)`."""
    out = []
    for i, dx in enumerate(CANDLES):
        if s.t < s.out[i]:
            h = candle_height(s, i)
            x = CAKE_X + dx + (0.02, -0.015, 0.008, 0.018, -0.02)[i] * h * min(1.0, h / 300)
            out.append((x, CAKE_TOP - 18 + abs(dx) * 0.06 - h, s.flame * (1.0, 0.9, 1.12, 0.94, 1.02)[i]))
    if s.relit >= 0:
        h = candle_height(s, 2)
        out.append((CAKE_X + 0.008 * h * min(1.0, h / 300), CAKE_TOP - 18 - h, 112 * ease(s.relit / 1.2)))
    return out


def dragon(stage: Stage, s: "State") -> None:
    """The dragon from tail to snout, facing right."""
    t = s.still_t
    breathe = math.sin(t * 2.2) * 6
    for k, (ax, ay, lift, color) in enumerate(((178, 1045, 1.0, JADE_DARK), (116, 1085, 0.8, (52, 126, 100)))):
        flap = (math.sin(t * 2.2 + 1) * 8 + s.wing * 70) * lift
        bones = [(ax - 150, ay - 190 - flap), (ax - 236, ay - 34 - flap * 0.6), (ax - 190, ay + 90)]
        membrane = [(ax, ay), (ax - 60, ay - 150 - flap * 0.6), bones[0], (ax - 150, ay - 96 - flap * 0.7), bones[1], (ax - 150, ay - 2), bones[2], (ax - 84, ay + 60), (ax - 10, ay + 80)]
        stage.sheet(spline(membrane, steps=5), color if k == 0 else (148, 96, 130), 0.4, 12)
        for tip in bones:
            stage.line([(ax, ay), ((ax + tip[0]) / 2 - 8, (ay + tip[1]) / 2 - 22), tip], JADE_DARK, 11)
    swing = math.sin(t * 1.5) * 24 + s.wag * 40 * math.sin(t * 11)
    tail, spine, n = tube([(120, 1270), (-30, 1360), (50, 1455), (250, 1486), (392, 1452 - swing * 0.6), (432, 1390 - swing)], [76, 62, 46, 32, 18, 7])
    body = spline([(-60, 1120), (40, 1046 - breathe), (180, 1030 - breathe), (298, 1100), (340, 1220), (318, 1330), (220, 1392), (60, 1396), (-70, 1310)])
    stage.sheet(body, JADE, 0.45, 18)
    stage.sheet(spline([(258, 1072), (316, 1150), (336, 1240), (302, 1328), (236, 1366), (244, 1262), (232, 1150)]), BELLY, 0.2, 6)
    for y in (1150, 1206, 1262, 1316):
        stage.line(spline([(240, y - 6), (286, y + 8), (326, y - 2)], False), (184, 140, 90), 5)
    stage.sheet(spline([(20, 1190), (130, 1158), (218, 1232), (210, 1330), (110, 1372), (22, 1300)]), (76, 168, 122), 0.4, 14)
    foot = [(150, 1330), (240, 1350), (296, 1386), (298, 1414), (262, 1410), (250, 1424), (224, 1406), (204, 1422), (180, 1402), (110, 1404), (96, 1372)]
    stage.sheet(spline(foot, steps=5), JADE, 0.45, 10)
    for x, y in ((296, 1400), (252, 1416), (208, 1416)):
        stage.sheet([(x - 9, y - 9), (x + 22, y + 8), (x - 6, y + 8)], CREAM, 0.3, 4)
    stage.sheet(tail, JADE, 0.45, 12)
    end = spine[-1]
    stage.sheet(place([(-6, 10), (-34, -26), (8, -70), (24, -26), (14, 8)], end, 20 - swing * 0.7), BERRY, 0.35, 8)
    for k in range(6, len(spine) - 6, 8):
        base = spine[k] + n[k] * -1 * np.interp(k / len(spine), (0, 0.5, 1), (66, 36, 8))
        out = -n[k]
        side = np.array((-out[1], out[0]))
        stage.sheet([base - side * 16 - out * 4, base + out * 30, base + side * 16 - out * 4], BERRY, 0.25, 4)

    head = np.array(s.head, np.float64)
    turn = s.tilt
    neck_base = np.array((210.0, 1120.0))
    back = place([(-66, 22)], head, turn)[0]
    bend = np.array(((neck_base[0] + back[0]) / 2 - 122, (neck_base[1] + back[1]) / 2 + 16))
    neck, spine, n = tube([neck_base, bend, back], [92, 62, 54])
    for k in range(5, len(spine) - 3, 6):
        out = n[k] if n[k][0] < 0 else -n[k]
        side = np.array((-out[1], out[0]))
        base = spine[k] + out * np.interp(k / len(spine), (0, 0.5, 1), (84, 58, 50))
        stage.sheet([base - side * 19, base + out * 34 - side * 6, base + side * 19], BERRY, 0.25, 4)
    stage.sheet(neck, JADE, 0.45, 14)
    chest = spine + (n * np.where(n[:, :1] > 0, 1, -1)) * np.interp(np.linspace(0, 1, len(spine)), (0, 0.5, 1), (52, 34, 30))[:, None]
    stage.line(chest, BELLY, 34)
    for k in range(4, len(chest) - 2, 5):
        stage.line([chest[k] - n[k] * 17, chest[k] + n[k] * 17], (184, 140, 90), 4)

    def at(pts):
        return place(pts, head, turn)

    for horn in (((-58, -52), (-150, -120), (-176, -170), (-96, -146), (-20, -74)), ((-12, -70), (-52, -158), (-60, -206), (4, -160), (30, -74))):
        stage.sheet(at(spline(horn, steps=7)), (236, 214, 170), 0.35, 8)
    jaw = s.jaw * 34
    stage.sheet(place(spline([(-20, 20), (60, 30), (164, 30), (172, 52), (96, 72), (8, 80), (-40, 58)]), head + place([(0, 0)], (0, 0), turn)[0], turn + jaw * 0.75), JADE_DARK, 0.35, 8)
    if s.jaw > 0.12:
        stage.sheet(at([(20, 30), (172, 26), (150, 30 + jaw * 1.9), (40, 36 + jaw * 0.6)]), (112, 36, 66), 0.0, 4, 0.0)
        for x in (70, 108, 144):
            stage.flat(at([(x - 10, 30), (x + 8, 30), (x, 52)]), CREAM)
    skull = [(-84, 10), (-78, -54), (-30, -84), (30, -76), (66, -40), (128, -36), (178, -30), (196, -2), (184, 28), (120, 40), (40, 40), (-30, 62), (-72, 48)]
    stage.sheet(at(spline(skull)), JADE, 0.45, 12)
    stage.sheet(at(spline([(-70, -4), (-160, -20), (-130, 14), (-168, 40), (-118, 42), (-134, 76), (-58, 44)], steps=6)), BERRY, 0.3, 8)
    stage.flat(at(oval(166, -18, 10, 7, -20)), (30, 70, 66))
    stage.line(at(spline([(80, 34), (130, 30), (178, 16)], False)), (30, 84, 74), 5)
    stage.flat(at(oval(28, -6, 48, 30, -6)), (156, 98, 134), 0.45 * s.blush)
    ex, ey = 8, -36
    blink = 1.0 if (t % 3.1) > 0.13 or s.frozen else 0.08
    lid = s.lid * blink
    if s.happy:
        stage.line(at(oval(ex, ey + 8, 30, 24, 0, 200, 340, 14)), INK, 11)
    else:
        stage.sheet(at(oval(ex, ey, 33, 34 * max(lid, 0.1))), (255, 244, 214), 0.25, 5)
        if lid > 0.25:
            lx, ly = s.look
            stage.flat(at(oval(ex + lx * 12, ey + ly * 12, 15, 21 * min(1.0, lid))), INK)
            stage.flat(at(oval(ex + lx * 12 - 6, ey + ly * 12 - 8, 6, 6)), (255, 255, 255))
        stage.line(at(oval(ex, ey, 37, 37 * max(lid, 0.14), 0, 186, 354, 18)), (30, 84, 74), 9)
    brow = s.brow
    stage.line(at([(ex - 42, ey - 42 + brow * 14), (ex, ey - 54), (ex + 40, ey - 44 - brow * 18)]), (30, 84, 74), 15)
    # The party hat.
    hat = place([(-46, 0), (4, -132), (44, 2)], at([(-24, -76)])[0], turn - 14 - s.hat * 12)
    stage.sheet(hat, BERRY, 0.4, 9)
    for u in (0.3, 0.62):
        a, b = hat[0] + (hat[1] - hat[0]) * u, hat[2] + (hat[1] - hat[2]) * u
        stage.line([a, b], GOLD, 11)
    stage.sheet(oval(hat[1][0], hat[1][1], 17, 17), CREAM, 0.3, 5)

    elbow, paw = s.arm
    arm, _, _ = tube([(212, 1178), elbow, paw], [46, 31, 25])
    stage.sheet(arm, (76, 168, 122), 0.45, 10)
    px, py = paw
    for dx, dy, a in ((26, -14, -20), (32, 8, 6), (18, 28, 40)):
        stage.sheet(place([(-14, -10), (20, -5), (30, 4), (16, 8), (-14, 12)], (px + dx, py + dy), a), (76, 168, 122), 0.25, 4)
        stage.sheet(place([(24, -3), (44, 8), (22, 8)], (px + dx, py + dy), a), CREAM, 0.2, 3)


def mouth_of(s: "State") -> np.ndarray:
    """Where the dragon's breath leaves it."""
    return place([(190, 30 + s.jaw * 18)], s.head, s.tilt)[0]


def breath(stage: Stage, s: "State") -> None:
    """The first roar: a widening jet of pointed paper flames from the mouth across the candle tops."""
    if s.roar <= 0:
        return
    a = mouth_of(s)
    along = np.array((CAKE_X + 135.0, CAKE_TOP - 55 - s.candle)) - a
    out = along / np.linalg.norm(along)
    side = np.array((-out[1], out[0]))
    reach = along * (0.55 + 0.45 * s.roar) * (0.96 + 0.03 * math.sin(s.t * 11))
    for k, (color, long, wide) in enumerate((((236, 82, 30), 1.0, 1.0), ((255, 160, 40), 0.82, 0.66), ((255, 232, 140), 0.56, 0.36))):
        edges = []
        for sign in (1, -1):
            pts = []
            for i, u in enumerate(np.linspace(0.06, 0.92, 7)):
                lick = 1.0 + (0.34 if i % 2 else -0.14) + 0.2 * math.sin(s.t * 23 + i * 2.3 + sign + k)
                pts.append(a + reach * long * u + side * sign * (10 + 118 * u**0.8) * wide * lick * s.roar)
            edges.append(pts)
        tip = a + reach * long * (1.08 + 0.05 * math.sin(s.t * 19 + k))
        stage.sheet(np.array([a, *edges[0], tip, *edges[1][::-1]]), color, 0.18 if k == 0 else 0.0, 6, 0.0, 0.97, 0.4)


def puffs(stage: Stage, s: "State") -> None:
    """The gentle blow (small rings), the sigh (drooping clouds), and the happy sigh that relights."""
    a = mouth_of(s)
    for age, to, n, big, droop in ((s.gentle, (CAKE_X - 100, CAKE_TOP - 40 - s.candle), 3, 26, 0), (s.sigh, (CAKE_X - 90, 1030), 5, 72, 90),
                                   (s.happy_sigh, (CAKE_X, CAKE_TOP - 40 - s.candle), 3, 24, 30)):
        for i in range(n):
            u = (age - i * 0.17) / 0.9
            if not 0 <= u < 1:
                continue
            p = a + (np.array(to) - a) * ease(u)
            p[1] += droop * math.sin(u * math.pi)
            r = big * (0.4 + 0.8 * u)
            for dx, dy, k in ((0, 0, 1.0), (-r * 0.7, r * 0.25, 0.7), (r * 0.65, r * 0.2, 0.6)):
                stage.sheet(oval(p[0] + dx, p[1] + dy, r * k, r * k * 0.82, n=18), (250, 232, 226), 0.2, 5, 0.2, 0.85 * (1 - u**2), 0.3)


def knight(stage: Stage, s: "State") -> None:
    """The knight, facing left: four heads tall, weight on the back leg, a sword, a plume, and a visor that lifts."""
    if s.knight is None:
        return
    x, y, size = s.knight
    u = size / 520.0
    t = s.still_t
    step = s.walk
    bob = -abs(math.sin(step)) * 14 * u
    stage.sheet(oval(x, y + 4, 118 * u, 22 * u), (30, 18, 36), 0.0, 4, 0.0, 0.5)

    def at(pts):
        return place(pts, (x, y + bob), 0.0, u, u)

    cape_sway = math.sin(t * 2.4) * 10 + (30 if s.walking else 0)
    stage.sheet(at(spline([(14, -330), (66, -316), (112 + cape_sway, -170), (120 + cape_sway * 1.4, -64), (64 + cape_sway, -84), (20, -120)])), (170, 48, 76), 0.4, max(3, int(12 * u)))
    for leg, color in ((1, STEEL_DARK), (-1, STEEL)):
        swing = math.sin(step + (0 if leg > 0 else math.pi)) * 42 if s.walking else (-30 if leg < 0 else 22)
        lift = max(0.0, math.cos(step + (0 if leg > 0 else math.pi))) * 26 if s.walking else 0
        hip, knee, ankle = (14 * leg, -178), (swing * 0.55 + 8 * leg - 8, -98 - lift * 0.5), (swing + 14 * leg, -24 - lift)
        leg_shape, _, _ = tube([hip, knee, ankle], [34, 25, 21])
        stage.sheet(at(leg_shape), color, 0.35, max(3, int(8 * u)))
        stage.sheet(at(oval(knee[0], knee[1], 24, 24)), color, 0.25, max(2, int(5 * u)), 0.45)
        stage.sheet(at(spline([(ankle[0] + 26, ankle[1] - 4), (ankle[0] + 24, ankle[1] + 26), (ankle[0] - 54, ankle[1] + 26), (ankle[0] - 30, ankle[1] + 2), (ankle[0] - 10, ankle[1] - 10)])), STEEL_DARK, 0.3, max(3, int(7 * u)))
    torso = spline([(-66, -334), (0, -356), (66, -336), (62, -268), (44, -206), (56, -160), (0, -146), (-56, -160), (-44, -210), (-70, -272)])
    stage.sheet(at(torso), STEEL, 0.4, max(3, int(10 * u)), 0.4)
    stage.sheet(at(spline([(-36, -318), (-2, -326), (34, -316), (38, -214), (48, -146), (-2, -128), (-46, -144), (-34, -214)], steps=5)), (74, 104, 168), 0.25, max(2, int(5 * u)))
    stage.sheet(at([(-22, -284), (-6, -262), (-20, -244), (2, -254), (14, -232), (16, -260), (34, -272), (12, -276), (6, -298), (-6, -278)]), GOLD, 0.2, max(2, int(3 * u)))
    stage.line(at([(-48, -202), (0, -192), (48, -204)]), (96, 60, 56), max(3, 17 * u))
    stage.sheet(at(oval(-2, -196, 13, 13)), GOLD, 0.2, 3)
    # The sword arm, on the near side.
    shoulder = (-52, -316)
    (ex, ey), (hx, hy), angle = s.sword
    arm, _, _ = tube([shoulder, (ex, ey), (hx, hy)], [27, 21, 18])
    stage.sheet(at(arm), STEEL_DARK, 0.4, max(3, int(9 * u)))
    stage.sheet(at(oval(shoulder[0], shoulder[1], 36, 32, -20)), STEEL, 0.35, max(3, int(7 * u)), 0.5)
    blade = place([(-12, 0), (-10, -218), (0, -250), (10, -218), (12, 0)], (hx, hy), angle)
    stage.sheet(at(blade), (222, 232, 246), 0.4, max(3, int(9 * u)), 0.5)
    stage.line(at(place([(0, -12), (0, -206)], (hx, hy), angle)), STEEL, max(2, 5 * u))
    stage.line(at(place([(-40, 0), (40, 0)], (hx, hy), angle)), GOLD, max(3, 17 * u))
    stage.line(at(place([(0, 4), (0, 42)], (hx, hy), angle)), (110, 68, 58), max(3, 15 * u))
    stage.sheet(at(oval(hx, hy, 25, 23)), STEEL, 0.3, max(2, int(5 * u)), 0.45)
    # The head.
    nod = s.nod

    def head(pts):
        return place(place(pts, (0, -44), 0.0), (-2, -348), nod) * u + (x, y + bob)

    stage.sheet(head(spline([(24, -116), (62, -168), (118, -150 + math.sin(t * 3) * 8), (138, -92), (98, -110), (62, -82), (38, -76)])), BERRY, 0.35, max(3, int(8 * u)))
    helm = spline([(-72, -6), (-76, -62), (-46, -112), (6, -126), (54, -106), (74, -58), (68, 10), (40, 48), (-22, 50), (-66, 30)])
    stage.sheet(head(helm), STEEL, 0.45, max(3, int(11 * u)), 0.5)
    open_ = s.visor
    if open_ > 0.02:
        face = spline([(-70, -46), (-32, -66), (14, -52), (22, -4), (2, 34), (-40, 42), (-66, 18)])
        stage.sheet(head(face), SKIN, 0.0, 3, 0.0)
        puff = s.cheek
        stage.sheet(head(oval(-36, 8, 17 + 12 * puff, 13 + 11 * puff)), (222, 120, 104), 0.25 * puff, 4, 0.2 * puff, 0.85)
        if s.happy:
            stage.line(head(oval(-42, -24, 13, 9, 0, 200, 340, 10)), INK, max(2, 6 * u))
        else:
            stage.flat(head(oval(-43, -25, 8, 10 if (t % 2.7) > 0.12 or s.frozen else 1.5)), INK)
            stage.flat(head(oval(-46, -29, 3, 3)), (255, 255, 255))
        stage.line(head([(-60, -44), (-44, -49 - puff * 4), (-26, -42)]), (110, 62, 50), max(2, 7 * u))
        stage.line(head([(-68, -16), (-78, -4), (-66, 0)]), (176, 108, 84), max(2, 5 * u))
        if puff > 0.3 or s.blow >= 0:
            stage.flat(head(oval(-62, 16, 8, 9)), (130, 56, 62))
        else:
            stage.line(head(spline([(-64, 18), (-50, 24 if s.happy else 18), (-36, 14)], False)), (130, 56, 62), max(2, 5 * u))
        stage.line(head([(10, -48), (20, -8), (4, 34)]), (142, 90, 70), max(2, 9 * u))
    lift = open_ * 108
    visor = place(spline([(-84, -44), (-40, -70), (20, -60), (28, -8), (6, 36), (-48, 40), (-92, 4)]) - (20, -52), (20, -52), lift * 0.82)
    stage.sheet(head(visor), STEEL_DARK if open_ > 0.3 else (186, 198, 218), 0.4, max(3, int(8 * u)), 0.45)
    for k in range(3):
        slit = place(np.array([(-66, -28 + k * 19), (-30, -34 + k * 19), (-6, -30 + k * 19)]) - (20, -52), (20, -52), lift * 0.82)
        stage.line(head(slit), INK, max(2, 7 * u), 0.9)
    stage.sheet(head(oval(20, -52, 13, 13)), GOLD, 0.3, 3, 0.5)


def wind(stage: Stage, s: "State") -> None:
    """The knight's one breath: white paper curls sweeping left across every wick."""
    age = s.blow
    if not -0.02 <= age < 0.9:
        return
    x, y, size = s.knight
    a = np.array((x - 70 * size / 520, y - 376 * size / 520))
    for i, (ty, lag) in enumerate(((-80, 0.0), (-10, 0.05), (60, 0.1))):
        u = ease((age - lag) / 0.34)
        if u <= 0:
            continue
        b = np.array((CAKE_X - 190.0, CAKE_TOP - s.candle * (0.95 - 0.3 * i)))
        us = np.linspace(max(0, u - 0.55), u, 22)
        pts = a + (b - a) * us[:, None]
        pts[:, 1] += np.sin(us * 9 + i * 2) * 26 * us + ty * np.sin(us * math.pi) * 0.5
        stage.line(pts, (238, 246, 255), 16 - 3 * i, 0.9 * (1 - ease((age - 0.5) / 0.4)))
        tip = pts[-1]
        stage.line(oval(tip[0], tip[1] - 22, 22, 22, 0, -30, 250, 18), (238, 246, 255), 9, 0.9 * (1 - ease((age - 0.5) / 0.4)))


def stalactites(stage: Stage) -> None:
    """The nearest sheet: the roof's teeth and two boulders at the near corners."""
    roof = [(-40, -40), (1120, -40), (1120, 470), (1060, 420), (1030, 520), (984, 400), (900, 372), (862, 450), (830, 360), (700, 392),
            (600, 344), (560, 460), (516, 350), (400, 384), (290, 342), (250, 486), (196, 380), (90, 410), (50, 560), (10, 452), (-40, 500)]
    stage.sheet(roof, (48, 30, 62), 0.45, 20, 0.0)
    stage.sheet([(x, y - 90) for x, y in roof], (38, 24, 50), 0.35, 16, 0.0)
    stage.sheet(spline([(-60, 1700), (110, 1680), (220, 1790), (260, 1960), (-60, 1960)]), (44, 28, 54), 0.45, 18)
    stage.sheet(spline([(1140, 1610), (990, 1700), (930, 1830), (860, 1960), (1140, 1960)]), (44, 28, 54), 0.45, 18)


def first_leap(at: dict) -> float:
    """The second the candles first shoot up: on the word, and never later than one breath of fire into the film."""
    return min(at["grew"] - 0.05, 1.6)


class State:
    """What everything is doing at one time, from the named moments."""

    def __init__(self, t: float, at: dict):
        def since(name: str) -> float:
            return t - at[name]

        self.t = t
        blow_at = at["blew"] + 0.05
        self.frozen = at["lifted"] + 0.9 <= t < blow_at + 0.55
        self.still_t = min(t, at["lifted"] + 0.9) if self.frozen else t
        relit_at = at["who"] + 1.25
        self.relit = t - relit_at
        self.out = [blow_at + 0.22 + 0.09 * i for i in range(5)][::-1]

        grow1, grow2, grow3 = first_leap(at), at["now"] + 0.1, at["worse"] - 0.05
        h = 100 + 130 * spring((t - grow1) / 0.8) + 250 * spring((t - grow2) / 1.0) + 70 * spring((t - grow3) / 0.8)
        f = 56 + 28 * spring((t - grow1) / 0.6) + 40 * spring((t - grow2) / 0.7) + 58 * spring((t - grow3) / 0.6)
        shrink = ease((t - blow_at - 0.75) / 0.9)
        h = mix(h, 118.0, shrink)
        self.candle, self.flame = h, f
        self.scorch = ease((t - grow3 - 0.15) / 0.5)

        # The dragon's head, eyes, and breath.
        head, tilt = (352.0, 942.0), 6.0
        look, lid, brow, jaw = (0.9, 0.35), 0.85, 0.0, 0.0
        self.roar = 1.0 if t < grow1 - 0.35 else max(0.0, 1 - (t - grow1 + 0.35) / 0.35)
        self.wing, self.wag, self.blush, self.hat = 0.0, 0.0, 0.0, 0.0
        jaw = 0.9 * self.roar
        down = ease(t / (grow1 - 0.35))
        head = mix(head, (284.0 + 30 * down, 868.0 + 84 * down), self.roar)
        tilt = mix(tilt, 3.0 + 20 * down, self.roar)

        def move(start, dur, to_head=None, to_tilt=None):
            nonlocal head, tilt
            u = ease((t - start) / dur)
            if to_head:
                head = mix(head, to_head, u)
            if to_tilt is not None:
                tilt = mix(tilt, to_tilt, u)
            return u

        u = move(grow1 + 0.05, 0.3, (292.0, 862.0), -12.0)
        if u:
            look, lid, brow = (0.8, -0.5), mix(lid, 1.12, u), -0.8 * u
        u = move(at["so"] - 0.05, 0.7, (356.0, 1022.0), 8.0)
        if u:
            look, lid, brow = (1.0, 0.1), mix(lid, 0.55, u), 0.5 * u
        g = t - at["gently"] + 0.35
        self.gentle = g
        if -0.4 < g < 1.1:
            jaw = 0.22 * ease((g + 0.4) / 0.3) * (1 - ease((g - 0.6) / 0.4))
            self.blush = ease((g + 0.4) / 0.3) * (1 - ease((g - 0.6) / 0.4))
        u = move(grow2 + 0.05, 0.3, (262.0, 866.0), -20.0)
        if u:
            look, lid, brow = (0.5, -1.0), mix(lid, 1.15, u), -1.0 * u
            self.wing = math.sin(min(1.0, (t - grow2) / 0.8) * math.pi)
        s = t - at["sighed"]
        self.sigh = s - 0.25
        u = move(at["sighed"] - 0.15, 0.55, (350.0, 1076.0), 20.0)
        if u:
            look, lid, brow = (0.2, 0.9), mix(lid, 0.42, u), mix(brow, -1.0, u)
            jaw = 0.4 * math.sin(min(1.0, max(0.0, (s - 0.2) / 0.8)) * math.pi)
        u = move(grow3 + 0.1, 0.3, (270.0, 918.0), -10.0)
        if u:
            look, lid, brow, jaw = (0.8, -0.7), mix(lid, 1.15, u), -0.6, 0.0
            self.hat = math.sin(min(1.0, (t - grow3) / 0.6) * math.pi)
        u = move(at["then"] + 0.3, 0.8, (318.0, 934.0), 2.0)
        if u:
            look, lid, brow = (1.0, 0.0), mix(lid, 0.9, u), mix(brow, 0.3, u)
        u = move(at["lifted"], 0.7, (300.0, 912.0), -4.0)
        if u:
            look, lid = (1.0, -0.2), mix(lid, 1.05, u)
        u = move(blow_at + 0.7, 0.5, (342.0, 952.0), 8.0)
        if u:
            look, lid, brow = (0.95, 0.4), 1.1, -0.5
        self.happy = False
        u = move(at["perfect"] + 0.15, 0.5, (336.0, 968.0), -2.0)
        if t >= at["cake"] + 0.15:
            self.happy = True
            brow, self.wag = -0.3, ease((t - at["cake"]) / 0.3) * (1 - ease((t - at["cake"] - 1.0) / 0.4))
        self.happy_sigh = t - (relit_at - 0.75)
        if -0.1 < self.happy_sigh < 0.9:
            jaw = 0.35 * math.sin(min(1.0, max(0.0, self.happy_sigh / 0.7)) * math.pi)
        u = move(relit_at + 0.4, 0.5, (318.0, 930.0), -6.0)
        if u:
            self.happy = False
            look, lid, brow = (0.9, -0.3), 1.0, -0.6
        self.head, self.tilt, self.look, self.lid, self.brow, self.jaw = head, tilt, look, lid, brow, jaw

        # The arm: resting, up at the sigh, then holding the slice.
        elbow, paw = (270.0, 1262.0), (330.0, 1300.0)
        u = ease((t - at["perfect"] - 0.1) / 0.45)
        self.arm = (mix(elbow, (318.0, 1232.0), u), mix(paw, (408.0, 1168.0), u))
        self.cut = ease((t - at["perfect"] + 0.02) / 0.12)

        # The knight: far outside, then in.
        k0 = 2.0
        self.knight, self.walking, self.walk = None, False, 0.0
        come = at["then"] - 0.1
        if k0 <= t < come:
            v = (t - k0) / (come - k0)
            self.knight = (mix(1040.0, 846.0, ease(v * 1.7)), mix(1190.0, 1282.0, v), mix(112.0, 216.0, v))
            self.walking, self.walk = True, t * 7.5
        elif t >= come:
            v = ease((t - come) / 1.55)
            x, y, size = mix(846.0, 852.0, v), mix(1282.0, 1446.0, v), mix(216.0, 500.0, v)
            step_in = ease((t - at["sword2"] + 0.1) / 0.5)
            x = x - 46 * step_in + 30 * ease((t - at["cake"] - 0.3) / 0.6)
            self.knight = (x, y, size)
            self.walking = v < 0.97 or 0.05 < step_in < 0.95
            self.walk = (t - come) * 9.0

        # Sword arm as (elbow, hand, blade angle); angle 0 is straight up, negative leans left.
        sword = ((-104.0, -264.0), (-118.0, -318.0), -12.0)
        for start, dur, pose in (
            (at["looked"] - 0.1, 0.6, ((-98.0, -238.0), (-108.0, -214.0), -150.0)),
            (at["sword2"] - 0.1, 0.45, ((-84.0, -374.0), (-70.0, -430.0), 12.0)),
            (at["perfect"] - 0.16, 0.16, ((-128.0, -262.0), (-176.0, -214.0), -108.0)),
            (at["cake"] + 0.35, 0.6, ((-84.0, -238.0), (-86.0, -200.0), 168.0)),
        ):
            u = ease((t - start) / dur)
            sword = (mix(sword[0], pose[0], u), mix(sword[1], pose[1], u), mix(sword[2], pose[2], u))
        self.sword = sword

        look_up = ease((t - at["looked"]) / 0.45) * (1 - ease((t - at["looked"] - 0.95) / 0.4))
        self.nod = 20 * look_up - 6 * ease((t - at["lifted"]) / 0.4) * (1 - ease((t - blow_at - 0.8) / 0.4))
        self.visor = ease((t - at["lifted"] - 0.05) / 0.35) + 0.0
        again = ease((t - relit_at - 0.6) / 0.4)
        self.cheek = ease((t - at["lifted"] - 0.6) / 0.6) * (1 - ease((t - blow_at) / 0.3))
        self.cheek = max(self.cheek, ease((t - relit_at - 1.35) / 0.8))
        self.blow = t - blow_at
        self.nod += 8 * again


def camera(t: float, at: dict) -> tuple[float, float, float]:
    """Where the eye is: close on the party, back as the candles climb, close again on the breath that ends them."""
    x, y, zoom = 488.0, 1110.0, 1.30
    for when, seconds, to in (
        (at["so"] - 0.1, 1.6, (520.0, 1070.0, 1.30)),
        (at["now"] + 0.05, 0.6, (525.0, 780.0, 1.04)),
        (at["then"] + 0.2, 1.4, (580.0, 790.0, 1.06)),
        (at["lifted"] - 0.15, 0.8, (595.0, 745.0, 1.05)),
        (at["blew"] + 0.75, 1.0, (630.0, 1030.0, 1.34)),
        (at["perfect"] - 0.3, 0.6, (630.0, 1120.0, 1.34)),
        (at["who"] + 0.2, 1.3, (580.0, 930.0, 1.12)),
        (at["who"] + 3.2, 1.6, (575.0, 950.0, 1.14)),
    ):
        u = ease((t - when) / seconds)
        x, y, zoom = mix((x, y, zoom), to, u)
    return x, y, zoom * (1 + 0.012 * math.sin(t * 0.8))


def draw(t: float, at: dict) -> np.ndarray:
    """The whole picture at `t` seconds."""
    s = State(t, at)
    stage = Stage(*camera(s.still_t, at))
    backdrop(stage, s.still_t)
    bunting(stage, s.still_t)
    ground(stage)
    far = s.knight is not None and s.knight[1] < 1300
    if far:
        knight(stage, s)
    cake(stage, s)
    candles(stage, s)
    dragon(stage, s)
    if not far:
        knight(stage, s)
    if s.cut > 0:
        u = ease((t - at["perfect"] - 0.05) / 0.3)
        v = ease((t - at["perfect"] - 0.42) / 0.5)
        pos = mix(mix((CAKE_X + 112.0, 1262.0), (760.0, 1376.0), u), (450.0, 1150.0), v)
        pos = (pos[0], pos[1] - 120 * math.sin(math.pi * v))
        slice_of_cake(stage, pos, mix(mix(0.0, 70.0, u), -8.0, v))
    hoard(stage, s.still_t)
    stalactites(stage)

    burning = fires(s)
    lights = [(x, y - size * 0.4, 110 + size * 1.5, 0.16 + size / 620) for x, y, size in burning]
    lights = [(x, y, r, k / max(1.0, len(burning) ** 0.55)) for x, y, r, k in lights]
    if s.roar > 0:
        lights.append((520.0, 1020.0, 330.0, 0.55 * s.roar))
    warmth = min(1.0, sum(size for _, _, size in burning) / 330 + s.roar)
    stage.relight(warmth, lights)

    breath(stage, s)
    for x, y, size in burning:
        stage.glow(x, y - size * 0.45, size * 1.15, (255, 140, 46), 0.34 / (1 + 0.2 * len(burning)) + 0.05)
    for i, (x, y, size) in enumerate(burning):
        flame(stage, x, y, size, s.still_t, i * 3 + 1, still=s.frozen)
    if t > at["worse"] - 0.05 and t < s.out[2]:
        # Embers falling from the roof the flames are licking.
        rng = np.random.default_rng(8)
        for x, v, p in zip(rng.uniform(430, 800, 26), rng.uniform(120, 300, 26), rng.uniform(0, 1, 26)):
            fall = (p + s.still_t * v / 700) % 1
            stage.glow(x + 16 * math.sin(fall * 9 + x), 440 + fall * 700, 9, (255, 170, 60), 0.9 * (1 - fall))
    smoke(stage, s)
    puffs(stage, s)
    wind(stage, s)
    return np.clip(stage.c, 0, 255)


@kind(arrive="cut", sound="none", moves=True)
def party(ctx: Ctx, el: Element) -> None:
    """V87's picture. Field: `cues`, the named moments as word cues."""
    at = {name: ctx.cue(value) / ctx.fps for name, value in el.get("cues").items()}
    ctx.canvas[:] = draw(ctx.f / ctx.fps, at)


KINDS = {"party": party}
