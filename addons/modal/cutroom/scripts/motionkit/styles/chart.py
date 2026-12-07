# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Chart Story ("chart"): charts that build on the words that name them, on one large page the camera moves across.

**The page.** The world is a sheet of paper (`ChartPage`) laid out as a grid
of panels, each the shape of the frame, with hairline rules in the gutters,
crop marks at the panel corners, a printer's color bar in the margin, and a
faint dot grid that lets a pan read as movement. A panel's content box is
the frame's safe area at zoom 1, so a chart placed in a panel fills the safe
area exactly when the camera looks at that panel. Every panel's name is a
named view and a place; `page` is the view of all of them. The page is drawn
in screen space on every frame (a fill, a few slices, and one sparse dot
pass) rather than kept as a picture, so it costs the same at any size and
has no edge for a shot to find.

**One frame of furniture.** Every chart kind shares its chrome (`chrome`):
a small kicker in the accent, a title in heavy type typed on, a deck in
italic serif, and a footer with a rule and the source in typewriter type.
Every kind that shows data requires `source`, and `check` reports a chart
without one or with a blank one: a number on screen without its publisher
is not shown.

**The style's check.** `chart_problems` reads each chart's fields the way
its kind draws them (`data_items`, `line_points`, `race_keys`,
`unit_counts`, `compare_sides`, `area_fractions`), so `check` says in a
sentence what a draw would fail on, and it lays out each chart's words once
to name any it cannot fit: a deck takes at most three lines, a source two,
and a column's label two, each shrunk to as little as three quarters of its
size before the rest is cut. The timing hooks (`busy`, `events`) answer
nothing for fields they cannot read (`tolerant`), since check reports those
fields itself.

**The kinds.** `bars` (bars that grow on their cues, value labels counting
up, the highlighted bar in the accent and the rest muted; rows in a vertical
frame, columns in a horizontal one), `line` (a series drawn along with a dot
and its value at the head, gridlines, a soft fill, and annotations), `donut`
(segments swept in one after another, the highlighted share counting up in
the middle, a legend), `number` (a big figure counting up to its value),
`race` (a bar race over keyframes: values interpolated, ranks re-sorted
every frame, a year ticking), `units` (a grid of icons with some
highlighted: "1 in 4"), `compare` (two values side by side, before and
after, with the change), and `headline` (a question or a takeaway in
heavy type, accent words marked `*like this*`).

**Motion.** On twos, as the shared kinds are. Each piece boils on its own
(an offset and, for small pieces, a turn), so a chart looks laid by hand
while its baselines stay level. A bar grows eased out from its cue and is
whole exactly `grow` frames later (`growth`); its value label rides its end
and counts with it, written by `core.format_number` (decimals, a thousands
separator, prefix, suffix, compact K/M/B). Lines and rules are ink revealed
along their paths. A race interpolates its values between keys and ranks
them every frame; each bar's place is its rank averaged over the last few
frames and eased (`race_state`), so bars trade places smoothly and the same
frame always draws the same.
"""

from __future__ import annotations

import math
import re
from functools import lru_cache, wraps
from typing import Any, Callable, Sequence

import cv2
import numpy as np
from PIL import Image, ImageDraw

from .. import camera as cam
from .. import core
from ..core import Box, Color, Palette, Style, View, compact_unit, format_number
from ..elements import Ctx, Element, SoundEvent, kind
from ..icons import icon_strokes, resolve_icon
from ..timing import fake_timing

PALETTE = Palette(
    {
        "paper": "#F2F0EA",
        "ink": "#1B1D21",
        "accent": "#1FA37A",
        "muted": "#B8B4AA",
        # Ink at about two thirds on the paper: secondary type, ticks, and the source
        "soft": "#606161",
        # Muted at about half on the paper: gridlines, rules, and the dot grid
        "faint": "#D8D5CD",
        "sheet": "#FAF9F5",
        "on-sheet": "#1B1D21",
    }
)
"""Chart Story's colors by role: paper, ink, one accent, a muted gray for what is not the point, and two tints of them."""

TITLE, DECK, LABEL, FIGURE, TICK, HAND = "heavy", "serif-italic", "type-bold", "display", "type", "hand"
SIZES = {
    True: {"kicker": 34, "title": 80, "deck": 44, "label": 40, "value": 70, "tick": 30, "source": 28, "hand": 60},
    False: {"kicker": 30, "title": 68, "deck": 38, "label": 34, "value": 60, "tick": 26, "source": 25, "hand": 52},
}
"""Type sizes in world pixels (screen pixels at zoom 1) for a vertical (`True`) and a horizontal frame."""

INSET = 8
"""World pixels kept clear inside a chart's box, so a boil never carries text over the safe area's edge."""

SEGMENT_TONES = ("ink", "soft", "muted", "faint")
"""The roles a donut's segments take after the highlighted one, in turn."""


def sizes(ctx: Ctx) -> dict[str, int]:
    """The type sizes for this frame's orientation."""
    return SIZES[ctx.vertical]


# ---------------------------------------------------------------- numbers


def number_format(el: Element | dict, **over: Any) -> dict[str, Any]:
    """The formatting fields of an element (or of a part of one), each overridable."""
    get = el.get
    fields = {
        "decimals": int(get("decimals", 0)),
        "prefix": str(get("prefix", "")),
        "suffix": str(get("suffix", "")),
        "separator": str(get("separator", ",")),
        "point": str(get("point", ".")),
        "compact": bool(get("compact", False)),
    }
    fields.update(over)
    return fields


def fmt(value: float, style: dict[str, Any]) -> str:
    """`format_number` with a dict of its fields."""
    return format_number(value, **style)


def counting(value: float, p: float, style: dict[str, Any]) -> float:
    """What a figure counting up to `value` prints `p` of the way: never less than the smallest step `style` can print, so a started count reads 0 only where 0 is the data.

    A count eased from zero spends its first frame at zero, and a legend
    row or a bar end reading "0%" or "0" states a number its data does not
    hold. The count starts on the first step instead (1%, or 0.1 at one
    place, in the unit a compact value is written in), and a value smaller
    than a step shows as itself throughout.
    """
    if value == 0:
        return 0.0
    decimals = max(0, int(style.get("decimals", 0)))
    size = compact_unit(abs(value), decimals)[0] if style.get("compact") else 1.0
    step = 10.0**-decimals * size
    return math.copysign(max(abs(value) * p, min(abs(value), step)), value)


def counted(f: float, start: float, end: float, to: float, frm: float = 0.0) -> float:
    """A count from `frm` at frame `start` to `to` at frame `end`, fast at first and settling on the value."""
    return frm + (to - frm) * core.ease_out(core.progress(f, start, max(1.0, end - start)), 3)


def nice_step(span: float, count: int) -> float:
    """A round step (1, 2, 2.5, or 5 times a power of ten) that cuts `span` into about `count` parts."""
    raw = abs(span) / max(1, count)
    if raw <= 0:
        return 1.0
    mag = 10 ** math.floor(math.log10(raw))
    for m in (1, 2, 2.5, 5, 10):
        if m * mag >= raw * (1 - 1e-9):
            return m * mag
    return 10 * mag


def nice_ticks(lo: float, hi: float, count: int = 4) -> list[float]:
    """Round tick values from at or below `lo` to at or above `hi`, about `count` steps apart."""
    if hi <= lo:
        hi = lo + 1
    step = nice_step(hi - lo, count)
    start = math.floor(lo / step + 1e-9) * step
    n = max(1, math.ceil((hi - start) / step - 1e-9))
    return [round(start + i * step, 10) for i in range(n + 1)]


def tick_text(value: float, style: dict[str, Any], unit: bool) -> str:
    """A tick's label: as few decimals as the value needs, with the prefix and suffix only where `unit`."""
    decimals = 0
    while decimals < 6 and abs(value * 10**decimals - round(value * 10**decimals)) > 1e-6:
        decimals += 1
    keep = {**style, "decimals": decimals, "compact": style.get("compact", False)}
    if not unit:
        keep.update(prefix="", suffix="")
    return fmt(value, keep)


def growth(f: float, start: float, grow: float) -> float:
    """How much of a bar shows at frame `f`: none before its cue, eased out to all of it exactly `grow` frames after, and all of it from then on."""
    if f < start:
        return 0.0
    return core.ease_out(core.progress(f, start, max(1.0, grow)), 3)


# ---------------------------------------------------------------- data fields


def source_text(el: Element) -> str:
    """The footer an element's `source` makes, "Source: " written before it unless it says so already; `required` has refused a blank one."""
    src = str(el.get("source", "")).strip()
    return src if src.lower().startswith("source") else f"Source: {src}"


def numeric(value: Any, field: str) -> float:
    """`value` as a finite float (a number, or a string that reads as one); raises ValueError naming `field` otherwise."""
    try:
        out = float(value)
    except (TypeError, ValueError):
        out = math.nan
    if isinstance(value, bool) or not math.isfinite(out):
        raise ValueError(f"{field}: {value!r} is not a number")
    return out


def data_items(el: Element) -> list[dict[str, Any]]:
    """An element's `data` as `{"label", "value", ...}` dicts; `[label, value]` pairs are accepted too.

    Raises ValueError, its message starting with the field at fault, for
    data that is not a list, is empty, or holds an item without a numeric
    value.
    """
    data = el.get("data")
    if not isinstance(data, list) or not data:
        raise ValueError(f'data: {"empty" if data == [] else "not a list"}; a {el.kind} needs a list of {{"label", "value"}}')
    out = []
    for i, item in enumerate(data):
        if isinstance(item, dict):
            label, value, extra = item.get("label", ""), item.get("value"), item
        elif isinstance(item, (list, tuple)) and len(item) >= 2:
            label, value, extra = item[0], item[1], {}
        else:
            raise ValueError(f'data[{i}]: not {{"label", "value"}} or [label, value]')
        out.append({**extra, "label": str(label), "value": numeric(value, f"data[{i}].value")})
    return out


AREAS = {
    "full": (0.0, 0.0, 1.0, 1.0),
    "top": (0.0, 0.0, 1.0, 0.5),
    "bottom": (0.0, 0.5, 1.0, 1.0),
    "upper": (0.0, 0.0, 1.0, 0.4),
    "lower": (0.0, 0.4, 1.0, 1.0),
    "left": (0.0, 0.0, 0.5, 1.0),
    "right": (0.5, 0.0, 1.0, 1.0),
}
"""The named parts of a chart's box an `area` may take, as fractions `(x0, y0, x1, y1)`."""


def area_fractions(area: Any) -> tuple[float, float, float, float]:
    """An `area` as fractions `(x0, y0, x1, y1)` of a chart's box: a name in `AREAS`, or four fractions; raises ValueError saying which areas there are."""
    if isinstance(area, str) and area in AREAS:
        return AREAS[area]
    if isinstance(area, (list, tuple)) and len(area) == 4:
        try:
            x0, y0, x1, y1 = (numeric(v, "area") for v in area)
        except ValueError:
            pass
        else:
            if x0 < x1 and y0 < y1:
                return x0, y0, x1, y1
    raise ValueError(f"area: {area!r} is not an area; an area is {', '.join(AREAS)}, or [x0, y0, x1, y1] as fractions of the box with x0 < x1 and y0 < y1")


def tolerant(hook: Callable[[Element, Any], list]) -> Callable[[Element, Any], list]:
    """A timing hook (`busy` or `events`) that answers nothing for an element whose fields it cannot read.

    The readers raise ValueError for bad data and the scene KeyError for a
    bad cue, and `check` reports both in a sentence (`chart_problems`, and
    the engine's cue checks), so a hook that raised would only cut that
    report short with a traceback.
    """

    @wraps(hook)
    def run(el: Element, scene: Any) -> list:
        try:
            return hook(el, scene)
        except (ValueError, KeyError):
            return []

    return run


def highlighted(el: Element, item: dict[str, Any], index: int) -> bool:
    """Whether an item is the one the chart is about: named (or indexed) by the element's `highlight`, or marked on itself."""
    if item.get("highlight"):
        return True
    h = el.get("highlight")
    picks = h if isinstance(h, list) else [] if h is None else [h]
    for p in picks:
        if isinstance(p, bool):
            continue
        if isinstance(p, int) and p == index:
            return True
        if isinstance(p, str) and p.strip().lower() == item["label"].strip().lower():
            return True
    return False


def item_starts(el: Element, scene: Any, items: Sequence[dict[str, Any]], *, delay: int = 8, stagger: float = 4.0) -> list[int]:
    """The frame each item arrives: its own `at`, else `stagger` frames after the one before it (the first, `delay` frames after the element)."""
    stagger = float(el.get("stagger", stagger))
    out: list[int] = []
    last = el.at + int(el.get("delay", delay)) - stagger
    for item in items:
        if item.get("at") is not None:
            start = scene.cue(item["at"])
        else:
            start = int(round(last + stagger))
        out.append(start)
        last = start
    return out


def bar_starts(el: Element, scene: Any) -> list[int]:
    """The frame each bar of a `bars` element starts to grow."""
    return item_starts(el, scene, data_items(el))


# ---------------------------------------------------------------- the page


class ChartPage(core.World):
    """The page every chart sits on: a grid of frame-shaped panels in reading order, with gutters, rules, and marks.

    `panels` maps each panel's name to its content box (the frame's safe area
    at zoom 1) and `frames` to the frame-sized rectangle round it. A scene's
    `world` may give `panels` (a list of names, or a count, named `a`, `b`,
    ...; 6 by default) and `columns` (the square root of the count, rounded
    up, by default).
    """

    DOT = 36.0

    def __init__(self, scene: dict, size: tuple[int, int]):
        spec = scene.get("world") or {}
        names = spec.get("panels", 6)
        if isinstance(names, int):
            names = [chr(ord("a") + i) for i in range(max(1, min(26, names)))]
        names = [str(n) for n in names] or ["a"]
        columns = max(1, int(spec.get("columns", math.ceil(math.sqrt(len(names))))))
        rows = math.ceil(len(names) / columns)
        W, H = int(size[0]), int(size[1])
        gap = round(0.16 * min(W, H))
        margin = max(W, H)
        safe = core.safe_box((W, H))
        self.order = names
        self.frames: dict[str, Box] = {}
        self.panels: dict[str, Box] = {}
        for i, name in enumerate(names):
            c, r = i % columns, i // columns
            x, y = margin + c * (W + gap), margin + r * (H + gap)
            self.frames[name] = Box(x, y, x + W, y + H)
            self.panels[name] = Box(x + safe.x0, y + safe.y0, x + safe.x1, y + safe.y1)
        self.page = Box(margin, margin, margin + columns * W + (columns - 1) * gap, margin + rows * H + (rows - 1) * gap)
        self.gap = gap
        self.columns, self.rows = columns, rows
        views: dict[str, Any] = {name: {"box": list(box)} for name, box in self.panels.items()}
        views["page"] = {"box": list(self.page.inset(-gap * 0.7))}
        places = {name: (box.cx, box.cy) for name, box in self.panels.items()}
        places["page"] = (self.page.cx, self.page.cy)
        super().__init__(int(self.page.x1 + margin), int(self.page.y1 + margin), frame=(W, H), background=PALETTE["paper"], views=views, places=places)
        self._marks = self._page_marks()

    def home(self) -> View:
        """The first panel, filling the safe area."""
        return self.view(self.order[0])

    def _page_marks(self) -> list[tuple[Box, str, float]]:
        """Everything printed on the page besides the dots, as world rectangles with a role and an opacity: rules, crop marks, the color bar."""
        g, p = self.gap, self.page
        hair = 2.0
        out: list[tuple[Box, str, float]] = []
        outer = p.inset(-g / 2)
        for c in range(1, self.columns):
            x = p.x0 + c * (self.frame[0] + g) - g / 2
            out.append((Box(x - hair / 2, outer.y0, x + hair / 2, outer.y1), "faint", 1.0))
        for r in range(1, self.rows):
            y = p.y0 + r * (self.frame[1] + g) - g / 2
            out.append((Box(outer.x0, y - hair / 2, outer.x1, y + hair / 2), "faint", 1.0))
        rule = 3.0
        out += [
            (Box(outer.x0, outer.y0 - rule, outer.x1, outer.y0), "muted", 1.0),
            (Box(outer.x0, outer.y1, outer.x1, outer.y1 + rule), "muted", 1.0),
            (Box(outer.x0 - rule, outer.y0, outer.x0, outer.y1), "muted", 1.0),
            (Box(outer.x1, outer.y0, outer.x1 + rule, outer.y1), "muted", 1.0),
        ]
        off, length = g * 0.12, g * 0.26
        for fr in self.frames.values():
            for cx, cy, sx, sy in ((fr.x0, fr.y0, -1, -1), (fr.x1, fr.y0, 1, -1), (fr.x0, fr.y1, -1, 1), (fr.x1, fr.y1, 1, 1)):
                hx0, hx1 = sorted((cx + sx * off, cx + sx * (off + length)))
                vy0, vy1 = sorted((cy + sy * off, cy + sy * (off + length)))
                out.append((Box(hx0, cy - hair / 2, hx1, cy + hair / 2), "soft", 0.7))
                out.append((Box(cx - hair / 2, vy0, cx + hair / 2, vy1), "soft", 0.7))
        cell = g * 0.34
        x, y = outer.x0, outer.y0 - g * 0.32 - cell
        for role in ("ink", "soft", "muted", "faint", "accent"):
            out.append((Box(x, y, x + cell, y + cell), role, 1.0))
            x += cell * 1.15
        return out

    def draw(self, canvas: np.ndarray, view: View, f: int) -> None:
        """The paper, its dot grid, and the page's rules and marks as `view` sees them."""
        canvas[...] = self.background
        self._dots(canvas, view)
        for box, role, opacity in self._marks:
            x0, y0 = cam.to_screen(view, (box.x0, box.y0), self.frame)
            x1, y1 = cam.to_screen(view, (box.x1, box.y1), self.frame)
            # A hairline never thins below a pixel, whatever the zoom
            if x1 - x0 < 1:
                x0, x1 = (x0 + x1) / 2 - 0.5, (x0 + x1) / 2 + 0.5
            if y1 - y0 < 1:
                y0, y1 = (y0 + y1) / 2 - 0.5, (y0 + y1) / 2 + 0.5
            _fill_rect(canvas, x0, y0, x1, y1, PALETTE[role], opacity)

    def _dots(self, canvas: np.ndarray, view: View) -> None:
        """A faint dot every `DOT` world pixels, fading out where the camera is far enough that they would turn to a tint."""
        z = view.zoom
        pitch = self.DOT * z
        if pitch < 12:
            return
        alpha = 0.5 * core.clamp01((pitch - 12) / 10)
        radius = max(0.7, 1.5 * min(z, 1.6))
        W, H = self.frame

        def profile(n: int, center: float) -> np.ndarray:
            w = (np.arange(n, dtype=np.float32) + 0.5 - n / 2) / z + center
            d = np.abs(w - np.round(w / self.DOT) * self.DOT) * z
            return np.clip(radius + 0.5 - d, 0, 1)

        px, py = profile(W, view.cx), profile(H, view.cy)
        cols, rows = np.nonzero(px)[0], np.nonzero(py)[0]
        if not len(cols) or not len(rows):
            return
        m = (np.outer(py[rows], px[cols]) * alpha)[..., None]
        idx = np.ix_(rows, cols)
        dot = np.array(PALETTE["muted"], np.float32)
        canvas[idx] = canvas[idx] * (1 - m) + dot * m


def _fill_rect(canvas: np.ndarray, x0: float, y0: float, x1: float, y1: float, color: Color, opacity: float = 1.0) -> None:
    """Paint a screen rectangle, clipped to the canvas, its edge pixels covered in proportion."""
    H, W = canvas.shape[:2]
    ix0, iy0 = max(0, int(math.floor(x0))), max(0, int(math.floor(y0)))
    ix1, iy1 = min(W, int(math.ceil(x1))), min(H, int(math.ceil(y1)))
    if ix0 >= ix1 or iy0 >= iy1:
        return
    cx = np.clip(np.minimum(np.arange(ix0, ix1) + 1, x1) - np.maximum(np.arange(ix0, ix1), x0), 0, 1)
    cy = np.clip(np.minimum(np.arange(iy0, iy1) + 1, y1) - np.maximum(np.arange(iy0, iy1), y0), 0, 1)
    a = (np.outer(cy, cx).astype(np.float32) * opacity)[..., None]
    roi = canvas[iy0:iy1, ix0:ix1]
    roi *= 1 - a
    roi += a * np.array(color, np.float32)


def build_world(scene: dict, size: tuple[int, int]) -> core.World:
    """The page a scene's charts sit on."""
    return ChartPage(scene, size)


# ---------------------------------------------------------------- where a chart is, and how its parts are laid


def chart_box(ctx: Ctx, el: Element) -> Box:
    """A chart's box in world pixels: its panel's content box (or `box`, or `w` by `h` round its `place`), cut to its `area`.

    `area` is `full`, `top`, `bottom`, `upper` (the top 40%), `lower` (the
    rest), `left`, `right`, or `[x0, y0, x1, y1]` as fractions of the box
    (`area_fractions`).
    """

    def make() -> Box:
        world = ctx.world
        panels = getattr(world, "panels", {})
        place = el.get("place")
        for _ in range(8):
            if isinstance(place, str) and place not in panels and ctx.scene.element(place) is not None:
                place = ctx.scene.element(place).get("place")
            else:
                break
        if el.get("box") is not None:
            base = Box(*(float(v) for v in el.get("box")))
        elif isinstance(place, str) and place in panels:
            base = panels[place]
        else:
            default = next(iter(panels.values())) if panels else ctx.safe
            if place is None:
                cx, cy = default.cx, default.cy
            else:
                cx, cy = ctx.place(place)
            w, h = float(el.get("w", default.w)), float(el.get("h", default.h))
            base = Box(cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2)
        gap = 24.0
        fx0, fy0, fx1, fy1 = area_fractions(el.get("area", "full"))
        box = Box(base.x0 + base.w * fx0, base.y0 + base.h * fy0, base.x0 + base.w * fx1, base.y0 + base.h * fy1)
        if fy0 > 0:
            box = Box(box.x0, box.y0 + gap / 2, box.x1, box.y1)
        if fy1 < 1:
            box = Box(box.x0, box.y0, box.x1, box.y1 - gap / 2)
        if fx0 > 0:
            box = Box(box.x0 + gap / 2, box.y0, box.x1, box.y1)
        if fx1 < 1:
            box = Box(box.x0, box.y0, box.x1 - gap / 2, box.y1)
        return box.inset(INSET)

    return ctx.piece(("chart-box", el.id, ctx.size), make)


class Plot:
    """A chart's box on screen this frame, and the one way its parts are laid there.

    Parts are placed in the box's own pixels (`0..w`, `0..h` at zoom 1),
    which the camera, the element's `scale`, `dx` and `dy`, and its leaving
    carry to the screen. Each part boils on its own key, so a chart looks
    laid by hand piece by piece while its axes stay level.
    """

    def __init__(self, ctx: Ctx, el: Element, box: Box):
        self.ctx, self.el, self.box = ctx, el, box
        s_out, o_out, dy_out = ctx.leaving(el)
        self.k = ctx.scale_of(el) * s_out
        self.opacity = o_out * float(el.get("opacity", 1.0))
        cx, cy = ctx.to_screen((box.cx, box.cy))
        self.cx = cx + float(el.get("dx", 0))
        self.cy = cy + float(el.get("dy", 0)) + dy_out
        self.w, self.h = box.w, box.h

    def pt(self, x: float, y: float) -> tuple[float, float]:
        """A point of the box as screen pixels."""
        return self.cx + (x - self.w / 2) * self.k, self.cy + (y - self.h / 2) * self.k

    def pts(self, points: Any) -> np.ndarray:
        """Points of the box as screen pixels."""
        p = core.as_path(points)
        return np.column_stack([self.cx + (p[:, 0] - self.w / 2) * self.k, self.cy + (p[:, 1] - self.h / 2) * self.k])

    def on_screen(self) -> bool:
        """Whether any of the box shows this frame."""
        if self.opacity <= 0 or self.k <= 0:
            return False
        x0, y0 = self.pt(-60, -60)
        x1, y1 = self.pt(self.w + 60, self.h + 60)
        return x1 > 0 and y1 > 0 and x0 < self.ctx.W and y0 < self.ctx.H

    def lay(
        self,
        piece: np.ndarray | None,
        x: float,
        y: float,
        *,
        anchor: tuple[float, float] = (0.5, 0.5),
        key: Any = 0,
        age: float | None = None,
        arrive: str = "slap",
        scale: float = 1.0,
        opacity: float = 1.0,
        boil: float = 1.0,
        turn: float = 1.0,
        text: bool = True,
        mode: str = "normal",
    ) -> Box | None:
        """Lay a piece with its anchor at a point of the box: `age` frames into its arrival (`slap`, `pop`, `fade`, or `none`), boiling on `key`."""
        if piece is None or piece.shape[0] == 0 or piece.shape[1] == 0:
            return None
        s = 1.0
        if age is not None:
            if age < 0:
                return None
            if arrive == "slap":
                s = core.slap(age)
            elif arrive == "pop":
                s = core.pop(age)
            elif arrive == "fade":
                opacity *= core.clamp01((age + 1) / 5)
        ctx = self.ctx
        bx = by = ba = 0.0
        if boil > 0:
            amp, spin = ctx.style.boil
            # A wide piece turned visibly tips its ends: only small pieces turn
            reach = piece.shape[1] * self.k * scale
            spin *= turn * min(1.0, 220.0 / max(1.0, reach))
            bx, by, ba = core.boil(core.seed_of(self.el.seed, key), ctx.ft, amp * boil, spin)
        sx, sy = self.pt(x, y)
        box = core.composite(ctx.canvas, piece, sx + bx, sy + by, angle=ba, scale=self.k * scale * s, opacity=self.opacity * opacity, anchor=anchor, mode=mode)
        if text:
            ctx.mark(self.el, box, True)
        return box

    def ink(self, paths: Any, color: Color, weight: float, *, reveal: float = 1.0, dashed: tuple[float, float] | None = None, key: Any = 0, opacity: float = 1.0, wobble: float = 0.8) -> Box | None:
        """Ink along paths of the box, revealed to a fraction of their length, its weight scaled with the box."""
        if reveal <= 0:
            return None
        if isinstance(paths, np.ndarray) and paths.ndim == 2:
            paths = [paths]
        screen = [self.pts(p) for p in paths]
        if dashed and dashed[0] * self.k < 3:
            # Dashes too small to draw read as a lighter line from afar
            dashed, opacity = None, opacity * 0.5
        return core.ink(
            self.ctx.canvas,
            screen,
            color,
            max(1.2, weight * self.k),
            reveal=reveal,
            seed=(self.el.seed, key),
            variant=self.ctx.variant,
            wobble=wobble * min(1.0, self.k),
            dashed=(dashed[0] * self.k, dashed[1] * self.k) if dashed else None,
            opacity=self.opacity * opacity,
        )

    def fill(self, points: Any, color: Color, opacity: float = 1.0) -> Box | None:
        """Fill a polygon of the box."""
        return core.fill_polygon(self.ctx.canvas, self.pts(points), color, self.opacity * opacity)


# ---------------------------------------------------------------- type


@lru_cache(maxsize=64)
def cap_height(role: str, size: int) -> float:
    """How tall a face's figures stand above the baseline at a size."""
    left, top, right, bottom = core.font(role, size).getbbox("8", anchor="ls")
    return float(-top)


@lru_cache(maxsize=64)
def figure_cell(role: str, size: int) -> float:
    """The width every digit takes, so a counting number does not shuffle sideways."""
    return max(core.text_width(d, role, size) for d in "0123456789")


def figure_width(text: str, role: str, size: int) -> float:
    """A number's width set with tabular digits."""
    cell = figure_cell(role, size)
    return sum(cell if ch.isdigit() else core.text_width(ch, role, size) for ch in text)


def glyph(ctx: Ctx, role: str, size: int, ch: str, color: Color) -> np.ndarray:
    """One character as a piece, kept for every element that sets it."""
    return ctx.piece(("glyph", role, size, ch, color), lambda: core.text_piece(ch, role, size, color))


FIGURE_MARGIN = 4
"""Transparent px round a set number, room for a glyph's piece reaching past its tabular cell."""


def figure_piece(ctx: Ctx, text: str, role: str, size: int, color: Color) -> tuple[np.ndarray, int]:
    """A number set with tabular digits as one cached piece, its cells starting `FIGURE_MARGIN` px in, and how many px of the line above its ink were cut.

    Each character is a cached glyph centered in its cell, so a counting
    number keeps its digits in place; the glyphs are merged into one piece
    so the number costs one composite a frame however many digits it has.
    The piece is cut to its ink, a pixel round, rather than the face's line
    height: a figure's box is then what it covers, so the rows of a race or
    a legend, a pitch apart, never share a box with the row below.
    """

    def make() -> tuple[np.ndarray, int]:
        cell = figure_cell(role, size)
        glyphs = [(ch, cell if ch.isdigit() else core.text_width(ch, role, size)) for ch in text]
        total = sum(w for _, w in glyphs)
        height = glyph(ctx, role, size, "0", color).shape[0]
        alpha = np.zeros((height, int(math.ceil(total)) + 2 * FIGURE_MARGIN), np.uint8)
        cx = float(FIGURE_MARGIN)
        for ch, w in glyphs:
            if ch != " ":
                g = glyph(ctx, role, size, ch, color)[..., 3]
                x0 = max(0, int(round(cx + w / 2 - g.shape[1] / 2)))
                x1 = min(alpha.shape[1], x0 + g.shape[1])
                h = min(height, g.shape[0])
                np.maximum(alpha[:h, x0:x1], g[:h, : x1 - x0], out=alpha[:h, x0:x1])
            cx += w
        inked = np.flatnonzero(alpha.any(axis=1))
        top, bottom = (max(0, int(inked[0]) - 1), min(height, int(inked[-1]) + 2)) if inked.size else (0, height)
        return core.rgba(alpha[top:bottom], color), top

    return ctx.piece(("figure", role, size, text, color), make)


def lay_figure(
    plot: Plot,
    text: str,
    role: str,
    size: int,
    color: Color,
    x: float,
    y: float,
    *,
    align: float = 0.0,
    key: Any = "figure",
    age: float | None = None,
    arrive: str = "slap",
    opacity: float = 1.0,
) -> None:
    """A number set with tabular digits, its figures centered on `y` and `align` (0 left, 1 right) of it at `x`, landing and boiling as one piece."""
    if not text:
        return
    s = 1.0
    if age is not None:
        if age < 0:
            return
        s = core.slap(age) if arrive == "slap" else core.pop(age) if arrive == "pop" else 1.0
    piece, cut = figure_piece(plot.ctx, text, role, size, color)
    ascent, _ = core.line_metrics(role, size)
    cap = cap_height(role, size)
    total = figure_width(text, role, size)
    anchor = ((FIGURE_MARGIN + total * align) / piece.shape[1], (2 + ascent - cap / 2 - cut) / piece.shape[0])
    plot.lay(piece, x, y, anchor=anchor, key=key, scale=s, opacity=opacity, turn=0.0)


def text_lines_piece(ctx: Ctx, key: Any, lines: Sequence[str], role: str, size: int, color: Color, align: str = "left", leading: float = 1.15) -> np.ndarray:
    """Lines of text as one cached piece."""
    return ctx.piece(("lines", key, tuple(lines), role, size, color, align), lambda: core.text_piece(list(lines), role, size, color, align=align, leading=leading))


# ---------------------------------------------------------------- the chrome every chart shares


SHRINK = 0.75
"""The least a deck, a source, or a column's label is shrunk to, as a share of its size, before words past its lines are cut."""


def fitted_lines(text: str, role: str, width: float, most: int, largest: int) -> tuple[int, list[str], str]:
    """`text` wrapped to `width` in at most `most` lines, at the largest size from `largest` down to `largest` x `SHRINK` it fits.

    Returns the size, the lines, and the words cut: none unless the text
    takes more than `most` lines even at the smallest size, where the lines
    past them are dropped and `chart_problems` names them.
    """
    smallest = int(largest * SHRINK)
    for size in range(largest, smallest - 1, -1):
        lines = core.wrap(text, role, size, width)
        if len(lines) <= most:
            return size, lines, ""
    return smallest, lines[:most], " ".join(lines[most:])


def chrome(ctx: Ctx, el: Element, box: Box, *, footer: bool = True) -> dict[str, Any]:
    """Where a chart's kicker, title, deck, body, and footer go in its box, made once.

    The header stacks down from the top (kicker, title, deck), the footer
    (a rule and the source) sits at the bottom, and the body is what is left
    between them. A title is fitted to at most three lines, a deck to three
    and a source to two (`fitted_lines`); `cut` lists `(field, words)` for
    any words that did not fit even so.
    """

    def make() -> dict[str, Any]:
        s = sizes(ctx)
        w = box.w
        y = 0.0
        out: dict[str, Any] = {"kicker": None, "title": [], "deck": [], "source": [], "rule": None, "cut": []}
        if el.get("kicker"):
            text = str(el.get("kicker")).upper()
            out["kicker"] = (text, y)
            y += core.line_metrics(LABEL, s["kicker"])[0] + core.line_metrics(LABEL, s["kicker"])[1] + 14
        if el.get("title"):
            size, lines = core.fit_text(str(el.get("title")), TITLE, w, s["title"] * (1.1 * 2 + 1.0), largest=s["title"], smallest=int(s["title"] * 0.62), leading=1.1)
            ascent, descent = core.line_metrics(TITLE, size)
            out["title_size"] = size
            for line in lines:
                out["title"].append((line, y))
                y += size * 1.1
            y += ascent + descent - size * 1.1 + 12
        if el.get("deck"):
            size, lines, cut = fitted_lines(str(el.get("deck")), DECK, w, 3, s["deck"])
            out["deck_size"] = size
            if cut:
                out["cut"].append(("deck", cut))
            ascent, descent = core.line_metrics(DECK, size)
            for line in lines:
                out["deck"].append((line, y))
                y += size * 1.12
            y += ascent + descent - size * 1.12 + 4
        top = y + (26 if ctx.vertical else 18) if y > 0 else 0.0
        bottom = box.h
        if footer:
            size, lines, cut = fitted_lines(source_text(el), TICK, w, 2, s["source"])
            out["source_size"] = size
            if cut:
                out["cut"].append(("source", cut))
            ascent, descent = core.line_metrics(TICK, size)
            height = (len(lines) - 1) * size * 1.15 + ascent + descent + 4
            y0 = box.h - height
            out["source"] = [(line, y0 + i * size * 1.15) for i, line in enumerate(lines)]
            out["rule"] = y0 - 14
            bottom = y0 - (34 if ctx.vertical else 24)
        out["body"] = Box(0.0, top, w, bottom)
        return out

    return ctx.piece(("chrome", el.id, ctx.size), make)


def typed_lines(ctx: Ctx, plot: Plot, el: Element, key: str, lines: Sequence[tuple[str, float]], role: str, size: int, color: Color, start: float, per_letter: float) -> float:
    """Lines typed letter by letter from `start`, laid top left; returns the frame the last letter lands."""
    shown = int((ctx.ft - start) / per_letter) + 1 if ctx.ft >= start else 0
    for i, (line, y) in enumerate(lines):
        if shown <= 0:
            break
        part = line[: min(len(line), shown)].rstrip()
        shown -= len(line) + 1
        if not part:
            continue
        piece = ctx.piece(("typed", el.id, key, i, part, size, color), lambda part=part: core.text_piece(part, role, size, color))
        plot.lay(piece, -2, y - 2, anchor=(0, 0), key=(key, i))
    return start + per_letter * sum(len(line) + 1 for line, _ in lines)


def draw_chrome(ctx: Ctx, plot: Plot, el: Element, lay: dict[str, Any], source_at: float | None = None) -> None:
    """The kicker slapped on, the title and deck typed, and the footer's rule drawn and its source typed."""
    s = sizes(ctx)
    age = ctx.ft - el.at
    if lay["kicker"] is not None:
        text, y = lay["kicker"]
        size = s["kicker"]
        piece = ctx.piece(("kicker", el.id, size), lambda: core.text_piece(text, LABEL, size, ctx.color("accent"), tracking=size * 0.12))
        plot.lay(piece, -2, y - 2, anchor=(0, 0), key="kicker", age=age)
    done = el.at + 2
    if lay["title"]:
        done = typed_lines(ctx, plot, el, "title", lay["title"], TITLE, lay["title_size"], ctx.color("ink"), el.at + 2, 0.5)
    if lay["deck"]:
        typed_lines(ctx, plot, el, "deck", lay["deck"], DECK, lay["deck_size"], ctx.color("soft"), done - 4, 0.35)
    if lay["rule"] is not None:
        start = el.at + 6 if source_at is None else source_at
        reveal = core.clamp01((ctx.ft - start + 1) / 12)
        plot.ink(np.array([[0, lay["rule"]], [plot.w, lay["rule"]]]), ctx.color("muted"), 2, reveal=reveal, key="rule", wobble=0.3)
        typed_lines(ctx, plot, el, "source", lay["source"], TICK, lay["source_size"], ctx.color("soft"), start + 4, 0.3)


def begin(ctx: Ctx, el: Element, *, footer: bool = True) -> tuple[Plot, dict[str, Any]] | None:
    """A chart's plot and chrome this frame, or nothing where it is off screen."""
    box = chart_box(ctx, el)
    plot = Plot(ctx, el, box)
    if not plot.on_screen():
        return None
    return plot, chrome(ctx, el, box, footer=footer)


def paint_bar(ctx: Ctx, key: Any, w: float, h: float, color: Color) -> np.ndarray:
    """A bar as printed ink: a block with edges a hair off true and a faint streak along it, made once."""
    return ctx.piece(("bar", key, int(w), int(h), color), lambda: core.paint_block(max(2, int(w)), max(2, int(h)), color, seed=key, rough=1.3, streaks=0.07))


BAR_MARGIN = int(1.3 * 2) + 2
"""The transparent margin `core.paint_block` leaves round a bar at the roughness `paint_bar` uses."""


def lay_bar(plot: Plot, piece: np.ndarray, x: float, y: float, length: float, *, columns: bool, key: Any, opacity: float = 1.0) -> None:
    """Lay `length` pixels of a bar piece from its base at `(x, y)`: rightward from the middle of its left end, or upward from the middle of its foot, and the other way where `length` is negative."""
    m = BAR_MARGIN
    cut = int(round(abs(length)))
    if cut < 1:
        return
    h, w = piece.shape[:2]
    if columns:
        part = piece[max(0, h - (m + cut)) :, :] if length > 0 else piece[: m + cut, :]
        anchor = (0.5, 1 - m / part.shape[0] if length > 0 else m / part.shape[0])
    else:
        part = piece[:, : m + cut] if length > 0 else piece[:, max(0, w - (m + cut)) :]
        anchor = (m / part.shape[1] if length > 0 else 1 - m / part.shape[1], 0.5)
    plot.lay(part, x, y, anchor=anchor, key=key, turn=0.0, boil=0.6, text=False, opacity=opacity)


# ---------------------------------------------------------------- bars


def _bars_layout(ctx: Ctx, el: Element, body: Box) -> dict[str, Any]:
    """Where each bar, label, and value of a `bars` goes: rows in a vertical frame, columns in a horizontal one, unless `orient` says.

    Bars stand on a zero axis placed so the scale runs from the least value
    (or zero) to `max` (or the largest value, or zero): a negative bar runs
    left of it, or down from it, with its figure past its end, so room for
    figures is kept on that side only where a value is negative. Each
    `length` is signed. A column's label wraps to at most two lines, every
    label at the one size the longest needs (`SHRINK` at the least), and
    `cut` lists `(field, words)` for the words that did not fit even so.
    """
    s = sizes(ctx)
    items = data_items(el)
    n = len(items)
    style = number_format(el)
    values = [it["value"] for it in items]
    lo = min(0.0, *values)
    span = max(float(el.get("max") or max(0.0, *values)) - lo, 1e-9)
    orient = str(el.get("orient", "auto"))
    columns = orient == "columns" or (orient == "auto" and not ctx.vertical)
    value_size = s["value"]
    label_size = s["label"]
    widest = max(figure_width(fmt(v, style), FIGURE, value_size) for v in values)
    out: dict[str, Any] = {"columns": columns, "items": items, "style": style, "value_size": value_size, "label_size": label_size, "cut": []}
    if not columns:
        pitch = min(body.h / n, 240.0)
        la, ld = core.line_metrics(LABEL, label_size)
        thick = max(10.0, min(96.0, pitch * 0.78 - la - ld - 8))
        block = la + ld + 8 + thick
        top = body.y0 + (body.h - pitch * n) / 2
        left = max((figure_width(fmt(v, style), FIGURE, value_size) + 22 for v in values if v < 0), default=0.0)
        length = max(40.0, body.w - widest - 22 - left)
        zero = body.x0 + left - lo / span * length
        rows = []
        for i, it in enumerate(items):
            y0 = top + i * pitch + (pitch - block) / 2
            rows.append({"label_y": y0, "bar_y": y0 + la + ld + 8 + thick / 2, "length": it["value"] / span * length})
        out.update(rows=rows, thick=thick, x0=zero, base=(zero, top + (pitch - block) / 2 + la + ld, top + pitch * n - (pitch - block) / 2))
    else:
        pitch = body.w / n
        width = max(14.0, min(150.0, pitch * 0.58))
        smallest = int(label_size * SHRINK)
        label_size = next((z for z in range(label_size, smallest, -1) if all(len(core.wrap(it["label"], LABEL, z, pitch * 0.92)) <= 2 for it in items)), smallest)
        wrapped = [core.wrap(it["label"], LABEL, label_size, pitch * 0.92) for it in items]
        out["cut"] = [(f"data[{i}].label", " ".join(w[2:])) for i, w in enumerate(wrapped) if len(w) > 2]
        wrapped = [w[:2] for w in wrapped]
        lines = max(len(w) for w in wrapped)
        la, ld = core.line_metrics(LABEL, label_size)
        label_h = (lines - 1) * label_size * 1.1 + la + ld
        base_y = body.y1 - label_h - 16
        figure_room = cap_height(FIGURE, value_size) + 26
        below = figure_room if lo < 0 else 0.0
        height = max(40.0, base_y - body.y0 - figure_room - below)
        zero = base_y - below + lo / span * height
        cols = []
        for i, it in enumerate(items):
            cols.append({"x": body.x0 + pitch * (i + 0.5), "lines": wrapped[i], "length": it["value"] / span * height})
        out.update(cols=cols, width=width, base_y=zero, label_y=base_y, label_size=label_size)
    return out


@tolerant
def _bars_events(el: Element, scene: Any) -> list[SoundEvent]:
    grow = int(el.get("grow", 14))
    return [SoundEvent("slap", el.at)] + [SoundEvent("slide", f, grow, 0.55) for f in bar_starts(el, scene)]


@tolerant
def _bars_busy(el: Element, scene: Any) -> list[tuple[int, int]]:
    grow = int(el.get("grow", 14))
    return [(el.at, el.at + 14)] + [(f, f + grow + 2) for f in bar_starts(el, scene)]


@kind(arrive="none", sound="slap", fixed=False, text=True, required=("data", "source"), events=_bars_events, busy=_bars_busy)
def bars(ctx: Ctx, el: Element) -> None:
    """Bars that grow on their cues, each value counting up at its end; the highlighted bar in the accent and the others muted.

    Fields:
    - `data`: a list of `{"label", "value", "at"}` (or `[label, value]`);
      a bar with no `at` starts `stagger` frames after the one before it.
    - `source` (required): who published the numbers, and when.
    - `highlight`: a label (or index, or a list of them) drawn in the
      accent, the rest muted; with none, every bar is ink.
    - `title`, `kicker`, `deck`: the chart's heading.
    - `orient`: `auto` (rows in a vertical frame, columns in a horizontal
      one), `rows`, or `columns`.
    - `max`: the value a full-length bar stands for (the largest value).
    - `grow` (frames a bar takes, 14), `stagger` (4), `delay` (frames from
      `at` to the first bar, 8).
    - `decimals`, `prefix`, `suffix`, `separator` (","), `point` ("."),
      `compact` (true writes 1.2M): how the values are written.
    - `place` (a panel's name, or `[x, y]` with `w` and `h`), `area`
      (`full`, `top`, `bottom`, `upper`, `lower`, `left`, `right`, or
      fractions `[x0, y0, x1, y1]`), `box` (world px), `dx`, `dy`, `scale`.
    Values start at zero; a negative value draws no bar.
    Example: `{"id": "pop", "kind": "bars", "at": {"word": "largest", "off": -6}, "until": "end", "place": "b",
    "title": "The most people", "source": "UN World Population Prospects 2024", "suffix": "M", "highlight": "India",
    "data": [{"label": "India", "value": 1438}, {"label": "China", "value": 1423}, {"label": "United States", "value": 344}]}`
    """
    begun = begin(ctx, el)
    if begun is None:
        return
    plot, lay = begun
    body = lay["body"]
    bl = ctx.piece(("bars-layout", el.id, ctx.size), lambda: _bars_layout(ctx, el, body))
    starts = ctx.piece(("bars-starts", el.id), lambda: bar_starts(el, ctx.scene))
    draw_chrome(ctx, plot, el, lay, source_at=min(starts) + 4)
    grow = float(el.get("grow", 14))
    items = bl["items"]
    any_highlight = any(highlighted(el, it, i) for i, it in enumerate(items))
    ink, accent, muted = ctx.color("ink"), ctx.color("accent"), ctx.color("muted")
    axis_reveal = core.clamp01((ctx.ft - min(starts) + 5) / 10)
    if bl["columns"]:
        zero_y = bl["base_y"]
        plot.ink(np.array([[body.x0, zero_y], [body.x1, zero_y]]), ink, 3, reveal=axis_reveal, key="axis", wobble=0.4)
    else:
        x0, y0, y1 = bl["base"]
        plot.ink(np.array([[x0, y0 - 6], [x0, y1 + 6]]), ink, 3, reveal=axis_reveal, key="axis", wobble=0.4)
    for i, it in enumerate(items):
        start = starts[i]
        age = ctx.ft - start
        if age < 0:
            continue
        hot = highlighted(el, it, i)
        color = accent if hot else (muted if any_highlight else ink)
        p = growth(ctx.ft, start, grow)
        # A value shows once its bar does, so no bar end reads 0 that is not the data
        text = fmt(counting(it["value"], p, bl["style"]), bl["style"]) if p > 0 else ""
        # A negative bar runs the other way from the zero axis, its figure past its end on that side
        side = -1.0 if it["value"] < 0 else 1.0
        if bl["columns"]:
            col = bl["cols"][i]
            piece = paint_bar(ctx, (el.seed, i), bl["width"], max(2.0, abs(col["length"])), color)
            lay_bar(plot, piece, col["x"], bl["base_y"] + side, col["length"] * p, columns=True, key=("bar", i))
            end = bl["base_y"] - col["length"] * p
            lay_figure(plot, text, FIGURE, bl["value_size"], accent if hot else ink, col["x"], end - side * (14 + cap_height(FIGURE, bl["value_size"]) / 2), align=0.5, key=("value", i))
            label = text_lines_piece(ctx, (el.id, "label", i), col["lines"], LABEL, bl["label_size"], ink, align="center", leading=1.1)
            plot.lay(label, col["x"], bl["label_y"] + 12, anchor=(0.5, 0), key=("label", i), age=age)
        else:
            row = bl["rows"][i]
            piece = paint_bar(ctx, (el.seed, i), max(2.0, abs(row["length"])), bl["thick"], color)
            lay_bar(plot, piece, bl["x0"] + side, row["bar_y"], row["length"] * p, columns=False, key=("bar", i))
            end = bl["x0"] + row["length"] * p
            lay_figure(plot, text, FIGURE, bl["value_size"], accent if hot else ink, end + side * 14, row["bar_y"], align=0.0 if side > 0 else 1.0, key=("value", i))
            size = bl["label_size"]
            label = ctx.piece(("bars-label", el.id, i, size), lambda it=it, size=size: core.text_piece(it["label"], LABEL, size, ink))
            plot.lay(label, bl["x0"] + side * 12, row["label_y"], anchor=(0 if side > 0 else 1, 0), key=("label", i), age=age)


# ---------------------------------------------------------------- line


LINE_X = "a line's x is a number (a year, or 1 to 12 for months), and `x_labels` writes words under the axis, such as [[1, \"Jan\"], [12, \"Dec\"]]"
"""What a line's x must be, said wherever one is not."""


def line_points(el: Element) -> list[tuple[float, float]]:
    """A line's points as `(x, y)` sorted by `x`, from `points` (`[x, y]` pairs or `{"x", "y"}`); raises ValueError naming the point at fault."""
    points = el.get("points")
    if not isinstance(points, list):
        raise ValueError("points: not a list; a line needs at least two [x, y] points")
    out = []
    for i, p in enumerate(points):
        if isinstance(p, dict):
            x, y = p.get("x"), p.get("y")
        elif isinstance(p, (list, tuple)) and len(p) >= 2:
            x, y = p[0], p[1]
        else:
            raise ValueError(f'points[{i}]: not [x, y] or {{"x", "y"}}')
        try:
            x = numeric(x, "x")
        except ValueError:
            raise ValueError(f"points[{i}]: x {x!r} is not a number; {LINE_X}") from None
        out.append((x, numeric(y, f"points[{i}].y")))
    if len(out) < 2:
        raise ValueError("points: a line needs at least two")
    return sorted(out)


def x_ticks(el: Element, style: dict[str, Any]) -> list[tuple[float, str]] | None:
    """A line's `x_labels` as `(x, words)`: each a number written in the x format, or an `[x, "words"]` pair; None when it has none."""
    labels = el.get("x_labels")
    if labels is None:
        return None
    if not isinstance(labels, list):
        raise ValueError(f"x_labels: not a list; {LINE_X}")
    out = []
    for i, label in enumerate(labels):
        if isinstance(label, (list, tuple)) and len(label) == 2:
            out.append((numeric(label[0], f"x_labels[{i}]"), str(label[1])))
        else:
            x = numeric(label, f"x_labels[{i}]")
            out.append((x, fmt(x, style)))
    return out


def value_at(points: Sequence[tuple[float, float]], x: float) -> float:
    """A line's value at `x`, straight between its points."""
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    return float(np.interp(x, xs, ys))


def _line_span(el: Element, scene: Any) -> tuple[int, int]:
    start = el.at + int(el.get("delay", 10))
    end = scene.cue(el.get("end")) if el.get("end") is not None else start + 45
    return start, max(start + 2, end)


def _line_layout(ctx: Ctx, el: Element, body: Box) -> dict[str, Any]:
    """A line chart's scales, gridlines, and axis labels."""
    s = sizes(ctx)
    pts = line_points(el)
    xs, ys = [p[0] for p in pts], [p[1] for p in pts]
    style = number_format(el)
    y_min = float(el.get("y_min", min(0.0, min(ys))))
    ticks = nice_ticks(y_min, float(el.get("y_max", max(ys))), int(el.get("ticks", 4)))
    y_min, y_max = ticks[0], ticks[-1]
    head = s["value"] * 0.82
    top = body.y0 + head + 34
    xa, xd = core.line_metrics(TICK, s["tick"])
    bottom = body.y1 - (xa + xd) - 18
    left, right = body.x0, body.x1 - 6
    x0, x1 = xs[0], xs[-1]
    x_style = number_format(el.get("x_format") or {}, separator=str((el.get("x_format") or {}).get("separator", "")))
    named = x_ticks(el, x_style)
    if named is None:
        named = [(t, fmt(t, x_style)) for t in nice_ticks(x0, x1, 5) if x0 - 1e-9 <= t <= x1 + 1e-9]
    return {
        "points": pts,
        "style": style,
        "ticks": ticks,
        "x_ticks": named,
        "rect": Box(left, top, right, bottom),
        "x": (x0, x1),
        "y": (y_min, y_max),
        "head_size": int(head),
    }


def _line_maps(ll: dict[str, Any]) -> tuple[Any, Any]:
    r = ll["rect"]
    x0, x1 = ll["x"]
    y0, y1 = ll["y"]

    def X(x: float) -> float:
        return r.x0 + (x - x0) / max(1e-9, x1 - x0) * r.w

    def Y(y: float) -> float:
        return r.y1 - (y - y0) / max(1e-9, y1 - y0) * r.h

    return X, Y


def head_x(el: Element, scene: Any, f: float) -> float:
    """Where along x a line's head is at frame `f`: the first point before it starts, the last once it lands."""
    pts = line_points(el)
    start, end = _line_span(el, scene)
    t = core.smoothstep(core.progress(f, start, end - start))
    return pts[0][0] + (pts[-1][0] - pts[0][0]) * t


def _reach_frame(el: Element, scene: Any, x: float) -> int:
    """The first frame the line's head reaches `x`."""
    start, end = _line_span(el, scene)
    for f in range(start, end + 1):
        if head_x(el, scene, f) >= x - 1e-9:
            return f
    return end


def _annotation_frames(el: Element, scene: Any) -> list[int]:
    out = []
    for note in el.get("annotations") or []:
        out.append(scene.cue(note["at"]) if note.get("at") is not None else _reach_frame(el, scene, float(note.get("x", 0))))
    return out


@tolerant
def _line_events(el: Element, scene: Any) -> list[SoundEvent]:
    start, end = _line_span(el, scene)
    return [SoundEvent("slap", el.at), SoundEvent("marker", start, end - start, 0.6)] + [SoundEvent("pop", f, 0, 0.6) for f in _annotation_frames(el, scene)]


@tolerant
def _line_busy(el: Element, scene: Any) -> list[tuple[int, int]]:
    start, end = _line_span(el, scene)
    return [(el.at, end + 6)] + [(f, f + 16) for f in _annotation_frames(el, scene)]


def head_tag(ctx: Ctx, text: str, size: int) -> np.ndarray:
    """The value at a line's head: paper figures on a small ink tag."""

    def make() -> np.ndarray:
        tp = core.text_piece(text, FIGURE, size, ctx.color("paper"))
        cap = cap_height(FIGURE, size)
        ascent, _ = core.line_metrics(FIGURE, size)
        padx, pady = int(size * 0.32), int(size * 0.2)
        h = int(cap + 2 * pady)
        w = tp.shape[1] + 2 * padx
        mask = Image.new("L", (w * 4, h * 4), 0)
        ImageDraw.Draw(mask).rounded_rectangle([0, 0, w * 4 - 1, h * 4 - 1], radius=int(size * 0.14 * 4), fill=255)
        block = core.rgba(cv2.resize(np.asarray(mask), (w, h), interpolation=cv2.INTER_AREA), ctx.color("ink"))
        return core.over(block, tp, padx, int(pady - (2 + ascent - cap)))

    return ctx.piece(("head-tag", text, size), make)


def dot_piece(ctx: Ctx, radius: float, color: Color, ring: float, ring_color: Color) -> np.ndarray:
    """A round dot with a ring of another color round it."""

    def make() -> np.ndarray:
        r = radius + ring
        n = int(math.ceil(r * 2 + 4))
        k = 4
        img = np.zeros((n * k, n * k), np.uint8)
        inner = np.zeros_like(img)
        c = (int(n * k / 2), int(n * k / 2))
        cv2.circle(img, c, int(r * k), 255, -1, cv2.LINE_AA)
        cv2.circle(inner, c, int(radius * k), 255, -1, cv2.LINE_AA)
        outer = cv2.resize(img, (n, n), interpolation=cv2.INTER_AREA)
        core_ = cv2.resize(inner, (n, n), interpolation=cv2.INTER_AREA)
        return core.over(core.rgba(outer, ring_color), core.rgba(core_, color))

    return ctx.piece(("dot", radius, color, ring, ring_color), make)


@kind(arrive="none", sound="marker", fixed=False, text=True, required=("points", "source"), places=("place",), events=_line_events, busy=_line_busy)
def line(ctx: Ctx, el: Element) -> None:
    """A series drawn along from its first point to its last, a dot and its value riding the head, over light gridlines.

    Fields:
    - `points`: `[[x, y], ...]` (or `{"x", "y"}`), x being years or any
      number, never words; drawn straight between points, in order of x.
    - `source` (required); `title`, `kicker`, `deck`.
    - `end`: the cue the line reaches its last point on (45 frames after
      it starts); `delay`: frames from `at` to the start (10).
    - `y_min` (0, or the lowest value below it), `y_max` (the highest
      value, rounded up to a tick), `ticks` (about how many, 4).
    - `x_labels`: the x values written under the axis (round ones by
      default), each a number or an `[x, "words"]` pair, so months can
      read `[[1, "Jan"], [12, "Dec"]]` over x from 1 to 12; `x_format`:
      how the numbers are written, `decimals`, `prefix`, `suffix`, and
      `separator` (none, so years read 2023).
    - `decimals`, `prefix`, `suffix`, `separator`, `compact`: how the head's
      value and the top tick are written.
    - `fill`: a soft accent fill under the line (true).
    - `annotations`: `[{"x", "text", "at", "rise", "side"}]`: a dot on the
      line at `x`, a leader, and a handwritten note `rise` px above it
      (130; negative puts it below), arriving when the head reaches `x`
      unless `at` says. `side` sets which way the note runs from its
      leader: `left`, `right`, `center`, or `auto` (the default: away
      from where the line climbs, so the note never sits on it); `size`
      sets the note's px.
    - `place`, `area`, `box`, `dx`, `dy`, `scale`: as `bars`.
    Example: `{"id": "co2", "kind": "line", "at": {"word": "since"}, "end": {"word": "today"}, "until": "end", "place": "c",
    "title": "Carbon dioxide in the air", "source": "NOAA Mauna Loa, annual means", "suffix": " ppm",
    "points": [[1960, 317], [1980, 339], [2000, 370], [2023, 421]], "annotations": [{"x": 2000, "text": "370 ppm"}]}`
    """
    begun = begin(ctx, el)
    if begun is None:
        return
    plot, lay = begun
    body = lay["body"]
    ll = ctx.piece(("line-layout", el.id, ctx.size), lambda: _line_layout(ctx, el, body))
    start, end = ctx.piece(("line-span", el.id), lambda: _line_span(el, ctx.scene))
    draw_chrome(ctx, plot, el, lay, source_at=start)
    s = sizes(ctx)
    X, Y = _line_maps(ll)
    r = ll["rect"]
    ink, soft, accent, muted = ctx.color("ink"), ctx.color("soft"), ctx.color("accent"), ctx.color("muted")
    grid = core.clamp01((ctx.ft - el.at - 3) / 12)
    for j, t in enumerate(ll["ticks"]):
        y = Y(t)
        if j == 0:
            plot.ink(np.array([[r.x0, y], [r.x1, y]]), ink, 3, reveal=grid, key=("grid", j), wobble=0.4)
        else:
            plot.ink(np.array([[r.x0, y], [r.x1, y]]), muted, 2, reveal=grid, dashed=(4, 9), key=("grid", j), wobble=0.2)
        label = tick_text(t, ll["style"], unit=j == len(ll["ticks"]) - 1)
        piece = ctx.piece(("tick", el.id, j, label), lambda label=label: core.text_piece(label, TICK, s["tick"], soft))
        plot.lay(piece, r.x0, y - 8, anchor=(0, 1), key=("tick", j), age=ctx.ft - el.at - 6 - j)
    for j, (xv, label) in enumerate(ll["x_ticks"]):
        piece = ctx.piece(("xtick", el.id, j, label), lambda label=label: core.text_piece(label, TICK, s["tick"], soft))
        x = X(xv)
        ax = 0.0 if j == 0 and x - r.x0 < 30 else 1.0 if x > r.x1 - 30 else 0.5
        plot.lay(piece, x, r.y1 + 12, anchor=(ax, 0), key=("xtick", j), age=ctx.ft - el.at - 6 - j)
    if ctx.ft < start:
        return
    pts = ll["points"]
    hx = head_x(el, ctx.scene, ctx.ft)
    shown = [(X(x), Y(y)) for x, y in pts if x < hx]
    hy_value = value_at(pts, hx)
    head = (X(hx), Y(hy_value))
    shown.append(head)
    path = np.array(shown)
    if el.get("fill", True) and len(path) > 1:
        base = Y(ll["y"][0])
        poly = np.vstack([[path[0][0], base], path, [path[-1][0], base]])
        plot.fill(poly, accent, 0.12)
    if len(path) > 1:
        plot.ink(path, accent, 7, key="series", wobble=0.6)
    for j, note in enumerate(el.get("annotations") or []):
        _annotation(ctx, plot, el, j, note, X, Y, pts, r)
    dot = dot_piece(ctx, 11, accent, 5, ctx.color("paper"))
    plot.lay(dot, head[0], head[1], key="head", boil=0.0, text=False)
    tag = head_tag(ctx, fmt(hy_value, ll["style"]), ll["head_size"])
    flip = head[0] + 18 + tag.shape[1] > r.x1 + 6
    plot.lay(tag, head[0] + (-18 if flip else 18), head[1] - 18, anchor=(1.0 if flip else 0.0, 1.0), key="tag", turn=0.0)


def _annotation(ctx: Ctx, plot: Plot, el: Element, j: int, note: dict, X: Any, Y: Any, pts: Sequence[tuple[float, float]], r: Box) -> None:
    """One note on a line: a dot at its x, a leader drawn up (or down) to it, and its words handwritten."""
    frame = ctx.piece(("annotation-frame", el.id, j), lambda: _annotation_frames(el, ctx.scene)[j])
    age = ctx.ft - frame
    if age < 0:
        return
    s = sizes(ctx)
    x = float(note.get("x", pts[0][0]))
    px, py = X(x), Y(value_at(pts, x))
    rise = float(note.get("rise", 130))
    tip = py - rise
    ink = ctx.color("ink")
    plot.ink(np.array([[px, py - math.copysign(16, rise)], [px, tip + math.copysign(8, rise)]]), ink, 2.5, reveal=core.clamp01((age + 1) / 6), key=("leader", j), wobble=0.3)
    plot.lay(dot_piece(ctx, 7, ink, 4, ctx.color("paper")), px, py, key=("adot", j), age=age, arrive="pop", boil=0.0, text=False)
    text = str(note.get("text", ""))
    size = int(note.get("size", s["hand"]))
    width = core.text_width(text, HAND, size)
    # A note sits on the side of its leader away from where the line climbs, unless `side` says
    side = str(note.get("side", "auto"))
    if side == "auto":
        later = value_at(pts, x + (pts[-1][0] - pts[0][0]) * 0.05)
        side = "left" if (later > value_at(pts, x)) == (rise > 0) else "right"
    left = {"left": px - width - 14, "right": px + 14}.get(side, px - width / 2)
    left = min(max(left, r.x0), plot.w - width)
    typed = core.typed(text, age - 3, 0.8)
    if typed:
        piece = ctx.piece(("hand", el.id, j, typed, size), lambda: core.text_piece(typed, HAND, size, ink))
        anchor_y = 0.75 if rise > 0 else 0.25
        plot.lay(piece, left, tip, anchor=(0.0, anchor_y), key=("note", j))


# ---------------------------------------------------------------- donut


def _donut_layout(ctx: Ctx, el: Element, body: Box) -> dict[str, Any]:
    """A donut's center, radius, and legend rows."""
    s = sizes(ctx)
    items = data_items(el)
    n = len(items)
    if ctx.vertical:
        radius = min(body.w * 0.36, body.h * 0.26)
        cx, cy = body.cx, body.y0 + radius * 1.06 + 4
        top, bottom = cy + radius * 1.06 + 40, body.y1
        pitch = min((bottom - top) / n, 84.0)
        legend = Box(body.x0 + body.w * 0.06, top, body.x1 - body.w * 0.06, top + pitch * n)
    else:
        radius = min(body.h * 0.44, body.w * 0.2)
        cx, cy = body.x0 + radius * 1.1 + 20, body.cy
        pitch = min(body.h / n, 84.0)
        left = cx + radius * 1.1 + 90
        legend = Box(left, body.cy - pitch * n / 2, min(body.x1, left + 760), body.cy + pitch * n / 2)
    return {"items": items, "radius": radius, "center": (cx, cy), "legend": legend, "pitch": pitch, "label_size": s["label"], "value_size": int(s["value"] * 0.85)}


def shares(values: Sequence[float], decimals: int) -> list[float]:
    """Each value's share of their sum in percent at `decimals`, rounded by largest remainder so the shares shown add to exactly 100.

    Each share is first rounded down to its last decimal, and the steps
    left over go one each to the shares that lost the most (the earlier
    of two that lost the same), so three equal values read 34, 33, and 33
    rather than three 33s. Negative values count as nothing; with no
    positive value every share is 0.
    """
    kept = [max(0.0, v) for v in values]
    total = sum(kept)
    if total <= 0:
        return [0.0] * len(kept)
    step = 10**decimals
    exact = [v / total * 100 * step for v in kept]
    whole = [math.floor(e) for e in exact]
    for i in sorted(range(len(exact)), key=lambda i: whole[i] - exact[i])[: 100 * step - sum(whole)]:
        whole[i] += 1
    return [w / step for w in whole]


def donut_starts(el: Element, scene: Any) -> list[int]:
    """The frame each segment starts to sweep."""
    sweep = float(el.get("sweep", 10))
    return item_starts(el, scene, data_items(el), stagger=sweep * 0.8)


@tolerant
def _donut_events(el: Element, scene: Any) -> list[SoundEvent]:
    sweep = int(el.get("sweep", 10))
    return [SoundEvent("slap", el.at)] + [SoundEvent("whoosh", f, sweep, 0.5) for f in donut_starts(el, scene)]


@tolerant
def _donut_busy(el: Element, scene: Any) -> list[tuple[int, int]]:
    sweep = int(el.get("sweep", 10))
    return [(el.at, el.at + 14)] + [(f, f + sweep + 6) for f in donut_starts(el, scene)]


def ring_sector(cx: float, cy: float, r_in: float, r_out: float, a0: float, a1: float) -> np.ndarray:
    """An annular sector between angles `a0` and `a1` (degrees clockwise from twelve o'clock) as a polygon."""
    steps = max(3, int(abs(a1 - a0) / 3) + 2)
    t = np.radians(np.linspace(a0, a1, steps) - 90)
    outer = np.column_stack([cx + np.cos(t) * r_out, cy + np.sin(t) * r_out])
    inner = np.column_stack([cx + np.cos(t[::-1]) * r_in, cy + np.sin(t[::-1]) * r_in])
    return np.vstack([outer, inner])


@kind(arrive="none", sound="whoosh", fixed=False, text=True, required=("data", "source"), events=_donut_events, busy=_donut_busy)
def donut(ctx: Ctx, el: Element) -> None:
    """A ring of shares swept in one segment after another, the highlighted share counting up in its middle, with a legend whose rows arrive and count with their slices.

    Fields:
    - `data`: `{"label", "value", "at"}` items, each value zero or more
      (`check` refuses a negative one); shares are each value over their
      sum, rounded so the shares shown add to 100 (`shares`). A segment
      with no `at` starts `sweep` x 0.8 frames after the one before it.
    - `source` (required); `title`, `kicker`, `deck`.
    - `highlight`: the label of the segment the chart is about (the first
      by default), in the accent; the others take ink, soft, muted, and
      faint in turn.
    - `sweep`: frames a segment takes (10); `delay` (8).
    - `show`: what the legend writes, `percent` (default), `value`, or
      `both`; `decimals` (of the percentages, 0), `prefix`, `suffix`,
      `separator`, `compact` (of values).
    - `center`: the words under the middle figure (the highlighted label).
    - `place`, `area`, `box`, `dx`, `dy`, `scale`: as `bars`.
    Example: `{"id": "d1", "kind": "donut", "at": {"word": "asia", "off": -8}, "until": "end", "place": "f",
    "title": "Where people live", "source": "UN WPP 2024", "highlight": "Asia",
    "data": [{"label": "Asia", "value": 4777}, {"label": "Africa", "value": 1480}, {"label": "Everyone else", "value": 1835}]}`
    """
    begun = begin(ctx, el)
    if begun is None:
        return
    plot, lay = begun
    body = lay["body"]
    dl = ctx.piece(("donut-layout", el.id, ctx.size), lambda: _donut_layout(ctx, el, body))
    starts = ctx.piece(("donut-starts", el.id), lambda: donut_starts(el, ctx.scene))
    draw_chrome(ctx, plot, el, lay, source_at=starts[0])
    items = dl["items"]
    total = sum(max(0.0, it["value"]) for it in items) or 1.0
    hot = next((i for i, it in enumerate(items) if highlighted(el, it, i)), 0)
    sweep = float(el.get("sweep", 10))
    cx, cy = dl["center"]
    R = dl["radius"]
    show = str(el.get("show", "percent"))
    pct_style = {"decimals": int(el.get("decimals", 0)), "prefix": "", "suffix": "%", "separator": ",", "point": str(el.get("point", ".")), "compact": False}
    shown = shares([it["value"] for it in items], pct_style["decimals"])
    value_style = number_format(el, decimals=int(el.get("value_decimals", 0)))
    tones = [ctx.color(r) for r in SEGMENT_TONES]
    angle = 0.0
    other = 0
    s = sizes(ctx)
    for i, it in enumerate(items):
        span = max(0.0, it["value"]) / total * 360.0
        color = ctx.color("accent") if i == hot else tones[other % len(tones)]
        if i != hot:
            other += 1
        p = growth(ctx.ft, starts[i], sweep)
        if p > 0 and span > 0:
            gap = min(0.9, span * 0.2)
            outer = R * (1.045 if i == hot else 1.0)
            poly = ring_sector(cx, cy, R * 0.6, outer, angle + gap, angle + gap + max(0.0, span - 2 * gap) * p)
            plot.fill(poly, color)
        angle += span
        # The legend row arrives with its slice and counts with it
        age = ctx.ft - starts[i]
        if p <= 0:
            continue
        lg = dl["legend"]
        y = lg.y0 + dl["pitch"] * (i + 0.5)
        sw = ctx.piece(("swatch", color, int(dl["label_size"] * 0.8)), lambda color=color: core.rgba(np.full((int(dl["label_size"] * 0.8),) * 2, 255, np.uint8), color))
        plot.lay(sw, lg.x0, y, anchor=(0, 0.5), key=("swatch", i), age=age, text=False)
        label = ctx.piece(("donut-label", el.id, i), lambda it=it: core.text_piece(it["label"], LABEL, dl["label_size"], ctx.color("ink")))
        plot.lay(label, lg.x0 + dl["label_size"] * 1.25, y, anchor=(0, 0.55), key=("dlabel", i), age=age)
        share = fmt(counting(shown[i], p, pct_style), pct_style)
        amount = fmt(counting(it["value"], p, value_style), value_style)
        text = amount if show == "value" else f"{amount} {share}" if show == "both" else share
        lay_figure(plot, text, FIGURE, dl["value_size"], ctx.color("accent") if i == hot else ctx.color("ink"), lg.x1, y, align=1.0, key=("dvalue", i))
    # The middle: the highlighted share
    p = growth(ctx.ft, starts[hot], sweep)
    if p > 0:
        share = counting(shown[hot], p, pct_style)
        size = int(R * 0.5)
        lay_figure(plot, fmt(share, pct_style), FIGURE, size, ctx.color("ink"), cx, cy - size * 0.12, align=0.5, key="middle")
        words = str(el.get("center", items[hot]["label"])).upper()
        small = int(s["label"] * 0.9)
        piece = ctx.piece(("donut-center", el.id, words, small), lambda: core.text_piece(words, LABEL, small, ctx.color("soft"), tracking=small * 0.08))
        plot.lay(piece, cx, cy + size * 0.36, anchor=(0.5, 0), key="center", age=ctx.ft - starts[hot] - 4)


# ---------------------------------------------------------------- number


def _number_span(el: Element, scene: Any) -> tuple[int, int]:
    """The frames a number starts counting and lands."""
    start = scene.cue(el.get("start")) if el.get("start") is not None else el.at + int(el.get("delay", 6))
    end = scene.cue(el.get("end")) if el.get("end") is not None else start + 36
    return start, max(start + 2, end)


@tolerant
def _number_events(el: Element, scene: Any) -> list[SoundEvent]:
    start, end = _number_span(el, scene)
    return [SoundEvent("slap", el.at), SoundEvent("type", start, end - start, 0.45), SoundEvent("slap", end, 0, 1.0)]


@tolerant
def _number_busy(el: Element, scene: Any) -> list[tuple[int, int]]:
    start, end = _number_span(el, scene)
    return [(el.at, end + 14)]


@kind(arrive="none", sound="type", fixed=False, text=True, required=("value", "source"), cues=("start",), events=_number_events, busy=_number_busy)
def number(ctx: Ctx, el: Element) -> None:
    """A big number counting up from zero to its value, landing on a cue with an accent rule drawn under it.

    Fields:
    - `value` (required); `from` (0).
    - `source` (required); `title`, `kicker`, `deck`.
    - `start`: the cue the count starts on (`delay`, 6, frames after `at`),
      so the title can arrive before the number is said; `end`: the cue it
      lands on (36 frames after it starts).
    - `decimals`, `prefix` ("$"), `suffix` ("%"), `separator` (","),
      `point` ("."), `compact` (true writes 8.1B).
    - `label`: words under the number, in heavy type.
    - `size`: the largest px the figures may take (they fit the width).
    - `color`: role of the figures (`ink`); `rule`: false for no rule.
    - `place`, `area`, `box`, `dx`, `dy`, `scale`: as `bars`.
    Example: `{"id": "n1", "kind": "number", "at": {"word": "now"}, "end": {"word": "billion", "edge": "end"}, "until": "end", "place": "b",
    "value": 8.09, "decimals": 2, "label": "billion people in 2023", "source": "UN World Population Prospects 2024"}`
    """
    begun = begin(ctx, el)
    if begun is None:
        return
    plot, lay = begun
    body = lay["body"]
    start, end = ctx.piece(("number-span", el.id), lambda: _number_span(el, ctx.scene))
    draw_chrome(ctx, plot, el, lay, source_at=start)
    style = number_format(el)
    value = numeric(el.get("value"), "value")
    frm = numeric(el.get("from", 0), "from")

    def layout() -> dict[str, Any]:
        full = fmt(value, style)
        widest = max(figure_width(full, FIGURE, 100), figure_width(fmt(frm, style), FIGURE, 100))
        largest = float(el.get("size", 560 if ctx.vertical else 400))
        size = int(min(largest, 100 * body.w * 0.92 / max(1.0, widest), 100 * body.h * 0.5 / (cap_height(FIGURE, 100) or 70)))
        label = str(el.get("label", ""))
        lsize = sizes(ctx)["title"]
        lines = core.wrap(label, TITLE, int(lsize * 0.8), body.w * 0.92) if label else []
        lsize = int(lsize * 0.8)
        cap = cap_height(FIGURE, size)
        la, ld = core.line_metrics(TITLE, lsize)
        label_h = (len(lines) - 1) * lsize * 1.08 + la + ld if lines else 0
        block = cap + (60 + label_h if lines else 0)
        top = body.y0 + max(0.0, (body.h - block) / 2) * 0.9
        return {"size": size, "cy": top + cap / 2, "lines": lines, "lsize": lsize, "label_y": top + cap + 60, "width": figure_width(full, FIGURE, size)}

    nl = ctx.piece(("number-layout", el.id, ctx.size), layout)
    if ctx.ft < start:
        return
    shown = counted(ctx.ft, start, end, value, frm)
    color = ctx.color(el.get("color", "ink"))
    landed = ctx.ft - end
    lay_figure(plot, fmt(shown, style), FIGURE, nl["size"], color, body.cx, nl["cy"], align=0.5, key="figure", age=landed if 0 <= landed < 5 else None)
    if el.get("rule", True) and landed >= 0:
        y = nl["cy"] + cap_height(FIGURE, nl["size"]) / 2 + 26
        half = nl["width"] / 2
        plot.ink(core.underline_path(body.cx - half, body.cx + half, y, seed=el.seed, sag=3), ctx.color("accent"), 12, reveal=core.clamp01((landed + 1) / 10), key="rule")
    if nl["lines"] and landed >= 2:
        piece = text_lines_piece(ctx, (el.id, "label"), nl["lines"], TITLE, nl["lsize"], ctx.color("ink"), align="center", leading=1.08)
        plot.lay(piece, body.cx, nl["label_y"], anchor=(0.5, 0), key="label", age=landed - 2)


# ---------------------------------------------------------------- race


def race_keys(el: Element, scene: Any) -> list[tuple[int, str, dict[str, float]]]:
    """A race's keys as `(frame, label, values)`, in order of their frames; raises ValueError naming the key or value at fault."""
    keys = el.get("keys")
    if not isinstance(keys, list) or not keys:
        raise ValueError(f'keys: {"empty" if keys == [] else "not a list"}; a race needs a list of {{"at", "label", "values"}}')
    out = []
    for i, key in enumerate(keys):
        if not isinstance(key, dict) or not isinstance(key.get("values"), dict):
            raise ValueError(f'keys[{i}]: not {{"at", "label", "values": {{"name": value}}}}')
        f = scene.cue(key["at"]) if key.get("at") is not None else el.at + 10 + 45 * i
        values = {str(k): numeric(v, f"keys[{i}].values.{k}") for k, v in key["values"].items()}
        out.append((f, str(key.get("label", "")), values))
    return sorted(out, key=lambda k: k[0])


def race_values(keys: Sequence[tuple[int, str, dict[str, float]]], f: float) -> tuple[dict[str, float], int, float]:
    """Every runner's value at frame `f`, straight between the keys on either side; with the key it is past and how far toward the next."""
    names: list[str] = []
    for _, _, values in keys:
        names += [n for n in values if n not in names]
    if f <= keys[0][0] or len(keys) == 1:
        i, t = 0, 0.0
    elif f >= keys[-1][0]:
        i, t = len(keys) - 1, 0.0
    else:
        i = max(j for j in range(len(keys)) if keys[j][0] <= f)
        t = (f - keys[i][0]) / max(1, keys[i + 1][0] - keys[i][0])
    a = keys[i][2]
    b = keys[i + 1][2] if t > 0 else a
    return {n: a.get(n, 0.0) + (b.get(n, 0.0) - a.get(n, 0.0)) * t for n in names}, i, t


def race_ranks(values: dict[str, float]) -> dict[str, int]:
    """Each runner's place, 0 the largest; ties go by name, so a frame always ranks the same."""
    order = sorted(values, key=lambda n: (-values[n], n))
    return {n: r for r, n in enumerate(order)}


def race_state(keys: Sequence[tuple[int, str, dict[str, float]]], f: float, window: int = 10) -> tuple[dict[str, float], dict[str, float]]:
    """Every runner's value at frame `f` and the place its bar is drawn at: its rank averaged over the last `window` frames, eased.

    Averaging a rank that changed `k` frames ago moves a bar `k / window` of
    the way to its new place, so two bars trade places over `window`
    frames; easing that fraction starts and stops the move softly.
    """
    values, _, _ = race_values(keys, f)
    sums = dict.fromkeys(values, 0.0)
    for j in range(window):
        ranks = race_ranks(race_values(keys, f - j)[0])
        for n in sums:
            sums[n] += ranks[n]
    places = {}
    for n, total in sums.items():
        r = total / window
        base = math.floor(r)
        places[n] = base + core.smoothstep(r - base)
    return values, places


def race_shown(keys: Sequence[tuple[int, str, dict[str, float]]], f: float, top: int, window: int = 10, lead: int = 4) -> dict[str, float]:
    """How much of each bar's label and value shows at frame `f`: none of a bar's text while a passing bar's row touches its row.

    Two rows trading places overlap for a few frames, and two labels or two
    values printed over each other read as neither. The bar being passed
    (the smaller value of the two when their rows touch) fades its text out
    over the `lead` frames before its row first touches the other and back
    in over the `lead` frames after they part, while the passing bar's text
    stays whole throughout; drawn underneath, the bar falling back reads as
    passed. Rows touch when their drawn rows (`race_slot`) are less than a
    row apart while both are among the `top` shown; looking `lead` frames
    ahead and back is what lets the fade finish before the rows meet.
    """
    nearest: dict[str, int] = {}
    for t in range(int(f) - lead, int(f) + lead + 1):
        values, places = race_state(keys, t, window)
        rows = {name: race_slot(place, top) for name, place in places.items() if place <= top - SHOWN_EDGE}
        for name in places:
            nearest.setdefault(name, lead + 1)
        for a, slot_a in rows.items():
            for b, slot_b in rows.items():
                if a != b and abs(slot_a - slot_b) < 1.0 - 1e-6 and values[a] < values[b]:
                    nearest[a] = min(nearest[a], abs(t - int(f)))
    return {name: core.smoothstep(away / (lead + 1)) for name, away in nearest.items()}


def race_label(keys: Sequence[tuple[int, str, dict[str, float]]], f: float) -> str:
    """The race's ticking label at frame `f`: whole numbers counted between numeric keys (years), else the label of the key passed."""
    _, i, t = race_values(keys, f)
    a = keys[i][1]
    if t > 0 and i + 1 < len(keys):
        b = keys[i + 1][1]
        if re.fullmatch(r"-?\d+", a) and re.fullmatch(r"-?\d+", b):
            return str(int(math.floor(int(a) + (int(b) - int(a)) * t)))
    return a


SHOWN_EDGE = 0.02
"""How close to the place below the last shown row a bar may sink and still be drawn."""


def race_slot(place: float, top: int) -> float:
    """The row a bar at a fractional `place` is drawn in: below the last shown row it sinks a quarter as fast.

    A bar leaving the top or entering it fades over one place; sinking a
    full row while it fades would carry it over the source line under the
    chart, so it settles into the last row and cross-fades with the bar
    taking that row.
    """
    last = top - 1
    return place if place <= last else last + (place - last) * 0.25


@tolerant
def _race_events(el: Element, scene: Any) -> list[SoundEvent]:
    keys = race_keys(el, scene)
    out = [SoundEvent("slap", el.at)]
    if len(keys) > 1:
        out.append(SoundEvent("whoosh", keys[0][0], keys[-1][0] - keys[0][0], 0.35))
    return out + [SoundEvent("pop", f, 0, 0.5) for f, _, _ in keys]


@tolerant
def _race_busy(el: Element, scene: Any) -> list[tuple[int, int]]:
    keys = race_keys(el, scene)
    return [(el.at, max(el.at + 30, keys[-1][0] + 12))]


@kind(arrive="none", sound="whoosh", fixed=False, text=True, required=("keys", "source"), events=_race_events, busy=_race_busy)
def race(ctx: Ctx, el: Element) -> None:
    """A bar race: values move between keyframes, the bars re-sort smoothly as they pass each other, and a year ticks in the corner.

    Fields:
    - `keys`: `[{"at", "label", "values": {"name": value}}]`; between two
      keys every value moves in a straight line; a name missing from a key
      is 0 there. Values are zero or more (`check` refuses a negative
      one). Numeric labels (years) tick through the numbers between.
    - `source` (required); `title`, `kicker`, `deck`.
    - `top`: how many bars show (8 in a vertical frame, 6 in a horizontal
      one); a bar that falls below fades out.
    - `highlight`: names in the accent, the rest muted.
    - `window`: frames two bars take to trade places (10).
    - `decimals`, `prefix`, `suffix`, `separator`, `compact`.
    - `place`, `area`, `box`, `dx`, `dy`, `scale`: as `bars`.
    Bars grow in from nothing over the frames after `at`, then race from
    the first key; the longest bar always fills the width. While one bar
    passes another, the one passed hides its label and value and slips
    under, so two rows' words never print over each other.
    Example: `{"id": "r1", "kind": "race", "at": {"word": "watch"}, "until": "end", "place": "e", "source": "UN WPP 2024",
    "highlight": "India", "keys": [{"at": {"word": "fifty"}, "label": "1950", "values": {"China": 544, "India": 346}},
    {"at": {"word": "today"}, "label": "2023", "values": {"China": 1423, "India": 1438}}]}`
    """
    begun = begin(ctx, el)
    if begun is None:
        return
    plot, lay = begun
    body = lay["body"]
    keys = ctx.piece(("race-keys", el.id), lambda: race_keys(el, ctx.scene))
    draw_chrome(ctx, plot, el, lay, source_at=el.at + 8)
    s = sizes(ctx)
    style = number_format(el)
    top_n = int(el.get("top", 8 if ctx.vertical else 6))

    def layout() -> dict[str, Any]:
        everything = [v for _, _, vals in keys for v in vals.values()]
        widest = max(figure_width(fmt(v, style), FIGURE, s["value"]) for v in everything)
        year_size = int(min(body.h * 0.2, 240 if ctx.vertical else 200))
        pitch = body.h / top_n
        la, ld = core.line_metrics(LABEL, s["label"])
        thick = max(10.0, min(80.0, pitch * 0.8 - la - ld - 6))
        return {"pitch": pitch, "thick": thick, "length": max(40.0, body.w - widest - 22), "label_h": la + ld, "year_size": year_size}

    rl = ctx.piece(("race-layout", el.id, ctx.size), layout)
    window = int(el.get("window", 10))
    values, places = race_state(keys, ctx.ft, window)
    shown = race_shown(keys, ctx.ft, top_n, window)
    year = race_label(keys, ctx.ft)
    year_age = ctx.ft - el.at - 6
    if year_age >= 0:
        lay_figure(plot, year, FIGURE, rl["year_size"], ctx.color("faint"), body.x1, body.y1 - cap_height(FIGURE, rl["year_size"]) / 2, align=1.0, key="year", age=year_age)
    biggest = max(values.values()) if max(values.values()) > 0 else 1.0
    start_ranks = race_ranks(keys[0][2])
    picks = el.get("highlight")
    picks = [p.lower() for p in (picks if isinstance(picks, list) else [picks] if picks else [])]
    accent, muted, ink = ctx.color("accent"), ctx.color("muted"), ctx.color("ink")
    for name in sorted(values, key=lambda n: (shown[n] >= 1.0, -places[n])):
        place = places[name]
        if place > top_n - SHOWN_EDGE:
            continue
        fade = core.clamp01(top_n - place)
        grow_in = growth(ctx.ft, el.at + 8 + 3 * start_ranks.get(name, 0), 14)
        if grow_in <= 0:
            continue
        hot = name.lower() in picks
        color = accent if hot else muted
        y0 = body.y0 + race_slot(place, top_n) * rl["pitch"]
        bar_y = y0 + rl["label_h"] + 6 + rl["thick"] / 2
        length = max(0.0, values[name]) / biggest * rl["length"] * grow_in
        piece = paint_bar(ctx, (el.seed, name), rl["length"], rl["thick"], color)
        lay_bar(plot, piece, body.x0, bar_y, length, columns=False, key=("bar", name), opacity=fade)
        label = ctx.piece(("race-label", el.id, name), lambda name=name: core.text_piece(name, LABEL, s["label"], ink))
        words = fade * shown[name]
        if words <= 0:
            continue
        plot.lay(label, body.x0 + 2, y0, anchor=(0, 0), key=("label", name), opacity=words, age=ctx.ft - el.at - 8 - 3 * start_ranks.get(name, 0))
        lay_figure(plot, fmt(counting(values[name], grow_in, style), style), FIGURE, s["value"], accent if hot else ink, body.x0 + length + 14, bar_y, key=("value", name), opacity=words)


# ---------------------------------------------------------------- units


BUILT_IN_UNITS = ("person", "dot", "square")
"""The unit shapes drawn here rather than taken from the icon library."""


def unit_mask(icon: str, size: int) -> np.ndarray:
    """One unit's shape as a `uint8` mask `size` px square: a `person`, a `dot`, a `square`, or any line icon by name.

    An icon the library refuses (`resolve_icon`: no sure match, or no
    library) draws as a `person`, so the grid still counts; `check` names
    the refused icon with its near misses (`field_problems`).
    """
    k = 4
    big = size * k
    img = Image.new("L", (big, big), 0)
    d = ImageDraw.Draw(img)
    if icon == "person":
        hr = 0.18 * big
        d.ellipse([0.5 * big - hr, 0.04 * big, 0.5 * big + hr, 0.04 * big + 2 * hr], fill=255)
        bw = 0.66 * big
        d.rounded_rectangle([0.5 * big - bw / 2, 0.45 * big, 0.5 * big + bw / 2, 1.3 * big], radius=int(0.3 * big), fill=255)
    elif icon == "square":
        d.rounded_rectangle([0.08 * big, 0.08 * big, 0.92 * big, 0.92 * big], radius=int(0.12 * big), fill=255)
    elif icon == "dot":
        d.ellipse([0.08 * big, 0.08 * big, 0.92 * big, 0.92 * big], fill=255)
    else:
        try:
            name = resolve_icon(icon)
        except KeyError:
            return unit_mask("person", size)
        strokes, box = icon_strokes(name)
        scale = big / max(box[2], box[3])
        canvas = np.zeros((big, big), np.uint8)
        for st in strokes:
            pts = (np.array(st.points, np.float64) - (box[0], box[1])) * scale
            cv2.polylines(canvas, [np.round(pts * 4).astype(np.int32)], st.closed, 255, max(1, int(round(2.2 * scale))), cv2.LINE_AA, 2)
        return cv2.resize(canvas, (size, size), interpolation=cv2.INTER_AREA)
    return cv2.resize(np.asarray(img), (size, size), interpolation=cv2.INTER_AREA)


UNIT_SETTLE = 14
"""Frames after a unit pops in or turns before it has settled."""

SMALL_UNIT = 24
"""Screen px under which a settled unit grid is laid as one piece rather than unit by unit."""


def units_grid(spots: Sequence[tuple[float, float]], lit: set[int], muted: np.ndarray, accent: np.ndarray) -> tuple[np.ndarray, float, float]:
    """A settled unit grid as one piece, with the box point its center falls on.

    Zoomed out to the page, a hundred units each a few px wide cost a
    hundred composites a frame while their separate boils are below a
    pixel; one piece costs one.
    """
    h, w = muted.shape[:2]
    xs, ys = [x for x, _ in spots], [y for _, y in spots]
    x0, y0 = min(xs) - w / 2, min(ys) - h / 2
    out = np.zeros((int(math.ceil(max(ys) - min(ys))) + h + 1, int(math.ceil(max(xs) - min(xs))) + w + 1, 4), np.uint8)
    for j, (x, y) in enumerate(spots):
        left, top = int(round(x - w / 2 - x0)), int(round(y - h / 2 - y0))
        out[top : top + h, left : left + w] = accent if j in lit else muted
    return out, x0 + out.shape[1] / 2, y0 + out.shape[0] / 2


def unit_counts(el: Element) -> tuple[int, int]:
    """A `units` element's `total` and `count`; raises ValueError unless the total is a whole number from 1 and the count a whole number from 0 to it."""
    total, count = el.get("total"), el.get("count")
    if isinstance(total, bool) or not isinstance(total, (int, float)) or not float(total).is_integer() or total < 1:
        raise ValueError(f"total: {total!r} is not a whole number of units from 1 up")
    if isinstance(count, bool) or not isinstance(count, (int, float)) or not float(count).is_integer() or not 0 <= count <= total:
        raise ValueError(f"count: {count!r} is not a whole number from 0 to the total, {int(total)}")
    return int(total), int(count)


def _units_times(el: Element, scene: Any) -> tuple[list[int], int, int]:
    """Each unit's arrival, the frame the highlighted ones turn, and how long their turning takes."""
    total, count = unit_counts(el)
    span = min(36.0, total * 2.5)
    first = el.at + int(el.get("delay", 8))
    arrive = [first + int(round(j * span / total)) for j in range(total)]
    mark = scene.cue(el.get("mark")) if el.get("mark") is not None else arrive[-1] + 10
    return arrive, mark, min(14, count)


@tolerant
def _units_events(el: Element, scene: Any) -> list[SoundEvent]:
    arrive, mark, turn = _units_times(el, scene)
    every = max(1, len(arrive) // 12)
    return [SoundEvent("slap", el.at)] + [SoundEvent("pop", f, 0, 0.35) for f in arrive[::every]] + [SoundEvent("slap", mark, 0, 0.9)]


@tolerant
def _units_busy(el: Element, scene: Any) -> list[tuple[int, int]]:
    arrive, mark, turn = _units_times(el, scene)
    return [(el.at, arrive[-1] + 6), (mark, mark + turn + 8)]


@kind(arrive="none", sound="pop", fixed=False, text=True, required=("total", "count", "source"), cues=("mark",), events=_units_events, busy=_units_busy)
def units(ctx: Ctx, el: Element) -> None:
    """A grid of units popping in, then `count` of them turning to the accent, under a big "1 in 4".

    Fields:
    - `total` and `count` (required): how many units (a whole number from
      1), and how many are highlighted (from 0 to the total: the first in
      reading order, or the last with `from`: `end`).
    - `source` (required); `title`, `kicker`, `deck`.
    - `icon`: `person` (default), `dot`, `square`, or a line icon's name
      (`cutroom motion icons QUERY` finds them); `check` names an icon the
      library refuses, with its near misses, and such a grid draws people.
    - `label`: the big words over the grid ("COUNT in TOTAL" by default;
      empty for none); `columns` (fitted to the box by default).
    - `mark`: the cue the highlighted units turn on (after the last
      arrives); `delay` (8).
    - `place`, `area`, `box`, `dx`, `dy`, `scale`: as `bars`.
    Example: `{"id": "u1", "kind": "units", "at": {"word": "one"}, "mark": {"word": "four"}, "until": "end", "place": "g",
    "total": 4, "count": 1, "title": "One in four adults", "source": "WHO, 2022"}`
    """
    begun = begin(ctx, el)
    if begun is None:
        return
    plot, lay = begun
    body = lay["body"]
    total, count = unit_counts(el)
    arrive, mark, turn = ctx.piece(("units-times", el.id), lambda: _units_times(el, ctx.scene))
    draw_chrome(ctx, plot, el, lay, source_at=arrive[0])
    label = str(el.get("label", f"{count} in {total}"))

    def layout() -> dict[str, Any]:
        label_size = 0
        label_h = 0.0
        if label:
            label_size = int(min(sizes(ctx)["value"] * 2.6, 100 * body.w * 0.9 / max(1.0, figure_width(label, FIGURE, 100))))
            label_h = cap_height(FIGURE, label_size) + 40
        grid = Box(body.x0, body.y0 + label_h, body.x1, body.y1)
        if el.get("columns"):
            columns = int(el.get("columns"))
        else:
            # The largest cells win, but a grid with no ragged last row is worth a little size
            best = None
            for c in range(1, total + 1):
                r = math.ceil(total / c)
                score = min(grid.w / c, grid.h / r) * (1.0 if total % c == 0 else 0.86)
                if best is None or score > best[0] + 1e-6:
                    best = (score, c)
            columns = best[1]
        rows = math.ceil(total / columns)
        cell = min(grid.w / columns, grid.h / rows, 260.0)
        x0 = grid.cx - cell * columns / 2
        y0 = grid.y0 + (grid.h - cell * rows) / 2 * 0.6
        spots = [(x0 + cell * (j % columns + 0.5), y0 + cell * (j // columns + 0.5)) for j in range(total)]
        return {"label_size": label_size, "spots": spots, "cell": cell, "label_y": body.y0 + cap_height(FIGURE, label_size) / 2 if label else 0.0}

    ul = ctx.piece(("units-layout", el.id, ctx.size), layout)
    icon = str(el.get("icon", "person"))
    size = max(4, int(ul["cell"] * (0.8 if icon in BUILT_IN_UNITS else 0.72)))
    mask = ctx.piece(("unit-mask", icon, size), lambda: unit_mask(icon, size))
    muted_piece = ctx.piece(("unit", icon, size, "muted"), lambda: core.rgba(mask, ctx.color("muted")))
    accent_piece = ctx.piece(("unit", icon, size, "accent"), lambda: core.rgba(mask, ctx.color("accent")))
    order = list(range(total)) if el.get("from", "start") != "end" else list(range(total))[::-1]
    lit = {order[j]: mark + (int(round(j * turn / max(1, count))) if count else 0) for j in range(count)}
    settled = ctx.ft >= max([arrive[-1], *lit.values()]) + UNIT_SETTLE
    if settled and size * plot.k < SMALL_UNIT:
        # Too small on screen for one unit's boil to show: the settled grid is laid as one piece
        grid, gx, gy = ctx.piece(("units-grid", el.id, ctx.size, size), lambda: units_grid(ul["spots"], set(lit), muted_piece, accent_piece))
        plot.lay(grid, gx, gy, key="grid", text=False)
    else:
        for j, (x, y) in enumerate(ul["spots"]):
            age = ctx.ft - arrive[j]
            if age < 0:
                continue
            on = lit.get(j)
            if on is not None and ctx.ft >= on:
                plot.lay(accent_piece, x, y, key=("unit", j), age=ctx.ft - on, arrive="slap", text=False)
            else:
                plot.lay(muted_piece, x, y, key=("unit", j), age=age, arrive="pop", text=False)
    if label and ctx.ft >= mark:
        lay_figure(plot, label, FIGURE, ul["label_size"], ctx.color("ink"), body.cx, ul["label_y"], align=0.5, key="label", age=ctx.ft - mark)


# ---------------------------------------------------------------- compare


def compare_sides(el: Element) -> tuple[dict, dict]:
    """A compare's `left` and `right`, each `{"label", "value", "at"}`; raises ValueError naming the side that is not one or whose value is not a number."""
    sides = []
    for name in ("left", "right"):
        side = el.get(name)
        if not isinstance(side, dict):
            raise ValueError(f'{name}: not {{"label", "value", "at"}}')
        numeric(side.get("value"), f"{name}.value")
        sides.append(side)
    return sides[0], sides[1]


def _compare_times(el: Element, scene: Any) -> tuple[int, int]:
    left, right = compare_sides(el)
    a = scene.cue(left["at"]) if left.get("at") is not None else el.at + int(el.get("delay", 6))
    b = scene.cue(right["at"]) if right.get("at") is not None else a + 30
    return a, max(a + 1, b)


@tolerant
def _compare_events(el: Element, scene: Any) -> list[SoundEvent]:
    a, b = _compare_times(el, scene)
    return [SoundEvent("slap", a), SoundEvent("slap", b), SoundEvent("marker", b + 20, 12, 0.6)]


@tolerant
def _compare_busy(el: Element, scene: Any) -> list[tuple[int, int]]:
    a, b = _compare_times(el, scene)
    return [(el.at, a + 26), (b, b + 40)]


def change_text(before: float, after: float, how: Any) -> str:
    """The change from one value to another as a tag: a signed percent (`+550%`) by default, or `x6.5` with `"times"`; none from 0, which no ratio measures."""
    if isinstance(how, str) and how not in ("percent", "times"):
        return how
    if not before:
        return ""
    if how == "times":
        return f"x{format_number(after / before, 1)}"
    pct = (after - before) / abs(before) * 100
    return ("+" if pct > 0 else "") + format_number(pct, 0, suffix="%")


@kind(arrive="none", sound="slap", fixed=False, text=True, required=("left", "right", "source"), events=_compare_events, busy=_compare_busy)
def compare(ctx: Ctx, el: Element) -> None:
    """Two values side by side, before and after: each a label, a counting figure, and a block to scale, with the change marked between.

    Fields:
    - `left`, `right` (required): `{"label", "value", "at"}`, each value
      zero or more (`check` refuses a negative one, which a block standing
      on the baseline cannot show); the left arrives `delay` (6) frames
      after `at`, the right 30 frames after it unless it has its own `at`.
    - `source` (required); `title`, `kicker`, `deck`.
    - `change`: `percent` (default, `+550%`), `times` (`x6.5`), any text,
      or false for none; drawn with an arrow once the right lands.
    - `decimals`, `prefix`, `suffix`, `separator`, `compact`.
    - `place`, `area`, `box`, `dx`, `dy`, `scale`: as `bars`.
    The baseline and both labels are set first; the left is muted and the
    right in the accent, since the after is the point.
    Example: `{"id": "c1", "kind": "compare", "at": {"word": "africa"}, "until": "end", "place": "h", "suffix": "M",
    "left": {"label": "1950", "value": 228}, "right": {"label": "2023", "value": 1480, "at": {"word": "nearly"}}, "source": "UN WPP 2024"}`
    """
    begun = begin(ctx, el)
    if begun is None:
        return
    plot, lay = begun
    body = lay["body"]
    a, b = ctx.piece(("compare-times", el.id), lambda: _compare_times(el, ctx.scene))
    draw_chrome(ctx, plot, el, lay, source_at=a)
    style = number_format(el)
    sides = compare_sides(el)
    values = [float(side["value"]) for side in sides]
    s = sizes(ctx)

    def layout() -> dict[str, Any]:
        col = body.w * 0.44
        xs = (body.x0 + body.w * 0.25, body.x0 + body.w * 0.75)
        widest = max(figure_width(fmt(v, style), FIGURE, 100) for v in values)
        size = int(min(s["value"] * 3.2, 100 * col * 0.94 / max(1.0, widest)))
        la, ld = core.line_metrics(LABEL, s["label"])
        num_y = body.y0 + la + ld + 18 + cap_height(FIGURE, size) / 2
        base = body.y1 - 4
        # Above the taller block stays room for the change tag, which sits over the shorter one
        room = base - (num_y + cap_height(FIGURE, size) / 2 + 40) - (s["value"] * 1.2 + 70)
        vmax = max(max(values), 1e-9)
        heights = [max(0.0, v) / vmax * room for v in values]
        return {"xs": xs, "size": size, "num_y": num_y, "base": base, "heights": heights, "block": min(col * 0.62, 300.0)}

    cl = ctx.piece(("compare-layout", el.id, ctx.size), layout)
    colors = (ctx.color("muted"), ctx.color("accent"))
    figures = (ctx.color("soft"), ctx.color("ink"))
    # The stage is set before the values: a baseline and both labels, then each figure on its cue
    reach = cl["block"] / 2 + 28
    base_path = np.array([[cl["xs"][0] - reach, cl["base"]], [cl["xs"][1] + reach, cl["base"]]])
    plot.ink(base_path, ctx.color("ink"), 3, reveal=core.clamp01((ctx.ft - el.at - 6) / 12), key="base", wobble=0.4)
    for i, start in enumerate((a, b)):
        x = cl["xs"][i]
        words = str(sides[i].get("label", "")).upper()
        piece = ctx.piece(("compare-label", el.id, i), lambda words=words: core.text_piece(words, LABEL, s["label"], ctx.color("soft"), tracking=s["label"] * 0.08))
        plot.lay(piece, x, body.y0, anchor=(0.5, 0), key=("label", i), age=ctx.ft - min(start, el.at + 10 + 4 * i))
        if ctx.ft < start:
            continue
        p = growth(ctx.ft, start + 2, 22)
        if p > 0:
            lay_figure(plot, fmt(counting(values[i], p, style), style), FIGURE, cl["size"], figures[i], x, cl["num_y"], align=0.5, key=("figure", i))
        h = cl["heights"][i]
        bar = paint_bar(ctx, (el.seed, "block", i), cl["block"], max(2.0, h), colors[i])
        lay_bar(plot, bar, x, cl["base"], h * p, columns=True, key=("block", i))
    how = el.get("change", "percent")
    after = ctx.ft - (b + 22)
    if how is not False and after >= 0:
        text = change_text(values[0], values[1], how)
        if text:
            h0, h1 = cl["heights"]
            x0, x1 = cl["xs"]
            half = cl["block"] / 2
            size = int(s["value"] * 1.2)
            # The tag sits over the shorter block; the arrow leaves it for the other block's near corner
            low = 0 if h0 <= h1 else 1
            tag_x = cl["xs"][low]
            tag_y = cl["base"] - cl["heights"][low] - 34 - cap_height(FIGURE, size) / 2
            tag_w = figure_width(text, FIGURE, size)
            lay_figure(plot, text, FIGURE, size, ctx.color("accent"), tag_x, tag_y, align=0.5, key="change", age=after)
            if low == 0:
                start, end = (tag_x + tag_w / 2 + 18, tag_y), (x1 - half - 18, cl["base"] - h1 + 26)
            else:
                start, end = (tag_x - tag_w / 2 - 18, tag_y), (x0 + half + 18, cl["base"] - h0 + 26)
            ctrl = ((start[0] + end[0]) / 2, min(start[1], end[1]) - 30)
            path = core.catmull_rom([start, ctrl, end], 14)
            plot.ink(core.arrow_paths(path, 24), ctx.color("ink"), 5, reveal=core.clamp01((after - 3) / 12), key="arrow")


# ---------------------------------------------------------------- headline


def rich_words(text: str) -> list[tuple[str, bool]]:
    """A headline's words, each with whether it is marked for the accent (`*like this*`, over one word or several)."""
    out = []
    accent = False
    for word in str(text).split():
        starts = word.startswith("*")
        if starts:
            accent = True
            word = word[1:]
        ends = word.endswith("*") or word.rstrip(".,!?;:").endswith("*")
        clean = word.replace("*", "")
        out.append((clean, accent))
        if ends:
            accent = False
    return out


def _headline_layout(ctx: Ctx, el: Element, body: Box) -> dict[str, Any]:
    """A headline's size and its lines of words, fitted to the box."""
    words = rich_words(str(el.get("text", "")))
    plain = " ".join(w for w, _ in words)
    largest = int(el.get("size", 136 if ctx.vertical else 120))
    size, lines = core.fit_text(plain, TITLE, body.w, body.h * 0.72, largest=largest, smallest=28, leading=1.04)
    out, k = [], 0
    for line in lines:
        n = len(line.split())
        out.append(words[k : k + n])
        k += n
    ascent, descent = core.line_metrics(TITLE, size)
    height = (len(out) - 1) * size * 1.04 + ascent + descent
    top = body.y0 + (body.h - height) * float(el.get("v", 0.42))
    return {"size": size, "lines": out, "top": top, "step": size * 1.04, "height": height}


def _headline_typing(el: Element) -> int:
    return int(len(str(el.get("text", ""))) * float(el.get("per_letter", 0.6))) + 6


def _headline_events(el: Element, scene: Any) -> list[SoundEvent]:
    out = [SoundEvent("type", el.at, _headline_typing(el), 0.8)]
    if el.get("underline", True):
        out.append(SoundEvent("marker", el.at + _headline_typing(el), 10, 0.7))
    return out


def _headline_busy(el: Element, scene: Any) -> list[tuple[int, int]]:
    return [(el.at, el.at + _headline_typing(el) + 14)]


def rich_line_piece(ctx: Ctx, el: Element, i: int, words: Sequence[tuple[str, bool]], shown: int, size: int) -> np.ndarray:
    """One headline line with its first `shown` letters typed, accent words in the accent, on a piece as wide as the whole line."""

    def make() -> np.ndarray:
        full = " ".join(w for w, _ in words)
        base = core.text_piece(full, TITLE, size, ctx.color("ink"))
        out = np.zeros_like(base)
        x = 0.0
        left = shown
        for w, hot in words:
            part = w[: max(0, min(len(w), left))]
            left -= len(w) + 1
            if part:
                piece = core.text_piece(part, TITLE, size, ctx.color("accent") if hot else ctx.color("ink"))
                out = core.over(out, piece, int(round(x)), 0)
            x += core.text_width(w + " ", TITLE, size)
        return out

    return ctx.piece(("headline-line", el.id, i, shown, size), make)


@kind(arrive="type", sound="type", fixed=False, text=True, required=("text",), events=_headline_events, busy=_headline_busy)
def headline(ctx: Ctx, el: Element) -> None:
    """A question or a takeaway in heavy type, typed on and filling its box, the words marked `*like this*` in the accent.

    Fields: `text` (required); `kicker` (a small accent label over it, such
    as "THE QUESTION"); `size` (the largest px, 136 vertical, 120
    horizontal); `v` (where the block sits, 0 top to 1 bottom, 0.42);
    `underline` (an accent stroke under the last line once typed, true);
    `per_letter` (frames, 0.6); `place`, `area`, `box`, `dx`, `dy`,
    `scale`: as `bars`. A headline shows no data, so it takes no source.
    Example: `{"id": "q", "kind": "headline", "at": "start", "until": "end", "place": "a", "kicker": "The question",
    "text": "How did we reach *eight billion?*"}`
    """
    begun = begin(ctx, el, footer=False)
    if begun is None:
        return
    plot, lay = begun
    body = lay["body"]
    hl = ctx.piece(("headline-layout", el.id, ctx.size), lambda: _headline_layout(ctx, el, body))
    age = ctx.ft - el.at
    s = sizes(ctx)
    y = hl["top"]
    if el.get("kicker"):
        text = str(el.get("kicker")).upper()
        size = s["kicker"] + 4
        piece = ctx.piece(("kicker", el.id, size), lambda: core.text_piece(text, LABEL, size, ctx.color("accent"), tracking=size * 0.12))
        plot.lay(piece, body.x0 - 2, y - 22, anchor=(0, 1), key="kicker", age=age)
    per = float(el.get("per_letter", 0.6))
    shown = int(age / per) + 1 if age >= 0 else 0
    for i, words in enumerate(hl["lines"]):
        if shown <= 0:
            break
        length = len(" ".join(w for w, _ in words))
        piece = rich_line_piece(ctx, el, i, words, min(shown, length), hl["size"])
        plot.lay(piece, body.x0 - 2, y + i * hl["step"] - 2, anchor=(0, 0), key=("line", i))
        shown -= length + 1
    done = ctx.ft - (el.at + _headline_typing(el))
    if el.get("underline", True) and done >= 0 and hl["lines"]:
        last = hl["lines"][-1]
        width = core.text_width(" ".join(w for w, _ in last), TITLE, hl["size"])
        ascent, _ = core.line_metrics(TITLE, hl["size"])
        uy = y + (len(hl["lines"]) - 1) * hl["step"] + ascent + hl["size"] * 0.16
        plot.ink(core.underline_path(body.x0, body.x0 + width, uy, seed=el.seed, sag=5), ctx.color("accent"), 14, reveal=core.clamp01((done + 1) / 10), key="underline")


# ---------------------------------------------------------------- the style's check


def field_problems(el: Element, scene: Any) -> list[str]:
    """What a chart's own fields hold that its kind cannot draw, each `field: why`, read the way the kind reads them.

    A value below zero is refused where nothing can show it: a donut's
    share, a race's bar, and a compare's block all start at zero. A units
    icon the library refuses is named with the near misses it offers
    (`resolve_icon`). A bad cue is left to the engine's own check, which
    names it already.
    """
    out = []
    try:
        area_fractions(el.get("area", "full"))
    except ValueError as e:
        out.append(str(e))
    try:
        if el.kind in ("bars", "donut"):
            items = data_items(el)
            if el.kind == "donut":
                out += [f"data[{i}].value: {it['value']:g} is negative; a donut's shares are parts of a whole, so each value is zero or more" for i, it in enumerate(items) if it["value"] < 0]
        elif el.kind == "line":
            line_points(el)
            x_ticks(el, {})
        elif el.kind == "number":
            numeric(el.get("value"), "value")
            numeric(el.get("from", 0), "from")
        elif el.kind == "race":
            race_keys(el, scene)
            for i, key in enumerate(el.get("keys")):
                out += [f"keys[{i}].values.{name}: {float(v):g} is negative; a race's bars start at zero, so each value is zero or more" for name, v in key["values"].items() if float(v) < 0]
        elif el.kind == "units":
            unit_counts(el)
        elif el.kind == "compare":
            for name, side in zip(("left", "right"), compare_sides(el)):
                if float(side["value"]) < 0:
                    out.append(f"{name}.value: {float(side['value']):g} is negative; a compare's blocks stand on one baseline, so each value is zero or more")
    except ValueError as e:
        out.append(str(e))
    except KeyError:
        pass
    icon = str(el.get("icon", "person"))
    if el.kind == "units" and icon not in BUILT_IN_UNITS:
        try:
            resolve_icon(icon)
        except KeyError as e:
            out.append(f"icon: {e.args[0]}")
    return out


def layout_problems(ctx: Ctx, el: Element) -> list[str]:
    """The words a chart's layout cuts at the scene's size, each `field: why`: a deck, a source, or a column's label too long even in smaller type (`fitted_lines`)."""
    try:
        box = chart_box(ctx, el)
    except KeyError:
        # An unknown place, which the engine's own check names
        return []
    lay = chrome(ctx, el, box, footer=el.kind != "headline")
    cut = list(lay["cut"])
    if el.kind == "bars":
        cut += _bars_layout(ctx, el, lay["body"])["cut"]
    return [f'{field}: too long to fit, even in smaller type; "{words}" is cut off, so shorten it' for field, words in cut]


def chart_problems(scene: Any) -> list[str]:
    """The chart style's own check of a loaded scene, one sentence each, which `cutroom motion check` lists with the engine's.

    Each chart's fields are read as its kind reads them (`field_problems`),
    so the author is told in words what a draw would fail on; a chart whose
    fields all read is then laid out at the scene's size, once and without
    drawing, and any words it cuts are named (`layout_problems`).
    """
    out = []
    ctx = None
    for el in scene.elements:
        if el.kind not in KINDS:
            continue
        found = field_problems(el, scene)
        if not found:
            ctx = ctx or Ctx(scene, np.zeros((1, 1, 3), np.float32), 0, scene.world.home(), core.PieceCache())
            found = layout_problems(ctx, el)
        out += [f'elements[{el.index}] (id "{el.id}").{problem}' for problem in found]
    return out


# ---------------------------------------------------------------- demo and skeleton

DEMO_SOURCE = "Our World in Data, from UN World Population Prospects 2024"
DEMO_HISTORY = "Our World in Data, from HYDE 3.3 and UN World Population Prospects 2024"
DEMO_TEXT = (
    "How did the world reach eight billion people? "
    "In twenty twenty-three, we numbered eight point oh nine billion. "
    "For centuries, the line barely moved. After nineteen fifty, it shot up. "
    "The second billion took one hundred and twenty-two years. The eighth took just twelve. "
    "Now watch the giants race. China led for decades, but by twenty twenty-three, India had passed it. "
    "Asia is home to fifty-nine percent of everyone. "
    "More than one in three people live in India or China. "
    "Africa grew from two hundred twenty-eight million to nearly one point five billion. "
    "A new billion now arrives about every twelve years."
)
"""The demo's made-up narration; every number in it is the demo data's, from the sources named on its charts."""

# World population in billions, by year (Our World in Data's series: HYDE before 1950, the UN after)
DEMO_WORLD = [
    [1800, 0.98], [1850, 1.28], [1900, 1.63], [1950, 2.49], [1960, 3.02], [1970, 3.69],
    [1980, 4.45], [1990, 5.33], [2000, 6.17], [2010, 7.02], [2023, 8.09],
]
# The largest countries in millions, mid-year (UN World Population Prospects 2024)
DEMO_RACE = {
    "1950": {"China": 544.0, "India": 346.3, "United States": 154.2, "Russia": 103.4, "Japan": 86.4, "Germany": 69.8, "Indonesia": 68.8, "Brazil": 53.4, "Bangladesh": 41.2, "Nigeria": 37.3, "Pakistan": 35.8},
    "1975": {"China": 916.1, "India": 611.3, "United States": 219.1, "Russia": 134.1, "Indonesia": 131.8, "Japan": 113.3, "Brazil": 107.6, "Germany": 78.7, "Bangladesh": 77.9, "Pakistan": 69.5, "Nigeria": 63.4},
    "2000": {"China": 1269.6, "India": 1057.9, "United States": 281.5, "Indonesia": 216.1, "Brazil": 174.0, "Pakistan": 154.9, "Russia": 146.7, "Bangladesh": 134.5, "Japan": 127.0, "Nigeria": 126.4, "Germany": 81.8},
    "2023": {"India": 1438.1, "China": 1422.6, "United States": 343.5, "Indonesia": 281.2, "Pakistan": 247.5, "Nigeria": 227.9, "Brazil": 211.1, "Bangladesh": 171.5, "Russia": 145.4, "Japan": 124.4, "Germany": 84.5},
}


def demo() -> tuple[dict, dict]:
    """How the world reached eight billion: every kind of the style on one page, with real numbers and made-up timing."""
    # A narrator who lets each number land before the next sentence
    timing = fake_timing(DEMO_TEXT, stop=0.75)
    def at(word: str, off: int = 0, nth: int = 0, **more: Any) -> dict:
        return {"word": word, "off": off, "nth": nth, **more}

    def move(view: str, word: str, off: int = -16, nth: int = 0, dur: int = 16, arc: float = 0.0) -> dict:
        return {"at": at(word, off, nth), "view": view, "dur": dur, "ease": "smoother", "arc": arc}

    scene = {
        "world": {"panels": ["question", "now", "climb", "pace", "race", "where", "share", "africa", "end"]},
        "camera": [
            {"at": "start", "view": "question"},
            move("now", "in", -10),
            move("climb", "centuries", -12),
            move("pace", "second", -8, dur=22, arc=0.35),
            move("race", "watch", -14),
            move("where", "asia", -16),
            move("share", "more", -16, dur=22, arc=0.35),
            move("africa", "africa", -14),
            move("end", "new", -16),
            {"at": at("every", 0), "view": "page", "dur": 40, "ease": "smoother"},
        ],
        "beats": [
            {"at": "start", "title": "The question"},
            {"at": at("in", -10), "title": "The number"},
            {"at": at("centuries", -12), "title": "The trend"},
            {"at": at("second", -8), "title": "The pace"},
            {"at": at("watch", -14), "title": "The race"},
            {"at": at("asia", -16), "title": "Where"},
            {"at": at("more", -16), "title": "The share"},
            {"at": at("africa", -14), "title": "The comparison"},
            {"at": at("new", -16), "title": "The takeaway"},
        ],
        "elements": [
            {"id": "q", "kind": "headline", "at": "start", "until": "end", "place": "question", "kicker": "The question", "text": "How did the world reach *eight billion* people?"},
            {
                "id": "n", "kind": "number", "at": at("in", 0), "start": at("numbered", 0), "end": at("nine", 0, edge="end"), "until": "end", "place": "now",
                "kicker": "World population, 2023", "value": 8.09, "decimals": 2, "label": "billion people", "source": DEMO_SOURCE,
            },
            {
                "id": "l", "kind": "line", "at": at("centuries", 2), "end": at("up", 0, edge="end"), "until": "end", "place": "climb",
                "kicker": "World population", "title": "Two centuries of people", "deck": "Billions, 1800 to 2023", "suffix": " bn", "decimals": 1,
                "points": DEMO_WORLD, "x_labels": [1800, 1900, 1950, 2023], "source": DEMO_HISTORY,
                "annotations": [{"x": 1950, "text": "then it took off", "rise": 150}],
            },
            {
                "id": "b", "kind": "bars", "at": at("second", -2), "until": "end", "place": "pace", "highlight": "8th",
                "kicker": "One more billion", "title": "Years each billion took", "deck": "From the year the last was reached",
                "suffix": " yrs", "source": DEMO_HISTORY,
                "data": [
                    {"label": "2nd", "value": 122, "at": at("hundred", 0)}, {"label": "3rd", "value": 33, "at": at("years", 0)},
                    {"label": "4th", "value": 15}, {"label": "5th", "value": 12}, {"label": "6th", "value": 11}, {"label": "7th", "value": 12},
                    {"label": "8th", "value": 12, "at": at("eighth", 0)},
                ],
            },
            {
                "id": "r", "kind": "race", "at": at("watch", 0), "until": "end", "place": "race", "highlight": "India",
                "kicker": "The giants", "title": "Most populous countries", "deck": "Millions of people", "source": DEMO_SOURCE,
                "keys": [
                    {"at": at("race", 0), "label": "1950", "values": DEMO_RACE["1950"]},
                    {"at": at("led", 0), "label": "1975", "values": DEMO_RACE["1975"]},
                    {"at": at("but", 0), "label": "2000", "values": DEMO_RACE["2000"]},
                    {"at": at("india", 4), "label": "2023", "values": DEMO_RACE["2023"]},
                ],
            },
            {
                "id": "d", "kind": "donut", "at": at("asia", -2), "until": "end", "place": "where", "highlight": "Asia",
                "kicker": "Where we live", "title": "The world by continent", "deck": "Share of 8.09 billion people, 2023", "source": DEMO_SOURCE,
                "data": [
                    {"label": "Asia", "value": 4776.7}, {"label": "Africa", "value": 1479.7}, {"label": "Americas", "value": 1041.8},
                    {"label": "Europe", "value": 747.0}, {"label": "Oceania", "value": 45.6},
                ],
            },
            {
                "id": "u", "kind": "units", "at": at("more", -2), "mark": at("india", 0, 1), "until": "end", "place": "share",
                "kicker": "India and China", "title": "More than one in three people", "total": 100, "count": 35, "icon": "person",
                "label": "35 in 100", "source": DEMO_SOURCE,
            },
            {
                "id": "c", "kind": "compare", "at": at("africa", -2), "until": "end", "place": "africa", "suffix": "M",
                "kicker": "Africa", "title": "Six and a half times as many", "deck": "Millions of people",
                "left": {"label": "1950", "value": 227.8, "at": at("two", 0)}, "right": {"label": "2023", "value": 1479.7, "at": at("nearly", 0)}, "source": DEMO_SOURCE,
            },
            {"id": "t", "kind": "headline", "at": at("new", -2), "until": "end", "place": "end", "kicker": "The takeaway", "text": "A new billion about every *twelve years.*"},
        ],
    }
    return scene, timing


def skeleton(size: tuple[int, int]) -> dict:
    """What a new Chart Story starts with: a page of three panels, the camera on the first, and a bar chart to copy."""
    return {
        "world": {"panels": ["one", "two", "three"]},
        "camera": [{"at": "start", "view": "one"}],
        "elements": [
            {
                "id": "b1", "kind": "bars", "at": "start", "until": "end", "place": "one", "title": "Your chart's title",
                "source": "Who published it, year", "highlight": "B", "data": [{"label": "A", "value": 10}, {"label": "B", "value": 24}],
            }
        ],
    }


KINDS = {
    "bars": bars,
    "line": line,
    "donut": donut,
    "number": number,
    "race": race,
    "units": units,
    "compare": compare,
    "headline": headline,
}
"""The style's kinds by name."""

STYLE = Style(
    name="chart",
    title="Chart Story",
    summary="Charts that build on their words across one page: bars, lines, donuts, counting numbers, a bar race, unit grids, and comparisons, every number sourced.",
    palette=PALETTE,
    kinds=KINDS,
    build_world=build_world,
    demo=demo,
    grain={"amount": 0.03, "specks": 160, "seed": 23},
    twos=True,
    boil=(1.5, 0.4),
    fonts={"title": "heavy", "label": "type-bold", "note": "hand", "body": "type"},
    skeleton=skeleton,
    drift=0.004,
    problems=chart_problems,
)
