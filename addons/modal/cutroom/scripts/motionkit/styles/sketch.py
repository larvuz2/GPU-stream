# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Whiteboard Sketch ("sketch"): line icons, shapes, and words drawn by a marker in a hand, on one large whiteboard.

The world is a whiteboard in an aluminum frame, with a faint gloss and the
ghosts of old erased marker, so it reads as a board that has been used. On
their words, icons from the line-icon library (`motionkit.icons`) and
shapes (boxes, circles, arrows, lines, underlines, ticks, crosses,
numbered steps) are drawn stroke by stroke (`draw`), and words are
handwritten letter by letter (`write`); an eraser in a second hand can
wipe any of them away (`erase`). A code-drawn hand holding a marker sits
at the pen tip while anything is being drawn and moves off the frame
between drawings. For how-tos, processes, and ideas.

**Marker.** A stroke is a polyline in world pixels. `marker` draws it into
an 8-bit coverage mask as runs of anti-aliased line whose width wanders a
little along the stroke (two slow sines with seeded phases), with round
caps. The path itself wobbles sideways through `core.jitter_path`, one of
the three ink variants every few frames, so finished ink boils the way the
rest of the motion does. One mask per element, so strokes of one drawing
that cross stay one coat of ink.

**Resolution.** A drawing being drawn is rasterized on screen each frame.
Once it is finished, and a written line once it is written, it is
rasterized once in world space at the scene's master scale (its deepest
zoom, `camera.master_scale`) and shrunk by `camera.LADDER` per step; each
frame takes the smallest kept level at least as fine as the zoom and warps
it into place with one affine transform (`_lay_mask`).

**Timing a drawing.** A drawing's strokes share its duration in proportion
to their length, with a short lift between strokes (`StrokePlan`); the pen
position at any moment is read from the same plan, which is how the hand
knows where the tip is.

**Writing.** Words are set in Caveat once per element as a coverage mask
with each letter's horizontal extent; the reveal wipes across one letter
at a time, and the pen rides the wipe at the height of the ink in that
column (`Lettering`), so the hand moves up and down through the letters as
a writing hand does.

**The hands.** `hand` draws a friendly cartoon hand in a sleeve, gripping a
marker whose cap and nib take the color being drawn, once per skin tone
and ink, with its pen tip recorded; `gripped_eraser` draws the other hand
flat on an eraser. The sleeve beyond each picture is continued to the
frame's edge by `sleeve`, so the arm always leaves the frame however far
up the board the hand is. `hand_at` plans the pen hand's track from every
job in the scene: on the pen while a job runs, gliding between jobs close
together, off the frame otherwise.

**Layout.** `layout_problems` finds written words that run into a drawing
or into other words; the world's views and the board's size come from the
boxes the drawings and words cover (`element_box`), and the board is grown
to fill every close shot the camera takes (`camera.framed_world`).
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from functools import lru_cache
from collections.abc import Callable
from typing import Any

import cv2
import numpy as np
from PIL import Image, ImageDraw

from .. import core
from ..core import Box, Palette, Style, font, noise, resolve, rng
from ..elements import Ctx, Element, SoundEvent, kind
from ..icons import icon_strokes, resolve_icon
from ..timing import fake_timing
from ..camera import LADDER, deepest_zoom, framed_view, framed_world, master_scale, rung

COLORS: dict[str, tuple[int, int, int]] = {
    "board": (250, 250, 247),
    "marker": (30, 30, 36),
    "accent": (47, 111, 235),
    "red": (214, 48, 49),
    "green": (28, 140, 84),
    "frame": (188, 192, 198),
    "wall": (214, 210, 202),
    "outline": (30, 30, 36),
    "sleeve": (104, 118, 146),
}
"""The whiteboard's palette by role: the board, the black marker, a blue accent, and red and green markers; the frame and wall are only seen at the board's edge, and the sleeve is the hand's."""

SKIN: tuple[tuple[int, int, int], ...] = (
    (246, 215, 195),
    (235, 192, 159),
    (217, 164, 126),
    (185, 125, 85),
    (141, 90, 59),
    (94, 59, 39),
)
"""The hand's skin tones, lightest (0) to deepest (5), the same scale a cast's `skin` uses."""


# --- the board --------------------------------------------------------------


def ghosts(w: int, h: int, seed: object = "ghosts") -> np.ndarray:
    """The ghosts of old erased marker over a board of w x h, as a float 0..1 coverage: smeared words, lines, and loops.

    Drawn at a quarter of the size and blurred along a wiping direction, so
    they read as marker that an eraser smeared, not as faint drawings.
    """
    gen = rng("ghosts", seed)
    sw, sh = max(8, w // 4), max(8, h // 4)
    mask = Image.new("L", (sw, sh), 0)
    d = ImageDraw.Draw(mask)
    words = ("plan", "step 2", "why?", "costs", "team", "ideas", "Q3", "draft", "notes", "=", "->", "todo")
    count = max(4, int(sw * sh / 9000))
    for _ in range(count):
        x, y = gen.uniform(0, sw), gen.uniform(0, sh)
        kind = gen.integers(0, 3)
        if kind == 0:
            face = font("hand", int(gen.uniform(12, 30)))
            d.text((x, y), str(gen.choice(words)), font=face, fill=int(gen.uniform(120, 255)))
        elif kind == 1:
            pts = [(x, y)]
            for _ in range(int(gen.integers(2, 5))):
                pts.append((pts[-1][0] + gen.uniform(-40, 40), pts[-1][1] + gen.uniform(-20, 20)))
            d.line(pts, fill=int(gen.uniform(120, 255)), width=2)
        else:
            r = gen.uniform(6, 22)
            d.ellipse([x - r, y - r * 0.8, x + r, y + r * 0.8], outline=int(gen.uniform(120, 255)), width=2)
    small = np.asarray(mask, np.float32) / 255.0
    angle = gen.uniform(-0.3, 0.3)
    k = np.zeros((9, 9), np.float32)
    for i in range(9):
        k[int(round(4 + (i - 4) * math.sin(angle))), i] = 1
    small = cv2.filter2D(small, -1, k / k.sum())
    small = cv2.GaussianBlur(small, (0, 0), 1.2)
    return cv2.resize(small, (w, h), interpolation=cv2.INTER_LINEAR)


def whiteboard(w: int, h: int, seed: object = "board") -> np.ndarray:
    """A whiteboard surface, uint8 RGB h x w: the board color, broad faint gloss, eraser haze, and old marker ghosts.

    The light and the ghosts are single planes at full size; the color and
    the fine grain are worked out a band of rows at a time, so no full-size
    color picture is ever held in floats.
    """
    gen = rng("whiteboard", seed)
    base = np.array(COLORS["board"], np.float32)
    small_h, small_w = max(4, h // 8), max(4, w // 8)
    yy, xx = np.mgrid[0:small_h, 0:small_w].astype(np.float32)
    diag = (xx * 0.8 + yy * 0.45) / max(small_w, small_h)
    gloss = np.zeros((small_h, small_w), np.float32)
    for _ in range(3):
        center, spread = gen.uniform(-0.2, 1.4), gen.uniform(0.04, 0.12)
        gloss += np.exp(-(((diag - center) / spread) ** 2)) * gen.uniform(0.5, 1.0)
    haze = noise(small_h, small_w, 40, gen)
    light = 1 + 0.022 * gloss - 0.02 * np.clip(haze, 0, None)
    light = cv2.resize(light, (w, h), interpolation=cv2.INTER_LINEAR)
    ghost = ghosts(w, h, seed) * 0.1
    shade = np.array([150, 152, 165], np.float32)
    out = np.empty((h, w, 3), np.uint8)
    for y0 in range(0, h, 256):
        y1 = min(h, y0 + 256)
        a = ghost[y0:y1, :, None]
        band = (base * light[y0:y1, :, None]) * (1 - a) + shade * a
        band += gen.standard_normal((y1 - y0, w), dtype=np.float32)[..., None] * 0.8
        out[y0:y1] = np.clip(band + 0.5, 0, 255).astype(np.uint8)
    return out


def frame(canvas: np.ndarray, inner: tuple[int, int, int, int], width: int) -> None:
    """Paint an aluminum frame around `inner` (left, top, right, bottom) on a uint8 canvas, and the wall beyond it.

    The frame's profile, the lip's shade on the board, and the board's
    shadow on the wall are painted in the ring along the frame, and the
    plain wall beyond is filled flat (`core.paint_frame`).
    """
    lip = 14
    shadow_reach = 60
    metal = np.array(COLORS["frame"], np.float32)
    wall = np.array(COLORS["wall"], np.float32)

    def paint(region: np.ndarray, yy: np.ndarray, xx: np.ndarray, dx: np.ndarray, dy: np.ndarray) -> np.ndarray:
        """One band of the ring: the board under the lip's shade, the metal profile, the wall in the board's shadow."""
        outside = np.maximum(dx, dy)
        depth = np.clip(outside / width, 0, 1)
        profile = 0.82 + 0.3 * np.sin(depth * math.pi) - 0.12 * depth
        alu = metal * profile[..., None]
        shadow = np.clip(1 - (outside - width) / shadow_reach, 0, 1) ** 2
        wall_px = wall * (1 - 0.25 * shadow)[..., None]
        lip_shade = 1 - 0.08 * np.clip(1 - (-outside) / lip, 0, 1) ** 2
        ring = (outside > 0) & (outside <= width)
        return np.where((outside <= 0)[..., None], region * lip_shade[..., None], np.where(ring[..., None], alu, wall_px))

    core.paint_frame(canvas, inner, lip, width + shadow_reach, np.full((256, 256, 3), COLORS["wall"], np.uint8), paint)


# --- marker strokes ---------------------------------------------------------


def marker(mask: np.ndarray, points: np.ndarray, width: float, seed: object = 0) -> None:
    """Draw one marker stroke into an 8-bit coverage mask in place: round caps, a width that wanders by about a tenth.

    The width follows two slow sines along the stroke with seeded phases,
    drawn as short runs of anti-aliased line each at its own whole-pixel
    width. A stroke shorter than half its width is a dot, drawn as a dab.
    """
    if len(points) == 0:
        return
    gen = rng("marker", seed)
    a1, a2 = gen.uniform(0, 2 * math.pi, 2)
    if core.path_length(points) < width * 0.5:
        c = points.mean(axis=0)
        cv2.circle(mask, (int(round(c[0] * 16)), int(round(c[1] * 16))), int(round(width * 0.62 * 16)), 255, -1, cv2.LINE_AA, 4)
        return
    pts = core.resample(points, max(1.0, width * 0.4))
    at = np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(pts, axis=0).T))])
    widths = width * (1 + 0.09 * np.sin(at / (width * 7) + a1) + 0.05 * np.sin(at / (width * 2.3) + a2))
    fixed = np.round(pts * 16).astype(np.int32)
    run = 6
    for start in range(0, len(pts) - 1, run):
        stop = min(len(pts), start + run + 1)
        thick = max(1, int(round(float(widths[start:stop].mean()))))
        cv2.polylines(mask, [fixed[start:stop]], False, 255, thick, cv2.LINE_AA, 4)
    for end, w_end in ((fixed[0], widths[0]), (fixed[-1], widths[-1])):
        cv2.circle(mask, (int(end[0]), int(end[1])), int(round(w_end * 0.5 * 16)), 255, -1, cv2.LINE_AA, 4)


def ink_layer(strokes: list[np.ndarray], width: float, size: tuple[int, int], seed: object) -> tuple[np.ndarray, int, int] | None:
    """Marker strokes in screen pixels as one coverage mask over their bounding box: the mask and its top-left corner.

    One mask per element and color, so strokes of one drawing that cross
    stay one coat of ink. Nothing is returned where the strokes are off the
    frame.
    """
    shown = [s for s in strokes if len(s)]
    if not shown:
        return None
    allpts = np.vstack(shown)
    pad = width + 3
    W, H = size
    x0 = int(max(0, math.floor(allpts[:, 0].min() - pad)))
    y0 = int(max(0, math.floor(allpts[:, 1].min() - pad)))
    x1 = int(min(W, math.ceil(allpts[:, 0].max() + pad)))
    y1 = int(min(H, math.ceil(allpts[:, 1].max() + pad)))
    if x0 >= x1 or y0 >= y1:
        return None
    mask = np.zeros((y1 - y0, x1 - x0), np.uint8)
    for k, stroke in enumerate(shown):
        marker(mask, stroke - (x0, y0), width, (seed, k))
    return mask, x0, y0


@dataclass
class StrokePlan:
    """How a drawing's strokes share its time: each stroke's start and end as fractions of the drawing (0..1).

    A stroke's share is its length to the power 0.8 (short strokes are not
    drawn absurdly fast), and a lift of `lift` of the whole sits between
    strokes, where the pen travels to the next start.
    """

    strokes: list[np.ndarray]
    spans: list[tuple[float, float]] = field(default_factory=list)

    @classmethod
    def of(cls, strokes: list[np.ndarray], lift: float = 0.05) -> StrokePlan:
        """Plan a drawing from its strokes in drawing order."""
        weights = [max(1.0, core.path_length(s)) ** 0.8 for s in strokes]
        lifts = min(0.35, lift * max(0, len(strokes) - 1))
        gap = lifts / max(1, len(strokes) - 1)
        total = sum(weights) or 1.0
        spans = []
        t = 0.0
        for k, wgt in enumerate(weights):
            share = (1 - lifts) * wgt / total
            spans.append((t, t + share))
            t += share + (gap if k < len(strokes) - 1 else 0)
        return cls(list(strokes), spans)

    def visible(self, progress: float) -> list[np.ndarray]:
        """The strokes, each cut to how much of it is drawn at `progress` (0..1) through the drawing."""
        out = []
        for stroke, (a, b) in zip(self.strokes, self.spans):
            if progress <= a:
                break
            out.append(core.cut_path(stroke, (progress - a) / max(b - a, 1e-9)))
        return out

    def pen(self, progress: float) -> np.ndarray:
        """Where the pen tip is at `progress`: on the stroke being drawn, or between two strokes during a lift."""
        if not self.strokes:
            return np.zeros(2)
        for k, (stroke, (a, b)) in enumerate(zip(self.strokes, self.spans)):
            if progress < a:
                prev_end = self.strokes[k - 1][-1] if k else stroke[0]
                prev_b = self.spans[k - 1][1] if k else 0.0
                f = core.smoothstep(core.clamp01((progress - prev_b) / max(a - prev_b, 1e-9)))
                return prev_end + (stroke[0] - prev_end) * f
            if progress <= b:
                return core.cut_path(stroke, (progress - a) / max(b - a, 1e-9))[-1]
        return self.strokes[-1][-1]


# --- shapes -----------------------------------------------------------------

SHAPES = ("box", "circle", "arrow", "line", "underline", "check", "cross", "step")
"""The shapes `draw` makes besides icons; `step` is a numbered circle."""


def box_path(cx: float, cy: float, w: float, h: float, seed: object = 0) -> np.ndarray:
    """A hand-drawn box in one stroke: clockwise from the top-left corner, each side bowed a little, overshooting its start."""
    r = rng("box", seed)
    j = r.uniform(-1, 1, 8) * min(w, h) * 0.015
    corners = [
        (cx - w / 2 + j[0], cy - h / 2 + j[1]),
        (cx + w / 2 + j[2], cy - h / 2 + j[3]),
        (cx + w / 2 + j[4], cy + h / 2 + j[5]),
        (cx - w / 2 + j[6], cy + h / 2 + j[7]),
    ]
    out = []
    for k in range(4):
        a, b = np.array(corners[k]), np.array(corners[(k + 1) % 4])
        side = b - a
        normal = np.array([-side[1], side[0]]) / max(1e-6, float(np.hypot(*side)))
        bow = r.uniform(-1, 1) * float(np.hypot(*side)) * 0.012
        t = np.linspace(0, 1, 12, endpoint=False)[:, None]
        out.append(a + side * t + normal * bow * np.sin(np.pi * t))
    start = np.array(corners[0])
    first = np.array(corners[1]) - start
    out.append(start[None, :] + first[None, :] * np.array([[0.0], [0.07]]))
    return np.vstack(out)


def bowed_arrow(p0: tuple[float, float], p1: tuple[float, float], bend: float = 0.0, seed: object = 0) -> list[np.ndarray]:
    """A hand-drawn arrow: a shaft from `p0` to `p1` bowed sideways by `bend` (a fraction of its length), then its head in one stroke, sized to the shaft."""
    a, b = np.array(p0, np.float64), np.array(p1, np.float64)
    length = float(np.hypot(*(b - a)))
    normal = np.array([-(b - a)[1], (b - a)[0]]) / max(length, 1e-6)
    mid = (a + b) / 2 + normal * bend * length
    t = np.linspace(0, 1, 32)[:, None]
    shaft = (1 - t) ** 2 * a + 2 * (1 - t) * t * mid + t**2 * b
    shaft = core.jitter_path(shaft, ("arrow", seed), 0, length * 0.004)
    size = float(np.clip(length * 0.16, 24, 80))
    _, _, heading = core.point_at(shaft, 1.0)
    return [shaft, core.arrowhead(tuple(shaft[-1]), heading, size, 30)]


def check_path(cx: float, cy: float, size: float, seed: object = 0) -> np.ndarray:
    """A hand-drawn tick: a short stroke down, then a long one up to the right."""
    s = size / 2
    j = rng("check", seed).uniform(-1, 1, 6) * size * 0.04
    return core.catmull_rom(
        [(cx - s * 0.8 + j[0], cy + j[1]), (cx - s * 0.25 + j[2], cy + s * 0.55 + j[3]), (cx + s * 0.85 + j[4], cy - s * 0.75 + j[5])],
        samples=10,
    )


def shape_strokes(shape: str, at: tuple[float, float], size: tuple[float, float], points: list[tuple[float, float]] | None = None, bend: float = 0.0, seed: object = 0) -> list[np.ndarray]:
    """A shape's strokes in world pixels, in drawing order: centered on `at` with `size` (w, h), or through `points` for lines and arrows."""
    cx, cy = at
    w, h = size
    if shape == "box":
        return [box_path(cx, cy, w, h, seed)]
    if shape in ("circle", "step"):
        return [core.circle_path(cx, cy, w / 2, h / 2, seed=("circle", seed), overshoot=0.1)]
    if shape == "arrow":
        p0, p1 = (points or [(cx - w / 2, cy), (cx + w / 2, cy)])[:2]
        return bowed_arrow(p0, p1, bend, seed)
    if shape == "line":
        pts = points or [(cx - w / 2, cy), (cx + w / 2, cy)]
        path = core.catmull_rom(pts, 12) if len(pts) > 2 else core.as_path(pts)
        return [core.jitter_path(core.resample(path, 4.0), ("line", seed), 0, max(w, h) * 0.003)]
    if shape == "underline":
        if points:
            (x0, y0), (x1, _) = points[0], points[-1]
        else:
            x0, x1, y0 = cx - w / 2, cx + w / 2, cy
        return [core.underline_path(x0, x1, y0, seed=("underline", seed), sag=abs(x1 - x0) * 0.012)]
    if shape == "check":
        return [check_path(cx, cy, min(w, h), seed)]
    if shape == "cross":
        return core.cross_paths(cx, cy, min(w, h), seed=("cross", seed))
    raise KeyError(f"no shape {shape!r}; the shapes are {', '.join(SHAPES)}, or give an icon")


# --- the hand's track -------------------------------------------------------


@dataclass
class Job:
    """One thing done at the board: its frames, where its tool is at a frame (world pixels), and its ink (none for erasing, which the hand leaves to the eraser)."""

    start: int
    end: int
    pen: Any
    ink: tuple[int, int, int] | None


TRAVEL = 30
"""Frames between two drawings within which the hand stays on the board, gliding from one to the next."""

LEAVE = 10
"""Frames the hand takes to leave the frame after a drawing, or to come in before one."""

ENTER = 6
"""Frames the eraser takes to come in from off the frame before it starts to wipe."""


def hand_at(jobs: list[Job], f: float, to_screen: Any, size: tuple[int, int]) -> tuple[tuple[float, float], tuple[int, int, int]] | None:
    """Where the pen tip is on screen at frame `f`, and its ink, or nothing while the hand is off the frame.

    While a drawing runs the tip is on its pen. Between two drawings fewer
    than `TRAVEL` frames apart it glides from the end of one to the start
    of the next; farther apart, it leaves toward the lower right over
    `LEAVE` frames and comes back the same way before the next. A job with
    no ink (an erase, whose own hand holds the eraser) is never glided
    across, and the pen hand does not come in while one runs, though it may
    still be leaving as the eraser arrives. Positions are interpolated on
    screen, so a camera move between drawings never drags the hand through
    the world.
    """
    inked = sorted((j for j in jobs if j.ink is not None), key=lambda j: j.start)
    blanks = [j for j in jobs if j.ink is None]
    if not inked:
        return None
    W, H = size
    away = (W + 0.12 * W, H + 0.22 * H)
    current = [j for j in inked if j.start <= f <= j.end]
    if current:
        job = current[-1]
        return to_screen(job.pen(f)), job.ink
    before = [j for j in inked if j.end < f]
    prev = max(before, key=lambda j: j.end) if before else None
    nxt = next((j for j in inked if j.start > f), None)
    blocked = any(b.start <= f <= b.end for b in blanks)
    if prev and nxt and nxt.start - prev.end <= TRAVEL and not any(b.start <= nxt.start and b.end >= prev.end for b in blanks):
        t = core.smoothstep((f - prev.end) / max(1, nxt.start - prev.end))
        a, b = to_screen(prev.pen(prev.end)), to_screen(nxt.pen(nxt.start))
        return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t), (prev.ink if t < 0.5 else nxt.ink)
    if prev and f - prev.end < LEAVE:
        t = core.ease_in((f - prev.end) / LEAVE, 2.0)
        a = to_screen(prev.pen(prev.end))
        return (a[0] + (away[0] - a[0]) * t, a[1] + (away[1] - a[1]) * t), prev.ink
    if nxt and nxt.start - f < LEAVE and not blocked:
        t = core.ease_out(1 - (nxt.start - f) / LEAVE, 2.0)
        b = to_screen(nxt.pen(nxt.start))
        return (away[0] + (b[0] - away[0]) * t, away[1] + (b[1] - away[1]) * t), nxt.ink
    return None


# --- the eraser -------------------------------------------------------------


@lru_cache(maxsize=4)
def eraser(size: float = 1.0) -> np.ndarray:
    """A whiteboard eraser seen from above, as an RGBA piece: a blue handle over a gray felt pad, outlined like the hand."""
    ss = 3
    w, h = int(240 * size), int(110 * size)
    img = Image.new("RGBA", (w * ss, h * ss), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    line = max(2, int(6 * size * ss))
    m = line
    d.rounded_rectangle([m, int(h * ss * 0.55), w * ss - m, h * ss - m], radius=int(14 * size * ss), fill=(120, 122, 128), outline=COLORS["outline"], width=line)
    d.rounded_rectangle([m, m, w * ss - m, int(h * ss * 0.66)], radius=int(22 * size * ss), fill=COLORS["accent"], outline=COLORS["outline"], width=line)
    d.line([(int(w * ss * 0.12), int(h * ss * 0.22)), (int(w * ss * 0.88), int(h * ss * 0.22))], fill=(255, 255, 255, 110), width=max(2, line // 2))
    return np.asarray(img.resize((w, h), Image.LANCZOS), np.uint8).copy()


@dataclass
class Gripped:
    """A hand on an eraser: its RGBA picture, the eraser's middle (where the wipe runs), and the sleeve's end where `sleeve` continues it."""

    rgba: np.ndarray
    hold: tuple[float, float]
    cuff: tuple[float, float]
    half: float


@lru_cache(maxsize=16)
def gripped_eraser(skin: int = 2, size: float = 1.0) -> Gripped:
    """The eraser with a hand flat on its back, fingers curled over its far edge, the forearm leaving toward `ARM` into the sleeve.

    Drawn in the same outline and flat color as the pen hand, so the two
    read as one person's hands; `size` scales it with the world, since the
    eraser has to cover the band it wipes.
    """
    ss = 3
    k = size * ss
    pad = eraser(1.0)
    eh, ew = pad.shape[:2]
    ox, oy = 20.0, 40.0
    side = (np.array([430.0, 420.0]) * size).astype(int)
    img = Image.new("RGBA", (int(side[0] * ss), int(side[1] * ss)), (0, 0, 0, 0))
    big = Image.fromarray(pad).resize((int(ew * k), int(eh * k)), Image.LANCZOS)
    img.alpha_composite(big, (int(ox * k), int(oy * k)))
    d = ImageDraw.Draw(img)
    outline = COLORS["outline"]
    line = max(2, int(round(7 * k)))
    skin_color = SKIN[int(np.clip(skin, 0, len(SKIN) - 1))]
    arm = np.array(ARM)
    arm_n = np.array([-arm[1], arm[0]])
    palm = np.array([ox + ew * 0.58, oy + eh * 0.46])

    def at(p: np.ndarray) -> np.ndarray:
        return p * k

    def shape(points: list[tuple[float, float]], fill: tuple[int, int, int]) -> None:
        d.polygon(points, fill=fill, outline=outline, width=line)

    reach = 150.0
    shape([tuple(at(palm + arm * a + arm_n * c)) for a, c in ((20, 50), (reach, 54), (reach, -54), (20, -50))], skin_color)
    cuff_a, cuff_b = reach - 38, reach - 12
    d.polygon([tuple(at(palm + arm * a + arm_n * c)) for a, c in ((cuff_b, 66), (reach + 40, 68), (reach + 40, -68), (cuff_b, -66))], fill=COLORS["sleeve"])
    for sign in (1, -1):
        d.line([tuple(at(palm + arm * cuff_b + arm_n * 66 * sign)), tuple(at(palm + arm * (reach + 40) + arm_n * 68 * sign))], fill=outline, width=line)
    shape([tuple(at(palm + arm * a + arm_n * c)) for a, c in ((cuff_a, 64), (cuff_b, 66), (cuff_b, -66), (cuff_a, -64))], COLORS["board"])
    for j in range(4):
        base = palm - arm * 18 + arm_n * (j - 1.6) * 24
        tip = base - arm * (64 - abs(j - 1.4) * 9)
        shape(_capsule(at(base), at(tip), 13 * k), skin_color)
    thumb = palm + arm_n * 52 + arm * 4
    shape(_capsule(at(thumb), at(thumb + arm_n * 30 - arm * 34), 14 * k), skin_color)
    shape(_blob(at(palm + arm * 10), 58 * k, 50 * k, arm, arm_n, 2.6), skin_color)
    small = img.resize((int(side[0]), int(side[1])), Image.LANCZOS)
    rgba, (cx0, cy0) = _cropped(np.asarray(small, np.uint8))
    cuff = palm + arm * (reach + 32)
    return Gripped(rgba, ((ox + ew / 2) * size - cx0, (oy + eh / 2) * size - cy0), (float(cuff[0] * size - cx0), float(cuff[1] * size - cy0)), 68 * size)


def wipe_path(box: tuple[float, float, float, float], seed: object = 0, spacing: float = 70.0) -> np.ndarray:
    """The zigzag an eraser takes across a box (x0, y0, x1, y1): side to side, working down `spacing` px a row, as a hand wipes a board."""
    x0, y0, x1, y1 = box
    rows = max(2, int(math.ceil((y1 - y0) / spacing)))
    pts = []
    r = rng("wipe", seed)
    for k in range(rows + 1):
        y = y0 + (y1 - y0) * k / rows
        pts.append((x0 + r.uniform(-12, 12), y))
        pts.append((x1 + r.uniform(-12, 12), y + (y1 - y0) / rows * 0.5))
    return core.catmull_rom(pts, 8)


# --- writing ----------------------------------------------------------------


@dataclass
class Lettering:
    """Handwritten words set once: their coverage mask, each letter's extent, and the height of the ink in each column.

    Coordinates are the mask's pixels; `origin` is where the text's
    reference point (its anchor) sits in the mask.
    """

    mask: np.ndarray
    edges: list[tuple[float, float]]
    middle: np.ndarray
    origin: tuple[float, float]

    @classmethod
    def of(cls, text: str, size: float, role: str = "hand", anchor: str = "ls") -> Lettering:
        """Set a line of text at a pixel size; `anchor` is Pillow's (left-baseline by default)."""
        face = font(role, int(size))
        left, top, right, bottom = face.getbbox(text, anchor=anchor)
        pad = int(size * 0.2)
        w, h = int(right - left + 2 * pad), int(bottom - top + 2 * pad)
        origin = (pad - left, pad - top)
        img = Image.new("L", (max(1, w), max(1, h)), 0)
        weight = max(1, round(size * 0.02))
        ImageDraw.Draw(img).text(origin, text, font=face, fill=255, anchor=anchor, stroke_width=weight, stroke_fill=255)
        mask = np.asarray(img, np.uint8)
        edges = []
        start = origin[0] - face.getlength(text) * {"l": 0.0, "m": 0.5, "r": 1.0}.get(anchor[0], 0.0)
        for k in range(len(text)):
            a = start + face.getlength(text[:k])
            b = start + face.getlength(text[: k + 1])
            if text[k].isspace():
                a = b
            edges.append((float(a), float(b)))
        rows = np.arange(h, dtype=np.float32)[:, None]
        ink = mask.astype(np.float32)
        total = ink.sum(axis=0)
        middle = np.where(total > 0, (ink * rows).sum(axis=0) / np.maximum(total, 1), np.nan)
        filled = np.isfinite(middle)
        if filled.any():
            idx = np.arange(w)
            middle = np.interp(idx, idx[filled], middle[filled])
        else:
            middle = np.full(w, h / 2.0)
        return cls(mask, edges, middle.astype(np.float32), (float(origin[0]), float(origin[1])))

    def wipe(self, progress: float) -> float:
        """The x the reveal has reached at `progress` (0..1): letter by letter, each letter wiped across in its own share."""
        letters = [e for e in self.edges if e[1] > e[0]]
        if not letters:
            return float(self.mask.shape[1])
        if progress >= 1:
            return float(self.mask.shape[1])
        k = progress * len(letters)
        i = min(int(k), len(letters) - 1)
        a, b = letters[i]
        return a + (b - a) * (k - i)

    def revealed(self, progress: float, soft: float = 3.0) -> np.ndarray:
        """The coverage mask with only what is written by `progress` kept, with a soft edge `soft` pixels wide."""
        if progress >= 1:
            return self.mask
        x = self.wipe(progress)
        cols = np.arange(self.mask.shape[1], dtype=np.float32)
        keep = np.clip((x - cols) / soft + 0.5, 0, 1)
        return (self.mask * keep[None, :]).astype(np.uint8)

    def pen(self, progress: float) -> tuple[float, float]:
        """Where the pen is at `progress`, in the mask's pixels: at the wipe, at the height of the ink there."""
        x = self.wipe(min(progress, 1.0))
        i = int(np.clip(x, 0, len(self.middle) - 1))
        return x, float(self.middle[i])


# --- the hand ---------------------------------------------------------------


def _capsule(a: np.ndarray, b: np.ndarray, r: float, steps: int = 20) -> list[tuple[float, float]]:
    """A capsule's outline from center `a` to center `b` with radius `r`."""
    v = b - a
    v = v / max(float(np.hypot(*v)), 1e-9)
    n = np.array([-v[1], v[0]])
    pts = []
    for k in range(steps + 1):
        ang = math.pi / 2 + math.pi * k / steps
        pts.append(a + r * (math.cos(ang) * v + math.sin(ang) * n))
    for k in range(steps + 1):
        ang = -math.pi / 2 + math.pi * k / steps
        pts.append(b + r * (math.cos(ang) * v + math.sin(ang) * n))
    return [(float(p[0]), float(p[1])) for p in pts]


def _blob(c: np.ndarray, ra: float, rb: float, u: np.ndarray, n: np.ndarray, power: float = 2.6, steps: int = 64) -> list[tuple[float, float]]:
    """A rounded superellipse's outline, its axes along `u` and `n`."""
    pts = []
    for k in range(steps):
        a = 2 * math.pi * k / steps
        ca, sa = math.cos(a), math.sin(a)
        x = ra * math.copysign(abs(ca) ** (2 / power), ca)
        y = rb * math.copysign(abs(sa) ** (2 / power), sa)
        p = c + x * u + y * n
        pts.append((float(p[0]), float(p[1])))
    return pts


ARM = (0.42, 0.907)
"""The direction the forearm leaves the hand toward, down and to the right."""


@dataclass
class Hand:
    """A drawn hand: its RGBA picture, the pen tip, and the sleeve's end (center and half width) where `sleeve` continues it."""

    rgba: np.ndarray
    tip: tuple[float, float]
    cuff: tuple[float, float]
    half: float
    sleeve_color: tuple[int, int, int]


@lru_cache(maxsize=16)
def hand(skin: int = 2, ink: tuple[int, int, int] = COLORS["marker"], size: float = 1.0) -> Hand:
    """A friendly cartoon right hand gripping a marker, drawn in outline and flat color, its nib and cap in `ink`.

    The marker points down and to the left with its tip at `Hand.tip`; the
    index finger lies along the barrel over it, the thumb under it, and
    the forearm leaves toward `ARM` into a slate sleeve with a white
    cuff. `size` scales the whole drawing (1.0 is about 330 pixels
    from the tip to the sleeve's end).
    """
    ss = 3
    k = size * ss
    tip = np.array([60.0, 420.0])
    side = (np.array([560.0, 640.0]) * size).astype(int)
    img = Image.new("RGBA", (int(side[0] * ss), int(side[1] * ss)), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    outline = COLORS["outline"]
    line = max(2, int(round(7 * k)))
    th = math.radians(55)
    u = np.array([math.cos(th), -math.sin(th)])
    n = np.array([-u[1], u[0]])
    if n[1] < 0:
        n = -n

    def P(s: float, t: float) -> np.ndarray:
        return (tip + s * u + t * n) * k

    def shape(points: list[tuple[float, float]], fill: tuple[int, int, int]) -> None:
        d.polygon(points, fill=fill, outline=outline, width=line)

    skin_color = SKIN[int(np.clip(skin, 0, len(SKIN) - 1))]
    board = COLORS["board"]
    sleeve_color = COLORS["sleeve"]
    arm = np.array(ARM)
    arm_n = np.array([-arm[1], arm[0]])
    base = tip + 240 * u + 85 * n
    reach = 250.0

    def A(along: float, across: float) -> tuple[float, float]:
        p = (base + arm * along + arm_n * across) * k
        return float(p[0]), float(p[1])

    shape([A(0, 66), A(reach, 72), A(reach, -72), A(0, -66)], skin_color)
    d.polygon([A(118, 86), A(reach + 40, 90), A(reach + 40, -90), A(118, -86)], fill=sleeve_color)
    for sign in (1, -1):
        d.line([A(118, 86 * sign), A(reach + 40, 90 * sign)], fill=outline, width=line)
    shape([A(118, 86), A(148, 87), A(148, -87), A(118, -86)], board)
    for j in range(2):
        c = (tip + (165 + j * 46) * u + (100 + j * 8) * n) * k
        shape(_blob(c, 30 * k, 27 * k, u, n, 2.2), skin_color)
    shape(_blob((tip + 238 * u + 58 * n) * k, 96 * k, 78 * k, u, n, 2.8), skin_color)
    shape(_capsule(P(104, 30), P(205, 66), 25 * k), skin_color)
    pts = [P(0, -6), P(0, 6), P(24, 16), P(24, -16)]
    shape([(float(p[0]), float(p[1])) for p in pts], ink)
    pts = [P(22, -20), P(22, 20), P(46, 22), P(46, -22)]
    shape([(float(p[0]), float(p[1])) for p in pts], board)
    pts = [P(44, -22), P(44, 22), P(300, 22), P(300, -22)]
    shape([(float(p[0]), float(p[1])) for p in pts], board)
    shape(_capsule(P(268, 0), P(330, 0), 22 * k), ink)
    shape(_capsule(P(150, -28), P(228, -12), 25 * k), skin_color)
    shape(_capsule(P(76, -10), P(156, -28), 23 * k), skin_color)
    nail = tuple(int(c * 0.86) for c in skin_color)
    d.polygon(_blob(P(86, -13), 13 * k, 10 * k, u, n, 2.4), fill=nail, outline=outline, width=max(1, int(round(4 * k))))
    w, h = int(side[0]), int(side[1])
    small = img.resize((w, h), Image.LANCZOS)
    rgba, (cx0, cy0) = _cropped(np.asarray(small, np.uint8))
    cuff = base + arm * (reach + 32)
    return Hand(rgba, (float(tip[0] * size - cx0), float(tip[1] * size - cy0)), (float(cuff[0] * size - cx0), float(cuff[1] * size - cy0)), 90 * size, sleeve_color)


def _cropped(rgba: np.ndarray) -> tuple[np.ndarray, tuple[int, int]]:
    """A piece cut down to what its alpha covers, and the corner it was cut from, so compositing it blends no empty pixels."""
    ys, xs = np.nonzero(rgba[..., 3])
    if not len(xs):
        return rgba.copy(), (0, 0)
    x0, y0 = max(0, int(xs.min()) - 1), max(0, int(ys.min()) - 1)
    return rgba[y0 : int(ys.max()) + 2, x0 : int(xs.max()) + 2].copy(), (x0, y0)


def sleeve(canvas: np.ndarray, start: tuple[float, float], half: float, color: tuple[int, int, int], line: float) -> None:
    """Continue the hand's sleeve from `start` (its end's center) along `ARM` past the frame's edge, outlined like the hand."""
    h, w = canvas.shape[:2]
    arm = np.array(ARM)
    arm_n = np.array([-arm[1], arm[0]])
    a = np.array(start, np.float64)
    far = a + arm * (h + w)
    quad = np.array([a + arm_n * half, far + arm_n * half, far - arm_n * half, a - arm_n * half])
    x0, y0 = np.floor(quad.min(axis=0)).astype(int) - 4
    x1, y1 = np.ceil(quad.max(axis=0)).astype(int) + 4
    x0, y0 = max(0, x0), max(0, y0)
    x1, y1 = min(w, x1), min(h, y1)
    if x0 >= x1 or y0 >= y1:
        return
    local = np.round((quad - (x0, y0)) * 16).astype(np.int32)
    fill = np.zeros((y1 - y0, x1 - x0), np.uint8)
    cv2.fillConvexPoly(fill, local, 255, cv2.LINE_AA, 4)
    edge = np.zeros_like(fill)
    thick = max(1, int(round(line)))
    cv2.line(edge, tuple(local[0]), tuple(local[1]), 255, thick, cv2.LINE_AA, 4)
    cv2.line(edge, tuple(local[3]), tuple(local[2]), 255, thick, cv2.LINE_AA, 4)
    _blend_band(canvas[y0:y1, x0:x1], fill, edge, color)


def _blend_band(region: np.ndarray, fill: np.ndarray, edge: np.ndarray, color: tuple[int, int, int], strip: int = 48) -> None:
    """Paint a sleeve's fill and outline masks onto a region in one pass, a strip of rows at a time.

    A slanting sleeve covers a fraction of its bounding box, so each strip
    of `strip` rows is blended only between the first and last column its
    masks touch, which keeps the cost near the sleeve's own area.
    """
    fill_c = np.array(color, np.float32)
    edge_c = np.array(COLORS["outline"], np.float32)
    cover = np.maximum(fill, edge)
    for top in range(0, cover.shape[0], strip):
        rows = cover[top : top + strip]
        cols = np.flatnonzero(rows.any(axis=0))
        if not len(cols):
            continue
        a, b = int(cols[0]), int(cols[-1]) + 1
        alpha = rows[:, a:b].astype(np.float32)[..., None] * (1 / 255.0)
        e = edge[top : top + strip, a:b].astype(np.float32)[..., None] * (1 / 255.0)
        paint = fill_c + (edge_c - fill_c) * e
        roi = region[top : top + strip, a:b]
        roi += (paint - roi) * alpha


# --- the style --------------------------------------------------------------

PALETTE = Palette(
    {
        "paper": COLORS["board"],
        "ink": COLORS["marker"],
        "accent": COLORS["accent"],
        "sheet": (255, 255, 255),
        "on-sheet": COLORS["marker"],
        "red": COLORS["red"],
        "green": COLORS["green"],
        "board": COLORS["board"],
        "frame": COLORS["frame"],
        "wall": COLORS["wall"],
    }
)
"""The roles a whiteboard scene names: `ink` is the black marker, `accent` the blue one, and `red` and `green` the other two in the tray."""

ICON = 240.0
"""An icon's side in world pixels unless the element's `size` says otherwise."""

GHOST = 0.04
"""How much of erased marker stays on the board, as a fraction of its ink."""

ERASER = 1.4
"""The eraser's size on screen, in its 240 by 110 pixel pictures per 1080 pixels of the frame's short side, at the zoom the camera has when an erase starts; the band one pass wipes is as tall as the eraser."""

FRAME_WIDTH = 36
"""The aluminum frame's width, in world pixels."""

MARGIN = 420
"""Board beyond the outermost drawing, in world pixels, unless the scene's `world.margin` says otherwise."""

STEP_SHARE = 0.7
"""How much of a numbered step's time goes to its circle; the number is written in the rest."""

ANCHORS = {"left": "ls", "center": "ms", "right": "rs"}
"""Pillow anchors for a written line's `align`: its `place` is the start, middle, or end of its baseline."""

Place = Any
"""A place as a scene names it: `[x, y]`, or an element's id."""


def _clip_out(a: np.ndarray, b: np.ndarray, box: tuple[float, float, float, float] | None, pad: float) -> np.ndarray:
    """Point `a` moved toward `b` until it leaves `box` grown by `pad`, so an arrow from a drawing starts clear of it; never past 45% of the way."""
    if box is None:
        return a
    x0, y0, x1, y1 = box[0] - pad, box[1] - pad, box[2] + pad, box[3] + pad
    if not (x0 <= a[0] <= x1 and y0 <= a[1] <= y1):
        return a
    d = b - a
    exits = [((hi if v > 0 else lo) - p) / v for lo, hi, p, v in ((x0, x1, a[0], d[0]), (y0, y1, a[1], d[1])) if abs(v) > 1e-9]
    return a + d * min(min(exits, default=0.0), 0.45)


@dataclass
class Sketch:
    """A `draw` element worked out in world pixels: its strokes in drawing order, its marker's weight, its duration, and a step's number."""

    strokes: list[np.ndarray]
    weight: float
    frames: int
    number: str = ""
    center: tuple[float, float] = (0.0, 0.0)
    size: float = ICON

    @property
    def box(self) -> tuple[float, float, float, float]:
        """What its ink covers."""
        pts = np.vstack(self.strokes)
        half = self.weight / 2
        x0, y0 = pts.min(axis=0)
        x1, y1 = pts.max(axis=0)
        return float(x0 - half), float(y0 - half), float(x1 + half), float(y1 + half)


def _icon_world(name: str, center: tuple[float, float], size: float) -> list[np.ndarray]:
    """An icon's strokes in drawing order, scaled so its view box is `size` world pixels and centered on `center`."""
    strokes, (bx, by, bw, bh) = icon_strokes(name)
    k = size / max(bw, bh)
    mid = np.array([bx + bw / 2, by + bh / 2])
    return [(np.array(st.points, np.float64) - mid) * k + center for st in strokes]


def sketch_of(data: dict, place: Callable[[Place], tuple[float, float]], boxes: Callable[[str], tuple[float, float, float, float] | None] | None = None) -> Sketch:
    """A `draw` element's strokes in world pixels from its fields, in drawing order and evenly spaced.

    `place` reads a place; `boxes` gives an element's box by id, which an
    arrow from or to a drawing uses to stop short of it.
    """
    seed = core.seed_of("element", str(data.get("id", "")))
    size = float(data.get("size", ICON))
    center = place(data["place"]) if data.get("place") is not None else (0.0, 0.0)
    number = ""
    if data.get("icon"):
        strokes = _icon_world(resolve_icon(str(data["icon"])), center, size)
        weight = float(data.get("weight", size * 0.06))
    else:
        shape = str(data.get("shape", "box"))
        w = float(data.get("w", size))
        h = float(data.get("h", size if shape not in ("box",) else size * 0.6))
        points = [place(p) for p in data.get("points") or []]
        if data.get("from") is not None and data.get("to") is not None:
            a, b = np.array(place(data["from"])), np.array(place(data["to"]))
            gap = float(data.get("gap", 30))
            if boxes is not None:
                a, b = (
                    _clip_out(a, b, boxes(data["from"]) if isinstance(data["from"], str) else None, gap),
                    _clip_out(b, a, boxes(data["to"]) if isinstance(data["to"], str) else None, gap),
                )
            points = [tuple(a), tuple(b)]
        if shape in ("circle", "step") and "h" not in data:
            h = w
        strokes = shape_strokes(shape, center, (w, h), points or None, float(data.get("bend", 0.12 if shape == "arrow" else 0.0)), seed)
        weight = float(data.get("weight", 11.0))
        if shape == "step":
            number = str(data.get("number", 1))
    strokes = [core.resample(s, 3.0) if core.path_length(s) > 3 else s for s in strokes]
    if "dur" in data:
        frames = int(data["dur"])
    else:
        total = sum(core.path_length(s) for s in strokes)
        frames = int(np.clip(round(total / 48 + 6), 12, 44)) + (8 if number else 0)
    return Sketch(strokes, weight, frames, number, (float(center[0]), float(center[1])), size)


def write_frames(data: dict) -> int:
    """How long a `write` takes: its `dur`, else `per_letter` frames (2) for every letter."""
    if "dur" in data:
        return int(data["dur"])
    letters = sum(1 for c in str(data.get("text", "")) if not c.isspace())
    return max(8, int(round(letters * float(data.get("per_letter", 2)))))


@lru_cache(maxsize=256)
def _letters_extent(text: str, size: float, role: str, anchor: str) -> tuple[float, float, float, float]:
    """Where a written line's ink lies relative to its place, in world pixels."""
    lettering = Lettering.of(text, size, role, anchor)
    x0, y0, x1, y1 = _ink_extent(lettering.mask)
    ox, oy = lettering.origin
    return x0 - ox, y0 - oy, x1 - ox, y1 - oy


def write_box(data: dict, place: Callable[[Place], tuple[float, float]]) -> tuple[float, float, float, float]:
    """What a `write` element's ink covers, in world pixels."""
    x, y = place(data["place"])
    ex = _letters_extent(str(data.get("text", "")), float(data.get("size", 90)), str(data.get("font", "hand")), ANCHORS.get(str(data.get("align", "left")), "ls"))
    return x + ex[0], y + ex[1], x + ex[2], y + ex[3]


def element_box(data: dict, place: Callable[[Place], tuple[float, float]], boxes: Callable[[str], Any] | None = None) -> tuple[float, float, float, float] | None:
    """What a drawn or written element covers on the board, in world pixels, or nothing for any other kind."""
    if data.get("kind") == "draw":
        return sketch_of(data, place, boxes).box
    if data.get("kind") == "write":
        return write_box(data, place)
    return None


def _boxes(scene_data: dict, place: Callable[[Place], tuple[float, float]]) -> Callable[[str], tuple[float, float, float, float] | None]:
    """Each drawing's or writing's box by id, for arrows that point at one (arrows themselves are not targets)."""
    by_id = {str(d.get("id")): d for d in scene_data.get("elements", []) if isinstance(d, dict)}

    def box(ref: str) -> tuple[float, float, float, float] | None:
        data = by_id.get(ref)
        if data is None or data.get("from") is not None:
            return None
        return element_box(data, place)

    return box


def layout_problems(scene: dict) -> list[str]:
    """Where a whiteboard's layout gets in its own way: written words running into a picture or into other words, an erase of what is not there, and an icon not found.

    Only icons and numbered steps are pictures words keep clear of; every
    other shape (a box or circle round words, an underline, a cross over
    them, a check beside them, an arrow or line between things) is drawn to
    touch them. An element some `erase` wipes is checked only against what
    is on the board with it, and an erase may wipe only a `draw` or `write`
    element of the scene. An icon the library cannot be sure of
    (`resolve_icon`) is reported with its near misses instead of measured.
    """

    def place(ref: Place) -> tuple[float, float]:
        p = resolve(scene, ref)
        if p is None:
            raise KeyError(f"unknown place {ref!r}")
        return p

    boxes = _boxes(scene, place)
    elements = [d for d in scene.get("elements", []) if isinstance(d, dict)]
    drawn = {str(d.get("id")) for d in elements if d.get("kind") in ("draw", "write")}
    problems = []
    erased = set()
    for data in elements:
        if data.get("kind") == "erase":
            for target in data.get("targets") or []:
                erased.add(str(target))
                if str(target) not in drawn:
                    problems.append(f'"{data.get("id")}" erases "{target}", which is not a drawing or writing of the scene')
    items = []
    for data in elements:
        if data.get("kind") == "draw" and data.get("icon"):
            try:
                resolve_icon(str(data["icon"]))
            except KeyError as e:
                problems.append(f'"{data.get("id")}": {e.args[0]}')
                continue
        if data.get("kind") == "write" or data.get("kind") == "draw" and (data.get("icon") or data.get("shape") == "step"):
            box = element_box(data, place, boxes)
            if box is not None:
                items.append((str(data.get("id")), str(data.get("kind")), box, str(data.get("id")) in erased))
    for i, (a, ka, ba, ea) in enumerate(items):
        for b, kb, bb, eb in items[i + 1 :]:
            if "write" not in (ka, kb) or ea != eb:
                continue
            if ba[0] < bb[2] and bb[0] < ba[2] and ba[1] < bb[3] and bb[1] < ba[3]:
                problems.append(f'"{a}" and "{b}" run into each other on the board')
    return problems


def scene_problems(scene: Any) -> list[str]:
    """The style's own check of a loaded scene, which `cutroom motion check` lists with the engine's: words run into drawings or into other words (`layout_problems`)."""
    return layout_problems(scene.data)


# --- drawing it -------------------------------------------------------------


def _shrunk(mask: np.ndarray, factor: float) -> np.ndarray:
    """A coverage mask made `factor` times smaller by area."""
    if factor >= 1:
        return mask
    h, w = mask.shape[:2]
    return cv2.resize(mask, (max(1, int(round(w * factor))), max(1, int(round(h * factor)))), interpolation=cv2.INTER_AREA)


def _erasers(scene: Any) -> dict[str, list[Element]]:
    """Every `erase` element by the ids it wipes."""
    out: dict[str, list[Element]] = {}
    for el in scene.elements:
        if el.draw is erase_kind:
            for target in el.get("targets") or []:
                out.setdefault(str(target), []).append(el)
    return out


def _erase_frames(el: Element) -> int:
    """How long an erase takes, the eraser's coming in included."""
    return max(ENTER + 4, int(el.get("dur", 20)))


def _eraser_size(ctx: Ctx, el: Element) -> float:
    """An erase's eraser in the world, as a multiple of its 240 by 110 pixel picture: `ERASER` on screen at the zoom the camera has when it starts."""

    def make() -> float:
        zoom = ctx.scene.camera.at(el.at).zoom
        return float(np.clip(ERASER * min(ctx.W, ctx.H) / 1080 / max(zoom, 1e-3), 0.5, 4.0))

    return ctx.piece(("sketch-eraser", el.id), make)


def _wiped(el: Element, ft: int) -> float:
    """How much of its zigzag an erase has wiped at a motion frame, 0 to 1: nothing while the eraser comes in."""
    return core.clamp01((ft - el.at - ENTER + 1) / (_erase_frames(el) - ENTER))


def _wipe(ctx: Ctx, el: Element) -> np.ndarray:
    """An erase's zigzag in world pixels across what it wipes."""

    def make() -> np.ndarray:
        if el.get("box"):
            box = tuple(float(v) for v in el["box"])
        else:
            found = [ctx.piece(("sketch-box", t), lambda t=t: _box_of(ctx, t)) for t in el.get("targets") or []]
            found = [b for b in found if b is not None]
            if not found:
                raise KeyError("an erase needs `targets` (ids of drawings or writing) or a `box`")
            box = (min(b[0] for b in found), min(b[1] for b in found), max(b[2] for b in found), max(b[3] for b in found))
        pad = 20
        return wipe_path((box[0] - pad, box[1] - pad, box[2] + pad, box[3] + pad), el.seed, 66 * _eraser_size(ctx, el))

    return ctx.piece(("sketch-wipe", el.id), make)


def _box_of(ctx: Ctx, element_id: str) -> tuple[float, float, float, float] | None:
    """A drawing's or writing's box in world pixels, by id."""
    target = ctx.scene.element(element_id)
    if target is None:
        raise KeyError(f'an erase names "{element_id}", which is not an element of the scene')
    return element_box(target.data, ctx.place, _boxes(ctx.scene.data, ctx.place))


def _erased(ctx: Ctx, el: Element, mask: np.ndarray, x0: int, y0: int) -> np.ndarray:
    """An element's coverage mask (its top-left corner on screen at `x0, y0`) with what an eraser has wiped taken out, down to a ghost."""
    for eraser_el in ctx.piece(("sketch-erasers",), lambda: _erasers(ctx.scene)).get(el.id, []):
        if ctx.ft < eraser_el.at:
            continue
        progress = _wiped(eraser_el, ctx.ft)
        if progress <= 0:
            continue
        if progress >= 1:
            return (mask.astype(np.float32) * GHOST).astype(np.uint8)
        path = ctx.to_screen(core.cut_path(_wipe(ctx, eraser_el), progress), (-x0, -y0))
        cover = np.zeros_like(mask)
        cv2.polylines(cover, [np.round(path * 16).astype(np.int32)], False, 255, max(1, int(110 * _eraser_size(ctx, eraser_el) * ctx.zoom)), cv2.LINE_AA, 4)
        mask = (mask.astype(np.float32) * (1 - cover.astype(np.float32) / 255.0 * (1 - GHOST))).astype(np.uint8)
    return mask


def _letters(ctx: Ctx, el: Element, key: Any, text: str, size: float, role: str, anchor: str) -> tuple[Lettering, float]:
    """A line of handwriting set once at the scene's master resolution, and that resolution (mask pixels per world pixel)."""
    master = master_scale(ctx.piece(("sketch-deepest",), lambda: deepest_zoom(ctx.scene)))
    lettering = ctx.piece(("sketch-letters", el.id, key, master), lambda: Lettering.of(text, size * master, role, anchor))
    return lettering, master


def lay_letters(
    ctx: Ctx,
    el: Element,
    key: Any,
    text: str,
    size: float,
    role: str,
    anchor: str,
    at: tuple[float, float],
    progress: float,
    color: tuple[float, float, float],
    opacity: float = 1.0,
    dy: float = 0.0,
) -> tuple[float, float]:
    """Write a line of marker letters onto the frame as far as `progress`, and return where the pen is, in world pixels.

    The lettering is set once at the master resolution; a frame takes the
    smallest kept size at least as fine as the screen (written-out lines
    are kept, a line being written is shrunk as it goes), then warps it
    into place with one affine transform, so a camera move glides it at
    sub-pixel steps.
    """
    lettering, master = _letters(ctx, el, key, text, size, role, anchor)
    k = rung(ctx.zoom, master)
    if progress >= 1:
        mask = ctx.piece(("sketch-letters", el.id, key, master, k), lambda: _shrunk(lettering.mask, LADDER**-k))
    else:
        mask = _shrunk(lettering.revealed(progress), LADDER**-k)
    ox, oy = lettering.origin
    pen = lettering.pen(progress)
    pen_world = (at[0] + (pen[0] - ox) / master, at[1] + (pen[1] - oy) / master)
    if progress <= 0:
        return pen_world
    _lay_mask(ctx, el, mask, (at[0] - ox / master, at[1] - oy / master), master, lettering.mask.shape, color, opacity, dy)
    ink = ctx.piece(("sketch-ink", el.id, key, master), lambda: _ink_extent(lettering.mask))
    x0, y0 = ctx.to_screen((at[0] + (ink[0] - ox) / master, at[1] + (ink[1] - oy) / master))
    x1, y1 = ctx.to_screen((at[0] + (ink[2] - ox) / master, at[1] + (ink[3] - oy) / master))
    ctx.mark(el, Box(x0, y0 + dy, x1, y1 + dy), True)
    return pen_world


def _ink_extent(mask: np.ndarray) -> tuple[float, float, float, float]:
    """Where a coverage mask has ink, in its pixels, so a line of words is held to the frame by its letters and not by the room set around them."""
    ys, xs = np.nonzero(mask)
    if len(xs) == 0:
        return 0.0, 0.0, 0.0, 0.0
    return float(xs.min()), float(ys.min()), float(xs.max() + 1), float(ys.max() + 1)


def _lay_mask(
    ctx: Ctx,
    el: Element,
    mask: np.ndarray,
    corner: tuple[float, float],
    master: float,
    master_shape: tuple[int, ...],
    color: tuple[float, float, float],
    opacity: float,
    dy: float,
) -> Box:
    """Warp a coverage mask kept in world space onto the frame and paint it, minus anything an eraser has wiped; returns its box on screen.

    `mask` is a level of the ladder shrunk from a master of `master_shape`
    drawn at `master` pixels per world pixel, its top-left corner at world
    point `corner`; one affine warp scales it to the zoom and places it at
    sub-pixel precision.
    """
    fx, fy = mask.shape[1] / master_shape[1], mask.shape[0] / master_shape[0]
    tx, ty = ctx.to_screen(corner)
    ty += dy
    sx, sy = ctx.zoom / (master * fx), ctx.zoom / (master * fy)
    full = Box(tx, ty, tx + sx * mask.shape[1], ty + sy * mask.shape[0])
    x0, y0 = max(0, int(math.floor(full.x0))), max(0, int(math.floor(full.y0)))
    x1, y1 = min(ctx.W, int(math.ceil(full.x1))), min(ctx.H, int(math.ceil(full.y1)))
    if x0 < x1 and y0 < y1:
        m = np.array([[sx, 0, tx - x0], [0, sy, ty - y0]], np.float32)
        out = cv2.warpAffine(mask, m, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
        out = _erased(ctx, el, out, x0, y0)
        core.blend_mask(ctx.canvas, out, x0, y0, color, opacity)
    return full


def _finished_ink(strokes: list[np.ndarray], weight: float, master: float, seed: object) -> tuple[np.ndarray, tuple[float, float]]:
    """A finished drawing's marker rasterized once in world space at `master` pixels per world pixel, and the world point of its top-left corner."""
    pts = np.vstack(strokes)
    pad = weight / 2 + 4 / master
    corner = (float(pts[:, 0].min() - pad), float(pts[:, 1].min() - pad))
    w = int(math.ceil((pts[:, 0].max() + pad - corner[0]) * master)) + 2
    h = int(math.ceil((pts[:, 1].max() + pad - corner[1]) * master)) + 2
    layer = ink_layer([(s - corner) * master for s in strokes], max(1.5, weight * master), (w, h), seed)
    mask = np.zeros((h, w), np.uint8)
    if layer is not None:
        m, x0, y0 = layer
        mask[y0 : y0 + m.shape[0], x0 : x0 + m.shape[1]] = m
    return mask, corner


def _draw_events(el: Element, scene: Any) -> list[SoundEvent]:
    """The marker squeaking for as long as the drawing takes."""
    return [SoundEvent("marker", el.at, _sketch(scene, el).frames)]


def _draw_busy(el: Element, scene: Any) -> list[tuple[int, int]]:
    """A drawing moves for as long as it is drawn; one that cannot be drawn (an icon or place `layout_problems` reports) for its `dur`."""
    try:
        frames = _sketch(scene, el).frames
    except KeyError:
        frames = int(el.get("dur", 0))
    return [(el.at, el.at + frames)]


def _sketch(scene: Any, el: Element) -> Sketch:
    """A draw element's sketch in a scene."""
    return sketch_of(el.data, scene.place, _boxes(scene.data, scene.place))


def _progress(el: Element, ft: int, frames: int) -> float:
    """How far through its drawing an element is at a motion frame, 0 to 1."""
    if el.arrive != "draw":
        return 1.0 if ft >= el.at else 0.0
    if ft < el.at:
        return 0.0
    return core.clamp01((ft - el.at + 1) / max(1, frames))


@kind(arrive="draw", sound="marker", fixed=False, events=_draw_events, busy=_draw_busy)
def draw_kind(ctx: Ctx, el: Element) -> None:
    """A line icon or a hand-drawn shape, drawn stroke by stroke in marker, the hand holding the pen at its tip.

    `icon` is an icon's name or a few words to find one by (`cutroom motion
    icons QUERY` lists the matches); otherwise `shape` is one of `box`,
    `circle`, `arrow`, `line`, `underline`, `check`, `cross`, `step` (a
    circle with a number written in it). Strokes go in the order a person
    draws (outline first, top first, left to right) and their time is shared
    by length.

    Fields: `icon` or `shape` (`box`); `place` (center); `size` (world px,
    240: an icon's side, a shape's width); `w`, `h` (a shape's own size);
    `points` (places, for a `line`, `arrow`, or `underline`), or `from` and
    `to` (places or element ids; an arrow between two drawings stops
    `gap` px, 30, short of each); `bend` (an arrow's bow, 0.12 of its
    length); `number` (a step's, 1); `color` (role, `ink`); `weight` (world
    px of the marker: an icon's is 6% of its size, a shape's 11); `dur`
    (frames, from the length of its strokes).
    Example: `{"id": "i1", "kind": "draw", "icon": "coffee", "at": {"word": "coffee"}, "until": "end", "place": [480, 1150], "size": 220}`
    """
    sk = ctx.piece(("sketch", el.id), lambda: _sketch(ctx.scene, el))
    color = ctx.color(el.get("color", "ink"))
    _, opacity, dy = ctx.leaving(el)
    opacity *= float(el.get("opacity", 1.0))
    progress = _progress(el, ctx.ft, sk.frames)
    if progress <= 0 or opacity <= 0:
        return
    share = STEP_SHARE if sk.number else 1.0
    strokes = ctx.piece(
        ("sketch-wobble", el.id, ctx.variant),
        lambda: [core.jitter_path(s, (el.seed, i), ctx.variant, sk.weight * 0.07) for i, s in enumerate(sk.strokes)],
    )
    if progress >= share:
        master = master_scale(ctx.piece(("sketch-deepest",), lambda: deepest_zoom(ctx.scene)))
        done, corner = ctx.piece(("sketch-done", el.id, ctx.variant, master), lambda: _finished_ink(strokes, sk.weight, master, (el.seed, ctx.variant)))
        k = rung(ctx.zoom, master)
        level = ctx.piece(("sketch-done", el.id, ctx.variant, master, k), lambda: _shrunk(done, LADDER**-k))
        ctx.mark(el, _lay_mask(ctx, el, level, corner, master, done.shape, color, opacity, dy), False)
    else:
        plan = ctx.piece(("sketch-plan", el.id, ctx.variant), lambda: StrokePlan.of(strokes))
        shown = [ctx.to_screen(s, (0.0, dy)) for s in plan.visible(progress / share)]
        layer = ink_layer(shown, max(1.5, sk.weight * ctx.zoom), ctx.size, (el.seed, ctx.variant))
        if layer is not None:
            mask, x0, y0 = layer
            mask = _erased(ctx, el, mask, x0, y0)
            core.blend_mask(ctx.canvas, mask, x0, y0, color, opacity)
            ctx.mark(el, Box(x0, y0, x0 + mask.shape[1], y0 + mask.shape[0]), False)
    if sk.number and progress > share:
        lay_letters(ctx, el, "number", sk.number, sk.size * 0.62, "marker", "mm", sk.center, (progress - share) / (1 - share), color, opacity, dy)


def _write_events(el: Element, scene: Any) -> list[SoundEvent]:
    """The marker squeaking for as long as the words take."""
    return [SoundEvent("marker", el.at, write_frames(el.data))]


def _write_busy(el: Element, scene: Any) -> list[tuple[int, int]]:
    """Words move for as long as they are written."""
    return [(el.at, el.at + write_frames(el.data))]


@kind(arrive="draw", sound="marker", fixed=False, text=True, required=("text", "place"), events=_write_events, busy=_write_busy)
def write_kind(ctx: Ctx, el: Element) -> None:
    """Words handwritten in marker letter by letter, the hand following the pen.

    `place` is where the line starts on its baseline (or its middle or end,
    by `align`); one element is one line, so a second line is a second
    element `size` times 1.2 or so lower. Keep words clear of drawings:
    leave the space a line needs beside or under an icon.

    Fields: `text`; `place`; `size` (world px of the letters, 90); `align`
    (`left`, `center`, `right`); `font` (`hand`, Caveat; `marker`, Caveat
    Brush); `color` (role, `ink`); `per_letter` (frames, 2) or `dur`.
    Example: `{"id": "t1", "kind": "write", "text": "Start tiny", "at": {"word": "tiny"}, "until": "end", "place": [660, 720], "size": 96}`
    """
    color = ctx.color(el.get("color", "ink"))
    _, opacity, dy = ctx.leaving(el)
    progress = _progress(el, ctx.ft, write_frames(el.data))
    if progress <= 0 or opacity <= 0:
        return
    anchor = ANCHORS.get(str(el.get("align", "left")), "ls")
    lay_letters(ctx, el, "text", str(el["text"]), float(el.get("size", 90)), str(el.get("font", "hand")), anchor, ctx.place(el["place"]), progress, color, opacity * float(el.get("opacity", 1.0)), dy)


def _erase_events(el: Element, scene: Any) -> list[SoundEvent]:
    """The felt scrubbing for as long as the wipe takes."""
    return [SoundEvent("scribble", el.at, _erase_frames(el), 0.8)]


def _erase_busy(el: Element, scene: Any) -> list[tuple[int, int]]:
    """An erase moves while it wipes and while the eraser leaves."""
    return [(el.at, el.at + _erase_frames(el) + LEAVE)]


@kind(arrive="none", sound="scribble", fixed=False, events=_erase_events, busy=_erase_busy)
def erase_kind(ctx: Ctx, el: Element) -> None:
    """A hand with an eraser wiping drawings or words off the board, side to side and working down, leaving a faint ghost.

    The eraser comes in from the lower right over `ENTER` frames, wipes for
    the rest of `dur`, and leaves the way it came over `LEAVE` frames. The
    hand on it has the scene's `world.skin`, and it is about the pen hand's
    size on screen at the zoom the camera has when it starts (`ERASER`).
    The wiped elements stay in the scene (their `until` can stay `"end"`):
    from the wipe on they show only the ghost of their ink.

    Fields: `targets` (ids of `draw` and `write` elements) or `box` (`[x0,
    y0, x1, y1]` in world px); `dur` (frames, 20).
    Example: `{"id": "e1", "kind": "erase", "at": {"word": "instead"}, "until": "end", "targets": ["t1", "x1"]}`
    """
    frames = _erase_frames(el)
    age = ctx.ft - el.at
    if age < 0 or age > frames + LEAVE:
        return
    path = _wipe(ctx, el)
    x, y, _ = core.point_at(path, _wiped(el, ctx.ft))
    sx, sy = ctx.to_screen((x, y))
    away = (ctx.W * 1.2, ctx.H * 1.25)
    if age < ENTER:
        t = core.ease_out((age + 1) / ENTER, 2.0)
        sx, sy = away[0] + (sx - away[0]) * t, away[1] + (sy - away[1]) * t
    elif age > frames:
        t = core.ease_in((age - frames) / LEAVE, 2.0)
        sx, sy = sx + (away[0] - sx) * t, sy + (away[1] - sy) * t
    settings = ctx.scene.data.get("world") or {}
    drawn = math.ceil(ERASER * min(ctx.W, ctx.H) / 1080 * 4) / 4
    grip = gripped_eraser(int(settings.get("skin", 2)), drawn)
    k = ctx.zoom * _eraser_size(ctx, el) / drawn
    hx, hy = grip.hold
    cx, cy = sx + (grip.cuff[0] - hx) * k, sy + (grip.cuff[1] - hy) * k
    sleeve(ctx.canvas, (cx, cy), grip.half * k, COLORS["sleeve"], max(1.5, 7 * ctx.zoom))
    h, w = grip.rgba.shape[:2]
    core.composite(ctx.canvas, grip.rgba, sx, sy, scale=k, anchor=(hx / w, hy / h))


def _jobs(ctx: Ctx) -> list[Job]:
    """Everything the hand does in the scene: each drawing and line of writing with its pen, and each erase (which keeps the hand away)."""
    jobs = []
    for el in ctx.scene.elements:
        if el.draw is draw_kind and el.arrive == "draw":
            sk = ctx.piece(("sketch", el.id), lambda el=el: _sketch(ctx.scene, el))
            plan = ctx.piece(("sketch-pen", el.id), lambda sk=sk: StrokePlan.of(sk.strokes))

            def pen(f: float, el: Element = el, sk: Sketch = sk, plan: StrokePlan = plan) -> tuple[float, float]:
                progress = _progress(el, core.on_twos(int(f)), sk.frames)
                share = STEP_SHARE if sk.number else 1.0
                if sk.number and progress > share:
                    lettering, master = _letters(ctx, el, "number", sk.number, sk.size * 0.62, "marker", "mm")
                    px, py = lettering.pen((progress - share) / (1 - share))
                    return sk.center[0] + (px - lettering.origin[0]) / master, sk.center[1] + (py - lettering.origin[1]) / master
                p = plan.pen(min(1.0, progress / share))
                return float(p[0]), float(p[1])

            jobs.append(Job(el.at, el.at + sk.frames, pen, _ink(ctx, el)))
        elif el.draw is write_kind and el.arrive == "draw":
            frames = write_frames(el.data)

            def write_pen(f: float, el: Element = el, frames: int = frames) -> tuple[float, float]:
                anchor = ANCHORS.get(str(el.get("align", "left")), "ls")
                lettering, master = _letters(ctx, el, "text", str(el["text"]), float(el.get("size", 90)), str(el.get("font", "hand")), anchor)
                px, py = lettering.pen(_progress(el, core.on_twos(int(f)), frames))
                x, y = ctx.place(el["place"])
                return x + (px - lettering.origin[0]) / master, y + (py - lettering.origin[1]) / master

            jobs.append(Job(el.at, el.at + frames, write_pen, _ink(ctx, el)))
        elif el.draw is erase_kind:
            jobs.append(Job(el.at, el.at + _erase_frames(el), lambda f: (0.0, 0.0), None))
    return jobs


def _ink(ctx: Ctx, el: Element) -> tuple[int, int, int]:
    """The color of an element's marker, as the hand's pen shows it."""
    r, g, b = (int(round(c)) for c in ctx.color(el.get("color", "ink")))
    return r, g, b


def overlay(ctx: Ctx, canvas: np.ndarray, f: int) -> None:
    """The hand over everything: at the pen tip while anything is drawn or written, gliding between drawings, off the frame otherwise.

    Its skin is the scene's `world.skin` (0 lightest to 5 deepest, 2 by
    default); `world.hand: false` leaves it out. It keeps one size on
    screen whatever the camera's zoom, and its sleeve runs off the frame's
    lower right.
    """
    settings = ctx.scene.data.get("world") or {}
    if settings.get("hand", True) is False:
        return
    jobs = ctx.piece(("sketch-jobs",), lambda: _jobs(ctx))
    at = hand_at(jobs, ctx.ft, ctx.to_screen, ctx.size)
    if at is None:
        return
    (x, y), ink = at
    scale = round(min(ctx.W, ctx.H) / 1080, 3)
    drawn = hand(int(settings.get("skin", 2)), ink, scale)
    tx, ty = drawn.tip
    sleeve(canvas, (x + drawn.cuff[0] - tx, y + drawn.cuff[1] - ty), drawn.half, drawn.sleeve_color, 7 * scale)
    h, w = drawn.rgba.shape[:2]
    core.composite(canvas, drawn.rgba, x, y, anchor=(tx / w, ty / h))


# --- the world --------------------------------------------------------------


def build_world(scene: dict, size: tuple[int, int]) -> core.World:
    """The whiteboard, sized from what the scene draws and writes on it, in its frame on the wall, with a named view of every drawing (`framed_world`).

    The board reaches `world.margin` (420 px) past the outermost drawing,
    and further where a camera key's shot would otherwise see past it; the
    frame is `FRAME_WIDTH` wide. Views: `wide` (everything drawn), `board`
    (the whole board in its frame), and one per `draw` or `write` element by
    its id; place `center` is the middle of everything drawn.
    """
    settings = scene.get("world") or {}

    def place(ref: Place) -> tuple[float, float]:
        p = resolve(scene, ref)
        if p is None:
            raise KeyError(f"unknown place {ref!r}")
        return p

    boxes = _boxes(scene, place)
    found: dict[str, tuple[float, float, float, float]] = {}
    for data in scene.get("elements", []):
        if not isinstance(data, dict):
            continue
        try:
            box = element_box(data, place, boxes)
        except (KeyError, ValueError, TypeError):
            continue
        if box is not None:
            found[str(data.get("id"))] = box
        elif data.get("kind") == "erase" and data.get("box"):
            x0, y0, x1, y1 = (float(v) for v in data["box"])
            found[str(data.get("id"))] = (x0, y0, x1, y1)
    if found:
        arr = np.array(list(found.values()), np.float64)
        extent = (float(arr[:, 0].min()), float(arr[:, 1].min()), float(arr[:, 2].max()), float(arr[:, 3].max()))
    else:
        extent = (0.0, 0.0, 1600.0, 1600.0)
    seed = settings.get("seed", "board")

    def paint(w: int, h: int, inner: tuple[int, int, int, int]) -> np.ndarray:
        """The whiteboard in its frame on the wall."""
        img = whiteboard(w, h, seed)
        frame(img, inner, FRAME_WIDTH)
        return img

    views = {name: framed_view(np.array([[x0, y0], [x1, y1]]), size, room=1.6, closest=2.0) for name, (x0, y0, x1, y1) in found.items()}
    margin = float(settings.get("margin", MARGIN))
    return framed_world(scene, size, extent, views, pad=0.05, margin=margin, border=FRAME_WIDTH, paint=paint, background=COLORS["wall"])


# --- the demo ---------------------------------------------------------------

DEMO_TEXT = (
    "Want a habit that lasts? Most people reach for willpower. But willpower runs out. Instead, make it stick, in three steps. "
    "One: start tiny, five minutes a day. Two: stack it on something you already do, like your morning coffee. "
    "Three: track it, and never miss twice. Small steps add up."
)

ROWS = (560.0, 900.0, 1240.0)
"""The demo's step rows, by the height of their middles in world pixels."""


SHOTS = {
    "row1": [30, 40, 1070, 810],
    "row2": [20, 420, 1115, 1080],
    "row3": [-35, 450, 1215, 1340],
    "takeaway": [20, 40, 1080, 1625],
}
"""The demo's resting shots down the column, as boxes that pass `check` in both orientations.

At every rest each line of writing on the board, the faint ghosts of
wiped words included, is wholly inside the safe area or wholly out of
frame. A vertical frame's bands above and below the safe area cover about
210 and 430 px of a column shown at its full width, more than the gap
between two rows, so each vertical shot holds everything written so far
(at zooms 0.91, 0.87, 0.76, and 0.85); a horizontal frame's band is 65 px,
so its edges fall in the gaps between rows: row 1 holds the title, rows 2
and 3 leave it out and hold the rows so far, and the takeaway pulls back
to the whole column (1.23, 1.44, 1.07, and 0.6). Row 3's box is wider than
the column so that its vertical shot zooms out, and each box is as tall as
what its horizontal shot must hold, since `core.World.view` fits a box to
the safe area by whichever side binds. The last key pulls back to `wide`.
"""


def demo() -> tuple[dict, dict]:
    """A three-step how-to: a wrong answer written, struck out, and wiped, then the title and three rows of step, icon, and words, the camera moving row by row.

    Each row keeps a column for its numbered step, one for its icon, and the
    rest for its words, so writing never runs into a drawing
    (`layout_problems` finds none); the jobs are cued one after another so
    the hand finishes one before it starts the next.
    """
    timing = fake_timing(DEMO_TEXT)

    def word(w: str, off: int = 0, nth: int = 0) -> dict:
        return {"word": w, "off": off, "nth": nth}

    def row(n: int, y: float, step: dict, icon: str, icon_at: dict, title: str, title_at: dict, note: str, note_at: dict) -> list[dict]:
        return [
            {"id": f"n{n}", "kind": "draw", "shape": "step", "number": n, "at": step, "until": "end", "place": [130, y], "size": 130, "color": "accent", "weight": 10, "dur": 16},
            {"id": f"w{n}", "kind": "write", "text": title, "at": title_at, "until": "end", "place": [520, y - 15], "size": 104, "per_letter": 1.6},
            {"id": f"i{n}", "kind": "draw", "icon": icon, "at": icon_at, "until": "end", "place": [370, y], "size": 200, "dur": 22},
            {"id": f"v{n}", "kind": "write", "text": note, "at": note_at, "until": "end", "place": [522, y + 65], "size": 68, "color": "accent", "per_letter": 1.5},
        ]

    opening = [
        {"id": "q", "kind": "write", "text": "New habit?", "at": word("want"), "until": "end", "place": [560, 120], "size": 90, "align": "center"},
        {"id": "w0", "kind": "write", "text": "Willpower", "at": word("willpower"), "until": "end", "place": [560, 300], "size": 150, "align": "center"},
        {"id": "x0", "kind": "draw", "shape": "line", "at": word("runs"), "until": "end", "points": [[250, 262], [880, 240]], "color": "red", "weight": 16, "dur": 10},
        {"id": "e0", "kind": "erase", "at": word("instead"), "until": "end", "targets": ["q", "w0", "x0"], "dur": 22},
        {"id": "t0", "kind": "write", "text": "Make it stick", "at": word("make", 8), "until": "end", "place": [560, 230], "size": 150, "font": "marker", "align": "center", "per_letter": 1.8},
        {"id": "u0", "kind": "draw", "shape": "underline", "at": word("steps", -4), "until": "end", "points": [[230, 285], [890, 280]], "color": "accent", "weight": 13, "dur": 12},
    ]
    rows = (
        row(1, ROWS[0], word("one"), "timer", word("five"), "Start tiny", word("start", 5), "5 minutes a day", word("minutes", 16))
        + row(2, ROWS[1], word("two", 2), "coffee", word("already"), "Stack it", word("stack", 6), "after morning coffee", word("like"))
        + row(3, ROWS[2], word("three", 2, 1), "calendar-check", word("and"), "Track it", word("track", 8), "never miss twice", word("miss", 4))
    )
    arrows = [
        {"id": "a1", "kind": "draw", "shape": "arrow", "at": word("two", -10), "until": "end", "from": "n1", "to": "n2", "gap": 24, "bend": 0.18, "weight": 9, "dur": 10},
        {"id": "a2", "kind": "draw", "shape": "arrow", "at": word("three", -10, 1), "until": "end", "from": "n2", "to": "n3", "gap": 24, "bend": 0.18, "weight": 9, "dur": 10},
    ]
    ending = [
        {"id": "w4", "kind": "write", "text": "Small steps add up", "at": word("small"), "until": "end", "place": [560, 1580], "size": 112, "font": "marker", "align": "center", "per_letter": 1.6},
        {"id": "b4", "kind": "draw", "shape": "box", "at": word("up", 6), "until": "end", "place": [560, 1556], "w": 860, "h": 200, "color": "red", "weight": 11, "dur": 18},
    ]
    camera = [
        {"at": "start", "view": {"box": [200, 10, 920, 230]}},
        {"at": word("most"), "view": {"box": [60, 0, 1060, 420]}, "dur": 26, "ease": "smooth"},
        {"at": word("one", -8), "view": {"box": SHOTS["row1"]}, "dur": 20},
        {"at": word("two", -10), "view": {"box": SHOTS["row2"]}, "dur": 20},
        {"at": word("three", -10, 1), "view": {"box": SHOTS["row3"]}, "dur": 20},
        {"at": word("small", -8), "view": {"box": SHOTS["takeaway"]}, "dur": 20},
        {"at": word("up", 4), "view": "wide", "dur": 40, "ease": "smooth"},
    ]
    beats = [
        {"at": "start", "title": "Hook"},
        {"at": word("instead"), "title": "Turn"},
        {"at": word("one"), "title": "Steps"},
        {"at": word("small"), "title": "Takeaway"},
    ]
    return {"camera": camera, "beats": beats, "elements": opening + rows + arrows + ending}, timing


STYLE = Style(
    name="sketch",
    title="Whiteboard Sketch",
    summary="Line icons, shapes, and words drawn stroke by stroke in marker by a hand on a whiteboard, the camera panning between them; for how-tos, processes, and explaining an idea step by step.",
    palette=PALETTE,
    kinds={"draw": draw_kind, "write": write_kind, "erase": erase_kind},
    build_world=build_world,
    demo=demo,
    grain={"amount": 0.02, "specks": 0},
    boil=(0.0, 0.0),
    fonts={"title": "marker", "label": "hand", "note": "hand", "body": "hand"},
    drift=0.006,
    overlay=overlay,
    problems=scene_problems,
)
"""The Whiteboard Sketch style."""
