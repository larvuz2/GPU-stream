# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The engraved world of the map style: a projection, a sheet, and an engraving drawn tile by tile at every level.

A map story lives on one sheet of paper the camera flies over, from a whole
ocean down to one harbor. A single raster cannot serve that range: one large
enough for the harbor is gigabytes for the ocean, and one fine engraving
shrunk to the ocean is a gray smear. So the sheet is a function, not a
picture. Its ink at any spot and any level of detail is drawn from Natural
Earth's vectors when a frame first needs it, as a tile of 512 pixels, and
kept in a bounded cache, so every zoom is crisp and a worker's memory stays
well under its budget.

**The projection.** A region is drawn in the oblique stereographic
projection centered on it: conformal, so a coast keeps its shape at any
zoom, and as good at the poles as at the equator, since its center is
wherever the story is. A region wider than about 150 degrees of longitude or
100 of latitude is drawn equirectangular instead, with the parallel through
its center true to scale. Points more than 140 degrees from the center are
held on a circle that far out, so a continent reaching around the far side
of the globe still fills the near side correctly (`Projection.ring`).

**The sheet.** World pixels are chosen so that the region exactly fits the
frame at camera zoom 1 (`plan_sheet`): zoom 4 is four times closer. The
sheet's extent is the region and every camera key's frame, padded by a
quarter of a frame and a tenth of the whole, so no shot reaches past what is
drawn; vectors are kept for half as much again around it.

**Levels.** A level `l` has `2**l` world pixels to its pixel, so level 0 is
world pixels, level 3 an eighth of them, and level -2 four times finer. A
frame at zoom `z` shows level `ceil(-log2 z)`, magnified between one and two
times, and in the last third of that octave fades in the next finer level
(`Engraver.coverage`). Every texture is laid on a grid in level pixels whose
lines at one level are every other line of the finer one: hatching, the water
lines along the coast (at distances that double every second line), the wave
marks (a staggered lattice), and the graticule's dots. A zoom therefore keeps
every line where it was and fades the new ones in between, and the engraving
keeps one weight on screen from the widest shot to the closest.

**What is engraved.** Land hatched at a fine regular pitch; water lined
parallel to the coast (from a distance transform of the land) and marked with
small waves past the last line; a crisp coast; lakes lined like the sea;
rivers in fine lines by importance; dashed country borders and, when asked,
finer dotted state borders, both kept off the coast; and a dotted graticule.
Natural Earth's 1:10m vectors are used where a level pixel is finer than 2 km
and 1:50m above it, and small lakes, islands, and rivers drop out as the
level coarsens. Labels and the compass rose are not engraved into tiles: they
sit on the sheet as sprites (`Labels`, `compass_rose`), so their type stays
one size across a level's fade.

**Determinism.** A tile's ink depends only on its level and position, never
on which frame asked for it first, so any worker draws the same frame.
"""

from __future__ import annotations

import math
from collections import OrderedDict
from dataclasses import dataclass, field
from typing import Any, Iterable, Sequence

import cv2
import numpy as np
from PIL import Image, ImageDraw

from . import core
from . import naturalearth as ne

EARTH_KM = 6371.0
TILE = 512
"""Tile side in level pixels."""
HALO = 96
"""Pixels drawn around a tile so distances near its edge see the coast beyond it."""
CACHE_BYTES = 160 * 1024 * 1024
"""The most tile memory a worker keeps."""
SUB = 16
"""Sub-pixel steps of OpenCV's drawing (`shift=4`)."""

HATCH_PERIOD = 9
"""Land hatching: one line every this many pixels along an axis (6.4 px apart across the lines)."""
WATER_STEP = 3.4
"""Water line `k` lies `WATER_STEP * 2**(k/2)` pixels from the coast."""
WATER_LINES = 7
NEAR_LINES = 3
"""Lines this close to the coast ring every island; those farther out follow only land at least `BIG_LAND` across."""
BIG_LAND = 48.0
WAVE_ROW = 22
"""Open water: soft wave strokes on rows this many pixels apart."""
WAVE_CELL = 64
GRAT_DOT = 5.0


# ---------------------------------------------------------------------------
# Projection and sheet
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Projection:
    """A map projection around a center, on the unit sphere, y pointing north.

    `kind` is `stereographic` (oblique, conformal, centered on
    `(lon0, lat0)`) or `equirectangular` (longitude scaled by the cosine of
    `lat0`). `reach` is how far from the center, in degrees, stereographic
    points stay where they are; farther ones are held on that circle.
    """

    kind: str
    lon0: float
    lat0: float
    reach: float = 140.0

    def forward(self, lon: Any, lat: Any) -> tuple[np.ndarray, np.ndarray]:
        """Projected `(x, y)` of points in degrees; longitudes are taken the short way round the center."""
        lon = np.asarray(lon, dtype=np.float64)
        lat = np.asarray(lat, dtype=np.float64)
        if self.kind == "equirectangular":
            d_lon = (lon - self.lon0 + 180.0) % 360.0 - 180.0
            return np.radians(d_lon) * math.cos(math.radians(self.lat0)), np.radians(lat)
        x, y, _ = self._stereo(lon, lat)
        return x, y

    def _stereo(self, lon: np.ndarray, lat: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
        """Stereographic `(x, y)` with far points held on the reach circle, and which points were."""
        lam = np.radians(lon - self.lon0)
        phi = np.radians(lat)
        p0 = math.radians(self.lat0)
        sin_p, cos_p, cos_l = np.sin(phi), np.cos(phi), np.cos(lam)
        cos_c = math.sin(p0) * sin_p + math.cos(p0) * cos_p * cos_l
        ux = cos_p * np.sin(lam)
        uy = math.cos(p0) * sin_p - math.sin(p0) * cos_p * cos_l
        far = cos_c < math.cos(math.radians(self.reach))
        k = 2.0 / np.maximum(1.0 + cos_c, 1e-9)
        x, y = k * ux, k * uy
        if np.any(far):
            r_max = 2.0 * math.tan(math.radians(self.reach) / 2.0)
            norm = np.maximum(np.hypot(ux, uy), 1e-12)
            x = np.where(far, r_max * ux / norm, x)
            y = np.where(far, r_max * uy / norm, y)
        return x, y, far

    def inverse(self, x: Any, y: Any) -> tuple[np.ndarray, np.ndarray]:
        """Degrees `(lon, lat)` of projected points (inside the reach circle)."""
        x = np.asarray(x, dtype=np.float64)
        y = np.asarray(y, dtype=np.float64)
        if self.kind == "equirectangular":
            lon = np.degrees(x / math.cos(math.radians(self.lat0))) + self.lon0
            return (lon + 180.0) % 360.0 - 180.0, np.degrees(y)
        rho = np.hypot(x, y)
        c = 2.0 * np.arctan(rho / 2.0)
        p0 = math.radians(self.lat0)
        safe = np.where(rho == 0, 1.0, rho)
        lat = np.arcsin(np.clip(np.cos(c) * math.sin(p0) + y * np.sin(c) * math.cos(p0) / safe, -1, 1))
        lon = self.lon0 + np.degrees(np.arctan2(x * np.sin(c), safe * math.cos(p0) * np.cos(c) - y * math.sin(p0) * np.sin(c)))
        lat = np.where(rho == 0, p0, lat)
        return (lon + 180.0) % 360.0 - 180.0, np.degrees(lat)

    def ring(self, lonlat: np.ndarray, closed: bool = True) -> np.ndarray:
        """A ring or line projected as one continuous path, `(n, 2)`.

        Equirectangular rings are shifted whole by 360 degrees so none tears
        at the seam behind the center. Stereographic runs held on the reach
        circle get points along the circle every 6 degrees of it, so a
        continent round the far side closes along the circle rather than
        across the map.
        """
        lon, lat = lonlat[:, 0], lonlat[:, 1]
        if self.kind == "equirectangular":
            shift = ((float(np.mean(lon)) - self.lon0 + 180.0) % 360.0 - 180.0) - (float(np.mean(lon)) - self.lon0)
            x = np.radians(lon + shift - self.lon0) * math.cos(math.radians(self.lat0))
            return np.column_stack([x, np.radians(lat)])
        x, y, far = self._stereo(lon, lat)
        pts = np.column_stack([x, y])
        if not np.any(far):
            return pts
        nxt = np.roll(np.arange(len(pts)), -1)
        both = far & far[nxt]
        if not closed:
            both[-1] = False
        ang = np.arctan2(y, x)
        turn = (ang[nxt] - ang + np.pi) % (2 * np.pi) - np.pi
        steps = np.where(both, np.ceil(np.abs(turn) / math.radians(6.0)), 1).astype(np.int64)
        if steps.max() <= 1:
            return pts
        r_max = 2.0 * math.tan(math.radians(self.reach) / 2.0)
        out = []
        for i in range(len(pts)):
            out.append(pts[i : i + 1])
            if steps[i] > 1:
                t = np.arange(1, steps[i])[:, None] / steps[i]
                a = ang[i] + turn[i] * t
                out.append(np.hstack([r_max * np.cos(a), r_max * np.sin(a)]))
        return np.concatenate(out)


@dataclass(frozen=True)
class Sheet:
    """Where world pixels are: projected `(x, y)` maps to `((x - x0) * scale, (y0 - y) * scale)`.

    `width` and `height` are the drawn extent in world pixels, `km_per_px`
    the ground a world pixel covers at the center, and `fit` the screen size
    the region was fitted to at zoom 1.
    """

    proj: Projection
    scale: float
    x0: float
    y0: float
    width: int
    height: int
    km_per_px: float
    fit: tuple[int, int]

    def to_px(self, lon: Any, lat: Any) -> tuple[np.ndarray, np.ndarray]:
        """World pixels of points in degrees."""
        x, y = self.proj.forward(lon, lat)
        return (x - self.x0) * self.scale, (self.y0 - y) * self.scale

    def to_lonlat(self, px: Any, py: Any) -> tuple[np.ndarray, np.ndarray]:
        """Degrees of world pixels."""
        return self.proj.inverse(np.asarray(px) / self.scale + self.x0, self.y0 - np.asarray(py) / self.scale)

    def ring_px(self, lonlat: np.ndarray, closed: bool = True) -> np.ndarray:
        """A ring in world pixels, `(n, 2)` float32."""
        xy = self.proj.ring(lonlat, closed)
        out = np.empty_like(xy)
        out[:, 0] = (xy[:, 0] - self.x0) * self.scale
        out[:, 1] = (self.y0 - xy[:, 1]) * self.scale
        return out.astype(np.float32)

    def north(self, lon: float, lat: float) -> float:
        """The screen angle of true north at a point, in degrees counterclockwise from up."""
        x0, y0 = self.to_px(lon, lat)
        x1, y1 = self.to_px(lon, min(89.9, lat + 0.05))
        return math.degrees(math.atan2(-(float(x1) - float(x0)), -(float(y1) - float(y0))))


def choose_projection(box: Sequence[float]) -> Projection:
    """The projection for a region `[lon0, lat0, lon1, lat1]`: stereographic on its center unless it spans most of the globe."""
    lon0, lat0, lon1, lat1 = box
    if lon1 < lon0:
        lon1 += 360.0
    c_lon = ((lon0 + lon1) / 2 + 180.0) % 360.0 - 180.0
    c_lat = (lat0 + lat1) / 2
    if (lon1 - lon0) > 150 or (lat1 - lat0) > 100:
        return Projection("equirectangular", c_lon, max(-60.0, min(60.0, c_lat)))
    return Projection("stereographic", c_lon, c_lat)


def box_extent(proj: Projection, box: Sequence[float]) -> tuple[float, float, float, float]:
    """The projected `(xmin, ymin, xmax, ymax)` of a lon/lat box, from a grid over it."""
    lon0, lat0, lon1, lat1 = box
    if lon1 < lon0:
        lon1 += 360.0
    lon, lat = np.meshgrid(np.linspace(lon0, lon1, 33), np.linspace(lat0, lat1, 33))
    x, y = proj.forward(lon.ravel(), lat.ravel())
    return float(x.min()), float(y.min()), float(x.max()), float(y.max())


def plan_sheet(
    proj: Projection,
    box: Sequence[float],
    size: tuple[int, int],
    keys: Iterable[tuple[float, float, float]] = (),
    fill: float = 0.92,
) -> Sheet:
    """The sheet for a region on a screen of `size` (w, h), padded to hold every camera key `(lon, lat, zoom)`.

    The region fits `fill` of the screen at zoom 1. The extent is the union
    of the region and each key's frame, padded by a quarter of a zoom-1 frame
    and a tenth of the union on every side.
    """
    w, h = size
    x_lo, y_lo, x_hi, y_hi = box_extent(proj, box)
    scale = min(fill * w / max(x_hi - x_lo, 1e-9), fill * h / max(y_hi - y_lo, 1e-9))
    cx, cy = (x_lo + x_hi) / 2, (y_lo + y_hi) / 2
    rects = [(cx - w / 2 / scale, cy - h / 2 / scale, cx + w / 2 / scale, cy + h / 2 / scale), (x_lo, y_lo, x_hi, y_hi)]
    for lon, lat, zoom in keys:
        kx, ky = proj.forward(lon, lat)
        half_w, half_h = w / 2 / scale / max(zoom, 1e-3), h / 2 / scale / max(zoom, 1e-3)
        rects.append((float(kx) - half_w, float(ky) - half_h, float(kx) + half_w, float(ky) + half_h))
    r = np.array(rects)
    lo, hi = r[:, :2].min(axis=0), r[:, 2:].max(axis=0)
    pad = np.array([w, h]) / scale / 4 + (hi - lo) / 10
    lo, hi = lo - pad, hi + pad
    return Sheet(
        proj=proj,
        scale=float(scale),
        x0=float(lo[0]),
        y0=float(hi[1]),
        width=int(math.ceil((hi[0] - lo[0]) * scale)),
        height=int(math.ceil((hi[1] - lo[1]) * scale)),
        km_per_px=EARTH_KM / scale,
        fit=(w, h),
    )


# ---------------------------------------------------------------------------
# Rings in world pixels
# ---------------------------------------------------------------------------


@dataclass
class Rings:
    """One layer's rings within a sheet, in world pixels: `xy[starts[i]:starts[i+1]]` is ring `i`.

    `size` is each ring's box diagonal, `rank` its feature's importance
    (smaller first), `key` its feature's index in the layer. `inverted`
    marks a ring holding the point opposite the projection's center: drawn,
    it encircles the center, so what it encloses on the sheet is everything
    outside its curve (`fill`).
    """

    xy: np.ndarray
    starts: np.ndarray
    box: np.ndarray
    size: np.ndarray
    hole: np.ndarray
    rank: np.ndarray
    key: np.ndarray
    closed: bool
    inverted: np.ndarray

    @classmethod
    def empty(cls, closed: bool) -> Rings:
        """No rings."""
        z = np.zeros(0)
        return cls(np.zeros((0, 2), np.float32), np.zeros(1, np.int64), np.zeros((0, 4)), z, z.astype(bool), z, z.astype(np.int64), closed, z.astype(bool))

    def fill(self, img: np.ndarray, idx: np.ndarray, path: Any, value: int) -> None:
        """Fill rings `idx` into `img`, `path(points)` turning world pixels into OpenCV's sub-pixel path.

        The plain rings go in one even-odd fill, so holes stay open. An
        inverted ring is filled on its own together with a rectangle far
        around the image, which turns the fill inside out.
        """
        plain = [path(self.ring(int(r))) for r in idx if not self.inverted[r]]
        if plain:
            cv2.fillPoly(img, plain, value, cv2.LINE_8, 4)
        h, w = img.shape[:2]
        frame = np.array([[-4 * w, -4 * h], [5 * w, -4 * h], [5 * w, 5 * h], [-4 * w, 5 * h]], np.int32) * SUB
        for r in idx:
            if self.inverted[r]:
                cut = np.zeros_like(img)
                cv2.fillPoly(cut, [frame, path(self.ring(int(r)))], 255, cv2.LINE_8, 4)
                img[cut > 0] = value

    def meeting(self, rect: Sequence[float], min_size: float = 0.0) -> np.ndarray:
        """Indices of rings whose box meets `(x0, y0, x1, y1)` and whose diagonal is at least `min_size`."""
        x0, y0, x1, y1 = rect
        b = self.box
        ok = (b[:, 2] >= x0) & (b[:, 0] <= x1) & (b[:, 3] >= y0) & (b[:, 1] <= y1) & (self.size >= min_size)
        return np.nonzero(ok)[0]

    def ring(self, i: int) -> np.ndarray:
        """Ring `i` in world pixels."""
        return self.xy[self.starts[i] : self.starts[i + 1]]


def project_rings(sheet: Sheet, layer: ne.Layer, which: np.ndarray | None = None, margin: float = 0.5) -> Rings:
    """The rings of a layer (all, or `which`) that reach the sheet, in world pixels.

    Rings are first kept by their distance from the projection's center in
    degrees (so the far side of the globe is never projected), then by their
    projected box against the sheet grown by `margin` of its size.
    """
    closed = not layer.name.startswith("rivers")
    idx = np.arange(len(layer.feature)) if which is None else np.asarray(which, dtype=np.int64)
    if len(idx) == 0:
        return Rings.empty(closed)
    proj = sheet.proj
    corners_x = np.array([0, sheet.width, 0, sheet.width, sheet.width / 2, 0, sheet.width, sheet.width / 2])
    corners_y = np.array([0, 0, sheet.height, sheet.height, 0, sheet.height / 2, sheet.height / 2, sheet.height])
    lon_c, lat_c = sheet.to_lonlat(corners_x, corners_y)
    if proj.kind == "stereographic":
        reach = float(np.max(_angle(proj.lon0, proj.lat0, lon_c, lat_c))) * (1 + margin) + 5.0
        b = layer.bbox[idx]
        mid_lon, mid_lat = (b[:, 0] + b[:, 2]) / 2, (b[:, 1] + b[:, 3]) / 2
        half = np.hypot(b[:, 2] - b[:, 0], b[:, 3] - b[:, 1]) / 2
        idx = idx[_angle(proj.lon0, proj.lat0, mid_lon, mid_lat) - half <= reach]
    w, h = sheet.width, sheet.height
    grow = (-margin * w, -margin * h, (1 + margin) * w, (1 + margin) * h)
    center = np.array([float(v) for v in sheet.to_px(proj.lon0, proj.lat0)])
    parts, boxes, keep, inverted = [], [], [], []
    for r in idx:
        pts = sheet.ring_px(layer.ring(int(r)), closed)
        lo, hi = pts.min(axis=0), pts.max(axis=0)
        if hi[0] < grow[0] or lo[0] > grow[2] or hi[1] < grow[1] or lo[1] > grow[3]:
            continue
        parts.append(pts)
        boxes.append((lo[0], lo[1], hi[0], hi[1]))
        keep.append(r)
        turned = closed and proj.kind == "stereographic" and abs(_winding(pts, center)) > 0.5
        inverted.append(bool(turned and not _inside(layer.ring(int(r)), proj.lon0, proj.lat0)))
    if not parts:
        return Rings.empty(closed)
    keep_a = np.asarray(keep, dtype=np.int64)
    box = np.asarray(boxes, dtype=np.float64)
    return Rings(
        xy=np.concatenate(parts).astype(np.float32),
        starts=np.concatenate([[0], np.cumsum([len(p) for p in parts])]).astype(np.int64),
        box=box,
        size=np.hypot(box[:, 2] - box[:, 0], box[:, 3] - box[:, 1]),
        hole=layer.hole[keep_a],
        rank=layer.rank[layer.feature[keep_a]].astype(np.float64),
        key=layer.feature[keep_a],
        closed=closed,
        inverted=np.asarray(inverted, dtype=bool),
    )


def _winding(pts: np.ndarray, center: np.ndarray) -> float:
    """How many times a closed path turns around a point."""
    a = np.arctan2(pts[:, 1] - center[1], pts[:, 0] - center[0]).astype(np.float64)
    d = np.diff(np.concatenate([a, a[:1]]))
    d = (d + np.pi) % (2 * np.pi) - np.pi
    return float(d.sum() / (2 * np.pi))


def _inside(ring: np.ndarray, lon: float, lat: float) -> bool:
    """Whether a point lies inside a ring drawn flat in longitude and latitude (even-odd)."""
    x, y = ring[:, 0], ring[:, 1]
    x2, y2 = np.roll(x, -1), np.roll(y, -1)
    cross = (y > lat) != (y2 > lat)
    with np.errstate(divide="ignore", invalid="ignore"):
        at = x + (lat - y) * (x2 - x) / (y2 - y)
    return bool(np.count_nonzero(cross & (lon < at)) % 2)


def _angle(lon0: float, lat0: float, lon: np.ndarray, lat: np.ndarray) -> np.ndarray:
    """Great-circle angle in degrees from one point to many."""
    p0, p = math.radians(lat0), np.radians(lat)
    cos_c = math.sin(p0) * np.sin(p) + math.cos(p0) * np.cos(p) * np.cos(np.radians(lon - lon0))
    return np.degrees(np.arccos(np.clip(cos_c, -1, 1)))


def great_circle_km(points: Sequence[tuple[float, float]]) -> float:
    """The length of a path through `(lon, lat)` points along great circles, in kilometers."""
    total = 0.0
    for (lo0, la0), (lo1, la1) in zip(points, points[1:]):
        total += math.radians(float(_angle(lo0, la0, np.array([lo1]), np.array([la1]))[0])) * EARTH_KM
    return total


def graticule_step(box: Sequence[float]) -> float:
    """Degrees between graticule lines for a region: about five lines across it."""
    lon0, lat0, lon1, lat1 = box
    if lon1 < lon0:
        lon1 += 360.0
    span = max((lon1 - lon0) * math.cos(math.radians((lat0 + lat1) / 2)), lat1 - lat0)
    for step in (0.5, 1, 2, 5, 10, 15, 20, 30):
        if span / step <= 6:
            return float(step)
    return 30.0


def graticule(sheet: Sheet, step: float) -> list[np.ndarray]:
    """The graticule's lines in world pixels: parallels and meridians every `step` degrees over the sheet."""
    corners_x = np.linspace(0, sheet.width, 9)
    corners_y = np.linspace(0, sheet.height, 9)
    gx, gy = np.meshgrid(corners_x, corners_y)
    lon, lat = sheet.to_lonlat(gx.ravel(), gy.ravel())
    lat_lo = max(-89.0, math.floor(float(lat.min()) / step) * step - step)
    lat_hi = min(89.0, math.ceil(float(lat.max()) / step) * step + step)
    d_lon = (lon - sheet.proj.lon0 + 180) % 360 - 180
    lon_lo = sheet.proj.lon0 + math.floor(float(d_lon.min()) / step) * step - step
    lon_hi = sheet.proj.lon0 + math.ceil(float(d_lon.max()) / step) * step + step
    lon_lo = math.floor(lon_lo / step) * step
    lines = []
    lats = np.arange(math.ceil(lat_lo / step) * step, lat_hi + 1e-9, step)
    for la in lats:
        lons = np.arange(lon_lo, lon_hi + 1e-9, 0.25)
        lines.append(sheet.ring_px(np.column_stack([lons, np.full(len(lons), la)]), closed=False))
    for lo in np.arange(lon_lo, lon_hi + 1e-9, step):
        top = 89.0 if abs(((lo + 180) % 360) - 180) % 90 == 0 else 80.0
        lats_m = np.arange(max(lat_lo, -top), min(lat_hi, top) + 1e-9, 0.25)
        if len(lats_m) > 1:
            lines.append(sheet.ring_px(np.column_stack([np.full(len(lats_m), lo), lats_m]), closed=False))
    return lines


# ---------------------------------------------------------------------------
# The engraver
# ---------------------------------------------------------------------------


def _hash01(a: np.ndarray, b: np.ndarray, salt: int = 0) -> np.ndarray:
    """A deterministic value in [0, 1) for integer pairs."""
    h = (a.astype(np.int64) * 73856093) ^ (b.astype(np.int64) * 19349663) ^ (salt * 83492791)
    h = (h ^ (h >> 13)) * 1274126177
    return ((h ^ (h >> 16)) & 0xFFFF).astype(np.float64) / 65536.0


def dash_runs(pts: np.ndarray, period: float, on: float, closed: bool, rect: Sequence[float] | None = None) -> list[np.ndarray]:
    """The dashes of a path as short paths: on for `on` of every `period`, measured along the whole path.

    The phase starts at the path's first point, so a dash pattern is the
    same whatever tile draws it; `rect` (x0, y0, x1, y1) keeps only the
    dashes whose segments meet it.
    """
    if len(pts) < 2:
        return []
    p = np.vstack([pts, pts[:1]]) if closed else pts
    seg = np.diff(p, axis=0)
    length = np.hypot(seg[:, 0], seg[:, 1])
    s = np.concatenate([[0.0], np.cumsum(length)])
    keep = length > 1e-9
    if rect is not None:
        x0, y0, x1, y1 = rect
        a, b = p[:-1], p[1:]
        keep &= (np.maximum(a[:, 0], b[:, 0]) >= x0) & (np.minimum(a[:, 0], b[:, 0]) <= x1)
        keep &= (np.maximum(a[:, 1], b[:, 1]) >= y0) & (np.minimum(a[:, 1], b[:, 1]) <= y1)
    segs = np.nonzero(keep)[0]
    if len(segs) == 0:
        return []
    sa, sb = s[segs], s[segs + 1]
    k0 = np.floor(sa / period).astype(np.int64)
    k1 = np.floor(sb / period).astype(np.int64)
    count = k1 - k0 + 1
    seg_of = np.repeat(segs, count)
    k = np.repeat(k0, count) + (np.arange(int(count.sum())) - np.repeat(np.cumsum(count) - count, count))
    start = np.maximum(s[seg_of], k * period)
    end = np.minimum(s[seg_of + 1], k * period + on)
    good = end > start
    seg_of, start, end, k = seg_of[good], start[good], end[good], k[good]
    t0 = (start - s[seg_of]) / length[seg_of]
    t1 = (end - s[seg_of]) / length[seg_of]
    a = p[seg_of] + seg[seg_of] * t0[:, None]
    b = p[seg_of] + seg[seg_of] * t1[:, None]
    # consecutive pieces of one dash across a vertex join into one path
    joined = np.zeros(len(k), dtype=bool)
    joined[1:] = (k[1:] == k[:-1]) & (seg_of[1:] == seg_of[:-1] + 1) & (np.abs(start[1:] - end[:-1]) < 1e-6)
    breaks = np.nonzero(~joined)[0]
    runs = []
    for i, j in zip(breaks, list(breaks[1:]) + [len(k)]):
        runs.append(np.vstack([a[i : i + 1], b[i:j]]))
    return runs


@dataclass
class EngraveOptions:
    """What the engraving shows: which borders, and its line weights as ink 0..255."""

    borders: str = "countries"
    hatch: int = 92
    coast: int = 240
    border: int = 235
    state: int = 150
    river: int = 175
    lake: int = 220
    wave: int = 135
    graticule: int = 125


class Engraver:
    """Draws and caches the sheet's ink, one tile of one level at a time, and lays it on a frame.

    `layers` holds the sheet's `Rings` by name (`land10`, `land50`,
    `lakes10`, `lakes50`, `countries10`, `countries50`, `rivers10`,
    `rivers50`, and `states10` when state borders are drawn); `lines` the
    graticule in world pixels.
    """

    def __init__(self, sheet: Sheet, layers: dict[str, Rings], lines: list[np.ndarray], options: EngraveOptions | None = None):
        """Keep the sheet's vectors; nothing is drawn until a tile is asked for."""
        self.sheet = sheet
        self.layers = layers
        self.lines = lines
        self.options = options or EngraveOptions()
        self.cache: OrderedDict[tuple[int, int, int], np.ndarray] = OrderedDict()
        self.cached_bytes = 0
        self.hatch = self._hatch_lut()
        self.last: tuple[Any, np.ndarray] | None = None

    def _hatch_lut(self) -> np.ndarray:
        """Hatch coverage by `(gx + gy) mod HATCH_PERIOD`, for pixel centers on lines `gx + gy + 1 = 0 mod period`."""
        u = np.arange(HATCH_PERIOD, dtype=np.float64) + 1.0
        d = np.abs((u + HATCH_PERIOD / 2) % HATCH_PERIOD - HATCH_PERIOD / 2) / math.sqrt(2)
        return np.clip(0.95 - d, 0, 1)

    def detail(self, level: int) -> str:
        """Which scale of Natural Earth a level draws: `10` where a pixel is finer than 2 km."""
        return "10" if self.sheet.km_per_px * 2.0**level < 2.0 else "50"

    def tile(self, level: int, ti: int, tj: int) -> np.ndarray:
        """The ink of tile `(ti, tj)` of a level, `TILE x TILE` uint8, from the cache or drawn now."""
        k = (level, ti, tj)
        hit = self.cache.get(k)
        if hit is not None:
            self.cache.move_to_end(k)
            return hit
        img = self.draw_tile(level, ti, tj)
        self.cache[k] = img
        self.cached_bytes += img.nbytes
        while self.cached_bytes > CACHE_BYTES and len(self.cache) > 1:
            _, old = self.cache.popitem(last=False)
            self.cached_bytes -= old.nbytes
        return img

    def _paths(self, rings: Rings, idx: np.ndarray, f: float, u0: float, v0: float) -> list[np.ndarray]:
        """Rings as OpenCV paths in a tile's sub-pixel units (level pixel `u` is drawn at `u - u0 - 0.5`)."""
        out = []
        for r in idx:
            pts = rings.ring(int(r)).astype(np.float64) / f
            pts[:, 0] -= u0 + 0.5
            pts[:, 1] -= v0 + 0.5
            out.append(np.round(pts * SUB).astype(np.int32))
        return out

    def _to_tile(self, f: float, u0: float, v0: float) -> Any:
        """The function turning world pixels into a tile's OpenCV sub-pixel path."""

        def path(pts: np.ndarray) -> np.ndarray:
            p = pts.astype(np.float64) / f
            p[:, 0] -= u0 + 0.5
            p[:, 1] -= v0 + 0.5
            return np.round(p * SUB).astype(np.int32)

        return path

    def _local(self, rings: Rings, idx: np.ndarray, f: float, u0: float, v0: float) -> list[np.ndarray]:
        """Rings in a tile's pixel units as floats, for dashing."""
        out = []
        for r in idx:
            pts = rings.ring(int(r)).astype(np.float64) / f
            pts[:, 0] -= u0 + 0.5
            pts[:, 1] -= v0 + 0.5
            out.append(pts)
        return out

    def draw_tile(self, level: int, ti: int, tj: int) -> np.ndarray:
        """Engrave one tile: water lines, waves, hatching, coast, lakes, rivers, borders, graticule.

        The tile is drawn with a `HALO` around it so the distance to the coast
        is right at its edge, then cut to `TILE`.
        """
        o = self.options
        f = 2.0**level
        size = TILE + 2 * HALO
        u0, v0 = ti * TILE - HALO, tj * TILE - HALO
        world = (u0 * f, v0 * f, (u0 + size) * f, (v0 + size) * f)
        detail = self.detail(level)
        kmpp = self.sheet.km_per_px * f
        land_r = self.layers.get("land" + detail) or self.layers.get("land10")
        lake_r = self.layers.get("lakes" + detail) or self.layers.get("lakes10")
        min_px = 1.5 * f

        land = np.zeros((size, size), np.uint8)
        land_idx = land_r.meeting(world, min_px) if land_r is not None else np.zeros(0, np.int64)
        to_tile = self._to_tile(f, u0, v0)
        if len(land_idx):
            land_r.fill(land, land_idx, to_tile, 255)
        lake_cut = 9.0 if kmpp > 2 else 8.0 if kmpp > 1 else 9.5
        lake_idx = lake_r.meeting(world, 4 * f) if lake_r is not None else np.zeros(0, np.int64)
        lake_idx = lake_idx[lake_r.rank[lake_idx] <= lake_cut] if len(lake_idx) else lake_idx
        lake_paths = self._paths(lake_r, lake_idx, f, u0, v0) if len(lake_idx) else []
        if lake_paths:
            lake_r.fill(land, lake_idx, to_tile, 0)
        water = 255 - land

        ink = np.zeros((size, size), np.float32)
        if water.any() and land.any():
            dist = cv2.distanceTransform(water, cv2.DIST_L2, cv2.DIST_MASK_PRECISE)
            big = np.zeros((size, size), np.uint8)
            big_idx = land_idx[land_r.size[land_idx] >= BIG_LAND * f]
            if len(big_idx):
                land_r.fill(big, big_idx, to_tile, 255)
            big[land == 0] = 0
            far = cv2.distanceTransform(255 - big, cv2.DIST_L2, cv2.DIST_MASK_PRECISE) if big.any() else np.full((size, size), 1e6, np.float32)
            ink = np.maximum(ink, self._water_lines(dist, far))
        else:
            dist = np.full((size, size), 1e6 if not land.any() else 0.0, np.float32)
            far = dist
        ink = np.maximum(ink, self._waves(dist, far, u0, v0, f, level))
        gy, gx = np.ogrid[v0 : v0 + size, u0 : u0 + size]
        hatch = self.hatch[(gx + gy) % HATCH_PERIOD].astype(np.float32) * (o.hatch / 255.0)
        ink = np.maximum(ink, hatch * (land.astype(np.float32) / 255.0))
        lines = np.zeros((size, size), np.uint8)
        if len(land_idx):
            cv2.polylines(lines, self._paths(land_r, land_idx, f, u0, v0), True, o.coast, 2, cv2.LINE_AA, 4)
        if lake_paths:
            cv2.polylines(lines, lake_paths, True, o.lake, 1, cv2.LINE_AA, 4)
        ink = np.maximum(ink, lines.astype(np.float32) / 255.0)

        marks = np.zeros((size, size), np.uint8)
        rivers = self.layers.get("rivers" + detail) or self.layers.get("rivers10")
        if rivers is not None:
            cut = float(np.clip(round(5.0 - 1.6 * math.log2(max(kmpp, 1e-3))), 1, 10))
            idx = rivers.meeting(world, 6 * f)
            idx = idx[rivers.rank[idx] <= cut]
            if len(idx):
                cv2.polylines(marks, self._paths(rivers, idx, f, u0, v0), False, o.river, 1, cv2.LINE_AA, 4)
        inner = cv2.erode(land, np.ones((7, 7), np.uint8))
        borders = np.zeros((size, size), np.uint8)
        rect = (-2, -2, size + 2, size + 2)
        states = self.layers.get("states10")
        if o.borders == "states" and states is not None:
            idx = states.meeting(world, 3 * f)
            runs = [r for pts in self._local(states, idx, f, u0, v0) for r in dash_runs(pts, 6.0, 2.6, True, rect)]
            if runs:
                cv2.polylines(borders, [np.round(r * SUB).astype(np.int32) for r in runs], False, o.state, 1, cv2.LINE_AA, 4)
        countries = self.layers.get("countries" + detail) or self.layers.get("countries10")
        if o.borders in ("countries", "states") and countries is not None:
            idx = countries.meeting(world, 3 * f)
            runs = [r for pts in self._local(countries, idx, f, u0, v0) for r in dash_runs(pts, 10.0, 6.0, True, rect)]
            if runs:
                cv2.polylines(borders, [np.round(r * SUB).astype(np.int32) for r in runs], False, o.border, 1, cv2.LINE_AA, 4)
        borders = cv2.multiply(borders, inner, scale=1 / 255.0)
        ink = np.maximum(ink, np.maximum(marks, borders).astype(np.float32) / 255.0)

        dots = np.zeros((size, size), np.uint8)
        g_runs = []
        for line in self.lines:
            pts = line.astype(np.float64) / f
            pts[:, 0] -= u0 + 0.5
            pts[:, 1] -= v0 + 0.5
            g_runs += dash_runs(pts, GRAT_DOT, 1.3, False, rect)
        if g_runs:
            cv2.polylines(dots, [np.round(r * SUB).astype(np.int32) for r in g_runs], False, o.graticule, 1, cv2.LINE_AA, 4)
        ink = np.maximum(ink, dots.astype(np.float32) / 255.0 * np.where(land > 0, 0.6, 1.0).astype(np.float32))
        out = np.clip(ink[HALO:-HALO, HALO:-HALO] * 255.0 + 0.5, 0, 255).astype(np.uint8)
        return np.ascontiguousarray(out)

    def _water_lines(self, dist: np.ndarray, far: np.ndarray) -> np.ndarray:
        """Coverage of the lines along the coast: line `k` at `WATER_STEP * 2**(k/2)`, fainter outward.

        `dist` is the distance to any land, `far` to land at least `BIG_LAND`
        across: the first `NEAR_LINES` follow every coast, the rest only the
        large ones, so a rock gets a ripple and not a target.
        """
        out = np.zeros(dist.shape, np.float32)
        for d, ks in ((dist, (1, NEAR_LINES)), (far, (NEAR_LINES + 1, WATER_LINES))):
            u = 2.0 * np.log2(np.maximum(d, 1e-3) / WATER_STEP)
            for k in (np.floor(u), np.ceil(u)):
                k = np.clip(k, ks[0], ks[1])
                d_k = WATER_STEP * np.exp2(k / 2.0)
                weight = 0.95 * np.power(0.78, k - 1)
                cov = np.clip(1.0 - np.abs(d - d_k), 0, 1) * weight
                out = np.maximum(out, cov.astype(np.float32))
        out[dist <= 0] = 0
        return out

    def _waves(self, dist: np.ndarray, far: np.ndarray, u0: int, v0: int, f: float, level: int) -> np.ndarray:
        """Soft wave strokes in open water, on rows past the last coast line, fading in with the distance.

        Rows lie every `WAVE_ROW` level pixels, so a coarser level's rows are
        every other row of a finer one. Along a row, cells of `WAVE_CELL`
        pixels each may hold one gently undulating stroke, tapered at both
        ends, chosen by the cell's position. Waves keep clear of the last
        line round large land (`far`) and of the few round a small island
        (`dist`), so they never cross a ring.
        """
        size = dist.shape[0]
        out = np.zeros(dist.shape, np.uint8)
        start = WATER_STEP * 2 ** (WATER_LINES / 2.0) + 6
        near = WATER_STEP * 2 ** (NEAR_LINES / 2.0) + 4
        dist = np.minimum(far, dist + (start - near))
        j0, j1 = int(math.floor(v0 / WAVE_ROW)), int(math.ceil((v0 + size) / WAVE_ROW))
        i0, i1 = int(math.floor(u0 / WAVE_CELL)) - 1, int(math.ceil((u0 + size) / WAVE_CELL)) + 1
        paths: list[np.ndarray] = []
        for j in range(j0, j1 + 1):
            y = j * WAVE_ROW - v0 - 0.5
            if y < 1 or y > size - 2:
                continue
            cells = np.arange(i0, i1 + 1)
            pick = _hash01(cells, np.full(len(cells), j), 11 + level)
            for i, p in zip(cells, pick):
                if p > 0.55:
                    continue
                q = _hash01(np.array([i]), np.array([j]), 29 + level)[0]
                length = 22 + 30 * q
                x0 = i * WAVE_CELL + (WAVE_CELL - length) * _hash01(np.array([i]), np.array([j]), 47 + level)[0] - u0 - 0.5
                xs = np.arange(0.0, length + 1e-6, 3.0) + x0
                if xs[-1] < 0 or xs[0] > size:
                    continue
                ys = y + 1.1 * np.sin(2 * np.pi * (xs + u0) / 34.0 + j * 1.7)
                paths.append(np.round(np.column_stack([xs, ys]) * SUB).astype(np.int32))
        if paths:
            cv2.polylines(out, paths, False, self.options.wave, 1, cv2.LINE_AA, 4)
        fade = np.clip((dist - start) / 24.0, 0, 1)
        return out.astype(np.float32) / 255.0 * fade

    def levels(self, zoom: float) -> list[tuple[int, float]]:
        """The levels a frame at `zoom` shows, with their weights.

        The coarser level is magnified between one and two times; past 1.6
        the finer one fades in, at most minified to 0.8, so neither is ever
        sampled far from its own size.
        """
        level = math.ceil(-math.log2(zoom) - 1e-9)
        mag = zoom * 2.0**level
        if mag < 1.6:
            return [(level, 1.0)]
        t = (mag - 1.6) / 0.4
        w = t * t * (3 - 2 * t)
        return [(level, 1.0 - w), (level - 1, w)]

    def coverage(self, view: tuple[float, float, float], size: tuple[int, int]) -> np.ndarray:
        """The sheet's ink as a screen of `size` (w, h) sees it from `view` (cx, cy, zoom): uint8, 255 full ink."""
        cx, cy, zoom = view
        w, h = size
        k = (round(cx, 3), round(cy, 3), round(zoom, 6), w, h)
        if self.last is not None and self.last[0] == k:
            return self.last[1]
        out = None
        for level, weight in self.levels(zoom):
            if weight <= 0.0:
                continue
            img = self._warp_level(level, cx, cy, zoom, w, h)
            out = img if out is None else cv2.addWeighted(out, 1.0 - weight, img, weight, 0)
        assert out is not None
        self.last = (k, out)
        return out

    def _warp_level(self, level: int, cx: float, cy: float, zoom: float, w: int, h: int) -> np.ndarray:
        """One level's tiles under the screen, gathered and warped onto it."""
        f = 2.0**level
        m = zoom * f
        u_lo = (cx - w / 2 / zoom) / f - 2
        v_lo = (cy - h / 2 / zoom) / f - 2
        u_hi = (cx + w / 2 / zoom) / f + 2
        v_hi = (cy + h / 2 / zoom) / f + 2
        ti0, ti1 = math.floor(u_lo / TILE), math.floor(u_hi / TILE)
        tj0, tj1 = math.floor(v_lo / TILE), math.floor(v_hi / TILE)
        mosaic = np.empty(((tj1 - tj0 + 1) * TILE, (ti1 - ti0 + 1) * TILE), np.uint8)
        for tj in range(tj0, tj1 + 1):
            for ti in range(ti0, ti1 + 1):
                y, x = (tj - tj0) * TILE, (ti - ti0) * TILE
                mosaic[y : y + TILE, x : x + TILE] = self.tile(level, ti, tj)
        mu0, mv0 = ti0 * TILE, tj0 * TILE
        tx = m * (0.5 + mu0) - cx * zoom + w / 2 - 0.5
        ty = m * (0.5 + mv0) - cy * zoom + h / 2 - 0.5
        M = np.array([[m, 0, tx], [0, m, ty]], dtype=np.float64)
        return cv2.warpAffine(mosaic, M, (w, h), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_REPLICATE)


# ---------------------------------------------------------------------------
# Type and sprites on the sheet
# ---------------------------------------------------------------------------


def text_sprite(text: str, size: float, italic: bool = False, track: float = 0.0, halo: float = 0.0) -> np.ndarray:
    """Engraved type as a two-channel float sprite `(h, w, 2)`: ink alpha, and a paper knock-out around it.

    The face is the kit's `serif` or `serif-italic` role (IM Fell English).

    `track` spaces letters by that fraction of the size; lines split on
    `\\n` are centered. The knock-out is the ink grown by `halo` of the size
    and softened, so type reads over hatching without a visible box.
    """
    px = max(6, int(round(size)))
    font = core.font("serif-italic" if italic else "serif", px)
    lines = text.split("\n")
    gap = track * px
    widths = []
    for line in lines:
        widths.append(sum(font.getlength(ch) for ch in line) + gap * max(0, len(line) - 1))
    ascent, descent = font.getmetrics()
    line_h = int((ascent + descent) * 1.02)
    pad = int(px * (halo + 0.25)) + 2
    w = int(max(widths) + 2 * pad + 2)
    h = int(line_h * len(lines) + 2 * pad)
    img = Image.new("L", (w, h), 0)
    draw = ImageDraw.Draw(img)
    for n, line in enumerate(lines):
        x = pad + (max(widths) - widths[n]) / 2
        y = pad + n * line_h
        for ch in line:
            draw.text((x, y), ch, fill=255, font=font)
            x += font.getlength(ch) + gap
    ink = np.asarray(img, np.float32) / 255.0
    if halo > 0:
        r = max(1, int(round(px * halo)))
        grown = cv2.dilate(ink, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * r + 1, 2 * r + 1)))
        soft = cv2.GaussianBlur(grown, (0, 0), max(0.8, r * 0.6))
    else:
        soft = np.zeros_like(ink)
    return np.dstack([ink, np.clip(soft, 0, 1)])


def blit(canvas: np.ndarray, sprite: np.ndarray, x: float, y: float, color: Sequence[float], paper: Sequence[float] | None, alpha: float = 1.0) -> None:
    """Lay a two-channel sprite with its top-left at `(x, y)`: paper through its knock-out, then ink through its alpha."""
    h, w = sprite.shape[:2]
    x0, y0 = int(round(x)), int(round(y))
    H, W = canvas.shape[:2]
    a0, b0 = max(0, -x0), max(0, -y0)
    a1, b1 = min(w, W - x0), min(h, H - y0)
    if a1 <= a0 or b1 <= b0:
        return
    region = canvas[y0 + b0 : y0 + b1, x0 + a0 : x0 + a1]
    part = sprite[b0:b1, a0:a1]
    if paper is not None and part.shape[2] > 1:
        k = part[:, :, 1:2] * (0.82 * alpha)
        region *= 1 - k
        region += k * np.asarray(paper, np.float32)
    a = part[:, :, :1] * alpha
    region *= 1 - a
    region += a * np.asarray(color, np.float32)


def compass_rose(radius: int) -> np.ndarray:
    """An engraved compass rose of `radius` pixels as a two-channel sprite (ink, knock-out), north up.

    Two rings with a scale of 64 ticks between them, eight points (the four
    cardinal ones long, each split lengthwise into a solid and an open half,
    the four between them short), a small disc at the heart, and an N above
    the north point.
    """
    s = 4
    R = radius * s
    pad = int(R * 0.42)
    size = 2 * (R + pad)
    c = size / 2
    img = np.zeros((size, size), np.uint8)
    knock = np.zeros((size, size), np.uint8)
    cv2.circle(knock, (int(c), int(c)), int(R * 1.04), 255, -1, cv2.LINE_AA)
    lw = max(1, int(round(1.1 * s)))
    cv2.circle(img, (int(c), int(c)), int(R), 255, lw * 2, cv2.LINE_AA)
    cv2.circle(img, (int(c), int(c)), int(R * 0.9), 255, lw, cv2.LINE_AA)
    for i in range(64):
        a = 2 * math.pi * i / 64
        inner = R * (0.9 if i % 4 == 0 else 0.94)
        p0 = (int(c + inner * math.sin(a)), int(c - inner * math.cos(a)))
        p1 = (int(c + R * math.sin(a)), int(c - R * math.cos(a)))
        cv2.line(img, p0, p1, 255, lw, cv2.LINE_AA)

    def point(angle: float, length: float, width: float) -> None:
        a = math.radians(angle)
        tip = np.array([c + length * math.sin(a), c - length * math.cos(a)])
        side = np.array([math.cos(a), math.sin(a)]) * width
        base = np.array([c, c])
        left, right = base - side, base + side
        solid = np.array([tip, base, right]) * 1.0
        open_ = np.array([tip, base, left]) * 1.0
        cv2.fillPoly(img, [np.round(solid * SUB).astype(np.int32)], 255, cv2.LINE_AA, 4)
        cv2.polylines(img, [np.round(open_ * SUB).astype(np.int32)], True, 255, lw, cv2.LINE_AA, 4)
        cv2.fillPoly(knock, [np.round(np.array([tip, left, right]) * SUB).astype(np.int32)], 255, cv2.LINE_AA, 4)

    for angle in (45, 135, 225, 315):
        point(angle, R * 0.62, R * 0.11)
    for angle in (0, 90, 180, 270):
        point(angle, R * 1.22 if angle == 0 else R * 1.08, R * 0.15)
    cv2.circle(img, (int(c), int(c)), int(R * 0.07), 255, -1, cv2.LINE_AA)
    cv2.circle(img, (int(c), int(c)), int(R * 0.13), 255, lw, cv2.LINE_AA)
    letter = text_sprite("N", R * 0.36)
    lh, lw_ = letter.shape[:2]
    ly, lx = int(c - R * 1.22 - lh * 0.82), int(c - lw_ / 2)
    region = img[max(0, ly) : ly + lh, lx : lx + lw_]
    region[:] = np.maximum(region, (letter[: region.shape[0], : region.shape[1], 0] * 255).astype(np.uint8))
    knock = np.maximum(knock, cv2.dilate(img, np.ones((9, 9), np.uint8)))
    small = cv2.resize(np.dstack([img, knock]), (size // s, size // s), interpolation=cv2.INTER_AREA)
    sprite = small.astype(np.float32) / 255.0
    sprite[:, :, 1] = cv2.GaussianBlur(sprite[:, :, 1], (0, 0), 2.0)
    return sprite


def scaled(sprite: np.ndarray, factor: float) -> np.ndarray:
    """A sprite resized by `factor`, averaging where it shrinks."""
    h, w = sprite.shape[:2]
    nw, nh = max(1, int(round(w * factor))), max(1, int(round(h * factor)))
    if (nw, nh) == (w, h):
        return sprite
    out = cv2.resize(sprite, (nw, nh), interpolation=cv2.INTER_AREA if factor < 1 else cv2.INTER_LINEAR)
    return out if out.ndim == 3 else out[:, :, None]


# ---------------------------------------------------------------------------
# Labels
# ---------------------------------------------------------------------------

GROW = 0.22
"""Type on the sheet grows as `zoom ** GROW`: a little larger closer in, never in step with the land."""
FADE = 1.2
"""A label fades in over this factor of zoom past the zoom it first fits at."""
MAX_ZOOM = 48.0

LOOKS = {
    "ocean": {"size": 30, "italic": True, "track": 0.42, "caps": True},
    "sea": {"size": 21, "italic": True, "track": 0.28, "caps": True},
    "country": {"size": 23, "italic": False, "track": 0.30, "caps": True},
    "state": {"size": 15, "italic": False, "track": 0.22, "caps": True},
    "region": {"size": 19, "italic": True, "track": 0.18, "caps": False},
    "place": {"size": 25, "italic": False, "track": 0.03, "caps": False},
    "point": {"size": 18, "italic": True, "track": 0.04, "caps": False},
}
"""How each kind of name is engraved: size in pixels at zoom 1, italic for water and land forms, tracking, capitals."""


@dataclass
class Label:
    """A name on the sheet: its text, its anchor in world pixels, and where its type sits once laid out.

    `extent` is the width in world pixels of what it names (0 for a point):
    an area's name shows only once the area is wide enough on screen to hold
    it. `dot` marks a town with a small ring. `dx`, `dy` (the type's center
    from the anchor) and `w`, `h` (its box) are screen pixels at zoom 1 and
    grow with `zoom ** GROW`; `z_in` is the zoom it first shows at, from its
    size and from the names laid before it. `sprite` is the type drawn at
    `ref` times its size, and `ox`, `oy` the ink's center from the sprite's
    in pixels at zoom 1, so the ink lands where its box was planned.
    """

    text: str
    x: float
    y: float
    kind: str
    priority: float = 5.0
    extent: float = 0.0
    dot: bool = False
    side: str = ""
    size: float = 0.0
    z_in: float = 0.0
    dx: float = 0.0
    dy: float = 0.0
    w: float = 0.0
    h: float = 0.0
    sprite: np.ndarray | None = None
    ref: float = 1.0
    ox: float = 0.0
    oy: float = 0.0

    def look(self) -> dict[str, Any]:
        """This label's engraving settings."""
        return LOOKS.get(self.kind, LOOKS["place"])


def _lines(text: str, caps: bool) -> str:
    """A name as engraved: capitals where its kind wants them, long multiword names over two lines."""
    t = text.upper() if caps else text
    words = t.split()
    if len(words) >= 2 and len(t) > 15:
        best = min(range(1, len(words)), key=lambda i: abs(len(" ".join(words[:i])) - len(" ".join(words[i:]))))
        t = " ".join(words[:best]) + "\n" + " ".join(words[best:])
    return t


def _intervals(boxes: list[tuple[float, float, float, float, float, float]], other: list[tuple[float, float, float, float, float, float, float]]) -> list[tuple[float, float]]:
    """The spans of `t = zoom ** (1 - GROW)` in which any of `boxes` overlaps any of `other`.

    A box is `(ax, ay, ox, oy, hw, hh)`: anchor in world pixels, center
    offset and half size in screen pixels at zoom 1. On screen its center is
    `a * z + o * z**GROW` and its half size `h * z**GROW`, so two boxes
    overlap on an axis while `|da * t + do| < hw_sum`, an interval of `t`.
    An obstacle carries the `t` it appears at, before which it cannot clash.
    """
    spans = []
    for ax, ay, ox, oy, hw, hh in boxes:
        for bx, by, px, py, bw, bh, t_from in other:
            lo, hi = 0.0, math.inf
            for da, do, s in ((ax - bx, ox - px, hw + bw), (ay - by, oy - py, hh + bh)):
                if abs(da) < 1e-9:
                    if abs(do) >= s:
                        lo, hi = 1.0, 0.0
                    continue
                a, b = (-s - do) / da, (s - do) / da
                lo, hi = max(lo, min(a, b)), min(hi, max(a, b))
            lo = max(lo, t_from)
            if hi > lo:
                spans.append((lo, hi))
    return spans


def _first_free(t0: float, spans: list[tuple[float, float]]) -> float:
    """The smallest `t >= t0` from which on no span holds.

    A label shows at every zoom past its own, so a clash at any closer zoom
    holds it back past that clash: two names whose type points toward each
    other (one right of its town, one left of a town east of it) are apart
    when the towns sit together and cross as the camera parts them.
    """
    return max([t0, *(hi + 1e-6 for _, hi in spans if hi > t0)])


SIDES = {
    "right": (1, 0),
    "left": (-1, 0),
    "above": (0, -1),
    "below": (0, 1),
    "above-right": (1, -1),
    "below-right": (1, 1),
    "above-left": (-1, -1),
    "below-left": (-1, 1),
}


def layout_labels(
    labels: list[Label],
    obstacles: Sequence[tuple[float, float, float, float]] = (),
    pad: float = 6.0,
    penalty: Any = None,
) -> list[Label]:
    """Size every label and give each the side and zoom at which it shows without touching another.

    Labels are laid in priority order. A town tries each side of its dot
    (its own `side` first), an area its center and just above and below it;
    each candidate is held back to the smallest zoom from which on it
    overlaps no label already laid (nor its dot, nor an `obstacle`, a world
    box `(x0, y0, x1, y1)` that scales with the land) at any closer zoom,
    since a name stays once shown; the candidate that shows earliest wins,
    ties going to the lowest `penalty(label, dx, dy)` (the atlas's: a town's
    name cut by a frame, or laid over its coast). Anchors part with the zoom
    while type grows only as `zoom ** GROW`, so each clash is one interval of
    zoom and a candidate past them all stays clear. A label that would first
    show past `MAX_ZOOM` is dropped.
    """
    placed: list[tuple[float, float, float, float, float, float, float]] = []
    world_boxes = list(obstacles)
    out = []
    for lab in sorted(labels, key=lambda la: la.priority):
        look = lab.look()
        lab.size = lab.size or float(look["size"])
        text = _lines(lab.text, look["caps"])
        lab.sprite = text_sprite(text, lab.size * lab.ref, look["italic"], look["track"], halo=0.32)
        ink_rows = np.nonzero(lab.sprite[:, :, 0].max(axis=1) > 0.15)[0]
        ink_cols = np.nonzero(lab.sprite[:, :, 0].max(axis=0) > 0.15)[0]
        if len(ink_rows) == 0:
            continue
        lab.w = (ink_cols[-1] - ink_cols[0] + 1) / lab.ref
        lab.h = (ink_rows[-1] - ink_rows[0] + 1) / lab.ref
        sh, sw = lab.sprite.shape[:2]
        # the ink box's center against the sprite's, so the sprite is laid where the box was planned
        lab_cx = ((ink_cols[0] + ink_cols[-1]) / 2 - (sw - 1) / 2) / lab.ref
        lab_cy = ((ink_rows[0] + ink_rows[-1]) / 2 - (sh - 1) / 2) / lab.ref
        dot_r = 0.24 * lab.size if lab.dot else 0.0
        t0 = 0.0
        if lab.extent > 0:
            t0 = lab.w / (0.8 * lab.extent)
        gap = 0.32 * lab.size
        if lab.dot:
            sides = ([lab.side] if lab.side in SIDES else []) + [s for s in SIDES if s != lab.side]
            cands = []
            for s in sides:
                kx, ky = SIDES[s]
                cands.append((s, kx * (dot_r + gap + lab.w / 2), ky * (dot_r + gap * 0.6 + lab.h / 2)))
        else:
            cands = [("center", 0.0, 0.0), ("above", 0.0, -0.9 * lab.h), ("below", 0.0, 0.9 * lab.h)]
        best = None
        for side, dx, dy in cands:
            boxes = [(lab.x, lab.y, dx, dy, lab.w / 2 + pad / 2, lab.h / 2 + pad / 2)]
            if lab.dot:
                boxes.append((lab.x, lab.y, 0.0, 0.0, dot_r + 2, dot_r + 2))
            spans = _intervals(boxes, placed)
            spans += _world_spans(boxes, world_boxes)
            t = _first_free(t0, spans)
            cost = float(penalty(lab, dx, dy)) if penalty is not None and lab.dot else 0.0
            if best is None or (round(t, 3), cost) < (round(best[0], 3), best[5]):
                best = (t, side, dx, dy, boxes, cost)
        assert best is not None
        t, side, dx, dy, boxes, _ = best
        z = t ** (1.0 / (1.0 - GROW)) if t > 0 else 0.0
        if z > MAX_ZOOM:
            continue
        lab.z_in, lab.side, lab.dx, lab.dy, lab.ox, lab.oy = z, side, dx, dy, lab_cx, lab_cy
        for b in boxes:
            placed.append((*b, t))
        out.append(lab)
    return out


def _world_spans(boxes: list[tuple[float, float, float, float, float, float]], world_boxes: Sequence[tuple[float, float, float, float]]) -> list[tuple[float, float]]:
    """The spans of `t` in which a label's boxes overlap world-scaled obstacles, found by sampling zooms against all obstacles at once.

    The samples run from a zoom of a quarter up; a clash at the first one
    reaches back to zoom 0, since everything only draws closer below it.
    """
    if not world_boxes:
        return []
    zs = np.exp(np.linspace(math.log(0.25), math.log(MAX_ZOOM), 160))
    s = zs**GROW
    wb = np.asarray(world_boxes, np.float64)
    mx, my = ((wb[:, 0] + wb[:, 2]) / 2)[:, None], ((wb[:, 1] + wb[:, 3]) / 2)[:, None]
    hx, hy = ((wb[:, 2] - wb[:, 0]) / 2)[:, None], ((wb[:, 3] - wb[:, 1]) / 2)[:, None]
    hit = np.zeros(len(zs), dtype=bool)
    for ax, ay, ox, oy, hw, hh in boxes:
        cx, cy = ax * zs + ox * s, ay * zs + oy * s
        near = (np.abs(cx - mx * zs) < hw * s + hx * zs) & (np.abs(cy - my * zs) < hh * s + hy * zs)
        hit |= near.any(axis=0)
    spans = []
    for i in np.nonzero(hit)[0]:
        spans.append((0.0 if i == 0 else zs[i - 1] ** (1 - GROW), zs[min(len(zs) - 1, i + 1)] ** (1 - GROW)))
    return spans


def label_box(lab: Label, zoom: float, view: tuple[float, float], size: tuple[int, int]) -> tuple[float, float, float, float]:
    """A label's type box on screen at a view `(cx, cy)` and zoom: `(x0, y0, x1, y1)`."""
    s = zoom**GROW
    cx = (lab.x - view[0]) * zoom + size[0] / 2 + lab.dx * s
    cy = (lab.y - view[1]) * zoom + size[1] / 2 + lab.dy * s
    return cx - lab.w / 2 * s, cy - lab.h / 2 * s, cx + lab.w / 2 * s, cy + lab.h / 2 * s


def label_alpha(lab: Label, zoom: float) -> float:
    """How far a label has faded in at a zoom: 0 before its `z_in`, 1 a factor `FADE` past it."""
    if lab.z_in <= 0:
        return 1.0
    return float(np.clip(math.log(max(zoom, 1e-6) / lab.z_in) / math.log(FADE), 0, 1))


def draw_labels(canvas: np.ndarray, labels: Sequence[Label], view: tuple[float, float, float], ink: Sequence[float], paper: Sequence[float]) -> None:
    """Lay the labels a view shows, each at its zoom's size, faded by `label_alpha`, towns with their ring."""
    cx, cy, zoom = view
    H, W = canvas.shape[:2]
    s = zoom**GROW
    for lab in labels:
        alpha = label_alpha(lab, zoom)
        if alpha <= 0 or lab.sprite is None:
            continue
        x0, y0, x1, y1 = label_box(lab, zoom, (cx, cy), (W, H))
        if x1 < -20 or y1 < -20 or x0 > W + 20 or y0 > H + 20:
            continue
        spr = scaled(lab.sprite, s / lab.ref)
        mid_x = (x0 + x1) / 2 - lab.ox * s
        mid_y = (y0 + y1) / 2 - lab.oy * s
        blit(canvas, spr, mid_x - (spr.shape[1] - 1) / 2, mid_y - (spr.shape[0] - 1) / 2, ink, paper, alpha)
        if lab.dot:
            ax = (lab.x - cx) * zoom + W / 2
            ay = (lab.y - cy) * zoom + H / 2
            r = 0.24 * lab.size * s
            town_dot(canvas, ax, ay, r, ink, paper, alpha)


def town_dot(canvas: np.ndarray, x: float, y: float, r: float, ink: Sequence[float], paper: Sequence[float], alpha: float = 1.0) -> None:
    """A town's mark: a ring with a dot in it, on a small disc of clear paper."""
    pad = int(r + 4)
    x0, y0 = int(x) - pad, int(y) - pad
    size = 2 * pad + 1
    stamp = np.zeros((size * 4, size * 4), np.uint8)
    knock = np.zeros_like(stamp)
    c = ((x - x0) * 4, (y - y0) * 4)
    cc = (int(round(c[0] * 16)), int(round(c[1] * 16)))
    cv2.circle(knock, cc, int(round((r + 2.5) * 4 * 16)), 255, -1, cv2.LINE_AA, 4)
    cv2.circle(stamp, cc, int(round(r * 4 * 16)), 255, max(1, int(round(r * 0.55))), cv2.LINE_AA, 4)
    cv2.circle(stamp, cc, int(round(r * 0.42 * 4 * 16)), 255, -1, cv2.LINE_AA, 4)
    sprite = cv2.resize(np.dstack([stamp, knock]), (size, size), interpolation=cv2.INTER_AREA).astype(np.float32) / 255.0
    blit(canvas, sprite, x0, y0, ink, paper, alpha)


# ---------------------------------------------------------------------------
# The atlas: one region, engraved, named, and oriented
# ---------------------------------------------------------------------------


@dataclass
class AtlasSpec:
    """Everything an atlas is made from, its names already resolved to degrees.

    `box` is the region `[lon0, lat0, lon1, lat1]` that fits the frame at
    zoom 1; `keys` every camera view as `(lon, lat, zoom)`, so the sheet
    reaches past each; `towns` the places marked with a ring and named
    (`{"text", "lon", "lat", "side"}`); `names` further names to engrave
    (`{"text", "lon", "lat", "kind"}`, a sea's with the `"features"` of
    Natural Earth's marine areas it means, so its name goes in the widest
    part of it the sheet shows); `avoid` lines in degrees (a story's routes)
    that no name is laid across.
    """

    box: tuple[float, float, float, float]
    size: tuple[int, int]
    keys: list[tuple[float, float, float]]
    towns: list[dict[str, Any]]
    names: list[dict[str, Any]]
    borders: str = "countries"
    auto_labels: bool = True
    compass: bool = True
    avoid: list[np.ndarray] = field(default_factory=list)


class Atlas:
    """A region engraved for a camera: the sheet, its engraver, its labels, and its compass rose.

    Built once a scene (about a second), drawn every frame (`draw`).
    """

    def __init__(self, spec: AtlasSpec):
        """Plan the sheet, project the vectors it needs, place the compass rose, and lay out the names."""
        self.spec = spec
        proj = choose_projection(spec.box)
        self.sheet = plan_sheet(proj, spec.box, spec.size, spec.keys)
        names = ["land10", "land50", "lakes10", "lakes50", "countries10", "countries50", "rivers10", "rivers50"]
        self.layers: dict[str, Rings] = {n: project_rings(self.sheet, ne.layer(n)) for n in names}
        self.countries = self._countries_in_view()
        if spec.borders == "states":
            states = ne.layer("states10")
            data = ne.index().get("states", [])
            a3s = {c["a3"] for c in self.countries}
            which = np.nonzero(np.isin(states.feature, [i for i, s in enumerate(data) if s["country"] in a3s]))[0]
            self.layers["states10"] = project_rings(self.sheet, states, which)
        self.engraver = Engraver(self.sheet, self.layers, graticule(self.sheet, graticule_step(spec.box)), EngraveOptions(borders=spec.borders))
        self.home = self._home()
        self.avoid = [np.column_stack(self.sheet.to_px(line[:, 0], line[:, 1])) for line in spec.avoid if len(line) >= 2]
        self.rose: tuple[np.ndarray, float, float, float] | None = None
        obstacles = []
        if spec.compass:
            self.rose = self._place_rose()
            if self.rose is not None:
                sprite, x, y, scale = self.rose
                h, w = sprite.shape[:2]
                obstacles.append((x - w * scale / 2, y - h * scale / 2, x + w * scale / 2, y + h * scale / 2))
        obstacles += self._along(self.avoid)
        ref = min(2.0, max(1.0, max((k[2] for k in spec.keys), default=1.0)) ** GROW)
        labels = [*self._labels(), *self._auto_labels()]
        for lab in labels:
            lab.ref = ref
        self.frames = [self.home] + [(*self.px(lon, lat), z) for lon, lat, z in spec.keys]
        self.labels = layout_labels(labels, obstacles, penalty=self._town_penalty)

    def _along(self, lines: Sequence[np.ndarray], step: float = 10.0, pad: float = 3.0) -> list[tuple[float, float, float, float]]:
        """Lines in world pixels as a chain of small boxes, `step` pixels long and grown by `pad`, for the names to keep off."""
        out: list[tuple[float, float, float, float]] = []
        for line in lines:
            pts = np.asarray(line, np.float64)
            seg = np.hypot(*np.diff(pts, axis=0).T)
            s = np.concatenate([[0.0], np.cumsum(seg)])
            at = np.linspace(0.0, s[-1], max(2, int(math.ceil(s[-1] / step)) + 1))
            q = np.column_stack([np.interp(at, s, pts[:, 0]), np.interp(at, s, pts[:, 1])])
            lo, hi = np.minimum(q[:-1], q[1:]) - pad, np.maximum(q[:-1], q[1:]) + pad
            out += [(float(a[0]), float(a[1]), float(b[0]), float(b[1])) for a, b in zip(lo, hi)]
        return out

    def _home(self) -> tuple[float, float, float]:
        """The view the region fits at zoom 1: its center."""
        x_lo, y_lo, x_hi, y_hi = box_extent(self.sheet.proj, self.spec.box)
        s = self.sheet
        return ((x_lo + x_hi) / 2 - s.x0) * s.scale, (s.y0 - (y_lo + y_hi) / 2) * s.scale, 1.0

    def px(self, lon: float, lat: float) -> tuple[float, float]:
        """A point in degrees as world pixels."""
        x, y = self.sheet.to_px(lon, lat)
        return float(x), float(y)

    def _town_penalty(self, lab: Label, dx: float, dy: float) -> float:
        """What is wrong with a town's name laid at `(dx, dy)` from its ring: frames that cut it, and coast under it.

        Each camera key (and the zoom-1 frame) that shows the town counts
        one if the name would cross the frame's edge or a vertical frame's
        bands; the share of the name lying over coast counts up to one more,
        measured at the closest of those zooms.
        """
        W, H = self.spec.size
        top, bottom = (0.10 * H, 0.80 * H) if H > W else (0.0, H)
        cost = 0.0
        closest = 1.0
        for fx, fy, z in self.frames:
            ax, ay = (lab.x - fx) * z + W / 2, (lab.y - fy) * z + H / 2
            if not (0 <= ax <= W and 0 <= ay <= H):
                continue
            closest = max(closest, z)
            s = z**GROW
            x0, x1 = ax + (dx - lab.w / 2) * s, ax + (dx + lab.w / 2) * s
            y0, y1 = ay + (dy - lab.h / 2) * s, ay + (dy + lab.h / 2) * s
            if x0 < 24 or x1 > W - 24 or y0 < top or y1 > bottom:
                cost += 1.0
        return cost + self._coast_share(lab, dx, dy, closest)

    def _coast_share(self, lab: Label, dx: float, dy: float, zoom: float) -> float:
        """The share of a label's box, at a zoom, whose columns hold both land and water: how much of the coast it covers.

        The 1:10m land is filled into a small raster of the box itself, so
        the test costs one fill of the rings that meet it.
        """
        s = zoom**GROW
        half_w, half_h = lab.w / 2 * s / zoom, lab.h / 2 * s / zoom
        cx, cy = lab.x + dx * s / zoom, lab.y + dy * s / zoom
        x0, y0, x1, y1 = cx - half_w, cy - half_h, cx + half_w, cy + half_h
        cols, rows = 32, 8
        land = np.zeros((rows, cols), np.uint8)
        rings = self.layers["land10"]
        idx = rings.meeting((x0, y0, x1, y1))
        if len(idx):
            k = np.array([cols / (x1 - x0), rows / (y1 - y0)], np.float32)
            origin = np.array([x0, y0], np.float32)
            rings.fill(land, idx, lambda p: np.round(((p - origin) * k - 0.5) * SUB).astype(np.int32), 255)
        on = land > 0
        mixed = on.any(axis=0) & ~on.all(axis=0)
        return float(mixed.mean())

    def _countries_in_view(self) -> list[dict[str, Any]]:
        """The countries with a ring on the sheet, each with its label point and width in world pixels."""
        data = ne.index()
        rings = self.layers["countries50"]
        mapping = data.get("countries50", [])
        width: dict[int, float] = {}
        for r in range(len(rings.key)):
            c = mapping[int(rings.key[r])] if int(rings.key[r]) < len(mapping) else -1
            if c >= 0 and not rings.hole[r]:
                w = float(rings.box[r, 2] - rings.box[r, 0])
                width[c] = max(width.get(c, 0.0), w)
        out = []
        for c, w in width.items():
            rec = dict(data["countries"][c])
            rec["width"] = w
            out.append(rec)
        return out

    def _labels(self) -> list[Label]:
        """The scene's towns and names as labels, first in line."""
        out = []
        for i, t in enumerate(self.spec.towns):
            x, y = self.px(t["lon"], t["lat"])
            out.append(Label(str(t["text"]), x, y, "place", priority=0.0 + i * 0.01, dot=True, side=str(t.get("side", ""))))
        for i, n in enumerate(self.spec.names):
            kind = n.get("kind", "region")
            x, y = self.px(n["lon"], n["lat"])
            if kind in ("sea", "ocean") and n.get("features"):
                spot = self._sea_spot(n["features"], ocean=kind == "ocean")
                if spot is not None:
                    x, y, _ = spot
            out.append(Label(str(n["text"]), x, y, kind, priority=1.0 + i * 0.01, dot=kind == "place"))
        return out

    def _auto_labels(self) -> list[Label]:
        """Countries and seas named where the sheet shows them, once each is wide enough to hold its name."""
        if not self.spec.auto_labels:
            return []
        taken = {key_of(n["text"]) for n in self.spec.names}
        out = []
        w, h = self.sheet.width, self.sheet.height
        for c in self.countries:
            x, y = self.px(*c["label"])
            if not (0 <= x <= w and 0 <= y <= h) or key_of(c["name"]) in taken:
                continue
            out.append(Label(c["name"], x, y, "country", priority=3.0 - min(1.0, c["width"] / 4000), extent=c["width"]))
        seas = ne.index().get("seas", [])
        marine = self.layers.get("marine50") or project_rings(self.sheet, ne.layer("marine50"))
        self.layers["marine50"] = marine
        for fid in sorted(set(int(k) for k in marine.key)):
            s = seas[fid]
            if s["kind"] in ("river", "reef") or key_of(s["name"]) in taken:
                continue
            kind = "ocean" if s["kind"] == "ocean" else "sea"
            spot = self._sea_spot([fid], ocean=kind == "ocean")
            if spot is None:
                continue
            x, y, extent = spot
            out.append(Label(s["name"], x, y, kind, priority=(2.0 if kind == "ocean" else 4.0) + s["rank"] * 0.01, extent=extent))
        return out

    def _sea_spot(self, features: Sequence[int], ocean: bool = False) -> tuple[float, float, float] | None:
        """Where a sea's name sits on the sheet: the point of its visible water farthest from any shore, edge, or story route, and the width it has there.

        The route only steers the spot; the width is the water's own, since
        a story route is a thin line the layout already keeps names off. An
        ocean is measured on all open water: Natural Earth cuts named seas
        (the Sargasso) out of its ocean, and the ocean's name may run across
        them, but it still sits over the ocean's own water.
        """
        marine = self.layers.get("marine50") or project_rings(self.sheet, ne.layer("marine50"))
        self.layers["marine50"] = marine
        k = 8.0
        w, h = int(math.ceil(self.sheet.width / k)), int(math.ceil(self.sheet.height / k))
        own = np.zeros((h, w), np.uint8)
        idx = np.nonzero(np.isin(marine.key, list(features)))[0]
        if len(idx) == 0:
            return None
        marine.fill(own, idx, lambda p: np.round((p / k - 0.5) * SUB).astype(np.int32), 255)
        land = self._land_mask(k)
        own[land > 0] = 0
        own[0, :] = own[-1, :] = 0
        own[:, 0] = own[:, -1] = 0
        if not own.any():
            return None
        open_water = own.copy()
        if ocean:
            open_water = np.where(land > 0, 0, 255).astype(np.uint8)
            open_water[0, :] = open_water[-1, :] = 0
            open_water[:, 0] = open_water[:, -1] = 0
        water = cv2.distanceTransform(open_water, cv2.DIST_L2, cv2.DIST_MASK_PRECISE)
        dist = water
        if self.avoid:
            cv2.polylines(open_water, [np.round((line / k - 0.5) * SUB).astype(np.int32) for line in self.avoid], False, 0, 3, cv2.LINE_8, 4)
            dist = cv2.distanceTransform(open_water, cv2.DIST_L2, cv2.DIST_MASK_PRECISE)
        dist = np.where(own > 0, dist, 0.0)
        score = np.minimum(dist, self._home_room(k, dist.shape))
        if float(score.max()) * k < 20:
            score = dist
        j, i = np.unravel_index(int(np.argmax(score)), score.shape)
        r = float(water[j, i]) * k
        if r < 20:
            return None
        return (i + 0.5) * k, (j + 0.5) * k, 2.4 * r

    def _home_room(self, k: float, shape: tuple[int, ...]) -> np.ndarray:
        """How far each cell of a `k`-pixel grid lies inside the zoom-1 frame's open band, zero outside it.

        A sea's name is placed for the wide view the story keeps coming back
        to: the widest water of the whole sheet can lie in the padding below
        that frame, where the name is never seen, so a spot is scored by the
        lesser of its distance to shore and its distance to the frame's edge
        (a vertical frame's platform bands count as edge). A sea with no room
        in that frame keeps the widest water of the sheet.
        """
        W, H = self.spec.size
        cx, cy, _ = self.home
        top, bottom = (0.12 * H, 0.78 * H) if H > W else (0.06 * H, 0.94 * H)
        x0, x1 = (cx - W / 2 + 0.04 * W) / k, (cx + W / 2 - 0.04 * W) / k
        y0, y1 = (cy - H / 2 + top) / k, (cy - H / 2 + bottom) / k
        i = np.arange(shape[1], dtype=np.float32) + 0.5
        j = np.arange(shape[0], dtype=np.float32) + 0.5
        across = np.minimum(i - x0, x1 - i)
        down = np.minimum(j - y0, y1 - j)
        return np.maximum(0.0, np.minimum(down[:, None], across[None, :]))

    def _land_mask(self, k: float) -> np.ndarray:
        """The sheet's land at `1/k` of its pixels, from the 1:50m coast, made once."""
        cache = self.__dict__.setdefault("_land_masks", {})
        if k in cache:
            return cache[k]
        w, h = int(math.ceil(self.sheet.width / k)), int(math.ceil(self.sheet.height / k))
        land = np.zeros((h, w), np.uint8)
        rings = self.layers["land50"]
        if len(rings.key):
            rings.fill(land, np.arange(len(rings.key)), lambda p: np.round((p / k - 0.5) * SUB).astype(np.int32), 255)
        cache[k] = land
        return land

    def _place_rose(self) -> tuple[np.ndarray, float, float, float] | None:
        """The compass rose at the corner of the zoom-1 frame with the most open water around it, turned to true north there.

        Returns the sprite, its center in world pixels, and its scale (world
        pixels per sprite pixel). A vertical frame keeps it out of the bands
        its platform covers.
        """
        W, H = self.spec.size
        r = 0.085 * min(W, H)
        cx, cy, _ = self.home
        top, bottom = (0.13 * H, 0.76 * H) if H > W else (0.08 * H, 0.92 * H)
        side = 64 + r * 1.25
        xs = (side, W - side)
        ys = (top + r * 1.45, bottom - r * 1.2)
        k = 8.0
        land = self._land_mask(k)
        best = None
        for sy in ys:
            for sx in xs:
                wx, wy = cx + sx - W / 2, cy + sy - H / 2
                i, j = int(wx / k), int(wy / k)
                rr = int(math.ceil(r * 1.3 / k))
                patch = land[max(0, j - rr) : j + rr + 1, max(0, i - rr) : i + rr + 1]
                water = 1.0 - (float(patch.mean()) / 255.0 if patch.size else 1.0)
                score = water + (0.05 if sy == ys[1] else 0.0)
                if best is None or score > best[0]:
                    best = (score, wx, wy)
        if best is None or best[0] < 0.55:
            return None
        _, wx, wy = best
        lon, lat = self.sheet.to_lonlat(wx, wy)
        turn = self.sheet.north(float(lon), float(lat))
        base = compass_rose(int(round(r * 2)))
        if abs(turn) > 0.3:
            h, w = base.shape[:2]
            M = cv2.getRotationMatrix2D(((w - 1) / 2, (h - 1) / 2), turn, 1.0)
            base = cv2.warpAffine(base, M, (w, h), flags=cv2.INTER_LINEAR, borderValue=0)
        return base, wx, wy, 0.5

    def draw(self, canvas: np.ndarray, view: tuple[float, float, float], ink: Sequence[float], paper: Sequence[float]) -> None:
        """Paint the sheet as `view` (cx, cy, zoom) sees it: the engraving, the compass rose, then the names."""
        H, W = canvas.shape[:2]
        cov = self.engraver.coverage(view, (W, H))
        lut = np.empty((256, 1, 3), np.uint8)
        t = np.arange(256, dtype=np.float32)[:, None] / 255.0
        lut[:, 0, :] = np.clip(np.asarray(paper, np.float32) * (1 - t) + np.asarray(ink, np.float32) * t + 0.5, 0, 255).astype(np.uint8)
        rgb = cv2.LUT(cv2.merge([cov, cov, cov]), lut)
        np.copyto(canvas, rgb, casting="unsafe")
        cx, cy, zoom = view
        if self.rose is not None:
            sprite, x, y, scale = self.rose
            factor = scale * zoom
            h, w = sprite.shape[:2]
            sx, sy = (x - cx) * zoom + W / 2, (y - cy) * zoom + H / 2
            if sx + w * factor / 2 > 0 and sx - w * factor / 2 < W and sy + h * factor / 2 > 0 and sy - h * factor / 2 < H and factor > 0.05:
                spr = scaled(sprite, factor) if factor * max(w, h) < 4000 else None
                if spr is not None:
                    blit(canvas, spr, sx - spr.shape[1] / 2, sy - spr.shape[0] / 2, ink, paper, 0.92)
        draw_labels(canvas, self.labels, view, ink, paper)


def key_of(name: str) -> str:
    """A name folded as Natural Earth's lookups fold it."""
    return ne.key(name)
