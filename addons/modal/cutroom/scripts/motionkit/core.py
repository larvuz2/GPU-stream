# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The drawing kit every motion style is built from: sizes, palettes, fonts, paper, pieces, text, numbers, motion, and ink.

A frame is a `float32` canvas, `H x W x 3`, RGB from 0 to 255, so layers
multiply and add without clipping until the frame is written. A piece is a
`uint8` picture, `h x w x 4`, with straight alpha: a word, a cut-out, a
sheet of paper, a block of paint. `composite` lays a piece on a canvas at any
position, rotation, and scale with one affine warp of only the rectangle it
covers, so a busy frame of a dozen pieces costs a few milliseconds of them.

Everything random is seeded: `hash01` and `rng` turn any keys (an element's
id, a frame bucket, a letter's index) into the same numbers in every worker
and on every run, so a frame renders the same each time it is asked for.

The handmade motion is a handful of functions of a frame number. `on_twos`
holds motion for two frames; `boil` gives every piece a small offset and
turn that changes every eight; `slap` is the overshoot a piece lands with
instead of fading in; `ink_variant` picks one of three jitters of a line,
cycled every eight frames, so ink seems redrawn by hand rather than printed.

Ink is a path in screen pixels drawn at a constant screen weight. A path is
resampled, jittered along its normal, cut to the fraction revealed, and drawn
into one mask with every other path of its element before that mask is
blended once, so overlapping strokes of one color stay opaque rather than
doubling where they cross (the "merge with max" a marker drawing needs).

A number on screen is written by `format_number`, which rounds halves away
from zero on the digits the number was written with, as a reader does, never
to the even neighbor of the binary float.

Paper is a grain multiplied over the whole finished frame, plus speck layers
cycled every eight frames (`Grain`); a dark field gets light dust added
instead, since multiplying black leaves it black.

The types a style is made of are here too: `Palette` (colors by role, never
raw hex in a scene), `World` (what lies under every element, its places and
named views), and `Style` (what a style module exposes as `STYLE`).
"""

from __future__ import annotations

import math
import os
import sys
import weakref
import zlib
from collections import OrderedDict
from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal
from functools import lru_cache
from pathlib import Path
from typing import Any, Callable, Iterable, NamedTuple, Sequence

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

VERTICAL = (1080, 1920)
HORIZONTAL = (1920, 1080)
# The largest side a frame may have: 4K's width
MAX_SIDE = 3840
# Frames a boil, a speck layer, and an ink jitter each hold before the next
BOIL_EVERY = 8
SPECK_EVERY = 8
INK_EVERY = 8
INK_VARIANTS = 3
# Every frame keeps this share of its short side clear at each edge, in either orientation
SAFE_MARGIN = 0.06
# A vertical frame also keeps text out of its top tenth and bottom fifth, where platform buttons and captions sit
SAFE_TOP = 0.10
SAFE_BOTTOM = 0.20

Color = tuple[float, float, float]
Path2 = np.ndarray


class Box(NamedTuple):
    """A rectangle in pixels, `x0, y0` inclusive and `x1, y1` exclusive."""

    x0: float
    y0: float
    x1: float
    y1: float

    @property
    def w(self) -> float:
        """The width."""
        return self.x1 - self.x0

    @property
    def h(self) -> float:
        """The height."""
        return self.y1 - self.y0

    @property
    def cx(self) -> float:
        """The horizontal center."""
        return (self.x0 + self.x1) / 2

    @property
    def cy(self) -> float:
        """The vertical center."""
        return (self.y0 + self.y1) / 2

    def union(self, other: Box | None) -> Box:
        """The smallest box holding this one and another."""
        if other is None:
            return self
        return Box(
            min(self.x0, other.x0),
            min(self.y0, other.y0),
            max(self.x1, other.x1),
            max(self.y1, other.y1),
        )

    def inset(self, dx: float, dy: float | None = None) -> Box:
        """This box shrunk by `dx` on each side and `dy` top and bottom (grown where negative)."""
        dy = dx if dy is None else dy
        return Box(self.x0 + dx, self.y0 + dy, self.x1 - dx, self.y1 - dy)


class View(NamedTuple):
    """Where the camera looks: the world point at the frame's center, and how many screen pixels a world pixel is."""

    cx: float
    cy: float
    zoom: float


def parse_size(value: str | Sequence[int]) -> tuple[int, int]:
    """A frame size from `"1080x1920"` or a pair of whole numbers; refuses anything else with a sentence saying why."""
    try:
        parts = value.lower().split("x") if isinstance(value, str) else list(value)
        w, h = (part if isinstance(part, int) and not isinstance(part, bool) else int(str(part)) for part in parts)
    except (TypeError, ValueError):
        raise ValueError(f"{value!r} is not WIDTHxHEIGHT, such as 1080x1920") from None
    if not (16 <= w <= MAX_SIDE and 16 <= h <= MAX_SIDE) or w % 2 or h % 2:
        raise ValueError(f"{w}x{h} is not a frame size (even numbers from 16 to {MAX_SIDE})")
    return w, h


def is_vertical(size: Sequence[int]) -> bool:
    """Whether a frame is taller than it is wide."""
    return size[1] > size[0]


def safe_margin(size: Sequence[int]) -> float:
    """The clear margin every edge of a frame keeps, in px: `SAFE_MARGIN` of its short side (65 px at 1080)."""
    return SAFE_MARGIN * min(size[0], size[1])


BREATH_SHARE = 1 / 3
"""How much of the safe margin a drifting camera's breath may cross at its widest; fitted text keeps clear of the rest."""


def breath_split(breath: Sequence[float], size: Sequence[int]) -> tuple[tuple[float, float], tuple[float, float]]:
    """How a drifting camera's breath (`Camera.breath`, px across and down) is shared between the margin and the layout.

    Up to `BREATH_SHARE` of the margin may be crossed at the widest breath, so
    the check allows that much; text fitted to the safe area is laid that
    much further in for what is left, so a style's own fitted phrase never
    trips the check its drift would otherwise trip. Returns `(crossed,
    inset)`, each `(across, down)`.
    """
    share = safe_margin(size) * BREATH_SHARE
    crossed = (min(breath[0], share), min(breath[1], share))
    return crossed, (breath[0] - crossed[0], breath[1] - crossed[1])


def safe_box(size: Sequence[int]) -> Box:
    """Where text and key pieces may sit: `safe_margin` from every edge, and out of a vertical frame's top tenth and bottom fifth."""
    w, h = size
    m = safe_margin(size)
    if is_vertical(size):
        return Box(m, max(m, h * SAFE_TOP), w - m, min(h - m, h * (1 - SAFE_BOTTOM)))
    return Box(m, m, w - m, h - m)


# ---------------------------------------------------------------- color


def hex_rgb(value: str | Sequence[float]) -> Color:
    """A color from `"#RRGGBB"` or a triple."""
    if isinstance(value, str):
        text = value.lstrip("#")
        if len(text) != 6:
            raise ValueError(f"{value!r} is not a color such as #F3EEE3")
        return (float(int(text[0:2], 16)), float(int(text[2:4], 16)), float(int(text[4:6], 16)))
    r, g, b = value
    return (float(r), float(g), float(b))


def mix(a: Color, b: Color, t: float) -> Color:
    """The color a fraction `t` of the way from `a` to `b`."""
    return (a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t, a[2] + (b[2] - a[2]) * t)


def luminance(color: Color) -> float:
    """A color's relative luminance (WCAG 2), 0 for black to 1 for white."""
    channels = [c / 255 for c in color]
    lin = [
        c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4 for c in channels
    ]
    return 0.2126 * lin[0] + 0.7152 * lin[1] + 0.0722 * lin[2]


def contrast(a: Color, b: Color) -> float:
    """The contrast ratio of two colors (WCAG 2), 1 to 21; text wants 4.5 or more."""
    la, lb = sorted((luminance(a), luminance(b)), reverse=True)
    return (la + 0.05) / (lb + 0.05)


# The most pixels a picture the motion tools read may have: Pillow's own bound for a decompression bomb
PICTURE_MAX_PIXELS = 89_478_485


def picture_problem(path: str | Path, smallest: int = 1) -> str | None:
    """Why a file is no picture the motion tools can read, in a sentence; nothing where it is one.

    Reads only the header (Pillow's `open` and `verify`), so a picture of
    any size is judged without decoding it: one Pillow cannot identify, one
    above `PICTURE_MAX_PIXELS`, and one narrower or shorter than `smallest`
    px each give their sentence instead of a traceback later.
    """
    import warnings

    try:
        with warnings.catch_warnings():
            warnings.simplefilter("error", Image.DecompressionBombWarning)
            with Image.open(path) as img:
                w, h = img.size
                img.verify()
    except (Image.DecompressionBombError, Image.DecompressionBombWarning):
        return f"{path} has more pixels than the {PICTURE_MAX_PIXELS / 1e6:.0f} megapixels a picture here may have"
    except Exception as e:  # Pillow raises many kinds for a file it cannot read
        return f"{path} is not a picture Pillow can read ({type(e).__name__})"
    if w * h > PICTURE_MAX_PIXELS:
        return f"{path} is {w}x{h}, more than the {PICTURE_MAX_PIXELS / 1e6:.0f} megapixels a picture here may have"
    if min(w, h) < smallest:
        return f"{path} is {w}x{h}; a picture here is at least {smallest} px a side"
    return None


class Palette:
    """A style's colors by role: a scene names `"ink"` or `"accent"`, never a hex value.

    Roles by convention, which the shared kinds read: `paper` (the field
    under everything), `ink` (lines and type), `accent` (the one color that
    points), `sheet` (light paper for cards and tags; `paper` where a
    palette has none), and `on-sheet` (type printed on a sheet; `ink` where a
    palette has none, which a dark style needs since its `ink` is light).
    A style adds whatever roles it needs.
    """

    def __init__(self, roles: dict[str, str | Sequence[float]] | None = None, **more: str | Sequence[float]):
        merged = {**(roles or {}), **more}
        self._roles: dict[str, Color] = {name: hex_rgb(value) for name, value in merged.items()}

    def __getitem__(self, role: str) -> Color:
        try:
            return self._roles[role]
        except KeyError:
            raise KeyError(f"unknown color role {role!r}; this palette has {', '.join(self._roles)}") from None

    def __contains__(self, role: object) -> bool:
        return role in self._roles

    def __iter__(self):
        return iter(self._roles)

    def get(self, role: str | None, fallback: str = "ink") -> Color:
        """A role's color, else the fallback role's (so a palette without `sheet` lends `paper`)."""
        if role and role in self._roles:
            return self._roles[role]
        if fallback in self._roles:
            return self._roles[fallback]
        return next(iter(self._roles.values()))

    @property
    def roles(self) -> list[str]:
        """The role names, in the order given."""
        return list(self._roles)

    def hex(self, role: str) -> str:
        """A role's color as `#RRGGBB`."""
        r, g, b = self[role]
        return f"#{int(r):02X}{int(g):02X}{int(b):02X}"

    def extend(self, **roles: str | Sequence[float]) -> Palette:
        """A copy with more roles, or some replaced."""
        return Palette({**{k: v for k, v in self._roles.items()}, **roles})


# ---------------------------------------------------------------- fonts

# What a style sets a face for (`Style.font_role`); an element's `font` may name one of these instead of a role
FONT_USES = ("title", "label", "note", "body")
FONT_FILES = {
    "serif": "imfellenglish/IMFeENrm28P.ttf",
    "serif-italic": "imfellenglish/IMFeENit28P.ttf",
    "hand": "caveat/Caveat[wght].ttf",
    "marker": "caveatbrush/CaveatBrush-Regular.ttf",
    "type": "courierprime/CourierPrime-Regular.ttf",
    "type-bold": "courierprime/CourierPrime-Bold.ttf",
    "display": "bebasneue/BebasNeue-Regular.ttf",
    "heavy": "archivo-black/ArchivoBlack-Regular.ttf",
    "rounded": "nunito/Nunito[wght].ttf",
    "soft-serif": "fraunces/Fraunces[SOFT,WONK,opsz,wght].ttf",
    "geometric": "poppins/Poppins-Medium.ttf",
    "geometric-bold": "poppins/Poppins-Bold.ttf",
    "slab": "arvo/Arvo-Bold.ttf",
    "condensed": "barlowcondensed/BarlowCondensed-Bold.ttf",
    "elegant": "dmserifdisplay/DMSerifDisplay-Regular.ttf",
    "pixel": "pressstart2p/PressStart2P-Regular.ttf",
    "mono": "ibmplexmono/IBMPlexMono-SemiBold.ttf",
}
# The instance a variable face is drawn at, by axis name: Nunito at a friendly extra-bold, Fraunces as the soft,
# wonky black of a 1970s display serif; a role not named here draws its file's default instance
FONT_AXES: dict[str, dict[str, float]] = {
    "rounded": {"Weight": 850},
    "soft-serif": {"Optical Size": 72, "Weight": 900, "Softness": 100, "Wonky": 1},
}
FALLBACK_FONTS = (
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
)
_warned_fonts: set[str] = set()
_font_files: dict[str, str] = {}
FONT_SUFFIXES = (".ttf", ".otf", ".ttc")


def register_font(path: str | Path) -> str:
    """Make a font file usable wherever a font role is: the role is the file's path, which a project style's loader has confined to the workspace.

    Only a registered file is read as a face, so a scene naming any other
    path as a `font` gets the unknown-role error, never a file from outside
    the workspace. Returns the role.
    """
    role = str(path)
    if Path(role).suffix.lower() not in FONT_SUFFIXES or not Path(role).is_file():
        raise ValueError(f"{path}: not a font file (.ttf, .otf, or .ttc)")
    if _font_files.get(role) != role:
        _font_files[role] = role
        font_path.cache_clear()
        font.cache_clear()
    return role


def font_dirs() -> list[Path]:
    """Where fonts are looked for: `MOTIONKIT_FONTS`, then the image's `/usr/share/fonts/truetype`."""
    dirs = []
    if os.environ.get("MOTIONKIT_FONTS"):
        dirs.append(Path(os.environ["MOTIONKIT_FONTS"]))
    dirs.append(Path("/usr/share/fonts/truetype"))
    return dirs


@lru_cache(maxsize=None)
def font_path(role: str) -> str:
    """The file of a font role, such as `heavy` or `hand`.

    A machine without the motion fonts (a checkout running the tests) draws
    in DejaVu instead, saying so once on stderr, so nothing fails for want
    of a face; the image always carries the real ones.
    """
    if role in _font_files:
        return _font_files[role]
    if role not in FONT_FILES:
        raise KeyError(f"unknown font role {role!r}; the roles are {', '.join(FONT_FILES)}")
    for folder in font_dirs():
        candidate = folder / FONT_FILES[role]
        if candidate.exists():
            return str(candidate)
    for fallback in FALLBACK_FONTS:
        if Path(fallback).exists():
            if role not in _warned_fonts:
                _warned_fonts.add(role)
                print(f"motionkit: font for {role!r} not found, drawing in {Path(fallback).name}", file=sys.stderr)
            return fallback
    return ""


def motion_fonts_installed() -> bool:
    """Whether every font role finds its own face, not the DejaVu stand-in (`font_path`); a test whose layout is tuned to the faces skips without them."""
    return all(font_path(role) not in FALLBACK_FONTS for role in FONT_FILES)


@lru_cache(maxsize=512)
def font(role: str, size: int) -> ImageFont.FreeTypeFont:
    """The face of a role at a pixel size, loaded once."""
    path = font_path(role)
    size = max(4, int(round(size)))
    if not path:
        return ImageFont.load_default(size)
    face = ImageFont.truetype(path, size)
    axes = FONT_AXES.get(role)
    if axes:
        try:
            names = [a["name"].decode() if isinstance(a["name"], bytes) else str(a["name"]) for a in face.get_variation_axes()]
            face.set_variation_by_axes([axes.get(n, a["default"]) for n, a in zip(names, face.get_variation_axes())])
        except OSError:
            # The DejaVu stand-in of a machine without the motion fonts is not a variable face
            pass
    return face


# ---------------------------------------------------------------- seeded randomness


def seed_of(*keys: Any) -> int:
    """A 32-bit seed from any keys, the same in every process (Python's own `hash` of a string is not)."""
    return zlib.crc32(repr(keys).encode("utf-8")) & 0xFFFFFFFF


def hash01(*keys: Any) -> float:
    """A number in [0, 1) from any keys, the same every run."""
    h = seed_of(*keys)
    # One round of an integer mixer, since CRC's low bits follow its input too closely
    h = (h ^ (h >> 16)) * 0x45D9F3B & 0xFFFFFFFF
    h = (h ^ (h >> 16)) * 0x45D9F3B & 0xFFFFFFFF
    h ^= h >> 16
    return h / 4294967296.0


def signed(*keys: Any) -> float:
    """A number in [-1, 1) from any keys."""
    return hash01(*keys) * 2 - 1


def rng(*keys: Any) -> np.random.Generator:
    """A NumPy generator seeded from any keys."""
    return np.random.default_rng(seed_of(*keys))


# ---------------------------------------------------------------- easing and handmade motion


def clamp01(t: float) -> float:
    """`t` held between 0 and 1."""
    return 0.0 if t < 0 else 1.0 if t > 1 else t


def lerp(a: float, b: float, t: float) -> float:
    """The number a fraction `t` of the way from `a` to `b`."""
    return a + (b - a) * t


def progress(f: float, start: float, dur: float) -> float:
    """How far frame `f` is through a span starting at `start` and lasting `dur` frames, from 0 to 1."""
    if dur <= 0:
        return 1.0 if f >= start else 0.0
    return clamp01((f - start) / dur)


def smoothstep(t: float) -> float:
    """Slow, fast, slow: the camera's ease."""
    t = clamp01(t)
    return t * t * (3 - 2 * t)


def smootherstep(t: float) -> float:
    """A smoothstep with a gentler start and stop."""
    t = clamp01(t)
    return t * t * t * (t * (t * 6 - 15) + 10)


def ease_out(t: float, power: float = 3.0) -> float:
    """Fast, then slow."""
    return 1 - (1 - clamp01(t)) ** power


def ease_in(t: float, power: float = 3.0) -> float:
    """Slow, then fast."""
    return clamp01(t) ** power


def ease_out_back(t: float, overshoot: float = 1.70158) -> float:
    """Fast, past the end, and back: a landing with a bounce."""
    t = clamp01(t) - 1
    return 1 + (overshoot + 1) * t * t * t + overshoot * t * t


EASES: dict[str, Callable[[float], float]] = {
    "smooth": smoothstep,
    "smoother": smootherstep,
    "out": ease_out,
    "in": ease_in,
    "back": ease_out_back,
    "linear": clamp01,
    "cut": lambda t: 1.0 if t > 0 else 0.0,
}


def on_twos(f: int) -> int:
    """The frame motion is drawn from when it updates every second frame."""
    return f - (f % 2)


# A slap lands bigger than its size and settles, instead of fading in
SLAP = (1.10, 1.04, 0.98, 0.99, 1.0)


def slap(age: float) -> float:
    """A piece's scale `age` frames after it lands: 1.1, then 0.98, then 1.0 over four frames; 0 before it lands."""
    if age < 0:
        return 0.0
    i = int(age)
    return SLAP[i] if i < len(SLAP) else 1.0


def pop(age: float, frames: int = 6) -> float:
    """A softer arrival than a slap: from 0.6 past full size and back over `frames`; 0 before it."""
    if age < 0:
        return 0.0
    return 0.6 + 0.4 * ease_out_back(age / frames, 2.2)


def boil(seed: int, f: int, amp: float = 1.5, turn: float = 0.4, every: int = BOIL_EVERY) -> tuple[float, float, float]:
    """A piece's boil at frame `f`: an offset (px) and a turn (degrees) that change every `every` frames."""
    if amp <= 0 and turn <= 0:
        return 0.0, 0.0, 0.0
    bucket = f // every
    return (
        signed(seed, bucket, "x") * amp,
        signed(seed, bucket, "y") * amp,
        signed(seed, bucket, "a") * turn,
    )


def ink_variant(f: int) -> int:
    """Which of the three jitters of a line frame `f` draws."""
    return (f // INK_EVERY) % INK_VARIANTS


# ---------------------------------------------------------------- paper and specks


class Grain:
    """Paper grain and speck layers for one frame size, applied over a finished frame.

    The grain is fixed (it is the paper); the specks come in three layers
    cycled every eight frames, like dust on a film that is never quite the
    same twice. On paper (`dark` false) both multiply; on a dark field they
    add, light dust on black, since multiplying black changes nothing.
    Each layer is one full-frame map, made once, so applying it is one
    multiply (and one add on a dark field) of the frame.
    """

    def __init__(
        self,
        size: Sequence[int],
        *,
        seed: int = 7,
        amount: float = 0.035,
        specks: int = 220,
        dark: bool = False,
    ):
        self.size = (int(size[0]), int(size[1]))
        self.dark = dark
        self.none = amount <= 0 and specks <= 0
        w, h = self.size
        r = rng("grain", seed, w, h)

        def smooth(cell: int) -> np.ndarray:
            n = r.standard_normal((max(2, h // cell), max(2, w // cell))).astype(np.float32)
            up = cv2.resize(n, (w, h), interpolation=cv2.INTER_CUBIC)
            return up / max(1e-6, float(up.std()))

        fine = cv2.GaussianBlur(r.standard_normal((h, w)).astype(np.float32), (0, 0), 0.6)
        fine /= max(1e-6, float(fine.std()))
        # Paper is mostly fine tooth with a faint cloud in it: large blotches read as concrete, not paper
        base = 0.35 * smooth(220) + 0.2 * smooth(18) + 0.45 * fine
        self.maps: list[np.ndarray] = []
        self.adds: list[np.ndarray] = []
        for variant in range(INK_VARIANTS):
            vr = rng("specks", seed, w, h, variant)
            dots = np.zeros((h, w), np.float32)
            for _ in range(specks):
                x, y = int(vr.integers(0, w)), int(vr.integers(0, h))
                radius = float(vr.uniform(0.5, 1.9))
                value = float(vr.uniform(0.25, 0.75))
                if vr.random() < 0.18:
                    # A hair: a short curved stroke
                    length = vr.uniform(8, 26)
                    angle = vr.uniform(0, math.pi)
                    bend = vr.uniform(-0.6, 0.6)
                    pts = []
                    for k in range(7):
                        t = k / 6
                        a = angle + bend * t
                        pts.append((x + math.cos(a) * length * t, y + math.sin(a) * length * t))
                    cv2.polylines(dots, [np.round(np.array(pts) * 4).astype(np.int32)], False, value * 0.8, 1, cv2.LINE_AA, 2)
                else:
                    cv2.circle(dots, (x * 4, y * 4), max(1, int(radius * 4)), value, -1, cv2.LINE_AA, 2)
            if dark:
                grain = (base * amount * 255 * 0.12).astype(np.float32)
                if variant:
                    grain = np.roll(grain, (variant * 37, variant * 53), (0, 1))
                self.maps.append(np.ones((1, 1), np.float32))
                self.adds.append(grain + dots * 60.0)
            else:
                self.maps.append(((1.0 + amount * base) * (1.0 - dots)).astype(np.float32))
                self.adds.append(np.zeros((1, 1), np.float32))

    def apply(self, canvas: np.ndarray, f: int) -> None:
        """Lay the grain and frame `f`'s speck layer over a canvas of this size, in place; nothing where the grain is none."""
        if self.none:
            return
        v = (f // SPECK_EVERY) % INK_VARIANTS
        if self.dark:
            np.add(canvas, self.adds[v][..., None], out=canvas)
        else:
            np.multiply(canvas, self.maps[v][..., None], out=canvas)


@lru_cache(maxsize=4)
def grain_for(size: tuple[int, int], seed: int, amount: float, specks: int, dark: bool) -> Grain:
    """One `Grain` per size and setting in a process."""
    return Grain(size, seed=seed, amount=amount, specks=specks, dark=dark)


# ---------------------------------------------------------------- compositing

_premult_cache: dict[int, tuple[weakref.ref, np.ndarray]] = {}


def _forget(key: int) -> None:
    _premult_cache.pop(key, None)


def premultiplied(piece: np.ndarray) -> np.ndarray:
    """A piece with its color multiplied by its alpha, remembered for as long as the piece lives.

    Warping premultiplied color keeps an edge from bleeding the color a
    transparent pixel happens to hold.
    """
    key = id(piece)
    hit = _premult_cache.get(key)
    if hit is not None and hit[0]() is piece:
        return hit[1]
    p = piece.astype(np.uint16)
    out = np.empty_like(piece)
    out[..., :3] = ((p[..., :3] * p[..., 3:4] + 127) // 255).astype(np.uint8)
    out[..., 3] = piece[..., 3]
    try:
        ref = weakref.ref(piece, lambda _r, k=key: _forget(k))
        _premult_cache[key] = (ref, out)
    except TypeError:
        pass
    return out


BLEND_ROWS = 64


def blend_premult(roi: np.ndarray, layer: np.ndarray, opacity: float = 1.0, mode: str = "normal") -> None:
    """Blend a premultiplied `uint8` RGBA layer onto a float canvas region of its size, in place.

    `normal` lays it over; `multiply` darkens by it, as paint and ink on
    paper do; `screen` lightens by it, as light on a dark field does. A
    layer taller than `BLEND_ROWS` goes a band of rows at a time and skips
    a band with nothing in it (premultiplied, a clear pixel changes nothing
    in any mode): the same pixels, and a fifth to a third less blending on
    the words demo's frames, whose tall layers are mostly clear. The bands
    alone, without the skip, measured no faster.
    """
    if layer.shape[0] > BLEND_ROWS:
        for r0 in range(0, layer.shape[0], BLEND_ROWS):
            part = layer[r0 : r0 + BLEND_ROWS]
            if part[..., 3].any():
                _blend_band(roi[r0 : r0 + BLEND_ROWS], part, opacity, mode)
    else:
        _blend_band(roi, layer, opacity, mode)


def _blend_band(roi: np.ndarray, layer: np.ndarray, opacity: float, mode: str) -> None:
    """`blend_premult` over one band of rows."""
    a = layer[..., 3:4].astype(np.float32) * (opacity / 255.0)
    rgb = layer[..., :3].astype(np.float32)
    if mode == "multiply":
        roi *= 1.0 - a + rgb * (opacity / 255.0)
    elif mode == "screen":
        roi += (255.0 - roi) * rgb * (opacity / 255.0)
    else:
        roi *= 1.0 - a
        roi += rgb * opacity


def composite(
    canvas: np.ndarray,
    piece: np.ndarray | None,
    x: float,
    y: float,
    *,
    angle: float = 0.0,
    scale: float = 1.0,
    opacity: float = 1.0,
    anchor: tuple[float, float] = (0.5, 0.5),
    mode: str = "normal",
) -> Box | None:
    """Lay a piece on a canvas with its anchor at `(x, y)`, turned `angle` degrees clockwise and scaled.

    Only the rectangle the piece covers is warped and blended. A piece made
    much smaller is shrunk by area first, so it does not shimmer. Returns
    the screen box it covered (before clipping), or nothing where it is off
    the canvas or invisible.
    """
    if piece is None or opacity <= 0.003 or scale <= 0.002 or piece.shape[0] == 0 or piece.shape[1] == 0:
        return None
    h, w = piece.shape[:2]
    H, W = canvas.shape[:2]
    if scale < 0.6:
        shrink = max(1, int(round(w * scale * 1.5))), max(1, int(round(h * scale * 1.5)))
        piece = cv2.resize(premultiplied(piece), shrink, interpolation=cv2.INTER_AREA)
        scale *= w / shrink[0]
        h, w = piece.shape[:2]
        pm = piece
    else:
        pm = premultiplied(piece)
    ax, ay = anchor[0] * w, anchor[1] * h
    rad = math.radians(angle)
    c, s = math.cos(rad) * scale, math.sin(rad) * scale
    corners = [(-ax, -ay), (w - ax, -ay), (-ax, h - ay), (w - ax, h - ay)]
    xs = [x + c * u - s * v for u, v in corners]
    ys = [y + s * u + c * v for u, v in corners]
    full = Box(min(xs), min(ys), max(xs), max(ys))
    x0, y0 = max(0, int(math.floor(full.x0))), max(0, int(math.floor(full.y0)))
    x1, y1 = min(W, int(math.ceil(full.x1)) + 1), min(H, int(math.ceil(full.y1)) + 1)
    if x0 >= x1 or y0 >= y1:
        return None
    roi = canvas[y0:y1, x0:x1]
    straight = angle == 0 and abs(scale - 1) < 1e-6 and float(x - ax).is_integer() and float(y - ay).is_integer()
    if straight:
        px, py = int(x - ax), int(y - ay)
        layer = pm[y0 - py : y1 - py, x0 - px : x1 - px]
        roi = canvas[y0 : y0 + layer.shape[0], x0 : x0 + layer.shape[1]]
    else:
        m = np.array(
            [[c, -s, x - x0 - c * ax + s * ay], [s, c, y - y0 - s * ax - c * ay]],
            np.float32,
        )
        layer = cv2.warpAffine(pm, m, (x1 - x0, y1 - y0), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=0)
    blend_premult(roi, layer, opacity, mode)
    return full


def blend_mask(
    canvas: np.ndarray,
    mask: np.ndarray,
    x0: int,
    y0: int,
    color: Color,
    opacity: float = 1.0,
    mode: str = "normal",
) -> None:
    """Paint a color through a `uint8` mask whose top-left corner sits at `(x0, y0)`, clipped to the canvas."""
    H, W = canvas.shape[:2]
    mh, mw = mask.shape[:2]
    cx0, cy0, cx1, cy1 = max(0, x0), max(0, y0), min(W, x0 + mw), min(H, y0 + mh)
    if cx0 >= cx1 or cy0 >= cy1:
        return
    m = mask[cy0 - y0 : cy1 - y0, cx0 - x0 : cx1 - x0].astype(np.float32)[..., None] * (opacity / 255.0)
    roi = canvas[cy0:cy1, cx0:cx1]
    col = np.array(color, np.float32)
    if mode == "multiply":
        roi *= 1.0 - m + m * (col / 255.0)
    elif mode == "screen":
        roi += (255.0 - roi) * m * (col / 255.0)
    else:
        roi *= 1.0 - m
        roi += m * col


def rgba(mask: np.ndarray, color: Color) -> np.ndarray:
    """A piece of one color shaped by a `uint8` mask."""
    out = np.empty(mask.shape[:2] + (4,), np.uint8)
    out[..., 0], out[..., 1], out[..., 2] = (int(round(v)) for v in color)
    out[..., 3] = mask
    return out


def over(bottom: np.ndarray, top: np.ndarray, x: int = 0, y: int = 0) -> np.ndarray:
    """Two straight-alpha pieces stacked: `top` laid on `bottom` at `(x, y)`, the result the size of `bottom`."""
    out = bottom.astype(np.float32)
    h, w = top.shape[:2]
    H, W = out.shape[:2]
    x0, y0, x1, y1 = max(0, x), max(0, y), min(W, x + w), min(H, y + h)
    if x0 >= x1 or y0 >= y1:
        return bottom.copy()
    t = top[y0 - y : y1 - y, x0 - x : x1 - x].astype(np.float32)
    b = out[y0:y1, x0:x1]
    ta, ba = t[..., 3:4] / 255, b[..., 3:4] / 255
    oa = ta + ba * (1 - ta)
    rgb = (t[..., :3] * ta + b[..., :3] * ba * (1 - ta)) / np.maximum(oa, 1e-6)
    b[..., :3] = rgb
    b[..., 3:4] = oa * 255
    return np.clip(out + 0.5, 0, 255).astype(np.uint8)


def pad(piece: np.ndarray, margin: int) -> np.ndarray:
    """A piece with a transparent margin all round."""
    return cv2.copyMakeBorder(piece, margin, margin, margin, margin, cv2.BORDER_CONSTANT, value=(0, 0, 0, 0))


def with_shadow(
    piece: np.ndarray,
    offset: tuple[float, float] = (4.0, 6.0),
    blur: float = 7.0,
    strength: float = 0.32,
    color: Color = (0.0, 0.0, 0.0),
) -> np.ndarray:
    """A piece over its own soft drop shadow, padded evenly so its center stays its center."""
    margin = int(math.ceil(max(abs(offset[0]), abs(offset[1])) + blur * 2.5)) + 1
    p = pad(piece, margin)
    a = p[..., 3].astype(np.float32) / 255
    m = np.array([[1, 0, offset[0]], [0, 1, offset[1]]], np.float32)
    shadow = cv2.warpAffine(a, m, (a.shape[1], a.shape[0]))
    shadow = cv2.GaussianBlur(shadow, (0, 0), max(0.1, blur)) * strength
    under = rgba(np.clip(shadow * 255 + 0.5, 0, 255).astype(np.uint8), color)
    return over(under, p)


# ---------------------------------------------------------------- rough shapes, paper, paint


def rough_polygon(points: Sequence[Sequence[float]], seed: Any, amount: float = 2.0, step: float = 24.0, closed: bool = True) -> np.ndarray:
    """A polygon with its edges broken into short steps, each corner nudged up to `amount` px: cut or torn paper."""
    pts = np.asarray(points, np.float64)
    r = rng("rough", seed)
    out = []
    n = len(pts)
    edges = n if closed else n - 1
    for i in range(edges):
        a, b = pts[i], pts[(i + 1) % n]
        count = max(1, int(np.hypot(*(b - a)) / max(1.0, step)))
        for k in range(count):
            out.append(a + (b - a) * (k / count))
    if not closed:
        out.append(pts[-1])
    arr = np.array(out)
    return arr + r.uniform(-amount, amount, arr.shape)


def polygon_mask(points: np.ndarray, width: int, height: int, offset: tuple[float, float] = (0.0, 0.0)) -> np.ndarray:
    """An antialiased `uint8` mask of a filled polygon, `points` shifted by `offset`."""
    mask = np.zeros((height, width), np.uint8)
    pts = np.round((np.asarray(points, np.float64) + offset) * 8).astype(np.int32)
    cv2.fillPoly(mask, [pts], 255, cv2.LINE_AA, 3)
    return mask


def fill_polygon(canvas: np.ndarray, points: Sequence[Sequence[float]], color: Color, opacity: float = 1.0, mode: str = "normal") -> Box | None:
    """Fill a polygon given in screen pixels on a canvas, antialiased, touching only its bounding rectangle."""
    pts = np.asarray(points, np.float64)
    if len(pts) < 3:
        return None
    H, W = canvas.shape[:2]
    x0, y0 = int(max(0, math.floor(pts[:, 0].min()) - 1)), int(max(0, math.floor(pts[:, 1].min()) - 1))
    x1, y1 = int(min(W, math.ceil(pts[:, 0].max()) + 2)), int(min(H, math.ceil(pts[:, 1].max()) + 2))
    if x0 >= x1 or y0 >= y1:
        return None
    mask = polygon_mask(pts, x1 - x0, y1 - y0, (-x0, -y0))
    blend_mask(canvas, mask, x0, y0, color, opacity, mode)
    return Box(float(pts[:, 0].min()), float(pts[:, 1].min()), float(pts[:, 0].max()), float(pts[:, 1].max()))


def noise_field(width: int, height: int, seed: Any, scale: float = 24.0, stretch: tuple[float, float] = (1.0, 1.0)) -> np.ndarray:
    """Smooth noise in [0, 1], features about `scale` px, longer along an axis `stretch` names."""
    gw = max(2, int(width / (scale * stretch[0])) + 2)
    gh = max(2, int(height / (scale * stretch[1])) + 2)
    coarse = rng("noise", seed).random((gh, gw)).astype(np.float32)
    return cv2.resize(coarse, (width, height), interpolation=cv2.INTER_CUBIC).clip(0, 1)


def noise(h: int, w: int, cell: float, gen: np.random.Generator) -> np.ndarray:
    """Smooth noise in -1..1 with features about `cell` pixels, h x w, seeded from a generator, so a texture drawing several layers takes each from its own stream."""
    return noise_field(w, h, int(gen.integers(1 << 31)), cell) * 2 - 1


def paint_frame(canvas: np.ndarray, inner: tuple[int, int, int, int], inward: int, outward: int, wall: np.ndarray, paint: Callable[..., np.ndarray]) -> None:
    """Paint around a rectangle (left, top, right, bottom) on a uint8 canvas: a frame, its shade, and the wall beyond.

    Beyond `outward` px outside the rectangle the canvas is the `wall` tile
    (uint8, repeated from the canvas origin), copied in. In the ring from
    `inward` px inside the rectangle's edge to `outward` outside it,
    `paint(region, yy, xx, dx, dy)` paints a band: it gets the band's
    pixels in floats, their canvas rows and columns, and how far each lies
    outside the rectangle's vertical and horizontal edges (negative inside),
    and returns the band painted, which is rounded back. Only the ring is
    worked in floats, so a large board costs its frame's length rather than
    its area.
    """
    h, w = canvas.shape[:2]
    left, top, right, bottom = inner
    for band in _beyond(left - outward, top - outward, right + outward, bottom + outward, h, w):
        _tiled(canvas, band, wall)
    for y0, y1, x0, x1 in _ring(left, top, right, bottom, inward, outward, h, w):
        yy, xx = np.mgrid[y0:y1, x0:x1]
        dx = np.maximum(left - xx, xx - right).astype(np.float32)
        dy = np.maximum(top - yy, yy - bottom).astype(np.float32)
        painted = paint(canvas[y0:y1, x0:x1].astype(np.float32), yy, xx, dx, dy)
        canvas[y0:y1, x0:x1] = np.clip(painted + 0.5, 0, 255).astype(np.uint8)


def _tiled(canvas: np.ndarray, band: tuple[int, int, int, int], tile: np.ndarray) -> None:
    """Fill a band (y0, y1, x0, x1) of a canvas with a tile repeated from the canvas origin, one tile-sized block at a time."""
    y0, y1, x0, x1 = band
    th, tw = tile.shape[:2]
    for ty in range(y0 - y0 % th, y1, th):
        for tx in range(x0 - x0 % tw, x1, tw):
            a, b, c, d = max(y0, ty), min(y1, ty + th), max(x0, tx), min(x1, tx + tw)
            canvas[a:b, c:d] = tile[a - ty : b - ty, c - tx : d - tx]


def _ring(left: int, top: int, right: int, bottom: int, inward: int, outward: int, h: int, w: int) -> list[tuple[int, int, int, int]]:
    """The four bands (y0, y1, x0, x1) of a canvas from `inward` inside a rectangle's edge to `outward` outside it, without overlap."""
    t0, t1 = max(0, top - outward), min(h, top + inward)
    b0, b1 = max(0, bottom - inward), min(h, bottom + outward)
    l0, l1 = max(0, left - outward), min(w, left + inward)
    r0, r1 = max(0, right - inward), min(w, right + outward)
    bands = [(t0, t1, l0, r1), (b0, b1, l0, r1), (t1, b0, l0, l1), (t1, b0, r0, r1)]
    return [b for b in bands if b[1] > b[0] and b[3] > b[2]]


def _beyond(left: int, top: int, right: int, bottom: int, h: int, w: int) -> list[tuple[int, int, int, int]]:
    """The four bands (y0, y1, x0, x1) of a canvas outside a rectangle, without overlap."""
    top, bottom = max(0, top), min(h, bottom)
    left, right = max(0, left), min(w, right)
    bands = [(0, top, 0, w), (bottom, h, 0, w), (top, bottom, 0, left), (top, bottom, right, w)]
    return [b for b in bands if b[1] > b[0] and b[3] > b[2]]


def sheet(
    width: int,
    height: int,
    color: Color,
    *,
    seed: Any = 0,
    torn: Iterable[str] = (),
    shadow: float = 0.3,
    grain: float = 0.035,
) -> np.ndarray:
    """A sheet of paper `width` by `height` px: cut edges, optional torn sides, a faint grain, and a soft shadow.

    `torn` names the sides torn rather than cut (`top`, `bottom`, `left`,
    `right`); a torn side is ragged and shows a lighter fiber edge.
    """
    torn = set(torn)
    margin = 6
    w, h = int(width), int(height)
    corners = {"top": [(0, 0), (w, 0)], "right": [(w, 0), (w, h)], "bottom": [(w, h), (0, h)], "left": [(0, h), (0, 0)]}
    pts: list[np.ndarray] = []
    for side in ("top", "right", "bottom", "left"):
        a, b = corners[side]
        if side in torn:
            seg = rough_polygon([a, b], (seed, side), amount=3.2, step=5, closed=False)[:-1]
        else:
            seg = rough_polygon([a, b], (seed, side), amount=0.7, step=max(w, h), closed=False)[:-1]
        pts.extend(seg)
    poly = np.array(pts) + margin
    mask = polygon_mask(poly, w + 2 * margin, h + 2 * margin)
    tex = noise_field(w + 2 * margin, h + 2 * margin, (seed, "sheet"), 9.0)
    base = np.array(color, np.float32)[None, None, :] * (1 - grain + 2 * grain * tex[..., None])
    if torn:
        inner = cv2.erode(mask, np.ones((5, 5), np.uint8))
        fiber = ((mask.astype(np.float32) - inner) / 255.0)[..., None]
        base = base * (1 - 0.6 * fiber) + 255 * 0.6 * fiber
    out = np.dstack([np.clip(base, 0, 255).astype(np.uint8), mask])
    return with_shadow(out, strength=shadow) if shadow > 0 else out


def paint_block(width: int, height: int, color: Color, *, seed: Any = 0, rough: float = 6.0, streaks: float = 0.16) -> np.ndarray:
    """A rough-edged block of paint, meant to be laid with `mode="multiply"`: brush streaks along its length, ragged ends."""
    w, h = max(2, int(width)), max(2, int(height))
    margin = int(rough * 2) + 2
    poly = rough_polygon([(0, 0), (w, 0), (w, h), (0, h)], (seed, "paint"), amount=rough, step=max(8.0, rough * 3)) + margin
    mask = polygon_mask(poly, w + 2 * margin, h + 2 * margin).astype(np.float32)
    streak = noise_field(w + 2 * margin, h + 2 * margin, (seed, "streak"), max(6.0, h / 6), (8.0, 1.0))
    alpha = mask * (1 - streaks + streaks * streak)
    return rgba(np.clip(alpha, 0, 255).astype(np.uint8), color)


# ---------------------------------------------------------------- pictures: halftone and cut-outs


def halftone(gray: np.ndarray, cell: float = 7.0, angle: float = 45.0) -> np.ndarray:
    """A dot screen of a grayscale picture at `angle` degrees: 255 paper, 0 ink, dots as big as the dark is deep."""
    g = cv2.GaussianBlur(gray.astype(np.float32), (0, 0), max(0.5, cell * 0.35))
    dark = np.clip(1 - g / 255.0, 0, 1)
    h, w = gray.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
    a = math.radians(angle)
    u = (xx * math.cos(a) + yy * math.sin(a)) / cell
    v = (-xx * math.sin(a) + yy * math.cos(a)) / cell
    du = u - np.floor(u) - 0.5
    dv = v - np.floor(v) - 0.5
    d = np.sqrt(du * du + dv * dv)
    r = np.sqrt(dark) * 0.62
    ink = np.clip((r - d) * cell + 0.5, 0, 1)
    return (255 * (1 - ink)).astype(np.uint8)


def gray_of(piece: np.ndarray) -> np.ndarray:
    """A piece's luminance as `float32`."""
    return (piece[..., 0] * 0.299 + piece[..., 1] * 0.587 + piece[..., 2] * 0.114).astype(np.float32)


def halftone_piece(piece: np.ndarray, cell: float = 6.0, amount: float = 0.6, contrast: float = 1.2, tint: Color | None = None) -> np.ndarray:
    """A picture made newsprint: grayscale, contrast lifted, a 45-degree dot screen mixed in, optionally tinted."""
    g = gray_of(piece)
    g = np.clip((g - 128) * contrast + 128, 0, 255)
    dots = halftone(g, cell).astype(np.float32)
    v = g * (1 - amount) + dots * amount
    if tint is not None:
        rgb = v[..., None] * (np.array(tint, np.float32) / 255)
    else:
        rgb = np.repeat(v[..., None], 3, 2)
    return np.dstack([np.clip(rgb, 0, 255).astype(np.uint8), piece[..., 3]])


def cutout(piece: np.ndarray, edge: int = 7, *, seed: Any = 0, backing: Color = (252.0, 250.0, 244.0), shadow: float = 0.32) -> np.ndarray:
    """A picture cut out with scissors: a white edge about `edge` px wide in straight cuts round it, and a soft shadow."""
    margin = edge * 2 + 4
    p = pad(piece, margin)
    solid = (p[..., 3] > 110).astype(np.uint8) * 255
    k = 2 * edge + 1
    grown = cv2.dilate(solid, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
    contours, _ = cv2.findContours(grown, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_NONE)
    mask = np.zeros_like(grown)
    for i, contour in enumerate(contours):
        if cv2.contourArea(contour) < 20:
            continue
        cut = cv2.approxPolyDP(contour, max(1.5, edge * 0.55), True).reshape(-1, 2).astype(np.float64)
        cut += rng("scissor", seed, i).uniform(-0.8, 0.8, cut.shape)
        mask = np.maximum(mask, polygon_mask(cut, mask.shape[1], mask.shape[0]))
    under = rgba(mask, backing)
    out = over(under, p)
    return with_shadow(out, strength=shadow) if shadow > 0 else out


# ---------------------------------------------------------------- text


def text_width(text: str, role: str, size: int, tracking: float = 0.0) -> float:
    """The advance width of a line in pixels, with `tracking` px added between letters."""
    f = font(role, size)
    return f.getlength(text) + tracking * max(0, len(text) - 1)


def line_metrics(role: str, size: int) -> tuple[int, int]:
    """A face's ascent and descent at a size, in pixels."""
    return font(role, size).getmetrics()


def wrap(text: str, role: str, size: int, max_width: float) -> list[str]:
    """Lines of a text broken at spaces to fit `max_width`; a word wider than that keeps a line of its own. `\\n` forces a break."""
    lines: list[str] = []
    for para in str(text).split("\n"):
        current = ""
        for word in para.split():
            trial = f"{current} {word}".strip()
            if not current or text_width(trial, role, size) <= max_width:
                current = trial
            else:
                lines.append(current)
                current = word
        lines.append(current)
    return lines


def fit_text(
    text: str,
    role: str,
    max_width: float,
    max_height: float,
    *,
    largest: int = 200,
    smallest: int = 12,
    leading: float = 1.15,
) -> tuple[int, list[str]]:
    """The largest size at which a text, wrapped, fits a box, and its lines at that size."""
    lo, hi = smallest, max(smallest, largest)
    best = (smallest, wrap(text, role, smallest, max_width))
    while lo <= hi:
        mid = (lo + hi) // 2
        lines = wrap(text, role, mid, max_width)
        ascent, descent = line_metrics(role, mid)
        height = (len(lines) - 1) * mid * leading + ascent + descent
        widest = max(text_width(line, role, mid) for line in lines)
        if widest <= max_width and height <= max_height:
            best = (mid, lines)
            lo = mid + 1
        else:
            hi = mid - 1
    return best


def text_piece(
    text: str | Sequence[str],
    role: str,
    size: int,
    color: Color,
    *,
    align: str = "left",
    leading: float = 1.15,
    tracking: float = 0.0,
    stroke: int = 0,
    stroke_color: Color | None = None,
    margin: int = 2,
) -> np.ndarray:
    """Text as a piece: one line or several (a list, or `\\n` in a string), aligned left, center, or right.

    The piece is as wide as the widest line's advance and as tall as the
    lines' leading plus the face's ascent and descent, with `margin` px
    round it, so pieces of one face and size line up on their baselines.
    """
    lines = list(text) if not isinstance(text, str) else text.split("\n")
    f = font(role, size)
    ascent, descent = f.getmetrics()
    step = size * leading
    widths = [text_width(line, role, size, tracking) for line in lines]
    width = int(math.ceil(max(widths + [1]))) + 2 * margin + 2 * stroke
    height = int(math.ceil((len(lines) - 1) * step + ascent + descent)) + 2 * margin + 2 * stroke
    mask = Image.new("L", (width, height), 0)
    draw = ImageDraw.Draw(mask)
    edge = Image.new("L", (width, height), 0) if stroke and stroke_color is not None else None
    for i, line in enumerate(lines):
        x = margin + stroke + {"center": (max(widths) - widths[i]) / 2, "right": max(widths) - widths[i]}.get(align, 0)
        y = margin + stroke + ascent + i * step
        if tracking:
            for ch in line:
                draw.text((x, y), ch, fill=255, font=f, anchor="ls")
                if edge is not None:
                    ImageDraw.Draw(edge).text((x, y), ch, fill=255, font=f, anchor="ls", stroke_width=stroke)
                x += f.getlength(ch) + tracking
        else:
            draw.text((x, y), line, fill=255, font=f, anchor="ls", stroke_width=0 if edge is not None else stroke)
            if edge is not None:
                ImageDraw.Draw(edge).text((x, y), line, fill=255, font=f, anchor="ls", stroke_width=stroke)
    fill = np.asarray(mask)
    piece = rgba(fill, color)
    if edge is not None:
        piece = over(rgba(np.asarray(edge), stroke_color), piece)
    return piece


def typed(text: str, age: float, per_letter: float = 1.0) -> str:
    """The part of a text typed `age` frames after typing starts, one letter every `per_letter` frames."""
    if age < 0:
        return ""
    return text[: min(len(text), int(age / max(per_letter, 1e-6)) + 1)]


def letter_piece(
    ch: str,
    size: int,
    ink: Color,
    paper: Color,
    *,
    seed: Any = 0,
    role: str | None = None,
    inverse: bool | None = None,
) -> np.ndarray:
    """One cut-out letter: a character in a face picked by the seed, on its own scissor-cut scrap of paper.

    About one letter in four is inverse (paper on ink), as letters cut from
    different pages are. `role` and `inverse` fix what the seed would pick.
    """
    roles = ("heavy", "display", "serif", "type-bold")
    role = role or roles[int(hash01(seed, "face") * len(roles))]
    if inverse is None:
        inverse = hash01(seed, "inverse") < 0.25
    fg, bg = (paper, ink) if inverse else (ink, paper)
    glyph_size = int(size * (0.9 + 0.25 * hash01(seed, "size")))
    f = font(role, glyph_size)
    left, top, right, bottom = f.getbbox(ch, anchor="ls")
    gw, gh = max(1, right - left), max(1, bottom - top)
    padx = int(size * (0.10 + 0.08 * hash01(seed, "px")))
    pady = int(size * (0.08 + 0.08 * hash01(seed, "py")))
    w, h = gw + 2 * padx, gh + 2 * pady
    m = 4
    corners = [(0, 0), (w, 0), (w, h), (0, h)]
    r = rng("letter", seed)
    cut = np.array(corners, np.float64) + r.uniform(-size * 0.04, size * 0.04, (4, 2)) + m
    scrap = polygon_mask(cut, w + 2 * m, h + 2 * m)
    img = Image.new("L", (w + 2 * m, h + 2 * m), 0)
    ImageDraw.Draw(img).text((m + padx - left, m + pady - top), ch, fill=255, font=f, anchor="ls")
    glyph = np.asarray(img)
    piece = over(rgba(scrap, bg), rgba(glyph, fg))
    return with_shadow(piece, offset=(2, 3), blur=3, strength=0.3)


# ---------------------------------------------------------------- numbers

UNITS = ((1.0, ""), (1e3, "K"), (1e6, "M"), (1e9, "B"), (1e12, "T"))
"""The units a compact number is written in, smallest first."""


def rounded(value: float, decimals: int) -> Decimal:
    """A value rounded to `decimals` places as a reader rounds it: halves away from zero, on the digits it was written with.

    Python's `round` takes halves to the even neighbor and works on the
    binary float, so 12.5 would print as 12 and 2.675 as 2.67; a reader
    expects 13 and 2.68.
    """
    if not math.isfinite(value):
        raise ValueError(f"{value!r} is not a number that can be printed")
    return Decimal(repr(float(value))).quantize(Decimal(1).scaleb(-decimals), rounding=ROUND_HALF_UP)


def compact_unit(magnitude: float, decimals: int) -> tuple[float, str]:
    """The unit a compact number of this size is written in: the largest it reaches, or the next one up where it would print as a thousand."""
    i = 0
    while i + 1 < len(UNITS) and (magnitude >= UNITS[i + 1][0] or rounded(magnitude / UNITS[i][0], decimals) >= 1000):
        i += 1
    return UNITS[i]


def format_number(
    value: float,
    decimals: int = 0,
    *,
    step: int = 1,
    prefix: str = "",
    suffix: str = "",
    separator: str = ",",
    point: str = ".",
    compact: bool = False,
) -> str:
    """A number as it is printed on screen: rounded to `decimals` (`rounded`), thousands split by `separator`, with its prefix and suffix.

    The sign goes before the prefix (`-$1,200`), and a value that rounds to
    zero has none. `step` rounds to a multiple of itself first (a map gives
    a long distance to the nearest 10 or 100). `compact` writes thousands,
    millions, billions, and trillions as `K`, `M`, `B`, and `T` with
    `decimals` places, carrying a value that would print as a thousand of
    one unit into the next (999,960 at one place is `1.0M`, and 950 stays
    `950`). `point` is the decimal mark, for writing `1.234,5`.
    """
    decimals = max(0, int(decimals))
    magnitude = abs(float(value))
    size, unit = compact_unit(magnitude, decimals) if compact else UNITS[0]
    shown = rounded(magnitude / size / step, decimals) * step
    body = f"{shown:,.{decimals}f}".replace(",", "\x00").replace(".", point).replace("\x00", separator)
    sign = "-" if float(value) < 0 and shown > 0 else ""
    return f"{sign}{prefix}{body}{unit}{suffix}"


# ---------------------------------------------------------------- curves


def as_path(points: Sequence[Sequence[float]] | np.ndarray) -> np.ndarray:
    """Points as an `N x 2` float array."""
    arr = np.asarray(points, np.float64)
    return arr.reshape(-1, 2)


def path_length(path: np.ndarray) -> float:
    """A path's length in pixels."""
    if len(path) < 2:
        return 0.0
    return float(np.hypot(*np.diff(path, axis=0).T).sum())


def catmull_rom(points: Sequence[Sequence[float]], samples: int = 12, closed: bool = False) -> np.ndarray:
    """A smooth curve through every point (a centripetal-free Catmull-Rom spline), `samples` points a span."""
    p = as_path(points)
    if len(p) < 3:
        return p.copy()
    if closed:
        p = np.vstack([p[-1], p, p[0], p[1]])
    else:
        p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    t = np.linspace(0, 1, samples, endpoint=False)[:, None]
    t2, t3 = t * t, t * t * t
    out = []
    for i in range(1, len(p) - 2):
        p0, p1, p2, p3 = p[i - 1], p[i], p[i + 1], p[i + 2]
        out.append(0.5 * ((2 * p1) + (-p0 + p2) * t + (2 * p0 - 5 * p1 + 4 * p2 - p3) * t2 + (-p0 + 3 * p1 - 3 * p2 + p3) * t3))
    out.append(p[-2][None, :])
    return np.vstack(out)


def resample(path: np.ndarray, spacing: float) -> np.ndarray:
    """A path's points respaced every `spacing` px along its length, ends kept."""
    path = as_path(path)
    if len(path) < 2:
        return path.copy()
    seg = np.hypot(*np.diff(path, axis=0).T)
    s = np.concatenate([[0], np.cumsum(seg)])
    total = s[-1]
    if total <= 0:
        return path[:1].copy()
    n = max(2, int(math.ceil(total / max(spacing, 0.5))) + 1)
    at = np.linspace(0, total, n)
    return np.column_stack([np.interp(at, s, path[:, 0]), np.interp(at, s, path[:, 1])])


def cut_path(path: np.ndarray, fraction: float) -> np.ndarray:
    """The first `fraction` of a path's length."""
    path = as_path(path)
    if fraction >= 1 or len(path) < 2:
        return path
    if fraction <= 0:
        return path[:1]
    seg = np.hypot(*np.diff(path, axis=0).T)
    s = np.concatenate([[0], np.cumsum(seg)])
    stop = s[-1] * fraction
    i = int(np.searchsorted(s, stop))
    i = max(1, min(i, len(path) - 1))
    t = (stop - s[i - 1]) / max(1e-9, s[i] - s[i - 1])
    end = path[i - 1] + (path[i] - path[i - 1]) * t
    return np.vstack([path[:i], end])


def point_at(path: np.ndarray, fraction: float) -> tuple[float, float, float]:
    """The point a fraction of the way along a path and the path's heading there in degrees."""
    path = as_path(path)
    if len(path) == 1:
        return float(path[0, 0]), float(path[0, 1]), 0.0
    part = cut_path(path, max(1e-4, clamp01(fraction)))
    end = part[-1]
    prev = part[-2] if len(part) > 1 else path[0]
    nxt = path[min(len(path) - 1, len(part))] if fraction < 1 else end
    d = (end - prev) if np.hypot(*(end - prev)) > 1e-6 else (nxt - end)
    return float(end[0]), float(end[1]), math.degrees(math.atan2(d[1], d[0]))


def dashes(path: np.ndarray, on: float = 18.0, off: float = 12.0) -> list[np.ndarray]:
    """A path broken into dashes `on` px long with gaps of `off` px."""
    path = resample(path, 2.0)
    if len(path) < 2:
        return [path]
    seg = np.hypot(*np.diff(path, axis=0).T)
    s = np.concatenate([[0], np.cumsum(seg)])
    period = on + off
    keep = (s % period) < on
    out = []
    start = None
    for i, k in enumerate(keep):
        if k and start is None:
            start = i
        if (not k or i == len(keep) - 1) and start is not None:
            end = i + 1 if k else i
            if end - start >= 2:
                out.append(path[start:end])
            start = None
    return out


def jitter_path(path: np.ndarray, seed: Any, variant: int, amount: float = 1.0) -> np.ndarray:
    """A path nudged along its normal by a smooth wobble, a different one for each of the three variants."""
    if amount <= 0 or len(path) < 3:
        return path
    seg = np.hypot(*np.diff(path, axis=0).T)
    s = np.concatenate([[0], np.cumsum(seg)])
    d = np.gradient(path, axis=0)
    n = np.column_stack([-d[:, 1], d[:, 0]])
    n /= np.maximum(np.hypot(n[:, 0], n[:, 1]), 1e-9)[:, None]
    p1 = hash01(seed, variant, 1) * 6.283
    p2 = hash01(seed, variant, 2) * 6.283
    wob = 0.65 * np.sin(s / 83.0 * 6.283 + p1) + 0.35 * np.sin(s / 31.0 * 6.283 + p2)
    return path + n * (wob * amount)[:, None]


# ---------------------------------------------------------------- ink


def _paths(paths: np.ndarray | Sequence) -> list[np.ndarray]:
    """One path or several as a list of `N x 2` arrays: an array or a list of points is one path, a list of those is several."""
    if isinstance(paths, np.ndarray):
        return [as_path(paths)] if paths.ndim == 2 else [as_path(p) for p in paths]
    items = list(paths)
    if not items:
        return []
    first = items[0]
    if isinstance(first, np.ndarray):
        return [as_path(paths)] if first.ndim == 1 else [as_path(p) for p in items]
    if len(first) == 2 and all(isinstance(v, (int, float, np.number)) for v in first):
        return [as_path(items)]
    return [as_path(p) for p in items]


def ink(
    canvas: np.ndarray,
    paths: np.ndarray | Sequence,
    color: Color,
    weight: float = 6.0,
    *,
    reveal: float = 1.0,
    seed: Any = 0,
    variant: int = 0,
    wobble: float = 1.0,
    dashed: tuple[float, float] | None = None,
    opacity: float = 1.0,
    mode: str = "normal",
) -> Box | None:
    """Draw one or more paths, in screen pixels, as one ink of constant `weight`, revealed to a fraction of their length.

    The paths draw in order, the next starting where the last finished, so
    an arrow's shaft draws before its head. All of them go into one mask
    before it is blended, so where strokes cross the ink stays one coat.
    `variant` (0 to 2, `ink_variant(f)`) picks the hand's jitter;
    `dashed` is `(on, off)` in px. Returns the box drawn, or nothing.
    """
    prepared = []
    for i, p in enumerate(_paths(paths)):
        if len(p) == 0:
            continue
        p = resample(p, 3.0) if len(p) > 1 else p
        prepared.append(jitter_path(p, (seed, i), variant, wobble))
    if not prepared:
        return None
    if reveal < 1:
        lengths = [path_length(p) for p in prepared]
        total = sum(lengths)
        budget = total * clamp01(reveal)
        shown = []
        for p, length in zip(prepared, lengths):
            if budget <= 0:
                break
            shown.append(cut_path(p, budget / length) if length > budget else p)
            budget -= length
        prepared = shown
        if not prepared:
            return None
    if dashed:
        prepared = [d for p in prepared for d in dashes(p, *dashed)]
    allpts = np.vstack(prepared)
    H, W = canvas.shape[:2]
    half = weight / 2 + 2
    x0 = int(max(0, math.floor(allpts[:, 0].min() - half)))
    y0 = int(max(0, math.floor(allpts[:, 1].min() - half)))
    x1 = int(min(W, math.ceil(allpts[:, 0].max() + half) + 1))
    y1 = int(min(H, math.ceil(allpts[:, 1].max() + half) + 1))
    if x0 >= x1 or y0 >= y1:
        return None
    mask = np.zeros((y1 - y0, x1 - x0), np.uint8)
    thick = max(1, int(round(weight)))
    for p in prepared:
        q = np.round((p - (x0, y0)) * 4).astype(np.int32)
        if len(q) == 1 or path_length(p) < 0.5:
            cv2.circle(mask, tuple(int(v) for v in q[0]), max(2, int(weight * 2)), 255, -1, cv2.LINE_AA, 2)
        else:
            cv2.polylines(mask, [q], False, 255, thick, cv2.LINE_AA, 2)
    blend_mask(canvas, mask, x0, y0, color, opacity, mode)
    return Box(float(allpts[:, 0].min() - half), float(allpts[:, 1].min() - half), float(allpts[:, 0].max() + half), float(allpts[:, 1].max() + half))


def circle_path(cx: float, cy: float, rx: float, ry: float | None = None, *, seed: Any = 0, overshoot: float = 0.14, steps: int = 72) -> np.ndarray:
    """A hand-drawn loop round a point: a little more than one turn, its radius wandering, not quite closing on itself."""
    ry = rx if ry is None else ry
    start = hash01(seed, "start") * 2 * math.pi
    tilt = math.radians(signed(seed, "tilt") * 8)
    t = np.linspace(0, (1 + overshoot) * 2 * math.pi, steps)
    wander = 1 + 0.05 * np.sin(2 * t + hash01(seed, "w") * 6.28) - 0.06 * (t / t[-1])
    x = np.cos(t + start) * rx * wander
    y = np.sin(t + start) * ry * wander
    xr = x * math.cos(tilt) - y * math.sin(tilt)
    yr = x * math.sin(tilt) + y * math.cos(tilt)
    return np.column_stack([cx + xr, cy + yr])


def underline_path(x0: float, x1: float, y: float, *, seed: Any = 0, sag: float = 4.0) -> np.ndarray:
    """A hand-drawn underline from `x0` to `x1`: a slight arc and tilt, the end flicked."""
    t = np.linspace(0, 1, 24)
    tilt = signed(seed, "tilt") * 5
    xs = x0 + (x1 - x0) * t
    ys = y + np.sin(t * math.pi) * sag * (0.5 + hash01(seed, "sag")) + tilt * (t - 0.5)
    ys[-3:] -= np.array([1, 2.5, 5]) * (0.5 + hash01(seed, "flick"))
    return np.column_stack([xs, ys])


def cross_paths(cx: float, cy: float, size: float, *, seed: Any = 0) -> list[np.ndarray]:
    """A hand-drawn X: two strokes, the second a little longer."""
    s = size / 2
    j = [signed(seed, k) * size * 0.06 for k in range(8)]
    return [
        np.array([[cx - s + j[0], cy - s + j[1]], [cx + s + j[2], cy + s + j[3]]]),
        np.array([[cx + s * 1.05 + j[4], cy - s + j[5]], [cx - s * 1.08 + j[6], cy + s * 1.05 + j[7]]]),
    ]


def splash_paths(cx: float, cy: float, radius: float, *, seed: Any = 0, count: int = 9) -> list[np.ndarray]:
    """Short strokes bursting out round a point, as a cartoon impact is drawn."""
    out = []
    for i in range(count):
        a = (i + 0.5 * signed(seed, i, "a")) / count * 2 * math.pi
        r0 = radius * (0.62 + 0.12 * hash01(seed, i, "r0"))
        r1 = radius * (0.95 + 0.3 * hash01(seed, i, "r1"))
        out.append(np.array([[cx + math.cos(a) * r0, cy + math.sin(a) * r0], [cx + math.cos(a) * r1, cy + math.sin(a) * r1]]))
    return out


def scribble_path(box: Box, *, seed: Any = 0, rows: int | None = None) -> np.ndarray:
    """A zigzag scribble filling a box back and forth, as a hand shades or crosses out."""
    rows = rows or max(3, int(box.h / 14))
    pts = []
    for i in range(rows + 1):
        y = box.y0 + box.h * i / rows
        left = box.x0 + box.w * 0.05 * hash01(seed, i, "l")
        right = box.x1 - box.w * 0.05 * hash01(seed, i, "r")
        slant = box.h / rows * 0.6
        pts.append((left, y) if i % 2 == 0 else (right, y - slant))
        pts.append((right, y - slant) if i % 2 == 0 else (left, y))
    return as_path(pts)


def arrowhead(tip: Sequence[float], heading: float, size: float = 22.0, spread: float = 28.0) -> np.ndarray:
    """The two barbs of an arrowhead at `tip` pointing along `heading` degrees, as one path through the tip."""
    a = math.radians(heading)
    left = a + math.pi - math.radians(spread)
    right = a + math.pi + math.radians(spread)
    tx, ty = tip
    return np.array([
        [tx + math.cos(left) * size, ty + math.sin(left) * size],
        [tx, ty],
        [tx + math.cos(right) * size, ty + math.sin(right) * size],
    ])


def arrow_paths(path: np.ndarray, head: float = 24.0) -> list[np.ndarray]:
    """A shaft and, at its end, a head: the paths `ink` draws in that order."""
    path = as_path(path)
    if len(path) < 2:
        return [path]
    x, y, heading = point_at(path, 1.0)
    return [path, arrowhead((x, y), heading, head)]


# ---------------------------------------------------------------- caches


class PieceCache:
    """Pieces kept between frames, the least recently used dropped once they pass `max_bytes`.

    A piece is made once (a word, a cut-out, a card) and laid on every frame
    it is seen; the bound keeps a long video's memory flat, since an
    element's pieces are used only while it is on screen. An RGBA piece is
    counted twice: once laid, `composite` keeps its premultiplied twin
    (`premultiplied`) for as long as the piece lives, so the bound holds
    for both.
    """

    def __init__(self, max_bytes: int = 320 * 1024 * 1024):
        self.max_bytes = max_bytes
        self.bytes = 0
        self._items: OrderedDict[Any, Any] = OrderedDict()

    def get(self, key: Any, make: Callable[[], Any]) -> Any:
        """The value kept under `key`, made by `make` the first time."""
        if key in self._items:
            self._items.move_to_end(key)
            return self._items[key]
        value = make()
        size = _nbytes(value)
        self._items[key] = value
        self.bytes += size
        while self.bytes > self.max_bytes and len(self._items) > 1:
            _, old = self._items.popitem(last=False)
            self.bytes -= _nbytes(old)
        return value

    def __len__(self) -> int:
        return len(self._items)


def _nbytes(value: Any) -> int:
    """The bytes a cached value holds, an RGBA piece's premultiplied twin included."""
    if isinstance(value, np.ndarray):
        twin = value.ndim == 3 and value.shape[2] == 4 and value.dtype == np.uint8
        return int(value.nbytes) * (2 if twin else 1)
    if isinstance(value, (list, tuple)):
        return sum(_nbytes(v) for v in value) + 64
    if isinstance(value, dict):
        return sum(_nbytes(v) for v in value.values()) + 64
    return 64


# ---------------------------------------------------------------- worlds and styles


class World:
    """What lies under every element of a scene: a canvas the camera looks at, its places, and its named views.

    World coordinates are pixels of the world at zoom 1. The base class is a
    plain field the size of the frame in the `background` color; a style
    subclasses it (or uses `camera.PictureWorld`, a picture with a mip
    pyramid) and overrides `draw`, and `to_world` where its places have
    names (a map's countries). A world whose `draw` moves by itself every
    frame (rain on a window, a scrolling grid) sets `moves`, and the check
    that no stretch is still then counts the whole video as moving.
    """

    moves: bool = False

    def __init__(
        self,
        width: int,
        height: int,
        *,
        frame: Sequence[int] = VERTICAL,
        background: Color = (0.0, 0.0, 0.0),
        views: dict[str, Any] | None = None,
        places: dict[str, Sequence[float]] | None = None,
    ):
        self.width, self.height = int(width), int(height)
        self.frame = (int(frame[0]), int(frame[1]))
        self.background = background
        self.views: dict[str, Any] = dict(views or {})
        self.places: dict[str, tuple[float, float]] = {k: (float(v[0]), float(v[1])) for k, v in (places or {}).items()}

    def draw(self, canvas: np.ndarray, view: View, f: int) -> None:
        """Paint the world as `view` sees it at frame `f` over the whole canvas."""
        canvas[:] = self.background

    def to_world(self, place: Any) -> tuple[float, float]:
        """A place as world pixels: `[x, y]`, or a name the world knows."""
        if isinstance(place, (list, tuple)) and len(place) == 2 and all(isinstance(v, (int, float)) for v in place):
            return float(place[0]), float(place[1])
        if isinstance(place, str) and place in self.places:
            return self.places[place]
        known = ", ".join(sorted(self.places)[:12]) or "none"
        raise KeyError(f"unknown place {place!r}: a place is [x, y] in world pixels or a named place ({known})")

    def home(self) -> View:
        """The view before any camera key: the world's center, the frame filled."""
        zoom = max(self.frame[0] / max(1, self.width), self.frame[1] / max(1, self.height))
        return View(self.width / 2, self.height / 2, zoom)

    def view(self, spec: Any) -> View:
        """A view from what a scene gives: a named view, `{"at": place, "zoom": z}`, or `{"box": [x0, y0, x1, y1]}` fitted to the safe area."""
        if isinstance(spec, View):
            return spec
        if isinstance(spec, str):
            if spec not in self.views:
                raise KeyError(f"unknown view {spec!r}; the world names {', '.join(self.views) or 'none'}")
            return self.view(self.views[spec])
        if not isinstance(spec, dict):
            raise KeyError(f"a view is a name or {{\"at\": place, \"zoom\": z}}, not {spec!r}")
        if "box" in spec:
            x0, y0, x1, y1 = (float(v) for v in spec["box"])
            safe = safe_box(self.frame)
            zoom = min(safe.w / max(1.0, x1 - x0), safe.h / max(1.0, y1 - y0))
            # Center the box on the safe area, not the frame, so it clears a vertical frame's bands
            cx = (x0 + x1) / 2 - (safe.cx - self.frame[0] / 2) / zoom
            cy = (y0 + y1) / 2 - (safe.cy - self.frame[1] / 2) / zoom
            return View(cx, cy, zoom * float(spec.get("zoom", 1.0)))
        home = self.home()
        cx, cy = self.to_world(spec["at"]) if "at" in spec else (home.cx, home.cy)
        return View(cx, cy, float(spec.get("zoom", home.zoom)))


def resolve(scene: dict, ref: Any, depth: int = 0) -> tuple[float, float] | None:
    """A place in a scene's data as world pixels, before any world exists: `[x, y]`, or an element's id followed to its place; nothing for any other.

    A world sized from what its scene puts where (a board) reads its places
    this way while it is built; `World.to_world` reads them once it is.
    """
    if isinstance(ref, (list, tuple)) and len(ref) == 2 and all(isinstance(v, (int, float)) for v in ref):
        return float(ref[0]), float(ref[1])
    if isinstance(ref, str) and depth < 8:
        for data in scene.get("elements", []):
            if isinstance(data, dict) and data.get("id") == ref:
                return resolve(scene, data.get("place"), depth + 1)
    return None


class PlainWorld(World):
    """A field the size of the frame: a flat color, lighter at its `center` if given and darkened toward its corners by `vignette`.

    The field is drawn once and copied each frame; it does not follow the
    camera, so a punch zoom or a shake moves what is on it, not the field.
    """

    def __init__(self, frame: Sequence[int], background: Color, *, vignette: float = 0.0, center: Color | None = None, views: dict[str, Any] | None = None):
        super().__init__(frame[0], frame[1], frame=frame, background=background, views=views)
        w, h = self.frame
        field_ = np.empty((h, w, 3), np.float32)
        field_[:] = background
        if vignette > 0 or center is not None:
            yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
            d = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2) / math.sqrt(2)
            if center is not None:
                k = np.clip(d * 1.25, 0, 1) ** 1.4
                field_ = np.array(center, np.float32) + (np.array(background, np.float32) - np.array(center, np.float32)) * k[..., None]
            if vignette > 0:
                field_ *= (1 - vignette * np.clip(d, 0, 1) ** 1.8)[..., None]
        self.field = field_.astype(np.float32)

    def draw(self, canvas: np.ndarray, view: View, f: int) -> None:
        """Copy the field onto the canvas."""
        np.copyto(canvas, self.field)

    def home(self) -> View:
        """The frame itself, at zoom 1."""
        return View(self.width / 2, self.height / 2, 1.0)


@dataclass
class Style:
    """What a style module exposes as `STYLE`: its name, look, kinds, world, and demo.

    - `kinds`: extra element kinds, name to draw function (`elements.kind`
      documents the signature); they join the shared ones.
    - `build_world(scene, size)`: the world a scene is drawn on; a plain
      field in the `paper` color where left out.
    - `demo()`: `(scene, timing)`, a short scene with made-up timing that
      `cutroom motion preview` renders without a voice.
    - `props`: built-in piece names to `fn(palette, seed, element) -> RGBA`.
    - `grain`: the `Grain` settings (`amount` 0.035, `specks` 220, `dark`,
      `seed`).
    - `twos`: whether motion is drawn on twos; `boil`: `(px, degrees)`.
    - `fonts`: which font role the shared kinds use for `title`, `label`,
      `note`, and `body` text, so a card reads in the style's own type.
    - `draft(timing, size, name)`: a full first scene from the timing alone
      (`new STYLE --from`), for the styles that can make one.
    - `skeleton(size)`: fields a new scene of this style starts with.
    - `drift`: how far the camera breathes (a fraction of zoom), so a held
      shot is never quite still.
    - `overlay(ctx, canvas, f)`: drawn after every element of a frame and
      before the grain, for what sits above everything (the whiteboard's
      hand, which can glide in before a drawing's `at`).
    - `problems(scene)`: the style's own checks of a scene, one sentence
      each, which `check` lists with the engine's (a board's string across
      typed words, a whiteboard's words over a drawing); none by default.
    - `defaults`: kind name to the fields laid under every element of that
      kind (`{"text": {"arrive": "fade", "font": "display"}}`); a project
      style's `kinds` sets them, and an element's own fields win.
    - `texture`: frame textures over every frame, `{name: strength}`
      (`looks.FrameTextures`: `fiber`, `halftone`, `scanlines`, `bloom`).
    - `ease`: the easing every arrival takes (`looks.eased`: `snappy`,
      `soft`, `bouncy`, `linear`); None keeps each arrival's own curve.
    - `stagger`: frames between elements that arrive on the same frame.
    - `type_scale`: how much larger the shared text kinds set their type
      than their `size` says (`Ctx.type_size`), so bigger type is one
      change in the style.
    """

    name: str
    title: str
    summary: str
    palette: Palette
    kinds: dict[str, Callable[..., Any]] = field(default_factory=dict)
    build_world: Callable[[dict, tuple[int, int]], World] | None = None
    demo: Callable[[], tuple[dict, dict]] | None = None
    props: dict[str, Callable[..., np.ndarray]] = field(default_factory=dict)
    grain: dict[str, Any] = field(default_factory=dict)
    twos: bool = True
    boil: tuple[float, float] = (1.5, 0.4)
    fonts: dict[str, str] = field(default_factory=dict)
    draft: Callable[..., dict] | None = None
    skeleton: Callable[[tuple[int, int]], dict] | None = None
    drift: float = 0.0
    overlay: Callable[[Any, np.ndarray, int], None] | None = None
    problems: Callable[[Any], list[str]] | None = None
    defaults: dict[str, dict[str, Any]] = field(default_factory=dict)
    texture: dict[str, float] = field(default_factory=dict)
    ease: str | None = None
    stagger: int = 0
    type_scale: float = 1.0

    def font_role(self, use: str) -> str:
        """The font role this style sets for a use (`title`, `label`, `note`, `body`), else the shared default."""
        defaults = {"title": "heavy", "label": "type-bold", "note": "marker", "body": "type"}
        return self.fonts.get(use, defaults.get(use, "type"))

    def world(self, scene: dict, size: tuple[int, int]) -> World:
        """The world a scene of this style is drawn on."""
        if self.build_world is not None:
            return self.build_world(scene, size)
        return PlainWorld(size, self.palette.get("paper"))

    def make_grain(self, size: tuple[int, int]) -> Grain:
        """This style's grain for a frame size."""
        g = self.grain
        return grain_for(
            (int(size[0]), int(size[1])),
            int(g.get("seed", 7)),
            float(g.get("amount", 0.035)),
            int(g.get("specks", 220)),
            bool(g.get("dark", False)),
        )
