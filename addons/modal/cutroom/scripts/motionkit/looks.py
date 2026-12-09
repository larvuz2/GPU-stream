"""The looks any style sets by data: hand-cut and torn edges, printed fills, shadows and glows, easing, idle motion, and textures over the frame.

Every look is a field, read where the shared kinds draw, so a style turns
one on for all its elements through `kinds` defaults (`{"shape": {"wobble":
4}}`) and a scene turns it on for one element; the style-wide ones
(`texture`, `ease`, `stagger`, `type_scale`) are fields of the style itself.
Each costs one piece made once: an edge, a fill, a shadow, or a glow is
drawn into a piece the frame cache keeps (`Ctx.piece`), and a frame texture
is one full-frame map made for the frame size, so a frame pays a blend, not
a drawing.

Edges (`edged`). `wobble` (px) bends an outline along smooth waves, as if
cut by hand with scissors; `rough` (px) breaks it into short uneven steps,
the edge of torn or cut paper; `torn` (a role) shows a ragged rim of that
color under the fill, the white core torn paper shows. Where the style
draws on twos, a wobbly edge is redrawn every two frames among three
drawings (`EDGE_DRAWINGS`), the boil of a hand-cut animation; `redraw:
false` keeps one.

Fills (`textured_fill`). `texture: "halftone"` prints a shape's fill as a
dot screen whose dots swell toward one corner, the tone of a cheap print;
`"crayon"` leaves the paper showing through streaks, a dry brush or wax
crayon.

Around a piece (`around`). `shadow` (true, or a strength 0 to 1) lays a
soft dark copy below and to the right; `glow` (a role, or `{"color", "size",
"strength"}`) lays a blurred copy of that color all round, a neon tube or a
lit sign; `misprint` (a role, or `{"color", "dx", "dy"}`) lays a copy in a
second ink a few px off register, multiplied on paper as overprinting is.
Shapes and pictures bake their own `shadow` into the piece, so `around`
adds one only to the kinds that do not; a style's own kind takes these only
where it says so (`KindInfo.looks`).

Motion. The style's `ease` (`snappy`, `soft`, `bouncy`, `linear`; an
element's `arrive_ease` for one element, since a mover's `ease` already
names its travel) reshapes every arrival's curve and length
(`eased_arrival`); left out, the arrivals keep their own curves. `idle` (`float`, `sway`, `pulse`, or
`{"move", "amount", "period"}`) keeps a resting element moving slowly
(`idle_motion`), so a held frame is alive without boil. `stagger` (style or
scene, frames) spreads elements that arrive on the same frame one after
another in the scene's order (`Scene` applies it).

Frame textures (`FrameTextures`), set by the style's `texture`, a list of
names or `{name: strength}`: `fiber` (paper fibers and a faint mottle),
`halftone` (a fine dot screen over everything), `scanlines` (a screen's
lines), `bloom` (light bleeding from the bright parts: the only one drawn
each frame, from a quarter-size copy).
"""

from __future__ import annotations

import math
from typing import Any, Sequence

import cv2
import numpy as np

from . import core

EASE_NAMES = ("snappy", "soft", "bouncy", "linear")
# How much longer than its usual length an arrival takes under each easing
EASE_LENGTH = {"snappy": 0.7, "soft": 1.6, "bouncy": 1.5, "linear": 1.0}
IDLE_NAMES = ("float", "sway", "pulse")
# Each idle move's amount (px, degrees, or a fraction of size) and period (seconds)
IDLE_DEFAULTS = {"float": (10.0, 4.0), "sway": (2.5, 5.0), "pulse": (0.03, 2.4)}
FILL_TEXTURES = ("halftone", "crayon")
FRAME_TEXTURES = ("fiber", "halftone", "scanlines", "bloom")
EDGE_DRAWINGS = 3
"""How many drawings a redrawn wobbly edge cycles through on twos."""
BAKED_SHADOW = ("shape", "picture")
"""The shared kinds that draw their own `shadow` into their piece, which `around` leaves to them."""
DARK_PAPER = 0.18
"""The paper luminance below which a field counts as dark, where glows are screened and misprints laid over."""


# ---------------------------------------------------------------- motion


def eased(name: str, t: float) -> float:
    """An easing curve at `t` (0 to 1): `snappy` (a sharp start that settles), `soft` (slow in and out), `bouncy` (past the mark and back), `linear`."""
    t = core.clamp01(t)
    if name == "snappy":
        return 1 - (1 - t) ** 4
    if name == "soft":
        return core.smoothstep(t)
    if name == "bouncy":
        return core.ease_out_back(t, 2.4)
    return t


def eased_arrival(
    mode: str, age: float, ease: str, frames: int, size: Sequence[int]
) -> tuple[float, float, float, float] | None:
    """An arrival's `(scale, opacity, dx, dy)` under an easing, or None for an arrival easing does not reshape (`draw`, `type`, `wipe`, `none`).

    `frames` is the arrival's usual length (`ARRIVE_FRAMES`); the easing
    stretches or shortens it (`EASE_LENGTH`). A `slap` lands from 30% larger,
    a `pop` and a `grow` grow from small, the slides travel, and every one
    fades in over its first third.
    """
    if mode not in (
        "slap",
        "pop",
        "fade",
        "slide",
        "grow",
        "from-left",
        "from-right",
        "from-above",
    ):
        return None
    span = max(1.0, frames * EASE_LENGTH.get(ease, 1.0))
    e = eased(ease, (age + 1) / span)
    seen = core.clamp01((age + 1) / max(1.0, span / 3))
    w, h = size
    if mode == "slap":
        return 1.3 - 0.3 * e, seen, 0.0, 0.0
    if mode == "pop":
        return max(0.0, e), 1.0, 0.0, 0.0
    if mode == "fade":
        return 1.0, core.clamp01(e), 0.0, 0.0
    if mode == "slide":
        return 1.0, seen, 0.0, (1 - e) * h * 0.12
    if mode == "grow":
        return 0.2 + 0.8 * e, seen, 0.0, 0.0
    fx, fy = {
        "from-left": (-0.12, 0.0),
        "from-right": (0.12, 0.0),
        "from-above": (0.0, -0.12),
    }[mode]
    return 1.0, seen, (1 - e) * fx * w, (1 - e) * fy * h


def idle_spec(value: Any) -> tuple[str, float, float]:
    """An `idle` field as `(move, amount, period)`; raises `ValueError` with a sentence on anything else."""
    if isinstance(value, str):
        value = {"move": value}
    if not isinstance(value, dict) or value.get("move") not in IDLE_NAMES:
        raise ValueError(
            f'idle is one of {", ".join(IDLE_NAMES)}, or {{"move", "amount", "period"}}'
        )
    amount, period = IDLE_DEFAULTS[value["move"]]
    return (
        str(value["move"]),
        float(value.get("amount", amount)),
        max(0.2, float(value.get("period", period))),
    )


def idle_motion(
    value: Any, seed: int, seconds: float
) -> tuple[float, float, float, float]:
    """An idle move's `(dx, dy, degrees, scale)` at a time: a slow float up and down, a sway about the anchor, or a pulse in size, each starting at its own phase."""
    move, amount, period = idle_spec(value)
    phase = (seed % 6283) / 1000.0
    wave = math.sin(2 * math.pi * seconds / period + phase)
    if move == "float":
        return (
            amount
            * 0.35
            * math.sin(2 * math.pi * seconds / (period * 1.7) + phase * 2),
            amount * wave,
            0.0,
            1.0,
        )
    if move == "sway":
        return 0.0, 0.0, amount * wave, 1.0
    return 0.0, 0.0, 0.0, 1.0 + amount * wave


def staggered(ats: Sequence[int], ends: Sequence[int], stagger: int) -> list[int]:
    """Arrival frames with those that share a frame spread `stagger` frames apart in order, each kept at least a frame before it leaves."""
    if stagger <= 0:
        return list(ats)
    seen: dict[int, int] = {}
    out = []
    for at, until in zip(ats, ends):
        k = seen.get(at, 0)
        seen[at] = k + 1
        out.append(min(at + k * stagger, max(at, until - 1)))
    return out


# ---------------------------------------------------------------- edges


def _resampled(points: np.ndarray, step: float, closed: bool) -> np.ndarray:
    """A polyline's points again, about `step` px apart along it."""
    pts = np.asarray(points, np.float64)
    if closed and np.hypot(*(pts[0] - pts[-1])) > 1e-6:
        pts = np.vstack([pts, pts[:1]])
    seg = np.hypot(*np.diff(pts, axis=0).T)
    total = float(seg.sum())
    if total <= 0:
        return pts
    at = np.concatenate([[0.0], np.cumsum(seg)])
    n = max(8, int(total / max(1.0, step)))
    s = np.linspace(0, total, n + 1)[:-1] if closed else np.linspace(0, total, n)
    return np.stack([np.interp(s, at, pts[:, 0]), np.interp(s, at, pts[:, 1])], axis=1)


def _normals(pts: np.ndarray, closed: bool) -> np.ndarray:
    """Unit normals of a polyline, pointing out of a closed outline drawn either way round."""
    if closed:
        tangent = np.roll(pts, -1, axis=0) - np.roll(pts, 1, axis=0)
    else:
        tangent = np.gradient(pts, axis=0)
    normal = np.stack([tangent[:, 1], -tangent[:, 0]], axis=1)
    normal /= np.maximum(np.hypot(normal[:, 0], normal[:, 1]), 1e-9)[:, None]
    if closed:
        x, y = pts[:, 0], pts[:, 1]
        if float(np.dot(x, np.roll(y, -1)) - np.dot(np.roll(x, -1), y)) < 0:
            normal = -normal
    return normal


def edged(
    outlines: Sequence[np.ndarray],
    seed: Any,
    *,
    wobble: float = 0.0,
    rough: float = 0.0,
    grow: float = 0.0,
) -> list[np.ndarray]:
    """Outlines with a hand-cut edge: bent along smooth waves up to `wobble` px, broken into uneven steps up to `rough` px, pushed out by `grow` px."""
    out = []
    r = core.rng("edge", seed)
    for o in outlines:
        closed = len(o) > 2 and np.hypot(*(o[0] - o[-1])) < 1.0
        pts = _resampled(o, max(2.0, min(6.0, rough * 1.5)) if rough else 6.0, closed)
        normal = _normals(pts, closed)
        along = np.concatenate([[0.0], np.cumsum(np.hypot(*np.diff(pts, axis=0).T))])
        total = max(1.0, along[-1] + (np.hypot(*(pts[0] - pts[-1])) if closed else 0.0))
        shift = np.full(len(pts), grow, np.float64)
        if wobble:
            for waves, weight in ((2, 0.5), (5, 0.35), (11, 0.15)):
                cycles = (
                    max(1, round(waves * total / 900))
                    if closed
                    else waves * total / 900
                )
                shift += (
                    wobble
                    * weight
                    * np.sin(
                        2 * np.pi * cycles * along / total + r.uniform(0, 2 * np.pi)
                    )
                )
        if rough:
            jag = r.uniform(-rough, rough, len(pts))
            jag = (
                (jag + np.roll(jag, 1) * 0.5 + np.roll(jag, -1) * 0.5) / 2
                if closed
                else jag
            )
            shift += jag
        moved = pts + normal * shift[:, None]
        if closed:
            moved = np.vstack([moved, moved[:1]])
        out.append(moved)
    return out


def edge_drawing(el: Any, style: Any, f: int) -> int:
    """Which of an element's edge drawings frame `f` shows: one, or on a style drawn on twos three in turn every two frames."""
    if (
        not (el.get("wobble") or el.get("rough"))
        or not style.twos
        or el.get("redraw", True) is False
    ):
        return 0
    return (f // 2) % EDGE_DRAWINGS


def edge_margin(el: Any) -> float:
    """How far an element's edge treatments can push its outline beyond its box, px."""
    rough = float(el.get("rough", 0) or 0)
    if el.get("torn"):
        rough = max(rough, 2.0) * 1.5
    return float(el.get("wobble", 0) or 0) + 1.8 * rough + 2


# ---------------------------------------------------------------- fills


def textured_fill(
    mask: np.ndarray, texture: str, seed: Any, pitch: float | None = None
) -> np.ndarray:
    """A fill mask printed as a dot screen (`halftone`) or laid on with a dry crayon (`crayon`); raises `ValueError` with a sentence for another texture."""
    h, w = mask.shape[:2]
    if texture == "halftone":
        p = pitch or float(np.clip(min(w, h) / 13, 8, 28))
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        u, v = (xx + yy) / math.sqrt(2) / p, (yy - xx) / math.sqrt(2) / p
        dist = np.sqrt((u - np.round(u)) ** 2 + (v - np.round(v)) ** 2) * p
        # The tone deepens toward the lower right: small dots in the light, dots that merge in the shade
        tone = np.clip(
            0.25 + 0.85 * ((xx / max(1, w)) * 0.45 + (yy / max(1, h)) * 0.55), 0, 1
        )
        radius = p * 0.72 * np.sqrt(tone)
        dots = np.clip(radius - dist + 0.5, 0, 1)
        return (mask.astype(np.float32) * dots).astype(np.uint8)
    if texture == "crayon":
        streak = core.noise_field(w, h, ("crayon", seed), 9.0, (5.0, 0.5))
        tooth = core.noise_field(w, h, ("tooth", seed), 1.4)
        cover = np.clip((0.5 * streak + 0.5 * tooth - 0.12) * 4.5, 0, 1)
        return (mask.astype(np.float32) * cover).astype(np.uint8)
    raise ValueError(
        f"texture {texture!r} is not a fill; the fills are {', '.join(FILL_TEXTURES)}"
    )


# ---------------------------------------------------------------- around a piece


def _role_spec(value: Any, keys: dict[str, Any], what: str) -> dict[str, Any]:
    """A field that is a role or an object of settings, as the object with its defaults filled in."""
    if value is True:
        value = {}
    if isinstance(value, str):
        value = {"color": value}
    if not isinstance(value, dict):
        raise ValueError(f"{what} is a role, or {{{', '.join(repr(k) for k in keys)}}}")
    return {**keys, **value}


def _peaked(blurred: np.ndarray) -> np.ndarray:
    """A blurred shape scaled so its densest point is whole: a thin line's glow as strong as a thick one's."""
    return blurred / max(1e-6, float(blurred.max()))


def _blurred_copy(
    piece: np.ndarray,
    color: core.Color,
    blurs: Sequence[tuple[float, float]],
    offset: tuple[float, float] = (0.0, 0.0),
) -> tuple[np.ndarray, int]:
    """A piece's shape in one color, shifted and blurred inside an even margin: the layer, and the margin added on each side.

    `blurs` are `(radius, strength)` pairs summed, so a glow is a tight core
    in a wide haze from one call; each blur is scaled to its own peak
    (`_peaked`), so `strength` is what the glow reaches beside the shape.
    """
    reach = max(r for r, _ in blurs)
    margin = int(math.ceil(max(abs(offset[0]), abs(offset[1])) + reach * 2.6)) + 1
    a = core.pad(piece, margin)[..., 3].astype(np.float32) / 255
    if offset != (0.0, 0.0):
        a = cv2.warpAffine(
            a,
            np.array([[1, 0, offset[0]], [0, 1, offset[1]]], np.float32),
            (a.shape[1], a.shape[0]),
        )
    total = sum(
        _peaked(cv2.GaussianBlur(a, (0, 0), radius)) * strength
        if radius > 0
        else a * strength
        for radius, strength in blurs
    )
    return core.rgba(np.clip(total * 255 + 0.5, 0, 255).astype(np.uint8), color), margin


def _blend_on(palette: Any, light: str, dark: str) -> str:
    """The blend a layer takes on the style's field: `light` on a light paper, `dark` on a dark one."""
    return light if core.luminance(palette.get("paper")) >= DARK_PAPER else dark


def around(
    el: Any, piece: np.ndarray, palette: Any
) -> list[tuple[np.ndarray, int, str]]:
    """The layers an element asks to lay under a piece, as `(layer, margin, blend)`: its `shadow` (where the kind does not bake one), `glow`, and `misprint`.

    A glow is screened onto a dark field, where light adds, and laid over a
    light one; a misprint is multiplied on a light paper, as overprinted ink
    is, and laid over a dark one. Raises `ValueError` with a sentence on a
    field it cannot read.
    """
    layers: list[tuple[np.ndarray, int, str]] = []
    shadow = el.get("shadow")
    if shadow and el.kind not in BAKED_SHADOW:
        strength = 0.35 if shadow is True else float(shadow)
        size = max(4.0, min(piece.shape[:2]) * 0.04)
        layer, m = _blurred_copy(
            piece, (0, 0, 0), [(size * 1.4, strength)], (size * 0.6, size)
        )
        layers.append((layer, m, "normal"))
    glow = el.get("glow")
    if glow:
        g = _role_spec(glow, {"color": "accent", "size": 18, "strength": 0.9}, "glow")
        size, strength = float(g["size"]), float(g["strength"])
        layer, m = _blurred_copy(
            piece,
            palette.get(g["color"]),
            [(size, strength * 0.55), (size * 0.3, strength * 0.7)],
        )
        layers.append((layer, m, _blend_on(palette, "normal", "screen")))
    misprint = el.get("misprint")
    if misprint:
        g = _role_spec(misprint, {"color": "accent", "dx": 6, "dy": 4}, "misprint")
        layer, m = _blurred_copy(
            piece,
            palette.get(g["color"]),
            [(0.0, 1.0)],
            (float(g["dx"]), float(g["dy"])),
        )
        layers.append((layer, m, _blend_on(palette, "multiply", "normal")))
    return layers


# ---------------------------------------------------------------- frame textures


def texture_spec(value: Any) -> dict[str, float]:
    """A style's `texture` as `{name: strength}`; raises `ValueError` with a sentence on a name it does not know or a strength outside 0 to 1."""
    if value in (None, False):
        return {}
    if isinstance(value, str):
        value = [value]
    if isinstance(value, list):
        value = {name: 1.0 for name in value}
    if not isinstance(value, dict):
        raise ValueError(
            f"a list of textures, or {{name: strength}}; the textures are {', '.join(FRAME_TEXTURES)}"
        )
    out = {}
    for name, strength in value.items():
        if name not in FRAME_TEXTURES:
            raise ValueError(
                f"no texture {name!r}; the textures are {', '.join(FRAME_TEXTURES)}"
            )
        if (
            isinstance(strength, bool)
            or not isinstance(strength, (int, float))
            or not 0 <= strength <= 1
        ):
            raise ValueError(f"{name}: a strength from 0 to 1")
        out[str(name)] = float(strength)
    return out


class FrameTextures:
    """A style's frame textures for one frame size, applied over a finished frame before the grain.

    `fiber`, `halftone`, and `scanlines` are one multiply map each, made
    once for the size and merged into one, so applying them is one multiply
    of the frame; `bloom` blurs a quarter-size copy of the frame's light
    parts and adds it back, the only work done each frame.
    """

    def __init__(self, spec: dict[str, float], size: Sequence[int], seed: int = 5):
        w, h = int(size[0]), int(size[1])
        self.bloom = spec.get("bloom", 0.0)
        multiply = np.ones((h, w), np.float32)
        if spec.get("fiber"):
            r = core.rng("fiber", seed, w, h)
            fibers = np.zeros((h * 2, w * 2), np.float32)
            for _ in range(int(w * h / 2600)):
                x, y = r.uniform(0, w * 2), r.uniform(0, h * 2)
                a, length, bend = (
                    r.uniform(0, math.pi),
                    r.uniform(8, 40),
                    r.uniform(-0.8, 0.8),
                )
                pts = [
                    (
                        x + math.cos(a + bend * t) * length * t,
                        y + math.sin(a + bend * t) * length * t,
                    )
                    for t in np.linspace(0, 1, 6)
                ]
                cv2.polylines(
                    fibers,
                    [np.round(np.array(pts) * 4).astype(np.int32)],
                    False,
                    float(r.uniform(0.3, 1.0)),
                    1,
                    cv2.LINE_AA,
                    2,
                )
            fibers = cv2.resize(
                cv2.GaussianBlur(fibers, (0, 0), 0.8),
                (w, h),
                interpolation=cv2.INTER_AREA,
            )
            mottle = core.noise_field(w, h, ("mottle", seed), 90.0)
            multiply *= 1 - spec["fiber"] * (0.16 * fibers + 0.05 * mottle)
        if spec.get("halftone"):
            p = max(4.0, min(w, h) / 200)
            yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
            u, v = (xx + yy) / math.sqrt(2) / p, (yy - xx) / math.sqrt(2) / p
            dist = np.sqrt((u - np.round(u)) ** 2 + (v - np.round(v)) ** 2)
            multiply *= 1 - spec["halftone"] * 0.12 * np.clip((dist - 0.3) * 4, 0, 1)
        if spec.get("scanlines"):
            rows = np.arange(h, dtype=np.float32)
            period = max(3.0, h / 480)
            line = 0.5 + 0.5 * np.cos(2 * np.pi * rows / period)
            multiply *= (1 - spec["scanlines"] * 0.22 * line)[:, None]
        self.multiply = multiply[..., None] if not np.all(multiply == 1) else None

    @property
    def none(self) -> bool:
        """Whether there is nothing to apply."""
        return self.multiply is None and not self.bloom

    def apply(self, canvas: np.ndarray) -> None:
        """Lay the textures over a float RGB frame in place."""
        if self.multiply is not None:
            canvas *= self.multiply
        if self.bloom:
            h, w = canvas.shape[:2]
            small = cv2.resize(
                canvas, (max(1, w // 4), max(1, h // 4)), interpolation=cv2.INTER_AREA
            )
            light = np.clip(small - 120.0, 0, None)
            light = cv2.GaussianBlur(light, (0, 0), max(2.0, w / 160))
            canvas += cv2.resize(light, (w, h), interpolation=cv2.INTER_LINEAR) * (
                self.bloom * 2.5
            )
