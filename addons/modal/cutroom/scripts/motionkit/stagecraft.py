# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The cut paper the story styles are made of: shapes, their two looks, and the stock props.

Paper Theater and Shadow Play tell their stories with the same pieces: a
character rig (`characters.py`), procedural settings (`scenery.py`), and the
props here. All three describe what they draw the same way, as a list of
[`Cut`]s: a polygon, a material name, and how its edge was made. A cut does
not know its color. A material is a word (`skin`, `top`, `roof`, `window`)
that a style resolves, so one setting is paper by day, paper by night, and
a silhouette at dusk without being described again.

The two painters are the two looks:

- [`paint_paper`] lays the cuts down in order as flat pieces of paper. Each
  piece casts a small soft shadow on what is already laid, its upper-left
  edge catches the light and its lower-right edge falls away (the thickness
  of card), split pins are pressed where a puppet's parts are joined, a
  fiber grain is multiplied over the whole, and the finished piece casts one
  soft drop shadow on the stage behind it.
- [`paint_silhouette`] fills the union of the cuts with one tone, leaving
  the materials a style lights (windows, lamps, a punched eye) in their own
  colors, with an optional rim of light on the side facing the sun or moon
  and an optional glow around the outline.

Edges are made once, where a shape is authored: [`rough`] displaces a
polygon's outline along its normals by smooth seeded noise, so a scissor
cut wavers by a pixel and a torn edge by a few, and a torn cut also carries
a fibrous rim (the white core of colored paper where it tore). Because the
displacement is baked into the authored polygon, a puppet's parts keep
their edges as they move and a frame never re-tears.

Coordinates: cuts are painted in pixels, y down. Characters and props are
authored y up in units of an adult's height and placed through
[`placed`], which scales, flips, and turns them the right way up.

The stock props ([`PROPS`]) are functions of a seed that return cuts
standing on the origin, one unit tall per adult height; the same names are
the `prop` element's `name` in both styles.
"""

from __future__ import annotations

import math
import zlib
from dataclasses import dataclass
from functools import lru_cache
from typing import Callable, Iterable, Sequence

import cv2
import numpy as np

from . import core

PAPER: dict[str, tuple[int, int, int]] = {
    "white": (250, 246, 236),
    "cream": (240, 226, 196),
    "sky": (158, 199, 205),
    "deep-blue": (41, 59, 96),
    "leaf": (133, 168, 94),
    "moss": (74, 104, 72),
    "ochre": (223, 167, 64),
    "terracotta": (197, 97, 66),
    "rose": (231, 163, 151),
    "charcoal": (47, 43, 45),
}
"""The paper palette both story styles name their colors from.

Ten papers a print shop would stock: a warm white and a cream, a soft sky
blue and a deep blue, two greens a leaf and a moss, ochre, terracotta, a
dusty rose, and a warm charcoal. A scene's cast and props name these roles
(`"colors": ["terracotta", "cream"]`), so the same scene reads in either
style; Shadow Play ignores them where everything is one tone. Two tones
are mixed from them where a story needs brown and gray ([`DERIVED`]).
"""


DERIVED: dict[str, tuple[int, int, int]] = {
    name: tuple(round(v) for v in core.mix(PAPER[a], PAPER[b], t))
    for name, a, b, t in (("umber", "terracotta", "charcoal", 0.52), ("stone", "cream", "charcoal", 0.36))
}
"""Tones mixed from two papers: `umber` (wood, brown hair) and `stone` (walls, gray hair)."""

ROLES: dict[str, tuple[int, int, int]] = {**PAPER, **DERIVED}
"""Every color role a cast or a prop may name."""

SKIN: tuple[tuple[int, int, int], ...] = (
    (248, 218, 196),
    (238, 192, 158),
    (216, 160, 120),
    (182, 122, 86),
    (140, 90, 62),
    (98, 64, 46),
)
"""The six skin tones a person's `skin` index names, lightest first."""

BAND_ROWS = 256
"""Rows [`paint_paper`] finishes at a time; a band bounds the color temporaries a layer as wide as the stage needs."""


@dataclass
class Cut:
    """One flat piece: a polygon, its material, and how its edge was made.

    `points` is an `(N, 2)` float array. `edge` is `"cut"` (a scissor edge,
    a faint waver baked in), `"torn"` (a torn edge that shows a fibrous rim
    in the paper look), or `"clean"` (small face features, painted as they
    are). `shadow` says whether the piece casts its small shadow on the
    pieces under it. `shade` darkens the piece toward charcoal (a puppet's
    far limbs). `pins` are split pins pressed through it, `holes` are
    polygons cut out of it.
    """

    points: np.ndarray
    material: str
    edge: str = "cut"
    shadow: bool = True
    shade: float = 0.0
    pins: tuple = ()
    holes: tuple = ()


@dataclass
class Piece:
    """A painted piece: straight-alpha RGBA and where its top-left corner sits."""

    rgba: np.ndarray
    x: int
    y: int


# ----------------------------------------------------------------- geometry


def ellipse(
    cx: float, cy: float, rx: float, ry: float, n: int = 36, a0: float = 0.0, a1: float = 360.0
) -> np.ndarray:
    """Points on an ellipse (or the arc from `a0` to `a1` degrees, counterclockwise with y up)."""
    closed = abs((a1 - a0) % 360) < 1e-6
    t = np.radians(np.linspace(a0, a1, n, endpoint=not closed))
    return np.stack([cx + rx * np.cos(t), cy + ry * np.sin(t)], axis=1).astype(np.float32)


def rect(x0: float, y0: float, x1: float, y1: float) -> np.ndarray:
    """The four corners of an axis-aligned rectangle."""
    return np.array([[x0, y0], [x1, y0], [x1, y1], [x0, y1]], np.float32)


def rounded(x0: float, y0: float, x1: float, y1: float, r: float, n: int = 6) -> np.ndarray:
    """A rectangle with its corners rounded by `r`."""
    r = max(0.0, min(r, abs(x1 - x0) / 2, abs(y1 - y0) / 2))
    lo_x, hi_x = min(x0, x1), max(x0, x1)
    lo_y, hi_y = min(y0, y1), max(y0, y1)
    parts = [
        ellipse(hi_x - r, hi_y - r, r, r, n, 0, 90),
        ellipse(lo_x + r, hi_y - r, r, r, n, 90, 180),
        ellipse(lo_x + r, lo_y + r, r, r, n, 180, 270),
        ellipse(hi_x - r, lo_y + r, r, r, n, 270, 360),
    ]
    return np.concatenate(parts).astype(np.float32)


def capsule(
    p0: Sequence[float], p1: Sequence[float], r0: float, r1: float, n: int = 9
) -> np.ndarray:
    """A tapered limb from `p0` to `p1` with round ends of radius `r0` and `r1`.

    The sides are the outer tangents of the two end circles, so a limb that
    narrows toward the hand or the foot stays smooth along its length.
    """
    x0, y0 = float(p0[0]), float(p0[1])
    x1, y1 = float(p1[0]), float(p1[1])
    d = math.hypot(x1 - x0, y1 - y0)
    if d < 1e-6:
        return ellipse(x0, y0, max(r0, r1), max(r0, r1), 2 * n)
    base = math.degrees(math.atan2(y1 - y0, x1 - x0))
    # The tangent touches each circle at 90 degrees plus the taper's angle.
    taper = math.degrees(math.asin(max(-0.95, min(0.95, (r0 - r1) / d))))
    side = 90 + taper
    end = ellipse(x1, y1, r1, r1, n, base - side, base + side)
    start = ellipse(x0, y0, r0, r0, n, base + side, base + 360 - side)
    return np.concatenate([end, start]).astype(np.float32)


def poly(*points: Sequence[float]) -> np.ndarray:
    """A polygon from its corner points."""
    return np.asarray(points, np.float32)


def smooth_poly(points: Sequence[Sequence[float]], per: int = 6, closed: bool = True) -> np.ndarray:
    """A closed Catmull-Rom curve through `points`, `per` samples a span: a soft hand-cut outline."""
    p = np.asarray(points, np.float64)
    n = len(p)
    out = []
    spans = n if closed else n - 1
    for i in range(spans):
        a = p[(i - 1) % n] if closed or i > 0 else p[i]
        b = p[i]
        c = p[(i + 1) % n]
        d = p[(i + 2) % n] if closed or i + 2 < n else p[(i + 1) % n]
        t = np.linspace(0, 1, per, endpoint=False)[:, None]
        t2, t3 = t * t, t * t * t
        out.append(
            0.5
            * (
                2 * b
                + (-a + c) * t
                + (2 * a - 5 * b + 4 * c - d) * t2
                + (-a + 3 * b - 3 * c + d) * t3
            )
        )
    if not closed:
        out.append(p[-1:])
    return np.concatenate(out).astype(np.float32)


def turned(points: np.ndarray, degrees: float, cx: float = 0.0, cy: float = 0.0) -> np.ndarray:
    """Points turned counterclockwise (y up) by `degrees` about `(cx, cy)`."""
    a = math.radians(degrees)
    c, s = math.cos(a), math.sin(a)
    x = points[:, 0] - cx
    y = points[:, 1] - cy
    return np.stack([cx + x * c - y * s, cy + x * s + y * c], axis=1).astype(np.float32)


def densify(points: np.ndarray, step: float, closed: bool = True) -> np.ndarray:
    """The outline resampled so no two neighbors are more than `step` apart."""
    p = np.asarray(points, np.float32)
    nxt = np.roll(p, -1, axis=0) if closed else p[1:]
    cur = p if closed else p[:-1]
    seg = nxt - cur
    lengths = np.hypot(seg[:, 0], seg[:, 1])
    counts = np.maximum(1, np.ceil(lengths / max(step, 1e-3)).astype(int))
    idx = np.repeat(np.arange(len(cur)), counts)
    within = np.concatenate([np.arange(c) / c for c in counts]).astype(np.float32)
    out = cur[idx] + seg[idx] * within[:, None]
    if not closed:
        out = np.concatenate([out, p[-1:]])
    return out


def rough(
    points: np.ndarray, amp: float, seed: int, wavelength: float = 22.0, closed: bool = True
) -> np.ndarray:
    """The outline displaced along its normals by smooth seeded noise: a cut or torn edge.

    Three octaves of sines along the arc length (wavelengths `wavelength`,
    about half and about a fifth of it) give a waver with no repeat a viewer
    could see, and a fine random term gives the tooth of a tear. `amp` is
    the largest displacement in pixels.
    """
    if amp <= 0:
        return np.asarray(points, np.float32)
    dense = densify(points, max(1.5, wavelength / 7), closed)
    if len(dense) < 3:
        return dense
    rng = np.random.default_rng(seed & 0xFFFFFFFF)
    seg = np.diff(dense, axis=0, append=dense[:1] if closed else dense[-1:])
    s = np.concatenate([[0], np.cumsum(np.hypot(seg[:-1, 0], seg[:-1, 1]))])
    noise = np.zeros(len(dense), np.float32)
    for weight, scale in ((0.55, 1.0), (0.3, 0.47), (0.15, 0.21)):
        lam = wavelength * scale * rng.uniform(0.8, 1.25)
        noise += weight * np.sin(2 * np.pi * s / lam + rng.uniform(0, 2 * np.pi))
    noise += 0.18 * rng.uniform(-1, 1, len(dense))
    prev = np.roll(dense, 1, axis=0)
    nxt = np.roll(dense, -1, axis=0)
    tangent = nxt - prev
    norm = np.hypot(tangent[:, 0], tangent[:, 1])[:, None] + 1e-6
    normal = np.stack([-tangent[:, 1], tangent[:, 0]], axis=1) / norm
    return (dense + normal * (noise * amp)[:, None]).astype(np.float32)


def placed(
    points: np.ndarray, x: float, y: float, scale: float, flip: bool = False, angle: float = 0.0
) -> np.ndarray:
    """Authored points (y up, one unit an adult's height) on the stage: pixels, y down.

    `flip` mirrors left for right (a character facing left), `angle` turns
    counterclockwise in degrees about the origin before placing.
    """
    p = np.asarray(points, np.float32)
    if angle:
        p = turned(p, angle)
    sx = -scale if flip else scale
    return np.stack([x + p[:, 0] * sx, y - p[:, 1] * scale], axis=1).astype(np.float32)


def place_cuts(
    cuts: Iterable[Cut], x: float, y: float, scale: float, flip: bool = False, angle: float = 0.0
) -> list[Cut]:
    """Every cut of a prop or a pose put on the stage with [`placed`]."""
    out = []
    for c in cuts:
        out.append(
            Cut(
                placed(c.points, x, y, scale, flip, angle),
                c.material,
                c.edge,
                c.shadow,
                c.shade,
                tuple(tuple(placed(np.array([pin], np.float32), x, y, scale, flip, angle)[0]) for pin in c.pins),
                tuple(placed(h, x, y, scale, flip, angle) for h in c.holes),
            )
        )
    return out


def bounds(cuts: Iterable[Cut]) -> tuple[float, float, float, float]:
    """The box `(x0, y0, x1, y1)` around every cut."""
    lo = np.array([np.inf, np.inf], np.float32)
    hi = -lo
    for c in cuts:
        lo = np.minimum(lo, c.points.min(axis=0))
        hi = np.maximum(hi, c.points.max(axis=0))
    return float(lo[0]), float(lo[1]), float(hi[0]), float(hi[1])


# ----------------------------------------------------------------- textures


@lru_cache(maxsize=4)
def grain_tile(size: int = 512, seed: int = 11) -> np.ndarray:
    """A tileable paper grain, a float multiplier around 1.0.

    Filtered noise in the frequency domain is periodic, so the tile repeats
    without a seam: a fine tooth, a soft cloud a few pixels across, and
    faint fibers (short strokes at every angle) a little lighter than the
    sheet.
    """
    rng = np.random.default_rng(seed)
    fy = np.fft.fftfreq(size)[:, None]
    fx = np.fft.fftfreq(size)[None, :]
    r2 = fx * fx + fy * fy

    def band(sigma: float) -> np.ndarray:
        spectrum = np.fft.fft2(rng.normal(0, 1, (size, size)))
        field_ = np.real(np.fft.ifft2(spectrum * np.exp(-r2 * (2 * np.pi * sigma) ** 2 / 2)))
        return field_ / (field_.std() + 1e-6)

    tile = 1.0 + 0.022 * band(0.6) + 0.03 * band(2.5) + 0.02 * band(14.0)
    fibers = np.zeros((size + 64, size + 64), np.float32)
    for _ in range(size // 2):
        x, y = rng.uniform(32, size + 32, 2)
        a = rng.uniform(0, np.pi)
        length = rng.uniform(4, 16)
        p0 = (int(x), int(y))
        p1 = (int(x + math.cos(a) * length), int(y + math.sin(a) * length))
        cv2.line(fibers, p0, p1, float(rng.uniform(0.4, 1.0)), 1, cv2.LINE_AA)
    wrapped = fibers[32 : 32 + size, 32 : 32 + size].copy()
    wrapped[:32] += fibers[size + 32 :, 32 : size + 32]
    wrapped[-32:] += fibers[:32, 32 : size + 32]
    wrapped[:, :32] += fibers[32 : size + 32, size + 32 :]
    wrapped[:, -32:] += fibers[32 : size + 32, :32]
    tile += 0.035 * cv2.GaussianBlur(wrapped, (0, 0), 0.6)
    return tile.astype(np.float32)


def grain(h: int, w: int, ox: int = 0, oy: int = 0) -> np.ndarray:
    """The grain multiplier for an `h` by `w` region whose corner sits at `(ox, oy)` on the sheet."""
    tile = grain_tile()
    size = tile.shape[0]
    ys = (np.arange(h) + oy) % size
    xs = (np.arange(w) + ox) % size
    return tile[np.ix_(ys, xs)]


# ----------------------------------------------------------------- painting


def _mask(pts: np.ndarray, holes: Sequence[np.ndarray], h: int, w: int) -> np.ndarray:
    """A float mask, 0..1, of a polygon less its holes, anti-aliased with eighth-pixel corners."""
    m = np.zeros((h, w), np.uint8)
    contours = [np.round(pts * 8).astype(np.int32)]
    contours += [np.round(hole * 8).astype(np.int32) for hole in holes]
    cv2.fillPoly(m, contours, 255, cv2.LINE_AA, shift=3)
    return m.astype(np.float32) * (1.0 / 255.0)


WHITE_LIGHT = np.array((255.0, 255.0, 255.0), np.float32)


def _toward(rgb: np.ndarray, color: np.ndarray, weight: np.ndarray) -> None:
    """Move colors toward `color` by a weight per pixel (0 keeps, 1 replaces), in place.

    `rgb` is usually a window of a larger picture; the step is worked out
    in a compact temporary and added once, which is three times faster
    than three passes over the strided window.
    """
    step = color - rgb
    step *= weight[..., None]
    rgb += step


def _offset(shape: tuple[int, ...], dx: int, dy: int) -> tuple[tuple[slice, slice], tuple[slice, slice]]:
    """The slices `(dst, src)` with `a[dst]` the pixels `b[src]` land on when `b` moves by whole pixels `(dx, dy)`."""
    h, w = shape[:2]
    dst = (slice(max(0, dy), min(h, h + dy)), slice(max(0, dx), min(w, w + dx)))
    src = (slice(max(0, -dy), min(h, h - dy)), slice(max(0, -dx), min(w, w - dx)))
    return dst, src


def soft(m: np.ndarray, sigma: float) -> np.ndarray:
    """A Gaussian blur of a mask; a wide one is taken at half size, a quarter of the work, where the halving does not show."""
    h, w = m.shape[:2]
    if sigma < 4.0 or h < 32 or w < 32:
        return cv2.GaussianBlur(m, (0, 0), sigma)
    small = cv2.resize(m, ((w + 1) // 2, (h + 1) // 2), interpolation=cv2.INTER_AREA)
    return cv2.resize(cv2.GaussianBlur(small, (0, 0), sigma / 2), (w, h), interpolation=cv2.INTER_LINEAR)


def _shifted(m: np.ndarray, dx: int, dy: int) -> np.ndarray:
    """`m` moved by whole pixels, zeros where it moved away from."""
    out = np.zeros_like(m)
    dst, src = _offset(m.shape, dx, dy)
    out[dst] = m[src]
    return out


def _pin(rgb: np.ndarray, a: np.ndarray, x: float, y: float, r: float) -> None:
    """A brass split pin pressed through the paper at `(x, y)`, radius `r` pixels."""
    if r < 1.2:
        return
    brass = core.mix(PAPER["ochre"], PAPER["charcoal"], 0.42)
    rim = core.mix(PAPER["ochre"], PAPER["charcoal"], 0.7)
    shine = core.mix(PAPER["ochre"], PAPER["white"], 0.55)
    c = (int(round(x * 8)), int(round(y * 8)))
    cv2.circle(rgb, (c[0] + 5, c[1] + 7), int(r * 8), (40.0, 34.0, 30.0), -1, cv2.LINE_AA, 3)
    cv2.circle(rgb, c, int(r * 8), tuple(float(v) for v in rim), -1, cv2.LINE_AA, 3)
    cv2.circle(rgb, c, int(r * 6.4), tuple(float(v) for v in brass), -1, cv2.LINE_AA, 3)
    hl = (int(c[0] - r * 2.6), int(c[1] - r * 2.6))
    cv2.circle(rgb, hl, max(1, int(r * 2.2)), tuple(float(v) for v in shine), -1, cv2.LINE_AA, 3)
    cv2.circle(a, c, int(r * 8), 1.0, -1, cv2.LINE_AA, 3)


@dataclass
class PaperLight:
    """How the paper look lights its pieces; the defaults suit a puppet on a lit stage.

    `cast` is the drop shadow the whole piece throws on the stage: offset
    `(dx, dy)` in pixels, blur, and opacity. `step` is the small shadow each
    piece throws on the pieces already under it. `bevel` is how much the
    upper-left edge brightens and the lower-right darkens. `pin` is the
    radius of a split pin, `fiber` the width of a torn edge's rim, both in
    pixels.
    """

    cast: tuple = (7, 11, 7.0, 0.30)
    step: tuple = (2, 3, 2.2, 0.26)
    bevel: float = 0.16
    pin: float = 4.0
    fiber: float = 2.2
    grain: bool = True
    shadow_color: tuple = (30, 24, 28)


def paint_paper(
    cuts: Sequence[Cut],
    colors: Callable[[str], Sequence[float]],
    light: PaperLight | None = None,
    grain_at: tuple[int, int] = (0, 0),
    clip: tuple[int, int, int, int] | None = None,
) -> Piece | None:
    """Lay the cuts down in order as paper and return the piece, or None if nothing is in `clip`.

    `colors` resolves a material to its paper. `grain_at` offsets the grain
    so a piece keeps its own texture wherever it stands (a puppet passes its
    own fixed offset, a layer its position on the stage). `clip` is the
    region `(x0, y0, x1, y1)` worth painting; a cut wholly outside it is
    skipped.
    """
    light = light or PaperLight()
    cuts = [c for c in cuts if len(c.points) >= 3]
    if not cuts:
        return None
    dx, dy, blur, opacity = light.cast
    margin = int(math.ceil(blur * 3 + max(abs(dx), abs(dy)) + light.fiber + 4))
    x0, y0, x1, y1 = bounds(cuts)
    bx0, by0 = int(math.floor(x0)) - margin, int(math.floor(y0)) - margin
    bx1, by1 = int(math.ceil(x1)) + margin, int(math.ceil(y1)) + margin
    if clip is not None:
        bx0, by0 = max(bx0, clip[0]), max(by0, clip[1])
        bx1, by1 = min(bx1, clip[2]), min(by1, clip[3])
        if bx1 <= bx0 or by1 <= by0:
            return None
    h, w = by1 - by0, bx1 - bx0
    rgb = np.zeros((h, w, 3), np.float32)
    a = np.zeros((h, w), np.float32)
    sdx, sdy, sblur, sk = light.step
    pad = int(math.ceil(sblur * 3 + max(sdx, sdy) + light.fiber + 3))
    for cut in cuts:
        pts = cut.points - np.array([bx0, by0], np.float32)
        holes = [hole - np.array([bx0, by0], np.float32) for hole in cut.holes]
        lo = np.floor(pts.min(axis=0)).astype(int) - pad
        hi = np.ceil(pts.max(axis=0)).astype(int) + pad
        sx0, sy0 = max(0, lo[0]), max(0, lo[1])
        sx1, sy1 = min(w, hi[0]), min(h, hi[1])
        if sx1 <= sx0 or sy1 <= sy0:
            continue
        off = np.array([sx0, sy0], np.float32)
        m = _mask(pts - off, [hole - off for hole in holes], sy1 - sy0, sx1 - sx0)
        sub_rgb = rgb[sy0:sy1, sx0:sx1]
        sub_a = a[sy0:sy1, sx0:sx1]
        color = np.array(colors(cut.material), np.float32)
        if cut.shade:
            color = color + (np.array(PAPER["charcoal"], np.float32) - color) * cut.shade
        if cut.shadow and cut.edge != "clean" and sk > 0:
            s = cv2.GaussianBlur(m, (0, 0), sblur)
            s *= -sk
            s += 1.0
            dst, src = _offset(m.shape, int(sdx), int(sdy))
            sub_rgb[dst] *= s[src][..., None]
        if cut.edge == "torn" and light.fiber > 0:
            # The white core of torn paper: a hairline all round, widening where the tear wandered outward.
            seed = zlib.crc32(f"{cut.material}{len(pts)}".encode())
            torn = _mask(rough(pts - off, light.fiber, seed, 15.0), [], sy1 - sy0, sx1 - sx0)
            fm = np.maximum(torn, cv2.dilate(m, np.ones((3, 3), np.uint8))) * (1 - m)
            core = color + (np.array(PAPER["white"], np.float32) - color) * 0.62
            _toward(sub_rgb, core, fm)
            sub_a += fm * (1 - sub_a)
        _toward(sub_rgb, color, m)
        sub_a += m * (1 - sub_a)
        if light.bevel and cut.edge != "clean":
            lit, dark = m.copy(), m.copy()
            lit[1:, 1:] -= m[:-1, :-1]
            dark[:-1, :-1] -= m[1:, 1:]
            np.maximum(lit, 0.0, out=lit)
            np.maximum(dark, 0.0, out=dark)
            lit *= light.bevel
            _toward(sub_rgb, WHITE_LIGHT, lit)
            dark *= -light.bevel * 0.8
            dark += 1.0
            sub_rgb *= dark[..., None]
        for px, py in cut.pins:
            _pin(rgb, a, px - bx0, py - by0, light.pin)
    cast = soft(_shifted(a, int(dx), int(dy)), blur) * opacity if opacity > 0 else None
    shadow = np.array(light.shadow_color, np.float32)
    rgba = np.empty((h, w, 4), np.uint8)
    # Grain, the cast shadow, and the conversion go a band of rows at a time, so a layer the width of the stage needs no full-size color temporaries.
    for r0 in range(0, h, BAND_ROWS):
        r1 = min(h, r0 + BAND_ROWS)
        band, band_a = rgb[r0:r1], a[r0:r1]
        if light.grain:
            band *= grain(r1 - r0, w, bx0 + grain_at[0], by0 + r0 + grain_at[1])[..., None]
        if cast is not None:
            s = cast[r0:r1]
            out_a = band_a + s * (1 - band_a)
            band = (band * band_a[..., None] + shadow * (s * (1 - band_a))[..., None]) / np.maximum(out_a, 1e-4)[..., None]
            band_a = out_a
        rgba[r0:r1, :, :3] = np.clip(band, 0, 255)
        rgba[r0:r1, :, 3] = np.clip(band_a * 255, 0, 255)
    return Piece(rgba, bx0, by0)


def paint_silhouette(
    cuts: Sequence[Cut],
    tone: Sequence[float],
    lit: dict[str, Sequence[float]] | None = None,
    rim: tuple[Sequence[float], float, float] | None = None,
    glow: tuple[Sequence[float], float, float] | None = None,
    clip: tuple[int, int, int, int] | None = None,
) -> Piece | None:
    """Fill the union of the cuts with one tone and return the piece.

    `lit` maps the materials a style lights to their colors (a window at
    dusk, a punched eye showing the sky; a material lit with None is cut
    out). A lit cut shows its color wherever it lies, over the card or
    standing clear of it, as a lamp's glass between its post and its cap
    or a fire's flame above its logs does. `rim` is `(color, angle, width)`: a line of light along the edge
    facing `angle` degrees (0 is the right, 90 is up). `glow` is `(color,
    radius, strength)`: a soft halo around the outline. Silhouettes have no
    texture, as cut card held against a lamp has none.
    """
    cuts = [c for c in cuts if len(c.points) >= 3]
    if not cuts:
        return None
    lit = lit or {}
    margin = 4 + (int(glow[1] * 3) if glow else 0)
    x0, y0, x1, y1 = bounds(cuts)
    bx0, by0 = int(math.floor(x0)) - margin, int(math.floor(y0)) - margin
    bx1, by1 = int(math.ceil(x1)) + margin, int(math.ceil(y1)) + margin
    if clip is not None:
        bx0, by0 = max(bx0, clip[0]), max(by0, clip[1])
        bx1, by1 = min(bx1, clip[2]), min(by1, clip[3])
        if bx1 <= bx0 or by1 <= by0:
            return None
    h, w = by1 - by0, bx1 - bx0
    off = np.array([bx0, by0], np.float32)
    solid = np.zeros((h, w), np.uint8)
    # One mask per lit material, not per cut: a city has hundreds of windows.
    lit_masks: dict[str, np.ndarray] = {}
    for cut in cuts:
        contours = [np.round((cut.points - off) * 8).astype(np.int32)]
        contours += [np.round((hole - off) * 8).astype(np.int32) for hole in cut.holes]
        if cut.material in lit:
            if cut.material not in lit_masks:
                lit_masks[cut.material] = np.zeros((h, w), np.uint8)
            cv2.fillPoly(lit_masks[cut.material], contours, 255, cv2.LINE_AA, shift=3)
        else:
            cv2.fillPoly(solid, contours, 255, cv2.LINE_AA, shift=3)
    a = solid.astype(np.float32) * (1.0 / 255.0)
    rgb = np.empty((h, w, 3), np.float32)
    rgb[:] = np.array(tone, np.float32)
    for material, m in lit_masks.items():
        color = lit[material]
        mf = m.astype(np.float32) * (1.0 / 255.0)
        if color is None:
            a = a * (1 - mf)
        else:
            rgb += (np.array(color, np.float32) - rgb) * mf[..., None]
            a = np.maximum(a, mf)
    if rim is not None:
        color, angle, width = rim
        ddx = int(round(math.cos(math.radians(angle)) * width))
        ddy = int(round(-math.sin(math.radians(angle)) * width))
        edge = np.clip(a - _shifted(a, -ddx, -ddy), 0, 1)
        edge = cv2.GaussianBlur(edge, (0, 0), 0.8)
        rgb += (np.array(color, np.float32) - rgb) * (edge * 0.85)[..., None]
    if glow is not None:
        color, radius, strength = glow
        halo = soft(a, radius) * strength * (1 - a)
        out_a = a + halo
        rgb = (rgb * a[..., None] + np.array(color, np.float32) * halo[..., None]) / np.maximum(
            out_a, 1e-4
        )[..., None]
        a = np.clip(out_a, 0, 1)
    rgba = np.empty((h, w, 4), np.uint8)
    rgba[..., :3] = np.clip(rgb, 0, 255)
    rgba[..., 3] = np.clip(a * 255, 0, 255)
    return Piece(rgba, bx0, by0)

