# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""V150's one kind, `yard`: a paper house, a tin weathercock on its roof, and the hen that walks round it.

The yard is a small solid world seen at an elevation: `Stage3` projects `(x, height, z)` so that the view can rise
from the side to above the roof in one move. One wind angle drives everything: the weathercock faces where the wind
comes from, the hen walks to that side of the house, and the smoke and the washing stream away from it. While the
twig is in the axle the rooster alone stops following it. The `cues` field names the moments on the voice.
"""

import math
from functools import lru_cache

import cv2
import numpy as np
from motionkit.elements import Ctx, Element, kind

W, H = 1080, 1920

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


INK = (40, 28, 38)
TIN = (200, 62, 46)
TIN_DARK = (140, 40, 42)
BRASS = (232, 176, 66)
HEN = (250, 244, 228)
HEN_SHADE = (214, 200, 190)
COMB = (222, 58, 52)
GRASS = (126, 158, 78)
GRASS_DARK = (98, 132, 68)
EARTH = (190, 146, 98)
WALL = (238, 204, 150)
WALL_SIDE = (198, 156, 122)
ROOF = (70, 102, 128)
ROOF_DARK = (52, 76, 104)

R = 360.0
RIDGE = 330.0
PERCH = 462.0


def track(t: float, keys, first: float) -> float:
    """A value that eases to each `(start, seconds, target)` in turn."""
    v = first
    for start, seconds, to in keys:
        v = mix(v, to, ease((t - start) / seconds))
    return v


class State:
    """What every part of the yard does at one time; `at` holds the cue times in seconds."""

    def __init__(self, t: float, at: dict):
        self.t = t
        turns = [
            (at["wind1"] - 0.1, 1.15, -180.0),
            (at["again"] - 0.15, 1.15, 0.0),
            (at["gone"] - 1.0, 1.0, -180.0),
        ]
        ring = at["path"] - 0.3
        self.wind = track(t, turns, 0.0) - 47.5 * max(0.0, t - ring - 0.8 * (1 - math.exp(-max(0.0, t - ring))))

        def walk(when: float) -> float:
            late = max(0.0, when - 0.08 - ring)
            return track(when - 0.08, turns, 0.0) - 47.5 * max(0.0, late - 0.8 * (1 - math.exp(-late)))

        self.walk_to = walk(t)
        # Her egg is laid the first time she is on the near side once the question has been asked.
        laid = next(w for w in np.arange(at["keep"] + 1.4, at["keep"] + 12, 1 / 30) if math.sin(math.radians(walk(w))) > 0.72)
        self.egg_at = math.radians(walk(laid))
        self.egg = t - laid
        self.hatch = t - at["open"] - 0.5
        moved = math.cos(math.radians(walk(t + 0.03))) - math.cos(math.radians(walk(t - 0.03)))
        self.walking = abs(walk(t + 0.03) - walk(t - 0.03)) > 0.6
        self.heading = 1.0 if moved > 0 else -1.0
        jam, free = at["jammed"] + 1.05, at["spat"] + 0.25
        head = self.wind
        if jam <= t < free:
            head = 0.0 + 2.4 * math.sin(t * 34) * math.exp(-max(0.0, t - (at["gone"] - 0.7)) * 3) * (t > at["gone"] - 0.7)
        elif free <= t < ring + 0.6:
            head = mix(0.0, self.wind, spring((t - free) / 0.8))
        # The first gust spins him; he stops with a jerk.
        spin = 1 - min(1.0, t / 1.25)
        self.head = head + 900 * spin**2.2 - (9 * math.sin((t - 1.25) * 22) * math.exp(-(t - 1.25) * 7) if t > 1.25 else 0)
        self.jammed = jam <= t < free
        self.storm = ease((t - at["storm"] + 0.3) / 0.8) * (1 - ease((t - at["cluck"] + 0.5) / 1.2))
        self.rain = ease((t - at["rain"] + 1.0) / 0.5) * (1 - ease((t - at["cluck"] + 0.3) / 0.6))
        self.rise = ease((t - at["path"] + 0.35) / 2.1)
        self.elev = math.radians(mix(13.0, 62.0, self.rise))
        # The head: up is 0; positive bends it down to the axle.
        reach = ease((t - at["jammed"] - 0.4) / 0.6) * (1 - ease((t - jam - 0.12) / 0.3))
        spit = ease((t - at["spat"] + 0.05) / 0.2) * (1 - ease((t - at["spat"] - 0.45) / 0.3))
        droop = ease((t - at["waited"] - 0.2) / 1.0) * (1 - ease((t - at["cluck"] - 0.1) / 0.25))
        self.bend = 104 * reach + 16 * droop - 18 * spit
        self.droop = droop
        self.twig_in_beak = at["jammed"] + 0.12 <= t < jam
        self.twig_coming = (t - at["jammed"] + 0.5) / 0.62
        self.twig_fly = t - free
        self.happy = 0.0
        for when, until in ((at["was1"] - 0.2, at["again"] - 0.2), (at["was2"] - 0.2, at["storm"] - 0.6), (at["path"] + 0.2, 1e9), (at["held"] + 0.1, at["gone"] - 0.2)):
            self.happy = max(self.happy, ease((t - when) / 0.25) * (1 - ease((t - until) / 0.25)))
        self.worry = max(ease((t - at["storm"]) / 0.3) * (1 - ease((t - jam) / 0.3)), ease((t - at["gone"] + 0.15) / 0.3) * (1 - ease((t - at["cluck"] - 0.2) / 0.2)))
        self.wide_eyed = ease((t - at["cluck"] - 0.05) / 0.15) * (1 - ease((t - at["spat"] - 0.6) / 0.3))
        # Rolled right back toward the tail.
        self.look_back = ease((t - at["cluck"] - 0.1) / 0.2) * (1 - ease((t - at["spat"]) / 0.2))
        self.cluck = t - at["cluck"]
        # Where she stood before he jammed himself, marked while he stares at it.
        self.missing = ease((t - at["gone"] + 0.1) / 0.35) * (1 - ease((t - at["waited"] - 0.1) / 0.5))
        self.evening = ease((t - at["keep"]) / 4.0)
        self.hearts = t - at["keep"] - 1.6
        self.night = ease((t - at["waited"] - 0.3) / 1.4) * (1 - ease((t - at["cluck"] + 0.4) / 0.8))


class Stage3(Stage):
    """A stage that also projects the yard's points at an elevation."""

    def view(self, elev: float, cy: float) -> None:
        self.se, self.ce, self.cy = math.sin(elev), math.cos(elev), cy

    def at(self, x: float, up: float, z: float) -> tuple[float, float]:
        return (540 + x, self.cy + z * self.se - up * self.ce)

    def poly(self, points, color, **kw) -> None:
        self.sheet([self.at(*p) for p in points], color, **kw)


def sky(st: Stage3, s: State) -> float:
    """The sky, its sun, clouds, and hills; returns the horizon, which slides up and out as the view rises."""
    horizon = mix(1085.0, -520.0, s.rise)
    top = mix((86, 150, 206), (60, 70, 100), s.storm)
    low = mix((250, 214, 160), (130, 130, 150), s.storm)
    ys = (np.arange(H) - H / 2) / st.zoom + st.eye[1]
    u = np.clip((ys - (horizon - 800)) / 800, 0, 1).astype(np.float32)[:, None, None]
    st.c[:] = np.array(top, np.float32) * (1 - u) + np.array(low, np.float32) * u
    st.c *= grain()
    st.glow(190, horizon - 620, 170, (255, 230, 160), 0.8 * (1 - s.storm))
    st.sheet(oval(190, horizon - 620, 62, 62), mix((255, 232, 150), low, s.storm), 0.1, 6)
    for i, (x, y, k) in enumerate(((860, -700, 1.0), (150, -470, 0.7), (640, -330, 0.55))):
        x += 22 * math.sin(s.t * 0.3 + i * 2) + s.t * 6 * k
        cloud(st, x, horizon + y, k, mix((253, 244, 226), (92, 96, 120), s.storm))
    if s.storm > 0.01:
        for x, y, k in ((1500, -760, 1.9), (-500, -640, 1.6), (1400, -520, 1.3)):
            cloud(st, mix(x, {1500: 820, -500: 190, 1400: 640}[x], s.storm), horizon + y, k, (78, 80, 106))
    for base, color, seed in ((-90, (150, 170, 150), 1), (-36, (120, 154, 104), 4)):
        xs = np.linspace(-300, 1380, 30)
        hill = horizon + base + 52 * np.sin(xs / 190 + seed) + 20 * np.sin(xs / 71 + seed * 3)
        st.sheet(np.vstack([np.stack([xs, hill], 1), [(1380, horizon + 90), (-300, horizon + 90)]]), color, 0.2, 8)
    st.sheet([(-300, horizon), (1380, horizon), (1380, 2600), (-300, 2600)], GRASS, 0.25, 10, 0.15)
    return horizon


def cloud(st: Stage, x: float, y: float, k: float, color) -> None:
    pts = [(-150, 20), (-120, -20), (-66, -30), (-30, -74), (40, -72), (74, -30), (130, -34), (160, 14), (110, 40), (-110, 42)]
    st.sheet(spline([(x + a * k, y + b * k) for a, b in pts]), color, 0.16, 12)


def meadow(st: Stage3, s: State, horizon: float) -> None:
    """Tufts and flowers on the ground, and her path: two bare strips until the view rises and shows the ring."""
    rng = np.random.default_rng(150)
    for x, z, r in zip(rng.uniform(-640, 640, 190), rng.uniform(-900, 1250, 190), rng.uniform(0.6, 1.4, 190)):
        px, py = st.at(x, 0, z)
        if py < horizon + 20 or abs(math.hypot(x, z) - R) < 66:
            continue
        sway = 4 * math.sin(s.t * 2.1 + x * 0.02) * (1 + 2 * s.storm)
        for dx, h in ((-12, 22), (0, 34), (12, 20)):
            st.sheet([(px + dx - 6, py), (px + dx + sway, py - h * r), (px + dx + 6, py)], mix(GRASS_DARK, (148, 178, 86), (r - 0.6) / 0.8), 0.12, 3, 0.0)
        if int(x) % 7 == 0:
            st.sheet(oval(px + sway, py - 34 * r, 9, 8, n=10), (250, 236, 170) if int(z) % 2 else (240, 150, 150), 0.2, 3)
    whole = ease((s.rise - 0.12) / 0.5)
    for x in (-R, R):
        worn = spline([st.at(x + dx, 0, z) for dx, z in ((-26, -440), (24, -440), (36, -140), (22, 140), (34, 400), (-30, 400), (-22, 130), (-34, -150))], steps=5)
        st.sheet(worn, EARTH, 0.0, 2, 0.0, 0.92 * (1 - whole))
    if whole > 0:
        a = np.radians(np.linspace(0, 360, 140))
        for ro, ri, col in ((R + 58, R - 58, (170, 128, 84)), (R + 44, R - 44, EARTH)):
            ring = [st.at(ro * math.cos(v), 0, ro * math.sin(v)) for v in a] + [st.at(ri * math.cos(v), 0, ri * math.sin(v)) for v in a[::-1]]
            st.sheet(ring, col, 0.0, 2, 0.0, whole)
        for i, v in enumerate(np.radians(np.arange(0, 360, 9))):
            rad = R + (17 if i % 2 else -17)
            px, py = st.at(rad * math.cos(v), 0, rad * math.sin(v))
            tx, ty = -math.sin(v), math.cos(v) * st.se
            turn = math.degrees(math.atan2(ty, tx))
            for spread in (-26, 0, 26):
                st.line([(px, py), tuple(place([(-17, 0)], (px, py), turn + spread)[0])], (128, 90, 60), 4, whole * 0.8)


def washing(st: Stage3, s: State) -> None:
    """A line of washing behind the house; every cloth streams away from where the wind comes."""
    z, lean = -520.0, -math.cos(math.radians(s.wind))
    lean *= 1 - ease(s.rise * 2.2)
    for x in (-500, -150):
        st.line([st.at(x, 0, z), st.at(x, 210, z)], (120, 86, 66), 14)
    st.line([st.at(-500, 204, z), st.at(-325, 186, z), st.at(-150, 204, z)], (90, 70, 66), 4)
    for i, (x, w, col) in enumerate(((-440, 90, (244, 240, 232)), (-320, 76, (216, 100, 96)), (-215, 56, (96, 150, 190)))):
        px, py = st.at(x, 194, z)
        flap = math.sin(s.t * (6 + 5 * s.storm) + i * 1.7)
        sw = lean * (96 + 10 * flap)
        st.sheet([(px - w / 2, py), (px + w / 2, py), (px + w / 2 + sw, py + 92 - 30 * abs(lean) + 8 * flap), (px - w / 2 + sw, py + 98 - 30 * abs(lean) - 8 * flap)], col, 0.3, 8)


def house(st: Stage3, s: State) -> None:
    """A box with a gable roof whose ridge runs across, a door, two windows, and a smoking chimney."""
    a, b, wall = 165.0, 105.0, 190.0
    st.sheet([st.at(x, 0, z) for x, z in ((-a - 6, b - 20), (a + 46, -b), (a + 86, b + 40), (-a + 36, b + 62))], (48, 66, 48), 0.0, 2, 0.0, 0.4)
    st.poly([(-a, 0, b), (a, 0, b), (a, wall, b), (-a, wall, b)], WALL)
    lit = mix((126, 172, 200), (255, 210, 110), max(s.storm, s.evening))
    st.poly([(-34, 0, b + 1), (40, 0, b + 1), (40, 112, b + 1), (3, 132, b + 1), (-34, 112, b + 1)], (150, 92, 70))
    for x in (-120, 70):
        st.poly([(x, 70, b + 1), (x + 56, 70, b + 1), (x + 56, 134, b + 1), (x, 134, b + 1)], lit)
        st.line([st.at(x + 28, 70, b + 2), st.at(x + 28, 134, b + 2)], (110, 80, 70), 5)
        st.line([st.at(x, 102, b + 2), st.at(x + 56, 102, b + 2)], (110, 80, 70), 5)
    st.poly([(-a - 24, wall - 12, -b - 24), (a + 24, wall - 12, -b - 24), (a + 8, RIDGE, 0), (-a - 8, RIDGE, 0)], ROOF_DARK)
    for side in (-a, a):
        st.poly([(side, wall, b), (side, wall, -b), (side, RIDGE - 8, 0)], WALL_SIDE, shadow=0.1)
    front = [(-a - 24, wall - 12, b + 24), (a + 24, wall - 12, b + 24), (a + 8, RIDGE, 0), (-a - 8, RIDGE, 0)]
    st.poly(front, ROOF)
    for k in (0.3, 0.55, 0.8):
        up, z, x = mix(wall - 12, RIDGE, k), mix(b + 24, 0, k), mix(a + 24, a + 8, k)
        for i in range(int(2 * x / 36)):
            px, py = st.at(-x + 36 * i + (18 if k == 0.55 else 0), up, z)
            st.line([(px, py), (px + 18, py + 9), (px + 36, py)], ROOF_DARK, 4)
    cx, cz = 108.0, -30.0
    st.poly([(cx - 24, 250, cz), (cx + 24, 250, cz), (cx + 24, 356, cz), (cx - 24, 356, cz)], (176, 96, 78))
    st.poly([(cx - 30, 356, cz), (cx + 30, 356, cz), (cx + 30, 372, cz), (cx - 30, 372, cz)], (130, 74, 66))
    lean = -math.cos(math.radians(s.wind)) * (1 - ease(s.rise * 2.2))
    px, py = st.at(cx, 378, cz)
    for i in range(7):
        u = (s.t * 0.75 + i / 7) % 1
        st.sheet(oval(px + lean * u * 250, py - u * (110 - 60 * abs(lean)) + 8 * math.sin(u * 9 + i), 12 + 30 * u, 10 + 24 * u, n=14), (236, 232, 228), 0.05, 4, 0.0, 0.85 * (1 - u))


def twig(st: Stage, p, turn: float, size: float) -> None:
    pts = place([(-70, 0), (-20, -5), (30, 3), (74, -2)], p, turn, size, size)
    st.line(pts, (104, 70, 44), 13 * size)
    st.line(place([(30, 3), (52, -26)], p, turn, size, size), (104, 70, 44), 7 * size)
    st.sheet(spline(place([(48, -24), (70, -48), (86, -38), (70, -20)], p, turn, size, size)), (112, 168, 70), 0.25, 4)


def rooster(st: Stage3, s: State) -> None:
    """The tin weathercock: a flat cutout on an axle, so its width is the cosine of where it faces."""
    base = st.at(0, RIDGE - 4, 0)
    top = st.at(0, PERCH - 30, 0)
    st.line([base, top], (84, 70, 76), 16)
    st.sheet(oval(base[0], base[1], 30, 12), (96, 80, 84), 0.3, 6)
    a = math.radians(s.head)
    c = math.cos(a)
    thin = math.copysign(max(0.22, abs(c)), c if c else 1)
    lift = math.sin(a) * st.se
    tall = max(st.ce, 0.86)
    ox, oy = st.at(0, PERCH, 0)

    def P(pts):
        p = np.asarray(pts, np.float64)
        return np.stack([ox + p[:, 0] * thin, oy + p[:, 1] * tall + p[:, 0] * lift * 0.5], 1)

    # The arrow he stands on.
    st.line(P([(-150, 36), (150, 36)]), BRASS, 13)
    st.sheet(P([(140, 16), (188, 36), (140, 56)]), BRASS, 0.3, 6)
    st.sheet(P([(-182, 14), (-136, 36), (-182, 58), (-162, 36)]), BRASS, 0.3, 6)
    st.sheet(oval(top[0], top[1] + 4, 24, 24), BRASS, 0.35, 6)
    if s.jammed:
        twig(st, (top[0] + 22, top[1] - 2), -34, 0.95)
    for x in (-12, 30):
        st.line(P([(x, -26), (x + 6, 30)]), BRASS, 11)
        st.line(P([(x + 6, 30), (x + 32, 36)]), BRASS, 9)
    wag = 5 * math.sin(s.t * 3) * (1 - s.jammed)
    for col, lift_, far in (((40, 96, 108), -168, -164), ((58, 134, 120), -128, -192), (BRASS, -82, -188), (TIN_DARK, -46, -156)):
        st.sheet(spline(P([(-48, -84), (-96, lift_ + wag + s.droop * 22), (far, lift_ + 12 + wag + s.droop * 28), (far + 22, lift_ + 52 + s.droop * 24), (-62, -42)])), col, 0.3, 7)
    st.sheet(spline(P([(-86, -70), (-52, -112), (4, -102), (46, -142), (84, -128), (92, -74), (52, -22), (-18, -14), (-66, -30)])), TIN, 0.36, 10)
    st.sheet(spline(P([(-52, -78), (6, -88), (40, -62), (6, -34), (-44, -46), (-70, -68)])), TIN_DARK, 0.25, 6)
    for k in range(3):
        st.line(P([(-46 + k * 20, -50 + k * 3), (-6 + k * 16, -66 + k * 5)]), BRASS, 4)

    neck = np.array((52.0, -108.0))
    ang = math.radians(s.bend)
    rot = np.array([[math.cos(ang), math.sin(ang)], [-math.sin(ang), math.cos(ang)]])

    def Hd(pts):
        return P((np.asarray(pts, np.float64) - neck) @ rot + neck)

    st.sheet(spline(Hd([(24, -92), (36, -150), (48, -196), (92, -206), (108, -172), (88, -130), (94, -84), (58, -76)])), TIN, 0.3, 7)
    d = s.droop
    st.sheet(spline(Hd([(46, -198), (38 - 30 * d, -236 + 26 * d), (60 - 16 * d, -222 + 16 * d), (64 - 24 * d, -252 + 40 * d), (82, -226 + 8 * d), (96 - 8 * d, -246 + 30 * d), (104, -198)])), COMB, 0.3, 6)
    openness = 1.0 if s.twig_in_beak or 0 < s.cluck < 0 else 0.0
    st.sheet(Hd([(102, -186), (156, -170 - 6 * openness), (104, -162)]), BRASS, 0.3, 5)
    st.sheet(Hd([(102, -162), (142, -158 + 12 * openness), (100, -146)]), (206, 140, 50), 0.2, 4)
    st.sheet(spline(Hd([(92, -150), (108, -130), (98, -108), (84, -122)])), COMB, 0.25, 5)
    if s.twig_in_beak:
        p = Hd([(140, -160)])[0]
        twig(st, p, 72 * thin, 0.8)
    # The eye: a lid, a pupil that rolls back to the tail, and a brow that says the rest.
    eye = np.array((76.0, -176.0))
    r = 17 + 7 * s.wide_eyed
    st.sheet(Hd(oval(eye[0], eye[1], r, r)), (255, 250, 236), 0.2, 3, 0.0)
    if s.happy > 0.5:
        st.sheet(Hd(oval(eye[0], eye[1], r + 2, r + 2)), TIN, 0.0, 1, 0.0)
        st.line(Hd(oval(eye[0], eye[1] + 7, 16, 16, 0, 200, 340, 12)), INK, 7)
        st.sheet(Hd(oval(54, -150, 15, 10)), (240, 130, 110), 0.0, 1, 0.0, 0.8)
    else:
        px = mix(6.0, -10.0, s.look_back)
        st.sheet(Hd(oval(eye[0] + px, eye[1] + 1 + 5 * d, 9, 10)), INK, 0.0, 1, 0.0)
        st.sheet(Hd(oval(eye[0] + px + 3, eye[1] - 3 + 5 * d, 3, 3)), (255, 255, 255), 0.0, 1, 0.0)
        if d > 0.1:
            st.sheet(Hd(oval(eye[0], eye[1], r + 1, r + 1, 0, 180, 360)), TIN, 0.1, 2, 0.0, min(1.0, d * 1.4))
    tilt = 17 * s.worry + 1
    st.line(Hd([(eye[0] - 18, eye[1] - 30 + tilt * 0.4), (eye[0] + 2, eye[1] - 34 - tilt * 0.4), (eye[0] + 18, eye[1] - 30 - tilt)]), INK, 5)
    st.sheet(oval(ox + 70 * thin, oy - 150 * tall, 5, 5), BRASS, 0.0, 1)


def hen(st: Stage3, s: State) -> None:
    """The white hen at her place on the path, facing the way she walks, looking up once she stands."""
    a = math.radians(s.walk_to)
    x, z = R * math.cos(a), R * math.sin(a)
    px, py = st.at(x, 0, z)
    size = 1.12 + 0.14 * math.sin(a) * (1 - s.rise) + 0.12 * s.rise
    walking = s.walking
    face = s.heading if walking else (-1.0 if x > 0 else 1.0)
    step = s.t * 17 if walking else 0.0
    bob = abs(math.sin(step)) * 9 if walking else 0.0
    peck = 0.0
    if not walking:
        peck = max(0.0, math.sin(s.t * 2.3)) ** 6 * (s.t < 9 or s.cluck > 0.9)
    if 0 <= s.cluck < 0.9:
        bob = 26 * abs(math.sin(s.cluck * 10)) * (1 - s.cluck / 0.9)
        peck = 0.0
    st.sheet(oval(px, py + 4, 78 * size, 20 * size), (40, 56, 36), 0.0, 1, 0.0, 0.35)

    def P(pts):
        return place(pts, (px, py - bob), 0.0, face * size, size)

    for k, off in enumerate((-18, 22)):
        swing = 20 * math.sin(step + k * math.pi) if walking else 0.0
        st.line(P([(off, -40), (off + swing, -2)]), (230, 150, 48), 9)
        st.line(P([(off + swing, -2), (off + swing + 20, 0)]), (230, 150, 48), 7)
    st.sheet(spline(P([(-52, -96), (-104, -148), (-92, -100), (-112, -92), (-70, -60)])), HEN_SHADE, 0.3, 7)
    st.sheet(spline(P([(-78, -86), (-30, -106), (20, -96), (46, -124), (70, -112), (70, -70), (30, -32), (-30, -30), (-68, -52)])), HEN, 0.36, 10)
    st.sheet(spline(P([(-46, -78), (10, -86), (28, -64), (-6, -46), (-56, -58)])), HEN_SHADE, 0.25, 5)
    hx, hy = 62 + 26 * peck, -146 + 100 * peck
    st.sheet(spline(P([(30, -90), (hx - 22, hy), (hx + 20, hy), (66, -84)])), HEN, 0.2, 5)
    st.sheet(spline(P([(hx - 24, hy - 14), (hx - 12, hy - 46), (hx - 2, hy - 30), (hx + 10, hy - 48), (hx + 18, hy - 22)])), COMB, 0.25, 5)
    st.sheet(oval(*P([(hx, hy)])[0], 33 * size, 31 * size), HEN, 0.25, 6)
    st.sheet(P([(hx + 26, hy - 8), (hx + 60, hy + 4), (hx + 26, hy + 12)]), (236, 160, 50), 0.25, 4)
    st.sheet(spline(P([(hx + 24, hy + 10), (hx + 34, hy + 26), (hx + 18, hy + 30), (hx + 14, hy + 14)])), COMB, 0.2, 3)
    up = 0.0 if walking or peck > 0.2 else 1.0
    ex, ey = P([(hx + 9, hy - 6)])[0]
    st.sheet(oval(ex, ey - 2 * up, 7.5 * size, 8.5 * size), INK, 0.0, 1, 0.0)
    st.sheet(oval(ex + 2.5, ey - 5 * up - 2, 2.6, 2.6), (255, 255, 255), 0.0, 1, 0.0)
    for k in range(3):
        st.line(P([(hx + 6 - 4 * k, hy - 14), (hx + 1 - 7 * k, hy - 21 + 2 * k)]), INK, 2.6)


def missing_hen(st: Stage3, s: State) -> None:
    """A dashed outline of the hen on the empty spot before his beak."""
    if s.missing <= 0.01:
        return
    px, py = st.at(R, 0, 0)
    body = spline([(-78, -86), (-112, -150), (-40, -106), (30, -100), (42, -140), (42, -156), (66, -178), (90, -160), (92, -128), (72, -66), (30, -30), (-30, -28), (-68, -52)], steps=10)
    parts = [np.vstack([body, body[:1]]), np.array([(90, -156), (124, -142), (91, -134)]), np.array([(-18, -28), (-18, -2), (4, 0)]), np.array([(22, -28), (22, -2), (44, 0)])]
    for part in parts:
        line = place(part, (px, py), 0.0, -1.2, 1.2)
        dense = np.vstack([np.linspace(p, q, max(2, int(math.dist(p, q) / 3)), endpoint=False) for p, q in zip(line, line[1:])])
        for i in range(0, len(dense) - 5, 10):
            st.line(dense[i : i + 6], (255, 250, 232), 6, s.missing * (0.82 + 0.18 * math.sin(s.t * 7)))
    st.sheet(oval(px - 80, py - 188, 6, 6, n=8), (255, 250, 232), 0.0, 1, 0.0, s.missing)


def egg(st: Stage3, s: State) -> None:
    """The one new thing of the second round: an egg left on the path, which a chick opens at the end."""
    if s.egg < 0:
        return
    px, py = st.at(R * math.cos(s.egg_at), 0, R * math.sin(s.egg_at))
    pop = spring(s.egg / 0.6)
    rock = 9 * math.sin(s.egg * 14) * math.exp(-s.egg * 1.5) + 7 * math.sin(s.t * 26) * (-0.6 < s.hatch < 0)
    st.sheet(oval(px, py + 6, 54, 13), (40, 56, 36), 0.0, 1, 0.0, 0.35)
    if s.hatch < 0:
        st.sheet(spline(place([(0, -96), (30, -74), (40, -34), (26, -4), (0, 4), (-26, -4), (-40, -34), (-30, -74)], (px, py), rock, pop, pop)), (253, 246, 226), 0.35, 8)
        return
    up = spring(s.hatch / 0.5)
    st.sheet(oval(px, py - 36 - 30 * up, 32, 32), (250, 208, 60), 0.3, 6)
    for side in (-1, 1):
        st.sheet(oval(px + side * 11, py - 42 - 30 * up, 4.5, 5.5), INK, 0.0, 1, 0.0)
    st.sheet([(px - 10, py - 30 - 30 * up), (px + 10, py - 30 - 30 * up), (px, py - 14 - 30 * up)], (236, 140, 50), 0.2, 3)
    st.sheet(place([(-40, -34), (-22, -50), (-8, -34), (8, -52), (22, -36), (40, -46), (26, -4), (0, 4), (-26, -4)], (px, py)), (253, 246, 226), 0.35, 8)
    st.sheet(place([(-28, -10), (-14, -26), (2, -14), (16, -28), (30, -8), (16, 8), (-14, 6)], (px + 22 + 50 * up, py - 96 - 40 * up + 60 * up * up), 40 * up), (253, 246, 226), 0.3, 6)


def hearts(st: Stage3, s: State) -> None:
    """While she goes round, his chimney's smoke comes out as paper hearts."""
    for i in range(5):
        u = (s.hearts - i * 0.75) / 2.4
        if not 0 < u < 1:
            continue
        px, py = st.at(108, 378, -30)
        size = (0.6 + 1.1 * u) * (1 if i % 2 else 0.8)
        heart = [(0, 30), (-34, -2), (-32, -28), (-14, -34), (0, -18), (14, -34), (32, -28), (34, -2)]
        at = (px + 60 * u + 22 * math.sin(u * 7 + i), py - 250 * u)
        st.sheet(spline(place(heart, at, 9 * math.sin(u * 5 + i), size, size)), (236, 92, 110), 0.25, 6, 0.2, min(1.0, 4 * (1 - u)))


def camera(t: float, at: dict) -> tuple[float, float, float]:
    """Close on him while he spins, wide for who is where, close for his face and the twig, wide for the ring."""
    wide = (540.0, 960.0, 1.0)
    shots = [
        (1.45, 0.7, wide),
        (at["was2"] + 0.55, 0.55, (660.0, 950.0, 1.42)),
        (at["jammed"] - 0.25, 0.4, (535.0, 800.0, 2.4)),
        (at["held"] + 0.15, 0.6, wide),
        (at["waited"] + 0.1, 0.7, (575.0, 790.0, 1.8)),
        (at["cluck"] - 0.55, 0.45, wide),
        (at["spat"] - 0.3, 0.35, (450.0, 950.0, 1.4)),
        (at["path"] - 0.35, 1.2, (540.0, 1000.0, 1.1)),
    ]
    view = (665.0, 985.0, 1.45)
    for start, seconds, to in shots:
        view = mix(view, to, ease((t - start) / seconds))
    return view[0], view[1], view[2] * (1 + 0.012 * math.sin(t * 0.9))


def rain(st: Stage3, s: State) -> None:
    if s.rain <= 0.01:
        return
    rng = np.random.default_rng(5)
    lean = -math.cos(math.radians(s.wind)) * 46
    m = np.zeros((H, W), np.uint8)
    for x, y, v in zip(rng.uniform(-200, 1280, 420), rng.uniform(0, H, 420), rng.uniform(1500, 2300, 420)):
        y = (y + s.t * v) % (H + 80) - 80
        x = x + lean * y / 300
        cv2.line(m, (int(x), int(y)), (int(x + lean * 0.25), int(y + 52)), int(110 + v / 20), 3, cv2.LINE_AA)
    st.c += (np.array((206, 222, 250), np.float32) - st.c) * (m.astype(np.float32)[..., None] / 255.0 * 0.75 * s.rain)


def draw(t: float, at: dict) -> np.ndarray:
    """The whole picture at `t` seconds."""
    s = State(t, at)
    st = Stage3(*camera(t, at))
    st.view(s.elev, mix(1330.0, 1245.0, s.rise))
    horizon = sky(st, s)
    meadow(st, s, horizon)
    washing(st, s)
    egg(st, s)
    behind = math.sin(math.radians(s.walk_to)) < -0.02
    if behind:
        hen(st, s)
    house(st, s)
    rooster(st, s)
    if not behind:
        hen(st, s)
    if 0 <= s.twig_coming < 1:
        u = s.twig_coming
        x, y = st.at(0, PERCH, 0)
        twig(st, (x + 140 + 460 * (1 - u), y - 165 - 150 * (1 - u) + 60 * math.sin(u * 7) * (1 - u)), 72 - 500 * (1 - u), 0.8)
    if s.twig_fly >= 0 and s.twig_fly < 1.2:
        u = s.twig_fly
        x, y = st.at(0, PERCH, 0)
        twig(st, (x + 40 + 420 * u, y - 260 * u + 900 * u * u), 520 * u, 0.95)
    for k, col in ((1.0 * s.storm, (0.66, 0.68, 0.86)), (0.55 * s.night, (0.62, 0.62, 0.9))):
        if k > 0:
            st.c *= (1 - k) + k * np.array(col, np.float32)
    st.c *= (1 - s.evening) + s.evening * np.array((1.03, 0.9, 0.82), np.float32)
    rain(st, s)
    missing_hen(st, s)
    hearts(st, s)
    if s.jammed and s.happy < 0.5 and s.night > 0.2:
        # A drop gathers at his beak and falls.
        u = (t * 0.9) % 1
        x, y = st.pts((540 + 140, st.at(0, PERCH, 0)[1] - 120))
        cv2.circle(st.c, (int(x), int(y + 300 * u * u)), int(6 + 7 * min(1, u * 4)), (190, 215, 245), -1, cv2.LINE_AA)
    if 0 <= s.cluck < 1.0:
        hx, hy = st.at(R * math.cos(math.radians(s.walk_to)), 210, 0)
        for ang in (-120, -90, -60):
            r0, r1 = 40 + 90 * s.cluck, 80 + 110 * s.cluck
            st.line(place([(r0, 0), (r1, 0)], (hx, hy + 30), ang), (255, 250, 220), 10, 1 - s.cluck)
    return np.clip(st.c, 0, 255)


@kind(arrive="cut", sound="none", moves=True)
def yard(ctx: Ctx, el: Element) -> None:
    """V150's picture. Field: `cues`, the named moments as word cues."""
    at = {name: ctx.cue(value) / ctx.fps for name, value in el.get("cues").items()}
    ctx.canvas[:] = draw(ctx.f / ctx.fps, at)


KINDS = {"yard": yard}
