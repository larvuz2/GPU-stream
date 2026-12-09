# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The element kinds every style shares, the registry a style adds its own to, and what a draw function is handed.

A kind is a draw function, `fn(ctx, el) -> None`, called once for every
frame the element is on screen (from its `at` to its `until`, plus the
frames its `leave` takes). `ctx` (`Ctx`) is the frame: the canvas, the frame
number, the camera's view, the palette, a cache of pieces, and the helpers
that place things the way every style places them. `el` (`Element`) is the
element: its resolved `at` and `until` frames, its seed, and its fields
(`el.get("text")`). A draw function paints on `ctx.canvas` and returns
nothing; it should make each piece once, through `ctx.piece(key, make)`, and
lay it every frame.

`kind(...)` decorates a draw function with what the renderer and the checks
need to know about it (`KindInfo`): its default arrival, its sound, whether it
keeps a constant size on screen or scales with the camera, whether `check`
measures it as text, the fields it requires and the ones that are places,
and, where the defaults do not cover it, the sound events and camera impulses
it makes. Its docstring is its manual: `cutroom motion kinds STYLE` prints it,
so it names every field.

A kind's hooks (`events_of`, `impulses_of`, `busy_of`) run once per
element and their results stay on the element (`hooked`): one that raises
gives nothing and leaves a sentence in `Element.failures`, which the scene
reports at the element (`Scene.hook_problems`).

Placement is one rule for every kind. `place` is a point of the world (or an
element's id, meaning that element's place), carried to the screen by the
camera; `screen` is `[x, y]` as fractions of the frame, fixed on screen; with
neither, an element sits at the center of the safe area. `dx` and `dy` then
move it in screen pixels whatever the zoom, which is how a label sits beside
a pin at any zoom. `angle` adds degrees clockwise and `scale` multiplies.

An element's transform (`Ctx.transform`) folds in its arrival (a slap by
default), its boil, its own angle and scale, and its leaving; `Ctx.lay`
lays a piece at a point given in the element's own coordinates, so a card's
lines turn and settle with its sheet. Ink takes the same transform for its
paths, or screen paths directly (`Ctx.ink`).

The arrivals are the same for every kind (`ARRIVE_FRAMES`): besides the
slap, pop, fade, slide, draw, and type, an element may `grow` from
small without overshoot, slide in `from-left`, `from-right`, or `from-above`
(`SLIDE_FROM`), or `wipe` on left to right, which `Ctx.put` does by cutting
the piece rather than moving it.

A kind asks for a face by use (`Ctx.font`): `title`, `label`, `note`, or
`body` (`core.FONT_USES`), which the style maps to a face, so one kind takes
a project style's own font files without knowing them. A scene's `font` may
name a use, a face, or a file the style registered.

The shared kinds that let a style be data alone are `shape` (outlines from
rectangles, ellipses, polygons, or SVG path data, filled and stroked, drawn
on), `picture` (a project picture fitted to a box, masked, bordered, and
duotoned), and `backdrop` (a full-frame field on a cue, built by
`field_of`, which a project style's `background` uses too).
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, NamedTuple, Sequence

import numpy as np

from . import camera as cam
from . import core, looks
from .core import Box, Color, View


class SoundEvent(NamedTuple):
    """A foley hit: its name (`slap`, `marker`, `type`, `scribble`, `whoosh`, `slide`, `pop`), its frame, how many frames it lasts, and its level."""

    name: str
    frame: int
    dur: int = 0
    gain: float = 1.0


class Impulse(NamedTuple):
    """A camera impulse an element asks for: `punch` (a zoom factor) or `shake` (screen pixels), at a frame, for `dur` frames."""

    what: str
    frame: int
    dur: int
    amount: float


@dataclass(frozen=True)
class KindInfo:
    """What the renderer and the checks know of a kind besides its draw function.

    - `arrive`: the default arrival (`slap`, `pop`, `slide`, `fade`,
      `draw`, `type`, `grow`, `from-left`, `from-right`, `from-above`,
      `wipe`, `none`); an element's own `arrive` overrides it.
    - `sound`: the foley event its arrival makes, or `None`.
    - `fixed`: whether it keeps its size on screen at any zoom (text that
      must read wherever the camera is) or scales with the world.
    - `text`: whether `check` holds it to the frame and the safe area.
    - `required`: fields an element of this kind must have, each a value:
      absent, `null`, and a blank string are all refused at the field.
    - `cues`: the fields besides `at`, `until`, and `end` that hold a cue
      the kind reads as it draws (a number's `start`, a counter's
      `label_at`); the scene resolves each when it is read, wherever it
      sits in the element, and reports a bad one at its field.
    - `places`: the fields that hold a place, or a list of places (`[x,
      y]` is one place); the scene reads each through the world and
      reports an unknown one at its field. A kind whose `to` or `points`
      are data (a counter's value, a chart's points) leaves them out.
    - `layer`: drawn above lower layers whatever the scene's order.
    - `events(el, scene)`: its sound events, where one arrival sound is not
      the whole of it (each cut-out letter pops).
    - `impulses(el, scene)`: camera punches and shakes it makes.
    - `busy(el, scene)`: `(start, end)` frame spans in which it moves, for
      the check that no stretch is still; the arrival and nested cues by
      default.
    - `inks(el)`: the color roles its letters are drawn in straight over
      whatever is behind them, which `check` measures in the drawn frame
      against what surrounds the text (`render.text_contrast`); a kind
      whose box is not tight on its letters (a card, a map label) leaves it
      out, since the measure would read the card.
    - `moves`: whether it moves by itself every frame it is on screen
      (falling rain, a flicker, a spinner), so the check that no stretch is
      still counts all of it as moving.
    - `fills(el)`: `(letters, fill)` role pairs for letters on a fill of its
      own (a plate, a tag), which the scene checks in the palette.
    - `looks`: whether its pieces take the element's `shadow`, `glow`, and
      `misprint` (`looks.around`), as every shared kind's do; a style's own
      kind opts in, since its fields may already mean something else.
    - `leave`: the default leaving (`cut`, `fade`, `pop`, `slide`); an
      element's own `leave` overrides it. The shared kinds fade their text
      and ink out and pop their pieces and shapes away rather than vanish;
      a style's own kinds cut unless they say otherwise.
    """

    arrive: str = "slap"
    sound: str | None = "slap"
    fixed: bool = True
    text: bool = False
    required: tuple[str, ...] = ()
    cues: tuple[str, ...] = ()
    places: tuple[str, ...] = ("place", "to", "points", "path")
    layer: int = 0
    events: Callable[[Element, Any], list[SoundEvent]] | None = None
    impulses: Callable[[Element, Any], list[Impulse]] | None = None
    busy: Callable[[Element, Any], list[tuple[int, int]]] | None = None
    moves: bool = False
    inks: Callable[[Element], list[str]] | None = None
    fills: Callable[[Element], list[tuple[str, str]]] | None = None
    leave: str = "cut"
    looks: bool = False


DEFAULT_INFO = KindInfo()
ARRIVE_FRAMES = {
    "slap": 4,
    "pop": 6,
    "slide": 8,
    "fade": 4,
    "none": 0,
    "draw": 12,
    "type": 12,
    "grow": 8,
    "from-left": 8,
    "from-right": 8,
    "from-above": 8,
    "wipe": 8,
}
# Where each slide-in starts, as fractions of the frame's width and height
SLIDE_FROM = {"from-left": (-0.12, 0.0), "from-right": (0.12, 0.0), "from-above": (0.0, -0.12)}
LEAVE_FRAMES = {"cut": 0, "pop": 4, "fade": 4, "slide": 8}


def kind(**info: Any) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    """Mark a draw function as an element kind, with its `KindInfo` fields."""

    def wrap(fn: Callable[..., Any]) -> Callable[..., Any]:
        # `cutroom motion kinds` prints a silent kind's sound as "none", so a kind may be declared that way too
        if info.get("sound") == "none":
            info["sound"] = None
        fn.kind_info = KindInfo(**info)  # type: ignore[attr-defined]
        return fn

    return wrap


def info_of(fn: Callable[..., Any]) -> KindInfo:
    """A kind's `KindInfo`; the defaults where the function was not decorated."""
    return getattr(fn, "kind_info", DEFAULT_INFO)


def doc_of(fn: Callable[..., Any]) -> str:
    """A kind's manual: its docstring, dedented."""
    import inspect

    return inspect.getdoc(fn) or "(no description)"


class Element:
    """One element of a scene, its cues resolved to frames.

    `at` is the frame it arrives on and `until` the frame it leaves on (an
    element whose `until` is `"end"` stays through the last frame). Fields
    are read with `get`; `cue` resolves a nested cue (a card line's `at`, an
    actor's action) through the scene's timing.
    """

    __slots__ = ("data", "id", "kind", "index", "at", "until", "seed", "info", "draw", "scene", "arrive", "leave", "layer", "hooks", "failures")

    def __init__(self, data: dict, index: int, at: int, until: int, draw: Callable[..., Any], scene: Any):
        self.data = data
        self.id = str(data.get("id", f"element{index}"))
        self.kind = str(data.get("kind", ""))
        self.index = index
        self.at = int(at)
        self.until = int(until)
        self.seed = core.seed_of("element", self.id)
        self.draw = draw
        self.info = info_of(draw)
        self.scene = scene
        self.arrive = str(data.get("arrive", self.info.arrive))
        self.leave = str(data.get("leave", self.info.leave))
        self.layer = int(data.get("layer", self.info.layer))
        self.hooks: dict[str, list] = {}
        self.failures: list[str] = []

    def get(self, key: str, default: Any = None) -> Any:
        """A field, or `default`."""
        return self.data.get(key, default)

    def __getitem__(self, key: str) -> Any:
        return self.data[key]

    def __contains__(self, key: str) -> bool:
        return key in self.data

    def cue(self, value: Any) -> int:
        """The frame of a nested cue."""
        return self.scene.cue(value)

    @property
    def fixed(self) -> bool:
        """Whether it keeps its size on screen at any zoom."""
        return bool(self.data.get("fixed", self.info.fixed))

    @property
    def leave_frames(self) -> int:
        """How many frames its leaving takes after `until`."""
        return LEAVE_FRAMES.get(self.leave, 0)

    def visible(self, f: int) -> bool:
        """Whether it is drawn at frame `f`."""
        return self.at <= f < self.until + self.leave_frames

    def __repr__(self) -> str:
        return f"Element({self.id!r}, {self.kind!r}, {self.at}..{self.until})"


class Transform(NamedTuple):
    """Where an element is on screen this frame: a point, a turn (degrees clockwise), a scale, and an opacity."""

    x: float
    y: float
    angle: float = 0.0
    scale: float = 1.0
    opacity: float = 1.0

    def point(self, lx: float, ly: float) -> tuple[float, float]:
        """A point in the element's own coordinates (pixels at scale 1, from its anchor) as screen pixels."""
        a = math.radians(self.angle)
        c, s = math.cos(a) * self.scale, math.sin(a) * self.scale
        return self.x + c * lx - s * ly, self.y + s * lx + c * ly

    def points(self, pts: np.ndarray | Sequence[Sequence[float]]) -> np.ndarray:
        """Many points in the element's coordinates as screen pixels."""
        p = core.as_path(pts)
        a = math.radians(self.angle)
        c, s = math.cos(a) * self.scale, math.sin(a) * self.scale
        return np.column_stack([self.x + c * p[:, 0] - s * p[:, 1], self.y + s * p[:, 0] + c * p[:, 1]])


class Ctx:
    """One frame being drawn, as a draw function sees it.

    Attributes: `canvas` (float32 `H x W x 3`), `f` (the frame), `ft` (the
    frame motion is drawn from: on twos where the style is), `fps`, `t` (the
    frame in seconds), `size`, `W`, `H`, `view` and `zoom` (the camera now),
    `safe` (the safe area's `Box`), `vertical`, `scene`, `style`, `palette`,
    `world`, `cache` (pieces kept between frames), and `variant` (this
    frame's ink jitter, 0 to 2).

    For a kind that animates by itself: `age(el)` is the motion frames since
    it arrived, `progress(el)` the fraction of its time on screen from 0 to
    1, and `rng(el, ...)` a random generator seeded by the element and any
    keys, the same in every process and on every run, so frame 40 of a
    render is frame 40 of a still. Draw the moving part every frame from
    these (a raindrop's height is its start plus its speed times `t`) and
    make what does not move once, through `piece`.
    """

    def __init__(self, scene: Any, canvas: np.ndarray, f: int, view: View, cache: core.PieceCache, marks: list | None = None):
        self.scene = scene
        self.style = scene.style
        self.palette = scene.style.palette
        self.world = scene.world
        self.canvas = canvas
        self.f = int(f)
        self.ft = core.on_twos(self.f) if self.style.twos else self.f
        self.fps = scene.fps
        self.t = self.f / scene.fps
        self.size = scene.size
        self.W, self.H = scene.size
        self.view = view
        self.zoom = view.zoom
        self.safe = core.safe_box(scene.size)
        self.vertical = core.is_vertical(scene.size)
        self.cache = cache
        self.marks = marks
        self.variant = core.ink_variant(self.f)

    # ---- colors, cues, places

    def color(self, role: str | None, fallback: str = "ink") -> Color:
        """A palette role's color; the fallback role's where `role` is empty or unknown to the palette."""
        return self.palette.get(role, fallback)

    def cue(self, value: Any) -> int:
        """The frame of any cue."""
        return self.scene.cue(value)

    def since(self, value: Any) -> int:
        """Motion frames since a cue (negative before it)."""
        return self.ft - self.scene.cue(value)

    def age(self, el: Element) -> int:
        """Motion frames since an element arrived."""
        return self.ft - el.at

    def progress(self, el: Element) -> float:
        """How far through its time on screen an element is, 0 when it arrives to 1 at its `until`."""
        return core.clamp01((self.ft - el.at) / max(1, el.until - el.at))

    def rng(self, el: Element, *keys: Any) -> np.random.Generator:
        """A random generator seeded by the element and any keys: the same numbers in every process and every run."""
        return core.rng(el.seed, el.id, *keys)

    def place(self, place: Any) -> tuple[float, float]:
        """A place as world pixels: an element's id means that element's place."""
        return self.scene.place(place)

    def to_screen(self, point: Any, origin: Sequence[float] = (0.0, 0.0)) -> Any:
        """World pixels as screen pixels under the camera now: one point, or an array of them (`camera.to_screen`)."""
        return cam.to_screen(self.view, point, self.size, origin)

    def screen(self, el: Element, key: str = "place") -> tuple[float, float]:
        """Where an element sits on screen: its `place` through the camera, or its `screen` fractions, or the safe area's center; then `dx`, `dy`."""
        if el.get(key) is not None:
            x, y = self.to_screen(self.place(el.get(key)))
        elif el.get("screen") is not None:
            fx, fy = el.get("screen")
            x, y = float(fx) * self.W, float(fy) * self.H
        else:
            x, y = self.safe.cx, self.safe.cy
        return x + float(el.get("dx", 0)), y + float(el.get("dy", 0))

    def scale_of(self, el: Element) -> float:
        """An element's size factor: its `scale`, times the zoom where it scales with the world."""
        s = float(el.get("scale", 1.0))
        return s if el.fixed else s * self.zoom

    def type_size(self, el: Element, default: float) -> int:
        """The px an element's type is set at: its `size` (else `default`) times the style's `type_scale`."""
        return int(float(el.get("size", default)) * self.style.type_scale)

    def font(self, el: Element, use: str) -> str:
        """The font role an element is set in: its `font` (a role, or a use the style sets: `title`, `label`, `note`, `body`), else the style's face for `use`."""
        name = str(el.get("font", use))
        return self.style.font_role(name) if name in core.FONT_USES else name

    # ---- pieces

    def piece(self, key: Any, make: Callable[[], Any]) -> Any:
        """A piece (or anything) kept between frames under a key, made once."""
        return self.cache.get(key, make)

    def mark(self, el: Element, box: Box | None, text: bool = True) -> None:
        """Note what an element covered on screen, for `check`."""
        if box is not None and self.marks is not None:
            self.marks.append((el.id, box, text))

    def arrival(self, el: Element, arrive: str | None = None, age: float | None = None) -> tuple[float, float, float, float]:
        """An arrival's `(scale, opacity, dx, dy)` at an age (motion frames since `at` by default), under the element's `arrive_ease` or the style's `ease` where one is set."""
        mode = arrive or el.arrive
        a = self.age(el) if age is None else age
        if a < 0:
            return 0.0, 0.0, 0.0, 0.0
        ease = el.get("arrive_ease") or self.style.ease
        if ease:
            shaped = looks.eased_arrival(mode, a, str(ease), ARRIVE_FRAMES.get(mode, 4), self.size)
            if shaped is not None:
                return shaped
        if mode == "slap":
            return core.slap(a), 1.0, 0.0, 0.0
        if mode == "pop":
            return core.pop(a), 1.0, 0.0, 0.0
        if mode == "fade":
            return 1.0, core.clamp01((a + 1) / 4), 0.0, 0.0
        if mode == "slide":
            t = core.ease_out(a / 8)
            return 1.0, 1.0, 0.0, (1 - t) * self.H * 0.12
        if mode == "grow":
            t = core.ease_out(a / 8)
            return 0.2 + 0.8 * t, core.clamp01((a + 1) / 3), 0.0, 0.0
        if mode in SLIDE_FROM:
            fx, fy = SLIDE_FROM[mode]
            left = 1 - core.ease_out(a / 8)
            return 1.0, core.clamp01((a + 1) / 3), left * fx * self.W, left * fy * self.H
        return 1.0, 1.0, 0.0, 0.0

    def leaving(self, el: Element) -> tuple[float, float, float]:
        """An element's leaving now: `(scale, opacity, dy)`; nothing changes before `until`."""
        if self.f < el.until or el.leave == "cut":
            return 1.0, 1.0, 0.0
        t = core.clamp01((self.ft - el.until + 1) / max(1, el.leave_frames))
        if el.leave == "pop":
            return (1.04 if t < 0.3 else 1.0 - core.ease_in(t)), 1.0, 0.0
        if el.leave == "fade":
            return 1.0, 1.0 - t, 0.0
        if el.leave == "slide":
            return 1.0, 1.0, -core.ease_in(t) * self.H * 0.6
        return 1.0, 1.0, 0.0

    def transform(
        self,
        el: Element,
        x: float,
        y: float,
        *,
        arrive: str | None = None,
        age: float | None = None,
        angle: float = 0.0,
        scale: float = 1.0,
        boil: bool = True,
    ) -> Transform:
        """An element's transform this frame at a screen point: arrival, boil, its `idle` move, its own `angle` and `scale`, and its leaving."""
        s_in, o_in, dx, dy = self.arrival(el, arrive, age)
        s_out, o_out, dy_out = self.leaving(el)
        bx = by = ba = 0.0
        if boil:
            amp, turn = self.style.boil
            bx, by, ba = core.boil(el.seed, self.ft, amp, turn)
        idle = el.get("idle")
        if idle:
            ix, iy, ia, iscale = looks.idle_motion(idle, el.seed, self.ft / self.fps)
            grow = self.zoom if not el.fixed else 1.0
            bx, by, ba, scale = bx + ix * grow, by + iy * grow, ba + ia, scale * iscale
        return Transform(
            x + dx + bx,
            y + dy + by + dy_out,
            angle + float(el.get("angle", 0.0)) + ba,
            scale * self.scale_of(el) * s_in * s_out,
            o_in * o_out * float(el.get("opacity", 1.0)),
        )

    def lay(
        self,
        piece: np.ndarray | None,
        tf: Transform,
        at: tuple[float, float] = (0.0, 0.0),
        *,
        anchor: tuple[float, float] = (0.5, 0.5),
        angle: float = 0.0,
        scale: float = 1.0,
        opacity: float = 1.0,
        mode: str = "normal",
        el: Element | None = None,
        text: bool = False,
    ) -> Box | None:
        """Lay a piece with its anchor at `at` in the transform's coordinates; marks it for `check` when `text`.

        For a kind that takes the looks (`KindInfo.looks`), the element's
        `shadow`, `glow`, and `misprint` (`looks.around`) are laid under the
        piece first, each made once for the piece it follows.
        """
        if piece is None or tf.scale <= 0 or tf.opacity <= 0:
            return None
        x, y = tf.point(*at)
        if el is not None and el.info.looks and (el.get("glow") or el.get("misprint") or (el.get("shadow") and el.kind not in looks.BAKED_SHADOW)):
            key = ("around", el.id, piece.shape, int(piece[..., 3].sum(dtype=np.int64)))
            h, w = piece.shape[:2]
            for layer, m, blend in self.piece(key, lambda: looks.around(el, piece, self.palette)):
                shifted = ((anchor[0] * w + m) / (w + 2 * m), (anchor[1] * h + m) / (h + 2 * m))
                core.composite(self.canvas, layer, x, y, angle=tf.angle + angle, scale=tf.scale * scale, opacity=tf.opacity * opacity, anchor=shifted, mode=blend)
        box = core.composite(
            self.canvas,
            piece,
            x,
            y,
            angle=tf.angle + angle,
            scale=tf.scale * scale,
            opacity=tf.opacity * opacity,
            anchor=anchor,
            mode=mode,
        )
        if el is not None:
            self.mark(el, box, text)
        return box

    def put(
        self,
        el: Element,
        piece: np.ndarray | None,
        x: float,
        y: float,
        *,
        arrive: str | None = None,
        age: float | None = None,
        angle: float = 0.0,
        scale: float = 1.0,
        anchor: tuple[float, float] = (0.5, 0.5),
        opacity: float = 1.0,
        mode: str = "normal",
        boil: bool = True,
        text: bool | None = None,
    ) -> Box | None:
        """Lay one piece for an element at a screen point with its whole transform: the common case.

        A `wipe` arrival shows the piece from its left edge to a growing
        fraction of its width (`wiped`); every other arrival is the
        transform's.
        """
        if (arrive or el.arrive) == "wipe" and piece is not None:
            piece = wiped(piece, self.reveal(el, ARRIVE_FRAMES["wipe"], age))
        tf = self.transform(el, x, y, arrive=arrive, age=age, angle=angle, scale=scale, boil=boil)
        is_text = el.info.text if text is None else text
        return self.lay(piece, tf, anchor=anchor, opacity=opacity, mode=mode, el=el, text=is_text)

    def reveal(self, el: Element, dur: float, age: float | None = None) -> float:
        """How much of a drawn or typed element shows: 0 to 1 over `dur` motion frames from its arrival."""
        a = self.age(el) if age is None else age
        if a < 0:
            return 0.0
        return core.clamp01((a + 1) / max(1.0, dur))

    def ink(
        self,
        el: Element,
        paths: Any,
        color: Color,
        weight: float = 7.0,
        *,
        reveal: float = 1.0,
        dashed: tuple[float, float] | None = None,
        mode: str = "normal",
        opacity: float = 1.0,
        wobble: float = 1.0,
        key: Any = 0,
    ) -> Box | None:
        """Draw paths given in screen pixels as an element's ink, with this frame's jitter variant."""
        box = core.ink(
            self.canvas,
            paths,
            color,
            weight,
            reveal=reveal,
            seed=(el.seed, key),
            variant=self.variant,
            wobble=wobble,
            dashed=dashed,
            opacity=opacity * float(el.get("opacity", 1.0)),
            mode=mode,
        )
        self.mark(el, box, False)
        return box

    def prop(self, el: Element, name: str | None = None) -> np.ndarray | None:
        """An element's picture: a built-in prop of the style (`prop`) or a PNG beside the scene (`file`), sized to `size` px on its longer side."""
        name = name or el.get("prop")
        size = el.get("size")

        def make() -> np.ndarray | None:
            if name:
                props = self.style.props
                if name not in props:
                    raise KeyError(f"the {self.style.name} style has no prop {name!r}; it has {', '.join(sorted(props)) or 'none'}")
                img = props[name](self.palette, el.seed, el.data)
            elif el.get("file"):
                img = load_piece(self.scene.path(el.get("file")))
            else:
                return None
            if size:
                h, w = img.shape[:2]
                k = float(size) / max(h, w)
                if abs(k - 1) > 0.01:
                    import cv2

                    img = cv2.resize(img, (max(1, int(w * k)), max(1, int(h * k))), interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC)
            return img

        return self.piece(("prop", el.id, name, size), make)


def wiped(piece: np.ndarray, shown: float) -> np.ndarray | None:
    """A piece shown from its left edge to the fraction `shown` of its width (eased); nothing before it starts, the piece itself once whole."""
    if shown <= 0:
        return None
    if shown >= 1:
        return piece
    out = piece.copy()
    out[:, max(1, int(piece.shape[1] * core.ease_out(shown))) :, 3] = 0
    return out


def load_piece(path: str | Path) -> np.ndarray:
    """A PNG (or any picture) as a straight-alpha RGBA piece."""
    from PIL import Image

    with Image.open(path) as img:
        return np.asarray(img.convert("RGBA")).copy()


# ---------------------------------------------------------------- default sound, impulses, and busy spans


def arrive_frames(el: Element) -> int:
    """How long an element's arrival moves for."""
    if el.arrive == "type":
        text = str(el.get("text", ""))
        return max(4, int(len(text) * float(el.get("per_letter", 1.0))))
    if el.arrive == "draw":
        return int(el.get("dur", ARRIVE_FRAMES["draw"]))
    return ARRIVE_FRAMES.get(el.arrive, 4)


CUE_KEYS = ("at", "until", "end")


def nested_cues(value: Any, keys: Sequence[str] = CUE_KEYS) -> list[Any]:
    """Every cue nested inside an element's fields under one of `keys` (a card line's `at`, an actor action's `at`, a kind's own cue fields)."""
    found: list[Any] = []
    if isinstance(value, dict):
        for k, v in value.items():
            if k in keys and is_cue(v):
                found.append(v)
            else:
                found.extend(nested_cues(v, keys))
    elif isinstance(value, list):
        for v in value:
            found.extend(nested_cues(v, keys))
    return found


def is_cue(value: Any) -> bool:
    """Whether a value is shaped like a cue."""
    if isinstance(value, str):
        return value in ("start", "end")
    if isinstance(value, dict):
        return bool({"word", "frame", "time"} & set(value))
    return False


def hooked(el: Element, what: str, run: Callable[[], Sequence[Any]]) -> list[Any]:
    """What one of an element's hooks gives, run once and kept on the element; nothing, with a sentence in `el.failures`, where it raises."""
    if what not in el.hooks:
        try:
            el.hooks[what] = list(run())
        except Exception as e:
            el.hooks[what] = []
            el.failures.append(f"its {what} failed: {type(e).__name__}: {e}")
    return el.hooks[what]


def events_of(el: Element, scene: Any) -> list[SoundEvent]:
    """An element's sound events: its kind's own, or its arrival's sound; `"sound"` in the element overrides the name, `null` or `"none"` silences it."""
    return hooked(el, "sound events", lambda: _events(el, scene))


def _events(el: Element, scene: Any) -> list[SoundEvent]:
    if "sound" in el.data and el.data["sound"] in (None, "none"):
        return []
    if el.info.events is not None:
        events = el.info.events(el, scene)
        if isinstance(el.data.get("sound"), str):
            events = [e._replace(name=el.data["sound"]) for e in events]
        return events
    name = el.data.get("sound", el.info.sound)
    if not name:
        return []
    dur = arrive_frames(el) if name in ("type", "marker", "scribble", "whoosh", "slide") else 0
    return [SoundEvent(str(name), el.at, dur)]


def impulses_of(el: Element, scene: Any) -> list[Impulse]:
    """The camera punches and shakes an element makes: its kind's own, else `"punch"` (a zoom factor) or `"shake"` (px) on the element.

    A kind with an `impulses` function owns its `punch` and `shake` fields
    (it may time them on its own words), so they are not added twice.
    """
    return hooked(el, "camera impulses", lambda: _impulses(el, scene))


def _impulses(el: Element, scene: Any) -> list[Impulse]:
    if el.info.impulses is not None:
        return list(el.info.impulses(el, scene))
    out = []
    if el.get("punch"):
        out.append(Impulse("punch", el.at, int(el.get("punch_dur", 18)), float(el.get("punch")) if el.get("punch") is not True else 1.08))
    if el.get("shake"):
        out.append(Impulse("shake", el.at, int(el.get("shake_dur", 10)), float(el.get("shake")) if el.get("shake") is not True else 10.0))
    return out


def busy_of(el: Element, scene: Any) -> list[tuple[int, int]]:
    """The frames in which an element moves: its arrival, its leaving, and a little after each nested cue."""
    return hooked(el, "busy spans", lambda: _busy(el, scene))


def _busy(el: Element, scene: Any) -> list[tuple[int, int]]:
    if el.info.busy is not None:
        return el.info.busy(el, scene)
    spans = [(el.at, el.at + max(2, arrive_frames(el)))]
    if el.info.moves or el.get("idle"):
        spans.append((el.at, el.until))
    if el.until < scene.frames:
        spans.append((el.until, el.until + max(2, el.leave_frames)))
    for c in nested_cues({k: v for k, v in el.data.items() if k not in ("at", "until")}, (*CUE_KEYS, *el.info.cues)):
        try:
            f = scene.cue(c)
        except Exception:
            continue
        spans.append((f, f + 8))
    return spans


# ---------------------------------------------------------------- the shared kinds


def _card_layout(ctx: Ctx, el: Element) -> dict:
    """A card's size and the place of everything on it, from its line count and the frame."""
    title_role = ctx.font(el, "title")
    lines = [ln if isinstance(ln, dict) else {"text": str(ln)} for ln in el.get("lines", [])]
    texts = [str(ln.get("text", "")) for ln in lines] or [""]
    width = float(el.get("width", min(ctx.safe.w * 0.9, 860) if ctx.vertical else min(ctx.W * 0.42, 820)))
    margin = width * 0.07
    inner = width - 2 * margin
    largest = 118 if ctx.vertical else 92
    size, _ = core.fit_text("\n".join(texts), title_role, inner, ctx.safe.h * 0.36, largest=largest, smallest=24, leading=1.08)
    wrapped = [core.wrap(t, title_role, size, inner) for t in texts]
    ascent, descent = core.line_metrics(title_role, size)
    step = size * 1.08
    rows = sum(len(w) for w in wrapped)
    text_h = (rows - 1) * step + ascent + descent
    note = el.get("note")
    note_role = ctx.style.font_role("note")
    note_size = int(size * 0.55)
    note_h = note_size * 1.3 if note else 0
    height = margin * 1.5 + text_h + (note_h + margin * 0.4 if note else 0) + margin
    return {
        "role": title_role,
        "size": size,
        "lines": lines,
        "wrapped": wrapped,
        "width": width,
        "height": height,
        "margin": margin,
        "step": step,
        "ascent": ascent,
        "note_role": note_role,
        "note_size": note_size,
    }


def _card_events(el: Element, scene: Any) -> list[SoundEvent]:
    out = [SoundEvent("slap", el.at)]
    for line in el.get("lines", []):
        if isinstance(line, dict) and "at" in line:
            out.append(SoundEvent("type", scene.cue(line["at"]), max(4, int(len(str(line.get("text", ""))) * 0.8))))
    note = el.get("note")
    if isinstance(note, dict):
        start = scene.cue(note["at"]) if "at" in note else el.at + 6
        out.append(SoundEvent("marker", start, max(4, int(len(str(note.get("text", ""))) * 1.2))))
    return out


def turned_half(w: float, h: float, degrees: float) -> tuple[float, float]:
    """Half the width and half the height of the box a `w` by `h` rectangle covers, turned `degrees` either way."""
    a = math.radians(abs(degrees))
    return (w * math.cos(a) + h * math.sin(a)) / 2, (w * math.sin(a) + h * math.cos(a)) / 2


def _kept_inside(ctx: Ctx, tf: Transform, piece: np.ndarray, rest: float) -> Transform:
    """A transform whose overshoot past the `rest` scale stops where the piece it lays would cross the safe area.

    An arrival's or a leaving's pop grows the piece about its center; near
    the margin that carries its edge across it for a few frames. The scale
    is held to the largest that keeps the turned piece inside `ctx.safe`,
    and never below `rest`, so a piece placed outside the safe area on
    purpose is left to the check.
    """
    if tf.scale <= rest:
        return tf
    hx, hy = turned_half(piece.shape[1], piece.shape[0], tf.angle)
    safe = ctx.safe
    room = min((tf.x - safe.x0) / hx, (safe.x1 - tf.x) / hx, (tf.y - safe.y0) / hy, (safe.y1 - tf.y) / hy)
    return tf._replace(scale=max(rest, min(tf.scale, room)))


@kind(arrive="slap", sound="slap", text=True, required=("lines",), layer=5, events=_card_events, leave="fade", looks=True)
def card(ctx: Ctx, el: Element) -> None:
    """A title card: a sheet of paper with a few large lines, a small tag above them, and a handwritten note below.

    Fields:
    - `lines`: a list; each is a string, or `{"text", "at"}` to appear on its own cue (typed on).
    - `tag`: a small label on the card's corner, such as "PART 2".
    - `note`: `{"text", "at"}`, a marker note under the lines, in the accent.
    - `width`: px (the frame decides by default); `font`: a font role, or a
      use the style sets a face for (`title`, `label`, `note`, `body`).
    - `paper`, `color`: roles for the sheet and the lines (`sheet`, `on-sheet`).
    - `screen`: `[x, y]` fractions to move it; by default it sits in the top
      left of a horizontal frame and the upper safe area of a vertical one,
      far enough in that its arrival's overshoot stays inside the safe
      area, which caps the overshoot wherever it is placed.
    Example: `{"id": "t1", "kind": "card", "at": "start", "until": {"word": "first"},
    "tag": "PART 1", "lines": ["The harbor", {"text": "that moved", "at": {"word": "moved"}}]}`
    """
    lay = ctx.piece(("card-layout", el.id, ctx.size), lambda: _card_layout(ctx, el))
    w, h = lay["width"], lay["height"]
    paper = ctx.color(el.get("paper", "sheet"), "paper")
    ink = ctx.color(el.get("color", "on-sheet"))
    sheet_piece = ctx.piece(("card-sheet", el.id, ctx.size), lambda: core.sheet(int(w), int(h), paper, seed=el.seed))
    tilt = core.signed(el.seed, "tilt") * 1.4
    if el.get("screen") is not None:
        x, y = ctx.screen(el)
    else:
        amp, turn = ctx.style.boil
        peak = ctx.piece(("card-peak", el.id), lambda: max(1.0, *(ctx.arrival(el, age=a)[0] for a in range(ARRIVE_FRAMES.get(el.arrive, 4) + 8))))
        rest = ctx.scale_of(el)
        hx, hy = turned_half(sheet_piece.shape[1] * rest, sheet_piece.shape[0] * rest, abs(tilt) + turn)
        y = ctx.safe.y0 + hy * peak + amp + float(el.get("dy", 0))
        x = (ctx.W / 2 if ctx.vertical else ctx.safe.x0 + hx * peak + amp) + float(el.get("dx", 0))
    tf = _kept_inside(ctx, ctx.transform(el, x, y, angle=tilt), sheet_piece, ctx.scale_of(el))
    ctx.lay(sheet_piece, tf, el=el, text=True)
    top = -h / 2 + lay["margin"] * 1.5
    left = -w / 2 + lay["margin"]
    row = 0
    for i, (line, rows) in enumerate(zip(lay["lines"], lay["wrapped"])):
        start = el.cue(line["at"]) if "at" in line else el.at
        age = ctx.ft - start
        if age < 0:
            row += len(rows)
            continue
        shown = core.typed(" \n".join(rows), age, 0.8) if "at" in line else "\n".join(rows)
        color = ctx.color("accent") if line.get("accent") else ink
        for j, part in enumerate(shown.split("\n")):
            part = part.rstrip()
            if not part:
                continue
            piece = ctx.piece(("card-line", el.id, i, j, part), lambda part=part, color=color: core.text_piece(part, lay["role"], lay["size"], color))
            ctx.lay(piece, tf, (left - 2, top + (row + j) * lay["step"] - 2), anchor=(0, 0))
        row += len(rows)
    if el.get("tag"):
        tag_text = str(el.get("tag"))
        tag_piece = ctx.piece(
            ("card-tag", el.id),
            lambda: _tag_piece(tag_text, ctx.style.font_role("label"), int(lay["size"] * 0.34) + 8, ctx.color("accent"), ctx.color("sheet", "paper"), el.seed),
        )
        ctx.lay(tag_piece, tf, (left + tag_piece.shape[1] / 2 - 10, -h / 2 + 2), angle=-3.0)
    note = el.get("note")
    if note:
        note = note if isinstance(note, dict) else {"text": str(note)}
        start = el.cue(note["at"]) if "at" in note else el.at + 6
        age = ctx.ft - start
        if age >= 0:
            text = core.typed(str(note.get("text", "")), age, 1.2)
            piece = ctx.piece(("card-note", el.id, text), lambda: core.text_piece(text, lay["note_role"], lay["note_size"], ctx.color("accent")))
            ctx.lay(piece, tf, (left + 4, h / 2 - lay["margin"] * 0.6), anchor=(0, 1), angle=-2.5)


def _tag_piece(text: str, role: str, size: int, ink: Color, paper: Color, seed: int) -> np.ndarray:
    """A small paper tag: typed text on a cut rectangle with a punched hole."""
    tp = core.text_piece(text, role, size, ink)
    w, h = tp.shape[1] + int(size * 1.4), tp.shape[0] + int(size * 0.5)
    base = core.sheet(w, h, paper, seed=seed, shadow=0.0)
    hole = int(size * 0.18)
    m = 6
    cx, cy = m + int(size * 0.45), base.shape[0] // 2
    import cv2

    cv2.circle(base, (cx, cy), hole, (0, 0, 0, 0), -1, cv2.LINE_AA)
    out = core.over(base, tp, m + int(size * 0.95), (base.shape[0] - tp.shape[0]) // 2)
    return core.with_shadow(out, offset=(2, 4), blur=4, strength=0.28)


@kind(arrive="slap", sound="slap", text=True, required=("text",), leave="fade", looks=True)
def tag(ctx: Ctx, el: Element) -> None:
    """A small paper tag of typed text, slapped on, its text typed after it lands.

    Fields: `text`; `size` (px, 34); `paper` (role, `sheet`); `color` (role of
    the text, `on-sheet`); `place`/`screen`, `dx`, `dy`, `angle`.
    Example: `{"id": "y1", "kind": "tag", "at": {"word": "1492"}, "until": "end", "place": "pin1", "dy": 60, "text": "LISBON 1492"}`
    """
    text = str(el.get("text", ""))
    size = ctx.type_size(el, 34)
    role = ctx.font(el, "label")
    paper = ctx.color(el.get("paper", "sheet"), "paper")
    ink = ctx.color(el.get("color", "on-sheet"))
    shown = core.typed(text, ctx.age(el) - 3, 0.7)
    full = ctx.piece(("tag", el.id), lambda: _tag_piece(text, role, size, ink, paper, el.seed))
    blank = ctx.piece(("tag-blank", el.id), lambda: _tag_piece(" " * len(text), role, size, ink, paper, el.seed))
    if shown == text:
        piece = full
    else:
        partial = shown + " " * (len(text) - len(shown))
        piece = ctx.piece(("tag-part", el.id, len(shown)), lambda: _tag_piece(partial, role, size, ink, paper, el.seed) if shown else blank)
    x, y = ctx.screen(el)
    ctx.put(el, piece, x, y, angle=core.signed(el.seed, "tilt") * 3)


@kind(arrive="type", sound="marker", text=True, required=("text",), leave="fade", looks=True)
def note(ctx: Ctx, el: Element) -> None:
    """A handwritten marker note, written on letter by letter.

    Fields: `text` (`\\n` breaks a line); `size` (px, 64); `color` (role,
    `accent`); `width` (px to wrap at); `font` (a role or a use, the style's note face);
    `per_letter` (frames, 1.2); `place`/`screen`, `dx`, `dy`, `angle`.
    Example: `{"id": "n1", "kind": "note", "at": {"word": "never"}, "until": {"word": "then"}, "place": [820, 400], "text": "never again!"}`
    """
    text = str(el.get("text", ""))
    size = ctx.type_size(el, 64)
    role = ctx.font(el, "note")
    color = ctx.color(el.get("color", "accent"))
    if el.get("width"):
        text = "\n".join(core.wrap(text, role, size, float(el.get("width"))))
    shown = core.typed(text, ctx.age(el), float(el.get("per_letter", 1.2))) if el.arrive == "type" else text
    full = ctx.piece(("note-full", el.id), lambda: core.text_piece(text, role, size, color, leading=1.0))
    piece = full if shown == text else ctx.piece(("note", el.id, len(shown)), lambda: _typed_piece(shown, text, role, size, color, "left", 1.0))
    x, y = ctx.screen(el)
    ctx.put(el, piece, x, y, arrive="none", angle=float(el.get("tilt", -2.0)))


def _text_inks(el: Element) -> list[str]:
    """A text element's letters lie straight on the frame unless it has a plate."""
    return [] if el.get("plate") else [str(el.get("color", "ink"))]


def _text_fills(el: Element) -> list[tuple[str, str]]:
    """A text element's letters on its plate, where it has one."""
    return [(str(el.get("color", "ink")), str(el["plate"]))] if el.get("plate") else []


@kind(arrive="type", sound="type", text=True, required=("text",), inks=_text_inks, fills=_text_fills, leave="fade", looks=True)
def text(ctx: Ctx, el: Element) -> None:
    """Typed text, letter by letter, in any font role, on a plate where one is asked for.

    Fields: `text` (`\\n` breaks a line); `font` (a role, or a use the style
    sets a face for: `title`, `label`, `note`, `body`; the style's body face); `size` (px, 48); `color` (role, `ink`); `width` (px to wrap at);
    `align` (`left`, `center`, `right`); `anchor` (`[ax, ay]`, 0.5 each);
    `tracking` (px between letters, 0); `leading` (line spacing, 1.15);
    `upper` (true sets it in capitals); `plate` (a role: a solid plate
    behind the text), `pad` (px round the text on the plate, 0.4 of
    `size`), `radius` (px of the plate's corners, 0); `per_letter` (frames,
    1); `place`/`screen`, `dx`, `dy`, `angle`.
    Example: `{"id": "q", "kind": "text", "at": {"word": "said"}, "until": "end", "screen": [0.5, 0.6], "text": "Nothing is lost.", "size": 56}`
    """
    body = str(el.get("text", ""))
    if el.get("upper"):
        body = body.upper()
    size = ctx.type_size(el, 48)
    role = ctx.font(el, "body")
    color = ctx.color(el.get("color", "ink"))
    align = str(el.get("align", "left"))
    tracking = float(el.get("tracking", 0.0))
    leading = float(el.get("leading", 1.15))
    if el.get("width"):
        body = "\n".join(core.wrap(body, role, size, float(el.get("width"))))
    shown = core.typed(body, ctx.age(el), float(el.get("per_letter", 1.0))) if el.arrive == "type" else body
    anchor = tuple(el.get("anchor", (0.5, 0.5)))
    plate = el.get("plate")

    def on_plate(piece: np.ndarray) -> np.ndarray:
        if not plate:
            return piece
        pad = int(el.get("pad", size * 0.4))
        return core.over(plate_piece(piece.shape[1] + 2 * pad, piece.shape[0] + 2 * pad, ctx.color(plate), float(el.get("radius", 0))), piece, pad, pad)

    full = ctx.piece(("text-full", el.id), lambda: on_plate(core.text_piece(body, role, size, color, align=align, leading=leading, tracking=tracking)))
    if shown == body:
        piece = full
    else:
        piece = ctx.piece(("text", el.id, len(shown)), lambda: on_plate(_typed_piece(shown, body, role, size, color, align, leading, tracking)))
    x, y = ctx.screen(el)
    ctx.put(el, piece, x, y, arrive="none" if el.arrive == "type" else None, anchor=anchor)


def _typed_piece(shown: str, body: str, role: str, size: int, color: Color, align: str, leading: float = 1.15, tracking: float = 0.0) -> np.ndarray:
    """The typed part of a text, drawn on a piece the size of the whole text so it stays put as it grows."""
    full = core.text_piece(body, role, size, color, align=align, leading=leading, tracking=tracking)
    part_lines = shown.split("\n")
    body_lines = body.split("\n")
    padded = [part_lines[i] if i < len(part_lines) else "" for i in range(len(body_lines))]
    if align != "left":
        # Centered or right-aligned text is laid out on its full lines and the rest hidden
        mask = np.zeros(full.shape[:2], np.float32)
        f = core.font(role, size)
        ascent, descent = f.getmetrics()
        step = size * leading
        widths = [core.text_width(line, role, size, tracking) for line in body_lines]
        for i, line in enumerate(padded):
            x0 = 2 + {"center": (max(widths) - widths[i]) / 2, "right": max(widths) - widths[i]}.get(align, 0)
            x1 = x0 + core.text_width(line, role, size, tracking)
            y0 = int(2 + i * step)
            mask[y0 : int(y0 + ascent + descent + 1), int(x0) : int(math.ceil(x1))] = 1
        out = full.copy()
        out[..., 3] = (out[..., 3] * mask).astype(np.uint8)
        return out
    part = core.text_piece(padded, role, size, color, align=align, leading=leading, tracking=tracking)
    out = np.zeros_like(full)
    h, w = min(part.shape[0], full.shape[0]), min(part.shape[1], full.shape[1])
    out[:h, :w] = part[:h, :w]
    return out


def _letters_events(el: Element, scene: Any) -> list[SoundEvent]:
    every = float(el.get("every", 3))
    count = len([c for c in str(el.get("text", "")) if not c.isspace()])
    return [SoundEvent("pop", el.at + int(i * every), 0, 0.8) for i in range(count)]


@kind(arrive="slap", sound="pop", text=True, required=("text",), events=_letters_events, leave="fade", looks=True)
def letters(ctx: Ctx, el: Element) -> None:
    """Cut-out letters, each on its own scrap of paper in its own face, slapped down one every few frames: big numbers and names.

    Fields: `text`; `size` (px of a letter, 120); `every` (frames between
    letters, 3); `color` (role of the letters, `on-sheet`); `paper` (role of the
    scraps, `sheet`); `accent` (indexes of letters printed in the accent);
    `place`/`screen`, `dx`, `dy`, `angle`. A row wider than the safe area is
    scaled to fit it.
    Example: `{"id": "big13", "kind": "letters", "at": {"word": "thirteen", "off": -2}, "until": {"word": "long"}, "screen": [0.5, 0.42], "text": "13", "size": 220}`
    """
    body = str(el.get("text", ""))
    size = ctx.type_size(el, 120)
    every = float(el.get("every", 3))
    ink = ctx.color(el.get("color", "on-sheet"))
    paper = ctx.color(el.get("paper", "sheet"), "paper")
    accent_idx = set(el.get("accent", []))

    def make() -> list[tuple[np.ndarray, float, float, float]]:
        out = []
        x = 0.0
        for i, ch in enumerate(body):
            if ch.isspace():
                x += size * 0.45
                continue
            color = ctx.color("accent") if i in accent_idx else ink
            p = core.letter_piece(ch, size, color, paper, seed=(el.seed, i))
            out.append((p, x + p.shape[1] / 2, core.signed(el.seed, i, "y") * size * 0.07, core.signed(el.seed, i, "a") * 7))
            x += p.shape[1] * 0.86
        total = x + (out[-1][0].shape[1] * 0.14 if out else 0)
        return [(p, cx - total / 2, cy, a) for p, cx, cy, a in out]

    row = ctx.piece(("letters", el.id), make)
    if not row:
        return
    width = max(abs(cx) + p.shape[1] / 2 for p, cx, _, _ in row) * 2
    fit = min(1.0, ctx.safe.w / max(1.0, width * ctx.scale_of(el)))
    x, y = ctx.screen(el)
    base = ctx.transform(el, x, y, arrive="none", scale=fit)
    for n, (p, cx, cy, a) in enumerate(row):
        age = ctx.age(el) - int(n * every)
        if age < 0:
            break
        ctx.lay(p, base, (cx, cy), angle=a, scale=core.slap(age), el=el, text=True)


@kind(arrive="slap", sound="slap", fixed=False, leave="pop", looks=True)
def piece(ctx: Ctx, el: Element) -> None:
    """A picture: a built-in prop of the style, or a PNG made by `cutroom motion piece`.

    Fields: `prop` (a prop name; `cutroom motion kinds STYLE` lists them) or
    `file` (a PNG beside the scene); `size` (px of its longer side at zoom
    1); `place`/`screen`, `dx`, `dy`, `angle`, `scale`, `fixed` (true keeps
    its size on screen at any zoom).
    Example: `{"id": "ship", "kind": "piece", "at": {"word": "ship"}, "until": "end", "place": [1200, 900], "file": "ship.png", "size": 360}`
    """
    img = ctx.prop(el)
    x, y = ctx.screen(el)
    ctx.put(el, img, x, y, text=False)


def mover_path(ctx: Ctx, el: Element) -> np.ndarray:
    """A mover's path in world pixels: through `path`, or from `place` to `to`, smoothed."""
    if el.get("path"):
        pts = [ctx.place(p) for p in el.get("path")]
    else:
        pts = [ctx.place(el.get("place")), ctx.place(el.get("to"))]
    return core.catmull_rom(pts, 16) if len(pts) > 2 else core.as_path(pts)


def _mover_events(el: Element, scene: Any) -> list[SoundEvent]:
    end = scene.cue(el.get("end")) if el.get("end") is not None else el.at + 45
    return [SoundEvent("slap", el.at), SoundEvent("whoosh", el.at, max(4, end - el.at), 0.8)]


@kind(arrive="slap", sound="whoosh", fixed=False, events=_mover_events, leave="pop", looks=True)
def mover(ctx: Ctx, el: Element) -> None:
    """A piece that rides a path: it lands at the start on `at` and travels to arrive on `end`.

    Fields: `prop` or `file`, `size` (as `piece`); `path` (a list of places)
    or `place` and `to`; `end` (the cue it arrives on, 45 frames after `at`
    by default); `ease` (`smooth`, `linear`, `out`, `in`); `turn` (true: it
    faces along the path); `trail` (true: a dashed ink line behind it, in
    `color`, `accent` by default).
    Example: `{"id": "boat", "kind": "mover", "at": {"word": "sailed"}, "end": {"word": "arrived"}, "until": "end", "prop": "boat", "path": ["Lisbon", "Madeira", "Bahia"], "trail": true}`
    """
    path = ctx.piece(("mover-path", el.id), lambda: mover_path(ctx, el))
    end = el.cue(el.get("end")) if el.get("end") is not None else el.at + 45
    ease = core.EASES.get(str(el.get("ease", "smooth")), core.smoothstep)
    t = ease(core.progress(ctx.ft, el.at, max(1, end - el.at)))
    screen_path = ctx.to_screen(path)
    x, y, heading = core.point_at(screen_path, t)
    if el.get("trail"):
        trail = core.cut_path(screen_path, t)
        ctx.ink(el, trail, ctx.color(el.get("color", "accent")), float(el.get("weight", 5)), dashed=(14, 11))
    img = ctx.prop(el)
    angle = heading if el.get("turn") else 0.0
    ctx.put(el, img, x + float(el.get("dx", 0)), y + float(el.get("dy", 0)), angle=angle, text=False)


def _ink_events(el: Element, scene: Any) -> list[SoundEvent]:
    shape = str(el.get("shape", "path"))
    name = "scribble" if shape in ("scribble", "highlight", "splash") else "marker"
    return [SoundEvent(name, el.at, int(el.get("dur", 12)))]


def ink_shape(ctx: Ctx, el: Element) -> tuple[list[np.ndarray], float]:
    """An ink element's paths in screen pixels and its weight, from its `shape` and fields."""
    shape = str(el.get("shape", "path"))
    scale = ctx.scale_of(el)
    dx, dy = float(el.get("dx", 0)), float(el.get("dy", 0))
    if el.get("points"):
        pts = np.array([ctx.to_screen(ctx.place(p)) for p in el.get("points")]) + (dx, dy)
        if len(pts) > 2 and el.get("smooth", True):
            pts = core.catmull_rom(pts, 10)
    else:
        pts = None
    cx, cy = ctx.screen(el)
    seed = el.seed
    w = float(el.get("w", el.get("r", 120) * 2)) * scale
    h = float(el.get("h", el.get("r", w / scale / 2) * 2 if el.get("r") else w / scale * 0.5)) * scale
    weight = float(el.get("weight", 7))
    if shape == "circle":
        return [core.circle_path(cx, cy, w / 2, h / 2, seed=seed)], weight
    if shape == "underline":
        if pts is not None:
            return [core.underline_path(pts[0][0], pts[-1][0], pts[0][1], seed=seed)], weight
        return [core.underline_path(cx - w / 2, cx + w / 2, cy, seed=seed)], weight
    if shape == "cross":
        return core.cross_paths(cx, cy, w, seed=seed), weight
    if shape == "splash":
        return core.splash_paths(cx, cy, w / 2, seed=seed), weight
    if shape == "scribble":
        return [core.scribble_path(Box(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2), seed=seed)], weight
    if shape == "highlight":
        return [np.array([[cx - w / 2, cy], [cx + w / 2, cy]])], h
    if shape == "arrow":
        base = pts if pts is not None else np.array([[cx - w / 2, cy], [cx + w / 2, cy]])
        return core.arrow_paths(base, float(el.get("head", 26))), weight
    return [pts if pts is not None else np.array([[cx - w / 2, cy], [cx + w / 2, cy]])], weight


@kind(arrive="draw", sound="marker", fixed=False, events=_ink_events, leave="fade", looks=True)
def ink(ctx: Ctx, el: Element) -> None:
    """Ink drawn on along its path at a constant weight on screen: lines, circles, arrows, marks.

    Fields: `shape` (`path`, `circle`, `underline`, `highlight`, `arrow`,
    `cross`, `splash`, `scribble`); `points` (a list of places, for `path`,
    `arrow`, and `underline`) or `place` with `w` and `h` (or `r`) in world
    px; `dashed` (true, or `[on, off]` px); `color` (role, `accent` for
    marks and `ink` for lines); `weight` (px on screen, 7); `dur` (frames to
    draw, 12); `head` (an arrow's head, px); `smooth` (false keeps a path's
    corners); `wobble` (the hand's jitter, 1; 0 draws a clean vector line);
    `leave` (`fade`, `slide`, `pop`, as every kind takes).
    Example: `{"id": "c1", "kind": "ink", "shape": "circle", "at": {"word": "here"}, "until": "end", "place": "Lisbon", "r": 90}`
    """
    paths, weight = ink_shape(ctx, el)
    shape = str(el.get("shape", "path"))
    default = "accent" if shape in ("circle", "underline", "highlight", "cross", "splash") else "ink"
    color = ctx.color(el.get("color", default))
    reveal = ctx.reveal(el, float(el.get("dur", 12))) if el.arrive == "draw" else 1.0
    dashed = el.get("dashed")
    if dashed is True:
        dashed = (18.0, 12.0)
    mode = "multiply" if shape == "highlight" else "normal"
    s_out, o_out, dy_out = ctx.leaving(el)
    if s_out <= 0 or o_out <= 0:
        return
    if s_out != 1 or dy_out:
        middle = np.concatenate(paths).mean(axis=0)
        paths = [(np.asarray(p, float) - middle) * s_out + middle + (0.0, dy_out) for p in paths]
    opacity = (0.85 if shape == "highlight" else 1.0) * o_out
    ctx.ink(el, paths, color, weight * s_out, reveal=reveal, dashed=tuple(dashed) if dashed else None, mode=mode, opacity=opacity, wobble=float(el.get("wobble", 1.0)))


@kind(arrive="draw", sound="marker", fixed=False, leave="fade", looks=True)
def paint(ctx: Ctx, el: Element) -> None:
    """A rough block of paint, swept on left to right and multiplied over what is under it.

    Fields: `w`, `h` (world px, 300 by 90); `color` (role, `accent`); `dur`
    (frames for the sweep, 8); `place`/`screen`, `dx`, `dy`, `angle`.
    Example: `{"id": "p1", "kind": "paint", "at": {"word": "price"}, "until": "end", "screen": [0.5, 0.5], "w": 620, "h": 120}`
    """
    w, h = int(el.get("w", 300)), int(el.get("h", 90))
    color = ctx.color(el.get("color", "accent"))
    block = ctx.piece(("paint", el.id), lambda: core.paint_block(w, h, color, seed=el.seed))
    reveal = ctx.reveal(el, float(el.get("dur", 8))) if el.arrive == "draw" else 1.0
    if reveal <= 0:
        return
    if reveal < 1:
        cut = max(1, int(block.shape[1] * core.ease_out(reveal)))
        shown = block.copy()
        shown[:, cut:, 3] = 0
    else:
        shown = block
    x, y = ctx.screen(el)
    ctx.put(el, shown, x, y, arrive="none", mode="multiply", text=False)


@kind(arrive="slap", sound="slap", fixed=False, leave="pop", looks=True)
def sheet(ctx: Ctx, el: Element) -> None:
    """A plain sheet of paper, for anything to sit on.

    Fields: `w`, `h` (world px, 600 by 400); `color` (role, `sheet`); `torn`
    (sides torn rather than cut: `top`, `bottom`, `left`, `right`);
    `place`/`screen`, `dx`, `dy`, `angle`.
    Example: `{"id": "s1", "kind": "sheet", "at": "start", "until": "end", "place": [900, 700], "w": 700, "h": 460, "torn": ["bottom"]}`
    """
    w, h = int(el.get("w", 600)), int(el.get("h", 400))
    color = ctx.color(el.get("color", "sheet"), "paper")
    img = ctx.piece(("sheet", el.id), lambda: core.sheet(w, h, color, seed=el.seed, torn=el.get("torn", ())))
    x, y = ctx.screen(el)
    ctx.put(el, img, x, y, text=False)


# ---------------------------------------------------------------- flat shapes, pictures, and fields

SHAPES = ("rect", "circle", "ellipse", "polygon", "path")
# Shapes are rasterized at this many sub-pixels a pixel (OpenCV's `shift`) for smooth edges
SUBPIXEL = 4


def shape_outlines(shape: str, w: float, h: float, *, radius: float = 0.0, points: Any = None, d: Any = None, viewbox: Any = None) -> list[np.ndarray]:
    """A shape's outlines as polylines in its own `w` by `h` box, px from the box's top-left corner.

    `rect` rounds its corners by `radius`; `circle` and `ellipse` fill the
    box; `polygon` takes `points` in the box's px and closes them; `path` reads SVG path data
    `d` (`svgpath.parse_path`) and scales its `viewbox` (`[w, h]`, the box
    by default) to the box. Raises `ValueError` with a sentence on anything
    else.
    """
    from . import svgpath

    step = max(1.0, min(w, h) / 160)
    if shape == "rect":
        strokes = [svgpath.rect(0, 0, w, h, radius or 0.0, None, step).points]
    elif shape in ("circle", "ellipse"):
        strokes = [svgpath.ellipse(w / 2, h / 2, w / 2, h / 2, step).points]
    elif shape == "polygon":
        if not isinstance(points, list) or len(points) < 3:
            raise ValueError("a polygon needs `points`, three [x, y] or more in px of its box")
        corners = [(float(x), float(y)) for x, y in points]
        strokes = [[*corners, corners[0]]]
    elif shape == "path":
        if not isinstance(d, str) or not d.strip():
            raise ValueError("a path needs `d`, SVG path data such as \"M0 0 L100 0 L50 80 Z\"")
        vw, vh = (float(v) for v in (viewbox or (w, h)))
        strokes = [[(x * w / vw, y * h / vh) for x, y in stroke.points] for stroke in svgpath.parse_path(d, step * min(vw / w, vh / h))]
    else:
        raise ValueError(f"unknown shape {shape!r}; the shapes are {', '.join(SHAPES)}")
    return [np.asarray(points_, np.float64) for points_ in strokes if len(points_) >= 2]


def shape_piece(
    outlines: Sequence[np.ndarray],
    w: float,
    h: float,
    fill: Color | None,
    stroke: Color | None,
    weight: float,
    reveal: float = 1.0,
    *,
    room: int = 2,
    fill_mask: Callable[[np.ndarray], np.ndarray] | None = None,
) -> np.ndarray:
    """A flat shape as a piece: its outlines filled and stroked, antialiased, with room for half the stroke round it.

    `reveal` below 1 draws that fraction of the outline's length (the
    stroke drawing on) and no fill; at 1 the fill and the whole stroke.
    `room` is the px kept clear round the box besides the stroke (more for
    an edge `looks.edged` pushes out); `fill_mask` reworks the fill's mask
    (a printed or crayoned fill, `looks.textured_fill`).
    """
    import cv2

    margin = (int(math.ceil(weight / 2)) if stroke is not None else 0) + room
    width, height = int(math.ceil(w)) + 2 * margin, int(math.ceil(h)) + 2 * margin
    shifted = [np.round((o + margin) * SUBPIXEL).astype(np.int32) for o in outlines]
    out = np.zeros((height, width, 4), np.uint8)
    if fill is not None and reveal >= 1:
        mask = np.zeros((height, width), np.uint8)
        cv2.fillPoly(mask, shifted, 255, cv2.LINE_AA, int(math.log2(SUBPIXEL)))
        out = core.rgba(fill_mask(mask) if fill_mask is not None else mask, fill)
    if stroke is not None and weight > 0:
        lines = [o + margin for o in outlines]
        if reveal < 1:
            total = sum(core.path_length(o) for o in lines)
            budget, shown = total * core.clamp01(reveal), []
            for o in lines:
                length = core.path_length(o)
                if budget <= 0:
                    break
                shown.append(core.cut_path(o, budget / length) if length > budget else o)
                budget -= length
            lines = shown
        mask = np.zeros((height, width), np.uint8)
        thick = max(1, int(round(weight)))
        for o in lines:
            if len(o) >= 2:
                cv2.polylines(mask, [np.round(o * SUBPIXEL).astype(np.int32)], False, 255, thick, cv2.LINE_AA, int(math.log2(SUBPIXEL)))
        out = core.over(out, core.rgba(mask, stroke))
    return out


def plate_piece(w: float, h: float, color: Color, radius: float = 0.0) -> np.ndarray:
    """A solid plate of one color, its corners rounded by `radius`: what text sits on, a flat panel."""
    w, h = max(2.0, w), max(2.0, h)
    return shape_piece(shape_outlines("rect", w - 4, h - 4, radius=radius), w - 4, h - 4, color, None, 0)


def _shadowed(piece: np.ndarray, shadow: Any) -> np.ndarray:
    """A piece over a soft drop shadow where `shadow` asks for one: true, or its strength from 0 to 1."""
    if not shadow:
        return piece
    strength = 0.3 if shadow is True else float(shadow)
    return core.with_shadow(piece, offset=(0, 8), blur=14, strength=strength)


def _cut_shape(ctx: Ctx, el: Element, outlines: Sequence[np.ndarray], fill: Color | None, stroke: Color | None, weight: float, shown: float, drawing: int) -> np.ndarray:
    """A shape drawn with the looks it asks for: a hand-cut or torn edge, a torn paper rim of the `torn` role under it, and a printed or crayoned fill."""
    w, h = float(el.get("w", 300)), float(el.get("h", 200))
    wobble, rough = float(el.get("wobble", 0) or 0), float(el.get("rough", 0) or 0)
    room = int(math.ceil(looks.edge_margin(el)))
    seed = (el.seed, drawing)
    cut = looks.edged(outlines, seed, wobble=wobble, rough=rough) if wobble or rough else list(outlines)
    texture = el.get("texture")
    fill_mask = (lambda mask: looks.textured_fill(mask, str(texture), el.seed)) if texture else None
    piece = shape_piece(cut, w, h, fill, stroke, weight, shown, room=room, fill_mask=fill_mask)
    torn = el.get("torn")
    if torn and shown >= 1:
        rim_rough = max(rough, 2.0) * 1.6
        rim = looks.edged(outlines, (seed, "torn"), wobble=wobble, rough=rim_rough, grow=max(rough, 2.0) * 0.9)
        under = shape_piece(rim, w, h, ctx.color(torn), None, 0, room=room + (int(math.ceil(weight / 2)) if stroke is not None else 0))
        piece = core.over(under, piece)
    return piece


@kind(arrive="pop", sound="pop", fixed=False, leave="pop", looks=True)
def shape(ctx: Ctx, el: Element) -> None:
    """A flat shape, filled, outlined, or both: a rectangle with rounded corners, a circle or an ellipse, a polygon, or any SVG path.

    Fields: `shape` (`rect`, `circle`, `ellipse`, `polygon`, `path`;
    `rect`); `w`, `h` (px, 300 by 200); `radius` (a rect's corners, px, 0);
    `points` (a polygon's corners, `[[x, y], ...]` px in its `w` by `h`
    box); `d` (SVG path data) and `viewbox` (`[w, h]` of the path's own
    coordinates, the box by default); `fill` (role, `accent`; `null` for
    none); `stroke` (role, none); `weight` (stroke px, 6); `shadow` (true,
    or a strength 0 to 1); `dur` (frames the outline takes to draw with
    `arrive: "draw"`, 12, the fill landing after it); `place`/`screen`,
    `dx`, `dy`, `angle`, `scale`; the looks (`looks`): `wobble` (px of a
    hand-cut edge), `rough` (px of a torn or cut-paper edge), `torn` (role
    of a torn paper rim under it), `redraw` (false keeps one drawing of the
    edge on twos), `texture` (`halftone` or `crayon` fill), `glow`,
    `misprint`, `idle`, `arrive_ease`.
    Example: `{"id": "panel", "kind": "shape", "at": "start", "until": "end", "screen": [0.5, 0.45], "shape": "rect", "w": 760, "h": 420, "radius": 36, "fill": "sheet", "shadow": true}`
    """
    w, h = float(el.get("w", 300)), float(el.get("h", 200))
    fill_role = el.get("fill", "accent")
    fill = ctx.color(fill_role) if fill_role is not None else None
    stroke = ctx.color(el.get("stroke")) if el.get("stroke") else None
    weight = float(el.get("weight", 6))
    outlines = ctx.piece(
        ("shape-outline", el.id),
        lambda: shape_outlines(str(el.get("shape", "rect")), w, h, radius=float(el.get("radius", 0)), points=el.get("points"), d=el.get("d"), viewbox=el.get("viewbox")),
    )
    dur = float(el.get("dur", ARRIVE_FRAMES["draw"]))
    step = min(int(dur), int(ctx.reveal(el, dur) * dur)) if el.arrive == "draw" else int(dur)
    if step <= 0:
        return
    shown = step / dur if el.arrive == "draw" else 1.0
    if el.get("wobble") or el.get("rough") or el.get("torn") or el.get("texture"):
        drawing = looks.edge_drawing(el, ctx.style, ctx.f)
        piece = ctx.piece(("shape", el.id, step, drawing), lambda: _shadowed(_cut_shape(ctx, el, outlines, fill, stroke, weight, shown, drawing), el.get("shadow") if shown >= 1 else False))
    else:
        piece = ctx.piece(("shape", el.id, step), lambda: _shadowed(shape_piece(outlines, w, h, fill, stroke, weight, shown), el.get("shadow") if shown >= 1 else False))
    x, y = ctx.screen(el)
    ctx.put(el, piece, x, y, arrive="none" if el.arrive == "draw" else None, text=False)


def fitted(img: np.ndarray, w: int, h: int, fit: str = "cover", focus: Sequence[float] = (0.5, 0.5)) -> np.ndarray:
    """A picture made exactly `w` by `h`: scaled to cover the box and cropped about `focus` (`cover`), or scaled to fit inside it (`contain`, the rest clear)."""
    import cv2

    ih, iw = img.shape[:2]
    k = max(w / iw, h / ih) if fit == "cover" else min(w / iw, h / ih)
    sw, sh = max(1, int(round(iw * k))), max(1, int(round(ih * k)))
    scaled = cv2.resize(img, (sw, sh), interpolation=cv2.INTER_AREA if k < 1 else cv2.INTER_CUBIC)
    if scaled.shape[2] == 3:
        scaled = np.dstack([scaled, np.full((sh, sw), 255, np.uint8)])
    out = np.zeros((h, w, scaled.shape[2]), np.uint8)
    fx, fy = (core.clamp01(float(v)) for v in focus)
    x0 = int(round((sw - w) * fx)) if sw > w else -((w - sw) // 2)
    y0 = int(round((sh - h) * fy)) if sh > h else -((h - sh) // 2)
    src = scaled[max(0, y0) : max(0, y0) + min(h, sh), max(0, x0) : max(0, x0) + min(w, sw)]
    out[max(0, -y0) : max(0, -y0) + src.shape[0], max(0, -x0) : max(0, -x0) + src.shape[1]] = src
    return out


@kind(arrive="pop", sound="pop", fixed=False, leave="pop", looks=True)
def picture(ctx: Ctx, el: Element) -> None:
    """A picture in a box: cropped to fill it or fitted inside, masked to a rectangle, a rounded rectangle, or a circle, with an optional border and shadow.

    Fields: `file` (a picture beside the scene, any format Pillow reads) or
    `prop`; `w`, `h` (px of the box; one alone keeps the picture's aspect;
    neither, its own size); `fit` (`cover` crops to fill the box, `contain`
    fits inside it; `cover`); `focus` (`[fx, fy]`, the crop's center, 0.5
    each); `mask` (`rect`, `rounded`, `circle`; `rect`); `radius` (px of a
    `rounded` mask, 24); `border` (role) and `border_weight` (px, 6);
    `duotone` (`[dark, light]`: two roles its shadows and highlights are
    printed in); `shadow` (true, or a strength 0 to 1); `place`/`screen`,
    `dx`, `dy`, `angle`, `scale`.
    Example: `{"id": "face", "kind": "picture", "at": {"word": "meet"}, "until": "end", "screen": [0.5, 0.4], "file": "maya.jpg", "w": 520, "h": 520, "mask": "circle", "border": "accent"}`
    """

    def make() -> np.ndarray | None:
        img = ctx.prop(el)
        if img is None:
            return None
        ih, iw = img.shape[:2]
        w, h = el.get("w"), el.get("h")
        bw = int(w) if w else int(round(iw * float(h) / ih)) if h else iw
        bh = int(h) if h else int(round(ih * float(w) / iw)) if w else ih
        out = fitted(img, bw, bh, str(el.get("fit", "cover")), el.get("focus", (0.5, 0.5)))
        if el.get("duotone"):
            dark, light = (np.array(ctx.color(role), np.float32) for role in el.get("duotone"))
            gray = core.gray_of(out)[..., None] / 255
            out[..., :3] = np.clip(dark + (light - dark) * gray + 0.5, 0, 255).astype(np.uint8)
        mask_kind = str(el.get("mask", "rect"))
        # A masked picture's outline sits 2 px in, where `shape_piece` lays a stroke-less shape in a piece of the box's size
        inset = 0 if mask_kind == "rect" else 2
        ow, oh = bw - 2 * inset, bh - 2 * inset
        outline = shape_outlines("ellipse" if mask_kind == "circle" else "rect", ow, oh, radius=float(el.get("radius", 24)) if mask_kind == "rounded" else 0.0)
        if inset:
            mask = shape_piece(outline, ow, oh, (255.0, 255.0, 255.0), None, 0)[..., 3]
            out[..., 3] = (out[..., 3].astype(np.uint16) * mask[:bh, :bw] // 255).astype(np.uint8)
        if el.get("border"):
            ring = shape_piece(outline, ow, oh, None, ctx.color(el.get("border")), float(el.get("border_weight", 6)))
            out = core.over(core.pad(out, (ring.shape[0] - out.shape[0]) // 2), ring)
        return _shadowed(out, el.get("shadow"))

    piece_ = ctx.piece(("picture", el.id), make)
    x, y = ctx.screen(el)
    ctx.put(el, piece_, x, y, text=False)


def field_of(spec: Any, palette: core.Palette, size: Sequence[int], picture: Callable[[str], np.ndarray] | None = None) -> np.ndarray:
    """A frame-sized field, `float32` `H x W x 3`, from what a style's `background` or a `backdrop` element gives.

    `spec` is a role (`"paper"`), or a dict: `color` (a role), `gradient`
    (roles, first to last along `angle` degrees, 90 running top to bottom)
    or `picture`/`file` (read through `picture`, which confines its path,
    and laid by `fit`, `cover` or `contain`, over the `color`), then
    `tint` (a role laid over it by `tint_amount`, 0.4), `glow` (a role the
    center lightens toward), and `vignette` (0 to 1, how much the corners
    darken). A gradient is dithered by a fixed pattern, the same every frame
    and worker, so it does not band.
    """
    w, h = int(size[0]), int(size[1])
    spec = {"color": spec} if isinstance(spec, str) else dict(spec or {})
    base = np.empty((h, w, 3), np.float32)
    base[:] = palette.get(spec.get("color"), "paper")
    if spec.get("gradient"):
        stops = [np.array(palette.get(role, "paper"), np.float32) for role in spec["gradient"]]
        a = math.radians(float(spec.get("angle", 90)))
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        t = (xx - w / 2) * math.cos(a) + (yy - h / 2) * math.sin(a)
        reach = abs(w / 2 * math.cos(a)) + abs(h / 2 * math.sin(a))
        t = np.clip((t / max(1.0, reach) + 1) / 2, 0, 1) * (len(stops) - 1)
        low = np.minimum(t.astype(np.int32), len(stops) - 2) if len(stops) > 1 else np.zeros_like(t, np.int32)
        frac = (t - low)[..., None]
        table = np.stack(stops)
        base = table[low] * (1 - frac) + table[np.minimum(low + 1, len(stops) - 1)] * frac
        base += core.rng("gradient", w, h).uniform(-0.5, 0.5, (h, w, 1)).astype(np.float32)
    name = spec.get("picture") or spec.get("file")
    if name and picture is not None:
        img = fitted(picture(str(name)), w, h, str(spec.get("fit", "cover")))
        alpha = img[..., 3:4].astype(np.float32) / 255
        base = base * (1 - alpha) + img[..., :3].astype(np.float32) * alpha
    if spec.get("tint"):
        k = float(spec.get("tint_amount", 0.4))
        base = base * (1 - k) + np.array(palette.get(spec["tint"]), np.float32) * k
    glow, vignette = spec.get("glow"), float(spec.get("vignette", 0))
    if glow or vignette > 0:
        yy, xx = np.mgrid[0:h, 0:w].astype(np.float32)
        d = np.sqrt(((xx - w / 2) / (w / 2)) ** 2 + ((yy - h / 2) / (h / 2)) ** 2) / math.sqrt(2)
        if glow:
            k = (1 - np.clip(d * 1.25, 0, 1) ** 1.4)[..., None]
            base = base + (np.array(palette.get(glow), np.float32) - base) * k
        if vignette > 0:
            base = base * (1 - vignette * np.clip(d, 0, 1) ** 1.8)[..., None]
    return np.ascontiguousarray(base, np.float32)


@kind(arrive="fade", sound=None, fixed=True, layer=-100, places=())
def backdrop(ctx: Ctx, el: Element) -> None:
    """A field over the whole frame, under every other element, fixed on screen: a color, a gradient, or a picture; how a background changes on a cue.

    Fields: `color` (role, `paper`); `gradient` (roles, first to last) and
    `angle` (degrees, 90 runs top to bottom); `file` (a picture beside the
    scene) and `fit` (`cover`, `contain`); `tint` (role) and `tint_amount`
    (0.4); `glow` (a role the center lightens toward); `vignette` (0 to 1).
    It arrives with a fade by default (`arrive`), and `leave: "fade"` hands
    back to what is under it.
    Example: `{"id": "night", "kind": "backdrop", "at": {"word": "night"}, "until": "end", "gradient": ["ink", "accent"], "angle": 90}`
    """
    image = ctx.piece(
        ("backdrop", el.id, ctx.size),
        lambda: field_of(el.data, ctx.palette, ctx.size, lambda name: load_piece(ctx.scene.path(name))),
    )
    _, o_in, _, _ = ctx.arrival(el)
    _, o_out, _ = ctx.leaving(el)
    opacity = o_in * o_out * float(el.get("opacity", 1.0))
    if opacity >= 0.999:
        np.copyto(ctx.canvas, image)
    elif opacity > 0.003:
        ctx.canvas *= 1 - opacity
        ctx.canvas += image * opacity


SHARED: dict[str, Callable[..., Any]] = {
    "card": card,
    "tag": tag,
    "note": note,
    "text": text,
    "letters": letters,
    "piece": piece,
    "mover": mover,
    "ink": ink,
    "paint": paint,
    "sheet": sheet,
    "shape": shape,
    "picture": picture,
    "backdrop": backdrop,
}


def kinds_for(style: Any) -> dict[str, Callable[..., Any]]:
    """Every kind a style takes: the shared ones, then its own (which may replace a shared one of the same name)."""
    return {**SHARED, **(style.kinds if style is not None else {})}
