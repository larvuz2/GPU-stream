# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Evidence Board ("board"): a corkboard of pinned evidence joined by red string, and a camera that flies pin to pin.

The world is one large corkboard in a wooden frame on a dark wall. Pieces
arrive pinned to it on their words: Polaroids, typed index cards, newspaper
clippings, and sticky notes, each held by a push pin; red string runs from
pin to pin, drawn along on its word and hanging in a catenary; rubber stamps
and marker circles mark what matters. For true crime, mysteries, and "how X
connects to Y".

**Cork.** Cork is pressed granules: `cork` layers two sizes of granule
(random fields upsampled, so each granule is a soft-edged blob), a broad
tonal drift, and sparse dark pores, mapped through a ramp of three cork
browns. Everything is seeded, so the same board comes back every render.
`frame` lays a mitered wooden frame (grain running along each side, a
lighter bevel inside, a shadow cast onto the cork) where the board ends,
with the wall beyond, so a wide shot never shows a blank edge.

**String.** A string pinned at both ends with some slack hangs in a
catenary, `y = a cosh((x - m) / a) + c`. `catenary` solves for `a` from the
string's length (`slack` times the straight distance) by bisection on
`sinh(z) / z = sqrt(L^2 - v^2) / h`, then places the curve through both pins.
The string sways by breathing its slack and swinging its belly sideways a
little, slowly and on twos (`sway`); it is drawn along from the first pin to
the second over its arrival, then stays.

**Pieces.** Every piece is drawn once, at the resolution the deepest zoom
needs, as a straight-alpha RGBA picture with its own soft shadow
(`shadowed`), and its pin's position recorded, so a frame only warps
finished pictures. Pictures inside Polaroids and clippings are a picture
file the person brought (through `cutroom motion piece` or their own photo)
or a built-in subject drawn as a neutral silhouette (`subject`): never a
real person's likeness.
"""

from __future__ import annotations

import math
import os
from collections.abc import Callable
from dataclasses import dataclass
from functools import lru_cache
from typing import Any

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from .. import core
from ..camera import LADDER, deepest_zoom, framed_view, framed_world, master_scale, rung
from ..core import Palette, Style, font, noise, resolve, rng
from ..elements import Ctx, Element, SoundEvent, kind
from ..timing import fake_timing

COLORS: dict[str, tuple[int, int, int]] = {
    "cork": (184, 134, 84),
    "cork-dark": (122, 80, 44),
    "cork-light": (214, 170, 116),
    "wood": (112, 72, 40),
    "wall": (38, 34, 31),
    "paper": (244, 239, 228),
    "white": (250, 248, 242),
    "newsprint": (232, 225, 207),
    "sticky": (246, 214, 92),
    "ink": (28, 28, 28),
    "string": (198, 40, 40),
    "rule": (160, 182, 200),
    "pin-red": (198, 40, 40),
    "pin-yellow": (232, 178, 44),
    "pin-blue": (44, 92, 150),
    "pin-green": (56, 128, 76),
    "pin-white": (236, 234, 228),
}
"""The board's palette by role: cork, paper, ink, and the string's red, which the stamps and the red pins share."""


def ramp(t: np.ndarray, stops: list[tuple[float, tuple[int, int, int]]]) -> np.ndarray:
    """Colors for values `t` along a ramp of (position, color) stops, as float32 RGB."""
    xs = [s[0] for s in stops]
    out = np.empty((*t.shape, 3), np.float32)
    for c in range(3):
        out[..., c] = np.interp(t, xs, [s[1][c] for s in stops])
    return out


TILE = 960
"""The side of the square, seamless cork tile the board repeats; it divides by every granule size used."""


def tile_noise(cell: int, gen: np.random.Generator, size: int = TILE) -> np.ndarray:
    """Seamless smooth noise in about -1..1 on a size x size torus, a random value every `cell` pixels (`cell` divides `size`)."""
    g = size // cell
    grid = np.pad(gen.standard_normal((g, g)).astype(np.float32), 2, mode="wrap")
    big = cv2.resize(grid, ((g + 4) * cell, (g + 4) * cell), interpolation=cv2.INTER_CUBIC)
    return np.clip(big[2 * cell : 2 * cell + size, 2 * cell : 2 * cell + size] / 1.2, -1.5, 1.5)


@lru_cache(maxsize=4)
def cork_tile(seed: object = "cork") -> np.ndarray:
    """The cork tile as ramp positions 0..255 (uint8): fine and coarse granules, and dark pores."""
    gen = rng("cork", seed)
    t = 0.5 + 0.17 * tile_noise(2, gen) + 0.2 * tile_noise(4, gen) + 0.06 * tile_noise(12, gen)
    pores = gen.random((TILE, TILE), dtype=np.float32) > 0.993
    pores = cv2.dilate(pores.astype(np.uint8), np.ones((2, 2), np.uint8)).astype(bool)
    t[pores] *= 0.55
    return np.clip(t * 255, 0, 255).astype(np.uint8)


@lru_cache(maxsize=4)
def _cork_lut() -> np.ndarray:
    """The ramp of cork browns as a 256-entry lookup table for `cv2.LUT`."""
    stops = [(0.05, COLORS["cork-dark"]), (0.5, COLORS["cork"]), (0.95, COLORS["cork-light"])]
    table = ramp(np.linspace(0, 1, 256, dtype=np.float32), stops)
    return np.clip(table + 0.5, 0, 255).astype(np.uint8).reshape(256, 1, 3)


def cork(w: int, h: int, seed: object = "cork") -> np.ndarray:
    """A corkboard texture, uint8 RGB h x w: the seamless granule tile repeated under a broad tonal drift.

    The granules repeat every `TILE` pixels, which the eye cannot find in a
    field of random grains; the drift does not repeat, so the board's tone
    wanders across its whole width the way a real board's does. The board
    is colored a band of `TILE` rows at a time, so only the drift is ever
    held at full size in floats.
    """
    gen = rng("cork-drift", seed)
    small = (noise(h // 16 + 2, w // 16 + 2, 16, gen) * 20).astype(np.float32)
    drift = cv2.resize(small, (w + 32, h + 32), interpolation=cv2.INTER_LINEAR)
    tile = cork_tile(seed)
    out = np.empty((h, w, 3), np.uint8)
    for y0 in range(0, h, TILE):
        y1 = min(h, y0 + TILE)
        index = np.tile(tile[: y1 - y0], (1, w // TILE + 1))[:, :w].astype(np.int16)
        index += drift[y0:y1, :w].astype(np.int16)
        index = np.clip(index, 0, 255).astype(np.uint8)
        out[y0:y1] = cv2.LUT(cv2.merge([index, index, index]), _cork_lut())
    return out


def frame(canvas: np.ndarray, inner: tuple[int, int, int, int], width: int, seed: object = "frame") -> None:
    """Paint a mitered wooden frame around `inner` (left, top, right, bottom) on a uint8 canvas, the wall beyond it, and the frame's shadow on the cork.

    The wood, the lip's shade on the cork, and the board's shadow on the
    wall are painted in the ring along the frame and the plain wall beyond
    is a tile copied in (`core.paint_frame`). The grain is a function of
    the canvas position (a tile looked up by coordinates, a wander along
    each side), so the bands meet without a seam.
    """
    h, w = canvas.shape[:2]
    left, top, right, bottom = inner
    gen = rng("frame", seed)
    grain_tile = tile_noise(4, gen)
    wall_tile = tile_noise(32, gen)
    wander = noise(4, max(h, w) + 2, 90.0, gen)
    wall = np.array(COLORS["wall"], np.float32)
    wood_stops = [(0.0, (70, 42, 22)), (0.5, COLORS["wood"]), (1.0, (156, 108, 66))]
    lip_reach = 36
    shadow_reach = 90
    plain = np.clip(wall * (1 + 0.05 * wall_tile)[..., None] + 0.5, 0, 255).astype(np.uint8)

    def paint(region: np.ndarray, yy: np.ndarray, xx: np.ndarray, dx: np.ndarray, dy: np.ndarray) -> np.ndarray:
        """One band of the ring: shaded cork inside, wood in the frame, the wall in the board's shadow beyond."""
        outside = np.maximum(dx, dy)
        inside = outside <= 0
        lip = np.clip(1 - (-outside) / lip_reach, 0, 1) ** 1.6
        shaded = region * (1 - 0.42 * lip)[..., None]
        wall_tex = wall * (1 + 0.05 * wall_tile[yy % TILE, xx % TILE])[..., None]
        board_shadow = np.clip(1 - (outside - width) / shadow_reach, 0, 1) ** 2
        wall_tex *= (1 - 0.45 * board_shadow)[..., None]
        vertical = dx > dy
        side = np.where(vertical, np.where(xx < left, 0, 1), np.where(yy < top, 2, 3))
        along = np.where(vertical, yy, xx)
        across = np.where(vertical, dx, dy)
        bend = wander[side, np.clip(along, 0, wander.shape[1] - 1)]
        streak = np.sin(across * 0.9 + 3.0 * bend) * 0.5
        figure = 0.5 + 0.18 * streak + 0.1 * grain_tile[yy % TILE, xx % TILE]
        wood = ramp(figure, wood_stops)
        depth = across / width
        bevel = np.where(depth < 0.18, 1.25, np.where(depth > 0.85, 0.7, 1.0)).astype(np.float32)
        wood *= bevel[..., None]
        wood[np.abs(dx - dy) < 1.2] *= 0.6
        ring = (outside > 0) & (outside <= width)
        return np.where(inside[..., None], shaded, np.where(ring[..., None], wood, wall_tex))

    core.paint_frame(canvas, inner, lip_reach, width + shadow_reach, plain, paint)


def paper_texture(h: int, w: int, color: tuple[int, int, int], gen: np.random.Generator, grain: float = 5.0) -> np.ndarray:
    """A sheet of paper of a color, float32 RGB: fine fiber noise, a faint tonal drift, and slightly darker edges.

    Not `core.sheet`, whose coarser mottle and unshaded edges read as a
    different paper at a close shot, and which comes back finished as uint8
    RGBA; a piece is typed onto this float picture first, and gets its edge
    and shadow last (`finish`).
    """
    base = np.array(color, np.float32)
    fiber = noise(h, w, 1.5, gen) * grain + noise(h, w, 40, gen) * grain * 0.8
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    edge = np.minimum(np.minimum(xx, w - 1 - xx), np.minimum(yy, h - 1 - yy))
    darken = 1 - 0.07 * np.clip(1 - edge / (0.05 * min(h, w) + 1), 0, 1)
    return (base + fiber[..., None]) * darken[..., None]


def to_piece(rgb: np.ndarray, alpha: np.ndarray | None = None) -> np.ndarray:
    """A float RGB picture (and an optional float 0..1 alpha) as a uint8 RGBA piece."""
    h, w = rgb.shape[:2]
    out = np.empty((h, w, 4), np.uint8)
    out[..., :3] = np.clip(rgb + 0.5, 0, 255).astype(np.uint8)
    out[..., 3] = 255 if alpha is None else np.clip(alpha * 255 + 0.5, 0, 255).astype(np.uint8)
    return out


def draw_text(
    rgb: np.ndarray,
    xy: tuple[float, float],
    text: str,
    face: ImageFont.FreeTypeFont,
    color: tuple[int, int, int],
    anchor: str = "la",
    opacity: float = 1.0,
    stroke: int = 0,
) -> None:
    """Write text onto a float RGB picture in place, anti-aliased, at `xy` by Pillow's `anchor`; only the line's own rectangle is touched."""
    h, w = rgb.shape[:2]
    x0, y0, x1, y1 = face.getbbox(text, anchor=anchor, stroke_width=stroke)
    left, top = max(0, int(math.floor(xy[0] + x0)) - 2), max(0, int(math.floor(xy[1] + y0)) - 2)
    right, bottom = min(w, int(math.ceil(xy[0] + x1)) + 2), min(h, int(math.ceil(xy[1] + y1)) + 2)
    if left >= right or top >= bottom:
        return
    mask = Image.new("L", (right - left, bottom - top), 0)
    ImageDraw.Draw(mask).text((xy[0] - left, xy[1] - top), text, font=face, fill=255, anchor=anchor, stroke_width=stroke, stroke_fill=255)
    a = np.asarray(mask, np.float32)[..., None] / 255.0 * opacity
    region = rgb[top:bottom, left:right]
    region[:] = region * (1 - a) + np.array(color, np.float32) * a


# --- pictures ---------------------------------------------------------------


def _poly(draw: ImageDraw.ImageDraw, points: list[tuple[float, float]], fill: int) -> None:
    """Fill a polygon on a grayscale drawing."""
    draw.polygon([(float(x), float(y)) for x, y in points], fill=fill)


SUBJECTS = ("person", "house", "car", "building", "tree", "boat")
"""The built-in picture subjects, each a neutral silhouette drawn in code."""


def subject(kind: str, size: int, seed: object = 0) -> np.ndarray:
    """A built-in subject as a grayscale photograph, float32 0..255, size x size.

    A soft backdrop (a wall behind a person, sky over ground behind a
    thing), a dark silhouette, and a little blur: the look of a snapshot,
    never a likeness. `seed` varies the person's hair and build.
    """
    gen = rng("subject", kind, seed)
    ss = 2
    n = size * ss
    yy = np.linspace(0, 1, n, dtype=np.float32)[:, None]
    if kind == "person":
        back = 190 - 50 * yy + 0 * yy.T
    else:
        horizon = 0.68
        sky = 205 - 40 * yy / horizon
        ground = 150 - 40 * (yy - horizon) / (1 - horizon)
        back = np.where(yy < horizon, sky, ground) + 0 * yy.T
    back = back + noise(n, n, 60 * ss, gen) * 12
    img = Image.new("L", (n, n), 0)
    d = ImageDraw.Draw(img)

    def s(v: float) -> float:
        return v * n

    dark = 255
    if kind == "person":
        build = gen.uniform(0.94, 1.08)
        hair = int(gen.integers(0, 4))
        cx = 0.5 + gen.uniform(-0.03, 0.03)
        sw = 0.33 * build
        d.rounded_rectangle([s(cx - sw), s(0.75), s(cx + sw), s(1.3)], radius=s(0.15), fill=dark)
        d.rectangle([s(cx - 0.085), s(0.58), s(cx + 0.085), s(0.8)], fill=dark)
        d.ellipse([s(cx - 0.13), s(0.29), s(cx + 0.13), s(0.64)], fill=dark)
        d.ellipse([s(cx - 0.15), s(0.43), s(cx - 0.105), s(0.53)], fill=dark)
        d.ellipse([s(cx + 0.105), s(0.43), s(cx + 0.15), s(0.53)], fill=dark)
        if hair == 1:
            d.ellipse([s(cx - 0.155), s(0.26), s(cx + 0.155), s(0.52)], fill=dark)
            _poly(d, [(s(cx - 0.155), s(0.4)), (s(cx + 0.155), s(0.4)), (s(cx + 0.2), s(0.77)), (s(cx - 0.2), s(0.77))], dark)
        elif hair == 2:
            d.ellipse([s(cx - 0.145), s(0.27), s(cx + 0.145), s(0.47)], fill=dark)
        elif hair == 3:
            for hx, hy in ((-0.1, 0.34), (-0.04, 0.29), (0.04, 0.29), (0.1, 0.34), (0.0, 0.31)):
                d.ellipse([s(cx + hx - 0.07), s(hy - 0.06), s(cx + hx + 0.07), s(hy + 0.08)], fill=dark)
    elif kind == "house":
        _poly(d, [(s(0.18), s(0.5)), (s(0.5), s(0.24)), (s(0.82), s(0.5))], dark)
        d.rectangle([s(0.24), s(0.48), s(0.76), s(0.8)], fill=dark)
        d.rectangle([s(0.64), s(0.28), s(0.71), s(0.42)], fill=dark)
        d.rectangle([s(0.32), s(0.56), s(0.43), s(0.66)], fill=90)
        d.rectangle([s(0.53), s(0.6), s(0.64), s(0.8)], fill=150)
    elif kind == "car":
        d.rounded_rectangle([s(0.1), s(0.55), s(0.9), s(0.72)], radius=s(0.05), fill=dark)
        _poly(d, [(s(0.26), s(0.56)), (s(0.36), s(0.42)), (s(0.64), s(0.42)), (s(0.76), s(0.56))], dark)
        _poly(d, [(s(0.31), s(0.55)), (s(0.38), s(0.46)), (s(0.49), s(0.46)), (s(0.49), s(0.55))], 110)
        _poly(d, [(s(0.52), s(0.55)), (s(0.52), s(0.46)), (s(0.62), s(0.46)), (s(0.7), s(0.55))], 110)
        for wx in (0.28, 0.72):
            d.ellipse([s(wx - 0.08), s(0.64), s(wx + 0.08), s(0.8)], fill=dark)
            d.ellipse([s(wx - 0.035), s(0.685), s(wx + 0.035), s(0.755)], fill=140)
    elif kind == "building":
        d.rectangle([s(0.3), s(0.12), s(0.7), s(0.9)], fill=dark)
        d.rectangle([s(0.12), s(0.42), s(0.3), s(0.9)], fill=220)
        d.rectangle([s(0.7), s(0.32), s(0.88), s(0.9)], fill=220)
        for row in range(8):
            for col in range(3):
                if gen.random() < 0.55:
                    x0, y0 = 0.35 + col * 0.11, 0.17 + row * 0.085
                    d.rectangle([s(x0), s(y0), s(x0 + 0.06), s(y0 + 0.045)], fill=120)
    elif kind == "tree":
        d.rectangle([s(0.46), s(0.5), s(0.54), s(0.86)], fill=dark)
        for _ in range(9):
            cx, cy, r = gen.uniform(0.32, 0.68), gen.uniform(0.2, 0.5), gen.uniform(0.1, 0.17)
            d.ellipse([s(cx - r), s(cy - r), s(cx + r), s(cy + r)], fill=dark)
    elif kind == "boat":
        _poly(d, [(s(0.18), s(0.66)), (s(0.82), s(0.66)), (s(0.72), s(0.78)), (s(0.28), s(0.78))], dark)
        d.rectangle([s(0.49), s(0.2), s(0.52), s(0.66)], fill=dark)
        _poly(d, [(s(0.53), s(0.22)), (s(0.53), s(0.62)), (s(0.78), s(0.62))], 200)
        _poly(d, [(s(0.48), s(0.26)), (s(0.48), s(0.62)), (s(0.26), s(0.62))], 170)
    else:
        raise KeyError(f"no built-in subject {kind!r}; choose one of {', '.join(SUBJECTS)}")
    sil = np.asarray(img, np.float32) / 255.0
    sil = cv2.GaussianBlur(sil, (0, 0), 1.2 * ss)
    tone = 40.0 + noise(n, n, 20 * ss, gen) * 6
    photo = back * (1 - sil) + tone * sil
    yy2, xx2 = np.mgrid[0:n, 0:n].astype(np.float32) / n - 0.5
    vignette = 1 - 0.5 * (xx2**2 + yy2**2)
    photo = photo * vignette
    photo = cv2.resize(photo, (size, size), interpolation=cv2.INTER_AREA)
    photo += gen.standard_normal((size, size)).astype(np.float32) * 6
    return np.clip(photo, 0, 255)


def load_picture(path: str | os.PathLike, size: tuple[int, int]) -> np.ndarray:
    """A picture file cropped to fill `size` (w, h) from its center, as float32 RGB."""
    w, h = size
    with Image.open(path) as im:
        im = im.convert("RGB")
        scale = max(w / im.width, h / im.height)
        im = im.resize((max(w, round(im.width * scale)), max(h, round(im.height * scale))), Image.LANCZOS)
        left, top = (im.width - w) // 2, (im.height - h) // 2
        return np.asarray(im.crop((left, top, left + w, top + h)), np.float32)


def picture(source: str | os.PathLike | None, size: tuple[int, int], seed: object = 0) -> np.ndarray:
    """What a piece shows, as float32 grayscale: a built-in subject by name, a picture file by path, or a flat gray for nothing (for measuring a layout).

    A name is only ever a subject (`subject` raises `KeyError` for any
    other), never opened as a file: a scene's picture file arrives as the
    path its `file` field passed the project folder's gate with
    (`Scene.path`), which is the only way a piece reads the disk.
    """
    w, h = size
    if source is None:
        return np.full((h, w), 128.0, np.float32)
    if isinstance(source, os.PathLike):
        return load_picture(source, size) @ np.array([0.299, 0.587, 0.114], np.float32)
    side = max(w, h)
    square = subject(source, side, seed)
    top, left = (side - h) // 2, (side - w) // 2
    return square[top : top + h, left : left + w]


def faded(gray: np.ndarray, gen: np.random.Generator) -> np.ndarray:
    """A grayscale picture as an aged print: lifted blacks, a warm tint, and grain, float32 RGB."""
    g = 28 + gray * 0.8
    tint = np.array([1.0, 0.95, 0.85], np.float32)
    out = g[..., None] * tint
    out += gen.standard_normal(gray.shape).astype(np.float32)[..., None] * 4
    return out


# --- pieces -----------------------------------------------------------------


Rect = tuple[float, float, float, float]
"""A rectangle as `(x0, y0, x1, y1)`."""


@dataclass
class Piece:
    """A drawn piece: its RGBA picture (shadow included), where its pin goes, the paper's own rectangle, and the rectangles its text covers.

    Every coordinate is in the picture's pixels; `scale` is how many of them
    a world pixel is. `text` lets a layout keep string off what is written.
    """

    rgba: np.ndarray
    pin: tuple[float, float]
    scale: float
    box: Rect
    text: list[Rect]


def text_rect(face: ImageFont.FreeTypeFont, xy: tuple[float, float], text: str, anchor: str = "la") -> Rect:
    """The rectangle a line of text set at `xy` by Pillow's `anchor` covers."""
    x0, y0, x1, y1 = face.getbbox(text, anchor=anchor)
    return (xy[0] + x0, xy[1] + y0, xy[0] + x1, xy[1] + y1)


def finish(
    rgb: np.ndarray,
    alpha: np.ndarray | None,
    scale: float,
    pin: tuple[float, float],
    text: list[Rect],
    lift: float = 1.0,
) -> Piece:
    """A paper picture as a finished `Piece`: its drop shadow added and every coordinate moved to match.

    `lift` deepens the shadow of paper that stands off the board (a sticky
    note's curling edge).
    """
    h, w = rgb.shape[:2]
    rgba = core.with_shadow(to_piece(rgb, alpha), (3 * scale * lift, 6 * scale * lift), 5 * scale * lift, 0.45)
    ox, oy = (rgba.shape[1] - w) // 2, (rgba.shape[0] - h) // 2
    moved = [(x0 + ox, y0 + oy, x1 + ox, y1 + oy) for x0, y0, x1, y1 in text]
    return Piece(rgba, (pin[0] + ox, pin[1] + oy), scale, (ox, oy, ox + w, oy + h), moved)


def polaroid(source: str | os.PathLike | None, caption: str = "", width: float = 300, scale: float = 1.0, seed: object = 0) -> Piece:
    """An instant photo: a white frame with a deep bottom border, a faded print, and a handwritten caption at the largest size that fits the border (`core.fit_text`)."""
    gen = rng("polaroid", seed, source, caption)
    w = int(round(width * scale))
    side = int(round(w * 0.86))
    border = (w - side) // 2
    h = border + side + int(round(w * 0.27))
    rgb = paper_texture(h, w, COLORS["white"], gen, grain=3.0)
    gray = picture(source, (side, side), seed)
    print_ = faded(gray, gen)
    inset = rgb[border : border + side, border : border + side]
    inset[:] = print_
    inset[:2] *= 0.8
    inset[:, :2] *= 0.85
    text = []
    if caption:
        band = h - border - side
        size, lines = core.fit_text(caption, "hand", w * 0.9, band * 0.8, largest=int(w * 0.13), smallest=8)
        face = font("hand", size)
        x = w / 2 + gen.uniform(-4, 4) * scale
        for k, line in enumerate(lines):
            at = (x, border + side + band * 0.52 + (k - (len(lines) - 1) / 2) * size * 1.1)
            draw_text(rgb, at, line, face, COLORS["ink"], "mm", 0.92)
            text.append(text_rect(face, at, line, "mm"))
    return finish(rgb, None, scale, (w / 2, border * 0.55), text)


def photo(source: str | os.PathLike | None, width: float = 360, aspect: float = 0.7, scale: float = 1.0, seed: object = 0) -> Piece:
    """A snapshot print: a thin white border, a faded print, and a faint gloss across it.

    `aspect` is its height over its width (0.7 is a landscape print, 1.4 a
    portrait one).
    """
    gen = rng("photo", seed, str(source), aspect)
    w = int(round(width * scale))
    h = int(round(w * aspect))
    border = max(2, int(round(w * 0.035)))
    rgb = paper_texture(h, w, COLORS["white"], gen, grain=2.5)
    inner = rgb[border : h - border, border : w - border]
    inner[:] = faded(picture(source, (w - 2 * border, h - 2 * border), seed), gen)
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    band = (xx / w * 0.8 + yy / h * 0.6) - gen.uniform(0.45, 0.75)
    rgb += (np.exp(-((band / 0.12) ** 2)) * 16)[..., None]
    return finish(rgb, None, scale, (w / 2, border * 0.5), [])


def index_card(lines: list[str], title: str = "", width: float = 420, scale: float = 1.0, seed: object = 0) -> Piece:
    """A ruled index card typed in Courier Prime: an optional bold title above the red rule, then one ruled line per text line.

    Text is wrapped to the card's width and the card is as tall as its lines
    need (at least the proportions of a 5 by 3 card). The pin goes through
    the clear band above the title, so string leaving it sideways does not
    cross the type.
    """
    gen = rng("card", seed, title, tuple(lines))
    w = int(round(width * scale))
    size = int(w * 0.058)
    face = font("type", size)
    rows: list[str] = []
    for line in lines:
        rows += core.wrap(line, "type", size, w * 0.86)
    pitch = int(size * 1.55)
    head = int(pitch * (2.3 if title else 1.6))
    h = max(int(w * 0.6), head + pitch * (len(rows) + 1))
    rgb = paper_texture(h, w, COLORS["paper"], gen, grain=3.0)
    rule = np.array(COLORS["rule"], np.float32)
    for k in range(1, (h - head) // pitch + 1):
        y = head + k * pitch
        rgb[y : y + max(1, int(scale)), :] = rgb[y : y + max(1, int(scale)), :] * 0.4 + rule * 0.6
    red = np.array(COLORS["string"], np.float32)
    thick = max(2, int(2 * scale))
    rgb[head : head + thick, :] = rgb[head : head + thick, :] * 0.25 + red * 0.75
    margin = w * 0.07
    text = []
    if title:
        bold = font("type-bold", size)
        at = (margin, head - pitch * 0.3)
        draw_text(rgb, at, title.upper(), bold, COLORS["ink"], "ls", 0.95)
        text.append(text_rect(bold, at, title.upper(), "ls"))
    for k, row in enumerate(rows):
        at = (margin + gen.uniform(-1, 1) * scale, head + (k + 1) * pitch - pitch * 0.22)
        draw_text(rgb, at, row, face, COLORS["ink"], "ls", gen.uniform(0.82, 0.95))
        if row:
            text.append(text_rect(face, at, row, "ls"))
    return finish(rgb, None, scale, (w / 2, pitch * 0.5), text)


def torn_alpha(h: int, w: int, sides: str, depth: float, gen: np.random.Generator) -> np.ndarray:
    """A sheet's alpha with torn `sides` (any of `l t r b`): a jagged edge `depth` pixels deep, fine teeth over a slow wander."""
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    alpha = np.ones((h, w), np.float32)
    for side in sides:
        length = h if side in "lr" else w
        slow = noise(1, length, 40, gen)[0]
        teeth = gen.random(length).astype(np.float32)
        teeth = np.convolve(teeth, np.ones(3) / 3, mode="same")
        edge = depth * (0.55 + 0.25 * slow + 0.35 * teeth)
        if side == "l":
            d = xx - edge[:, None]
        elif side == "r":
            d = (w - 1 - xx) - edge[:, None]
        elif side == "t":
            d = yy - edge[None, :]
        else:
            d = (h - 1 - yy) - edge[None, :]
        alpha = np.minimum(alpha, np.clip(d + 0.5, 0, 1))
    return alpha


def clipping(
    headline: str,
    dek: str = "",
    source: str | os.PathLike | None = None,
    width: float = 460,
    scale: float = 1.0,
    seed: object = 0,
    date: str = "",
) -> Piece:
    """A newspaper clipping: a serif headline, an italic dek, a date line, a halftone picture, and columns of text lines, torn at the edges.

    The text columns are drawn as gray lines of word-length dashes, which
    read as newsprint at any size without inventing an article. The pin goes
    through a clear margin above the headline.
    """
    gen = rng("clipping", seed, headline, dek)
    w = int(round(width * scale))
    margin = int(w * 0.06)
    inner = w - 2 * margin
    head_face = font("serif", int(w * 0.12))
    heads = core.wrap(headline.upper(), "serif", head_face.size, inner)
    while len(heads) > 3 and head_face.size > 10:
        head_face = font("serif", head_face.size - 4)
        heads = core.wrap(headline.upper(), "serif", head_face.size, inner)
    head_pitch = int(head_face.size * 0.98)
    dek_face = font("serif-italic", int(w * 0.055))
    deks = core.wrap(dek, "serif-italic", dek_face.size, inner) if dek else []
    dek_pitch = int(dek_face.size * 1.2)
    date_face = font("type", int(w * 0.03))
    y = int(w * 0.13)
    head_top = y
    y += head_pitch * len(heads) + int(w * 0.02)
    dek_top = y
    y += dek_pitch * len(deks) + (int(w * 0.02) if deks else 0)
    date_y = y + int(w * 0.015)
    y += int(w * 0.045) if date else 0
    rule_y = y
    y += int(w * 0.03)
    pic_h = int(inner * 0.5) if source else 0
    text_top = y
    body_h = max(int(w * 0.34), pic_h)
    h = text_top + body_h + margin
    rgb = paper_texture(h, w, COLORS["newsprint"], gen, grain=4.0)
    ink = COLORS["ink"]
    text = []
    for k, line in enumerate(heads):
        at = (margin, head_top + k * head_pitch)
        draw_text(rgb, at, line, head_face, ink, "la", 0.95, stroke=max(1, int(head_face.size / 40)))
        text.append(text_rect(head_face, at, line, "la"))
    for k, line in enumerate(deks):
        at = (margin, dek_top + k * dek_pitch)
        draw_text(rgb, at, line, dek_face, ink, "la", 0.85)
        text.append(text_rect(dek_face, at, line, "la"))
    if date:
        draw_text(rgb, (margin, date_y), date.upper(), date_face, ink, "lm", 0.7)
        text.append(text_rect(date_face, (margin, date_y), date.upper(), "lm"))
    rgb[rule_y : rule_y + max(1, int(scale * 1.5)), margin : w - margin] *= 0.35
    columns = 2
    gap = int(w * 0.035)
    col_x = margin
    col_w = inner
    if source:
        pic_w = int(inner * 0.5)
        gray = picture(source, (pic_w, pic_h), seed)
        paper = rgb[text_top : text_top + pic_h, margin : margin + pic_w]
        cover = 1 - core.halftone(gray, max(3.0, 3.2 * scale)).astype(np.float32)[..., None] / 255.0
        paper[:] = paper * (1 - cover) + np.array(ink, np.float32) * cover
        col_x = margin + pic_w + gap
        col_w = inner - pic_w - gap
        columns = 1
    each = (col_w - gap * (columns - 1)) / columns
    pitch = max(3, int(w * 0.024))
    thick = max(1, int(pitch * 0.42))
    gray_ink = np.array(ink, np.float32)
    for c in range(columns):
        x0 = int(col_x + c * (each + gap))
        for row in range(body_h // pitch):
            yy = text_top + row * pitch + pitch // 2
            x = x0
            end = x0 + int(each) - (int(each * gen.uniform(0.2, 0.6)) if gen.random() < 0.12 else 0)
            while x < end:
                word = int(gen.uniform(0.06, 0.2) * each)
                stop = min(end, x + word)
                band = rgb[yy : yy + thick, x:stop]
                band[:] = band * 0.45 + gray_ink * 0.55
                x = stop + max(2, int(pitch * 0.5))
        text.append((x0, text_top, x0 + each, text_top + body_h))
    alpha = torn_alpha(h, w, "lrtb", max(4.0, w * 0.022), gen)
    rim = (alpha > 0) & (alpha < 1)
    rim = cv2.dilate(rim.astype(np.uint8), np.ones((3, 3), np.uint8)).astype(bool) & (alpha > 0)
    rgb[rim] = rgb[rim] * 0.5 + 255 * 0.5
    return finish(rgb, alpha, scale, (w / 2, w * 0.055), text)


def sticky(text: str, width: float = 280, scale: float = 1.0, seed: object = 0) -> Piece:
    """A square sticky note with a handwritten message, its bottom edge lifting off the board.

    The text is set in the marker hand at the largest size that fits four
    fifths of the note.
    """
    gen = rng("sticky", seed, text)
    w = int(round(width * scale))
    h = w
    rgb = paper_texture(h, w, COLORS["sticky"], gen, grain=3.5)
    yy = np.linspace(0, 1, h, dtype=np.float32)[:, None, None]
    rgb *= 1.03 - 0.1 * yy**3
    rgb[: int(h * 0.16)] *= 0.97
    size, lines = core.fit_text(text, "marker", w * 0.8, h * 0.72, largest=int(w * 0.2), smallest=8, leading=1.08)
    face = font("marker", size)
    pitch = size * 1.08
    top = h * 0.57 - pitch * len(lines) / 2 + pitch * 0.5
    text = []
    for k, line in enumerate(lines):
        at = (w / 2 + gen.uniform(-3, 3) * scale, top + k * pitch)
        draw_text(rgb, at, line, face, COLORS["ink"], "mm", 0.92)
        text.append(text_rect(face, at, line, "mm"))
    return finish(rgb, None, scale, (w / 2, h * 0.08), text, lift=1.4)


def stamp(text: str, size: float = 90, scale: float = 1.0, seed: object = 0, color: tuple[float, float, float] = COLORS["string"]) -> np.ndarray:
    """A rubber stamp's impression in the string red: spaced capitals in a double border, rough and unevenly inked.

    The ink is the stamp's shape times a blotchy coverage (mottled patches
    where the stamp barely touched, never a whole letter lost, fine speckle
    everywhere, and a gradient across it where it was pressed harder on one
    side). It is not rotated here; the scene's `angle` turns it.
    """
    gen = rng("stamp", seed, text)
    face = font("display", int(size * scale))
    label = " ".join(text.upper()) if len(text) < 9 else text.upper()
    tw = face.getlength(label)
    pad = int(size * scale * 0.32)
    line = max(3, int(size * scale * 0.07))
    w = int(tw + 2 * pad + 4 * line)
    h = int(size * scale * 1.1 + 2 * pad)
    mask = Image.new("L", (w, h), 0)
    d = ImageDraw.Draw(mask)
    radius = int(line * 2)
    d.rounded_rectangle([line, line, w - line, h - line], radius=radius, outline=255, width=line)
    gap = int(line * 2.2)
    d.rounded_rectangle([gap, gap, w - gap, h - gap], radius=radius // 2, outline=255, width=max(2, line // 2))
    d.text((w / 2, h / 2 + size * scale * 0.04), label, font=face, fill=255, anchor="mm")
    a = np.asarray(mask, np.float32) / 255.0
    blot = noise(h, w, size * scale * 0.11, gen)
    voids = 0.45 + 0.55 * np.clip((blot + 0.75) * 2.5, 0, 1)
    speck = np.clip(0.82 + 0.4 * gen.random((h, w), dtype=np.float32), 0, 1)
    speck = cv2.GaussianBlur(speck, (3, 3), 0.7)
    press = np.linspace(gen.uniform(0.78, 0.9), 1.0, w, dtype=np.float32)[None, :]
    if gen.random() < 0.5:
        press = press[:, ::-1]
    alpha = a * voids * speck * press
    edge = cv2.GaussianBlur(a, (0, 0), 0.8)
    alpha = np.minimum(alpha, edge + 0.1) * 0.95
    rgb = np.empty((h, w, 3), np.float32)
    rgb[:] = color
    return to_piece(rgb, np.clip(alpha, 0, 1))


def pin_head(color: tuple[int, int, int], radius: float, scale: float = 1.0) -> tuple[np.ndarray, tuple[float, float]]:
    """A round push pin seen from the front: a shaded sphere with a highlight, its needle's shadow, and its own shadow.

    Returns the RGBA picture and the head's center in it, where string ties on.
    """
    r = radius * scale
    ss = 3
    pad = int(r * 2.2)
    n = int(2 * pad)
    big = n * ss
    yy, xx = (np.mgrid[0:big, 0:big].astype(np.float32) + 0.5) / ss - pad
    shadow_c = (r * 0.55, r * 0.75)
    sd = np.hypot((xx - shadow_c[0]) / 1.05, (yy - shadow_c[1]) / 0.9)
    shadow = np.clip(1 - sd / (r * 1.25), 0, 1) ** 1.5 * 0.55
    nx, ny = xx - r * 0.3, yy - r * 0.2
    t = np.clip((nx * 1.2 + ny * 1.4) / (r * 3.2), 0, 1)
    px, py = r * 0.3 + t * r * 1.2, r * 0.2 + t * r * 1.4
    needle = np.clip(1 - np.hypot(xx - px, yy - py) / (r * 0.12), 0, 1) * (t > 0.05) * (t < 0.98) * 0.6
    shadow = np.maximum(shadow, needle)
    d = np.hypot(xx, yy)
    head = np.clip(r - d + 0.5, 0, 1)
    lx, ly = -0.45, -0.55
    nz = np.sqrt(np.clip(1 - (d / r) ** 2, 0, 1))
    lambert = np.clip((xx / r) * lx + (yy / r) * ly + nz * 0.7, 0, 1)
    base = np.array(color, np.float32)
    shade = base * (0.45 + 0.7 * lambert[..., None])
    spec = np.clip(1 - np.hypot(xx + r * 0.38, yy + r * 0.42) / (r * 0.3), 0, 1) ** 1.5
    shade = shade * (1 - spec[..., None]) + 255 * spec[..., None]
    rim = np.clip((d - r * 0.86) / (r * 0.14), 0, 1) * head
    shade *= (1 - 0.3 * rim)[..., None]
    alpha = head + shadow * (1 - head)
    rgb = (shade * head[..., None]) / np.maximum(alpha[..., None], 1e-6)
    rgb = cv2.resize(rgb, (n, n), interpolation=cv2.INTER_AREA)
    alpha = cv2.resize(alpha, (n, n), interpolation=cv2.INTER_AREA)
    return to_piece(rgb, alpha), (pad, pad)


# --- string -----------------------------------------------------------------


def _sinhc_inverse(target: float) -> float:
    """The z > 0 with sinh(z) / z equal to `target` (at least 1), by bisection."""
    if target <= 1.0 + 1e-12:
        return 1e-6
    lo, hi = 1e-9, 1.0
    while math.sinh(hi) / hi < target:
        hi *= 2.0
    for _ in range(80):
        mid = (lo + hi) / 2
        if math.sinh(mid) / mid < target:
            lo = mid
        else:
            hi = mid
    return (lo + hi) / 2


def catenary(p0: tuple[float, float], p1: tuple[float, float], slack: float = 1.05, count: int = 64) -> np.ndarray:
    """The points of a string hanging between two pins (y down), `slack` times longer than the straight line between them.

    The curve is the catenary through both pins with that length: lowest
    where gravity pulls it, never above the line between the pins. A string
    with no slack, or one hanging almost straight up and down, is the
    straight line.
    """
    x0, y0 = float(p0[0]), float(p0[1])
    x1, y1 = float(p1[0]), float(p1[1])
    straight = math.hypot(x1 - x0, y1 - y0)
    flip = x1 < x0
    if flip:
        x0, y0, x1, y1 = x1, y1, x0, y0
    h = x1 - x0
    length = max(slack, 1.0) * straight
    if straight == 0 or slack <= 1.0 or h < 0.02 * straight:
        t = np.linspace(0, 1, count)[:, None]
        pts = np.array([x0, y0]) * (1 - t) + np.array([x1, y1]) * t
        return pts[::-1] if flip else pts
    v_up = -(y1 - y0)
    target = math.sqrt(max(length * length - v_up * v_up, h * h)) / h
    z = _sinhc_inverse(target)
    a = h / (2 * z)
    m = (x0 + x1) / 2 - a * math.asinh(v_up / (2 * a * math.sinh(z)))
    c = -y0 - a * math.cosh((x0 - m) / a)
    xs = np.linspace(x0, x1, count)
    ys = -(a * np.cosh((xs - m) / a) + c)
    ys[0], ys[-1] = y0, y1
    pts = np.stack([xs, ys], axis=1)
    return pts[::-1] if flip else pts


def sway(p0: tuple[float, float], p1: tuple[float, float], slack: float, frame: int, seed: object) -> np.ndarray:
    """A hanging string at a frame: its slack breathing and its belly swinging sideways a little, updated on twos."""
    gen = rng("sway", seed)
    phase, period = gen.uniform(0, 2 * math.pi), gen.uniform(70, 110)
    t = (frame // 2) * 2
    breath = slack + (slack - 1) * 0.12 * math.sin(2 * math.pi * t / period + phase)
    pts = catenary(p0, p1, breath, 72)
    span = math.hypot(p1[0] - p0[0], p1[1] - p0[1])
    s = np.linspace(0, 1, len(pts))
    swing = span * 0.008 * math.sin(2 * math.pi * t / (period * 1.3) + phase * 2)
    pts = pts.copy()
    pts[:, 0] += swing * np.sin(np.pi * s)
    return pts


def draw_string(
    canvas: np.ndarray,
    points: np.ndarray,
    width: float,
    reveal: float = 1.0,
    color: tuple[int, int, int] = COLORS["string"],
) -> None:
    """Draw red string along screen points into a float canvas: a soft shadow, the cord, and a twisted highlight.

    `reveal` (0..1) draws the string from its first point that far along
    its length, the way it is pulled from one pin to the next. The three
    layers are drawn as 8-bit masks over the string's bounding box, and only
    the pixels they touch are blended, since a thin string crossing a wide
    box covers a few percent of it.
    """
    if reveal <= 0 or len(points) < 2:
        return
    pts = core.cut_path(points, min(1.0, reveal))
    if len(pts) < 2:
        return
    h, w = canvas.shape[:2]
    pad = int(width * 4 + 8)
    x0 = max(0, int(pts[:, 0].min()) - pad)
    y0 = max(0, int(pts[:, 1].min()) - pad)
    x1 = min(w, int(pts[:, 0].max()) + pad)
    y1 = min(h, int(pts[:, 1].max()) + pad)
    if x0 >= x1 or y0 >= y1:
        return
    local = pts - (x0, y0)
    rh, rw = y1 - y0, x1 - x0
    thick = max(1, int(round(width)))
    shadow = np.zeros((rh, rw), np.uint8)
    off = np.array([width * 0.6, width * 1.4])
    cv2.polylines(shadow, [np.round((local + off) * 16).astype(np.int32)], False, 255, thick, cv2.LINE_AA, 4)
    shadow = cv2.GaussianBlur(shadow, (0, 0), max(1.0, width * 0.7))
    cord = np.zeros((rh, rw), np.uint8)
    cv2.polylines(cord, [np.round(local * 16).astype(np.int32)], False, 255, thick, cv2.LINE_AA, 4)
    hi = np.zeros((rh, rw), np.uint8)
    if width >= 2.5:
        twist = core.resample(local, max(2.0, width * 1.6))
        normal = np.array([-0.35, -0.6]) * width * 0.25
        tick = max(1, int(width * 0.35))
        for a, b in zip(twist[0::2], twist[1::2]):
            start = np.round((a + normal) * 16).astype(int)
            end = np.round(((a + b) / 2 + normal) * 16).astype(int)
            cv2.line(hi, (int(start[0]), int(start[1])), (int(end[0]), int(end[1])), 255, tick, cv2.LINE_AA, 4)
    touched = (shadow > 2) | (cord > 0)
    region = canvas[y0:y1, x0:x1]
    px = region[touched]
    sa = shadow[touched].astype(np.float32)[:, None] * (0.45 / 255.0)
    ca = cord[touched].astype(np.float32)[:, None] / 255.0
    ha = hi[touched].astype(np.float32)[:, None] * (0.45 / 255.0) * ca
    px *= 1 - sa
    px[:] = px * (1 - ca) + np.array(color, np.float32) * 0.82 * ca
    px[:] = px * (1 - ha) + np.array([236, 120, 110], np.float32) * ha
    region[touched] = px


# --- the style --------------------------------------------------------------

PALETTE = Palette(
    {
        "paper": COLORS["cork"],
        "ink": COLORS["ink"],
        "accent": COLORS["string"],
        "sheet": COLORS["paper"],
        "on-sheet": COLORS["ink"],
        "string": COLORS["string"],
        "cork": COLORS["cork"],
        "newsprint": COLORS["newsprint"],
        "sticky": COLORS["sticky"],
        "white": COLORS["white"],
        "wood": COLORS["wood"],
        "wall": COLORS["wall"],
    }
)
"""The roles a board scene names: `accent` and `string` are the string's red (marker circles and stamps take it too), `sheet` the index cards' paper."""

ITEMS = ("polaroid", "card", "clipping", "sticky", "photo")
"""What a pin can hold."""

PINS = ("red", "yellow", "blue", "green", "white")
"""The push pins' colors."""

PIN_RADIUS = 15.0
"""A push pin's head, in world pixels."""

PIN_DELAY = 3
"""Motion frames between a piece landing and its pin being pushed in."""

FRAME = 64
"""The wooden frame's width, in world pixels."""

MARGIN = 480
"""Cork beyond the outermost piece, in world pixels, unless the scene's `world.margin` says otherwise."""


def tilt(data: dict) -> float:
    """A pinned piece's own lean in degrees, seeded from its id, unless the element sets `angle` itself."""
    if "angle" in data:
        return 0.0
    return core.signed("tilt", str(data.get("id", ""))) * 3.0


def pin_color(data: dict) -> str:
    """A pin's color name: the element's `pin`, else one seeded from its id; raises `KeyError` for an unknown color."""
    name = str(data.get("pin") or PINS[int(core.hash01("pin", str(data.get("id", ""))) * len(PINS))])
    if name not in PINS:
        raise KeyError(f"no pin color {name!r}; pins come in {', '.join(PINS)}")
    return name


def subject_of(data: dict) -> str | None:
    """The built-in subject a pin element's item shows: its `picture`, else a person in a polaroid or photo, else none."""
    if data.get("picture"):
        return str(data["picture"])
    return "person" if data.get("item") in ("polaroid", "photo") else None


def item_piece(item: str, data: dict, scale: float, seed: object, source: str | os.PathLike | None) -> Piece:
    """A pin element's item drawn at a scale from its fields; `source` is what its picture shows (a subject, a file, or nothing)."""
    width = data.get("width")
    if item == "polaroid":
        return polaroid(source, str(data.get("caption", "")), float(width or 300), scale, seed)
    if item == "card":
        lines = data.get("lines") or ([data["text"]] if data.get("text") else [])
        return index_card([str(x) for x in lines], str(data.get("title", "")), float(width or 420), scale, seed)
    if item == "clipping":
        return clipping(str(data.get("headline", "")), str(data.get("dek", "")), source, float(width or 460), scale, seed, str(data.get("date", "")))
    if item == "sticky":
        return sticky(str(data.get("text", "")), float(width or 260), scale, seed)
    if item == "photo":
        return photo(source, float(width or 360), float(data.get("aspect", 0.7)), scale, seed)
    raise KeyError(f"no item {item!r}; a pin holds a {', '.join(ITEMS[:-1])}, or {ITEMS[-1]}")


def shrink(rgba: np.ndarray, factor: float) -> np.ndarray:
    """A straight-alpha piece made `factor` times smaller by area, through premultiplied color so its edges keep no dark fringe."""
    h, w = rgba.shape[:2]
    size = (max(1, int(round(w * factor))), max(1, int(round(h * factor))))
    a = rgba[..., 3:4].astype(np.float32) / 255.0
    pm = np.concatenate([rgba[..., :3].astype(np.float32) * a, a * 255.0], axis=2)
    small = cv2.resize(pm, size, interpolation=cv2.INTER_AREA)
    alpha = small[..., 3:4] / 255.0
    rgb = small[..., :3] / np.maximum(alpha, 1e-6)
    return to_piece(rgb, alpha[..., 0])


Made = tuple[np.ndarray, tuple[float, float]]
"""A piece as the cache keeps it: its RGBA picture and its anchor in the picture's pixels."""


def at_level(ctx: Ctx, el: Element, key: tuple, make: Callable[[float], Made]) -> tuple[Made, float]:
    """A piece at the resolution this frame's zoom needs, and that resolution (picture pixels per world pixel).

    The piece is drawn once at the element's master scale (its deepest zoom,
    `master_scale`) and every smaller resolution is shrunk from that one, a
    `LADDER` step at a time. A frame warps the smallest kept picture that is
    still at least as fine as the screen, so a wide shot never warps a
    picture many times its size, and a resolution change mid-move never
    changes the grain or the line breaks, which come from the one drawing.
    """
    deepest = ctx.piece(("board-deepest",), lambda: deepest_zoom(ctx.scene))
    master = master_scale(deepest * float(el.get("scale", 1.0)))
    k = rung(ctx.scale_of(el), master)

    def top() -> Made:
        return ctx.piece((*key, master, 0), lambda: make(master))

    def level() -> Made:
        rgba, (ax, ay) = top()
        small = shrink(rgba, LADDER**-k)
        return small, (ax * small.shape[1] / rgba.shape[1], ay * small.shape[0] / rgba.shape[0])

    return (top() if k == 0 else ctx.piece((*key, master, k), level)), master / LADDER**k


def lay_made(ctx: Ctx, el: Element, made: Made, scale: float, x: float, y: float, **kw: Any) -> core.Box | None:
    """Put a cached piece for an element with its anchor at a screen point, `scale` being its picture pixels per world pixel."""
    rgba, (ax, ay) = made
    h, w = rgba.shape[:2]
    return ctx.put(el, rgba, x, y, scale=1.0 / scale, anchor=(ax / w, ay / h), **kw)


def _source(ctx: Ctx, el: Element) -> str | os.PathLike | None:
    """What a pin element's picture shows: its `file` beside the scene (through the project folder's gate), or its subject."""
    if el.get("file"):
        return ctx.scene.path(str(el["file"]))
    return subject_of(el.data)


def _pin_events(el: Element, scene: Any) -> list[SoundEvent]:
    """A piece slapping onto the cork, then its pin pushed in."""
    return [SoundEvent("slap", el.at), SoundEvent("pop", el.at + PIN_DELAY, gain=0.6)]


def _head(ctx: Ctx, el: Element, color: str, x: float, y: float, age: float, scale: float, opacity: float) -> None:
    """Push a pin's head in at a screen point: bigger and lifted while it goes in, then flush; `scale` is screen pixels per world pixel."""
    if age < 0 or opacity <= 0:
        return
    made, res = at_level(ctx, el, ("board-head", color), lambda s: pin_head(COLORS[f"pin-{color}"], PIN_RADIUS, s))
    push = 1.0 + 0.5 * (1.0 - core.ease_out(age / 4.0))
    rgba, (ax, ay) = made
    core.composite(ctx.canvas, rgba, x, y, scale=scale * push / res, anchor=(ax / rgba.shape[1], ay / rgba.shape[0]), opacity=opacity * core.clamp01((age + 1) / 2))


def _bare(ref: Any) -> bool:
    """Whether a string's end or turn is a bare place (a pin of its own) rather than an element's pin."""
    return not isinstance(ref, str)


def draw_heads(ctx: Ctx) -> None:
    """Every pin head on screen, above the string: each pinned piece's pin and the bare pins strings turn around.

    One element draws them all, the last string drawn (or the last pinned
    piece where no string is up), so string always runs under a pin's head
    and a pin with several strings tied to it is drawn once.
    """
    for el in ctx.scene.active(ctx.f):
        if el.draw is pin_kind:
            tf = ctx.transform(el, *ctx.screen(el), angle=tilt(el.data))
            _head(ctx, el, pin_color(el.data), tf.x, tf.y, ctx.age(el) - PIN_DELAY, tf.scale, tf.opacity)
        elif el.draw is string_kind:
            refs = [el["from"], *(el.get("via") or []), el["to"]]
            anchors = [ctx.place(r) for r in refs]
            reveal = _pulled(ctx, el)
            fractions = _fractions(anchors)
            for ref, p, frac in zip(refs, anchors, fractions):
                if _bare(ref) and reveal >= frac - 1e-6:
                    x, y = ctx.to_screen(p)
                    age = (reveal - frac) * float(el.get("dur", 14)) if frac > 0 else ctx.age(el)
                    _head(ctx, el, str(el.get("pin", "white")), x, y, age, ctx.scale_of(el), 1.0)


def _last_drawer(ctx: Ctx) -> Element | None:
    """The element that draws the pin heads this frame: the last string up, else the last pinned piece."""
    active = ctx.scene.active(ctx.f)
    strings = [e for e in active if e.draw is string_kind]
    if strings:
        return strings[-1]
    pins = [e for e in active if e.draw is pin_kind]
    return pins[-1] if pins else None


@kind(arrive="slap", sound="slap", fixed=False, text=True, required=("item", "place"), events=_pin_events)
def pin_kind(ctx: Ctx, el: Element) -> None:
    """A piece of evidence pinned to the cork: it slaps on, then its push pin goes in.

    `place` is where the pin goes, in world pixels (the piece hangs from
    it, so it sits below and to both sides of its place); the camera frames
    a pinned piece by its id as a named view (`"view": "p1"`).

    Fields: `item` (`polaroid`, `card`, `clipping`, `sticky`, `photo`);
    `place`; `width` (world px: polaroid 300, card 420, clipping 460, sticky
    260, photo 360); `pin` (`red`, `yellow`, `blue`, `green`, `white`;
    seeded from the id); `angle` (degrees; a small seeded lean otherwise);
    `picture` (a built-in subject: `person`, `house`, `car`, `building`,
    `tree`, `boat`; a polaroid or photo shows a person by default) or `file`
    (a picture beside the scene, shown as a faded print or halftone).
    Polaroid: `caption`. Card: `title`, `lines` (or `text`). Clipping:
    `headline`, `dek`, `date`, `picture`/`file` (optional). Sticky: `text`.
    Photo: `aspect` (height over width, 0.7).
    Example: `{"id": "p1", "kind": "pin", "item": "polaroid", "at": {"word": "photo"}, "until": "end", "place": [500, 500], "picture": "person", "caption": "Who is he?"}`
    """
    item = str(el["item"])
    source = _source(ctx, el)

    def make(scale: float) -> Made:
        piece = item_piece(item, el.data, scale, el.seed, source)
        ctx.piece(("board-writing", el.id), lambda: writing(piece))
        return piece.rgba, piece.pin

    made, res = at_level(ctx, el, ("board-item", el.id), make)
    x, y = ctx.screen(el)
    lay_made(ctx, el, made, res, x, y, angle=tilt(el.data), text=False)
    mark_writing(ctx, el, x, y)
    if _last_drawer(ctx) is el:
        draw_heads(ctx)


def writing(piece: Piece) -> np.ndarray:
    """The corners of every rectangle a piece's writing covers, in world pixels from its pin and unturned, as an `(n, 2)` array."""
    corners = [(a, b) for x0, y0, x1, y1 in piece.text for a, b in ((x0, y0), (x1, y0), (x1, y1), (x0, y1))]
    return (np.array(corners, np.float64).reshape(-1, 2) - piece.pin) / piece.scale


def mark_writing(ctx: Ctx, el: Element, x: float, y: float) -> None:
    """Mark what a pinned piece's writing covers on screen this frame as its text, its pin at the screen point `(x, y)`.

    `check` holds marked text whole inside the safe area wherever the
    camera rests on it, so the mark is the words (`Piece.text`, kept when
    the piece is drawn at its master scale and turned with the piece), not
    the paper around them: a close shot may show the edge of a neighbor's
    paper as long as none of its writing peeks in. A piece with no writing
    marks nothing.
    """
    corners = ctx.piece(("board-writing", el.id), lambda: writing(measured_piece(el.data)))
    if not len(corners):
        return
    screen = ctx.transform(el, x, y, angle=tilt(el.data)).points(corners)
    lo, hi = screen.min(axis=0), screen.max(axis=0)
    ctx.mark(el, core.Box(float(lo[0]), float(lo[1]), float(hi[0]), float(hi[1])), True)


def _fractions(anchors: list[tuple[float, float]]) -> list[float]:
    """How far along a string, 0 to 1, each of its anchors sits (by straight distance)."""
    gaps = [math.hypot(b[0] - a[0], b[1] - a[1]) for a, b in zip(anchors, anchors[1:])]
    total = sum(gaps) or 1.0
    out = [0.0]
    for g in gaps:
        out.append(out[-1] + g / total)
    return out


def string_path(anchors: list[tuple[float, float]], slack: float, frame: int, seed: object) -> np.ndarray:
    """A string's points in world pixels at a frame: a swaying catenary between each pair of anchors in turn."""
    parts = [sway(a, b, slack, frame, (seed, i)) for i, (a, b) in enumerate(zip(anchors, anchors[1:]))]
    return np.vstack([parts[0]] + [p[1:] for p in parts[1:]])


def _pulled(ctx: Ctx, el: Element) -> float:
    """How much of a string is pulled out, 0 to 1."""
    if el.arrive != "draw":
        return 1.0 if ctx.age(el) >= 0 else 0.0
    return core.smoothstep(ctx.reveal(el, float(el.get("dur", 14))))


@kind(arrive="draw", sound="whoosh", fixed=False, required=("from", "to"), layer=3)
def string_kind(ctx: Ctx, el: Element) -> None:
    """Red string pulled from one pin to another, hanging in a slack curve that sways a little.

    `from` and `to` are pinned pieces' ids (the string ties onto their
    pins) or places `[x, y]` (a bare pin of its own); `via` is a list of
    either that it wraps around on the way, which is how a string is led
    round a piece instead of across its writing. String is drawn above every
    piece and under every pin head.

    Fields: `from`, `to`; `via` (list); `slack` (how much longer than
    straight, 1.02); `weight` (world px, 4); `color` (role, `string`); `pin`
    (bare pins' color, `white`); `dur` (frames to pull it across, 14).
    Example: `{"id": "s1", "kind": "string", "at": {"word": "station"}, "until": "end", "from": "p1", "to": "c1"}`
    """
    anchors = [ctx.place(r) for r in [el["from"], *(el.get("via") or []), el["to"]]]
    reveal = _pulled(ctx, el)
    _, opacity, dy = ctx.leaving(el)
    if reveal > 0 and opacity >= 0.5:
        screen = ctx.to_screen(string_path(anchors, float(el.get("slack", 1.02)), ctx.ft, el.seed), (0.0, dy))
        width = max(1.2, float(el.get("weight", 4.0)) * ctx.scale_of(el))
        draw_string(ctx.canvas, screen, width, reveal, ctx.color(el.get("color", "string")))
    if _last_drawer(ctx) is el:
        draw_heads(ctx)


@kind(arrive="slap", sound="slap", fixed=False, text=True, required=("text", "place"), layer=1)
def stamp_kind(ctx: Ctx, el: Element) -> None:
    """A rubber stamp's rough impression, slammed on at an angle, in the string's red unless told otherwise.

    Its ink lies over what is under it, gaps and all, so it reads in the
    string's red even across a black headline or bare cork.

    Fields: `text`; `place`; `size` (world px of its letters, 90); `angle`
    (degrees; a seeded tilt of about -9 otherwise); `color` (role, `accent`).
    Add `"shake": true` for a slam.
    Example: `{"id": "st", "kind": "stamp", "at": {"word": "not"}, "until": "end", "place": [900, 1250], "text": "Unsolved", "shake": 8}`
    """
    color = ctx.color(el.get("color", "accent"))
    size = float(el.get("size", 90))
    text = str(el["text"])

    def make(scale: float) -> Made:
        rgba = stamp(text, size, scale, el.seed, color)
        return rgba, (rgba.shape[1] / 2, rgba.shape[0] / 2)

    made, res = at_level(ctx, el, ("board-stamp", el.id, tuple(color)), make)
    angle = 0.0 if "angle" in el else -9.0 + core.signed("stamp", el.id) * 4.0
    x, y = ctx.screen(el)
    lay_made(ctx, el, made, res, x, y, angle=angle)


# --- layout and the world ---------------------------------------------------


@dataclass
class Placed:
    """A pinned piece where the layout puts it, in world pixels: its id, its pin, its paper's corners, and each text block's corners."""

    id: str
    pin: tuple[float, float]
    paper: np.ndarray
    text: list[np.ndarray]


def measured_piece(data: dict) -> Piece:
    """A pin element's piece drawn at world size, for measuring where its paper and its writing fall.

    Whatever the piece shows is measured as one built-in subject, since a
    picture never changes a piece's shape: measuring reads no file and
    never fails on a picture `layout_problems` reports.
    """
    stand_in = "house" if subject_of(data) or data.get("file") else None
    return item_piece(str(data["item"]), data, 1.0, core.seed_of("element", str(data.get("id"))), stand_in)


def layout(scene: dict) -> list[Placed]:
    """Every pinned piece of a scene where it hangs on the board, measured from the piece drawn at world size (`measured_piece`).

    Elements whose place cannot be read yet are left out (the scene's own
    checks report them).
    """
    out = []
    for data in scene.get("elements", []):
        if not isinstance(data, dict) or data.get("kind") != "pin" or data.get("item") not in ITEMS:
            continue
        at = resolve(scene, data.get("place"))
        if at is None:
            continue
        piece = measured_piece(data)
        a = math.radians(float(data.get("angle", 0.0)) + tilt(data))
        k = float(data.get("scale", 1.0))
        c, s = math.cos(a) * k, math.sin(a) * k
        px, py = piece.pin

        def world(rect: Rect, px: float = px, py: float = py, c: float = c, s: float = s, at: tuple[float, float] = at) -> np.ndarray:
            x0, y0, x1, y1 = rect
            pts = np.array([[x0, y0], [x1, y0], [x1, y1], [x0, y1]], np.float64) - (px, py)
            return np.column_stack([at[0] + c * pts[:, 0] - s * pts[:, 1], at[1] + s * pts[:, 0] + c * pts[:, 1]])

        out.append(Placed(str(data.get("id")), at, world(piece.box), [world(r) for r in piece.text]))
    return out


def layout_problems(scene: dict) -> list[str]:
    """Where a board's layout gets in its own way, or names what the board does not have.

    Named: a picture that is not a built-in subject, a pin color there is
    none of, and a string end or turn that is neither a pinned piece's id
    nor a place `[x, y]`. Laid out: pieces overlapping, and string running
    over typed or written words. Each string is checked as it hangs and
    sways (its slack breathing and its belly swinging over a few seconds),
    so a string that clears the words at rest but brushes them mid-sway is
    caught. Text a stamp covers is not counted: a stamp over a clipping is
    meant.
    """
    placed = layout(scene)
    problems = []
    elements = [d for d in scene.get("elements", []) if isinstance(d, dict)]
    pins = {str(d.get("id")) for d in elements if d.get("kind") == "pin"}
    for data in elements:
        name = data.get("id")
        shown = data.get("picture")
        if data.get("kind") == "pin" and shown and shown not in SUBJECTS:
            problems.append(f'"{name}": picture "{shown}" is not a built-in subject ({", ".join(SUBJECTS)}); a picture from the project goes in "file"')
        if data.get("kind") in ("pin", "string") and "pin" in data and data["pin"] not in PINS:
            problems.append(f'"{name}": no pin color "{data["pin"]}"; pins come in {", ".join(PINS)}')
    for i, a in enumerate(placed):
        for b in placed[i + 1 :]:
            area, _ = cv2.intersectConvexConvex(a.paper.astype(np.float32), b.paper.astype(np.float32))
            if area > 1.0:
                problems.append(f'"{a.id}" and "{b.id}" overlap by {area:.0f} square px')
    for data in scene.get("elements", []):
        if not isinstance(data, dict) or data.get("kind") != "string":
            continue
        refs = [data.get("from"), *(data.get("via") or []), data.get("to")]
        found = [resolve(scene, r) if _bare(r) or r in pins else None for r in refs]
        for ref, at in zip(refs, found):
            if at is None and ref is not None:
                problems.append(f'the string "{data.get("id")}" ties onto {_named(ref)}, which is neither a pinned piece\'s id nor a place [x, y]')
        anchors = [p for p in found if p is not None]
        if len(anchors) < len(found):
            continue
        margin = float(data.get("weight", 4.0)) / 2 + 3
        seed = core.seed_of("element", str(data.get("id")))
        crossed = set()
        for f in range(0, 240, 6):
            pts = core.resample(string_path(anchors, float(data.get("slack", 1.02)), f, seed), 3.0)
            for piece in placed:
                for box in piece.text:
                    contour = box.astype(np.float32).reshape(-1, 1, 2)
                    if any(cv2.pointPolygonTest(contour, (float(x), float(y)), True) > -margin for x, y in pts):
                        crossed.add(piece.id)
        for name in sorted(crossed):
            problems.append(f'the string "{data.get("id")}" runs over the words on "{name}"')
    return problems


def _named(ref: Any) -> str:
    """A string's end or turn as a problem names it: an id in quotes, anything else as written."""
    return f'"{ref}"' if isinstance(ref, str) else repr(ref)


def scene_problems(scene: Any) -> list[str]:
    """The style's own check of a loaded scene, which `cutroom motion check` lists with the engine's.

    `layout_problems`, and a string tied onto a piece before the piece is
    pinned: the string would be pulled to an empty spot on the cork.
    """
    problems = layout_problems(scene.data)
    for el in scene.elements:
        if el.draw is not string_kind:
            continue
        refs = [el.get("from"), *(el.get("via") or []), el.get("to")]
        for ref in dict.fromkeys(r for r in refs if isinstance(r, str)):
            piece = scene.element(ref)
            if piece is not None and piece.draw is pin_kind and piece.at > el.at:
                problems.append(f'the string "{el.id}" ties onto "{piece.id}" at {scene.seconds(el.at):.1f} s, before "{piece.id}" is pinned at {scene.seconds(piece.at):.1f} s')
    return problems


def _extent(scene: dict, placed: list[Placed]) -> tuple[float, float, float, float] | None:
    """What a scene puts on the board, as one rectangle: every piece's paper, and every other place an element names."""
    pts = [p for piece in placed for p in piece.paper]
    for data in scene.get("elements", []):
        if not isinstance(data, dict) or data.get("kind") == "pin":
            continue
        refs = [data.get("place"), data.get("from"), data.get("to"), *(data.get("via") or []), *(data.get("points") or [])]
        for ref in refs:
            p = resolve(scene, ref)
            if p is not None:
                pts.extend([(p[0] - 120, p[1] - 120), (p[0] + 120, p[1] + 120)])
    if not pts:
        return None
    arr = np.array(pts, np.float64)
    return float(arr[:, 0].min()), float(arr[:, 1].min()), float(arr[:, 0].max()), float(arr[:, 1].max())


def build_world(scene: dict, size: tuple[int, int]) -> core.World:
    """The corkboard, sized from what the scene pins on it, in its frame on the wall, with a named view of every piece (`framed_world`).

    The cork reaches `world.margin` (480 px) past the outermost piece, and
    further where a camera key's shot would otherwise see past it; the
    frame is `FRAME` wide. Views: `wide` (every piece), `board` (the whole
    board in its frame), and one per pinned piece by its id; place `center`
    is the middle of everything pinned.
    """
    settings = scene.get("world") or {}
    placed = layout(scene)
    seed = settings.get("seed", "cork")

    def paint(w: int, h: int, inner: tuple[int, int, int, int]) -> np.ndarray:
        """The cork in its frame on the wall."""
        img = cork(w, h, seed)
        frame(img, inner, FRAME, seed)
        return img

    views = {piece.id: framed_view(piece.paper, size) for piece in placed}
    extent = _extent(scene, placed) or (0.0, 0.0, 1600.0, 1600.0)
    margin = float(settings.get("margin", MARGIN))
    return framed_world(scene, size, extent, views, pad=0.04, margin=margin, border=FRAME, paint=paint, background=core.mix(COLORS["wall"], (0, 0, 0), 0.2))


# --- the demo ---------------------------------------------------------------

DEMO_TEXT = (
    "It started with one photo. Nobody knew who he was. A witness put him at the station, at nine forty. "
    "Two days later, the paper ran the story. Then someone left a note: where was the car? "
    "Follow the string, and every clue leads back to one house. Case closed? Not even close."
)


def demo() -> tuple[dict, dict]:
    """A missing-person board built clue by clue, the camera flying pin to pin, then the whole web and a stamp.

    The layout keeps string off every word: each string leaves a card or
    clipping sideways through the clear band above its type, or arrives at
    it from above, and two are led round a bare pin (`layout_problems` finds
    none).
    """
    timing = fake_timing(DEMO_TEXT)

    def word(w: str, off: int = 0) -> dict:
        return {"word": w, "off": off}

    pins = [
        {"id": "p1", "kind": "pin", "item": "polaroid", "at": word("started"), "until": "end", "place": [560, 390], "picture": "person", "caption": "Who is he?", "pin": "red"},
        {"id": "c1", "kind": "pin", "item": "card", "at": word("witness"), "until": "end", "place": [60, 960], "title": "Witness", "lines": ["Seen at the station", "9:40 PM, alone", "Gray coat, no bag"], "pin": "blue"},
        {
            "id": "n1", "kind": "pin", "item": "clipping", "at": word("paper"), "until": "end", "place": [1060, 960],
            "headline": "Local man missing three days", "dek": "Police ask anyone who saw him to come forward", "picture": "car", "date": "Thursday, October 14", "pin": "yellow",
        },
        {"id": "k1", "kind": "pin", "item": "sticky", "at": word("note"), "until": "end", "place": [1320, 1780], "text": "Where was the car?", "pin": "green"},
        {"id": "p2", "kind": "pin", "item": "polaroid", "at": word("every"), "until": "end", "place": [520, 1720], "picture": "house", "caption": "14 Elm St.", "pin": "red"},
    ]
    marks = [
        {"id": "i0", "kind": "ink", "shape": "circle", "at": word("nobody"), "until": "end", "place": [562, 532], "w": 150, "h": 180, "weight": 7, "dur": 14},
        {"id": "s1", "kind": "string", "at": word("station"), "until": "end", "from": "p1", "to": "c1"},
        {"id": "u1", "kind": "ink", "shape": "underline", "at": word("nine"), "until": "end", "points": [[-130, 1102], [-16, 1104]], "weight": 6, "dur": 10},
        {"id": "s2", "kind": "string", "at": word("story"), "until": "end", "from": "p1", "to": "n1"},
        {"id": "i1", "kind": "ink", "shape": "circle", "at": word("car", -4), "until": "end", "place": [945, 1365], "r": 125, "weight": 7, "dur": 14},
        {"id": "s3", "kind": "string", "at": word("car", 6), "until": "end", "from": "n1", "via": [[1500, 940]], "to": "k1", "dur": 18},
        {"id": "s4", "kind": "string", "at": word("leads"), "until": "end", "from": "k1", "to": "p2"},
        {"id": "s5", "kind": "string", "at": word("house", -2), "until": "end", "from": "p1", "via": [[300, 460]], "to": "p2", "dur": 18},
        {"id": "st", "kind": "stamp", "at": word("not"), "until": "end", "place": [1050, 1175], "text": "Unsolved", "size": 88, "shake": 9},
    ]
    camera = [
        {"at": "start", "view": {"at": [566, 580], "zoom": 1.5}},
        {"at": word("photo", -4), "view": "p1", "dur": 50, "ease": "out"},
        {"at": word("witness", -6), "view": "c1", "dur": 20, "arc": 0.25},
        {"at": word("station", -2), "view": {"box": [-160, 380, 750, 1240]}, "dur": 20},
        {"at": word("later", -2), "view": "n1", "dur": 22, "arc": 0.25},
        {"at": word("story", -2), "view": {"box": [380, 370, 1300, 1515]}, "dur": 20},
        {"at": word("note", -6), "view": "k1", "dur": 20, "arc": 0.3},
        {"at": word("car", -8), "view": {"box": [770, 980, 1295, 2255]}, "dur": 20},
        {"at": word("every", -6), "view": "p2", "dur": 20, "arc": 0.25},
        {"at": word("leads", -2), "view": {"box": [445, 385, 1525, 2095]}, "dur": 18},
        {"at": word("house", -4), "view": "wide", "dur": 26},
        {"at": word("not"), "punch": 1.06, "dur": 18},
        {"at": word("close"), "view": {"box": [-185, 380, 1465, 2120]}, "dur": 50, "ease": "smooth"},
    ]
    beats = [
        {"at": "start", "title": "Hook"},
        {"at": word("witness"), "title": "Evidence"},
        {"at": word("note"), "title": "Twist"},
        {"at": word("follow"), "title": "The web"},
        {"at": word("case"), "title": "Ending"},
    ]
    return {"camera": camera, "beats": beats, "elements": pins + marks}, timing


STYLE = Style(
    name="board",
    title="Evidence Board",
    summary="A corkboard of pinned Polaroids, index cards, clippings, and sticky notes joined by red string, the camera flying pin to pin; for true crime, mysteries, and how one thing connects to another.",
    palette=PALETTE,
    kinds={"pin": pin_kind, "string": string_kind, "stamp": stamp_kind},
    build_world=build_world,
    demo=demo,
    grain={"amount": 0.03, "specks": 160},
    boil=(0.0, 0.0),
    fonts={"title": "type-bold", "label": "type-bold", "note": "marker", "body": "type"},
    drift=0.008,
    problems=scene_problems,
)
"""The Evidence Board style."""
