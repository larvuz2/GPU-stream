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
"""

from __future__ import annotations

import math
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, NamedTuple, Sequence

import numpy as np

from . import camera as cam
from . import core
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
      `draw`, `type`, `none`); an element's own `arrive` overrides it.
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


DEFAULT_INFO = KindInfo()
ARRIVE_FRAMES = {"slap": 4, "pop": 6, "slide": 8, "fade": 4, "none": 0, "draw": 12, "type": 12}
LEAVE_FRAMES = {"cut": 0, "pop": 4, "fade": 4, "slide": 8}


def kind(**info: Any) -> Callable[[Callable[..., Any]], Callable[..., Any]]:
    """Mark a draw function as an element kind, with its `KindInfo` fields."""

    def wrap(fn: Callable[..., Any]) -> Callable[..., Any]:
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
        self.leave = str(data.get("leave", "cut"))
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
    frame motion is drawn from: on twos where the style is), `size`, `W`,
    `H`, `view` and `zoom` (the camera now), `safe` (the safe area's `Box`),
    `vertical`, `scene`, `style`, `palette`, `world`, `cache` (pieces kept
    between frames), and `variant` (this frame's ink jitter, 0 to 2).
    """

    def __init__(self, scene: Any, canvas: np.ndarray, f: int, view: View, cache: core.PieceCache, marks: list | None = None):
        self.scene = scene
        self.style = scene.style
        self.palette = scene.style.palette
        self.world = scene.world
        self.canvas = canvas
        self.f = int(f)
        self.ft = core.on_twos(self.f) if self.style.twos else self.f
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

    # ---- pieces

    def piece(self, key: Any, make: Callable[[], Any]) -> Any:
        """A piece (or anything) kept between frames under a key, made once."""
        return self.cache.get(key, make)

    def mark(self, el: Element, box: Box | None, text: bool = True) -> None:
        """Note what an element covered on screen, for `check`."""
        if box is not None and self.marks is not None:
            self.marks.append((el.id, box, text))

    def arrival(self, el: Element, arrive: str | None = None, age: float | None = None) -> tuple[float, float, float, float]:
        """An arrival's `(scale, opacity, dx, dy)` at an age (motion frames since `at` by default)."""
        mode = arrive or el.arrive
        a = self.age(el) if age is None else age
        if a < 0:
            return 0.0, 0.0, 0.0, 0.0
        if mode == "slap":
            return core.slap(a), 1.0, 0.0, 0.0
        if mode == "pop":
            return core.pop(a), 1.0, 0.0, 0.0
        if mode == "fade":
            return 1.0, core.clamp01((a + 1) / 4), 0.0, 0.0
        if mode == "slide":
            t = core.ease_out(a / 8)
            return 1.0, 1.0, 0.0, (1 - t) * self.H * 0.12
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
        """An element's transform this frame at a screen point: arrival, boil, its own `angle` and `scale`, and its leaving."""
        s_in, o_in, dx, dy = self.arrival(el, arrive, age)
        s_out, o_out, dy_out = self.leaving(el)
        bx = by = ba = 0.0
        if boil:
            amp, turn = self.style.boil
            bx, by, ba = core.boil(el.seed, self.ft, amp, turn)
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
        """Lay a piece with its anchor at `at` in the transform's coordinates; marks it for `check` when `text`."""
        if piece is None or tf.scale <= 0 or tf.opacity <= 0:
            return None
        x, y = tf.point(*at)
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
        """Lay one piece for an element at a screen point with its whole transform: the common case."""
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
    """An element's sound events: its kind's own, or its arrival's sound; `"sound"` in the element overrides the name, `null` silences it."""
    return hooked(el, "sound events", lambda: _events(el, scene))


def _events(el: Element, scene: Any) -> list[SoundEvent]:
    if "sound" in el.data and el.data["sound"] is None:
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
    title_role = el.get("font", ctx.style.font_role("title"))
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


@kind(arrive="slap", sound="slap", text=True, required=("lines",), layer=5, events=_card_events)
def card(ctx: Ctx, el: Element) -> None:
    """A title card: a sheet of paper with a few large lines, a small tag above them, and a handwritten note below.

    Fields:
    - `lines`: a list; each is a string, or `{"text", "at"}` to appear on its own cue (typed on).
    - `tag`: a small label on the card's corner, such as "PART 2".
    - `note`: `{"text", "at"}`, a marker note under the lines, in the accent.
    - `width`: px (the frame decides by default); `font`: a font role for the lines.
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


@kind(arrive="slap", sound="slap", text=True, required=("text",))
def tag(ctx: Ctx, el: Element) -> None:
    """A small paper tag of typed text, slapped on, its text typed after it lands.

    Fields: `text`; `size` (px, 34); `paper` (role, `sheet`); `color` (role of
    the text, `on-sheet`); `place`/`screen`, `dx`, `dy`, `angle`.
    Example: `{"id": "y1", "kind": "tag", "at": {"word": "1492"}, "until": "end", "place": "pin1", "dy": 60, "text": "LISBON 1492"}`
    """
    text = str(el.get("text", ""))
    size = int(el.get("size", 34))
    role = el.get("font", ctx.style.font_role("label"))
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


@kind(arrive="type", sound="marker", text=True, required=("text",))
def note(ctx: Ctx, el: Element) -> None:
    """A handwritten marker note, written on letter by letter.

    Fields: `text` (`\\n` breaks a line); `size` (px, 64); `color` (role,
    `accent`); `width` (px to wrap at); `font` (role, the style's note face);
    `per_letter` (frames, 1.2); `place`/`screen`, `dx`, `dy`, `angle`.
    Example: `{"id": "n1", "kind": "note", "at": {"word": "never"}, "until": {"word": "then"}, "place": [820, 400], "text": "never again!"}`
    """
    text = str(el.get("text", ""))
    size = int(el.get("size", 64))
    role = el.get("font", ctx.style.font_role("note"))
    color = ctx.color(el.get("color", "accent"))
    if el.get("width"):
        text = "\n".join(core.wrap(text, role, size, float(el.get("width"))))
    shown = core.typed(text, ctx.age(el), float(el.get("per_letter", 1.2))) if el.arrive == "type" else text
    full = ctx.piece(("note-full", el.id), lambda: core.text_piece(text, role, size, color, leading=1.0))
    piece = full if shown == text else ctx.piece(("note", el.id, len(shown)), lambda: _typed_piece(shown, text, role, size, color, "left", 1.0))
    x, y = ctx.screen(el)
    ctx.put(el, piece, x, y, arrive="none", angle=float(el.get("tilt", -2.0)))


@kind(arrive="type", sound="type", text=True, required=("text",))
def text(ctx: Ctx, el: Element) -> None:
    """Typed text, letter by letter, in any font role.

    Fields: `text` (`\\n` breaks a line); `font` (role, the style's body
    face); `size` (px, 48); `color` (role, `ink`); `width` (px to wrap at);
    `align` (`left`, `center`, `right`); `anchor` (`[ax, ay]`, 0.5 each);
    `per_letter` (frames, 1); `place`/`screen`, `dx`, `dy`, `angle`.
    Example: `{"id": "q", "kind": "text", "at": {"word": "said"}, "until": "end", "screen": [0.5, 0.6], "text": "Nothing is lost.", "size": 56}`
    """
    body = str(el.get("text", ""))
    size = int(el.get("size", 48))
    role = el.get("font", ctx.style.font_role("body"))
    color = ctx.color(el.get("color", "ink"))
    align = str(el.get("align", "left"))
    if el.get("width"):
        body = "\n".join(core.wrap(body, role, size, float(el.get("width"))))
    shown = core.typed(body, ctx.age(el), float(el.get("per_letter", 1.0))) if el.arrive == "type" else body
    anchor = tuple(el.get("anchor", (0.5, 0.5)))
    full = ctx.piece(("text-full", el.id), lambda: core.text_piece(body, role, size, color, align=align))
    if shown == body:
        piece = full
    else:
        piece = ctx.piece(("text", el.id, len(shown)), lambda: _typed_piece(shown, body, role, size, color, align))
    x, y = ctx.screen(el)
    ctx.put(el, piece, x, y, arrive="none" if el.arrive == "type" else None, anchor=anchor)


def _typed_piece(shown: str, body: str, role: str, size: int, color: Color, align: str, leading: float = 1.15) -> np.ndarray:
    """The typed part of a text, drawn on a piece the size of the whole text so it stays put as it grows."""
    full = core.text_piece(body, role, size, color, align=align, leading=leading)
    part_lines = shown.split("\n")
    body_lines = body.split("\n")
    padded = [part_lines[i] if i < len(part_lines) else "" for i in range(len(body_lines))]
    if align != "left":
        # Centered or right-aligned text is laid out on its full lines and the rest hidden
        mask = np.zeros(full.shape[:2], np.float32)
        f = core.font(role, size)
        ascent, descent = f.getmetrics()
        step = size * leading
        widths = [core.text_width(line, role, size) for line in body_lines]
        for i, line in enumerate(padded):
            x0 = 2 + {"center": (max(widths) - widths[i]) / 2, "right": max(widths) - widths[i]}.get(align, 0)
            x1 = x0 + core.text_width(line, role, size)
            y0 = int(2 + i * step)
            mask[y0 : int(y0 + ascent + descent + 1), int(x0) : int(math.ceil(x1))] = 1
        out = full.copy()
        out[..., 3] = (out[..., 3] * mask).astype(np.uint8)
        return out
    part = core.text_piece(padded, role, size, color, align=align, leading=leading)
    out = np.zeros_like(full)
    h, w = min(part.shape[0], full.shape[0]), min(part.shape[1], full.shape[1])
    out[:h, :w] = part[:h, :w]
    return out


def _letters_events(el: Element, scene: Any) -> list[SoundEvent]:
    every = float(el.get("every", 3))
    count = len([c for c in str(el.get("text", "")) if not c.isspace()])
    return [SoundEvent("pop", el.at + int(i * every), 0, 0.8) for i in range(count)]


@kind(arrive="slap", sound="pop", text=True, required=("text",), events=_letters_events)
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
    size = int(el.get("size", 120))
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


@kind(arrive="slap", sound="slap", fixed=False)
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


@kind(arrive="slap", sound="whoosh", fixed=False, events=_mover_events)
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


@kind(arrive="draw", sound="marker", fixed=False, events=_ink_events)
def ink(ctx: Ctx, el: Element) -> None:
    """Ink drawn on along its path at a constant weight on screen: lines, circles, arrows, marks.

    Fields: `shape` (`path`, `circle`, `underline`, `highlight`, `arrow`,
    `cross`, `splash`, `scribble`); `points` (a list of places, for `path`,
    `arrow`, and `underline`) or `place` with `w` and `h` (or `r`) in world
    px; `dashed` (true, or `[on, off]` px); `color` (role, `accent` for
    marks and `ink` for lines); `weight` (px on screen, 7); `dur` (frames to
    draw, 12); `head` (an arrow's head, px); `smooth` (false keeps a path's
    corners); `leave` (`fade`, `slide`, `pop`, as every kind takes).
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
    ctx.ink(el, paths, color, weight * s_out, reveal=reveal, dashed=tuple(dashed) if dashed else None, mode=mode, opacity=opacity)


@kind(arrive="draw", sound="marker", fixed=False)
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


@kind(arrive="slap", sound="slap", fixed=False)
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
}


def kinds_for(style: Any) -> dict[str, Callable[..., Any]]:
    """Every kind a style takes: the shared ones, then its own (which may replace a shared one of the same name)."""
    return {**SHARED, **(style.kinds if style is not None else {})}
