# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The line-icon library: find an icon by keyword, read its strokes, and put them in the order a hand draws them.

The icons are Lucide's (ISC license), 24x24 line drawings with a stroke of
2, one file each under `icons/icons/` of the motion data folder
(`MOTIONKIT_DATA`, else `/opt/cutroom/motion`). A file's name is its keyword
list in kebab case (`dollar-sign`, `building-2`, `circle-question-mark`), so
finding an icon is matching words against names:

1. the exact name;
2. for a single everyday word whose icon is named otherwise, that icon
   (`money` is `banknote`, `fire` is `flame`, `idea` is `lightbulb`), from a
   short list kept only where the library has the name;
3. names holding every word asked for as a whole word, fewer extra words
   first and the first asked word earlier in the name first (`house` finds
   `house` before `house-plus`, `dollar` finds `dollar-sign`, and `glass of
   water` finds `glass-water`, since `of` and its like name nothing);
4. near misses, offered and never taken: the everyday words' icons for one
   word of several, names holding some of the words, then names merely
   containing the text (`man` is inside `mango`).

A plural is matched as its singular too. `find_icons` returns the ranking,
near misses included, for `cutroom motion icons`; `resolve_icon` takes only
the first three kinds of match (`SURE`), and otherwise raises naming the
near misses, so a scene never draws a mango for a man.

**Drawing order.** A file lists strokes in the order its author built
them, which is not how a person draws: a person draws the big outline first,
starting from the top, then the parts nearest the pen, and the dots last.
`drawing_order` does that greedily: it starts with the topmost of the large
strokes, then repeatedly takes the stroke whose entry point is nearest the
pen (a large stroke counts as nearer, so outlines come before details),
enters an open stroke from its nearer end (lines run left to right and top
to bottom unless that costs a long reach), starts a closed one at its top
and turns it counterclockwise as a right hand does, and leaves the dots (a
stroke smaller than a marker's width) to the end in reading order.
"""

from __future__ import annotations

import math
import os
import re
from functools import lru_cache
from pathlib import Path

from .svgpath import Drawing, Stroke, parse_svg

DOT = 1.2
"""A stroke whose box is smaller than this (in icon units, of 24) is a dot."""

SYNONYMS: dict[str, tuple[str, ...]] = {
    "money": ("banknote", "dollar-sign", "coins", "wallet"),
    "cash": ("banknote", "coins"),
    "price": ("tag", "dollar-sign"),
    "cost": ("dollar-sign", "receipt"),
    "pay": ("credit-card", "wallet"),
    "home": ("house",),
    "person": ("user", "user-round"),
    "people": ("users", "users-round"),
    "team": ("users",),
    "customer": ("user", "shopping-cart"),
    "idea": ("lightbulb",),
    "time": ("clock", "hourglass"),
    "deadline": ("alarm-clock", "calendar"),
    "alarm": ("alarm-clock",),
    "date": ("calendar",),
    "email": ("mail",),
    "letter": ("mail",),
    "message": ("message-circle", "message-square"),
    "chat": ("message-circle", "messages-square"),
    "computer": ("laptop", "monitor"),
    "growth": ("trending-up", "chart-line"),
    "grow": ("trending-up", "sprout"),
    "decline": ("trending-down",),
    "chart": ("chart-column", "chart-line", "chart-pie"),
    "graph": ("chart-line", "chart-column"),
    "world": ("globe", "earth"),
    "planet": ("earth", "globe"),
    "location": ("map-pin",),
    "place": ("map-pin",),
    "love": ("heart",),
    "warning": ("triangle-alert",),
    "danger": ("triangle-alert", "skull"),
    "done": ("circle-check", "check"),
    "yes": ("check", "thumbs-up"),
    "no": ("x", "ban"),
    "question": ("circle-question-mark",),
    "help": ("circle-question-mark", "life-buoy"),
    "settings": ("settings", "cog"),
    "gear": ("cog", "settings"),
    "tool": ("wrench", "hammer"),
    "fix": ("wrench",),
    "law": ("scale", "gavel"),
    "justice": ("scale",),
    "school": ("school", "graduation-cap"),
    "learn": ("graduation-cap", "book-open"),
    "study": ("book-open", "graduation-cap"),
    "goal": ("target", "flag"),
    "win": ("trophy",),
    "success": ("trophy", "circle-check"),
    "security": ("shield", "lock"),
    "safe": ("shield-check", "lock"),
    "password": ("key", "lock"),
    "data": ("database",),
    "storage": ("database", "hard-drive"),
    "energy": ("zap", "battery"),
    "power": ("zap", "plug"),
    "fire": ("flame",),
    "water": ("droplet", "waves"),
    "nature": ("leaf", "tree-pine"),
    "tree": ("tree-pine", "tree-deciduous"),
    "travel": ("plane", "luggage"),
    "food": ("utensils", "apple"),
    "shop": ("store", "shopping-cart"),
    "buy": ("shopping-cart", "shopping-bag"),
    "sell": ("tag", "store"),
    "deal": ("handshake",),
    "agreement": ("handshake",),
    "announce": ("megaphone",),
    "news": ("newspaper",),
    "paper": ("file-text", "newspaper"),
    "photo": ("camera", "image"),
    "picture": ("image",),
    "song": ("music",),
    "think": ("brain", "lightbulb"),
    "mind": ("brain",),
    "see": ("eye",),
    "look": ("eye", "search"),
    "find": ("search",),
    "factory": ("factory",),
    "work": ("briefcase",),
    "job": ("briefcase",),
    "office": ("building-2", "briefcase"),
    "city": ("building-2", "landmark"),
    "government": ("landmark",),
    "bank": ("landmark", "piggy-bank"),
    "save": ("piggy-bank",),
    "health": ("heart-pulse", "stethoscope"),
    "doctor": ("stethoscope",),
    "medicine": ("pill",),
    "weather": ("cloud-sun",),
    "rain": ("cloud-rain",),
    "speed": ("gauge", "zap"),
    "fast": ("zap", "rocket"),
    "launch": ("rocket",),
    "start": ("play", "flag"),
    "step": ("footprints",),
    "phone": ("smartphone", "phone"),
    "mobile": ("smartphone",),
    "internet": ("wifi", "globe"),
    "network": ("network", "share-2"),
    "connect": ("link", "plug"),
    "link": ("link",),
    "gift": ("gift",),
    "kid": ("baby",),
    "child": ("baby",),
    "pet": ("dog", "cat"),
}
"""Everyday words whose icon has another name, each with the names to try in order."""


STOPWORDS = frozenset({"a", "an", "the", "of", "and", "with", "for", "in", "on", "to"})
"""Words a query may hold that name no part of an icon."""

SURE = 700
"""The least score `resolve_icon` takes: an exact name, an everyday word's icon, or a name holding every word."""


def icon_root() -> Path:
    """The folder of icon files: `icons/icons` under `MOTIONKIT_DATA`, else under the image's motion folder."""
    base = os.environ.get("MOTIONKIT_DATA") or "/opt/cutroom/motion"
    return Path(base) / "icons" / "icons"


@lru_cache(maxsize=4)
def _names(root: str) -> tuple[str, ...]:
    """Every icon name under one folder, sorted."""
    folder = Path(root)
    if not folder.is_dir():
        return ()
    return tuple(sorted(p.stem for p in folder.glob("*.svg")))


def icon_names() -> tuple[str, ...]:
    """Every icon name in the library, sorted; empty where the library is not installed."""
    return _names(str(icon_root()))


def _singular(word: str) -> str:
    """A word without a plural ending (`houses` to `house`, `boxes` to `box`, `cities` to `city`)."""
    if len(word) > 4 and word.endswith("ies"):
        return word[:-3] + "y"
    if len(word) > 4 and word.endswith(("ches", "shes", "xes", "sses")):
        return word[:-2]
    if len(word) > 3 and word.endswith("s") and not word.endswith("ss"):
        return word[:-1]
    return word


def _words(text: str) -> list[str]:
    """The lowercase words of a query or a name."""
    return [w for w in re.split(r"[^a-z0-9]+", text.lower()) if w]


def _scores(query: str, pool: tuple[str, ...]) -> dict[str, float]:
    """Each icon name that matches a query at all, with its score: 1000 exact, 900 an everyday word's icon, 800 every word, and below `SURE` a near miss."""
    asked = _words(query)
    if not asked:
        return {}
    exact = "-".join(asked)
    content = [w for w in asked if w not in STOPWORDS] or asked
    wanted = [_singular(w) for w in content]
    known = set(pool)
    scores: dict[str, float] = {}

    def offer(name: str, score: float) -> None:
        if name in known and score > scores.get(name, -math.inf):
            scores[name] = score

    if len(content) == 1:
        for rank, name in enumerate(SYNONYMS.get(content[0]) or SYNONYMS.get(wanted[0], ())):
            offer(name, 900 - rank)
    for rank, name in enumerate(n for w in content for n in SYNONYMS.get(w, ())):
        offer(name, 600 - rank)
    for name in pool:
        parts = [_singular(p) for p in name.split("-")]
        if name == exact or parts == wanted:
            offer(name, 1000)
            continue
        hits = [w for w in wanted if w in parts]
        if len(hits) == len(wanted):
            extra = len(parts) - len(wanted)
            offer(name, 800 - 12 * extra - parts.index(wanted[0]))
        elif hits:
            offer(name, 200 + 40 * len(hits) - 8 * len(parts))
        elif exact in name:
            offer(name, 100 - len(name))
    return scores


def find_icons(query: str, limit: int = 8, names: tuple[str, ...] | None = None) -> list[str]:
    """The icon names that best match a keyword or a few words, best first, at most `limit`, near misses included.

    `names` replaces the library's list (for tests and for a caller that
    already holds it).
    """
    scores = _scores(query, icon_names() if names is None else names)
    return sorted(scores, key=lambda n: (-scores[n], len(n), n))[:limit]


def resolve_icon(query: str) -> str:
    """The icon a keyword or a few words name: the best match, where it is a sure one (`SURE`).

    Raises `KeyError` saying the library is not installed, or that no icon
    is named so or holds every word, with the near misses `find_icons`
    offers.
    """
    names = icon_names()
    if not names:
        raise KeyError(f"the icon library is not installed (looked in {icon_root()})")
    scores = _scores(query, names)
    found = sorted(scores, key=lambda n: (-scores[n], len(n), n))
    if found and scores[found[0]] >= SURE:
        return found[0]
    near = f"; near: {', '.join(found[:5])}" if found else ""
    raise KeyError(f"no icon is named {query!r} or holds all its words{near} (`cutroom motion icons WORDS` lists matches)")


@lru_cache(maxsize=256)
def icon_drawing(name: str) -> Drawing:
    """The strokes of one icon file, in document order and icon units."""
    path = icon_root() / f"{name}.svg"
    return parse_svg(path.read_text(encoding="utf-8"), step=0.2)


def _box(points: list[tuple[float, float]]) -> tuple[float, float, float, float]:
    """The bounding box of points as (left, top, right, bottom)."""
    xs = [p[0] for p in points]
    ys = [p[1] for p in points]
    return min(xs), min(ys), max(xs), max(ys)


def _size(stroke: Stroke) -> float:
    """How big a stroke reads: its box's diagonal."""
    left, top, right, bottom = _box(stroke.points)
    return math.hypot(right - left, bottom - top)


def _counterclockwise_from_top(stroke: Stroke) -> Stroke:
    """A closed stroke turned to run counterclockwise on screen and to start at its top (leaning left)."""
    ring = stroke.points[:-1] if stroke.points[0] == stroke.points[-1] else list(stroke.points)
    if len(ring) < 3:
        return stroke
    area = sum(a[0] * b[1] - b[0] * a[1] for a, b in zip(ring, ring[1:] + ring[:1]))
    if area > 0:
        ring.reverse()
    top = min(range(len(ring)), key=lambda i: ring[i][1] + 0.25 * ring[i][0])
    ring = ring[top:] + ring[:top]
    return Stroke(ring + [ring[0]], True)


def _natural(stroke: Stroke) -> bool:
    """Whether an open stroke already runs the way a hand draws it: left to right, or top to bottom when it is mostly vertical."""
    (x0, y0), (x1, y1) = stroke.points[0], stroke.points[-1]
    if abs(y1 - y0) > abs(x1 - x0):
        return y0 <= y1
    return x0 <= x1


def drawing_order(strokes: list[Stroke]) -> list[Stroke]:
    """Strokes reordered, and each re-entered, the way a person draws them (see the module docblock)."""
    if not strokes:
        return []
    dots = [s for s in strokes if _size(s) < DOT]
    lines = [s for s in strokes if _size(s) >= DOT]
    lines = [_counterclockwise_from_top(s) if s.closed else s for s in lines]
    ordered: list[Stroke] = []
    if lines:
        biggest = max(_size(s) for s in lines)
        large = [i for i, s in enumerate(lines) if _size(s) >= 0.5 * biggest]
        start = min(large, key=lambda i: (_box(lines[i].points)[1], _box(lines[i].points)[0]))
        rest = lines[:start] + lines[start + 1 :]
        first = lines[start]
        if not first.closed and not _natural(first):
            first = Stroke(first.points[::-1], False)
        ordered.append(first)
        pen = first.points[-1]
        while rest:
            best = None
            for stroke in rest:
                bonus = 0.35 * _size(stroke)
                if stroke.closed:
                    cost = math.dist(pen, stroke.points[0]) - bonus
                    entry = stroke
                else:
                    head = math.dist(pen, stroke.points[0])
                    tail = math.dist(pen, stroke.points[-1])
                    natural = _natural(stroke)
                    head += 0 if natural else 6.0
                    tail += 6.0 if natural else 0
                    if head <= tail:
                        cost, entry = head - bonus, stroke
                    else:
                        cost, entry = tail - bonus, Stroke(stroke.points[::-1], False)
                if best is None or cost < best[0]:
                    best = (cost, stroke, entry)
            _, chosen, entry = best
            rest = [s for s in rest if s is not chosen]
            ordered.append(entry)
            pen = entry.points[-1]
    dots.sort(key=lambda s: (round(_box(s.points)[1] / 3), _box(s.points)[0]))
    return ordered + dots


@lru_cache(maxsize=256)
def icon_strokes(name: str) -> tuple[tuple[Stroke, ...], tuple[float, float, float, float]]:
    """One icon's strokes in drawing order, with its view box."""
    drawing = icon_drawing(name)
    return tuple(drawing_order(drawing.strokes)), drawing.box
