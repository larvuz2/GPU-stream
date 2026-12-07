# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""SVG line drawings as stroke polylines: what a pen would trace, in the order the file draws it.

A line icon is a list of strokes, not a picture: the Whiteboard Sketch draws
each one with a marker, so this module turns an SVG's drawing elements into
polylines a renderer can reveal along their length. It reads the subset line
icons use and nothing else:

- `path` with every command of the SVG path grammar, absolute and relative:
  `M L H V C S Q T A Z`. Each `M` (and each command after a `Z`) starts a new
  stroke. Curves and arcs are flattened to points no farther apart than the
  `step` asked for, so a stroke's points are dense enough to reveal smoothly.
- `circle`, `ellipse`, `rect` (with `rx`/`ry` corners, completed and clamped
  as the SVG specification says), `line`, `polyline`, and `polygon`.

The path grammar is read with a cursor rather than a regular expression,
because two of its forms defeat a tokenizer: numbers run together
(`.5.5` is two numbers, `1-2` is two) and an arc's two flags are single
characters that may touch the number after them (`a1 1 0 000 7` is
`a 1 1 0 0 0 0 7`). An arc is converted from its endpoint form to its center
form by the specification's own steps (out-of-range radii scaled up until the
arc exists, a zero radius drawn as a straight line).

Nothing here needs NumPy: points are tuples of floats, so the parser can be
read and tested on its own. Transforms and fills are not read (line icons use
neither); a fill is drawn as its outline.
"""

from __future__ import annotations

import math
import xml.etree.ElementTree as ElementTree
from dataclasses import dataclass, field

Point = tuple[float, float]

_COMMANDS = set("MmLlHhVvCcSsQqTtAaZz")
_ARGS = {"M": 2, "L": 2, "H": 1, "V": 1, "C": 6, "S": 4, "Q": 4, "T": 2, "A": 7, "Z": 0}


@dataclass
class Stroke:
    """One pen stroke: a polyline in drawing order, and whether it returns to its start."""

    points: list[Point]
    closed: bool = False

    def length(self) -> float:
        """The stroke's length along its points."""
        return sum(
            math.dist(a, b) for a, b in zip(self.points, self.points[1:])
        )


@dataclass
class Drawing:
    """The strokes of one SVG document in document order, with its view box."""

    strokes: list[Stroke] = field(default_factory=list)
    box: tuple[float, float, float, float] = (0.0, 0.0, 24.0, 24.0)


class PathError(ValueError):
    """Path data that the SVG grammar does not allow."""


class _Cursor:
    """A reading position in path data, for the grammar's numbers, flags, and command letters."""

    def __init__(self, text: str) -> None:
        self.text = text
        self.i = 0

    def skip(self) -> None:
        """Move past whitespace and at most one comma between values."""
        text = self.text
        while self.i < len(text) and text[self.i] in " \t\r\n,":
            self.i += 1

    def done(self) -> bool:
        """Whether nothing but separators is left."""
        self.skip()
        return self.i >= len(self.text)

    def command(self) -> str | None:
        """The command letter at the cursor, consumed, or None when a number comes next."""
        self.skip()
        if self.i < len(self.text) and self.text[self.i] in _COMMANDS:
            self.i += 1
            return self.text[self.i - 1]
        return None

    def at_number(self) -> bool:
        """Whether a number (or an arc flag) starts at the cursor."""
        self.skip()
        return self.i < len(self.text) and self.text[self.i] in "+-.0123456789"

    def flag(self) -> int:
        """An arc flag: one character, `0` or `1`, which may touch what follows it."""
        self.skip()
        if self.i < len(self.text) and self.text[self.i] in "01":
            self.i += 1
            return int(self.text[self.i - 1])
        raise PathError(f"expected an arc flag at {self.i} in {self.text!r}")

    def number(self) -> float:
        """A number in the grammar's form: sign, digits, one point, an exponent; it ends where a second point or sign starts."""
        self.skip()
        text, start = self.text, self.i
        i = start
        if i < len(text) and text[i] in "+-":
            i += 1
        digits = 0
        while i < len(text) and text[i].isdigit():
            i += 1
            digits += 1
        if i < len(text) and text[i] == ".":
            i += 1
            while i < len(text) and text[i].isdigit():
                i += 1
                digits += 1
        if digits == 0:
            raise PathError(f"expected a number at {start} in {text!r}")
        if i < len(text) and text[i] in "eE":
            j = i + 1
            if j < len(text) and text[j] in "+-":
                j += 1
            if j < len(text) and text[j].isdigit():
                while j < len(text) and text[j].isdigit():
                    j += 1
                i = j
        self.i = i
        return float(text[start:i])


def _segments(length: float, step: float) -> int:
    """How many pieces a curve of about `length` is cut into so no piece is longer than `step`."""
    return max(2, math.ceil(length / max(step, 1e-6)))


def cubic(p0: Point, p1: Point, p2: Point, p3: Point, step: float) -> list[Point]:
    """A cubic Bezier as points after `p0`, ending exactly at `p3`, no farther apart than about `step`."""
    hull = math.dist(p0, p1) + math.dist(p1, p2) + math.dist(p2, p3)
    n = _segments(hull, step)
    out = []
    for k in range(1, n + 1):
        t = k / n
        u = 1 - t
        a, b, c, d = u * u * u, 3 * u * u * t, 3 * u * t * t, t * t * t
        out.append(
            (
                a * p0[0] + b * p1[0] + c * p2[0] + d * p3[0],
                a * p0[1] + b * p1[1] + c * p2[1] + d * p3[1],
            )
        )
    out[-1] = p3
    return out


def quadratic(p0: Point, p1: Point, p2: Point, step: float) -> list[Point]:
    """A quadratic Bezier as points after `p0`, ending exactly at `p2`."""
    n = _segments(math.dist(p0, p1) + math.dist(p1, p2), step)
    out = []
    for k in range(1, n + 1):
        t = k / n
        u = 1 - t
        out.append(
            (
                u * u * p0[0] + 2 * u * t * p1[0] + t * t * p2[0],
                u * u * p0[1] + 2 * u * t * p1[1] + t * t * p2[1],
            )
        )
    out[-1] = p2
    return out


def _angle(ux: float, uy: float, vx: float, vy: float) -> float:
    """The signed angle from vector u to vector v, in radians."""
    return math.atan2(ux * vy - uy * vx, ux * vx + uy * vy)


def arc(
    p0: Point,
    rx: float,
    ry: float,
    rotation: float,
    large: int,
    sweep: int,
    p1: Point,
    step: float,
) -> list[Point]:
    """An elliptical arc in the path grammar's endpoint form, as points after `p0` ending exactly at `p1`.

    The center form is found by the SVG specification's conversion: radii
    too small to reach from one end to the other are scaled up together until
    they just do, a zero radius makes the arc a straight line, and an arc
    whose ends coincide draws nothing.
    """
    if p0 == p1:
        return []
    rx, ry = abs(rx), abs(ry)
    if rx == 0 or ry == 0:
        return [p1]
    phi = math.radians(rotation % 360.0)
    cos_p, sin_p = math.cos(phi), math.sin(phi)
    dx, dy = (p0[0] - p1[0]) / 2, (p0[1] - p1[1]) / 2
    x1 = cos_p * dx + sin_p * dy
    y1 = -sin_p * dx + cos_p * dy
    reach = (x1 * x1) / (rx * rx) + (y1 * y1) / (ry * ry)
    if reach > 1:
        scale = math.sqrt(reach)
        rx, ry = rx * scale, ry * scale
    num = rx * rx * ry * ry - rx * rx * y1 * y1 - ry * ry * x1 * x1
    den = rx * rx * y1 * y1 + ry * ry * x1 * x1
    coef = math.sqrt(max(0.0, num / den)) if den else 0.0
    if large == sweep:
        coef = -coef
    cxp, cyp = coef * rx * y1 / ry, -coef * ry * x1 / rx
    cx = cos_p * cxp - sin_p * cyp + (p0[0] + p1[0]) / 2
    cy = sin_p * cxp + cos_p * cyp + (p0[1] + p1[1]) / 2
    ux, uy = (x1 - cxp) / rx, (y1 - cyp) / ry
    vx, vy = (-x1 - cxp) / rx, (-y1 - cyp) / ry
    start = _angle(1.0, 0.0, ux, uy)
    delta = _angle(ux, uy, vx, vy)
    if not sweep and delta > 0:
        delta -= 2 * math.pi
    elif sweep and delta < 0:
        delta += 2 * math.pi
    n = _segments(abs(delta) * max(rx, ry), step)
    out = []
    for k in range(1, n + 1):
        theta = start + delta * k / n
        ex, ey = rx * math.cos(theta), ry * math.sin(theta)
        out.append((cx + cos_p * ex - sin_p * ey, cy + sin_p * ex + cos_p * ey))
    out[-1] = p1
    return out


def parse_path(d: str, step: float = 0.25) -> list[Stroke]:
    """The strokes of a path's `d` data, each subpath one stroke, curves flattened to about `step` apart.

    Raises `PathError` on data the grammar does not allow; a path that stops
    early keeps the strokes read up to that point, as a renderer would.
    """
    cur = _Cursor(d)
    strokes: list[Stroke] = []
    points: list[Point] = []
    x = y = 0.0
    start = (0.0, 0.0)
    ctrl: Point | None = None
    last = ""
    command: str | None = None

    def finish(closed: bool) -> None:
        if points:
            strokes.append(Stroke(list(points), closed))
            points.clear()

    while not cur.done():
        letter = cur.command()
        if letter is None:
            if command is None:
                raise PathError(f"path data starts without a command: {d!r}")
            if command in "Zz":
                raise PathError(f"numbers after a close in {d!r}")
            letter = {"M": "L", "m": "l"}.get(command, command)
        command = letter
        upper = letter.upper()
        relative = letter.islower()
        if upper == "Z":
            if points:
                if points[-1] != start:
                    points.append(start)
                finish(True)
            x, y = start
            ctrl, last = None, "Z"
            continue
        if not cur.at_number():
            raise PathError(f"{letter} without its numbers in {d!r}")
        ox, oy = (x, y) if relative else (0.0, 0.0)
        if upper == "A":
            rx, ry, rot = cur.number(), cur.number(), cur.number()
            large, sweep = cur.flag(), cur.flag()
            end = (cur.number() + ox, cur.number() + oy)
        else:
            values = [cur.number() for _ in range(_ARGS[upper])]
        if upper == "M":
            finish(False)
            x, y = values[0] + ox, values[1] + oy
            start = (x, y)
            points.append(start)
            ctrl, last = None, "M"
            continue
        if not points:
            points.append((x, y))
            start = (x, y)
        if upper == "L":
            x, y = values[0] + ox, values[1] + oy
            points.append((x, y))
        elif upper == "H":
            x = values[0] + ox
            points.append((x, y))
        elif upper == "V":
            y = values[0] + oy
            points.append((x, y))
        elif upper == "C":
            c1 = (values[0] + ox, values[1] + oy)
            c2 = (values[2] + ox, values[3] + oy)
            end = (values[4] + ox, values[5] + oy)
            points.extend(cubic((x, y), c1, c2, end, step))
            ctrl, (x, y) = c2, end
        elif upper == "S":
            c1 = (2 * x - ctrl[0], 2 * y - ctrl[1]) if ctrl and last in "CS" else (x, y)
            c2 = (values[0] + ox, values[1] + oy)
            end = (values[2] + ox, values[3] + oy)
            points.extend(cubic((x, y), c1, c2, end, step))
            ctrl, (x, y) = c2, end
        elif upper == "Q":
            c1 = (values[0] + ox, values[1] + oy)
            end = (values[2] + ox, values[3] + oy)
            points.extend(quadratic((x, y), c1, end, step))
            ctrl, (x, y) = c1, end
        elif upper == "T":
            c1 = (2 * x - ctrl[0], 2 * y - ctrl[1]) if ctrl and last in "QT" else (x, y)
            end = (values[0] + ox, values[1] + oy)
            points.extend(quadratic((x, y), c1, end, step))
            ctrl, (x, y) = c1, end
        elif upper == "A":
            points.extend(arc((x, y), rx, ry, rot, large, sweep, end, step))
            x, y = end
        if upper not in "CSQT":
            ctrl = None
        last = upper
    finish(False)
    return strokes


def ellipse(cx: float, cy: float, rx: float, ry: float, step: float = 0.25) -> Stroke:
    """A closed ellipse starting at its rightmost point and turning the way a path's positive sweep turns."""
    n = max(12, _segments(2 * math.pi * max(rx, ry), step))
    points = [
        (cx + rx * math.cos(2 * math.pi * k / n), cy + ry * math.sin(2 * math.pi * k / n))
        for k in range(n)
    ]
    points.append(points[0])
    return Stroke(points, True)


def rect(
    x: float,
    y: float,
    w: float,
    h: float,
    rx: float | None = None,
    ry: float | None = None,
    step: float = 0.25,
) -> Stroke:
    """A closed rectangle, its corners rounded the way the SVG specification completes and clamps `rx` and `ry`.

    A missing radius takes the other's value, and each is clamped to half
    the side it rounds, so `rx` larger than the box draws a stadium.
    """
    if rx is None and ry is None:
        rx = ry = 0.0
    elif rx is None:
        rx = ry
    elif ry is None:
        ry = rx
    rx = min(abs(rx or 0.0), w / 2)
    ry = min(abs(ry or 0.0), h / 2)
    if rx == 0 or ry == 0:
        corners = [(x, y), (x + w, y), (x + w, y + h), (x, y + h), (x, y)]
        return Stroke(corners, True)
    d = (
        f"M{x + rx},{y} H{x + w - rx} A{rx},{ry} 0 0 1 {x + w},{y + ry} "
        f"V{y + h - ry} A{rx},{ry} 0 0 1 {x + w - rx},{y + h} H{x + rx} "
        f"A{rx},{ry} 0 0 1 {x},{y + h - ry} V{y + ry} A{rx},{ry} 0 0 1 {x + rx},{y} Z"
    )
    return parse_path(d, step)[0]


def _floats(text: str) -> list[float]:
    """The numbers of a `points` attribute, in order."""
    cur = _Cursor(text)
    out = []
    while not cur.done():
        out.append(cur.number())
    return out


def _attr(node: ElementTree.Element, name: str, default: float | None = 0.0) -> float | None:
    """A numeric attribute of an element, or `default` where it is absent."""
    value = node.get(name)
    return float(value) if value is not None else default


def element_strokes(node: ElementTree.Element, step: float = 0.25) -> list[Stroke]:
    """The strokes one drawing element makes; an element this module does not draw makes none."""
    tag = node.tag.rsplit("}", 1)[-1]
    if tag == "path":
        return parse_path(node.get("d", ""), step)
    if tag == "circle":
        r = _attr(node, "r")
        return [ellipse(_attr(node, "cx"), _attr(node, "cy"), r, r, step)] if r else []
    if tag == "ellipse":
        rx, ry = _attr(node, "rx"), _attr(node, "ry")
        return [ellipse(_attr(node, "cx"), _attr(node, "cy"), rx, ry, step)] if rx and ry else []
    if tag == "rect":
        w, h = _attr(node, "width"), _attr(node, "height")
        if not w or not h:
            return []
        return [
            rect(
                _attr(node, "x"),
                _attr(node, "y"),
                w,
                h,
                _attr(node, "rx", None),
                _attr(node, "ry", None),
                step,
            )
        ]
    if tag == "line":
        a = (_attr(node, "x1"), _attr(node, "y1"))
        b = (_attr(node, "x2"), _attr(node, "y2"))
        return [Stroke([a, b])]
    if tag in ("polyline", "polygon"):
        values = _floats(node.get("points", ""))
        points = list(zip(values[0::2], values[1::2]))
        if not points:
            return []
        if tag == "polygon":
            points.append(points[0])
        return [Stroke(points, tag == "polygon")]
    return []


def parse_svg(text: str, step: float = 0.25) -> Drawing:
    """Every stroke of an SVG document in document order, with its view box (its width and height where it has none)."""
    root = ElementTree.fromstring(text)
    view = _floats(root.get("viewBox", ""))
    if len(view) == 4:
        box = (view[0], view[1], view[2], view[3])
    else:
        box = (0.0, 0.0, _attr(root, "width", 24.0), _attr(root, "height", 24.0))
    strokes: list[Stroke] = []
    for node in root.iter():
        strokes.extend(element_strokes(node, step))
    return Drawing(strokes, box)
