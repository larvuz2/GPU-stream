# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Map Story: real geography engraved on one sheet of paper that the camera flies over, from an ocean down to a harbor.

A map story tells where something happened and how it spread: a voyage, a
campaign, a trade route, a storm's track. The world is an engraved atlas
sheet of the scene's region (`motionkit.engrave`, from Natural Earth through
`motionkit.naturalearth`): hatched land, water lined along the coast, crisp
coasts, dashed borders, rivers, lakes, a dotted graticule, a compass rose,
and names in IM Fell English that fade in as the camera comes close enough
for them. Over it the story is told in four kinds, all in the accent:

- `region`: a country, state, or sea painted in, the accent multiplied over
  the engraving in a ragged sweep and cross-hatched in ink (`paint_area`).
- `route`: a line drawn on through places along great circles, at one
  weight on screen, with a ship riding its tip, an arrowhead, and a tag that
  can give its length (`route_world`, `route_km`).
- `pin`: a teardrop pin stuck in a place, its name beside it (`pin_piece`).
- `mark`: an X drawn in two strokes and a "PLACE YEAR" tag (`mark_paths`,
  `map_tag`).

The shared kinds (`card`, `letters`, `note`, `tag`, `mover`, ...) work on the
map as on any world.

**Places.** A place is a name Natural Earth knows ("Lisbon", "Plymouth,
United Kingdom", "Cape Cod", "Massachusetts", "Bay of Biscay"), a name the
scene's world lists, an element's id, or `[lon, lat]` in degrees; never
world pixels, which only the sheet knows. A view may be `{"area": NAME}` (or
`[lon0, lat0, lon1, lat1]`), fitted to the safe area, besides the usual
`{"at": place, "zoom": z}`. Zoom 1 is the region filling the frame; zoom 8
is eight times closer. `"wide"` names the zoom-1 view. A name that may mean
several places means the one a story most likely does ("Armenia" the
country, "Red Sea" the sea; `naturalearth.matches`), and `check` names each
such name, what it was taken as, and how to write each place it may mean
(`problems`).

**The world spec.** A scene's `"world"` names its region and what to engrave:

    "world": {"region": [lon0, lat0, lon1, lat1] | "France",
              "places": ["Lisbon", {"name": "Plymouth", "at": [-70.67, 41.96], "side": "left"}],
              "labels": ["Cape Cod", "Bay of Biscay"],
              "borders": "countries" | "states",
              "views": {"harbor": {"at": "Lisbon", "zoom": 6}},
              "names": true, "compass": true}

`places` are towns, each a ring and an engraved name; `labels` further
names (a sea's goes in the widest open part of it); `names` false leaves out
the countries and seas named on their own. Without a region the map is the
box round every place the scene uses, padded. The sheet is planned from the
region and every camera key, so it reaches past the edge of every shot.

**Sizes.** Pins, marks, routes, and tags keep one size on screen at any zoom
(`fixed`), since a close shot of a harbor and a whole ocean both need them
read; a region scales with the land, as it is the land. Offsets (`dx`, `dy`)
are screen pixels, so at a close zoom a few pixels are a few hundred meters.

**Names that meet.** Places draw together as the camera pulls out while
pins and marks keep their size, so the story's names share each frame's
room (`MapWorld.claim`): every pin's marker and every X on screen takes its
room first, then each name, in the scene's order, goes to the first side of
its place that is in the safe area and free (`label_sides`: right, then
left, then above or below), crossing over as the camera moves, and fades
where no side is free. A name never sits on a marker, and two names never
sit on each other.
"""

from __future__ import annotations

import math
from typing import Any, Callable, Sequence

import cv2
import numpy as np

from .. import core
from .. import engrave as eg
from .. import naturalearth as ne
from ..camera import to_screen
from ..core import Box, Color, Palette, Style, View
from ..elements import Ctx, Element, SoundEvent, kind
from ..spec import where as field_path
from ..timing import fake_timing

PALETTE = Palette(paper="#F3EEE3", ink="#1F2430", accent="#E4572E", sheet="#FBF8F1")

SUB = eg.SUB
HATCH = 11.0
"""Cross-hatching over painted land: one line every this many world pixels at zoom 1, halved each octave closer."""
COVER_SOFT = 0.05
"""How much of a side's box claimed room may cover before a story name leaves that side (`label_sides`)."""
SWEEPS = {
    "west": 0.0,
    "northwest": 45.0,
    "north": 90.0,
    "northeast": 135.0,
    "east": 180.0,
    "southeast": 225.0,
    "south": 270.0,
    "southwest": 315.0,
}
"""The side a paint sweeps in from, to the screen direction it travels in (degrees clockwise from east)."""


# ---------------------------------------------------------------------------
# Places: names, degrees, and the region
# ---------------------------------------------------------------------------


def _numbers(v: Any, n: int) -> bool:
    """Whether a value is a list of `n` plain numbers."""
    return isinstance(v, (list, tuple)) and len(v) == n and all(isinstance(x, (int, float)) and not isinstance(x, bool) for x in v)


class Gazetteer:
    """The places of one scene in degrees: its elements' ids, the names its world lists, then Natural Earth.

    The order is the scene's own (`spec.Scene.place` tries element ids
    first), so the camera keys the sheet is planned from mean what the
    elements mean when they are drawn.
    """

    def __init__(self, scene: dict):
        world = scene.get("world") or {}
        self.elements = {str(e["id"]): e for e in scene.get("elements") or [] if isinstance(e, dict) and e.get("id")}
        self.own: dict[str, tuple[float, float]] = {}
        for entry in world.get("places") or []:
            if isinstance(entry, dict) and entry.get("name") and entry.get("at") is not None:
                self.own[ne.key(str(entry["name"]))] = ne.lonlat(entry["at"])

    def lonlat(self, where: Any, depth: int = 0) -> tuple[float, float]:
        """A place as `(lon, lat)`; `KeyError` naming it where nothing matches."""
        if _numbers(where, 2):
            return float(where[0]), float(where[1])
        if isinstance(where, str):
            el = self.elements.get(where)
            if el is not None and depth < 8:
                target = el.get("place")
                if target is None and el.get("path"):
                    target = el.get("path")[-1]
                if target is not None:
                    return self.lonlat(target, depth + 1)
            hit = self.own.get(ne.key(where))
            if hit is not None:
                return hit
        if isinstance(where, (list, tuple)):
            raise KeyError(f"a place on the map is a name or [lon, lat] in degrees, not {list(where)!r}")
        return ne.lonlat(where)

    def used(self, scene: dict) -> list[tuple[float, float]]:
        """Every place the scene's elements, world, and camera name, in degrees, skipping any that do not resolve."""
        found: list[Any] = []
        world = scene.get("world") or {}
        for entry in world.get("places") or []:
            found.append(entry.get("at") or entry.get("name") if isinstance(entry, dict) else entry)
        for el in self.elements.values():
            for key in ("place", "to"):
                if el.get(key) is not None:
                    found.append(el.get(key))
            for key in ("path", "points"):
                found.extend(el.get(key) or [])
        for cam in scene.get("camera") or []:
            view = cam.get("view") if isinstance(cam, dict) else None
            if isinstance(view, dict) and view.get("at") is not None:
                found.append(view["at"])
        out = []
        for where in found:
            try:
                out.append(self.lonlat(where))
            except (KeyError, TypeError, ValueError):
                continue
        return out


def area_box(area: Any) -> tuple[float, float, float, float]:
    """An area's `[lon0, lat0, lon1, lat1]`: a box as it is, or a country, state, region, sea, or lake by name (its far islands left out)."""
    if _numbers(area, 4):
        lon0, lat0, lon1, lat1 = (float(v) for v in area)
        return lon0, lat0, lon1, lat1
    hit = ne.area(str(area))
    box = ne.area_box(hit) if hit is not None else None
    if box is None:
        raise KeyError(f"Natural Earth knows no country, state, region, sea, or lake called {area!r}")
    return box


def box_around(points: Sequence[tuple[float, float]], pad: float = 0.18, least: float = 3.0) -> tuple[float, float, float, float]:
    """The box round some points in degrees, grown by `pad` of its size and to at least `least` degrees a side."""
    lon = np.array([p[0] for p in points], np.float64)
    lat = np.array([p[1] for p in points], np.float64)
    lo = np.array([lon.min(), lat.min()])
    hi = np.array([lon.max(), lat.max()])
    grow = np.maximum((hi - lo) * pad, (least - (hi - lo)) / 2)
    lo, hi = lo - np.maximum(grow, 0.5), hi + np.maximum(grow, 0.5)
    return float(lo[0]), float(max(-85.0, lo[1])), float(hi[0]), float(min(85.0, hi[1]))


def region_of(scene: dict, gazetteer: Gazetteer) -> tuple[float, float, float, float]:
    """The region a scene's map fills at zoom 1: its world's `region` (a box or an area's name), else the box round the places it uses."""
    region = (scene.get("world") or {}).get("region")
    if region is not None:
        try:
            return area_box(region)
        except KeyError:
            if _numbers(region, 4):
                raise
            lon, lat = gazetteer.lonlat(region)
            return lon - 4.0, lat - 3.0, lon + 4.0, lat + 3.0
    used = gazetteer.used(scene)
    if not used:
        raise KeyError("the map has no region: give the world a `region` (a box in degrees or a country's name) or use some places")
    return box_around(used)


def fit_zoom(proj: eg.Projection, scale: float, box: Sequence[float], size: tuple[int, int]) -> float:
    """The zoom at which a box in degrees fills the safe area of a frame, on a sheet of `scale` world pixels per projected unit."""
    x_lo, y_lo, x_hi, y_hi = eg.box_extent(proj, box)
    safe = core.safe_box(size)
    return min(safe.w / max(1e-6, (x_hi - x_lo) * scale), safe.h / max(1e-6, (y_hi - y_lo) * scale))


def camera_keys(scene: dict, gazetteer: Gazetteer, proj: eg.Projection, scale: float, size: tuple[int, int]) -> list[tuple[float, float, float]]:
    """Every camera key's view as `(lon, lat, zoom)`, for planning the sheet; a key that does not resolve is left for the scene to report."""
    views = (scene.get("world") or {}).get("views") or {}
    out = []
    for cam in scene.get("camera") or []:
        spec = cam.get("view") if isinstance(cam, dict) else None
        if isinstance(spec, str):
            spec = views.get(spec)
        if not isinstance(spec, dict):
            continue
        try:
            if "area" in spec:
                box = area_box(spec["area"])
                lon0, lat0, lon1, lat1 = box
                zoom = fit_zoom(proj, scale, box, size) * float(spec.get("zoom", 1.0))
                out.append(((lon0 + lon1) / 2, (lat0 + lat1) / 2, zoom))
            elif spec.get("at") is not None:
                lon, lat = gazetteer.lonlat(spec["at"])
                out.append((lon, lat, float(spec.get("zoom", 1.0))))
        except (KeyError, TypeError, ValueError):
            continue
    return out


def _town(entry: Any, gazetteer: Gazetteer) -> dict[str, Any]:
    """A world `places` entry as an engraved town: its name, degrees, and the side its name prefers.

    A name means what `naturalearth.matches` puts first, and the town is the
    city of that name there: "Singapore" is the city in the country, "Paris"
    the French one.
    """
    spec = entry if isinstance(entry, dict) else {"name": entry}
    name = str(spec.get("name") or spec.get("text") or "")
    if spec.get("at") is not None:
        lon, lat = gazetteer.lonlat(spec["at"])
    else:
        found = ne.matches(name)
        if not found:
            raise KeyError(f"Natural Earth knows no place called {name!r}")
        hit = next((p for p in found if p.what == "place" and p.country == found[0].country), found[0])
        lon, lat = hit.lon, hit.lat
    return {"text": str(spec.get("text") or name.split(",")[0].strip()), "lon": lon, "lat": lat, "side": str(spec.get("side", ""))}


def _name(entry: Any, gazetteer: Gazetteer) -> dict[str, Any]:
    """A world `labels` entry as a name to engrave: a sea where its water is widest, a land, lake, or cape at its label point.

    The name reads as the scene wrote it, before any comma ("Brittany",
    "Cape Horn", not Natural Earth's "Bretagne" or "Cabo de Hornos"), except
    a code in capitals ("GEO"), which reads as the place's own name.
    """
    if isinstance(entry, dict):
        lon, lat = gazetteer.lonlat(entry.get("at") if entry.get("at") is not None else entry.get("text"))
        return {"text": str(entry.get("text", "")), "lon": lon, "lat": lat, "kind": str(entry.get("kind", "region"))}
    text = str(entry).split(",")[0].strip()
    hit = ne.locate(str(entry))
    if hit is None:
        raise KeyError(f"Natural Earth knows no place called {entry!r}")
    if not any(c.islower() for c in text):
        text = hit.name
    if hit.what == "sea":
        seas = ne.index().get("seas", [])
        ocean = any(seas[f]["kind"] == "ocean" for f in hit.features if f < len(seas))
        return {"text": text, "lon": hit.lon, "lat": hit.lat, "kind": "ocean" if ocean else "sea", "features": list(hit.features)}
    look = {"country": "country", "state": "state", "group": "state", "lake": "sea", "point": "point", "place": "place"}.get(hit.what, "region")
    return {"text": text, "lon": hit.lon, "lat": hit.lat, "kind": look}


def names_used(data: dict) -> list[tuple[str, str, bool]]:
    """Every name a scene leaves to Natural Earth, as `(field, name, painted)`, in the scene's order.

    The names are its world's region, towns, labels, and views, its camera's
    views, and its elements' places, paths, and areas; an `area` or region is
    painted. An element's id and a town the world places with `at` are the
    scene's own names, and left out.
    """
    world = data.get("world") or {}
    out: list[tuple[str, Any, bool]] = [("world.region", world.get("region"), True)]

    def view(path: str, spec: Any) -> None:
        if isinstance(spec, dict):
            out.extend([(f"{path}.at", spec.get("at"), False), (f"{path}.area", spec.get("area"), True)])

    for group, key in (("places", "name"), ("labels", "text")):
        for i, entry in enumerate(world.get(group) or []):
            named = entry.get(key) if isinstance(entry, dict) and entry.get("at") is None else entry
            out.append((f"world.{group}[{i}]", named, False))
    for name, spec in (world.get("views") or {}).items():
        view(f"world.views.{name}", spec)
    for i, cam in enumerate(data.get("camera") or []):
        view(f"camera[{i}].view", cam.get("view") if isinstance(cam, dict) else None)
    for i, el in enumerate(data.get("elements") or []):
        if not isinstance(el, dict):
            continue
        here = field_path(f"elements[{i}]", el)
        out += [(f"{here}.{key}", el.get(key), False) for key in ("place", "to")] + [(f"{here}.area", el.get("area"), True)]
        for key in ("path", "points"):
            out += [(f"{here}.{key}[{j}]", p, False) for j, p in enumerate(el.get(key) or [])]
    gazetteer = Gazetteer(data)
    return [(path, name.strip(), painted) for path, name, painted in out if isinstance(name, str) and name not in gazetteer.elements and ne.key(name) not in gazetteer.own]


def problems(scene: Any) -> list[str]:
    """Every name the scene leaves to Natural Earth that may mean another place too, with the one taken and how to name each (`naturalearth.doubt`).

    A name used in several fields is one sentence, opening with every field.
    """
    fields: dict[tuple[str, bool], list[str]] = {}
    for path, name, painted in names_used(scene.data):
        fields.setdefault((name, painted), []).append(path)
    return [f"{', '.join(paths)}: {said}" for (name, painted), paths in fields.items() if (said := ne.doubt(name, painted=painted))]


# ---------------------------------------------------------------------------
# The world
# ---------------------------------------------------------------------------


class MapWorld(core.World):
    """An engraved atlas sheet as a world: drawn by its `Atlas`, its places named in degrees.

    World pixels are the sheet's: zoom 1 shows the region filling the frame.
    Painted areas are projected once each and kept (`area_rings`).
    """

    def __init__(self, atlas: eg.Atlas, frame: Sequence[int], palette: Palette, views: dict[str, Any], gazetteer: Gazetteer):
        super().__init__(atlas.sheet.width, atlas.sheet.height, frame=frame, background=palette["paper"], views=views)
        self.atlas = atlas
        self.sheet = atlas.sheet
        self.gazetteer = gazetteer
        self.ink = palette["ink"]
        self.paper = palette["paper"]
        self._areas: dict[str, eg.Rings] = {}
        self._claims: list[Box] = []
        self.held = False

    def draw(self, canvas: np.ndarray, view: View, f: int) -> None:
        """The sheet under the camera: engraving, compass rose, and names; and a fresh frame for the story's labels to claim."""
        self._claims = []
        self.held = False
        self.atlas.draw(canvas, (view.cx, view.cy, view.zoom), self.ink, self.paper)

    def covered(self, box: Box) -> float:
        """How much of a screen box the room claimed so far this frame covers, from 0 up (overlaps add up).

        Each claim counts the share of the smaller of the two boxes that
        overlaps, so a name laid across a pin's marker counts the marker as
        wholly covered, however long the name.
        """
        area = max(1.0, (box.x1 - box.x0) * (box.y1 - box.y0))
        out = 0.0
        for b in self._claims:
            over = max(0.0, min(box.x1, b.x1) - max(box.x0, b.x0)) * max(0.0, min(box.y1, b.y1) - max(box.y0, b.y0))
            out += over / min(area, max(1.0, (b.x1 - b.x0) * (b.y1 - b.y0)))
        return out

    def claim(self, box: Box, hold: bool = False) -> float:
        """How much of a story label may show over the room claimed before it this frame, from 1 (clear) to 0, and claim its room.

        Pins, marks, and route tags each keep one size on screen, so places
        a few kilometers apart put their names on top of one another once
        the camera pulls out. The markers (pins and X marks) claim first,
        with `hold`, taking their room whatever lies under it
        (`_hold_markers`); then each name in the scene's order. The first
        laid keeps its room; a later one fades as it comes to be covered,
        gone once a quarter of it is, and back as the camera parts them, so
        nothing pops. Drawing order is the scene's, so any worker fades the
        same names.
        """
        alpha = float(np.clip(1.0 - self.covered(box) / 0.25, 0.0, 1.0))
        if hold or alpha > 0.5:
            self._claims.append(box)
        return alpha

    def lonlat(self, place: Any) -> tuple[float, float]:
        """A place in degrees."""
        return self.gazetteer.lonlat(place)

    def to_world(self, place: Any) -> tuple[float, float]:
        """A place (a name, an element's id, or `[lon, lat]`) in world pixels."""
        lon, lat = self.lonlat(place)
        return self.atlas.px(lon, lat)

    def home(self) -> View:
        """The region filling the frame."""
        return View(*self.atlas.home)

    def view(self, spec: Any) -> View:
        """A view: `"wide"` (the region), a named view, `{"area": name or box}`, or the base kinds (`{"at", "zoom"}`, `{"box"}` in world pixels)."""
        if isinstance(spec, str) and spec in ("wide", "home") and spec not in self.views:
            return self.home()
        if isinstance(spec, dict) and "area" in spec:
            x0, y0, x1, y1 = self.area_px(spec["area"])
            return super().view({"box": [x0, y0, x1, y1], "zoom": spec.get("zoom", 1.0)})
        return super().view(spec)

    def area_px(self, area: Any) -> tuple[float, float, float, float]:
        """An area's box in world pixels `(x0, y0, x1, y1)`."""
        x_lo, y_lo, x_hi, y_hi = eg.box_extent(self.sheet.proj, area_box(area))
        s = self.sheet
        return (x_lo - s.x0) * s.scale, (s.y0 - y_hi) * s.scale, (x_hi - s.x0) * s.scale, (s.y0 - y_lo) * s.scale

    def area_rings(self, area: Any) -> eg.Rings:
        """An area's rings in world pixels at 1:10m: a country, state, group of states, or sea by name, or a box in degrees."""
        k = repr(area) if not isinstance(area, str) else ne.key(area)
        if k in self._areas:
            return self._areas[k]
        if _numbers(area, 4):
            lon0, lat0, lon1, lat1 = (float(v) for v in area)
            edge = np.linspace(0, 1, 33)
            ring = np.concatenate(
                [
                    np.column_stack([lon0 + (lon1 - lon0) * edge, np.full(33, lat0)]),
                    np.column_stack([np.full(33, lon1), lat0 + (lat1 - lat0) * edge]),
                    np.column_stack([lon1 - (lon1 - lon0) * edge, np.full(33, lat1)]),
                    np.column_stack([np.full(33, lon0), lat1 - (lat1 - lat0) * edge]),
                ]
            )
            pts = self.sheet.ring_px(ring)
            lo, hi = pts.min(axis=0), pts.max(axis=0)
            box = np.array([[lo[0], lo[1], hi[0], hi[1]]], np.float64)
            rings = eg.Rings(
                pts, np.array([0, len(pts)], np.int64), box, np.hypot(box[:, 2] - box[:, 0], box[:, 3] - box[:, 1]),
                np.zeros(1, bool), np.zeros(1), np.zeros(1, np.int64), True, np.zeros(1, bool),
            )
        else:
            hit = ne.area(str(area))
            if hit is None or not hit.layer:
                raise KeyError(f"Natural Earth knows no country, state, region, sea, or lake called {area!r} to paint")
            layer = ne.layer(hit.layer)
            rings = eg.project_rings(self.sheet, layer, layer.rings_of(hit.features))
        self._areas[k] = rings
        return rings


def build_world(scene: dict, size: tuple[int, int]) -> MapWorld:
    """The engraved sheet a scene's story is told on: its region, every camera key padded round, its towns and names laid out.

    The projection and the sheet's scale come from the region alone, so the
    zoom of an `area` view is known before the sheet's extent is, and the
    extent then reaches past every key's frame.
    """
    spec = scene.get("world") or {}
    gazetteer = Gazetteer(scene)
    box = region_of(scene, gazetteer)
    proj = eg.choose_projection(box)
    scale = eg.plan_sheet(proj, box, size).scale
    keys = camera_keys(scene, gazetteer, proj, scale, size)
    towns = [_town(p, gazetteer) for p in spec.get("places") or []]
    names = [_name(n, gazetteer) for n in spec.get("labels") or []]
    borders = str(spec.get("borders", "countries"))
    if borders not in ("countries", "states"):
        raise KeyError(f'world.borders is "countries" or "states", not {borders!r}')
    atlas = eg.Atlas(
        eg.AtlasSpec(
            box=box,
            size=(int(size[0]), int(size[1])),
            keys=keys,
            towns=towns,
            names=names,
            borders=borders,
            auto_labels=bool(spec.get("names", True)),
            compass=bool(spec.get("compass", True)),
            avoid=_route_lines(scene, gazetteer),
        )
    )
    return MapWorld(atlas, size, PALETTE, dict(spec.get("views") or {}), gazetteer)


def _route_lines(scene: dict, gazetteer: Gazetteer) -> list[np.ndarray]:
    """The scene's routes in degrees, for the engraved names to keep off; a route whose places do not resolve is left for the scene to report."""
    out = []
    for el in gazetteer.elements.values():
        if el.get("kind") != "route" or len(el.get("path") or []) < 2:
            continue
        try:
            places = [gazetteer.lonlat(p) for p in el["path"]]
        except (KeyError, TypeError, ValueError):
            continue
        out.append(route_lonlat(places, bool(el.get("great", True))))
    return out


def _map_world(ctx: Ctx, what: str) -> MapWorld:
    """The scene's world, which must be a map for `what` to be drawn on it."""
    if not isinstance(ctx.world, MapWorld):
        raise TypeError(f"{what} is drawn on the map style's world, and this scene's world is not a map")
    return ctx.world


# ---------------------------------------------------------------------------
# Region paint
# ---------------------------------------------------------------------------


PIXEL_CENTERS = (-0.5, -0.5)
"""The screen origin that puts pixel centers on integers, as OpenCV and the engraving draw (`to_screen`)."""


def _ragged(v: np.ndarray, span: float, seed: Any) -> np.ndarray:
    """A brush's ragged leading edge along `v` (world pixels across the sweep), in world pixels, about 6% of `span` deep."""
    p = [core.hash01(seed, "rag", i) * 6.283 for i in range(3)]
    return span * (
        0.034 * np.sin(v / (span * 0.29) * 6.283 + p[0]) + 0.018 * np.sin(v / (span * 0.097) * 6.283 + p[1]) + 0.009 * np.sin(v / (span * 0.031) * 6.283 + p[2])
    )


def _streaks(v: np.ndarray, span: float, seed: Any) -> np.ndarray:
    """Bristle streaks along the sweep, from 0 to 1, a function of the position across it so they lie in the brush's direction."""
    p = [core.hash01(seed, "streak", i) * 6.283 for i in range(3)]
    s = 0.5 + 0.28 * np.sin(v / (span * 0.043) * 6.283 + p[0]) + 0.14 * np.sin(v / (span * 0.017) * 6.283 + p[1]) + 0.08 * np.sin(v / (span * 0.0071) * 6.283 + p[2])
    return np.clip(s, 0.0, 1.0)


def _across(fn: Any, a: np.ndarray, b: np.ndarray, step: float) -> np.ndarray:
    """`fn(a[j] + b[i])` over a region, from a table of `fn` sampled every `step`: one gather instead of evaluating `fn` per pixel."""
    lo = float(a.min() + b.min())
    n = int((float(a.max() + b.max()) - lo) / step) + 2
    table = np.asarray(fn(lo + np.arange(n) * step), np.float32)
    idx = np.add.outer((a - lo) / step, b / step).astype(np.int32)
    return table[np.clip(idx, 0, n - 1)]


def _hatch_profile(n: np.ndarray, d0: float, zoom: float) -> np.ndarray:
    """Cross-hatch ink, from 0 to 1, along the diagonal index `n = i - j` of a screen region.

    The lines are world-anchored at `HATCH / 2**k` world pixels for the
    octave `k` of the zoom, so on screen they keep between one and two
    `HATCH` apart; through the upper part of an octave the halfway lines
    fade in, and at the next octave they are its lines, so a zoom never pops.
    """
    k = math.floor(math.log2(max(zoom, 1e-6)))
    period = HATCH / 2.0**k
    d = d0 + n / (zoom * math.sqrt(2.0))

    def lines(p: float) -> np.ndarray:
        frac = np.abs((d / p + 0.5) % 1.0 - 0.5) * p * zoom
        return np.clip(1.0 - frac / 0.7, 0.0, 1.0)

    fade = core.smoothstep((zoom / 2.0**k - 1.35) / 0.65)
    out = lines(period)
    if fade > 0:
        out = np.maximum(out, lines(period / 2) * fade)
    return out.astype(np.float32)


def paint_area(
    canvas: np.ndarray,
    rings: eg.Rings,
    view: View,
    color: Color,
    *,
    sweep: float = 1.0,
    heading: float = 0.0,
    seed: Any = 0,
    opacity: float = 0.6,
    ink: Color | None = None,
    hatch: float = 0.45,
    edge: float = 2.0,
) -> Box | None:
    """Paint an area under the camera: the color multiplied in, swept on in `heading`, cross-hatched and edged in `ink`.

    Everything is anchored to the world, not the screen, so the paint holds
    still on the land while the camera moves: the sweep's front and its
    ragged edge are measured in world pixels along `heading` (degrees
    clockwise from east, the way the paint travels) over the area's whole
    extent, the bristle streaks lie along it, and the hatching is
    `_hatch_profile`'s world lines. Only the area's box on screen is
    touched. `sweep` is how far the paint has come, 0 to 1. Returns the box
    painted, or nothing where the area is off the screen.
    """
    H, W = canvas.shape[:2]
    if len(rings.key) == 0 or sweep <= 0 or opacity <= 0:
        return None
    z = view.zoom
    reach = (view.cx - W / 2 / z - 4 / z, view.cy - H / 2 / z - 4 / z, view.cx + W / 2 / z + 4 / z, view.cy + H / 2 / z + 4 / z)
    idx = rings.meeting(reach)
    if len(idx) == 0:
        return None
    b = rings.box[idx]
    lo = to_screen(view, b[:, :2].min(axis=0), (W, H), PIXEL_CENTERS)
    hi = to_screen(view, b[:, 2:].max(axis=0), (W, H), PIXEL_CENTERS)
    x0, y0 = max(0, int(math.floor(lo[0])) - 3), max(0, int(math.floor(lo[1])) - 3)
    x1, y1 = min(W, int(math.ceil(hi[0])) + 4), min(H, int(math.ceil(hi[1])) + 4)
    if x0 >= x1 or y0 >= y1:
        return None
    w, h = x1 - x0, y1 - y0
    origin = (-0.5 - x0, -0.5 - y0)

    def path(p: np.ndarray) -> np.ndarray:
        return np.round(to_screen(view, p.astype(np.float64), (W, H), origin) * SUB).astype(np.int32)

    fill = np.zeros((h, w), np.uint8)
    rings.fill(fill, idx, path, 255)
    if not fill.any():
        return None
    shape = fill.astype(np.float32) * (1.0 / 255.0)

    # world coordinates of the region's pixel centers, along and across the sweep
    a = math.radians(heading)
    ca, sa = math.cos(a), math.sin(a)
    wx = view.cx + (np.arange(x0, x1, dtype=np.float64) + 0.5 - W / 2) / z
    wy = view.cy + (np.arange(y0, y1, dtype=np.float64) + 0.5 - H / 2) / z
    full = rings.box
    corners = np.array([[full[:, 0].min(), full[:, 1].min()], [full[:, 2].max(), full[:, 1].min()], [full[:, 0].min(), full[:, 3].max()], [full[:, 2].max(), full[:, 3].max()]])
    along_c = corners[:, 0] * ca + corners[:, 1] * sa
    u_lo, u_hi = float(along_c.min()), float(along_c.max())
    span = max(1.0, u_hi - u_lo)
    step = 0.25 / z
    paint = shape * (1.0 - 0.24 * _across(lambda v: _streaks(v, span, seed), wy * ca, -wx * sa, step))
    if sweep < 1:
        margin = span * 0.08
        front = u_lo - margin + sweep * (span + 2 * margin)
        rag = _across(lambda v: _ragged(v, span, seed), wy * ca, -wx * sa, step)
        along = np.add.outer(wy * sa, wx * ca).astype(np.float32)
        cover = np.clip((front - along - rag) * (z / 1.5) + 0.5, 0.0, 1.0).astype(np.float32)
        paint *= cover
        shape = shape * cover
    roi = canvas[y0:y1, x0:x1]
    col = np.asarray(color, np.float32) / 255.0
    m = (paint * opacity)[..., None]
    roi *= 1.0 - m + m * col
    if ink is not None and hatch > 0:
        n = np.arange(-(h - 1), w, dtype=np.float64)
        d0 = (view.cx - view.cy) / math.sqrt(2.0) + (x0 - y0 - W / 2 + H / 2) / (z * math.sqrt(2.0))
        profile = _hatch_profile(n, d0, z)
        diag = np.subtract.outer(-np.arange(h), -np.arange(w)).astype(np.int32)
        lines = profile[diag + (h - 1)]
        hm = (shape * lines * (hatch * opacity / 0.6))[..., None]
        roi *= 1.0 - hm + hm * (np.asarray(ink, np.float32) / 255.0)
    if ink is not None and edge > 0:
        line = np.zeros((h, w), np.uint8)
        cv2.polylines(line, [path(rings.ring(int(r))) for r in idx], True, 255, max(1, int(round(edge))), cv2.LINE_AA, 4)
        em = line.astype(np.float32) * (min(1.0, opacity / 0.6) * 0.9 / 255.0)
        if sweep < 1:
            em *= cover
        em = em[..., None]
        roi *= 1.0 - em
        roi += em * np.asarray(ink, np.float32)
    return Box(float(x0), float(y0), float(x1), float(y1))


def _region_busy(el: Element, scene: Any) -> list[tuple[int, int]]:
    return [(el.at, el.at + int(el.get("dur", 20)))]


@kind(arrive="draw", sound="scribble", fixed=False, required=("area",), layer=-1, busy=_region_busy)
def region(ctx: Ctx, el: Element) -> None:
    """A country, state, or sea painted in: the accent multiplied over the engraving in a ragged sweep, cross-hatched and edged in ink.

    Fields: `area` (a country, a state or province, a group of them such as
    England or Bretagne, or a sea, by name; or `[lon0, lat0, lon1, lat1]`);
    `color` (role, `accent`); `dur` (frames of the sweep, 20); `from` (the
    side it sweeps in from: `west`, `east`, `north`, `south`, or between,
    such as `northwest`; `west`); `opacity` (of the paint, 0.6); `hatch`
    (strength of the cross-hatching, 0.45; 0 for none); `edge` (px of the
    inked edge, 2; 0 for none).
    Example: `{"id": "ma", "kind": "region", "at": {"word": "Massachusetts"}, "until": "end", "area": "Massachusetts", "from": "west"}`
    """
    world = _map_world(ctx, "a region")
    rings = world.area_rings(el["area"])
    side = str(el.get("from", "west")).lower()
    if side not in SWEEPS:
        raise KeyError(f"`from` is one of {', '.join(SWEEPS)}, not {side!r}")
    sweep = core.smoothstep(ctx.reveal(el, float(el.get("dur", 20)))) if el.arrive == "draw" else (1.0 if ctx.age(el) >= 0 else 0.0)
    _, fade, _ = ctx.leaving(el)
    box = paint_area(
        ctx.canvas,
        rings,
        ctx.view,
        ctx.color(el.get("color", "accent")),
        sweep=sweep,
        heading=SWEEPS[side],
        seed=el.seed,
        opacity=float(el.get("opacity", 0.6)) * fade,
        ink=ctx.color("ink"),
        hatch=float(el.get("hatch", 0.45)),
        edge=float(el.get("edge", 2.0)),
    )
    ctx.mark(el, box, False)


# ---------------------------------------------------------------------------
# Routes
# ---------------------------------------------------------------------------


def _unit(lon: float, lat: float) -> np.ndarray:
    """A point in degrees on the unit sphere."""
    lo, la = math.radians(lon), math.radians(lat)
    return np.array([math.cos(la) * math.cos(lo), math.cos(la) * math.sin(lo), math.sin(la)])


def great_circle(a: tuple[float, float], b: tuple[float, float], step: float = 4.0) -> np.ndarray:
    """Points in degrees along the great circle from `a` to `b`, both ends included, about `step` degrees apart."""
    pa, pb = _unit(*a), _unit(*b)
    angle = math.acos(max(-1.0, min(1.0, float(pa @ pb))))
    n = max(1, int(math.ceil(math.degrees(angle) / step)))
    if angle < 1e-9:
        return np.array([a, b], np.float64)
    t = np.linspace(0.0, 1.0, n + 1)[:, None]
    p = (np.sin((1 - t) * angle) * pa + np.sin(t * angle) * pb) / math.sin(angle)
    lon = np.degrees(np.arctan2(p[:, 1], p[:, 0]))
    lat = np.degrees(np.arcsin(np.clip(p[:, 2], -1, 1)))
    lon = a[0] + (lon - a[0] + 180.0) % 360.0 - 180.0
    return np.column_stack([lon, lat])


def centripetal(points: np.ndarray, spacing: float = 1.0) -> np.ndarray:
    """A smooth curve through every point, as a centripetal Catmull-Rom spline sampled about every `spacing` px.

    The centripetal form never loops or overshoots where long and short
    spans meet, which a route has wherever an ocean leg ends at a harbor's
    few waypoints; the uniform form (`core.catmull_rom`) swings wide there.
    """
    p = np.asarray(points, np.float64)
    keep = np.ones(len(p), bool)
    keep[1:] = np.hypot(*np.diff(p, axis=0).T) > 1e-6
    p = p[keep]
    if len(p) < 3:
        return p
    p = np.vstack([2 * p[0] - p[1], p, 2 * p[-1] - p[-2]])
    out = [p[1:2]]
    for i in range(1, len(p) - 2):
        p0, p1, p2, p3 = p[i - 1], p[i], p[i + 1], p[i + 2]
        t0 = 0.0
        t1 = t0 + max(1e-6, float(np.hypot(*(p1 - p0)))) ** 0.5
        t2 = t1 + max(1e-6, float(np.hypot(*(p2 - p1)))) ** 0.5
        t3 = t2 + max(1e-6, float(np.hypot(*(p3 - p2)))) ** 0.5
        n = int(min(400, max(4, math.ceil(float(np.hypot(*(p2 - p1))) / spacing))))
        t = np.linspace(t1, t2, n + 1)[1:, None]
        a1 = (t1 - t) / (t1 - t0) * p0 + (t - t0) / (t1 - t0) * p1
        a2 = (t2 - t) / (t2 - t1) * p1 + (t - t1) / (t2 - t1) * p2
        a3 = (t3 - t) / (t3 - t2) * p2 + (t - t2) / (t3 - t2) * p3
        b1 = (t2 - t) / (t2 - t0) * a1 + (t - t0) / (t2 - t0) * a2
        b2 = (t3 - t) / (t3 - t1) * a2 + (t - t1) / (t3 - t1) * a3
        out.append((t2 - t) / (t2 - t1) * b1 + (t - t1) / (t2 - t1) * b2)
    return np.vstack(out)


def route_lonlat(places: Sequence[tuple[float, float]], great: bool = True) -> np.ndarray:
    """A route's control points in degrees: the places, with points every few degrees along each leg's great circle where `great`."""
    pts = [np.asarray(places[0], np.float64)[None, :]]
    for a, b in zip(places, places[1:]):
        leg = great_circle(a, b) if great else np.array([a, b], np.float64)
        pts.append(leg[1:])
    return np.vstack(pts)


def route_world(sheet: eg.Sheet, places: Sequence[tuple[float, float]], *, great: bool = True, bend: float = 0.0) -> np.ndarray:
    """A route through places in degrees as a smooth path in world pixels.

    Each leg follows its great circle (`great`), the way a ship or a plane
    goes, or the straight line on the sheet; `bend` bows a route of two
    places to the left of its travel by that fraction of its length.
    """
    ll = route_lonlat(places, great)
    x, y = sheet.to_px(ll[:, 0], ll[:, 1])
    px = np.column_stack([x, y]).astype(np.float64)
    if len(places) == 2 and bend:
        a, b = px[0], px[-1]
        mid = px[len(px) // 2] if len(px) > 2 else (a + b) / 2
        d = b - a
        px = np.vstack([a, mid + np.array([d[1], -d[0]]) * float(bend), b])
    return centripetal(px, 1.0)


def route_km(places: Sequence[tuple[float, float]]) -> float:
    """A route's length along the great circles between its places, in kilometers."""
    return eg.great_circle_km([tuple(p) for p in places])


def distance_text(template: str, km: float) -> str:
    """A tag's text with `{km}` and `{mi}` filled in, rounded as a map gives a distance: whole under 100, to 10 under 10,000, else to 100."""

    def rounded(v: float) -> str:
        return core.format_number(v, step=1 if v < 100 else 10 if v < 10000 else 100)

    return template.replace("{km}", rounded(km)).replace("{mi}", rounded(km / 1.609344))


def map_tag(text: str, ink: Color, paper: Color, *, size: int = 30, seed: Any = 0) -> np.ndarray:
    """A small label on a slip of sheet paper: capitals in the typewriter face inside a thin ruled border, with a soft shadow."""
    tp = core.text_piece(text.upper(), "type-bold", size, ink, tracking=size * 0.05)
    pad_x, pad_y = int(size * 0.5), int(size * 0.26)
    w, h = tp.shape[1] + 2 * pad_x, tp.shape[0] + 2 * pad_y
    base = core.sheet(w, h, paper, seed=seed, shadow=0.0)
    m = (base.shape[0] - h) // 2
    rule = np.zeros(base.shape[:2], np.uint8)
    inset = m + max(3, size // 8)
    cv2.rectangle(rule, (inset, inset), (base.shape[1] - 1 - inset, base.shape[0] - 1 - inset), 255, 1, cv2.LINE_AA)
    base = core.over(base, core.rgba(rule, ink))
    out = core.over(base, tp, m + pad_x, m + pad_y)
    return core.with_shadow(out, offset=(2, 4), blur=4, strength=0.26)


def _route_end(el: Element) -> int:
    """The frame a route finishes drawing on."""
    return el.cue(el.get("end")) if el.get("end") is not None else el.at + int(el.get("dur", 36))


def _route_busy(el: Element, scene: Any) -> list[tuple[int, int]]:
    return [(el.at, _route_end(el) + 8)]


def _route_events(el: Element, scene: Any) -> list[SoundEvent]:
    end = _route_end(el)
    out = [SoundEvent("marker", el.at, max(4, end - el.at), 0.8)]
    if el.get("prop"):
        out.append(SoundEvent("whoosh", el.at, max(4, end - el.at), 0.6))
    return out


def _route_places(ctx: Ctx, el: Element) -> list[tuple[float, float]]:
    """A route's places in degrees."""
    places = el.get("path") or []
    if len(places) < 2:
        raise KeyError("a route's `path` names two places or more")
    world = _map_world(ctx, "a route")
    return [world.lonlat(p) for p in places]


def _ship_pose(heading: float, f: int, seed: Any) -> tuple[bool, float]:
    """Whether a ship sailing `heading` (screen degrees) is drawn mirrored, and its tilt: a little toward its course, rocking slowly."""
    west = abs((heading + 180.0) % 360.0 - 180.0) > 90.0
    course = (heading - 180.0 if west else heading) % 360.0
    course = (course + 180.0) % 360.0 - 180.0
    rock = 2.2 * math.sin(f / 19.0 * 6.283 + core.hash01(seed, "rock") * 6.283)
    return west, max(-9.0, min(9.0, course * 0.3)) + rock


@kind(arrive="draw", sound="marker", fixed=True, required=("path",), events=_route_events, busy=_route_busy)
def route(ctx: Ctx, el: Element) -> None:
    """A route drawn on through places along great circles at one weight on screen, with a ship riding its tip, an arrowhead, and a tag.

    Fields: `path` (two places or more); `end` (the cue it finishes on;
    `dur` frames after `at` otherwise, 36); `ease` (`smooth`, `linear`,
    `out`, `in`; `smooth`); `color` (role, `accent`); `weight` (px, 6);
    `dashed` (true, or `[on, off]` px); `arrow` (an arrowhead at the tip;
    true unless a prop rides it); `prop` (a prop riding the tip, such as
    `ship`, turned to face its course); `size` (the prop's longer side, px);
    `great` (true: legs follow great circles; false: straight on the
    sheet); `bend` (bows a route of two places, a fraction of its length);
    `tag` (text slapped beside the middle of the route once drawn there;
    `{km}` and `{mi}` become its great-circle length); `tag_at` (fraction
    along, 0.5); `tag_side` (`above` or `below`).
    Example: `{"id": "voyage", "kind": "route", "at": {"word": "sailed"}, "end": {"word": "arrived"}, "until": "end", "path": ["Lisbon", [-20, 30], "Bahia"], "prop": "ship", "dashed": true, "tag": "1500"}`
    """
    world = _map_world(ctx, "a route")
    places = ctx.piece(("route-places", el.id), lambda: _route_places(ctx, el))
    path_w = ctx.piece(("route-path", el.id), lambda: route_world(world.sheet, places, great=bool(el.get("great", True)), bend=float(el.get("bend", 0.0))))
    end = _route_end(el)
    ease = core.EASES.get(str(el.get("ease", "smooth")), core.smoothstep)
    t = ease(core.progress(ctx.ft, el.at, max(1, end - el.at))) if el.arrive == "draw" else 1.0
    _, fade, _ = ctx.leaving(el)
    if t <= 0 or fade <= 0:
        return
    color = ctx.color(el.get("color", "accent"))
    weight = float(el.get("weight", 6))
    scr = ctx.to_screen(path_w, PIXEL_CENTERS)
    shown = core.cut_path(scr, t)
    dashed = el.get("dashed")
    dash = (16.0, 11.0) if dashed is True else (tuple(float(v) for v in dashed) if dashed else None)
    ctx.ink(el, shown, color, weight, dashed=dash, wobble=0.5, opacity=fade)
    x, y, heading = core.point_at(scr, t)
    prop = el.get("prop")
    if el.get("arrow", not prop) and core.path_length(shown) > weight * 6:
        ctx.ink(el, core.arrowhead((x, y), heading, weight * 3.4, 30), color, weight, wobble=0.3, opacity=fade, key="head")
    if prop:
        img = ctx.prop(el)
        if img is not None:
            west, tilt = _ship_pose(heading, ctx.ft, el.seed)
            if west:
                img = ctx.piece(("route-prop-mirror", el.id), lambda: np.ascontiguousarray(ctx.prop(el)[:, ::-1]))
            tf = ctx.transform(el, x, y, arrive="slap", angle=tilt, boil=False)
            ctx.lay(img, tf, anchor=(0.5, 0.8), opacity=fade)
    tag = el.get("tag")
    if tag:
        at = float(el.get("tag_at", 0.5))
        crossed = ctx.piece(("route-tag-frame", el.id), lambda: _first_frame(el.at, end, ease, at))
        age = ctx.ft - crossed
        if age >= 0 and t >= at:
            text = distance_text(str(tag), route_km(places)) if "{" in str(tag) else str(tag)
            piece = ctx.piece(("route-tag", el.id), lambda: map_tag(text, ctx.color("on-sheet"), ctx.color("sheet", "paper"), size=int(el.get("tag_size", 30)), seed=el.seed))
            tx, ty, th = core.point_at(scr, at)
            w, h = piece.shape[1], piece.shape[0]
            px, py = _beside(tx, ty, th, w, h, str(el.get("tag_side", "above")))
            if 0 <= tx < ctx.W and 0 <= ty < ctx.H:
                px, py = _inside(px, py, w, h, ctx.safe)
            show = _claim(ctx, Box(px - w / 2, py - h / 2, px + w / 2, py + h / 2))
            if show > 0:
                ctx.put(el, piece, px, py, arrive="slap", age=age, angle=core.signed(el.seed, "tag") * 2.5, opacity=fade * show, text=True)


def _first_frame(start: int, end: int, ease: Any, at: float) -> int:
    """The first frame from `start` on whose eased progress to `end` reaches `at`."""
    for f in range(start, end + 1):
        if ease(core.progress(f, start, max(1, end - start))) >= at:
            return f
    return end


def _beside(x: float, y: float, heading: float, w: float, h: float, side: str) -> tuple[float, float]:
    """Where a piece `w` by `h` sits beside a path at `(x, y)` running along `heading`: off it on the normal facing up (or right), or down."""
    a = math.radians(heading)
    nx, ny = -math.sin(a), math.cos(a)
    if ny > 0 or (abs(ny) < 0.3 and nx < 0):
        nx, ny = -nx, -ny
    if side == "below":
        nx, ny = -nx, -ny
    gap = 16.0 + abs(nx) * w / 2 + abs(ny) * h / 2
    return x + nx * gap, y + ny * gap


def _marker_box(ctx: Ctx, el: Element) -> Box | None:
    """The screen room a pin's marker or an X takes this frame, or none for any other element or one leaving."""
    if el.draw is not pin and el.draw is not mark:
        return None
    if ctx.leaving(el)[1] <= 0.5:
        return None
    x, y = ctx.screen(el)
    if el.draw is pin:
        size = float(el.get("size", 72))
        r = size * 0.34
        return Box(x - r, y - size, x + r, y)
    s = float(el.get("size", 54)) / 2
    return Box(x - s, y - s, x + s, y + s)


def _hold_markers(ctx: Ctx) -> None:
    """Claim the room of every pin marker and X on screen this frame before any name, once a frame.

    Names are laid in the scene's order, so a name laid before a later pin
    would not know that pin's marker is coming to sit on it; holding all
    markers first keeps every name off every marker, whatever the order.
    """
    world = ctx.world
    if not isinstance(world, MapWorld) or world.held:
        return
    world.held = True
    for el in ctx.scene.elements:
        if el.visible(ctx.f):
            box = _marker_box(ctx, el)
            if box is not None:
                world.claim(box, hold=True)


def _claim(ctx: Ctx, box: Box) -> float:
    """A story label's share of showing this frame (`MapWorld.claim`), after the markers; all of it on a world that is not a map."""
    if not isinstance(ctx.world, MapWorld):
        return 1.0
    _hold_markers(ctx)
    return ctx.world.claim(box)


def _covered(ctx: Ctx) -> Callable[[Box], float] | None:
    """How much claimed room covers a screen box this frame (`MapWorld.covered`), after the markers; none on a world that is not a map."""
    if not isinstance(ctx.world, MapWorld):
        return None
    _hold_markers(ctx)
    return ctx.world.covered


def label_sides(
    side: str,
    boxes: Callable[[str], Box],
    safe: Box,
    covered: Callable[[Box], float] | None = None,
    order: Sequence[str] = ("right", "left"),
    soft: float = 16.0,
) -> list[tuple[str, float]]:
    """Which side of its place a label goes, as `(side, weight)` pairs: the side asked for, else the first of `order` that is free.

    `boxes(side)` is the screen box the label would take on that side. A
    side is free as far as its box lies inside the `safe` area (fading
    over `soft` px of overrun) and as far as `covered` says no room
    claimed before it lies under it (fading out by the time `COVER_SOFT`
    of it is). Both fades are short, so a camera at rest leaves a name on
    one side rather than half on two. Each side in `order` takes what the ones before it give up, as far as
    it is free itself, so a camera pan moves a name across its pin rather
    than flipping it; what no side takes stays with the first, for the
    claims to fade.
    """
    if side in ("left", "right", "above", "below"):
        return [(side, 1.0)]

    def free(name: str) -> float:
        b = boxes(name)
        over = max(safe.x0 - b.x0, b.x1 - safe.x1, safe.y0 - b.y0, b.y1 - safe.y1)
        fit = float(np.clip(1.0 - over / soft, 0.0, 1.0))
        if covered is None or fit <= 0.0:
            return fit
        return fit * float(np.clip(1.0 - covered(b) / COVER_SOFT, 0.0, 1.0))

    weights: dict[str, float] = {}
    left = 1.0
    for name in order:
        w = left * free(name)
        if w > 0.0:
            weights[name] = w
            left -= w
        if left <= 1e-6:
            break
    if left > 1e-6:
        weights[order[0]] = weights.get(order[0], 0.0) + left
    return [(name, w) for name, w in weights.items() if w > 1e-6]


def _inside(x: float, y: float, w: float, h: float, safe: Box) -> tuple[float, float]:
    """A center moved the least so a piece `w` by `h` lies inside the safe area."""
    x = min(max(x, safe.x0 + w / 2), safe.x1 - w / 2)
    y = min(max(y, safe.y0 + h / 2), safe.y1 - h / 2)
    return x, y


# ---------------------------------------------------------------------------
# Pins and marks
# ---------------------------------------------------------------------------


def pin_piece(color: Color, ink: Color, paper: Color, height: int = 72) -> tuple[np.ndarray, tuple[float, float]]:
    """A teardrop pin `height` px tall, in `color` with an ink outline and a paper eye, and its shadow; returns it and the anchor of its tip.

    The head is a circle and the body the two tangents from the tip to it,
    so the outline runs smoothly into the point.
    """
    s = 4
    r = height * 0.34
    pad = 4
    w, h = int(math.ceil(2 * r + 2 * pad)), int(math.ceil(height + 2 * pad))
    cx, cy = w / 2, pad + r
    tip_y = pad + height
    d = tip_y - cy
    phi = math.acos(min(1.0, r / d))
    theta = np.linspace(phi, 2 * math.pi - phi, 72)
    outline = np.vstack([[cx, tip_y], np.column_stack([cx + r * np.sin(theta), cy + r * np.cos(theta)])])
    pts = np.round(outline * s * SUB).astype(np.int32)
    body = np.zeros((h * s, w * s), np.uint8)
    cv2.fillPoly(body, [pts], 255, cv2.LINE_AA, 4)
    line = np.zeros_like(body)
    cv2.polylines(line, [pts], True, 255, int(round(2.6 * s)), cv2.LINE_AA, 4)
    eye_c = (int(round(cx * s * SUB)), int(round(cy * s * SUB)))
    eye = np.zeros_like(body)
    cv2.circle(eye, eye_c, int(round(r * 0.38 * s * SUB)), 255, -1, cv2.LINE_AA, 4)
    cv2.circle(line, eye_c, int(round(r * 0.38 * s * SUB)), 255, int(round(2.0 * s)), cv2.LINE_AA, 4)
    alpha = np.maximum(body, line)
    rgb = np.empty(body.shape + (3,), np.float32)
    rgb[:] = color
    rgb = rgb * (1 - eye[..., None] / 255.0) + np.asarray(paper, np.float32) * (eye[..., None] / 255.0)
    rgb = rgb * (1 - line[..., None] / 255.0) + np.asarray(ink, np.float32) * (line[..., None] / 255.0)
    big = np.dstack([np.clip(rgb + 0.5, 0, 255).astype(np.uint8), alpha])
    small = cv2.resize(big, (w, h), interpolation=cv2.INTER_AREA)
    out = core.with_shadow(small, offset=(3.0, 4.0), blur=3.5, strength=0.3)
    m = (out.shape[0] - h) / 2
    return out, (0.5, (tip_y + m) / out.shape[0])


def label_piece(text: str, ink: Color, paper: Color, size: int = 46) -> np.ndarray:
    """A place's name as a pin carries it: IM Fell English in ink, ringed by paper so it reads over the engraving."""
    return core.text_piece(text, "serif", size, ink, stroke=max(3, size // 9), stroke_color=paper)


@kind(arrive="slap", sound="slap", fixed=True, text=True, required=("place",))
def pin(ctx: Ctx, el: Element) -> None:
    """A pin stuck in a place: a teardrop marker in the accent, its tip on the place, and a name beside its head.

    Fields: `place`; `text` (the name beside it; none for a bare pin);
    `side` (`right`, `left`, `above`, `below`; else the first of those
    that stays in the safe area and off every other marker and name);
    `size` (px of the marker, 72); `text_size` (px, 46);
    `color` (role of the marker, `accent`); `dx`, `dy` (screen px, so at a
    close zoom a few px are a few hundred meters).
    Example: `{"id": "p1", "kind": "pin", "at": {"word": "Lisbon"}, "until": "end", "place": "Lisbon", "text": "Lisbon"}`
    """
    size = int(el.get("size", 72))
    color = ctx.color(el.get("color", "accent"))
    ink, paper = ctx.color("ink"), ctx.color("paper")
    piece, anchor = ctx.piece(("pin", el.id), lambda: pin_piece(color, ink, ctx.color("sheet", "paper"), size))
    x, y = ctx.screen(el)
    tf = ctx.transform(el, x, y)
    ctx.lay(piece, tf, anchor=anchor, el=el, text=False)
    r = size * 0.34
    text = el.get("text")
    if not text:
        return
    age = ctx.age(el) - 3
    if age < 0:
        return
    label = ctx.piece(("pin-label", el.id), lambda: label_piece(str(text), ink, paper, int(el.get("text_size", 46))))
    tf_label = ctx.transform(el, x, y, arrive="pop", age=age)
    head = -(size - r)
    gap = r + 10
    w, h = label.shape[1], label.shape[0]
    places = {
        "right": ((gap, head), (0.0, 0.5)),
        "left": ((-gap, head), (1.0, 0.5)),
        "above": ((0.0, head - r - 6), (0.5, 1.0)),
        "below": ((0.0, 10.0), (0.5, 0.0)),
    }

    def box(side: str) -> Box:
        at, (ax, ay) = places[side]
        lx, ly = tf_label.point(*at)
        return Box(lx - ax * w, ly - ay * h, lx + (1 - ax) * w, ly + (1 - ay) * h)

    for side, weight in label_sides(str(el.get("side", "")).lower(), box, ctx.safe, _covered(ctx), ("right", "left", "above", "below")):
        at, anchor_at = places[side]
        show = _claim(ctx, box(side))
        if show * weight > 0:
            ctx.lay(label, tf_label, at, anchor=anchor_at, opacity=show * weight, el=el, text=True)


def mark_paths(x: float, y: float, size: float, seed: Any) -> list[np.ndarray]:
    """An X's two strokes in screen px, each a slight curve, the first from top left: the order a hand draws them."""
    s = size / 2
    out = []
    for i, (a, b) in enumerate((((-s, -s), (s, s)), ((s, -s), (-s, s)))):
        t = np.linspace(0, 1, 12)[:, None]
        p0, p1 = np.array(a, np.float64), np.array(b, np.float64)
        d = p1 - p0
        normal = np.array([-d[1], d[0]]) / max(1e-6, float(np.hypot(*d)))
        bow = core.signed(seed, "bow", i) * size * 0.06
        pts = p0 + d * t + normal * (bow * np.sin(np.pi * t))
        out.append(pts + (x, y))
    return out


def _mark_events(el: Element, scene: Any) -> list[SoundEvent]:
    dur = int(el.get("dur", 10))
    out = [SoundEvent("marker", el.at, dur)]
    if el.get("text"):
        out.append(SoundEvent("slap", el.at + dur))
    return out


@kind(arrive="draw", sound="marker", fixed=True, text=True, required=("place",), events=_mark_events)
def mark(ctx: Ctx, el: Element) -> None:
    """An X drawn on a place in two strokes of the accent, then a tag of the place and the year slapped beside it.

    Fields: `place`; `text` (the tag, as "PLACE YEAR"; none for a bare X);
    `size` (px across the X, 54); `weight` (px, 10); `color` (role,
    `accent`); `dur` (frames to draw the X, 10); `side` (`right`, `left`,
    `above`, `below`: where the tag goes; else the first of right, left,
    below, and above that stays in the safe area and off every other
    marker and name); `dx`, `dy` (screen px).
    Example: `{"id": "x1", "kind": "mark", "at": {"word": "founded"}, "until": "end", "place": "Quebec", "text": "QUEBEC 1608"}`
    """
    size = float(el.get("size", 54))
    dur = float(el.get("dur", 10))
    _, fade, _ = ctx.leaving(el)
    if fade <= 0:
        return
    x, y = ctx.screen(el)
    reveal = ctx.reveal(el, dur) if el.arrive == "draw" else 1.0
    ctx.ink(el, mark_paths(x, y, size, el.seed), ctx.color(el.get("color", "accent")), float(el.get("weight", 10)), reveal=reveal, wobble=0.6, opacity=fade)
    text = el.get("text")
    age = ctx.age(el) - int(dur)
    if not text or age < 0:
        return
    piece = ctx.piece(("mark-tag", el.id), lambda: map_tag(str(text), ctx.color("on-sheet"), ctx.color("sheet", "paper"), size=int(el.get("tag_size", 32)), seed=el.seed))
    w, h = piece.shape[1], piece.shape[0]
    s = size / 2
    centers = {
        "right": (x + s + 14 + w / 2, y + s * 0.3),
        "left": (x - s - 14 - w / 2, y + s * 0.3),
        "above": (x, y - s - 12 - h / 2),
        "below": (x, y + s + 12 + h / 2),
    }

    def box(side: str) -> Box:
        tx, ty = centers[side]
        return Box(tx - w / 2, ty - h / 2, tx + w / 2, ty + h / 2)

    for side, weight in label_sides(str(el.get("side", "")).lower(), box, ctx.safe, _covered(ctx), ("right", "left", "below", "above")):
        tx, ty = centers[side]
        show = _claim(ctx, box(side))
        if show * weight > 0:
            ctx.put(el, piece, tx, ty, arrive="slap", age=age, angle=core.signed(el.seed, "tilt") * 3, opacity=fade * show * weight, text=True)


# ---------------------------------------------------------------------------
# The ship
# ---------------------------------------------------------------------------


def ship(palette: Palette, seed: Any, data: dict) -> np.ndarray:
    """A three-masted sailing ship seen from the side, bow to the right, engraved in ink with sheet-paper sails and a pennant in the accent.

    Drawn at four times its size and shrunk, so its lines are fine and even.
    It is about 170 px wide; `size` on the element scales it.
    """
    ink, sheet, accent = palette["ink"], palette.get("sheet", "paper"), palette["accent"]
    k = 4 * 170 / 360
    W, H = int(360 * k), int(300 * k)
    rgb = np.empty((H, W, 3), np.float32)
    rgb[:] = sheet
    alpha = np.zeros((H, W), np.uint8)
    layers: list[tuple[np.ndarray, Color]] = []

    def pts(seq: Sequence[Sequence[float]]) -> np.ndarray:
        return np.round(np.asarray(seq, np.float64) * k * SUB).astype(np.int32)

    def stroke(seq: Sequence[Sequence[float]], width: float, color: Color = ink, closed: bool = False) -> None:
        m = np.zeros((H, W), np.uint8)
        cv2.polylines(m, [pts(seq)], closed, 255, max(1, int(round(width * k))), cv2.LINE_AA, 4)
        layers.append((m, color))

    def fill(seq: Sequence[Sequence[float]], color: Color, edge: float = 0.0) -> None:
        m = np.zeros((H, W), np.uint8)
        cv2.fillPoly(m, [pts(seq)], 255, cv2.LINE_AA, 4)
        layers.append((m, color))
        if edge:
            stroke(seq, edge, ink, True)

    def curve(a: Sequence[float], c: Sequence[float], b: Sequence[float], n: int = 16) -> list[list[float]]:
        t = np.linspace(0, 1, n)[:, None]
        p = (1 - t) ** 2 * np.asarray(a) + 2 * (1 - t) * t * np.asarray(c) + t**2 * np.asarray(b)
        return p.tolist()

    def sail(x0: float, x1: float, y0: float, y1: float, belly: float) -> None:
        shape = [[x0 - 3, y0], [x1 + 3, y0], *curve([x1 + 3, y0], [x1 + 6, (y0 + y1) / 2], [x1, y1], 8), *curve([x1, y1], [(x0 + x1) / 2, y1 + belly], [x0, y1], 12), *curve([x0, y1], [x0 - 6, (y0 + y1) / 2], [x0 - 3, y0], 8)]
        fill(shape, sheet, 2.2)
        for i in range(4):
            xs = x0 + (x1 - x0) * (0.07 + 0.075 * i)
            stroke([[xs, y0 + 5], [xs - 1.5, y1 + belly * 0.55 - 4]], 1.0)
        stroke([[x0 - 8, y0], [x1 + 8, y0]], 3.2)

    # rigging behind the sails
    stroke([[175, 26], [44, 150]], 1.1)
    stroke([[175, 26], [300, 168]], 1.1)
    stroke([[262, 66], [352, 136]], 1.1)
    stroke([[84, 64], [44, 150]], 1.1)
    # masts and bowsprit
    stroke([[175, 26], [175, 186]], 4.0)
    stroke([[262, 66], [262, 186]], 3.6)
    stroke([[84, 64], [84, 162]], 3.2)
    stroke([[298, 170], [354, 134]], 4.0)
    # sails, courses below topsails
    sail(132, 218, 94, 168, 12)
    sail(146, 204, 44, 88, 8)
    sail(232, 292, 116, 170, 10)
    sail(240, 284, 72, 110, 7)
    fill([[52, 138], [114, 60], [86, 150]], sheet, 2.2)
    stroke([[46, 146], [118, 54]], 2.6)
    fill([[300, 168], [348, 140], [330, 176]], sheet, 1.8)
    # pennant
    fill([[175, 22], *curve([175, 22], [196, 18], [222, 30], 8), *curve([222, 30], [198, 32], [175, 36], 8)], accent, 1.2)
    # hull: high stern, waist, forecastle, beak; planking in sheet lines
    hull = [
        [36, 150], [112, 158], [118, 180], [248, 184], [254, 168], [300, 166], [322, 182],
        *curve([322, 182], [306, 232], [252, 248], 10), [120, 252], *curve([120, 252], [58, 244], [44, 206], 10), [36, 150],
    ]
    fill(hull, ink)
    for yy, sag in ((198, 6), (214, 7), (230, 6)):
        stroke(curve([46, yy - 10], [180, yy + sag], [310, yy - 12]), 1.6, sheet)
    for gx in (140, 172, 204):
        fill([[gx, 188], [gx + 12, 188], [gx + 12, 196], [gx, 196]], sheet)
    stroke([[36, 150], [112, 158]], 3.0)
    stroke([[254, 168], [300, 166]], 3.0)
    # water
    for x0, y0 in ((70, 262), (150, 266), (232, 262), (300, 258)):
        stroke(curve([x0, y0], [x0 + 14, y0 - 7], [x0 + 28, y0]), 2.0)
    for m, color in layers:
        a = m.astype(np.float32)[..., None] / 255.0
        rgb = rgb * (1 - a) + np.asarray(color, np.float32) * a
        np.maximum(alpha, m, out=alpha)
    big = np.dstack([np.clip(rgb + 0.5, 0, 255).astype(np.uint8), alpha])
    return cv2.resize(big, (W // 4, H // 4), interpolation=cv2.INTER_AREA)


# ---------------------------------------------------------------------------
# The demo
# ---------------------------------------------------------------------------

DEMO_TEXT = (
    "In September 1620, the Mayflower left Plymouth in England with 102 passengers. "
    "The crossing took 66 days. On the way, a boy was born at sea. They named him Oceanus. "
    "In November, they anchored off Cape Cod, in today's Massachusetts. "
    "In December, they settled at Plymouth, across the bay."
)
"""The demo's narration. Every fact in it is the record's: the Mayflower left Plymouth, England, in
September 1620 (the 6th, Old Style) with 102 passengers; the crossing took 66 days; Oceanus Hopkins
was born at sea on the way; the ship anchored in what is now Provincetown Harbor, at the tip of Cape
Cod, in November; and the settlers chose Plymouth, across Cape Cod Bay, in December."""

PLYMOUTH_UK = "Plymouth, United Kingdom"
ANCHORAGE = [-70.17, 42.035]
"""Provincetown Harbor, inside the hook at the tip of Cape Cod."""
PLYMOUTH_MA = [-70.668, 41.958]
"""Plymouth, Massachusetts: the town on the western shore of Cape Cod Bay."""


def demo() -> tuple[dict, dict]:
    """The Mayflower's crossing in 1620, on made-up timing: a hook on Plymouth, the ocean wide, Cape Cod close, Massachusetts painted, Plymouth marked."""
    timing = fake_timing(DEMO_TEXT)

    def w(word: str, off: int = 0, nth: int = 0) -> dict:
        return {"word": word, "off": off, "nth": nth}

    scene = {
        "tail": 2.6,
        "world": {
            "region": [-74.0, 37.0, -1.5, 55.0],
            "places": ["London", "Boston"],
            "labels": ["Cape Cod"],
        },
        "camera": [
            {"at": "start", "view": {"at": PLYMOUTH_UK, "zoom": 16}},
            {"at": w("september"), "view": {"at": PLYMOUTH_UK, "zoom": 22}, "dur": 96, "ease": "smooth"},
            {"at": w("102", -4), "view": {"at": PLYMOUTH_UK, "zoom": 11}, "dur": 40},
            {"at": w("crossing", -8), "view": "wide", "dur": 44, "ease": "smoother"},
            {"at": w("november", -6), "view": {"at": [-70.15, 42.06], "zoom": 30}, "dur": 50, "arc": 0.25},
            {"at": w("massachusetts", -8), "view": {"area": "Massachusetts", "zoom": 0.95}, "dur": 30},
            {"at": w("december", -4), "view": {"at": [-70.5, 41.97], "zoom": 30}, "dur": 34},
            {"at": w("plymouth", -2, nth=1), "view": {"at": [-70.5, 42.0], "zoom": 33}, "dur": 36, "ease": "smooth"},
            {"at": w("bay"), "view": "wide", "dur": 54, "ease": "smoother"},
        ],
        "beats": [{"at": "start", "title": "Hook"}, {"at": w("crossing"), "title": "Pull out"}, {"at": w("november"), "title": "Zoom in"}, {"at": w("bay"), "title": "Payoff"}],
        "elements": [
            {"id": "title", "kind": "card", "at": "start", "until": w("plymouth"), "leave": "cut", "screen": [0.5, 0.3], "tag": "1620", "lines": ["The Mayflower", "sails west"]},
            {"id": "home", "kind": "pin", "at": w("plymouth"), "until": "end", "place": PLYMOUTH_UK, "text": "Plymouth"},
            {"id": "souls", "kind": "letters", "at": w("102"), "until": w("crossing", -2), "leave": "cut", "screen": [0.5, 0.62], "text": "102", "size": 150},
            {
                "id": "voyage",
                "kind": "route",
                "at": w("crossing", 4),
                "end": w("november", 18),
                "until": "end",
                "path": [PLYMOUTH_UK, [-4.6, 49.95], [-6.6, 49.35], [-69.6, 42.2], [-70.08, 42.16], [-70.29, 42.09], ANCHORAGE],
                "prop": "ship",
                "size": 150,
                "dashed": True,
                "ease": "linear",
                "tag": "Sept 1620",
                "tag_at": 0.42,
            },
            {"id": "days", "kind": "letters", "at": w("66"), "until": w("born", -2), "leave": "cut", "screen": [0.5, 0.52], "text": "66 DAYS", "size": 120, "accent": [0, 1]},
            {"id": "baby", "kind": "note", "at": w("oceanus", -2), "until": w("november", -6), "leave": "cut", "screen": [0.5, 0.52], "text": "Oceanus!", "size": 104},
            {"id": "harbor", "kind": "pin", "at": w("anchored"), "until": w("bay"), "leave": "fade", "place": ANCHORAGE, "text": "Provincetown Harbor", "text_size": 40},
            {"id": "colony", "kind": "mark", "at": w("settled"), "until": "end", "place": PLYMOUTH_MA, "text": "Plymouth 1620"},
            {"id": "ma", "kind": "region", "at": w("massachusetts", -2), "until": "end", "area": "Massachusetts", "from": "west", "dur": 22},
        ],
    }
    return scene, timing


def skeleton(size: tuple[int, int]) -> dict:
    """What a new Map Story starts with: a country as the region, the camera on it, and a title card and a pin to copy."""
    return {
        "world": {"region": "Italy", "labels": [], "places": [], "borders": "countries"},
        "camera": [{"at": "start", "view": "wide"}],
        "elements": [
            {"id": "title", "kind": "card", "at": "start", "until": {"frame": 90}, "screen": [0.5, 0.3], "tag": "Year", "lines": ["Your title"]},
            {"id": "pin1", "kind": "pin", "at": {"frame": 30}, "until": "end", "place": "Rome", "text": "Rome"},
        ],
    }


STYLE = Style(
    name="map",
    title="Map Story",
    summary="An engraved map of real geography the camera flies over: regions painted in, routes drawn on with a ship riding them, pins, and X marks with place and year.",
    palette=PALETTE,
    kinds={"region": region, "route": route, "pin": pin, "mark": mark},
    build_world=build_world,
    demo=demo,
    skeleton=skeleton,
    props={"ship": ship},
    grain={"amount": 0.03, "specks": 140, "seed": 5},
    twos=False,
    boil=(1.0, 0.3),
    fonts={"title": "serif", "label": "type-bold", "note": "hand", "body": "serif"},
    problems=problems,
)
