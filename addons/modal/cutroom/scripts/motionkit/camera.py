# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""One camera over one world: keys that move it, punches and shakes on cues, and the mip pyramid it looks through.

A camera is a list of moves, each starting on a cue and lasting `dur`
frames, from wherever the camera is when it starts to the view the key names.
Time is eased (smoothstep by default) and zoom is interpolated in log space,
so a fly from a continent to a street feels as steady at the end as at the
start; `arc` lifts the camera mid-move (zooms out and back in), as a flight
between two far places wants. A move that starts while another is still
running starts from where that one has got to, so keys never jump.

Punches and shakes are impulses on cues: a punch is a quick zoom in that
holds and eases back, a shake a decaying jitter of the center in screen
pixels. Both ride on top of the moves. `drift` is a slow breath of the zoom
and center, a small fraction, so a held shot is never quite still; it is a
sine, not a ramp, so it never grows with a video's length.

The camera rests at a frame when no corner of the frame moves more than
`REST_PX` on screen from it to the next (`Camera.resting`). A style's
breathing drift stays well under it (under half a pixel a frame at the
strongest drift a style uses); a pan, a zoom, a punch's attack, or a shake
is over it. The checks read text only where the camera rests, since text a
moving camera carries past the edge is the move, not a mistake.

A world drawn once at a high resolution is looked at through a `Pyramid`:
the picture and its halvings. A view picks the level whose pixels are just
larger than the screen's and warps it with one affine transform, so any zoom
costs one warp of the frame, never a resample of the whole world. A board on
a wall (`framed_world`) is such a picture, sized from what a scene puts on it
and grown to fill every close shot its camera keys take (`camera_reach`), so
only a shot of the whole board shows its frame. A piece a style draws once (a
pinned photo, finished marker ink) works the same way: drawn at the scene's
deepest zoom (`master_scale`), kept at resolutions a `LADDER` step apart, and
warped from the smallest one at least as fine as the zoom (`rung`).
"""

from __future__ import annotations

import bisect
import math
from typing import Any, Callable, NamedTuple, Sequence

import cv2
import numpy as np

from .core import EASES, Color, View, World, clamp01, hash01, resolve, safe_box, signed, smoothstep

# How far, in screen px, a corner of the frame may move from one frame to the next while the camera counts as resting
REST_PX = 1.0


class Move(NamedTuple):
    """A camera move: from wherever the camera is at `start` to `view` over `dur` frames."""

    start: int
    dur: int
    view: View
    ease: str = "smooth"
    arc: float = 0.0


class Impulse(NamedTuple):
    """A punch or a shake: when, for how long, and how much (a zoom factor or screen pixels)."""

    start: int
    dur: int
    amount: float


def lerp_view(a: View, b: View, t: float, arc: float = 0.0) -> View:
    """The view a fraction `t` of the way from `a` to `b`: center straight, zoom in log space, lifted by `arc` midway."""
    la, lb = math.log(max(a.zoom, 1e-6)), math.log(max(b.zoom, 1e-6))
    lz = la + (lb - la) * t
    if arc:
        lz += math.log(max(1e-3, 1 - clamp01(arc))) * math.sin(math.pi * t)
    return View(a.cx + (b.cx - a.cx) * t, a.cy + (b.cy - a.cy) * t, math.exp(lz))


class Camera:
    """The camera of a scene: where it looks at any frame.

    `home` is the view before any move; `moves` are sorted by start.
    `at(f)` costs a binary search, so a camera with thousands of keys is
    as quick as one with two.
    """

    def __init__(
        self,
        home: View,
        moves: Sequence[Move] = (),
        punches: Sequence[Impulse] = (),
        shakes: Sequence[Impulse] = (),
        drift: float = 0.0,
        seed: int = 0,
        fps: int = 30,
    ):
        self.home = home
        self.moves = sorted(moves, key=lambda m: m.start)
        self.punches = sorted(punches, key=lambda p: p.start)
        self.shakes = sorted(shakes, key=lambda p: p.start)
        self.drift = drift
        self.seed = seed
        self.fps = fps
        self._starts = [m.start for m in self.moves]
        self._from: list[View] = []
        for i, m in enumerate(self.moves):
            self._from.append(self._base(m.start, i))

    def _base(self, f: float, upto: int | None = None) -> View:
        """The view the moves alone give at frame `f`, using only the first `upto` of them."""
        n = len(self.moves) if upto is None else upto
        i = bisect.bisect_right(self._starts, f, 0, n) - 1
        if i < 0:
            return self.home
        m = self.moves[i]
        start = self._from[i] if i < len(self._from) else self.home
        if m.dur <= 0 or m.ease == "cut":
            return m.view
        t = clamp01((f - m.start) / m.dur)
        if t >= 1:
            return m.view
        e = EASES.get(m.ease, smoothstep)(t)
        return lerp_view(start, m.view, e, m.arc)

    def at(self, f: float) -> View:
        """The view at frame `f`, with punches, shakes, and drift on top of the moves."""
        v = self._base(f)
        zoom = v.zoom * self.punch(f)
        cx, cy = v.cx, v.cy
        sx, sy = self.shake(f)
        if self.drift:
            period = self.fps * 9.0
            zoom *= 1 + self.drift * (0.5 + 0.5 * math.sin(2 * math.pi * f / period + 1.3))
            sx += self.drift * 300 * math.sin(2 * math.pi * f / (period * 1.37))
            sy += self.drift * 200 * math.cos(2 * math.pi * f / (period * 1.61))
        return View(cx - sx / zoom, cy - sy / zoom, zoom)

    def breath(self, size: Sequence[int]) -> tuple[float, float]:
        """How far the drift can carry an edge of the frame, in screen px across and down: its zoom on the half frame plus its sway."""
        return self.drift * (size[0] / 2 + 300), self.drift * (size[1] / 2 + 200)

    def punch(self, f: float) -> float:
        """The zoom factor the punches give at frame `f`: in over four frames, held, out over the last six."""
        factor = 1.0
        for p in _live(self.punches, f):
            age = f - p.start
            attack = min(4, max(1, p.dur // 3))
            release = min(6, max(1, p.dur - attack))
            if age < attack:
                k = 1 - (1 - age / attack) ** 3
            elif age < p.dur - release:
                k = 1.0
            else:
                k = 1 - smoothstep((age - (p.dur - release)) / release)
            factor *= 1 + (p.amount - 1) * k
        return factor

    def shake(self, f: float) -> tuple[float, float]:
        """The screen offset the shakes give at frame `f`: a new direction every frame, dying away over the shake."""
        x = y = 0.0
        for s in _live(self.shakes, f):
            age = f - s.start
            decay = (1 - age / s.dur) ** 2
            x += signed(self.seed, "shake", s.start, int(f), "x") * s.amount * decay
            y += signed(self.seed, "shake", s.start, int(f), "y") * s.amount * decay
        return x, y

    def motion_px(self, f: int, size: Sequence[int]) -> float:
        """How far the frame's corners move on screen from frame `f` to the next, in px: the largest of the four."""
        now, then = self.at(f), self.at(f + 1)
        w, h = size
        worst = 0.0
        for corner in ((0.0, 0.0), (w, 0.0), (0.0, h), (w, h)):
            sx, sy = to_screen(then, to_world(now, corner, size), size)
            worst = max(worst, math.hypot(sx - corner[0], sy - corner[1]))
        return worst

    def resting(self, f: int, size: Sequence[int]) -> bool:
        """Whether the camera is still at frame `f`: no corner of the frame moves more than `REST_PX` to the next frame."""
        return self.motion_px(f, size) <= REST_PX

    def moving(self) -> list[tuple[int, int]]:
        """The spans of frames in which the camera moves, punches, or shakes."""
        spans = [(m.start, m.start + max(1, m.dur)) for m in self.moves if m.ease != "cut"]
        spans += [(p.start, p.start + p.dur) for p in self.punches]
        spans += [(s.start, s.start + s.dur) for s in self.shakes]
        return sorted(spans)


def _live(items: Sequence[Impulse], f: float) -> list[Impulse]:
    """The impulses running at frame `f` (they are few, and short)."""
    return [p for p in items if p.start <= f < p.start + p.dur]


def to_screen(view: View, point: Any, size: Sequence[int], origin: Sequence[float] = (0.0, 0.0)) -> Any:
    """World pixels as screen pixels: `(world - center) * zoom + (half the frame + origin)`.

    `point` is one point, giving a pair of floats, or an array of them
    (`... x 2`), giving an array. `origin` shifts the result in screen
    pixels: a leaving element's rise, a mask's corner, or `(-0.5, -0.5)`
    for OpenCV, whose pixel centers lie on integers.
    """
    ox, oy = size[0] / 2 + origin[0], size[1] / 2 + origin[1]
    if isinstance(point, np.ndarray):
        return (point - (view.cx, view.cy)) * view.zoom + (ox, oy)
    return (point[0] - view.cx) * view.zoom + ox, (point[1] - view.cy) * view.zoom + oy


def to_world(view: View, point: Sequence[float], size: Sequence[int]) -> tuple[float, float]:
    """A screen point as world pixels."""
    return (
        (point[0] - size[0] / 2) / view.zoom + view.cx,
        (point[1] - size[1] / 2) / view.zoom + view.cy,
    )


class Pyramid:
    """A picture and its successive halvings, so a view of any zoom warps the level nearest its own scale.

    Levels stop at 512 px on the shorter side. `render` warps one level
    with one affine transform: a level is used while it has at least as many
    pixels as the screen needs (down to half of them, so the warp never
    shrinks by more than two and does not shimmer); the full picture is used,
    and magnified, at any zoom above 1.
    """

    def __init__(self, image: np.ndarray, border: Color = (0.0, 0.0, 0.0)):
        if image.dtype != np.uint8 or image.ndim != 3 or image.shape[2] != 3:
            raise ValueError("a world picture is uint8, H x W x 3")
        self.levels = [image]
        while min(self.levels[-1].shape[:2]) > 512:
            self.levels.append(cv2.pyrDown(self.levels[-1]))
        self.border = tuple(int(round(v)) for v in border)

    def level_for(self, zoom: float) -> int:
        """The level a zoom is drawn from."""
        if zoom >= 1:
            return 0
        return max(0, min(len(self.levels) - 1, int(math.floor(math.log2(1 / zoom)))))

    def render(self, canvas: np.ndarray, view: View) -> None:
        """Fill a float canvas with the world as `view` sees it."""
        H, W = canvas.shape[:2]
        level = self.level_for(view.zoom)
        img = self.levels[level]
        k = 2**level
        m = view.zoom * k
        # Level pixel i covers world pixels from k*i; its center is k*i + (k - 1) / 2
        off = (k - 1) / 2
        tx = (off - view.cx) * view.zoom + W / 2
        ty = (off - view.cy) * view.zoom + H / 2
        mat = np.array([[m, 0, tx], [0, m, ty]], np.float32)
        out = cv2.warpAffine(img, mat, (W, H), flags=cv2.INTER_LINEAR, borderMode=cv2.BORDER_CONSTANT, borderValue=self.border)
        np.copyto(canvas, out, casting="unsafe")


class PictureWorld(World):
    """A world drawn once as a picture, looked at through its mip pyramid.

    A style that paints its whole world in advance (a corkboard, a
    whiteboard) makes the picture in `build_world` and returns one of these
    (`framed_world` makes a board on a wall); the edge color fills anything
    a view shows past the picture, though a world should extend well past
    any shot. The picture's top-left corner sits at `origin` in world
    pixels, so a scene's places are used as given wherever the picture
    starts; `home` is the view before any camera key.
    """

    def __init__(
        self,
        image: np.ndarray,
        *,
        frame: Sequence[int],
        home: Any,
        views: dict[str, Any] | None = None,
        places: dict[str, Sequence[float]] | None = None,
        background: Color = (0.0, 0.0, 0.0),
        origin: tuple[float, float] = (0.0, 0.0),
    ):
        super().__init__(image.shape[1], image.shape[0], frame=frame, background=background, views=views, places=places)
        self.pyramid = Pyramid(image, background)
        self.origin = origin
        self._home = home

    def draw(self, canvas: np.ndarray, view: View, f: int) -> None:
        """Warp the pyramid level the view's zoom needs onto the canvas, moved by the picture's origin."""
        self.pyramid.render(canvas, View(view.cx - self.origin[0], view.cy - self.origin[1], view.zoom))

    def home(self) -> View:
        """The view before any camera key."""
        return self.view(self._home)


# ---------------------------------------------------------------- pieces drawn once for every zoom

LADDER = 1.5
"""How much smaller each kept resolution of a piece drawn once is than the one before."""


def deepest_zoom(scene: Any) -> float:
    """The closest a scene's camera comes, punches and drift included."""
    return max(scene.camera.at(f).zoom for f in range(0, scene.frames, 2))


def master_scale(zoom: float) -> float:
    """The resolution a piece is drawn at once: its deepest zoom, in quarter steps, from 1 to 3."""
    return min(3.0, max(1.0, math.ceil(zoom * 4) / 4))


def rung(zoom: float, master: float) -> int:
    """Which step down the ladder a zoom is drawn from: the smallest kept resolution at least as fine as the zoom."""
    if zoom >= master:
        return 0
    return int(math.floor(math.log(master / zoom) / math.log(LADDER)))


# ---------------------------------------------------------------- a board on a wall


def framed_view(paper: np.ndarray, size: tuple[int, int], room: float = 1.45, closest: float = 2.4) -> dict:
    """A view of one piece: its corners (`paper`, N x 2 world pixels) with room around them fitted to the safe area, never closer than `closest`."""
    x0, y0 = paper.min(axis=0)
    x1, y1 = paper.max(axis=0)
    cx, cy = (x0 + x1) / 2, (y0 + y1) / 2
    safe = safe_box(size)
    half_w, half_h = (x1 - x0) * room / 2, (y1 - y0) * room / 2
    grow = max(1.0, min(safe.w / (2 * half_w), safe.h / (2 * half_h)) / closest)
    half_w, half_h = half_w * grow, half_h * grow
    return {"box": [float(cx - half_w), float(cy - half_h), float(cx + half_w), float(cy + half_h)]}


def camera_reach(scene: dict, size: tuple[int, int], views: dict[str, Any], skip: tuple[str, ...] = ("wide", "board")) -> tuple[float, float, float, float] | None:
    """What a scene's camera keys show at a frame size, as one world rectangle, so a board can be made to fill every close shot.

    Each key's view (a box, a place and zoom, or a named view) is worked out
    as the camera will see it and grown by 4% for the drift and shakes; the
    views named in `skip` are left out, since a shot of the whole board is
    meant to show its frame. Nothing is returned where no key shows anything
    this can work out.
    """
    probe = World(1, 1, frame=size, views=views)
    rects = []
    for key in scene.get("camera") or []:
        spec = key.get("view") if isinstance(key, dict) else None
        if spec is None or (isinstance(spec, str) and spec in skip):
            continue
        if isinstance(spec, dict) and "box" not in spec and "zoom" not in spec:
            continue
        if isinstance(spec, dict) and isinstance(spec.get("at"), str):
            at = resolve(scene, spec["at"])
            spec = {**spec, "at": list(at)} if at is not None else None
        try:
            v = probe.view(spec)
        except (KeyError, TypeError, ValueError):
            continue
        half_w, half_h = size[0] / 2 / v.zoom * 1.04, size[1] / 2 / v.zoom * 1.04
        rects.append((v.cx - half_w, v.cy - half_h, v.cx + half_w, v.cy + half_h))
    if not rects:
        return None
    arr = np.array(rects, np.float64)
    return float(arr[:, 0].min()), float(arr[:, 1].min()), float(arr[:, 2].max()), float(arr[:, 3].max())


def framed_world(scene: dict, size: tuple[int, int], extent: tuple[float, float, float, float], views: dict[str, Any], *, pad: float, margin: float, border: int, paint: Callable[[int, int, tuple[int, int, int, int]], np.ndarray], background: Color) -> PictureWorld:
    """A board in a frame on a wall, sized from what a scene puts on it, as one picture world.

    The board reaches `margin` past `extent` (what the scene puts on it,
    left, top, right, bottom), and further where a camera key's shot would
    otherwise see past it (`camera_reach`), so only `wide` and `board` show
    its frame; the frame is `border` wide, and the wall goes on as far as a
    view of the whole board can see. `paint(width, height, inner)` paints
    the picture, `inner` being the board's rectangle in its pixels. Views:
    `wide` (the extent with `pad` of its size around it, also the home
    view), the given `views`, and `board` (the whole board in its frame);
    place `center` is the middle of the extent.
    """
    pad_x, pad_y = (extent[2] - extent[0]) * pad, (extent[3] - extent[1]) * pad
    views = {"wide": {"box": [extent[0] - pad_x, extent[1] - pad_y, extent[2] + pad_x, extent[3] + pad_y]}, **views}
    left, top = extent[0] - margin, extent[1] - margin
    right, bottom = extent[2] + margin, extent[3] + margin
    reach = camera_reach(scene, size, views)
    if reach is not None:
        left, top = min(left, reach[0]), min(top, reach[1])
        right, bottom = max(right, reach[2]), max(bottom, reach[3])
    bw, bh = right - left + 2 * border, bottom - top + 2 * border
    safe = safe_box(size)
    zoom = min(safe.w / bw, safe.h / bh)
    reach_x = max(0.0, size[0] / zoom - bw) / 2 + 120
    reach_y = max(0.0, size[1] / zoom - bh) / 2 + 120
    origin = (left - border - reach_x, top - border - reach_y)
    w, h = int(math.ceil(bw + 2 * reach_x)), int(math.ceil(bh + 2 * reach_y))
    inner = (int(round(left - origin[0])), int(round(top - origin[1])), int(round(right - origin[0])), int(round(bottom - origin[1])))
    views["board"] = {"box": [left - border, top - border, right + border, bottom + border]}
    center = ((extent[0] + extent[2]) / 2, (extent[1] + extent[3]) / 2)
    return PictureWorld(paint(w, h, inner), frame=size, views=views, places={"center": center}, background=background, origin=origin, home=views["wide"])


def fly_seed(text: str) -> int:
    """A camera's seed from a scene's name, so two scenes shake differently."""
    return int(hash01("camera", text) * 1e9)
