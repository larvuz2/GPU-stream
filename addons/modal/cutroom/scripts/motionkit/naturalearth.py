# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Natural Earth for the map style: the converter the image runs once, and the lookups a scene's names go through.

    python3 naturalearth.py build RAW_DIR OUT_DIR     convert the GeoJSON of RAW_DIR into OUT_DIR
    python3 naturalearth.py find NAME [--data DIR]    what a name resolves to, and where

The map style draws any region of the world from Natural Earth 5.1.2 (public
domain): land, countries, states and provinces, lakes, rivers, the named
seas, populated places, and the named capes and islands. The GeoJSON the
project ships is 90 MB and takes seconds to parse, so the image converts it
once, at build, into files a scene loads in well under a second. This module
does both, and imports only the standard library and NumPy, so the image can
run it before anything else of the motion kit is installed.

**The files.** One compressed `.npz` per layer (`land10`, `land50`,
`countries10`, `countries50`, `states10`, `lakes10`, `lakes50`, `rivers10`,
`rivers50`, `marine50`; the number is the source's scale, 1:10m or 1:50m) and
one `index.json` of everything named. A layer holds rings: a polygon's outer
ring and holes, or a line's run of points. Coordinates are quantized to 1e-4
degree (11 m, far below what 1:10m resolves) and stored as each ring's first
point (`first`, int32) and the steps between its points (`steps`, int16), with
`count`, `feature`, and `hole` per ring and `rank` per feature (the source's
`scalerank` or `min_zoom`, smaller is more important). A step longer than
half a degree is split where it is converted, which keeps every step inside
int16 and keeps a long straight border close to its course once projected.
Decoding is one cumulative sum. The whole folder is about 10 MB.

**Names.** `index.json` lists the countries (by every name and code Natural
Earth gives them), the states and provinces (with the groups they belong to:
England or Scotland within the United Kingdom, a French or Italian region),
the seas, oceans, and lakes with a label point found inside each, the capes
and islands, and the populated places by population. A name is matched after
folding case and accents and dropping punctuation, so "Côte d'Ivoire",
"cote divoire", and "CIV" are one country. One name often means several
places, and the one a story means is rarely the most populous: "Armenia" is a
country before a town in Colombia, "Red Sea" a sea before a province of
Sudan. So a name means, in this order, a country; a sea or lake; a cape or
island; a city; a state or a region of states; a small state; a town (see
[`matches`]). "Name, Country" or "Name, State" keeps the places and states
inside the qualifier, and a code ("GEO", "US-GA") is one country or state
alone. [`doubt`] says when a name could mean another place too, which one it
took, and how to write each so it means that one alone.

**Where the files are.** `MOTIONKIT_DATA` names the folder holding
`naturalearth/` (local work); the image keeps it in `/opt/cutroom/motion`.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import sys
import unicodedata
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any, Callable, Iterable

import numpy as np

QUANTUM = 1e-4
"""Degrees per stored unit."""
MAX_STEP = 5000
"""The longest step kept between two stored points, in units (half a degree)."""
IMAGE_DATA = Path("/opt/cutroom/motion")

POLYGON_LAYERS = {
    "land10": "ne_10m_land",
    "land50": "ne_50m_land",
    "countries10": "ne_10m_admin_0_countries",
    "countries50": "ne_50m_admin_0_countries",
    "states10": "ne_10m_admin_1_states_provinces",
    "lakes10": "ne_10m_lakes",
    "lakes50": "ne_50m_lakes",
    "marine50": "ne_50m_geography_marine_polys",
}
LINE_LAYERS = {
    "rivers10": "ne_10m_rivers_lake_centerlines",
    "rivers50": "ne_50m_rivers_lake_centerlines",
}
PLACES = "ne_10m_populated_places_simple"
POINTS = "ne_10m_geography_regions_points"

ALIASES = {
    "usa": "United States of America",
    "us": "United States of America",
    "united states": "United States of America",
    "america": "United States of America",
    "uk": "United Kingdom",
    "britain": "United Kingdom",
    "great britain": "United Kingdom",
    "holland": "Netherlands",
    "burma": "Myanmar",
    "persia": "Iran",
    "siam": "Thailand",
    "ivory coast": "Côte d'Ivoire",
    "east timor": "Timor-Leste",
    "czech republic": "Czechia",
    "swaziland": "eSwatini",
    "macedonia": "North Macedonia",
    "drc": "Democratic Republic of the Congo",
    "congo kinshasa": "Democratic Republic of the Congo",
    "congo brazzaville": "Republic of the Congo",
    "south korea": "Republic of Korea",
    "north korea": "Democratic People's Republic of Korea",
    "normandy": "Normandie",
    "sardinia": "Sardegna",
    "canary islands": "Canary Is.",
    "alsace": "Alsacia",
    "london": "Greater London",
    "accra": "Greater Accra",
    "skopje": "Greater Skopje",
    "lima": "Lima Metropolitan Area",
}
"""Names people say that Natural Earth may not list, to a name it gives the place.

Countries: its own alternative names cover most of these in its current
release; the table keeps them found whatever a release lists. Regions: it
gives some only in their own language (Normandie, Sardegna) or another
(Alsacia, which both of Alsace's departments carry), and the English name
means every state carrying that one. Capitals: the state a capital's name
finds is not the city's own (the City of London, which Natural Earth also
calls London; a municipality beside Skopje it names Skopje; the region round
Lima), so the capital's name paints its metropolitan area. Among states an
alias means its target alone (`_states`). The table is by name rather than
by code so a place renamed or recoded is still matched through the names the
data gives it.
"""


def key(name: str) -> str:
    """A name folded for matching: no accents, no case, punctuation dropped, `&` as "and", "St" as "saint"."""
    text = unicodedata.normalize("NFKD", str(name))
    text = "".join(ch for ch in text if not unicodedata.combining(ch)).casefold()
    text = text.replace("&", " and ").replace("'", "").replace("’", "")
    text = re.sub(r"[^0-9a-z]+", " ", text).strip()
    return re.sub(r"\bst\b", "saint", text)


def data_dir(root: str | os.PathLike[str] | None = None) -> Path:
    """The folder of converted files: `ROOT/naturalearth`, `ROOT` being `MOTIONKIT_DATA` or the image's."""
    base = Path(root) if root else Path(os.environ.get("MOTIONKIT_DATA") or IMAGE_DATA)
    return base / "naturalearth"


# ---------------------------------------------------------------------------
# Converting
# ---------------------------------------------------------------------------


def _quantized(points: Iterable[Iterable[float]], closed: bool) -> np.ndarray | None:
    """A ring as int64 units with repeats dropped and long steps split; None where too short to draw.

    A closed ring loses the copy of its first point GeoJSON ends it with, since
    every drawing closes a polygon's ring itself; its closing side, back to
    the first point, is split like any other.
    """
    raw = np.asarray([p[:2] for p in points], dtype=np.float64)
    if raw.ndim != 2 or len(raw) == 0:
        return None
    q = np.round(raw / QUANTUM).astype(np.int64)
    keep = np.ones(len(q), dtype=bool)
    keep[1:] = np.any(q[1:] != q[:-1], axis=1)
    q = q[keep]
    if not closed:
        return _split_long_steps(q) if len(q) >= 2 else None
    if len(q) > 1 and np.array_equal(q[0], q[-1]):
        q = q[:-1]
    if len(q) < 3:
        return None
    return _split_long_steps(np.vstack([q, q[:1]]))[:-1]


def _split_long_steps(q: np.ndarray) -> np.ndarray:
    """Insert points on every step longer than `MAX_STEP` units, evenly along it."""
    step = np.diff(q, axis=0)
    parts = np.maximum(1, np.ceil(np.abs(step).max(axis=1) / MAX_STEP).astype(np.int64))
    if parts.max() == 1:
        return q
    out = [q[:1]]
    for i in range(len(step)):
        n = int(parts[i])
        if n == 1:
            out.append(q[i + 1 : i + 2])
            continue
        frac = np.arange(1, n + 1, dtype=np.float64)[:, None] / n
        out.append(np.round(q[i] + step[i] * frac).astype(np.int64))
    return np.concatenate(out)


def _rings(geometry: dict[str, Any] | None) -> list[tuple[list, bool]]:
    """The rings of a GeoJSON geometry, each with whether it is a polygon's hole."""
    if not geometry:
        return []
    kind, coords = geometry.get("type"), geometry.get("coordinates") or []
    if kind == "Polygon":
        return [(ring, i > 0) for i, ring in enumerate(coords)]
    if kind == "MultiPolygon":
        return [(ring, i > 0) for polygon in coords for i, ring in enumerate(polygon)]
    if kind == "LineString":
        return [(coords, False)]
    if kind == "MultiLineString":
        return [(line, False) for line in coords]
    return []


def _rank(props: dict[str, Any]) -> float:
    """A feature's importance, smaller first: its `scalerank`, else its `min_zoom`, else 0."""
    for name in ("scalerank", "min_zoom", "SCALERANK", "MIN_ZOOM"):
        value = props.get(name)
        if isinstance(value, (int, float)) and not (isinstance(value, float) and math.isnan(value)):
            return float(value)
    return 0.0


def convert_layer(features: list[dict[str, Any]], closed: bool) -> dict[str, np.ndarray]:
    """The arrays of one layer, ready for `np.savez_compressed`."""
    firsts, steps, counts, owner, holes = [], [], [], [], []
    for fid, feature in enumerate(features):
        for ring, hole in _rings(feature.get("geometry")):
            q = _quantized(ring, closed)
            if q is None:
                continue
            firsts.append(q[0])
            steps.append(np.diff(q, axis=0))
            counts.append(len(q))
            owner.append(fid)
            holes.append(hole)
    step_all = np.concatenate(steps) if steps else np.zeros((0, 2), np.int64)
    return {
        "first": np.asarray(firsts, dtype=np.int32).reshape(-1, 2),
        "steps": step_all.astype(np.int16),
        "count": np.asarray(counts, dtype=np.int32),
        "feature": np.asarray(owner, dtype=np.int32),
        "hole": np.asarray(holes, dtype=np.uint8),
        "rank": np.asarray([_rank(f.get("properties") or {}) for f in features], dtype=np.float32),
    }


def _read(raw: Path, stem: str) -> list[dict[str, Any]] | None:
    """A GeoJSON file's features, or None where the raw folder lacks it."""
    path = raw / f"{stem}.geojson"
    if not path.exists():
        return None
    with path.open(encoding="utf-8") as handle:
        return json.load(handle).get("features") or []


def _text(value: Any) -> str:
    """A property as clean text: None, NaN, and "-99" become empty."""
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return ""
    text = " ".join(str(value).split())
    return "" if text in ("-99", "-099", "None") else text


def _title(name: str) -> str:
    """A name Natural Earth spells in capitals ("INDIAN OCEAN") in title case; others as they are."""
    return name.title() if name.isupper() else name


def label_point(rings: list[np.ndarray]) -> tuple[float, float]:
    """The point of a polygon farthest inside it, in degrees: where its name sits best.

    `rings` are its outer rings and holes in degrees. A grid over the largest
    outer ring's box is searched for the inside point farthest from every
    edge, in a plane where a degree of longitude is shortened by the cosine of
    the latitude, then searched again around the best point at finer steps.
    The rings are first thinned to about a thousand points in all, evenly,
    since the search costs as much per point and a name needs the shape,
    not every inlet.
    """
    step = max(1, math.ceil(sum(len(r) for r in rings) / 1000))
    rings = [r[::step] for r in rings if len(r[::step]) >= 3] or [max(rings, key=len)]
    outer = max(rings, key=lambda r: np.ptp(r[:, 0]) * np.ptp(r[:, 1]))
    lat0 = float(np.mean(outer[:, 1]))
    squash = max(0.2, math.cos(math.radians(lat0)))
    edges_a = np.concatenate([r for r in rings])
    edges_b = np.concatenate([np.roll(r, -1, axis=0) for r in rings])
    ax, ay = edges_a[:, 0] * squash, edges_a[:, 1]
    bx, by = edges_b[:, 0] * squash, edges_b[:, 1]
    lo, hi = outer.min(axis=0), outer.max(axis=0)
    best = ((lo + hi) / 2).astype(np.float64)
    span = (hi - lo).astype(np.float64)
    best_score = -1.0
    for _ in range(4):
        gx = np.linspace(best[0] - span[0] / 2, best[0] + span[0] / 2, 24)
        gy = np.linspace(best[1] - span[1] / 2, best[1] + span[1] / 2, 24)
        px, py = (a.ravel() for a in np.meshgrid(gx, gy))
        cx, cy = px[:, None] * squash, py[:, None]
        crosses = ((ay > cy) != (by > cy)) & (cx < (bx - ax) * (cy - ay) / np.where(by == ay, 1e-12, by - ay) + ax)
        inside = np.count_nonzero(crosses, axis=1) % 2 == 1
        dx, dy = bx - ax, by - ay
        t = np.clip(((cx - ax) * dx + (cy - ay) * dy) / np.maximum(dx * dx + dy * dy, 1e-18), 0, 1)
        dist = np.hypot(cx - (ax + t * dx), cy - (ay + t * dy)).min(axis=1)
        dist[~inside] = -1
        i = int(np.argmax(dist))
        if dist[i] > best_score:
            best_score = float(dist[i])
            best = np.array([px[i], py[i]])
        span = span / 6
    return round(float(best[0]), 4), round(float(best[1]), 4)


def _country_record(props: dict[str, Any]) -> dict[str, Any]:
    """A country's entry in the index."""
    a3 = _text(props.get("ADM0_A3"))
    names = [
        props.get(k)
        for k in ("NAME", "NAME_LONG", "ADMIN", "NAME_EN", "FORMAL_EN", "NAME_SORT", "BRK_NAME", "GEOUNIT", "SUBUNIT", "NAME_CIAWF", "ABBREV")
    ]
    alt = _text(props.get("NAME_ALT"))
    names += alt.split("|") if alt else []
    codes = [props.get(k) for k in ("ISO_A2", "ISO_A3", "ISO_A2_EH", "ISO_A3_EH", "ADM0_A3", "SOV_A3", "GU_A3", "SU_A3", "BRK_A3")]
    return {
        "name": _text(props.get("NAME")) or _text(props.get("ADMIN")),
        "a3": a3,
        "iso2": _text(props.get("ISO_A2_EH")) or _text(props.get("ISO_A2")),
        "label": [round(float(props.get("LABEL_X") or 0), 4), round(float(props.get("LABEL_Y") or 0), 4)],
        "pop": int(props.get("POP_EST") or 0),
        "min_label": float(props.get("MIN_LABEL") or 0),
        "names": sorted({_text(n) for n in names if _text(n)}),
        "codes": sorted({_text(c).upper() for c in codes if _text(c)}),
    }


def _state_record(props: dict[str, Any]) -> dict[str, Any]:
    """A state or province's entry in the index."""
    names = [*(props.get(k) for k in ("name", "name_en", "gn_name", "woe_name")), _text(props.get("woe_label")).split(",")[0]]
    alt = _text(props.get("name_alt"))
    names += alt.split("|") if alt else []
    groups = []
    if _text(props.get("geonunit")) and _text(props.get("geonunit")) != _text(props.get("admin")):
        groups.append(_text(props.get("geonunit")))
    if _text(props.get("region")):
        groups.append(_text(props.get("region")))
    return {
        "name": _text(props.get("name")) or _text(props.get("name_en")),
        "country": _text(props.get("adm0_a3")),
        "iso": _text(props.get("iso_3166_2")),
        "postal": _text(props.get("postal")),
        "label": [round(float(props.get("longitude") or 0), 4), round(float(props.get("latitude") or 0), 4)],
        "rank": _rank(props),
        "names": sorted({_text(n) for n in names if _text(n)}),
        "groups": groups,
    }


def _names(props: dict[str, Any], alt: str) -> list[str]:
    """A feature's name, its English name, and its alternative names (`alt` the field holding them, `|` between)."""
    names = [_title(_text(props.get("name"))), _text(props.get("name_en")), *_text(props.get(alt)).split("|")]
    return sorted({n for n in names if n})


def build(raw: Path, out: Path) -> dict[str, Any]:
    """Convert every layer the raw folder holds and write the index; return a summary of what was written.

    A layer whose file is missing is left out and said so in the summary, so a
    partial raw folder (a test's fixture) still converts.
    """
    out.mkdir(parents=True, exist_ok=True)
    summary: dict[str, Any] = {"layers": {}, "missing": []}
    index: dict[str, Any] = {"version": 2, "source": "Natural Earth 5.1.2", "quantum": QUANTUM}
    converted: dict[str, dict[str, np.ndarray]] = {}
    raws: dict[str, list[dict[str, Any]]] = {}
    for name, stem in {**POLYGON_LAYERS, **LINE_LAYERS}.items():
        features = _read(raw, stem)
        if features is None:
            summary["missing"].append(stem)
            continue
        arrays = convert_layer(features, closed=name in POLYGON_LAYERS)
        np.savez_compressed(out / f"{name}.npz", **arrays)
        converted[name], raws[name] = arrays, features
        summary["layers"][name] = {"features": len(features), "rings": int(len(arrays["count"])), "points": int(arrays["count"].sum())}

    if "countries10" in raws:
        index["countries"] = [_country_record(f.get("properties") or {}) for f in raws["countries10"]]
        by_a3 = {c["a3"]: i for i, c in enumerate(index["countries"])}
        if "countries50" in raws:
            index["countries50"] = [by_a3.get(_text((f.get("properties") or {}).get("ADM0_A3")), -1) for f in raws["countries50"]]
    if "states10" in raws:
        index["states"] = [_state_record(f.get("properties") or {}) for f in raws["states10"]]
    if "marine50" in raws:
        marine = decode(converted["marine50"], "marine50")
        seas = []
        for fid, feature in enumerate(raws["marine50"]):
            props = feature.get("properties") or {}
            rings = [marine.ring(int(r)) for r in marine.rings_of([fid])]
            seas.append(
                {
                    "name": _title(_text(props.get("name"))),
                    "kind": _text(props.get("featurecla")).lower(),
                    "rank": _rank(props),
                    "label": list(label_point(rings)) if rings else [0.0, 0.0],
                    "names": _names(props, "namealt"),
                }
            )
        index["seas"] = seas
    if "lakes10" in raws:
        lakes = decode(converted["lakes10"], "lakes10")
        index["lakes"] = []
        for fid, feature in enumerate(raws["lakes10"]):
            props = feature.get("properties") or {}
            rings = [lakes.ring(int(r)) for r in lakes.rings_of([fid])]
            if _text(props.get("name")) and rings:
                names = [_text(props.get("name")), *_text(props.get("name_alt")).split("|")]
                lake = {"feature": fid, "name": names[0], "rank": _rank(props), "label": list(label_point(rings))}
                index["lakes"].append({**lake, "names": [n for n in names if n], "short": _text(props.get("name_en"))})

    places = _read(raw, PLACES)
    if places is None:
        summary["missing"].append(PLACES)
    else:
        rows = sorted((f.get("properties") or {} for f in places), key=lambda p: -float(p.get("pop_max") or 0))
        index["places"] = {
            "name": [_text(p.get("name")) for p in rows],
            "alt": [_text(p.get("nameascii")) + ("|" + _text(p.get("namealt")) if _text(p.get("namealt")) else "") for p in rows],
            "country": [_text(p.get("adm0_a3")) or _text(p.get("sov_a3")) for p in rows],
            "adm1": [_text(p.get("adm1name")) for p in rows],
            "lon": [round(float(p.get("longitude") or 0), 4) for p in rows],
            "lat": [round(float(p.get("latitude") or 0), 4) for p in rows],
            "pop": [int(p.get("pop_max") or 0) for p in rows],
            "rank": [_rank(p) for p in rows],
            "capital": [int(_text(p.get("featurecla")) == "Admin-0 capital") for p in rows],
        }
    points = _read(raw, POINTS)
    if points is None:
        summary["missing"].append(POINTS)
    else:
        index["points"] = [
            {
                "name": _text((f.get("properties") or {}).get("name")),
                "names": _names(f.get("properties") or {}, "name_alt"),
                "kind": _text((f.get("properties") or {}).get("featurecla")).lower(),
                "rank": _rank(f.get("properties") or {}),
                "lon": round(float((f.get("properties") or {}).get("long_x") or f["geometry"]["coordinates"][0]), 4),
                "lat": round(float((f.get("properties") or {}).get("lat_y") or f["geometry"]["coordinates"][1]), 4),
            }
            for f in points
            if f.get("geometry")
        ]
    with (out / "index.json").open("w", encoding="utf-8") as handle:
        json.dump(index, handle, ensure_ascii=False, separators=(",", ":"))
    summary["bytes"] = sum(p.stat().st_size for p in out.iterdir() if p.is_file())
    return summary


# ---------------------------------------------------------------------------
# Loading
# ---------------------------------------------------------------------------


@dataclass
class Layer:
    """One converted layer: every ring's points in degrees, and which feature each ring belongs to.

    `xy` holds every ring's points one after another, `starts[i]:starts[i+1]`
    being ring `i`; `bbox` is each ring's `[lon0, lat0, lon1, lat1]`.
    """

    name: str
    xy: np.ndarray
    starts: np.ndarray
    feature: np.ndarray
    hole: np.ndarray
    rank: np.ndarray
    bbox: np.ndarray = field(init=False)

    def __post_init__(self) -> None:
        """Each ring's box, from its points."""
        if len(self.feature) == 0:
            self.bbox = np.zeros((0, 4), np.float64)
            return
        lo = np.minimum.reduceat(self.xy, self.starts[:-1], axis=0)
        hi = np.maximum.reduceat(self.xy, self.starts[:-1], axis=0)
        self.bbox = np.hstack([lo, hi])

    def ring(self, i: int) -> np.ndarray:
        """Ring `i`'s points, `(n, 2)` lon/lat."""
        return self.xy[self.starts[i] : self.starts[i + 1]]

    def rings_of(self, features: Iterable[int]) -> np.ndarray:
        """The indices of the rings of some features."""
        return np.nonzero(np.isin(self.feature, np.fromiter(features, dtype=np.int64)))[0]

    def select(self, box: tuple[float, float, float, float]) -> np.ndarray:
        """The indices of the rings whose box meets `[lon0, lat0, lon1, lat1]`; a box with `lon0 > lon1` crosses 180."""
        lon0, lat0, lon1, lat1 = box
        lat_ok = (self.bbox[:, 3] >= lat0) & (self.bbox[:, 1] <= lat1)
        if lon1 - lon0 >= 360:
            return np.nonzero(lat_ok)[0]
        if lon0 <= lon1:
            lon_ok = (self.bbox[:, 2] >= lon0) & (self.bbox[:, 0] <= lon1)
        else:
            lon_ok = (self.bbox[:, 2] >= lon0) | (self.bbox[:, 0] <= lon1)
        return np.nonzero(lat_ok & lon_ok)[0]


def decode(arrays: Any, name: str = "") -> Layer:
    """A `Layer` from the arrays `convert_layer` wrote: each ring's steps summed onto its first point."""
    first = np.asarray(arrays["first"], dtype=np.int64)
    steps = np.asarray(arrays["steps"], dtype=np.int64)
    count = np.asarray(arrays["count"], dtype=np.int64)
    starts = np.concatenate([[0], np.cumsum(count)]).astype(np.int64)
    total = int(starts[-1])
    full = np.zeros((total, 2), dtype=np.int64)
    if total:
        body = np.ones(total, dtype=bool)
        body[starts[:-1]] = False
        full[body] = steps
        full[starts[:-1]] = first
        summed = np.cumsum(full, axis=0)
        ring_of = np.repeat(np.arange(len(count)), count)
        base = summed[starts[:-1]] - first
        full = summed - base[ring_of]
    return Layer(
        name=name,
        xy=full.astype(np.float64) * QUANTUM,
        starts=starts,
        feature=np.asarray(arrays["feature"], dtype=np.int64),
        hole=np.asarray(arrays["hole"], dtype=bool),
        rank=np.asarray(arrays["rank"], dtype=np.float32),
    )


@lru_cache(maxsize=None)
def layer(name: str, root: str | None = None) -> Layer:
    """A converted layer by name (`land10`, `countries50`, ...), loaded once a process."""
    path = data_dir(root) / f"{name}.npz"
    if not path.exists():
        raise FileNotFoundError(f"no Natural Earth layer {name!r} at {path}; run `naturalearth.py build`")
    with np.load(path) as arrays:
        return decode(arrays, name)


@lru_cache(maxsize=None)
def index(root: str | None = None) -> dict[str, Any]:
    """The converted index of names, loaded once a process."""
    path = data_dir(root) / "index.json"
    if not path.exists():
        raise FileNotFoundError(f"no Natural Earth index at {path}; run `naturalearth.py build`")
    with path.open(encoding="utf-8") as handle:
        return json.load(handle)


# ---------------------------------------------------------------------------
# Looking names up
# ---------------------------------------------------------------------------


@dataclass(frozen=True)
class Place:
    """Something a name resolved to: where its label goes, what it is, and the polygons it covers if any.

    `what` is `country`, `sea`, `lake`, `point` (a cape or island), `place`,
    `state`, or `group` (states sharing a name or a region). `layer` and
    `features` name the polygons of an area: a country's in `countries10`,
    a state's in `states10`, a sea's in `marine50`, a lake's in `lakes10`; a
    place or point has none.
    """

    name: str
    lon: float
    lat: float
    what: str
    country: str = ""
    population: int = 0
    layer: str = ""
    features: tuple[int, ...] = ()


@dataclass(frozen=True)
class _Match:
    """A `Place` a name may mean, with what ranks it and how to name it alone.

    `tier` is its kind's standing (`matches`) and `order` breaks ties within
    a tier; `minor` marks a town or a single county or district
    (`MINOR_RANK`). `called` is what it is ("city", "state", "bay") and
    `where` where ("Kentucky, United States of America"); `spelled` are
    names that may mean it alone, which `doubt` tries in turn.
    """

    place: Place
    tier: int
    order: tuple[float, ...]
    minor: bool = False
    called: str = ""
    where: str = ""
    spelled: tuple[str, ...] = ()

    @property
    def home(self) -> str:
        """What it is ranked together with: its country, or itself where it has none (a sea, a lake, a cape)."""
        return self.place.country or f"{self.place.what} {self.place.lon} {self.place.lat}"


MINOR_RANK = 6
"""The `scalerank` from which Natural Earth's populated place is a town and its state a county or district.

A place, or a single state, ranked so is minor: it gives way to anything
of its name elsewhere that is not, and a bare name that means one is
doubted (`doubt`), since Natural Earth lists a few thousand towns and a
story's may be a namesake it lacks.
"""
WITHIN = {"country": 0, "point": 0, "place": 1, "state": 2, "group": 2}
"""Within one country, the order of what a name means there: the country or a cape or island, its place, then its state's area."""


@lru_cache(maxsize=None)
def _tables(root: str | None = None) -> dict[str, dict[str, list[int]]]:
    """Every folded name of the index, by kind, to the entries it may mean.

    A sea's name without "North" or "South" is its own ("Atlantic Ocean" is
    both halves); without "Sea" or "Ocean" too ("Atlantic", "Mediterranean")
    it goes in `sea short`, and a lake's English name, which Natural Earth
    gives without "Lake" or "Reservoir" ("Winnipeg", "Geneva"), in `lake
    short`: both are read only when nothing else has the name, so "Geneva"
    is the city and "Bismarck" the city before the Bismarck Sea. `ALIASES`
    add their names to whatever carries the name they stand for.
    """
    data = index(root)
    kinds = ("country", "state", "group", "sea", "sea short", "lake", "lake short", "point", "place")
    tables: dict[str, dict[str, list[int]]] = {k: {} for k in kinds}

    def add(kind: str, name: str, i: int) -> None:
        k = key(name)
        if k and i not in tables[kind].setdefault(k, []):
            tables[kind][k].append(i)

    for i, c in enumerate(data.get("countries", [])):
        for name in c["names"] + c["codes"]:
            add("country", name, i)
    for i, s in enumerate(data.get("states", [])):
        for name in s["names"] + ([s["iso"]] if s["iso"] else []):
            add("state", name, i)
        for group in s["groups"]:
            add("group", group, i)
    for i, s in enumerate(data.get("seas", [])):
        for name in s["names"]:
            add("sea", name, i)
            bare = re.sub(r"^(north|south)\s+", "", name, flags=re.IGNORECASE)
            if bare != name:
                add("sea", bare, i)
            short = re.sub(r"\s+(sea|ocean)$", "", bare, flags=re.IGNORECASE)
            if short != bare and len(short) >= 6 and " " not in short:
                add("sea short", short, i)
    for i, lake in enumerate(data.get("lakes", [])):
        for name in lake["names"]:
            add("lake", name, i)
        add("lake short", lake["short"], i)
    for i, p in enumerate(data.get("points", [])):
        for name in p["names"]:
            add("point", name, i)
    places = data.get("places", {})
    for i, name in enumerate(places.get("name", [])):
        for alt in [name, *places["alt"][i].split("|")]:
            add("place", alt, i)
            if "," in alt:
                add("place", alt.split(",")[0], i)
    for alias, target in ALIASES.items():
        for kind in tables:
            for i in list(tables[kind].get(key(target), [])):
                add(kind, alias, i)
    return tables


def _seas(found: list[int], data: dict[str, Any], label: str) -> list[_Match]:
    """Seas by index as one match: "Atlantic Ocean" is both halves, labeled as asked."""
    if not found:
        return []
    seas = data["seas"]
    best = min(found, key=lambda i: seas[i]["rank"])
    name = seas[best]["name"] if len(found) == 1 else label
    hit = Place(name, seas[best]["label"][0], seas[best]["label"][1], "sea", "", 0, "marine50", tuple(sorted(found)))
    return [_Match(hit, 1, (seas[best]["rank"],), called=seas[best]["kind"] or "sea", spelled=(name,))]


def _lakes(found: list[int], data: dict[str, Any]) -> list[_Match]:
    """Lakes by index, each a match."""
    out = []
    for i in found:
        lake = data["lakes"][i]
        hit = Place(lake["name"], lake["label"][0], lake["label"][1], "lake", "", 0, "lakes10", (lake["feature"],))
        out.append(_Match(hit, 1, (lake["rank"],), called="lake", spelled=tuple(lake["names"])))
    return out


def _states(k: str, label: str, allowed: Callable[[str], bool], data: dict[str, Any], tables: dict[str, dict[str, list[int]]]) -> list[_Match]:
    """The states a folded name means, one match a country: every state there carrying the name, or the one named so.

    A name several states carry as an alternative ("Brittany" on each of its
    departments) or as their region or country part ("Wales") means all of
    them together; where one state is named so outright ("Washington") it
    alone is meant, not the others that carry the name ("District of
    Columbia", whose English name it is). An alias means only the states its
    target names (`ALIASES`).
    """
    k = key(ALIASES.get(k, k))
    states = data.get("states", [])
    countries = {c["a3"]: c for c in data.get("countries", [])}
    by_country: dict[str, list[int]] = {}
    for i in dict.fromkeys(tables["state"].get(k, []) + tables["group"].get(k, [])):
        if allowed(states[i]["country"]):
            by_country.setdefault(states[i]["country"], []).append(i)
    out = []
    for a3, found in by_country.items():
        chosen = [i for i in found if key(states[i]["name"]) == k] or found
        rank = min(states[i]["rank"] for i in chosen)
        where = countries[a3]["name"] if a3 in countries else a3
        pop = countries[a3]["pop"] if a3 in countries else 0
        if len(chosen) == 1:
            s = states[chosen[0]]
            hit = Place(s["name"], s["label"][0], s["label"][1], "state", a3, 0, "states10", (chosen[0],))
            spelled = (f"{s['name']}, {where}", f"{label}, {where}", s["iso"])
        else:
            lon = float(np.mean([states[i]["label"][0] for i in chosen]))
            lat = float(np.mean([states[i]["label"][1] for i in chosen]))
            hit = Place(label, lon, lat, "group", a3, 0, "states10", tuple(sorted(chosen)))
            spelled = (f"{label}, {where}",)
        minor = len(chosen) == 1 and rank >= MINOR_RANK
        called = "state" if len(chosen) == 1 else "region"
        out.append(_Match(hit, 5 if minor else 4, (rank, -pop), minor, called, where, tuple(dict.fromkeys(n for n in spelled if n))))
    return out


def _places(found: list[int], data: dict[str, Any]) -> list[_Match]:
    """Populated places by index, each a match: a city, or from `MINOR_RANK` on a town."""
    places = data["places"]
    names = {c["a3"]: c["name"] for c in data.get("countries", [])}
    out = []
    for i in found:
        name, a3, adm1, rank = places["name"][i], places["country"][i], places["adm1"][i], places["rank"][i]
        country = names.get(a3, "")
        twin = any(places["country"][j] == a3 for j in found if j != i)
        spelled = [f"{name}, {adm1}"] if twin and adm1 else []
        spelled += [f"{name}, {country}"] if country else []
        spelled += [f"{name}, {adm1}"] if adm1 else []
        hit = Place(name, places["lon"][i], places["lat"][i], "place", a3, places["pop"][i])
        minor = rank >= MINOR_RANK
        where = ", ".join(n for n in (adm1, country) if n)
        out.append(_Match(hit, 6 if minor else 3, (rank, -places["pop"][i]), minor, "town" if minor else "city", where, tuple(dict.fromkeys(spelled))))
    return out


@lru_cache(maxsize=4096)
def _matches(name: str, root: str | None = None) -> tuple[_Match, ...]:
    """Everything a name may mean, the one a story most likely means first (`matches`)."""
    data, tables = index(root), _tables(root)
    k, label = key(name), name.strip()
    bare, _, qualifier = name.partition(",")
    if qualifier.strip() and not any(k in table for table in tables.values()):
        k, label = key(bare), bare.strip()
        codes, adm1 = {data["countries"][i]["a3"] for i in tables["country"].get(key(qualifier), [])}, key(qualifier)
        places = data.get("places", {})
        hits = [i for i in tables["place"].get(k, []) if places["country"][i] in codes or key(places["adm1"][i]) == adm1]
        found = _places(hits, data) + _states(k, label, lambda a3: a3 in codes, data, tables)
    else:
        found = []
        for i in tables["country"].get(k, []):
            c = data["countries"][i]
            hit = Place(c["name"], c["label"][0], c["label"][1], "country", c["a3"], c["pop"], "countries10", (i,))
            found.append(_Match(hit, 0, (-c["pop"],), called="country", spelled=(c["name"], c["a3"])))
        found += _seas(tables["sea"].get(k, []), data, label) + _lakes(tables["lake"].get(k, []), data)
        areas = _states(k, label, lambda a3: True, data, tables)
        for i in tables["point"].get(k, []):
            p = data["points"][i]
            home = next((m.place.country for m in found + areas if m.place.country and abs(m.place.lon - p["lon"]) < 2 and abs(m.place.lat - p["lat"]) < 2), "")
            hit = Place(p["name"], p["lon"], p["lat"], "point", home)
            found.append(_Match(hit, 2, (p["rank"],), called=p["kind"] or "point", spelled=tuple(sorted(p["names"], key=len, reverse=True))))
        found += _places(tables["place"].get(k, []), data) + areas
        found = found or _seas(tables["sea short"].get(k, []), data, label) + _lakes(tables["lake short"].get(k, []), data)
    lead: dict[str, tuple[float, ...]] = {}
    for m in found:
        lead[m.home] = min(lead.get(m.home, (99.0,)), (m.tier, *m.order))
    found.sort(key=lambda m: (lead[m.home], m.home, WITHIN.get(m.place.what, 0), m.tier, m.order))
    return tuple(found)


def matches(name: str, root: str | None = None) -> list[Place]:
    """Everything a name may mean, the one a story most likely means first.

    A name means, in order: a country; a sea or lake; a cape or island; a
    city; a state or region; then a single county or district, and a town
    (`MINOR_RANK`). What lies in one country is ranked together by the best
    of it, and listed there country, cape or island, place, then state:
    "Paris" is the city before its department, "Cadiz" the Spanish town
    before the Philippine one of the same size, and "Gaza" Gaza City and
    then the Gaza Strip it lies in, ahead of the province in Mozambique. A
    cape or island within two degrees of a country or state of its name is
    ranked with it, as it is that place: the area of "Ascension" is the
    island's own, and "Bermuda" the island and the country at once. "Name,
    Country" or "Name, State" keeps only the places and states of that
    country or state ("Portland, Maine", "Georgia, United States"); a state's
    ISO code ("US-GA") and a country's ("GEO") are names of their own.
    """
    return [m.place for m in _matches(str(name), root)]


def locate(name: str, root: str | None = None) -> Place | None:
    """What a name most likely means (`matches`), or None where it means nothing Natural Earth knows."""
    found = _matches(str(name), root)
    return found[0].place if found else None


def area(name: str, root: str | None = None) -> Place | None:
    """The area a name most likely means, for painting: a country, sea, lake, state, or region; never a city."""
    return next((m.place for m in _matches(str(name), root) if m.place.layer), None)


def _taken(name: str, root: str | None, painted: bool) -> _Match | None:
    """What a name is taken as: its first match, or its first with an area where it is painted."""
    return next((m for m in _matches(name, root) if m.place.layer or not painted), None)


def _doubted(name: str, root: str | None, painted: bool) -> tuple[_Match, list[_Match], bool] | None:
    """What a bare name is taken as, the other matches a story could as well mean, and whether what is taken is minor.

    What is taken is minor when everything the name means in its country is,
    so the Gaza Strip painted for "Gaza" stands with Gaza City. Left out of
    the others are what shares what is taken's country and is not a second
    place of the name (the country's own island, a city's department, and
    where painted the city whose area is taken); a state or region of a
    country the name also means as the country, a cape or island, or a place
    (it is that one's area); a state where a sea or lake is taken (it is
    named for the water: the Red Sea state of Sudan, which Natural Earth
    ranks with Bavaria, as it ranks no state by how known it is); and, where
    what is taken is not minor, every minor match, since a town across the
    world is not what a story naming a country means.
    """
    taken = _taken(name, root, painted)
    if taken is None:
        return None
    everything = _matches(name, root)
    minor = all(m.minor for m in everything if m.home == taken.home)
    named = {m.place.country for m in everything if m.place.what in ("country", "point", "place")}

    def rival(m: _Match) -> bool:
        if m is taken or (m.minor and not minor):
            return False
        if m.home == taken.home:
            return not painted and m.place.what == taken.place.what == "place"
        return not (m.place.what in ("state", "group") and (m.place.country in named or taken.place.what in ("sea", "lake")))

    others = [m for m in everything if rival(m)]
    return taken, others, minor


def _same(a: Place, b: Place) -> bool:
    """Whether two places are one: the same polygons, or the same point."""
    return a.what == b.what and a.layer == b.layer and a.features == b.features and (bool(a.layer) or (a.lon, a.lat) == (b.lon, b.lat))


def _spelling(m: _Match, root: str | None, painted: bool) -> str:
    """A name that means `m` alone, as painted where it is and has an area, and is not doubted, quoted; else its `[lon, lat]`."""
    painted = painted and bool(m.place.layer)
    for name in m.spelled:
        found = _taken(name, root, painted)
        if found is not None and _same(found.place, m.place):
            seen = None if "," in name else _doubted(name, root, painted)
            if seen is None or not (seen[1] or seen[2]):
                return f'"{name}"'
    return f"[{m.place.lon:g}, {m.place.lat:g}]"


def doubt(name: str, root: str | None = None, painted: bool = False) -> str | None:
    """Why a bare name may not mean what the map takes it for, and how to say which, as a sentence; None where it plainly means one.

    A name is doubted when it may as well mean another place (`_doubted`),
    or when it means a town or a single county or district (`MINOR_RANK`),
    whose namesake a story may mean though Natural Earth lacks it. The
    sentence says what is taken, gives a name that means it alone, and one
    for each other place; a qualified name ("Name, Country") is never
    doubted. `painted` weighs only what has an area to paint.
    """
    text = str(name).strip()
    seen = None if "," in text else _doubted(text, root, painted)
    if seen is None or not (seen[1] or seen[2]):
        return None
    taken, others, minor = seen
    options = [f"{_spelling(taken, root, painted)} to keep it"]
    options += [f"{_spelling(m, root, painted)} for the {m.called}" + (f" in {m.where}" if m.where else "") for m in others[:4]]
    if minor and not painted:
        options.append("[lon, lat] for one Natural Earth does not list")
    said = options[0] if len(options) == 1 else " or ".join(options) if len(options) == 2 else ", ".join(options[:-1]) + ", or " + options[-1]
    meaning = "may mean more than one place and is taken" if others else "is taken"
    return f'"{text}" {meaning} as the {taken.called}' + (f" in {taken.where}" if taken.where else "") + f"; write {said}"


def lonlat(where: Any, root: str | None = None) -> tuple[float, float]:
    """A place as `(lon, lat)`: a `[lon, lat]` pair as it is, or a name through `locate`.

    Raises `KeyError` naming the place when no name matches, so a scene's
    typo is reported as itself.
    """
    if isinstance(where, (list, tuple)) and len(where) == 2 and all(isinstance(v, (int, float)) for v in where):
        return float(where[0]), float(where[1])
    if isinstance(where, dict) and "lon" in where and "lat" in where:
        return float(where["lon"]), float(where["lat"])
    hit = locate(str(where), root)
    if hit is None:
        raise KeyError(f"Natural Earth knows no place called {where!r}")
    return hit.lon, hit.lat


def area_rings(hit: Place, detail: str = "10", root: str | None = None) -> list[tuple[np.ndarray, bool]]:
    """An area's rings in degrees, each with whether it is a hole, at 1:10m (`"10"`) or 1:50m (`"50"`) detail.

    A country at 1:50m is found by its code, since the two scales number their
    features differently; seas exist at 1:50m only.
    """
    if not hit.layer:
        return []
    name, features = hit.layer, list(hit.features)
    if hit.layer == "countries10" and detail == "50":
        mapping = index(root).get("countries50", [])
        features = [i for i, c in enumerate(mapping) if c in hit.features]
        name = "countries50"
    data = layer(name, root)
    return [(data.ring(int(r)), bool(data.hole[r])) for r in data.rings_of(features)]


def area_box(hit: Place, root: str | None = None) -> tuple[float, float, float, float] | None:
    """An area's `[lon0, lat0, lon1, lat1]`, its far-flung islands left out so "France" is not half the globe.

    The largest ring is kept, then every ring whose box comes within a gap of
    the kept ones' box (2.5 degrees, or a twelfth of the largest ring's
    extent), until none is added: Corsica stays with France and Hokkaido with
    Japan, while French Guiana, Alaska, and Hawaii are left to be named on
    their own. Longitudes are taken the short way from the largest ring, so
    an area across 180 degrees gets a box with `lon1 > 180`.
    """
    rings = area_rings(hit, "50" if hit.layer == "countries10" else "10", root) or area_rings(hit, "10", root)
    outer = [r for r, hole in rings if not hole]
    if not outer:
        return None
    sizes = [float(np.ptp(r[:, 0]) * np.ptp(r[:, 1])) + len(r) * 1e-6 for r in outer]
    main = outer[int(np.argmax(sizes))]
    c_lon = float(np.mean(main[:, 0]))
    shifted = [np.column_stack([c_lon + (r[:, 0] - c_lon + 180) % 360 - 180, r[:, 1]]) for r in outer]
    boxes = np.array([[r[:, 0].min(), r[:, 1].min(), r[:, 0].max(), r[:, 1].max()] for r in shifted])
    gap = max(2.5, float(max(np.ptp(main[:, 0]), np.ptp(main[:, 1]))) / 12)
    kept = np.zeros(len(outer), dtype=bool)
    kept[int(np.argmax(sizes))] = True
    while True:
        box = np.concatenate([boxes[kept, :2].min(axis=0), boxes[kept, 2:].max(axis=0)])
        near = (boxes[:, 2] >= box[0] - gap) & (boxes[:, 0] <= box[2] + gap) & (boxes[:, 3] >= box[1] - gap) & (boxes[:, 1] <= box[3] + gap)
        if not np.any(near & ~kept):
            break
        kept |= near
    lon0 = (float(box[0]) + 180) % 360 - 180
    return lon0, float(box[1]), lon0 + float(box[2] - box[0]), float(box[3])


def main(argv: list[str] | None = None) -> int:
    """The command line: `build RAW_DIR OUT_DIR`, or `find NAME`, which prints every match, the first taken, and its doubt."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    sub = parser.add_subparsers(dest="command", required=True)
    b = sub.add_parser("build", help="convert the raw GeoJSON into compact files")
    b.add_argument("raw", type=Path)
    b.add_argument("out", type=Path)
    f = sub.add_parser("find", help="what a name resolves to")
    f.add_argument("name")
    f.add_argument("--data", help="the folder holding naturalearth/ (default MOTIONKIT_DATA)")
    args = parser.parse_args(argv)
    if args.command == "build":
        summary = build(args.raw, args.out)
        print(json.dumps(summary, indent=1))
        return 0
    found = matches(args.name, args.data)
    if not found:
        print(f"no match for {args.name!r}", file=sys.stderr)
        return 1
    for hit in found:
        print(json.dumps(hit.__dict__, ensure_ascii=False))
    print(doubt(args.name, args.data) or "no doubt")
    return 0


if __name__ == "__main__":
    sys.exit(main())
