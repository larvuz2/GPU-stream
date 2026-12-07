# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The stage's world for the story styles: settings as parallax layers, the props that stand in them, and weather.

**Settings.** [`build`] makes a setting (city, village, forest, mountains,
sea, desert, field, castle, room, space, snow) at a time of day (dawn, day,
dusk, night) from a seed: the same seed gives the same place, another seed
another street of the same town. A setting is a sky and five layers, from
the far hills to the ground the actors walk on, plus an optional front
layer passing before them; each is a list of `stagecraft.Cut`s with a
material per cut and a depth. Big things (mountains, a skyline) are sized
from the height of the sky above the ground, things people use (doors,
fences, furniture) from the height of a person, so a setting composes in a
tall frame and a wide one alike.

**Depth.** A layer's depth is its parallax factor: the ground moves with
the stage (1.0), the far hills a quarter as much, the sky not at all, and
a camera's zoom reaches a layer in the same proportion. A layer at depth
`k` sits on the screen at `(x - (k cx + (1 - k) W / 2)) z_k + W / 2` with
`z_k = 1 + k (zoom - 1)`, so the stage under the camera's center stays
under it and nearer layers slide farther past. Each layer is made just
wide enough for the camera's travel across the stage at the closest zoom
it will use ([`spans`]), so no edge of the world is ever seen.

**Two looks.** [`Backdrop`] renders each layer once, either as cut paper
(`stagecraft.paint_paper`: torn edges on land and water, the soft shadow a
layer casts on the one behind it, grain) colored by the time of day, or as
silhouettes (`stagecraft.paint_silhouette`) whose tone grows lighter with
distance toward the glow of the horizon, with windows, lamps, and fires
lit at dusk and night. Colors in the paper look are papers of the palette,
hazed toward the horizon with distance and toward deep blue at night, so
every time of day stays within the palette. Rendered layers are cached, and
a frame composites only the rows of each layer it covers: rows a layer
fills completely are copied rather than blended, and rows a nearer layer
covers across the whole frame are skipped, which keeps a moving camera
cheap.

**What is painted.** The sky is at depth 0, so it never moves: it is
painted the size of the frame. The layers are painted down to [`FLOOR`]
frame heights (the front layer a little more, since it slides farthest),
which covers every view that keeps the stage's floor in the frame and a
camera's shake beyond it; painting the hills' feet far below the frame
would only cost memory, since a stage's view never looks under its floor.

**Props.** [`PROPS`] are the stock cut-outs a scene places by name (tree,
house, boat, cart, crown, sword, lamp, table, chair, door, car, phone,
book, bag, letter, key, chest, bridge, tower, and more), each a function of
a seed returning cuts standing on the origin, one unit an adult's height;
settings are built from the same pieces. [`prop_cuts`] places one, and
[`picture_cuts`] turns a picture's alpha into a cut so a picture can stand
on the stage as paper or as a silhouette.

**Weather.** [`Weather`] is paper bits drawn per frame from the frame
number alone (rain, snow, leaves, stars, fireflies), so any frame renders
on its own.
"""

from __future__ import annotations

import math
from dataclasses import dataclass, field
from typing import Callable, Sequence

import cv2
import numpy as np

from . import core
from .stagecraft import (
    PAPER,
    ROLES,
    Cut,
    PaperLight,
    Piece,
    capsule,
    ellipse,
    paint_paper,
    paint_silhouette,
    place_cuts,
    poly,
    rect,
    rough,
    rounded,
    smooth_poly,
)

SETTINGS = ("city", "village", "forest", "mountains", "sea", "desert", "field", "castle", "room", "space", "snow")
TIMES = ("dawn", "day", "dusk", "night")
ALIASES = {"coast": "sea", "beach": "sea", "harbor": "sea", "countryside": "field", "farm": "field", "meadow": "field",
           "town": "village", "woods": "forest", "interior": "room", "house": "room", "winter": "snow", "palace": "castle",
           "morning": "dawn", "evening": "dusk", "noon": "day", "sunset": "dusk", "sunrise": "dawn", "midnight": "night"}
"""Other words a scene may use for a setting or a time, and the ones they mean."""

DEPTHS = {"sky": 0.0, "far": 0.22, "middle": 0.48, "near": 0.78, "ground": 1.0, "front": 1.22}
"""The parallax factor of each layer."""

LIT = ("window", "lamp", "flame", "star", "glow")
"""Materials that give light: lit at dusk and night in both looks."""

FLOOR = 1.2
"""How far down, in frame heights from the top, the layers are painted; the front layer goes [`FRONT_FLOOR`]."""
FRONT_FLOOR = 1.3
FRONT_BASE = 0.05
"""How far above the frame's bottom the front layer's rocks and fences stand, in person heights at full size.

A piece whose foot runs off the bottom of the wide shot shows only its
top as an anonymous hump; standing clear of the edge, its whole shape
shows there, and as the camera pushes in it slides out of the frame top
last, the part that says what it is.
"""
FRONT_READ = 0.36
"""The share of the front layer's height that must be in the frame for its pieces to read, where [`FRONT_READS`] names none.

A fence reads by its pickets' points and top rail, and grass by its
blades' tips, so their upper third is enough.
"""
FRONT_READS = {"sea": 0.8}
"""The share for settings whose front pieces need more of themselves in the frame: a rock reads only by most of its outline, its crown alone a hump."""
SKY_MARGIN = 8
"""Pixels the sky is painted past each edge of the frame."""
TALL = 0.75
"""How far, in person heights, what stands on a layer's land rises before the sun or moon keeps out from behind it ([`sky_body`]).

A lighthouse, a house, a tree, or a tower rises farther; a boat, a rock, a
bush, or a fence does not, and a low sun may set behind them as it sets
into the land itself.
"""


# ------------------------------------------------------------------ props


def _cut(points: np.ndarray, material: str, seed: int, edge: str = "cut", amp: float = 0.004, wavelength: float = 0.08, **kw) -> Cut:
    """A prop's cut, its outline given a waver in adult heights (`amp`, `wavelength`)."""
    if edge != "clean":
        points = rough(points, amp, seed, wavelength)
    return Cut(points.astype(np.float32), material, edge, **kw)


def crown_blob(cx: float, cy: float, w: float, h: float, rng: np.random.Generator, lobes: int = 6) -> np.ndarray:
    """A tree's leafy crown: a soft outline bulging into a few lobes."""
    pts = []
    n = lobes * 4
    phase = rng.uniform(0, 2 * np.pi)
    for i in range(n):
        a = 2 * np.pi * i / n
        bump = 1.0 + 0.09 * math.cos(lobes * a + phase) + 0.03 * rng.uniform(-1, 1)
        pts.append((cx + math.cos(a) * w / 2 * bump, cy + math.sin(a) * h / 2 * bump))
    return smooth_poly(pts, 3)


def tree(seed: int = 0, kind: str = "round", height: float = 2.2, snow: bool = False) -> list[Cut]:
    """A tree: round, pine, poplar, palm, bare, or a cactus; `snow` lays snow on it."""
    r = core.rng(seed)
    h = height * r.uniform(0.9, 1.1)
    out: list[Cut] = []
    if kind == "pine":
        out.append(_cut(poly((-0.05 * h / 2.2, 0), (0.05 * h / 2.2, 0), (0.035 * h / 2.2, 0.3 * h), (-0.035 * h / 2.2, 0.3 * h)), "umber", seed))
        tiers = 4
        for i in range(tiers):
            y0 = 0.15 * h + i * 0.2 * h
            w = (0.62 - i * 0.12) * h * 0.55
            tip = y0 + 0.38 * h
            pts = smooth_poly([(-w, y0), (-w * 0.1, y0 - 0.025 * h), (w, y0), (w * 0.3, y0 + 0.16 * h), (0.0, tip), (-w * 0.3, y0 + 0.16 * h)], 3)
            out.append(_cut(pts, "moss", seed + i))
            if snow:
                out.append(_cut(smooth_poly([(-w * 0.45, y0 + 0.17 * h), (0.0, tip), (w * 0.45, y0 + 0.17 * h), (0.0, y0 + 0.2 * h)], 3), "white", seed + 40 + i, shadow=False))
        return out
    if kind == "cactus":
        g = "moss"
        out.append(_cut(rounded(-0.07 * h, 0, 0.07 * h, 0.85 * h, 0.07 * h), g, seed))
        for side, y, up in ((-1, 0.32, 0.6), (1, 0.45, 0.72)):
            out.append(_cut(rounded(min(0, side * 0.24 * h), y * h - 0.05 * h, max(0, side * 0.24 * h), y * h + 0.05 * h, 0.05 * h), g, seed + 3))
            out.append(_cut(rounded(side * 0.24 * h - 0.05 * h, y * h - 0.04 * h, side * 0.24 * h + 0.05 * h, up * h, 0.05 * h), g, seed + 4))
        return out
    trunk_w = 0.06 * h / 2.2
    if kind == "palm":
        bend = r.uniform(0.15, 0.3) * h * (1 if r.uniform() < 0.5 else -1)
        spine = [(0, 0), (bend * 0.2, 0.35 * h), (bend * 0.6, 0.65 * h), (bend, 0.9 * h)]
        left = [(x - trunk_w * (1.1 - i * 0.2), y) for i, (x, y) in enumerate(spine)]
        right = [(x + trunk_w * (1.1 - i * 0.2), y) for i, (x, y) in enumerate(spine)]
        out.append(_cut(smooth_poly(left + right[::-1], 4, closed=True), "umber", seed))
        top = spine[-1]
        for i in range(7):
            a = math.radians(-20 + i * 36 + r.uniform(-8, 8))
            length = 0.45 * h * r.uniform(0.8, 1.1)
            tip = (top[0] + math.cos(a) * length, top[1] + math.sin(a) * length * 0.6 - 0.12 * h * abs(math.cos(a)))
            mid = (top[0] + math.cos(a) * length * 0.5, top[1] + math.sin(a) * length * 0.45 + 0.05 * h)
            frond = smooth_poly([top, (mid[0] - 0.04 * h * math.sin(a), mid[1] + 0.05 * h), tip, (mid[0] + 0.03 * h * math.sin(a), mid[1] - 0.02 * h)], 4)
            out.append(_cut(frond, "leaf" if i % 2 else "moss", seed + 10 + i))
        return out
    out.append(_cut(smooth_poly([(-trunk_w * 1.4, 0), (trunk_w * 1.4, 0), (trunk_w, 0.25 * h), (trunk_w * 0.8, 0.55 * h),
                                 (-trunk_w * 0.8, 0.55 * h), (-trunk_w, 0.25 * h)], 3), "umber", seed))
    if kind == "bare":
        for i in range(5):
            a = math.radians(50 + i * 20 + r.uniform(-6, 6))
            base = (0.0, (0.35 + 0.07 * i) * h)
            tip = (math.cos(a) * 0.32 * h * (1 if i % 2 else -1), base[1] + math.sin(a) * 0.32 * h)
            out.append(_cut(capsule(base, tip, trunk_w * 0.55, trunk_w * 0.2, 4), "umber", seed + 20 + i))
        return out
    if kind == "poplar":
        out.append(_cut(crown_blob(0, 0.6 * h, 0.36 * h, 0.85 * h, r, 5), "moss", seed + 1))
        out.append(_cut(crown_blob(0.03 * h, 0.66 * h, 0.24 * h, 0.66 * h, r, 4), "leaf", seed + 2, shadow=False))
        return out
    w = 0.78 * h * r.uniform(0.85, 1.1)
    out.append(_cut(crown_blob(-0.04 * h, 0.62 * h, w, 0.6 * h, r), "moss", seed + 1))
    out.append(_cut(crown_blob(0.04 * h, 0.7 * h, w * 0.78, 0.48 * h, r), "leaf", seed + 2))
    if snow:
        out.append(_cut(crown_blob(0.02 * h, 0.86 * h, w * 0.6, 0.2 * h, r, 4), "white", seed + 3, shadow=False))
    return out


def bush(seed: int = 0, width: float = 0.6) -> list[Cut]:
    """A low bush of two greens."""
    r = core.rng(seed)
    return [_cut(crown_blob(0, 0.16 * width / 0.6, width, 0.36 * width / 0.6, r, 5), "moss", seed),
            _cut(crown_blob(0.04 * width, 0.2 * width / 0.6, width * 0.7, 0.26 * width / 0.6, r, 4), "leaf", seed + 1, shadow=False)]


def house(seed: int = 0, width: float = 1.5, height: float = 1.4, wall: str | None = None, roof: str | None = None,
          snow: bool = False, floors: int = 1) -> list[Cut]:
    """A house: walls, a pitched roof, a door, lit windows, and a chimney."""
    r = core.rng(seed)
    wall = wall or ("cream", "rose", "ochre", "white", "sky")[int(r.integers(5))]
    roof = roof or ("terracotta", "deep-blue", "umber", "charcoal", "moss")[int(r.integers(5))]
    w, h = width / 2, height
    out = [_cut(rect(-w, 0, w, h), wall, seed)]
    peak = h + width * r.uniform(0.35, 0.5)
    out.append(_cut(poly((-w - 0.08, h - 0.02), (w + 0.08, h - 0.02), (w * 0.15, peak), (-w * 0.15, peak)), roof, seed + 1))
    out.insert(0, _cut(rect(w * 0.35, h, w * 0.6, peak - 0.05), "charcoal" if roof != "charcoal" else "umber", seed + 2))
    if snow:
        out.append(_cut(poly((-w - 0.1, h + 0.02), (w + 0.1, h + 0.02), (w * 0.15, peak + 0.03), (-w * 0.15, peak + 0.03), (-w * 0.4, peak - 0.1)), "white", seed + 3, shadow=False))
    door_x = r.uniform(-w * 0.5, w * 0.5)
    out.append(_cut(rounded(door_x - 0.17, 0, door_x + 0.17, 0.62, 0.05), "umber", seed + 4))
    out.append(Cut(ellipse(door_x + 0.1, 0.32, 0.02, 0.02, 8), "ochre", "clean", False))
    rows = max(1, floors)
    for fl in range(rows):
        y = 0.78 + fl * (h - 0.6) / max(1, rows)
        for wx in (-w * 0.62, w * 0.62):
            if abs(wx - door_x) < 0.36 and fl == 0:
                continue
            out.append(_cut(rect(wx - 0.13, min(y, h - 0.4), wx + 0.13, min(y, h - 0.4) + 0.26), "window", seed + 5, amp=0.002))
            out.append(Cut(rect(wx - 0.008, min(y, h - 0.4), wx + 0.008, min(y, h - 0.4) + 0.26), "frame", "clean", False))
    return out


def tower(seed: int = 0, height: float = 3.2, stone: str = "stone", roof: str = "deep-blue") -> list[Cut]:
    """A round stone tower: battlements, a pointed roof, a flag, slit windows."""
    w = 0.42
    out = [_cut(rect(-w, 0, w, height), stone, seed)]
    for i in range(4):
        x = -w + i * (2 * w / 3.5)
        out.append(_cut(rect(x, height, x + 0.15, height + 0.15), stone, seed + 10 + i, shadow=False))
    out.append(_cut(poly((-w - 0.06, height + 0.12), (w + 0.06, height + 0.12), (0.0, height + 1.0)), roof, seed + 1))
    out.append(_cut(capsule((0.0, height + 0.95), (0.0, height + 1.35), 0.012, 0.012, 3), "charcoal", seed + 2))
    out.append(_cut(poly((0.0, height + 1.34), (0.32, height + 1.26), (0.0, height + 1.16)), "terracotta", seed + 3))
    for y in (0.35, 0.55):
        out.append(Cut(rounded(-0.04, height * y, 0.04, height * y + 0.24, 0.04), "window", "clean", False))
    return out


def castle(seed: int = 0, width: float = 6.0, height: float = 2.6) -> list[Cut]:
    """A castle: a curtain wall with battlements and a gate between towers, a keep behind."""
    out: list[Cut] = []
    keep_h = height * 1.55
    out.append(_cut(rect(-width * 0.18, 0, width * 0.18, keep_h), "stone", seed + 1))
    for i in range(6):
        x = -width * 0.18 + i * width * 0.36 / 5.5
        out.append(_cut(rect(x, keep_h, x + 0.16, keep_h + 0.16), "stone", seed + 30 + i, shadow=False))
    for x in (-width * 0.08, width * 0.08):
        out.append(Cut(rounded(x - 0.06, keep_h * 0.62, x + 0.06, keep_h * 0.62 + 0.32, 0.06), "window", "clean", False))
    out.append(_cut(rect(-width / 2, 0, width / 2, height), "stone", seed))
    n = int(width / 0.36)
    for i in range(n):
        x = -width / 2 + i * width / n
        out.append(_cut(rect(x, height, x + width / n * 0.55, height + 0.18), "stone", seed + 50 + i, shadow=False))
    out.append(_cut(smooth_poly([(-0.42, 0), (0.42, 0), (0.42, 0.9), (0.2, 1.18), (0, 1.24), (-0.2, 1.18), (-0.42, 0.9)], 3), "charcoal", seed + 2))
    for x in (-width / 2, width / 2):
        for c in tower(seed + int(x * 10), height * 1.45):
            out.append(Cut(c.points + np.array([x, 0], np.float32), c.material, c.edge, c.shadow))
    return out


def boat(seed: int = 0, length: float = 1.5, sail: str = "white") -> list[Cut]:
    """A small sailing boat: hull, mast, and a triangular sail."""
    L = length / 2
    hull = smooth_poly([(-L, 0.32), (L * 1.08, 0.36), (L * 0.75, 0.04), (-L * 0.7, 0.04)], 3)
    return [
        _cut(capsule((0.05, 0.3), (0.05, 1.5), 0.02, 0.016, 3), "umber", seed),
        _cut(poly((0.1, 0.42), (0.1, 1.45), (L * 0.95, 0.46)), sail, seed + 1),
        _cut(poly((0.0, 0.48), (0.0, 1.2), (-L * 0.75, 0.5)), "cream" if sail == "white" else "white", seed + 2),
        _cut(hull, "terracotta", seed + 3),
        Cut(rect(-L * 0.85, 0.24, L * 0.95, 0.28), "white", "clean", False),
    ]


def cart(seed: int = 0) -> list[Cut]:
    """A wooden cart on two wheels."""
    out = [_cut(rounded(-0.6, 0.25, 0.5, 0.62, 0.03), "umber", seed),
           _cut(capsule((0.5, 0.4), (1.05, 0.34), 0.025, 0.02, 3), "umber", seed + 1),
           Cut(rect(-0.6, 0.48, 0.5, 0.52), "ochre", "clean", False)]
    for x in (-0.3, 0.25):
        out.append(_cut(ellipse(x, 0.23, 0.22, 0.22, 24), "charcoal", seed + 3, holes=(ellipse(x, 0.23, 0.16, 0.16, 20),)))
        out.append(Cut(ellipse(x, 0.23, 0.04, 0.04, 10), "ochre", "clean", False))
    return out


def car(seed: int = 0, color: str = "terracotta") -> list[Cut]:
    """A small rounded car."""
    body = smooth_poly([(-0.62, 0.12), (0.62, 0.12), (0.64, 0.3), (0.32, 0.36), (0.18, 0.56), (-0.32, 0.56), (-0.48, 0.36), (-0.64, 0.32)], 4)
    out = [_cut(body, color, seed),
           _cut(poly((-0.28, 0.38), (-0.04, 0.38), (-0.04, 0.52), (-0.26, 0.52)), "window", seed + 1, amp=0.002),
           _cut(poly((0.02, 0.38), (0.26, 0.38), (0.15, 0.52), (0.02, 0.52)), "window", seed + 2, amp=0.002),
           Cut(ellipse(0.6, 0.25, 0.04, 0.035, 10), "lamp", "clean", False)]
    for x in (-0.38, 0.38):
        out.append(_cut(ellipse(x, 0.12, 0.13, 0.13, 20), "charcoal", seed + 3))
        out.append(Cut(ellipse(x, 0.12, 0.05, 0.05, 10), "stone", "clean", False))
    return out


def lamp(seed: int = 0, height: float = 1.7) -> list[Cut]:
    """A street lamp: a post and a lantern that is lit at dusk and night."""
    return [
        _cut(capsule((0.0, 0.0), (0.0, height - 0.2), 0.03, 0.022, 3), "charcoal", seed),
        _cut(rect(-0.08, 0.0, 0.08, 0.05), "charcoal", seed + 1),
        _cut(poly((-0.1, height - 0.22), (0.1, height - 0.22), (0.13, height), (-0.13, height)), "lamp", seed + 2),
        _cut(poly((-0.16, height), (0.16, height), (0.0, height + 0.12)), "charcoal", seed + 3),
    ]


def table(seed: int = 0) -> list[Cut]:
    """A wooden table."""
    return [_cut(rect(-0.4, 0.0, -0.34, 0.38), "umber", seed), _cut(rect(0.34, 0.0, 0.4, 0.38), "umber", seed + 1),
            _cut(rounded(-0.48, 0.36, 0.48, 0.43, 0.015), "ochre", seed + 2)]


def chair(seed: int = 0) -> list[Cut]:
    """A wooden chair facing right, its seat at a sitting person's height."""
    return [_cut(rect(-0.16, 0.0, -0.12, 0.62), "umber", seed), _cut(rect(0.12, 0.0, 0.16, 0.25), "umber", seed + 1),
            _cut(rounded(-0.18, 0.22, 0.2, 0.27, 0.01), "ochre", seed + 2),
            _cut(rounded(-0.18, 0.45, -0.1, 0.6, 0.02), "ochre", seed + 3)]


def bench(seed: int = 0) -> list[Cut]:
    """A long bench."""
    return [_cut(rect(-0.6, 0.0, -0.54, 0.25), "umber", seed), _cut(rect(0.54, 0.0, 0.6, 0.25), "umber", seed + 1),
            _cut(rounded(-0.7, 0.22, 0.7, 0.28, 0.015), "ochre", seed + 2), _cut(rounded(-0.7, 0.38, 0.7, 0.44, 0.015), "ochre", seed + 3),
            _cut(rect(-0.66, 0.26, -0.6, 0.42), "umber", seed + 4)]


def bed(seed: int = 0) -> list[Cut]:
    """A bed with a quilt and a pillow."""
    return [_cut(rect(-0.75, 0.0, -0.68, 0.55), "umber", seed), _cut(rect(0.68, 0.0, 0.75, 0.38), "umber", seed + 1),
            _cut(rounded(-0.7, 0.18, 0.72, 0.34, 0.03), "white", seed + 2),
            _cut(rounded(-0.2, 0.22, 0.74, 0.38, 0.05), "rose", seed + 3),
            _cut(rounded(-0.66, 0.32, -0.32, 0.42, 0.05), "cream", seed + 4)]


def door(seed: int = 0, color: str = "umber") -> list[Cut]:
    """A standing door in its frame."""
    return [_cut(rect(-0.34, 0.0, 0.34, 1.22), "charcoal", seed),
            _cut(rounded(-0.28, 0.0, 0.28, 1.16, 0.02), color, seed + 1),
            Cut(rect(-0.2, 0.62, 0.2, 1.04), mixed_role(color), "clean", False),
            Cut(rect(-0.2, 0.12, 0.2, 0.5), mixed_role(color), "clean", False),
            Cut(ellipse(0.2, 0.58, 0.025, 0.025, 10), "ochre", "clean", False)]


def mixed_role(color: str) -> str:
    """The panel tone of a piece: the darker paper beside its own."""
    return "charcoal" if color in ("umber", "terracotta", "deep-blue", "moss") else "umber"


def window(seed: int = 0) -> list[Cut]:
    """A window in a frame, with curtains."""
    return [_cut(rect(-0.36, 0.0, 0.36, 0.7), "white", seed), _cut(rect(-0.3, 0.06, 0.3, 0.64), "window", seed + 1, amp=0.002),
            Cut(rect(-0.012, 0.06, 0.012, 0.64), "white", "clean", False), Cut(rect(-0.3, 0.34, 0.3, 0.36), "white", "clean", False),
            _cut(poly((-0.42, 0.74), (-0.18, 0.74), (-0.3, 0.3), (-0.42, 0.02)), "rose", seed + 2),
            _cut(poly((0.42, 0.74), (0.18, 0.74), (0.3, 0.3), (0.42, 0.02)), "rose", seed + 3)]


def chest(seed: int = 0) -> list[Cut]:
    """A treasure chest with iron bands and a lock."""
    return [_cut(rounded(-0.3, 0.0, 0.3, 0.26, 0.02), "umber", seed),
            _cut(smooth_poly([(-0.31, 0.25), (0.31, 0.25), (0.28, 0.36), (0.0, 0.4), (-0.28, 0.36)], 3), "terracotta", seed + 1),
            Cut(rect(-0.2, 0.0, -0.16, 0.38), "charcoal", "clean", False), Cut(rect(0.16, 0.0, 0.2, 0.38), "charcoal", "clean", False),
            Cut(rounded(-0.05, 0.16, 0.05, 0.28, 0.015), "ochre", "clean", False)]


def crown(seed: int = 0) -> list[Cut]:
    """A gold crown with three jewels."""
    pts = [(-0.14, 0.0), (0.14, 0.0), (0.15, 0.13), (0.09, 0.07), (0.05, 0.16), (0.0, 0.08), (-0.05, 0.16), (-0.09, 0.07), (-0.15, 0.13)]
    return [_cut(poly(*pts), "ochre", seed, amp=0.002, wavelength=0.04)] + [
        Cut(ellipse(x, 0.04, 0.018, 0.018, 10), c, "clean", False) for x, c in ((-0.08, "terracotta"), (0.0, "sky"), (0.08, "terracotta"))]


def sword(seed: int = 0) -> list[Cut]:
    """A sword standing on its point."""
    return [_cut(poly((-0.02, 0.06), (0.0, 0.0), (0.02, 0.06), (0.02, 0.45), (-0.02, 0.45)), "white", seed, amp=0.0015, wavelength=0.04),
            _cut(rounded(-0.08, 0.45, 0.08, 0.48, 0.01), "ochre", seed + 1, amp=0.0015),
            _cut(rect(-0.014, 0.48, 0.014, 0.58), "umber", seed + 2, amp=0.0015),
            Cut(ellipse(0.0, 0.6, 0.025, 0.025, 10), "ochre", "clean", False)]


def key(seed: int = 0) -> list[Cut]:
    """An old key standing on its bit."""
    return [_cut(ellipse(0.0, 0.17, 0.05, 0.05, 18), "ochre", seed, amp=0.0015, holes=(ellipse(0.0, 0.17, 0.025, 0.025, 14),)),
            _cut(rect(-0.01, 0.0, 0.01, 0.13), "ochre", seed + 1, amp=0.0012), _cut(rect(0.0, 0.0, 0.04, 0.025), "ochre", seed + 2, amp=0.0012),
            _cut(rect(0.0, 0.04, 0.03, 0.06), "ochre", seed + 3, amp=0.0012)]


def letter(seed: int = 0) -> list[Cut]:
    """A sealed letter."""
    return [_cut(rect(-0.13, 0.0, 0.13, 0.17), "white", seed, amp=0.0015),
            Cut(poly((-0.13, 0.17), (0.0, 0.07), (0.13, 0.17)), "cream", "clean", False),
            Cut(ellipse(0.0, 0.08, 0.022, 0.022, 10), "terracotta", "clean", False)]


def book(seed: int = 0, color: str = "deep-blue") -> list[Cut]:
    """A closed book standing up."""
    return [_cut(rect(-0.1, 0.0, 0.1, 0.28), color, seed, amp=0.0015), Cut(rect(-0.1, 0.0, -0.075, 0.28), "charcoal", "clean", False),
            Cut(rect(-0.04, 0.17, 0.07, 0.21), "ochre", "clean", False)]


def phone(seed: int = 0) -> list[Cut]:
    """A phone with a lit screen."""
    return [_cut(rounded(-0.055, 0.0, 0.055, 0.2, 0.015), "charcoal", seed, amp=0.0012),
            Cut(rounded(-0.044, 0.02, 0.044, 0.18, 0.008), "window", "clean", False)]


def bag(seed: int = 0) -> list[Cut]:
    """A cloth bag tied at the neck."""
    return [_cut(smooth_poly([(-0.15, 0.0), (0.15, 0.0), (0.17, 0.12), (0.05, 0.24), (0.1, 0.3), (-0.1, 0.3), (-0.05, 0.24), (-0.17, 0.12)], 3), "ochre", seed),
            Cut(rect(-0.06, 0.23, 0.06, 0.255), "umber", "clean", False)]


def cup(seed: int = 0) -> list[Cut]:
    """A cup."""
    return [_cut(poly((-0.05, 0.0), (0.05, 0.0), (0.06, 0.1), (-0.06, 0.1)), "white", seed, amp=0.001),
            _cut(ellipse(0.075, 0.055, 0.025, 0.03, 12), "white", seed + 1, amp=0.001, holes=(ellipse(0.075, 0.055, 0.012, 0.016, 10),))]


def candle(seed: int = 0) -> list[Cut]:
    """A lit candle on a dish."""
    return [_cut(ellipse(0.0, 0.01, 0.08, 0.02, 14), "ochre", seed), _cut(rect(-0.025, 0.01, 0.025, 0.16), "white", seed + 1, amp=0.001),
            _cut(smooth_poly([(-0.018, 0.17), (0.0, 0.24), (0.018, 0.17), (0.0, 0.155)], 3), "flame", seed + 2, amp=0.001)]


def fire(seed: int = 0) -> list[Cut]:
    """A campfire: crossed logs and two tongues of flame."""
    return [_cut(capsule((-0.3, 0.03), (0.28, 0.1), 0.04, 0.04, 4), "umber", seed),
            _cut(capsule((0.3, 0.03), (-0.26, 0.1), 0.04, 0.04, 4), "umber", seed + 1),
            _cut(smooth_poly([(-0.2, 0.06), (-0.14, 0.3), (-0.04, 0.24), (0.0, 0.48), (0.08, 0.26), (0.16, 0.32), (0.2, 0.06)], 3), "flame", seed + 2),
            _cut(smooth_poly([(-0.1, 0.07), (-0.02, 0.26), (0.04, 0.18), (0.1, 0.07)], 3), "glow", seed + 3, shadow=False)]


LIGHTER: dict[str, str] = {"stone": "cream", "umber": "terracotta", "terracotta": "rose", "charcoal": "stone", "moss": "leaf", "deep-blue": "sky"}
"""The lighter paper a rock's lit top is cut from, by the rock's own paper; any other paper takes cream."""


def _above(points: np.ndarray, a: tuple[float, float], b: tuple[float, float]) -> np.ndarray:
    """The part of a polygon above the line from `a` to `b` (y up, `a` left of `b`), clipped against that one half-plane."""
    p = np.asarray(points, np.float32)
    q = np.roll(p, -1, axis=0)
    side = (b[0] - a[0]) * (p[:, 1] - a[1]) - (b[1] - a[1]) * (p[:, 0] - a[0])
    nxt = np.roll(side, -1)
    out = []
    for i in range(len(p)):
        if side[i] >= 0:
            out.append(p[i])
        if (side[i] >= 0) != (nxt[i] >= 0):
            out.append(p[i] + (q[i] - p[i]) * (side[i] / (side[i] - nxt[i])))
    return np.asarray(out, np.float32)


def rock(seed: int = 0, size: float = 0.35, color: str = "stone") -> list[Cut]:
    """A boulder: an angular outline on a flat foot, its top cut from a lighter paper where the light falls and its far side shaded.

    The facets are what make a low mound read as stone rather than a heap
    of earth, in a prop on the stage and at the edge of the frame alike.
    """
    r = core.rng(seed)
    pts = [(math.cos(a) * size * r.uniform(0.78, 1.0), math.sin(a) * size * 0.74 * r.uniform(0.8, 1.15)) for a in np.linspace(0, np.pi, 6)]
    outline = smooth_poly(pts, 3, closed=False)
    top = float(outline[:, 1].max())
    lit = _above(outline, (-size * 1.2, top * r.uniform(0.46, 0.58)), (size * 1.2, top * r.uniform(0.62, 0.74)))
    lean = r.uniform(-0.08, 0.08) * size
    side = _above(outline, (size * 0.25 + lean, top * 1.3), (size * 0.75 + lean, -top * 0.1))
    return [_cut(outline, color, seed), Cut(side, color, "cut", False, 0.28), Cut(lit, LIGHTER.get(color, "cream"), "cut", False)]


def flower(seed: int = 0, color: str = "rose") -> list[Cut]:
    """A flower on its stem."""
    out = [_cut(capsule((0.0, 0.0), (0.02, 0.24), 0.008, 0.006, 3), "moss", seed, amp=0.001),
           _cut(smooth_poly([(0.0, 0.08), (0.08, 0.13), (0.1, 0.1), (0.02, 0.07)], 3), "leaf", seed + 1, amp=0.001)]
    for i in range(5):
        a = 2 * np.pi * i / 5
        out.append(_cut(ellipse(0.02 + math.cos(a) * 0.03, 0.26 + math.sin(a) * 0.03, 0.025, 0.025, 10), color, seed + 2 + i, amp=0.001, shadow=False))
    out.append(Cut(ellipse(0.02, 0.26, 0.018, 0.018, 10), "ochre", "clean", False))
    return out


def sign(seed: int = 0) -> list[Cut]:
    """A wooden signpost with two arms."""
    return [_cut(rect(-0.03, 0.0, 0.03, 1.0), "umber", seed),
            _cut(poly((-0.3, 0.8), (0.3, 0.8), (0.38, 0.88), (0.3, 0.96), (-0.3, 0.96)), "ochre", seed + 1),
            _cut(poly((0.28, 0.58), (-0.28, 0.58), (-0.36, 0.66), (-0.28, 0.74), (0.28, 0.74)), "ochre", seed + 2)]


def fence(seed: int = 0, length: float = 2.0) -> list[Cut]:
    """A wooden picket fence."""
    out = [_cut(rect(-length / 2, 0.18, length / 2, 0.23), "cream", seed), _cut(rect(-length / 2, 0.34, length / 2, 0.39), "cream", seed + 1)]
    n = max(2, int(length / 0.2))
    for i in range(n + 1):
        x = -length / 2 + i * length / n
        out.append(_cut(poly((x - 0.035, 0.0), (x + 0.035, 0.0), (x + 0.035, 0.44), (x, 0.5), (x - 0.035, 0.44)), "white", seed + 2 + i, shadow=False))
    return out


def well(seed: int = 0) -> list[Cut]:
    """A stone well with a little roof."""
    return [_cut(rect(-0.05, 0.3, -0.02, 0.85), "umber", seed), _cut(rect(0.02 + 0.3, 0.3, 0.05 + 0.3, 0.85), "umber", seed + 1),
            _cut(poly((-0.15, 0.82), (0.5, 0.82), (0.17, 1.05)), "terracotta", seed + 2),
            _cut(rounded(-0.2, 0.0, 0.55, 0.38, 0.03), "stone", seed + 3), Cut(rect(-0.2, 0.3, 0.55, 0.34), "charcoal", "clean", False)]


def tent(seed: int = 0) -> list[Cut]:
    """A canvas tent with its flap open."""
    return [_cut(poly((-0.8, 0.0), (0.8, 0.0), (0.0, 1.1)), "cream", seed), _cut(poly((-0.18, 0.0), (0.18, 0.0), (0.0, 0.7)), "charcoal", seed + 1),
            _cut(poly((0.0, 0.7), (0.18, 0.0), (0.4, 0.0)), "ochre", seed + 2)]


def ladder(seed: int = 0) -> list[Cut]:
    """A wooden ladder."""
    out = [_cut(rect(-0.22, 0.0, -0.17, 1.5), "umber", seed), _cut(rect(0.17, 0.0, 0.22, 1.5), "umber", seed + 1)]
    for i in range(6):
        y = 0.18 + i * 0.24
        out.append(Cut(rect(-0.18, y, 0.18, y + 0.04), "ochre", "clean", False))
    return out


def flag(seed: int = 0, color: str = "terracotta") -> list[Cut]:
    """A flag on a pole."""
    return [_cut(capsule((0.0, 0.0), (0.0, 1.7), 0.02, 0.016, 3), "charcoal", seed),
            _cut(smooth_poly([(0.02, 1.65), (0.35, 1.62), (0.6, 1.66), (0.58, 1.38), (0.3, 1.36), (0.02, 1.4)], 3), color, seed + 1)]


def bridge(seed: int = 0, length: float = 3.2) -> list[Cut]:
    """An arched stone bridge."""
    L = length / 2
    outer = smooth_poly([(-L, 0.0), (-L * 0.6, 0.42), (0.0, 0.62), (L * 0.6, 0.42), (L, 0.0), (L * 0.55, 0.0), (L * 0.3, 0.26), (0.0, 0.34),
                         (-L * 0.3, 0.26), (-L * 0.55, 0.0)], 4)
    return [_cut(outer, "stone", seed),
            _cut(smooth_poly([(-L * 0.95, 0.06), (-L * 0.6, 0.48), (0.0, 0.68), (L * 0.6, 0.48), (L * 0.95, 0.06), (L * 0.6, 0.4), (0.0, 0.6), (-L * 0.6, 0.4)], 4),
                 "umber", seed + 1, shadow=False)]


def windmill(seed: int = 0) -> list[Cut]:
    """A windmill with four sails."""
    out = [_cut(poly((-0.4, 0.0), (0.4, 0.0), (0.24, 1.8), (-0.24, 1.8)), "white", seed), _cut(poly((-0.32, 1.78), (0.32, 1.78), (0.0, 2.12)), "terracotta", seed + 1),
           _cut(rounded(-0.12, 0.0, 0.12, 0.42, 0.06), "umber", seed + 2)]
    hub = (0.0, 1.7)
    for i in range(4):
        a = math.radians(30 + 90 * i)
        tip = (hub[0] + math.cos(a) * 1.1, hub[1] + math.sin(a) * 1.1)
        side = (math.cos(a + 1.57) * 0.16, math.sin(a + 1.57) * 0.16)
        out.append(_cut(poly((hub[0] + math.cos(a) * 0.15, hub[1] + math.sin(a) * 0.15), tip, (tip[0] + side[0], tip[1] + side[1]),
                             (hub[0] + math.cos(a) * 0.25 + side[0], hub[1] + math.sin(a) * 0.25 + side[1])), "cream", seed + 3 + i))
    out.append(Cut(ellipse(hub[0], hub[1], 0.06, 0.06, 10), "charcoal", "clean", False))
    return out


def lighthouse(seed: int = 0) -> list[Cut]:
    """A striped lighthouse with a lit lamp room."""
    out = [_cut(poly((-0.42, 0.0), (0.42, 0.0), (0.26, 2.6), (-0.26, 2.6)), "white", seed)]
    for i in range(3):
        y0 = 0.35 + i * 0.75
        t0, t1 = y0 / 2.6, (y0 + 0.36) / 2.6
        out.append(Cut(poly((-0.42 + 0.16 * t0, y0), (0.42 - 0.16 * t0, y0), (0.42 - 0.16 * t1, y0 + 0.36), (-0.42 + 0.16 * t1, y0 + 0.36)), "terracotta", "clean", False))
    out.append(_cut(rect(-0.3, 2.58, 0.3, 2.66), "charcoal", seed + 1))
    out.append(_cut(rect(-0.2, 2.66, 0.2, 2.98), "lamp", seed + 2))
    out.append(_cut(poly((-0.28, 2.96), (0.28, 2.96), (0.0, 3.3)), "charcoal", seed + 3))
    return out


def cloud(seed: int = 0, width: float = 1.6) -> list[Cut]:
    """A paper cloud of a few puffs."""
    r = core.rng(seed)
    pts = []
    n = 5
    for i in range(n):
        x = -width / 2 + (i + 0.5) * width / n
        rr = width / n * r.uniform(0.7, 1.05) * (1.25 if 0 < i < n - 1 else 0.9)
        pts.append((x, rr * 0.6, rr))
    out_pts = [(-width / 2 - 0.05, 0.0)]
    for x, y, rr in pts:
        out_pts += [(x - rr * 0.5, y + rr * 0.55), (x, y + rr * 0.8), (x + rr * 0.5, y + rr * 0.55)]
    out_pts += [(width / 2 + 0.05, 0.0)]
    return [_cut(smooth_poly(out_pts, 4), "white", seed, edge="torn", amp=0.012, wavelength=0.2)]


PROPS: dict[str, Callable[..., list[Cut]]] = {
    "tree": lambda seed=0: tree(seed, "round", 2.2), "pine": lambda seed=0: tree(seed, "pine", 2.6),
    "palm": lambda seed=0: tree(seed, "palm", 2.4), "poplar": lambda seed=0: tree(seed, "poplar", 2.6),
    "bare-tree": lambda seed=0: tree(seed, "bare", 2.2), "cactus": lambda seed=0: tree(seed, "cactus", 1.3),
    "bush": bush, "house": house, "tower": tower, "castle": castle, "boat": boat, "cart": cart, "car": car,
    "lamp": lamp, "table": table, "chair": chair, "bench": bench, "bed": bed, "door": door, "window": window,
    "chest": chest, "crown": crown, "sword": sword, "key": key, "letter": letter, "book": book, "phone": phone,
    "bag": bag, "cup": cup, "candle": candle, "fire": fire, "rock": rock, "flower": flower, "sign": sign,
    "fence": fence, "well": well, "tent": tent, "ladder": ladder, "flag": flag, "bridge": bridge,
    "windmill": windmill, "lighthouse": lighthouse, "cloud": cloud,
}
"""The stock props by name: functions of a seed returning cuts standing on the origin, one unit an adult's height."""

SMALL_PROPS = {"crown": 3.0, "sword": 1.6, "key": 4.0, "letter": 3.5, "book": 3.0, "phone": 3.5, "bag": 2.0, "cup": 4.0, "candle": 3.0}
"""Props too small to read at a person's scale, and the size a scene shows them at unless it says otherwise."""


def area(points: np.ndarray) -> float:
    """A polygon's area (the shoelace formula)."""
    x, y = points[:, 0], points[:, 1]
    return 0.5 * abs(float(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1))))


def prop_cuts(name: str, seed: int, x: float, y: float, px: float, scale: float = 1.0, flip: bool = False,
              angle: float = 0.0, color: str | None = None) -> list[Cut]:
    """A stock prop standing at `(x, y)` on the stage (pixels, y down), `px` pixels an adult height.

    `color` recolors the prop's main paper (its largest cut's material) to
    a palette role. An unknown name raises `KeyError`.
    """
    cuts = PROPS[name](seed)
    if color and cuts:
        areas = [area(c.points) for c in cuts]
        main = cuts[int(np.argmax(areas))].material
        cuts = [Cut(c.points, color if c.material == main else c.material, c.edge, c.shadow, c.shade, c.pins, c.holes) for c in cuts]
    return place_cuts(cuts, x, y, px * scale * SMALL_PROPS.get(name, 1.0), flip, angle)


def picture_cuts(rgba: np.ndarray, x: float, y: float, height: float, material: str = "cream") -> list[Cut]:
    """A picture's outline (its alpha, else its non-white pixels) as cuts standing at `(x, y)`, `height` pixels tall.

    The outline is traced once and simplified, so a picture stands on the
    stage as a piece of paper of one material or as a silhouette. The
    picture's own colors are kept by drawing it as a piece instead
    (`pictures.py` makes such pieces); this is the shape, for the looks that
    need only a shape.
    """
    a = rgba[..., 3] if rgba.shape[-1] == 4 else (255 - cv2.cvtColor(rgba[..., :3], cv2.COLOR_RGB2GRAY))
    mask = (a > 96).astype(np.uint8)
    contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    h, w = mask.shape
    k = height / max(1, h)
    out = []
    for c in contours:
        if cv2.contourArea(c) < 0.002 * h * w:
            continue
        c = cv2.approxPolyDP(c, 1.5, True)[:, 0, :].astype(np.float32)
        pts = np.stack([x + (c[:, 0] - w / 2) * k, y - (h - c[:, 1]) * k], axis=1)
        out.append(Cut(pts.astype(np.float32), material, "cut", True))
    return out


# ------------------------------------------------------------------ the two looks' colors


@dataclass(frozen=True)
class PaperTime:
    """The paper look at one time of day.

    `bands` are the sky's strips of paper from the top down to the horizon.
    `haze` is the color distance fades toward and `fade` how much each layer
    fades. `dark` is how far every unlit paper is taken toward night blue.
    `lit` says whether windows and lamps glow. `body` is the sun or moon:
    `(kind, x, y, radius)` with x and y fractions of the sky and the radius a
    fraction of the frame's width.
    """

    bands: tuple
    haze: tuple
    fade: dict
    dark: float
    lit: bool
    body: tuple
    stars: bool
    clouds: int


def _m(a: str, b: str, t: float) -> core.Color:
    """The color `t` of the way from role `a` to role `b`."""
    return core.mix(ROLES[a], ROLES[b], t)


NIGHT_BLUE = core.mix(PAPER["deep-blue"], PAPER["charcoal"], 0.35)

PAPER_TIMES: dict[str, PaperTime] = {
    "dawn": PaperTime(
        (_m("deep-blue", "rose", 0.5), _m("rose", "deep-blue", 0.18), ROLES["rose"], _m("rose", "cream", 0.5), _m("cream", "ochre", 0.22)),
        _m("rose", "cream", 0.45), {"far": 0.5, "middle": 0.3, "near": 0.12, "ground": 0.04, "front": 0.0}, 0.12, True,
        ("sun", 0.72, 0.8, 0.075), False, 2),
    "day": PaperTime(
        (_m("sky", "deep-blue", 0.28), _m("sky", "deep-blue", 0.1), ROLES["sky"], _m("sky", "white", 0.32), _m("sky", "white", 0.58)),
        _m("sky", "white", 0.5), {"far": 0.5, "middle": 0.26, "near": 0.08, "ground": 0.0, "front": 0.0}, 0.0, False,
        ("sun", 0.8, 0.34, 0.07), False, 3),
    "dusk": PaperTime(
        (_m("deep-blue", "charcoal", 0.25), _m("deep-blue", "rose", 0.38), _m("rose", "terracotta", 0.4), _m("terracotta", "ochre", 0.55), _m("ochre", "cream", 0.3)),
        _m("terracotta", "rose", 0.45), {"far": 0.46, "middle": 0.28, "near": 0.12, "ground": 0.05, "front": 0.0}, 0.22, True,
        ("sun", 0.26, 0.84, 0.1), False, 2),
    "night": PaperTime(
        (_m("deep-blue", "charcoal", 0.62), _m("deep-blue", "charcoal", 0.42), _m("deep-blue", "charcoal", 0.2), ROLES["deep-blue"], _m("deep-blue", "sky", 0.22)),
        _m("deep-blue", "sky", 0.3), {"far": 0.42, "middle": 0.28, "near": 0.14, "ground": 0.06, "front": 0.0}, 0.56, True,
        ("moon", 0.76, 0.36, 0.06), True, 0),
}
"""The paper look at dawn, day, dusk, and night."""


def paper_colors(time: str, layer: str) -> Callable[[str], tuple[int, int, int]]:
    """How the paper look colors a material on a layer at a time of day."""
    tm = PAPER_TIMES[time]
    fade = tm.fade.get(layer, 0.0)

    def color(material: str) -> tuple[int, int, int]:
        if material in LIT or material in ("frame", "view", "moon", "sun", "body", "halo"):
            if material == "window":
                return _m("ochre", "cream", 0.5) if tm.lit else core.mix(_m("sky", "white", 0.4), NIGHT_BLUE, tm.dark * 0.6)
            if material == "lamp":
                return _m("ochre", "white", 0.35) if tm.lit else ROLES["cream"]
            if material == "flame":
                return _m("ochre", "terracotta", 0.25)
            if material == "glow":
                return _m("ochre", "white", 0.55)
            if material == "star":
                return _m("cream", "ochre", 0.2)
            if material == "frame":
                return core.mix(ROLES["white"], NIGHT_BLUE, tm.dark * 0.7)
            if material == "view":
                return tm.bands[3]
            if material in ("moon", "sun", "body"):
                return _m("cream", "white", 0.4) if tm.body[0] == "moon" else (_m("ochre", "white", 0.45) if time == "day" else _m("ochre", "terracotta", 0.22 if time == "dusk" else 0.0))
            if material == "halo":
                return core.mix(tm.bands[-2], ROLES["white"], 0.25)
        base = ROLES.get(material, ROLES["charcoal"])
        c = core.mix(base, NIGHT_BLUE, tm.dark)
        return core.mix(c, tm.haze, fade)

    return color


@dataclass(frozen=True)
class Mood:
    """The shadow look at one time of day: a glowing sky, the tone of things, and the light they are lit by.

    `sky` are `(position, color)` stops from the top (0) to the horizon (1).
    `ink` is the tone of the nearest things, faded toward `haze` with
    distance by `fade`. `light` is the color of lit windows and lamps.
    `rim` is the color of the line of light along a figure's edge. `body`
    is the sun or moon, as in [`PaperTime`].
    """

    sky: tuple
    ink: tuple
    haze: tuple
    fade: dict
    light: tuple
    rim: tuple
    body: tuple
    body_color: tuple
    stars: bool
    lit: bool


MOODS: dict[str, Mood] = {
    "dawn": Mood(((0.0, (58, 52, 104)), (0.45, (168, 112, 150)), (0.78, (240, 170, 150)), (1.0, (252, 222, 178))),
                 (44, 30, 52), (232, 168, 160), {"far": 0.66, "middle": 0.5, "near": 0.34, "ground": 0.06, "front": 0.0},
                 (255, 214, 150), (255, 214, 170), ("sun", 0.66, 0.86, 0.09), (255, 238, 205), False, True),
    "day": Mood(((0.0, (86, 140, 190)), (0.5, (150, 196, 220)), (1.0, (236, 236, 218))),
                (30, 40, 54), (186, 210, 222), {"far": 0.66, "middle": 0.5, "near": 0.32, "ground": 0.04, "front": 0.0},
                (255, 230, 170), (255, 250, 230), ("sun", 0.78, 0.36, 0.07), (255, 250, 228), False, False),
    "dusk": Mood(((0.0, (36, 30, 74)), (0.38, (128, 58, 92)), (0.72, (226, 102, 62)), (1.0, (250, 186, 92))),
                 (30, 16, 26), (214, 104, 76), {"far": 0.66, "middle": 0.5, "near": 0.32, "ground": 0.04, "front": 0.0},
                 (255, 196, 96), (255, 190, 120), ("sun", 0.32, 0.9, 0.12), (255, 214, 130), False, True),
    "night": Mood(((0.0, (6, 10, 28)), (0.55, (20, 32, 68)), (1.0, (56, 80, 128))),
                  (5, 7, 16), (52, 74, 120), {"far": 0.62, "middle": 0.46, "near": 0.3, "ground": 0.04, "front": 0.0},
                  (255, 206, 120), (190, 210, 255), ("moon", 0.76, 0.36, 0.065), (246, 238, 214), True, True),
}
"""The shadow look's four moods."""


def shadow_tone(mood: str, layer: str) -> tuple[int, int, int]:
    """The tone of a layer's silhouettes: the nearest are ink, the farthest nearly the haze of the horizon."""
    md = MOODS[mood]
    return core.mix(md.ink, md.haze, md.fade.get(layer, 0.0))


def shadow_lit(mood: str, layer: str) -> dict:
    """The materials a mood lights on a layer, and their colors."""
    md = MOODS[mood]
    tone = shadow_tone(mood, layer)
    if not md.lit:
        return {"view": core.mix(md.sky[-1][1], md.sky[-2][1], 0.3)}
    light = core.mix(md.light, tone, md.fade.get(layer, 0.0) * 0.6)
    return {"window": light, "lamp": core.mix(light, (255, 255, 255), 0.3), "flame": md.light, "glow": (255, 236, 190),
            "view": core.mix(md.sky[-1][1], md.sky[-2][1], 0.3)}


def sky_gradient(stops: Sequence[tuple[float, tuple]], h: int, w: int, top: float, horizon: float) -> np.ndarray:
    """A vertical gradient through color stops between rows `top` and `horizon`, held flat beyond them."""
    ys = (np.arange(h, dtype=np.float32) - top) / max(1.0, horizon - top)
    ys = np.clip(ys, 0, 1)
    pos = np.array([p for p, _ in stops], np.float32)
    cols = np.array([c for _, c in stops], np.float32)
    col = np.stack([np.interp(ys, pos, cols[:, i]) for i in range(3)], axis=1)
    return np.repeat(col[:, None, :], w, axis=1)


# ------------------------------------------------------------------ settings


@dataclass
class Plan:
    """What a setting is built to: the frame, the ground line, a person's height, and each layer's span.

    `ground` is where the actors' feet stand (pixels from the top); the
    walking plane's back edge, where the near layer's houses and trees
    stand, is `horizon`. `sky` is the height above the horizon big things
    are sized from.
    """

    w: int
    h: int
    ground: float
    px: float
    spans: dict
    rng: np.random.Generator
    seed: int
    snow: bool = False

    @property
    def horizon(self) -> float:
        """The back edge of the walking plane."""
        return self.ground - 0.13 * self.px

    @property
    def sky(self) -> float:
        """The height of the sky above the horizon."""
        return self.horizon

    @property
    def front(self) -> float:
        """How big the front layer's things are drawn: full size where the frame shows a deep floor, smaller where its floor is shallow."""
        return min(1.0, (self.h - self.ground) / (0.62 * self.px))

    @property
    def bottom(self) -> float:
        """Below anything the camera will show."""
        return self.h * 1.6 + 200

    def put(self, layer: list[Cut], cuts: list[Cut], x: float, y: float, scale: float = 1.0, flip: bool = False) -> None:
        """Place authored cuts (y up, adult heights) on a layer at `(x, y)` pixels."""
        layer.extend(place_cuts(cuts, x, y, self.px * scale, flip))

    def xs(self, layer: str, step: float, jitter: float = 0.35) -> list[float]:
        """Positions across a layer's span, `step` pixels apart with seeded jitter."""
        x0, x1 = self.spans[layer]
        n = max(1, int((x1 - x0) / step) + 1)
        return [x0 + (i + 0.5 + self.rng.uniform(-jitter, jitter)) * (x1 - x0) / n for i in range(n)]


def spans(w: int, h: int, stage: float, zoom: float = 1.0) -> dict:
    """The `(x0, x1)` each layer must cover for a camera anywhere over a stage `stage` pixels wide, at zoom `zoom` or closer."""
    out = {}
    zoom = max(0.3, zoom)
    for name, k in DEPTHS.items():
        zk = 1 + k * (zoom - 1)
        half = w / (2 * zoom)
        cmin, cmax = half, max(half, stage - half)
        x0 = k * cmin + (1 - k) * w / 2 - w / (2 * zk)
        x1 = k * cmax + (1 - k) * w / 2 + w / (2 * zk)
        pad = 0.12 * w + 40
        out[name] = (x0 - pad, x1 + pad)
    return out


def ridge(x0: float, x1: float, base: float, height: float, rng: np.random.Generator, bottom: float,
          waves: Sequence[tuple[float, float]] = ((1.0, 0.6), (0.45, 0.28), (0.18, 0.12)), step: float = 14.0) -> np.ndarray:
    """A band of land: a top edge of rolling noise `height` above `base` (y down), filled down to `bottom`."""
    xs = np.arange(x0, x1 + step, step, dtype=np.float32)
    y = np.zeros_like(xs)
    for scale, weight in waves:
        lam = scale * (x1 - x0) / max(1.0, (x1 - x0) / 900.0) * rng.uniform(0.7, 1.2) * 0.6
        y += weight * (0.5 + 0.5 * np.sin(2 * np.pi * xs / lam + rng.uniform(0, 2 * np.pi)))
    y = base - height * y / sum(wt for _, wt in waves)
    return np.concatenate([np.stack([xs, y], 1), np.array([[x1 + step, bottom], [x0, bottom]], np.float32)]).astype(np.float32)


def mountains(x0: float, x1: float, base: float, height: float, rng: np.random.Generator, bottom: float,
              snow: float = 0.0, step: float = 8.0) -> tuple[np.ndarray, list[np.ndarray]]:
    """A range of peaks (the highest point of every peak's slopes) and, if `snow`, the snowcaps of the tall ones."""
    xs = np.arange(x0, x1 + step, step, dtype=np.float32)
    y = np.full_like(xs, base)
    peaks = []
    x = x0 - rng.uniform(0, 300)
    while x < x1 + 300:
        hgt = height * rng.uniform(0.5, 1.0)
        width = hgt * rng.uniform(1.1, 1.7)
        peaks.append((x, hgt, width))
        x += width * rng.uniform(0.45, 0.75)
    for px_, hgt, width in peaks:
        d = np.abs(xs - px_) / (width / 2)
        prof = base - hgt * np.clip(1 - d, 0, 1) ** 1.15
        prof += rng.normal(0, hgt * 0.012, len(xs)) * (d < 1)
        y = np.minimum(y, prof)
    caps = []
    if snow:
        for px_, hgt, width in peaks:
            if hgt < height * 0.7:
                continue
            line = base - hgt * (1 - snow)
            sel = (np.abs(xs - px_) < width / 2) & (y < line)
            if sel.sum() < 3:
                continue
            idx = np.nonzero(sel)[0]
            top = np.stack([xs[idx], y[idx]], 1)
            zig = np.stack([xs[idx][::-1], line + (np.arange(len(idx)) % 4 < 2) * hgt * 0.04 + rng.uniform(0, hgt * 0.03, len(idx))], 1)
            caps.append(np.concatenate([top, zig]).astype(np.float32))
    band = np.concatenate([np.stack([xs, y], 1), np.array([[x1 + step, bottom], [x0, bottom]], np.float32)]).astype(np.float32)
    return band, caps


def _ground(plan: Plan, material: str, edge_rise: float = 0.0) -> list[Cut]:
    """The walking plane: a strip from the horizon down past the bottom of any shot."""
    x0, x1 = plan.spans["ground"]
    band = ridge(x0, x1, plan.horizon + 8, 10 + edge_rise, plan.rng, plan.bottom, ((0.5, 0.6), (0.12, 0.4)))
    return [Cut(rough(band, 2.5, plan.seed + 7, 30.0), material, "torn")]


def _path(plan: Plan, material: str) -> list[Cut]:
    """A path along the walking plane, under the actors' feet."""
    x0, x1 = plan.spans["ground"]
    top = plan.ground - 0.05 * plan.px
    bottom = plan.ground + 0.09 * plan.px
    band = ridge(x0, x1, top, 6, plan.rng, bottom, ((0.3, 1.0),))
    return [Cut(rough(band, 2.0, plan.seed + 8, 26.0), material, "torn", shadow=False)]


def _tufts(plan: Plan, layer: str, material: str, y: float, every: float, height: float) -> list[Cut]:
    """Grass tufts along a line: small fans of blades."""
    out = []
    for x in plan.xs(layer, every, 0.45):
        hh = height * plan.rng.uniform(0.6, 1.2)
        blades = []
        for i in range(5):
            a = math.radians(-35 + i * 17 + plan.rng.uniform(-6, 6))
            blades.append((x + math.sin(a) * hh * 0.8, y - math.cos(a) * hh))
            blades.append((x + math.sin(a) * hh * 0.25 + hh * 0.06, y - hh * 0.2))
        out.append(Cut(np.array([(x - hh * 0.3, y + 2)] + blades + [(x + hh * 0.35, y + 2)], np.float32), material, "cut", False))
    return out


def _clouds(plan: Plan, out: list[Cut], count: int, top: float, bottom: float) -> None:
    x0, x1 = plan.spans["sky"]
    for i in range(count):
        x = x0 + (x1 - x0) * (i + 0.5 + plan.rng.uniform(-0.3, 0.3)) / max(1, count)
        y = plan.rng.uniform(top, bottom)
        plan.put(out, cloud(plan.seed + 300 + i, plan.rng.uniform(1.2, 2.0)), x, y, plan.rng.uniform(0.7, 1.1))


def setting_field(plan: Plan) -> dict[str, list[Cut]]:
    """Countryside: far hills, a farm on the middle hills, trees and haystacks near, a dirt road."""
    r, L = plan.rng, {k: [] for k in DEPTHS}
    sky, hz = plan.sky, plan.horizon
    L["far"].append(Cut(rough(ridge(*plan.spans["far"], hz - sky * 0.18, sky * 0.22, r, plan.bottom), 2.5, plan.seed, 40), "moss", "torn"))
    L["middle"].append(Cut(rough(ridge(*plan.spans["middle"], hz - sky * 0.06, sky * 0.15, r, plan.bottom), 2.5, plan.seed + 1, 40), "leaf", "torn"))
    for x in plan.xs("middle", plan.px * 1.4, 0.45)[::2]:
        plan.put(L["middle"], tree(plan.seed + int(x), "round", 1.4), x, hz - sky * 0.06, 0.6)
    xm = sum(plan.spans["middle"]) / 2 + r.uniform(-plan.w * 0.4, plan.w * 0.4)
    plan.put(L["middle"], windmill(plan.seed + 3), xm, hz - sky * 0.1, 0.62)
    for i, x in enumerate(plan.xs("near", plan.px * 2.2, 0.4)):
        if i % 3 == 1:
            plan.put(L["near"], [Cut(smooth_poly([(-0.4, 0), (0.4, 0), (0.3, 0.45), (0.0, 0.62), (-0.3, 0.45)], 4), "ochre", "torn")], x, hz, 1.0)
        else:
            plan.put(L["near"], tree(plan.seed + 50 + i, "round" if i % 4 else "poplar", 2.4), x, hz, 1.0)
    plan.put(L["near"], fence(plan.seed, (plan.spans["near"][1] - plan.spans["near"][0]) / plan.px), sum(plan.spans["near"]) / 2, hz + 4, 1.0)
    L["ground"] += _ground(plan, "leaf") + _path(plan, "ochre")
    L["front"] += _tufts(plan, "front", "moss", plan.h + 0.0, plan.px * 0.9, plan.px * 0.3 * plan.front)
    return L


def setting_forest(plan: Plan) -> dict[str, list[Cut]]:
    """A forest: hills of pines far away, a dense wood behind, big trunks and bushes near, ferns in front."""
    r, L = plan.rng, {k: [] for k in DEPTHS}
    sky, hz = plan.sky, plan.horizon
    L["far"].append(Cut(rough(ridge(*plan.spans["far"], hz - sky * 0.14, sky * 0.2, r, plan.bottom), 2.5, plan.seed, 40), "moss", "torn"))
    for x in plan.xs("far", plan.px * 0.55, 0.5):
        plan.put(L["far"], tree(plan.seed + int(x), "pine", 2.0, plan.snow), x, hz - sky * 0.14 - r.uniform(0, sky * 0.12), r.uniform(0.6, 0.9))
    L["middle"].append(Cut(rough(ridge(*plan.spans["middle"], hz - sky * 0.04, sky * 0.06, r, plan.bottom), 2.5, plan.seed + 1, 40), "moss", "torn"))
    for i, x in enumerate(plan.xs("middle", plan.px * 0.7, 0.5)):
        kind = "pine" if i % 3 else "round"
        plan.put(L["middle"], tree(plan.seed + 100 + i, kind, 2.8, plan.snow), x, hz - sky * 0.03, r.uniform(1.0, 1.4))
    for i, x in enumerate(plan.xs("near", plan.px * 1.6, 0.4)):
        if i % 2:
            plan.put(L["near"], bush(plan.seed + 200 + i, 1.0), x, hz + 6, 1.0)
        else:
            plan.put(L["near"], tree(plan.seed + 300 + i, "pine" if i % 4 else "round", 3.6, plan.snow), x, hz + 4, 1.0)
    L["ground"] += _ground(plan, "white" if plan.snow else "moss") + _path(plan, "stone" if plan.snow else "umber")
    if not plan.snow:
        L["front"] += _tufts(plan, "front", "moss", plan.h + 0.0, plan.px * 0.7, plan.px * 0.36 * plan.front)
    return L


def setting_village(plan: Plan) -> dict[str, list[Cut]]:
    """A village: hills, cottages and a spire on the slope, a street of houses with lit windows near."""
    r, L = plan.rng, {k: [] for k in DEPTHS}
    sky, hz = plan.sky, plan.horizon
    L["far"].append(Cut(rough(ridge(*plan.spans["far"], hz - sky * 0.16, sky * 0.2, r, plan.bottom), 2.5, plan.seed, 40), "moss", "torn"))
    L["middle"].append(Cut(rough(ridge(*plan.spans["middle"], hz - sky * 0.05, sky * 0.1, r, plan.bottom), 2.5, plan.seed + 1, 40), "white" if plan.snow else "leaf", "torn"))
    for i, x in enumerate(plan.xs("middle", plan.px * 1.1, 0.4)):
        base = hz - sky * 0.08
        if i % 5 == 2:
            plan.put(L["middle"], tower(plan.seed + i, 2.4, "white", "deep-blue"), x, base, 0.5)
        elif i % 2:
            plan.put(L["middle"], house(plan.seed + 10 + i, 1.4, 1.0, snow=plan.snow), x, base, 0.55)
        else:
            plan.put(L["middle"], tree(plan.seed + 20 + i, "round", 1.8, plan.snow), x, base, 0.55)
    for i, x in enumerate(plan.xs("near", plan.px * 1.9, 0.2)):
        if i % 3 == 2:
            plan.put(L["near"], tree(plan.seed + 40 + i, "round", 2.2, plan.snow), x, hz + 4, 0.85)
        else:
            plan.put(L["near"], house(plan.seed + 60 + i, r.uniform(1.5, 1.9), r.uniform(1.2, 1.5), snow=plan.snow, floors=2 if i % 2 else 1), x, hz + 2, 0.72)
    L["ground"] += _ground(plan, "white" if plan.snow else "leaf") + _path(plan, "stone")
    for x in plan.xs("front", plan.px * 3.0, 0.3):
        plan.put(L["front"], fence(plan.seed + int(x), 1.6), x, plan.h - FRONT_BASE * plan.px * plan.front, plan.front)
    return L


def setting_city(plan: Plan) -> dict[str, list[Cut]]:
    """A city: a skyline of towers far, blocks with window grids behind, a street of shops and lamps near."""
    r, L = plan.rng, {k: [] for k in DEPTHS}
    sky, hz = plan.sky, plan.horizon

    def block(out: list[Cut], x: float, base: float, w: float, h: float, material: str, win: float, seed: int) -> None:
        out.append(Cut(rough(rect(x - w / 2, base - h, x + w / 2, base + 40), 1.2, seed, 30), material, "cut"))
        if r.uniform() < 0.4:
            out.append(Cut(rect(x - w * 0.3, base - h - h * 0.06, x + w * 0.3, base - h + 2), material, "cut"))
        if r.uniform() < 0.25:
            out.append(Cut(capsule((x, base - h - h * 0.06), (x, base - h - h * 0.22), 3, 2, 3), material, "cut"))
        cols = max(1, int(w / (win * 2.2)))
        rows = max(1, int(h / (win * 2.6)))
        for cx_ in range(cols):
            for cy_ in range(rows - 1):
                if r.uniform() < 0.3:
                    continue
                wx = x - w / 2 + (cx_ + 0.5) * w / cols
                wy = base - h + (cy_ + 0.8) * h / rows
                out.append(Cut(rect(wx - win / 2, wy, wx + win / 2, wy + win * 1.3), "window", "clean", False))

    for x in plan.xs("far", sky * 0.14, 0.5):
        block(L["far"], x, hz, sky * r.uniform(0.09, 0.16), sky * r.uniform(0.28, 0.62), ("stone", "sky", "cream")[int(r.integers(3))], sky * 0.012, int(x))
    for x in plan.xs("middle", sky * 0.2, 0.4):
        block(L["middle"], x, hz, sky * r.uniform(0.14, 0.22), sky * r.uniform(0.2, 0.42), ("rose", "ochre", "stone", "cream")[int(r.integers(4))], sky * 0.02, int(x) + 1)
    for i, x in enumerate(plan.xs("near", plan.px * 1.9, 0.0)):
        w = plan.px * 1.9
        h = plan.px * r.uniform(1.7, 2.4)
        wall = ("terracotta", "cream", "sky", "rose", "ochre")[int(r.integers(5))]
        L["near"].append(Cut(rough(rect(x - w / 2, hz - h, x + w / 2, hz + 30), 1.5, plan.seed + i, 30), wall, "cut"))
        L["near"].append(Cut(rect(x - w / 2 - 4, hz - h - 10, x + w / 2 + 4, hz - h + 6), "charcoal", "cut"))
        for wx in (-0.27, 0.27):
            for wy in (0.62, 0.86):
                y0 = hz - h * wy
                L["near"].append(Cut(rect(x + wx * w - w * 0.1, y0, x + wx * w + w * 0.1, y0 + h * 0.13), "window", "cut", False))
        aw = ("terracotta", "deep-blue", "moss", "ochre")[int(r.integers(4))]
        y_aw = hz - plan.px * 0.95
        L["near"].append(Cut(poly((x - w * 0.42, y_aw), (x + w * 0.42, y_aw), (x + w * 0.48, y_aw + plan.px * 0.14), (x - w * 0.48, y_aw + plan.px * 0.14)), aw, "cut"))
        L["near"].append(Cut(rect(x - w * 0.35, y_aw + plan.px * 0.16, x - w * 0.02, hz), "window", "cut", False))
        L["near"].append(Cut(rect(x + w * 0.08, hz - plan.px * 0.7, x + w * 0.32, hz), "umber", "cut"))
        plan.put(L["near"], lamp(plan.seed + i, 1.8), x + w / 2, hz + 6, 1.0)
    L["ground"] += _ground(plan, "stone") + _path(plan, "cream")
    return L


def setting_mountains(plan: Plan) -> dict[str, list[Cut]]:
    """Mountains: snowy peaks far, ridges with pines behind, rocks and pines near, a stony meadow path."""
    r, L = plan.rng, {k: [] for k in DEPTHS}
    sky, hz = plan.sky, plan.horizon
    band, caps = mountains(*plan.spans["far"], hz - sky * 0.05, sky * 0.62, r, plan.bottom, snow=0.32)
    L["far"].append(Cut(rough(band, 2.0, plan.seed, 24), "deep-blue" if not plan.snow else "stone", "torn"))
    L["far"] += [Cut(rough(c, 1.5, plan.seed + i, 18), "white", "torn", False) for i, c in enumerate(caps)]
    band2, caps2 = mountains(*plan.spans["middle"], hz - sky * 0.02, sky * 0.32, r, plan.bottom, snow=0.2 if plan.snow else 0.0)
    L["middle"].append(Cut(rough(band2, 2.0, plan.seed + 1, 24), "moss", "torn"))
    L["middle"] += [Cut(rough(c, 1.5, plan.seed + 50 + i, 18), "white", "torn", False) for i, c in enumerate(caps2)]
    for x in plan.xs("middle", plan.px * 0.5, 0.5):
        if r.uniform() < 0.55:
            plan.put(L["middle"], tree(plan.seed + int(x), "pine", 1.4, plan.snow), x, hz - sky * 0.02 + 10, r.uniform(0.7, 1.0))
    for i, x in enumerate(plan.xs("near", plan.px * 1.3, 0.45)):
        if i % 2:
            plan.put(L["near"], rock(plan.seed + i, r.uniform(0.5, 0.9)), x, hz + 8, 1.0)
        else:
            plan.put(L["near"], tree(plan.seed + 80 + i, "pine", 3.2, plan.snow), x, hz + 4, 1.0)
    L["ground"] += _ground(plan, "white" if plan.snow else "leaf") + _path(plan, "stone")
    return L


def setting_sea(plan: Plan) -> dict[str, list[Cut]]:
    """A coast: the sea to the horizon with an island and a lighthouse, sails on the water, waves breaking near, a beach."""
    r, L = plan.rng, {k: [] for k in DEPTHS}
    sky, hz = plan.sky, plan.horizon
    sea_line = hz - sky * 0.2
    xf0, xf1 = plan.spans["far"]
    island_x = xf0 + (xf1 - xf0) * r.uniform(0.55, 0.8)
    L["far"].append(Cut(rough(smooth_poly([(island_x - sky * 0.3, sea_line + 6), (island_x - sky * 0.12, sea_line - sky * 0.06),
                                           (island_x + sky * 0.05, sea_line - sky * 0.09), (island_x + sky * 0.25, sea_line + 6)], 6), 2, plan.seed, 30), "moss", "torn"))
    plan.put(L["far"], lighthouse(plan.seed), island_x - sky * 0.02, sea_line - sky * 0.075, 0.36)
    L["far"].append(Cut(rough(rect(xf0, sea_line, xf1, plan.bottom), 1.5, plan.seed + 1, 60), "deep-blue", "torn"))
    L["middle"].append(Cut(rough(ridge(*plan.spans["middle"], sea_line + sky * 0.08, sky * 0.02, r, plan.bottom, ((0.06, 1.0),), 10), 2, plan.seed + 2, 30), "sky", "torn"))
    for i, x in enumerate(plan.xs("middle", plan.w * 0.9, 0.35)):
        plan.put(L["middle"], boat(plan.seed + i, 1.5, ("white", "cream", "rose")[i % 3]), x, sea_line + sky * 0.085, r.uniform(0.3, 0.42), flip=bool(i % 2))
    L["near"].append(Cut(rough(ridge(*plan.spans["near"], hz - sky * 0.04, sky * 0.02, r, plan.bottom, ((0.05, 1.0),), 10), 2.5, plan.seed + 3, 24), "deep-blue", "torn"))
    xs = plan.xs("near", plan.px * 0.5, 0.1)
    for x in xs:
        y = hz - sky * 0.035
        L["near"].append(Cut(rough(smooth_poly([(x - plan.px * 0.22, y + 4), (x - plan.px * 0.05, y - plan.px * 0.04), (x + plan.px * 0.1, y - plan.px * 0.05),
                                                (x + plan.px * 0.16, y - plan.px * 0.02), (x + plan.px * 0.05, y - plan.px * 0.015), (x + plan.px * 0.2, y + 4)], 3), 1.2, int(x), 14), "white", "torn", False))
    L["ground"] += _ground(plan, "cream") + _path(plan, "ochre")
    for i, x in enumerate(plan.xs("front", plan.px * 3.2, 0.4)):
        base, k = plan.h - FRONT_BASE * plan.px * plan.front, plan.px * plan.front
        plan.put(L["front"], rock(plan.seed + int(x), 0.34), x, base, plan.front)
        plan.put(L["front"], rock(plan.seed + int(x) + 1, 0.15), x + (0.42 if i % 2 else -0.4) * k, base + 0.012 * k, plan.front)
    return L


def setting_desert(plan: Plan) -> dict[str, list[Cut]]:
    """A desert: mesas or dunes far, dunes behind, cacti or palms and rocks near, sand underfoot."""
    r, L = plan.rng, {k: [] for k in DEPTHS}
    sky, hz = plan.sky, plan.horizon
    mesas = plan.seed % 2 == 0
    if mesas:
        x0, x1 = plan.spans["far"]
        L["far"].append(Cut(rough(rect(x0, hz - sky * 0.06, x1, plan.bottom), 2, plan.seed, 40), "terracotta", "torn"))
        x = x0
        while x < x1:
            w = sky * r.uniform(0.25, 0.6)
            h = sky * r.uniform(0.12, 0.3)
            L["far"].append(Cut(rough(poly((x, hz - sky * 0.05), (x + w * 0.12, hz - sky * 0.05 - h), (x + w * 0.88, hz - sky * 0.05 - h), (x + w, hz - sky * 0.05)), 2.5, int(x), 30), "terracotta", "torn"))
            x += w * r.uniform(1.0, 2.2)
    else:
        L["far"].append(Cut(rough(ridge(*plan.spans["far"], hz - sky * 0.12, sky * 0.14, r, plan.bottom), 2, plan.seed, 40), "terracotta", "torn"))
    L["middle"].append(Cut(rough(ridge(*plan.spans["middle"], hz - sky * 0.03, sky * 0.1, r, plan.bottom, ((0.6, 0.7), (0.25, 0.3))), 2, plan.seed + 1, 40), "ochre", "torn"))
    for i, x in enumerate(plan.xs("near", plan.px * 2.0, 0.45)):
        if i % 3 == 2:
            plan.put(L["near"], rock(plan.seed + i, 0.6, "terracotta"), x, hz + 6, 1.0)
        else:
            plan.put(L["near"], tree(plan.seed + 30 + i, "cactus" if mesas else "palm", 1.6 if mesas else 2.1), x, hz + 4, 0.9)
    L["ground"] += _ground(plan, "ochre") + _path(plan, "cream")
    return L


def setting_castle(plan: Plan) -> dict[str, list[Cut]]:
    """A castle on its hill, far hills behind, trees and a banner near, a road to the gate."""
    r, L = plan.rng, {k: [] for k in DEPTHS}
    sky, hz = plan.sky, plan.horizon
    L["far"].append(Cut(rough(ridge(*plan.spans["far"], hz - sky * 0.16, sky * 0.18, r, plan.bottom), 2.5, plan.seed, 40), "moss", "torn"))
    xm0, xm1 = plan.spans["middle"]
    cx = (xm0 + xm1) / 2
    hill = smooth_poly([(xm0, hz), (cx - sky * 0.8, hz - sky * 0.05), (cx - sky * 0.3, hz - sky * 0.16), (cx + sky * 0.3, hz - sky * 0.16),
                        (cx + sky * 0.8, hz - sky * 0.05), (xm1, hz), (xm1, plan.bottom), (xm0, plan.bottom)], 5)
    scale = sky * 0.34 / (2.6 * 1.55 + 0.2) / plan.px
    plan.put(L["middle"], castle(plan.seed, 6.0, 2.6), cx, hz - sky * 0.15, scale)
    L["middle"].append(Cut(rough(hill, 2.5, plan.seed + 1, 40), "white" if plan.snow else "leaf", "torn"))
    for x in plan.xs("middle", plan.px * 0.9, 0.5):
        if abs(x - cx) > sky * 0.62:
            plan.put(L["middle"], tree(plan.seed + int(x), "poplar", 1.6, plan.snow), x, hz - sky * 0.02, 0.7)
    for i, x in enumerate(plan.xs("near", plan.px * 2.4, 0.35)):
        if i % 3 == 1:
            plan.put(L["near"], flag(plan.seed + i, ("terracotta", "deep-blue", "ochre")[i % 3]), x, hz + 4, 0.75)
        else:
            plan.put(L["near"], tree(plan.seed + 60 + i, "round", 2.6, plan.snow), x, hz + 4, 1.0)
    L["ground"] += _ground(plan, "white" if plan.snow else "leaf") + _path(plan, "stone")
    L["front"] += _tufts(plan, "front", "moss", plan.h + 0.0, plan.px * 1.0, plan.px * 0.3 * plan.front) if not plan.snow else []
    return L


def setting_room(plan: Plan) -> dict[str, list[Cut]]:
    """A room: papered walls, windows on the sky outside, a door and pictures, furniture against the wall, a floor of boards."""
    r, L = plan.rng, {k: [] for k in DEPTHS}
    hz = plan.horizon
    wall = ("cream", "rose", "sky", "ochre")[plan.seed % 4]
    stripe = "white" if wall != "white" else "cream"
    x0, x1 = plan.spans["far"]
    L["far"].append(Cut(rect(x0, -plan.h, x1, plan.bottom), wall, "clean", False))
    sw = plan.px * 0.16
    x = x0
    while x < x1:
        L["far"].append(Cut(rect(x, -plan.h, x + sw * 0.35, hz), stripe, "clean", False))
        x += sw
    L["far"].append(Cut(rect(x0, hz - plan.px * 0.7, x1, plan.bottom), "umber", "cut"))
    L["far"].append(Cut(rect(x0, hz - plan.px * 0.74, x1, hz - plan.px * 0.68), "ochre", "cut"))
    for i, x in enumerate(plan.xs("far", plan.px * 2.2, 0.15)):
        if i % 3 == 0:
            y = hz - plan.px * 1.95
            L["far"].append(Cut(rect(x - plan.px * 0.48, y, x + plan.px * 0.48, y + plan.px * 1.0), "white", "cut"))
            L["far"].append(Cut(rect(x - plan.px * 0.4, y + plan.px * 0.08, x + plan.px * 0.4, y + plan.px * 0.92), "view", "clean", False))
            L["far"].append(Cut(rect(x - 4, y + plan.px * 0.08, x + 4, y + plan.px * 0.92), "white", "clean", False))
            L["far"].append(Cut(rect(x - plan.px * 0.4, y + plan.px * 0.48, x + plan.px * 0.4, y + plan.px * 0.48 + 8), "white", "clean", False))
            for side in (-1, 1):
                L["far"].append(Cut(rough(poly((x + side * plan.px * 0.62, y - plan.px * 0.1), (x + side * plan.px * 0.3, y - plan.px * 0.1),
                                                (x + side * plan.px * 0.44, y + plan.px * 0.6), (x + side * plan.px * 0.6, y + plan.px * 1.25)), 1.5, i * 7 + side, 20),
                                       ("terracotta", "deep-blue", "moss")[plan.seed % 3], "cut"))
        elif i % 3 == 1:
            plan.put(L["far"], door(plan.seed + i), x, hz + 2, 1.0)
        else:
            y = hz - plan.px * 1.75
            L["far"].append(Cut(rect(x - plan.px * 0.32, y, x + plan.px * 0.32, y + plan.px * 0.44), "ochre", "cut"))
            L["far"].append(Cut(rect(x - plan.px * 0.26, y + plan.px * 0.06, x + plan.px * 0.26, y + plan.px * 0.38), ("sky", "leaf", "rose")[i % 3], "clean", False))
            L["far"].append(Cut(rough(ridge(x - plan.px * 0.26, x + plan.px * 0.26, y + plan.px * 0.34, plan.px * 0.12, r, y + plan.px * 0.38, ((0.4, 1.0),), 6), 0.5, i, 10), "moss", "clean", False))
    for i, x in enumerate(plan.xs("middle", plan.px * 2.6, 0.2)):
        kind = i % 3
        if kind == 0:
            w, h = plan.px * 0.9, plan.px * 1.5
            L["middle"].append(Cut(rect(x - w / 2, hz - h, x + w / 2, hz + 10), "umber", "cut"))
            for sh in range(4):
                y = hz - h + plan.px * 0.08 + sh * h * 0.24
                L["middle"].append(Cut(rect(x - w * 0.44, y, x + w * 0.44, y + h * 0.2), "charcoal", "clean", False))
                bx = x - w * 0.42
                while bx < x + w * 0.38:
                    bw = plan.px * r.uniform(0.035, 0.06)
                    bh = h * 0.2 * r.uniform(0.7, 0.95)
                    L["middle"].append(Cut(rect(bx, y + h * 0.2 - bh, bx + bw, y + h * 0.2), ("terracotta", "deep-blue", "ochre", "moss", "rose", "cream")[int(r.integers(6))], "clean", False))
                    bx += bw + 2
        elif kind == 1:
            plan.put(L["middle"], table(plan.seed + i), x, hz + 6, 1.2)
            plan.put(L["middle"], candle(plan.seed + i), x - plan.px * 0.2, hz + 6 - plan.px * 0.52, 1.3)
            plan.put(L["middle"], lamp(plan.seed + i, 1.3), x + plan.px * 0.8, hz + 6, 1.0)
        else:
            w, h = plan.px * 1.1, plan.px * 1.05
            L["middle"].append(Cut(rect(x - w / 2, hz - h, x + w / 2, hz + 10), "stone", "cut"))
            L["middle"].append(Cut(rect(x - w * 0.58, hz - h - plan.px * 0.06, x + w * 0.58, hz - h + plan.px * 0.04), "umber", "cut"))
            L["middle"].append(Cut(smooth_poly([(x - w * 0.3, hz), (x - w * 0.3, hz - h * 0.55), (x, hz - h * 0.7), (x + w * 0.3, hz - h * 0.55), (x + w * 0.3, hz)], 4), "charcoal", "cut", False))
            plan.put(L["middle"], fire(plan.seed + i), x, hz - 4, 1.0)
    x0, x1 = plan.spans["ground"]
    L["ground"].append(Cut(rect(x0, hz, x1, plan.bottom), "umber", "cut"))
    y = hz + 10
    k = 0
    while y < plan.h * 1.2:
        L["ground"].append(Cut(rect(x0, y, x1, y + 3), "charcoal", "clean", False))
        y += 18 + k * 6
        k += 1
    rx = (x0 + x1) / 2
    L["ground"].append(Cut(rough(rect(rx - plan.w * 1.2, plan.ground - plan.px * 0.05, rx + plan.w * 1.2, plan.ground + plan.px * 0.12), 1.5, plan.seed, 20),
                           ("terracotta", "deep-blue", "rose")[plan.seed % 3], "cut", False))
    return L


def setting_space(plan: Plan) -> dict[str, list[Cut]]:
    """Space: a ringed planet and a moon far, drifting rocks behind, the gray dust of a moon underfoot with craters."""
    r, L = plan.rng, {k: [] for k in DEPTHS}
    sky, hz = plan.sky, plan.horizon
    x0, x1 = plan.spans["far"]
    cx, cy, rad = x0 + (x1 - x0) * r.uniform(0.3, 0.6), hz - sky * 0.62, sky * 0.17
    L["far"].append(Cut(ellipse(cx, cy, rad * 2.0, rad * 0.4, 48), "cream", "cut", holes=(ellipse(cx, cy, rad * 1.4, rad * 0.22, 40),)))
    L["far"].append(Cut(ellipse(cx, cy, rad, rad, 48), "terracotta", "cut"))
    for i in range(3):
        L["far"].append(Cut(ellipse(cx, cy - rad * (0.4 - i * 0.35), rad * (0.86 - abs(0.4 - i * 0.35) * 0.4), rad * 0.07, 30), ("ochre", "rose", "ochre")[i], "clean", False))
    L["far"].append(Cut(rough(ellipse(cx, cy, rad * 2.0, rad * 0.4, 48, 180, 360), 0.5, 3, 30), "cream", "clean", False))
    L["far"].append(Cut(ellipse(cx + sky * 0.45, cy + sky * 0.2, rad * 0.25, rad * 0.25, 30), "stone", "cut"))
    for x in plan.xs("middle", plan.px * 1.6, 0.5):
        plan.put(L["middle"], rock(plan.seed + int(x), r.uniform(0.2, 0.45), "stone"), x, hz - sky * r.uniform(0.25, 0.6), 1.0)
    L["near"].append(Cut(rough(ridge(*plan.spans["near"], hz - 6, sky * 0.05, r, plan.bottom), 2, plan.seed + 3, 30), "stone", "torn"))
    L["ground"] += _ground(plan, "cream")
    for x in plan.xs("ground", plan.px * 1.5, 0.5):
        y = plan.ground + r.uniform(-0.04, 0.3) * plan.px
        w = plan.px * r.uniform(0.25, 0.5)
        L["ground"].append(Cut(ellipse(x, y, w, w * 0.18, 30), "stone", "cut", False))
        L["ground"].append(Cut(ellipse(x + w * 0.06, y + w * 0.03, w * 0.82, w * 0.12, 30), "white", "clean", False))
    return L


def setting_snow(plan: Plan) -> dict[str, list[Cut]]:
    """Snow: white mountains far, snowy pines behind, a cabin with a lit window among pines near, snow underfoot."""
    plan.snow = True
    r, L = plan.rng, {k: [] for k in DEPTHS}
    sky, hz = plan.sky, plan.horizon
    band, caps = mountains(*plan.spans["far"], hz - sky * 0.06, sky * 0.48, r, plan.bottom, snow=0.5)
    L["far"].append(Cut(rough(band, 2.0, plan.seed, 24), "stone", "torn"))
    L["far"] += [Cut(rough(c, 1.5, plan.seed + i, 18), "white", "torn", False) for i, c in enumerate(caps)]
    L["middle"].append(Cut(rough(ridge(*plan.spans["middle"], hz - sky * 0.05, sky * 0.08, r, plan.bottom), 2.5, plan.seed + 1, 40), "white", "torn"))
    for x in plan.xs("middle", plan.px * 0.6, 0.5):
        plan.put(L["middle"], tree(plan.seed + int(x), "pine", 2.2, True), x, hz - sky * 0.05 + 8, r.uniform(0.8, 1.1))
    for i, x in enumerate(plan.xs("near", plan.px * 2.0, 0.3)):
        if i % 3 == 1:
            plan.put(L["near"], house(plan.seed + i, 1.8, 1.3, "umber", "charcoal", snow=True), x, hz + 2, 1.0)
        else:
            plan.put(L["near"], tree(plan.seed + 30 + i, "pine", 3.2, True), x, hz + 4, 1.0)
    L["ground"] += _ground(plan, "white") + _path(plan, "sky")
    return L


GENERATORS: dict[str, Callable[[Plan], dict[str, list[Cut]]]] = {
    "field": setting_field, "forest": setting_forest, "village": setting_village, "city": setting_city,
    "mountains": setting_mountains, "sea": setting_sea, "desert": setting_desert, "castle": setting_castle,
    "room": setting_room, "space": setting_space, "snow": setting_snow,
}
"""Each setting's generator."""


@dataclass
class Scenery:
    """A built setting: what, when, its seed, the frame and stage it was built for, and its layers' cuts."""

    setting: str
    time: str
    seed: int
    w: int
    h: int
    ground: float
    px: float
    stage: float
    horizon: float
    """The back edge of the walking plane ([`Plan.horizon`]), where the sky meets the land."""
    layers: dict = field(default_factory=dict)
    clear: tuple[float, float, float, float] | None = None
    """A box of the frame, `(x0, y0, x1, y1)`, the sun or moon keeps out of: where the captions may be."""
    shots: tuple[tuple[float, float], ...] = ()
    """The zooms the camera frames the stage at, each with the height it centers on, `(zoom, cy)`.

    The camera may stand anywhere across the stage at each, and the sun or
    moon is kept from behind a tall piece in all of them ([`sky_body`]);
    none means the wide shot alone.
    """
    bodies: dict = field(default_factory=dict, init=False, repr=False, compare=False)
    """The sun or moon found for each look, kept once found."""


def canonical(setting: str, time: str) -> tuple[str, str]:
    """A setting and a time as the generator names them; unknown words become a field by day, and space is always night."""
    setting = ALIASES.get(setting, setting)
    time = ALIASES.get(time, time)
    setting = setting if setting in SETTINGS else "field"
    return setting, "night" if setting == "space" else time if time in TIMES else "day"


def build(setting: str, time: str, seed: int, w: int, h: int, ground: float, px: float, stage: float, zoom: float = 1.0,
          clear: tuple[float, float, float, float] | None = None, shots: Sequence[tuple[float, float]] = ()) -> Scenery:
    """A setting at a time of day for a frame `w` by `h`, its ground line at `ground`, a stage `stage` pixels wide.

    `px` is a person's height in pixels; `zoom` the widest the camera will
    pull out (a zoom under 1 shows more of every layer); `clear` a box of
    the frame and `shots` the camera's framings the sun or moon stays clear
    in ([`Scenery.shots`], [`sky_body`]).
    """
    setting, time = canonical(setting, time)
    plan = Plan(w, h, ground, px, spans(w, h, stage, min(1.0, zoom)), core.rng(seed), seed)
    layers = GENERATORS[setting](plan)
    return Scenery(setting, time, seed, w, h, ground, px, stage, plan.horizon, layers, clear, tuple(shots))


# ------------------------------------------------------------------ rendering


@dataclass
class Plate:
    """One rendered layer: its premultiplied picture, where its corner sits in layer coordinates, and its depth.

    `solid` is the first row from which every row below is fully opaque
    (copied, not blended, when drawn). `bob` is `(pixels, frames)`: a layer
    that rises and falls (the sea's waves). `rows` are the first and last
    rows the layer's pieces cover, without their shadows or padding, and
    `reads` the share of those rows that must be in the frame for the
    pieces to read ([`FRONT_READ`]; 1 for layers that never leave it).
    """

    rgba: np.ndarray
    x: float
    y: float
    depth: float
    solid: int
    bob: tuple = (0.0, 1.0)
    rows: tuple[int, int] = (0, 0)
    reads: float = 1.0


def _solid_from(rgba: np.ndarray) -> int:
    """The first row from which all rows are fully opaque."""
    full = (rgba[..., 3] == 255).all(axis=1)
    if not full[-1]:
        return rgba.shape[0]
    idx = np.nonzero(~full)[0]
    return int(idx[-1] + 1) if len(idx) else 0


def _tall(sc: Scenery, name: str, step: float) -> tuple[np.ndarray, float, float] | None:
    """Where a layer's tall pieces stand: a mask at 1/`step` scale in layer coordinates and its corner, or nothing for a layer without them.

    The layer's land is every cut at least as wide as the frame (the ground,
    the water, a ridge of hills); the rest stands on it. A column of the
    mask keeps what stands in it where that rises more than [`TALL`] person
    heights above the land there (above its own foot where the layer has no
    land under it), so a lighthouse keeps the island under it and the rest
    of the island is left out.
    """
    cuts = sc.layers.get(name) or []
    wide = [float(np.ptp(c.points[:, 0])) >= sc.w for c in cuts]
    standing = [c.points for c, w in zip(cuts, wide) if not w]
    if not standing:
        return None
    x0, y0 = np.concatenate(standing).min(axis=0)
    x1 = max(float(p[:, 0].max()) for p in standing)
    shape = (int((sc.h - y0) / step) + 2, int((x1 - x0) / step) + 2)

    def mask(polys: list[np.ndarray]) -> np.ndarray:
        m = np.zeros(shape, np.uint8)
        if polys:
            cv2.fillPoly(m, [np.round((p - (x0, y0)) / step).astype(np.int32) for p in polys], 1)
        return m.astype(bool)

    up, land = mask(standing), mask([c.points for c, w in zip(cuts, wide) if w])
    top = np.where(up.any(axis=0), up.argmax(axis=0), shape[0])
    base = np.where(land.any(axis=0), land.argmax(axis=0), shape[0] - 1 - up[::-1].argmax(axis=0))
    tall = up & ((base - top) * step > TALL * sc.px)[None, :]
    return (tall, float(x0), float(y0)) if tall.any() else None


def _bob(sc: Scenery, name: str) -> tuple[float, float]:
    """How a layer rises and falls, `(pixels, frames)`: the sea's middle and near layers ride the waves, every other layer is still."""
    if sc.setting != "sea" or name not in ("middle", "near"):
        return (0.0, 1.0)
    return (sc.px * 0.016, 38.0) if name == "near" else (sc.px * 0.012, 46.0)


def sky_body(sc: Scenery, look: str) -> tuple[str, float, float, float, float]:
    """A sky's sun or moon in a look: `(kind, x, y, radius, reach)`, its center on the frame.

    `reach` is how far from the center it shows: the paper's torn halo, or
    shadow play's disc and the brightest of its glow. The sky is fixed to
    the frame, as the captions are, while the layers before it slide past
    as the camera moves. So the body sits at its hour's place unless its
    halo meets `sc.clear` (where the captions may be) or a tall piece
    ([`TALL`]) passes before its disc in one of `sc.shots` with the camera
    anywhere across the stage. Then it takes the nearest place clear of
    both: sideways first, at its own height, and only then up or down,
    never so low that its halo touches the horizon; where it cannot clear
    them in every shot, the widest shots come first. Where no place clears
    them even in the wide shot, as in a town or a forest whose houses and
    trees slide past by more than a frame, it keeps its hour's place clear
    of the captions.

    A place is tested against each layer's tall pieces grown by the disc's
    radius and a margin for the paper's shadow and the waves' bob: in a
    shot at zoom `z` the disc's center falls at one height of a layer and
    sweeps a span of it as wide as the layer's travel across the stage,
    so one lookup in a running sum of each row answers for every camera
    position at once.
    """
    if look in sc.bodies:
        return sc.bodies[look]
    kind, bx, by, br = (PAPER_TIMES[sc.time] if look == "paper" else MOODS[sc.time]).body
    w, h, hz = sc.w, sc.h, sc.horizon
    r = br * min(w, h) * 1.15
    reach = r * (1.75 if look == "paper" else 1.6)
    x0, y0 = bx * w, by * hz
    grid = r / 2
    xs = x0 + grid * np.arange(-int(w / grid), int(w / grid) + 1)
    ys = y0 + grid * np.arange(-int(hz / grid), int(hz / grid) + 1)
    if sc.clear is not None:
        cx0, cy0, cx1, cy1 = sc.clear
        xs = np.append(xs, (cx0 - reach, cx1 + reach))
        ys = np.append(ys, (cy0 - reach, cy1 + reach))
    xs = xs[(xs == x0) | ((xs >= reach) & (xs <= w - reach))]
    ys = ys[(ys == y0) | ((ys >= reach) & (ys <= hz - reach))]
    X, Y = (v.ravel() for v in np.meshgrid(xs, ys))
    order = np.lexsort((np.abs(X - x0), np.abs(Y - y0)))
    X, Y = X[order], Y[order]
    shots = sc.shots or ((1.0, h / 2),)
    near = np.zeros(len(X), bool)
    if sc.clear is not None:
        side = reach - 0.01
        near = (X + side > cx0) & (X - side < cx1) & (Y + side > cy0) & (Y - side < cy1)
    hidden = np.zeros(len(X), np.int64)
    step = max(2.0, min(w, h) / 270)
    for name in ("far", "middle", "near", "ground"):
        found = _tall(sc, name, step)
        if found is None:
            continue
        tall, mx, my = found
        k = DEPTHS[name]
        grow = int(math.ceil((r + 0.02 * min(w, h) + _bob(sc, name)[0]) / step))
        disc = cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * grow + 1, 2 * grow + 1))
        tall = cv2.dilate(np.pad(tall, grow).astype(np.uint8), disc)
        run = np.zeros((tall.shape[0], tall.shape[1] + 1), np.int32)
        np.cumsum(tall, axis=1, out=run[:, 1:])
        mx, my = mx - grow * step, my - grow * step
        last = run.shape[1] - 1
        for s, (zoom, cy) in enumerate(shots):
            zk = 1 + k * (zoom - 1)
            first = w / (2 * zoom)
            travel = k * max(0.0, sc.stage - 2 * first)
            lx = (X - w / 2) / zk + k * first + (1 - k) * w / 2
            row = np.round(((Y - h / 2) / zk + k * cy + (1 - k) * h / 2 - my) / step).astype(int)
            on = (row >= 0) & (row < run.shape[0])
            row = np.where(on, row, 0)
            a = np.clip(np.floor((lx - mx) / step).astype(int), 0, last)
            b = np.clip(np.ceil((lx + travel - mx) / step).astype(int) + 1, 0, last)
            hidden |= (on & (run[row, b] > run[row, a])).astype(np.int64) << (len(shots) - 1 - s)
    if (hidden[~near] if (~near).any() else hidden).min() >> (len(shots) - 1):
        hidden[:] = 0
    best = int(np.lexsort((np.arange(len(X)), hidden, near))[0])
    sc.bodies[look] = (kind, float(X[best]), float(Y[best]), r, reach)
    return sc.bodies[look]


def _sky_paper(sc: Scenery) -> Plate:
    """The paper sky: strips of paper from the top to the horizon, a sun or moon with a halo, clouds or stars."""
    tm = PAPER_TIMES[sc.time]
    w, h = sc.w, sc.h
    pad = int(0.1 * w) + 60
    hz = sc.horizon
    cuts: list[Cut] = []
    n = len(tm.bands)
    rng = np.random.default_rng(sc.seed + 11)
    top = -h * 0.35
    for i, _band in enumerate(tm.bands):
        y = top + (hz - top) * (i / n) ** 0.85
        edge = ridge(-pad, w + pad, y, 14, rng, h * 1.5, ((0.35, 0.6), (0.12, 0.4)), 12)
        cuts.append(Cut(rough(edge, 3.0, sc.seed + i, 34), "band%d" % i, "torn", True))
    kind, bx, by, r, _ = sky_body(sc, "paper")
    if sc.setting == "room":
        cuts = cuts[:1]
    else:
        cuts.append(Cut(rough(ellipse(bx, by, r * 1.7, r * 1.7, 60), 2.0, sc.seed, 30), "halo", "torn", False))
        cuts.append(Cut(ellipse(bx, by, r, r, 60), "body", "cut", True))
        if kind == "moon":
            cuts.append(Cut(ellipse(bx + r * 0.35, by - r * 0.2, r * 0.82, r * 0.82, 60), "halo", "clean", False))
    if tm.stars or sc.setting == "space":
        for _ in range(int(w * h / 26000)):
            x, y = rng.uniform(-pad, w + pad), rng.uniform(-h * 0.3, hz * 0.8)
            s = rng.uniform(3, 8)
            cuts.append(Cut(np.array([(x, y - s), (x + s * 0.25, y - s * 0.25), (x + s, y), (x + s * 0.25, y + s * 0.25), (x, y + s),
                                      (x - s * 0.25, y + s * 0.25), (x - s, y), (x - s * 0.25, y - s * 0.25)], np.float32), "star", "clean", False))
    plan = Plan(w, h, sc.ground, sc.px, {"sky": (-pad, w + pad)}, rng, sc.seed)
    if tm.clouds and sc.setting not in ("room", "space"):
        _clouds(plan, cuts, tm.clouds + (1 if w > h else 0), hz * 0.18, hz * 0.55)
    bands = {"band%d" % i: c for i, c in enumerate(tm.bands)}
    if sc.setting == "space":
        bands = {"band%d" % i: core.mix(NIGHT_BLUE, ROLES["charcoal"], 0.5 - i * 0.08) for i in range(n)}
    base = paper_colors(sc.time, "sky")

    warm = 0.42 if sc.time in ("dawn", "dusk") else 0.1

    def color(m: str) -> tuple[int, int, int]:
        if m == "white":
            # Clouds take the light of the hour, not just its darkness.
            return core.mix(core.mix(ROLES["white"], tm.haze, warm), NIGHT_BLUE, tm.dark * 0.5)
        return bands.get(m, base(m))

    m = SKY_MARGIN
    piece = paint_paper(cuts, color, PaperLight(cast=(0, 0, 1, 0.0), step=(0, 5, 6.0, 0.22), bevel=0.06, pin=0, fiber=2.0),
                        clip=(-m, -m, w + m, h + m))
    canvas = np.zeros((piece.rgba.shape[0], piece.rgba.shape[1], 4), np.uint8)
    canvas[..., :3] = bands["band0"]
    canvas[..., 3] = 255
    a = piece.rgba[..., 3:4].astype(np.float32) / 255
    canvas[..., :3] = (piece.rgba[..., :3] * a + canvas[..., :3] * (1 - a)).astype(np.uint8)
    return Plate(canvas, piece.x, piece.y, 0.0, 0)


def _sky_shadow(sc: Scenery) -> Plate:
    """The shadow sky: a glowing gradient, a sun or moon with its glow, and stars at night."""
    md = MOODS[sc.time]
    w, h = sc.w, sc.h
    pad = int(0.1 * w) + 60
    hz = sc.horizon
    m = SKY_MARGIN
    H, W = h + 2 * m, w + 2 * m
    top = -0.36 * h
    sky = sky_gradient(md.sky, H, W, 0.4 * top + m, hz + m)
    kind, cx, cy, r, _ = sky_body(sc, "shadow")
    cx, cy = cx + m, cy + m
    yy, xx = np.mgrid[0:H, 0:W].astype(np.float32)
    d = np.sqrt((xx - cx) ** 2 + (yy - cy) ** 2)
    glow = np.exp(-((d / (r * 5.5)) ** 2)) * 0.55 + np.exp(-((d / (r * 2.0)) ** 2)) * 0.35
    body = np.array(md.body_color, np.float32)
    sky += (body - sky) * glow[..., None] * (0.55 if kind == "moon" else 0.8)
    disc = np.clip(r + 0.8 - d, 0, 1)
    sky += (body - sky) * disc[..., None]
    if kind == "moon":
        shade = np.clip(r * 0.82 + 0.8 - np.sqrt((xx - cx - r * 0.35) ** 2 + (yy - cy + r * 0.2) ** 2), 0, 1) * disc
        sky += (np.array(md.sky[1][1], np.float32) * 0.9 + body * 0.1 - sky) * shade[..., None] * 0.85
    if md.stars or sc.setting == "space":
        rng = np.random.default_rng(sc.seed + 5)
        for _ in range(int(w * h / 9000)):
            x, y = rng.uniform(-pad, w + pad), rng.uniform(top, top + (hz - top) * 0.85)
            s = rng.uniform(0.6, 1.8)
            if -4 < x < w + 4 and -4 < y < h + 4:
                cv2.circle(sky, (int((x + m) * 8), int((y + m) * 8)), int(s * 8), (255.0, 250.0, 235.0), -1, cv2.LINE_AA, 3)
    rgba = np.empty((H, W, 4), np.uint8)
    rgba[..., :3] = np.clip(sky, 0, 255)
    rgba[..., 3] = 255
    return Plate(rgba, -m, -m, 0.0, 0)


def render_layers(sc: Scenery, look: str) -> list[Plate]:
    """Every layer of a setting rendered in a look (`"paper"` or `"shadow"`), sky first, the front layer last."""
    plates = [_sky_paper(sc) if look == "paper" else _sky_shadow(sc)]
    for name in ("far", "middle", "near", "ground", "front"):
        cuts = sc.layers.get(name) or []
        if not cuts:
            continue
        x0, x1 = spans(sc.w, sc.h, sc.stage, 0.3)[name]
        clip = (int(x0) - 50, int(-sc.h * 0.4), int(x1) + 50, int(sc.h * (FRONT_FLOOR if name == "front" else FLOOR)))
        if look == "paper":
            depth_shadow = {"far": (5, 7, 8.0, 0.22), "middle": (6, 9, 9.0, 0.26), "near": (7, 10, 9.0, 0.3), "ground": (0, -6, 9.0, 0.24), "front": (8, -8, 8.0, 0.3)}[name]
            light = PaperLight(cast=depth_shadow, step=(2, 3, 2.4, 0.2), bevel=0.1, pin=0, fiber=2.4)
            piece = paint_paper(cuts, paper_colors(sc.time, name), light, grain_at=(int(DEPTHS[name] * 997), 0), clip=clip)
        else:
            tone = shadow_tone(sc.time, name)
            piece = paint_silhouette(cuts, tone, lit=shadow_lit(sc.time, name), clip=clip)
        if piece is None:
            continue
        bob = _bob(sc, name)
        covered = np.flatnonzero(piece.rgba[..., 3].max(axis=1) > 128)
        rows = (int(covered[0]), int(covered[-1])) if covered.size else (0, 0)
        reads = FRONT_READS.get(sc.setting, FRONT_READ) if name == "front" else 1.0
        plates.append(Plate(core.premultiplied(piece.rgba), piece.x, piece.y, DEPTHS[name], _solid_from(piece.rgba), bob, rows, reads))
    return plates


def blit(canvas: np.ndarray, rgba: np.ndarray, x: float, y: float, scale: float = 1.0, solid: int | None = None,
         rows: int | None = None, opacity: float = 1.0) -> None:
    """Composite a premultiplied picture onto a float canvas at `(x, y)`, scaled by `scale` about its corner, at `opacity`.

    At scale 1 and a whole-pixel position the picture's rows are blended
    directly (rows from `solid` down are opaque and, at full opacity,
    simply copied); otherwise only the part that lands on the canvas is
    warped. `rows` stops it at that canvas row, where something drawn
    later covers the rest.
    """
    H, W = canvas.shape[:2]
    if rows is not None:
        H = max(0, min(H, rows))
    if opacity < 1.0:
        solid = None
    h, w = rgba.shape[:2]
    if abs(scale - 1.0) < 1e-4 and abs(x - round(x)) < 1e-3 and abs(y - round(y)) < 1e-3:
        xi, yi = int(round(x)), int(round(y))
        cx0, cy0 = max(0, xi), max(0, yi)
        cx1, cy1 = min(W, xi + w), min(H, yi + h)
        if cx1 <= cx0 or cy1 <= cy0:
            return
        src = rgba[cy0 - yi : cy1 - yi, cx0 - xi : cx1 - xi]
        split = cy1 - cy0 if solid is None else max(0, min(cy1 - cy0, solid - (cy0 - yi)))
        if split < cy1 - cy0:
            canvas[cy0 + split : cy1, cx0:cx1] = src[split:, :, :3]
        if split > 0:
            core.blend_premult(canvas[cy0 : cy0 + split, cx0:cx1], src[:split], opacity)
        return
    # the canvas rectangle the picture covers, and the source rectangle behind it
    dx0, dy0 = max(0, int(math.floor(x))), max(0, int(math.floor(y)))
    dx1, dy1 = min(W, int(math.ceil(x + w * scale))), min(H, int(math.ceil(y + h * scale)))
    if dx1 <= dx0 or dy1 <= dy0:
        return
    sx0, sy0 = max(0, int((dx0 - x) / scale) - 2), max(0, int((dy0 - y) / scale) - 2)
    sx1, sy1 = min(w, int((dx1 - x) / scale) + 3), min(h, int((dy1 - y) / scale) + 3)
    if sx1 <= sx0 or sy1 <= sy0:
        return
    src = rgba[sy0:sy1, sx0:sx1]
    m = np.array([[scale, 0, x + sx0 * scale - dx0], [0, scale, y + sy0 * scale - dy0]], np.float32)
    out = cv2.warpAffine(src, m, (dx1 - dx0, dy1 - dy0), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=(0, 0, 0, 0))
    dst = canvas[dy0:dy1, dx0:dx1]
    split = out.shape[0]
    if solid is not None and solid < h and x < dx0 - 1 and x + w * scale > dx1 + 1:
        # rows sampled wholly from the opaque rows are copied
        split = max(0, min(split, int(math.ceil(y + (solid + 1) * scale)) - dy0))
        dst[split:] = out[split:, :, :3]
    core.blend_premult(dst[:split], out[:split], opacity)


class Backdrop:
    """A setting rendered in one look, drawn under any camera with parallax.

    The plates are rendered when the backdrop is made; [`Backdrop.draw`]
    only places them. A view is `(cx, cy, zoom)` in stage pixels, as the
    camera gives it.
    """

    def __init__(self, scenery: Scenery, look: str):
        self.scenery = scenery
        self.look = look
        self.plates = render_layers(scenery, look)

    def place(self, depth: float, view: tuple[float, float, float]) -> tuple[float, float, float]:
        """Where a layer of `depth` puts its layer-coordinate origin on the screen, and its scale."""
        cx, cy, zoom = view
        w, h = self.scenery.w, self.scenery.h
        zk = 1 + depth * (zoom - 1)
        ox = (0 - (depth * cx + (1 - depth) * w / 2)) * zk + w / 2
        oy = (0 - (depth * cy + (1 - depth) * h / 2)) * zk + h / 2
        return ox, oy, zk

    def draw(self, canvas: np.ndarray, view: tuple[float, float, float], f: float, front: bool = False) -> None:
        """Draw the layers behind the actors (or, with `front`, the layer before them) for a view at frame `f`.

        A layer stops at the row from which a nearer one is opaque across the
        whole frame (the ground below the horizon), since it would be
        covered there.
        """
        H, W = canvas.shape[:2]
        placed = []
        for plate in self.plates:
            if (plate.depth > 1.0) != front:
                continue
            ox, oy, zk = self.place(plate.depth, view)
            amp, period = plate.bob
            bob = amp * math.sin(2 * math.pi * f / period) if amp else 0.0
            x, y = ox + plate.x * zk, oy + (plate.y + bob) * zk
            if abs(zk - 1.0) < 1e-4:
                x, y = round(x), round(y)
            placed.append((plate, x, y, zk))
        cover = H
        limits = []
        for plate, x, y, zk in reversed(placed):
            limits.append(cover)
            h, w = plate.rgba.shape[:2]
            if plate.solid < h and x <= 0 and x + w * zk >= W and y + h * zk >= H:
                cover = min(cover, int(math.ceil(y + plate.solid * zk)) + 1)
        for (plate, x, y, zk), rows in zip(placed, reversed(limits)):
            blit(canvas, plate.rgba, x, y, zk, plate.solid, rows)


# ------------------------------------------------------------------ weather


WEATHER = ("rain", "snow", "leaves", "stars", "fireflies")
"""The kinds of weather."""


def _sprite(cuts: list[Cut], color: Callable[[str], Sequence[float]], look: str, tone: Sequence[float]) -> Piece:
    """One bit of weather painted once: a small paper cut without grain, or a silhouette in `tone`."""
    if look == "paper":
        return paint_paper(cuts, color, PaperLight(cast=(2, 3, 2.0, 0.25), step=(0, 0, 1.0, 0.0), bevel=0.1, pin=0, fiber=0, grain=False))
    return paint_silhouette(cuts, tone)


class Weather:
    """Paper bits falling, drifting, or twinkling over the stage, placed from the frame number alone.

    Each bit has a seeded start, speed, and sway; its position at frame `f`
    is a closed form wrapped around the frame, so frames render
    independently. Bits move on twos, as the rest of the stage does. In the
    shadow look rain, snow, and leaves are silhouettes and stars and
    fireflies glow.
    """

    def __init__(self, kind: str, w: int, h: int, seed: int, look: str, px: float, density: float = 1.0,
                 time: str = "night", colors: Callable[[str], Sequence[float]] | None = None):
        self.kind = kind if kind in WEATHER else "snow"
        self.w, self.h, self.look = w, h, look
        rng = np.random.default_rng(seed)
        area = w * h / (1080 * 1920)
        count = {"rain": 140, "snow": 110, "leaves": 26, "stars": 40, "fireflies": 26}[self.kind]
        n = max(4, int(count * density * (0.6 + 0.4 * area)))
        self.n = n
        self.x0 = rng.uniform(0, w, n)
        self.y0 = rng.uniform(0, h, n)
        self.speed = rng.uniform(0.6, 1.4, n)
        self.phase = rng.uniform(0, 2 * np.pi, n)
        self.variant = rng.integers(0, 4, n)
        self.depth = rng.uniform(0.6, 1.3, n)
        colors = colors or paper_colors(time if time in TIMES else "night", "front")
        tone = MOODS[time].ink if (look != "paper" and time in MOODS) else (20, 20, 24)
        s = px / 540.0
        self.sprites: list[Piece] = []
        for v in range(4):
            if self.kind == "rain":
                ln = (26 + 8 * v) * s
                cuts = [Cut(poly((0, 0), (2.4 * s, 0), (-4 * s, ln), (-6 * s, ln)), "white" if look == "paper" else "rain", "clean", False)]
                sp = _sprite(cuts, lambda m: (226, 236, 240), look, core.mix(tone, MOODS[time].haze, 0.5) if look != "paper" else tone)
            elif self.kind == "snow":
                r = (4 + 2 * v) * s
                cuts = [Cut(rough(ellipse(0, 0, r, r, 12), 0.6, v, 6), "white", "clean", False)]
                sp = _sprite(cuts, colors, look, (240, 240, 245) if look != "paper" else tone)
            elif self.kind == "leaves":
                L = (16 + 3 * v) * s
                leaf = smooth_poly([(0, 0), (L * 0.5, -L * 0.3), (L, 0), (L * 0.5, L * 0.3)], 3)
                cuts = [Cut(leaf, ("ochre", "terracotta", "leaf", "rose")[v], "cut", False)]
                sp = _sprite(cuts, colors, look, tone)
            elif self.kind == "stars":
                r = (7 + 3 * v) * s
                cuts = [Cut(np.array([(0, -r), (r * 0.25, -r * 0.25), (r, 0), (r * 0.25, r * 0.25), (0, r), (-r * 0.25, r * 0.25), (-r, 0), (-r * 0.25, -r * 0.25)], np.float32), "star", "clean", False)]
                sp = paint_silhouette(cuts, (255, 246, 214), glow=((255, 236, 180), 4 * s, 0.7)) if look != "paper" else _sprite(cuts, colors, look, tone)
            else:
                r = (3 + v) * s
                cuts = [Cut(ellipse(0, 0, r, r, 10), "glow", "clean", False)]
                sp = paint_silhouette(cuts, (255, 240, 170), glow=((255, 214, 110), 6 * s, 0.9))
            self.sprites.append(sp)

    def draw(self, canvas: np.ndarray, f: float, opacity: float = 1.0) -> None:
        """Draw the weather for frame `f`, all of it faded to `opacity`."""
        f2 = f - f % 2
        w, h = self.w, self.h
        if self.kind == "rain":
            xs = (self.x0 - f2 * 4.0 * self.speed) % (w + 80) - 40
            ys = (self.y0 + f2 * 34.0 * self.speed) % (h + 80) - 40
            alpha = np.ones(self.n) * 0.75
        elif self.kind == "snow":
            xs = (self.x0 + 18 * np.sin(f2 / 30.0 * self.speed + self.phase) - f2 * 0.4) % (w + 40) - 20
            ys = (self.y0 + f2 * 2.2 * self.speed * self.depth) % (h + 40) - 20
            alpha = np.ones(self.n)
        elif self.kind == "leaves":
            xs = (self.x0 + 40 * np.sin(f2 / 22.0 * self.speed + self.phase) - f2 * 1.6 * self.speed) % (w + 80) - 40
            ys = (self.y0 + f2 * 2.6 * self.speed) % (h + 80) - 40
            alpha = np.ones(self.n)
        elif self.kind == "stars":
            xs, ys = self.x0, self.y0 * 0.55
            alpha = 0.55 + 0.45 * np.sin(f2 / 9.0 * self.speed + self.phase)
        else:
            xs = (self.x0 + 30 * np.sin(f2 / 40.0 * self.speed + self.phase)) % w
            ys = self.h * 0.45 + (self.y0 * 0.5) + 24 * np.sin(f2 / 33.0 * self.speed + self.phase * 2)
            alpha = np.clip(0.5 + 0.5 * np.sin(f2 / 14.0 * self.speed + self.phase), 0, 1)
        for i in range(self.n):
            sp = self.sprites[int(self.variant[i])]
            if sp is None or alpha[i] * opacity <= 0.02:
                continue
            h, w = sp.rgba.shape[:2]
            angle = -float((f2 * 4 * self.speed[i] + self.phase[i] * 57) % 360) if self.kind == "leaves" else 0.0
            core.composite(canvas, sp.rgba, int(xs[i] + sp.x) + w / 2, int(ys[i] + sp.y) + h / 2, angle=angle, opacity=float(alpha[i]) * opacity)

