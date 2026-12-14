# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Moody's catalog of video styles: the agent's lookup, a chosen style's first turn, and the operator's publish.

The catalog is one list of every video style Moody can make, each with an
example film: the code films of cpp-3d-styles (MIT, petergpt and
contributors; ids `cf-<number>`, made by the `code-film` skill) and Moody's
own styles (`mo-*` by the `motion` skill, `mf-*` by `cinematic`, `as-*` by
`animated-short`). `styles_build.py` writes it from its sources: the page's
grid (`moody/web/src/styles/catalog.json`) and, beside this module, the
agent's copy (`video_styles.json`), which adds each code film's recipe and
the words a style is found by. Hidden styles are in neither.

**The lookup** (`lookup`, behind the agent's tool `video_styles`) reads the
bundled copy, so it answers on a deployment whose database was never
published to and costs no request: a style by its id, or `USUAL` styles (as
many as `MOST` where more are asked for, to offer on a `style_picker` card)
found by words and narrowed by filters. Words are matched as a style's name,
the words it is found by (upstream's aliases, terms, and tags), its filter
labels, its line, and its recipe's signature and mechanism, weighted in that
order and by how rare a word is across the catalog; a word of four letters or
more also matches as the start of one ("water" finds "watercolor"). A filter
names a group (`visual`, `subject`, `mood`, `color`) and one value or several,
by id or label, and keeps a style carrying any of them; `simple` keeps the
simple styles. What a code film answers carries the recipe fields the
`code-film` skill builds from (`AGENT_RECIPE`); one of Moody's own styles
names its skill and, for `motion`, the ready-made style.

**A project started from a style** (`first_turn`) carries the style's id from
the landing page's "Build with Moody"; its first turn's state names the style
and sends the agent straight to work on the answer the page already asked for.

**Publishing** (`publish`) mirrors the ready-made catalog's
(`catalog.publish`): a staging folder that `styles_build.py stage` lays out
(`index.json` of every row, the media of each shown code film, the MIT
notice) is checked whole, files in parallel, before anything is uploaded to
the public bucket `styles`; then the rows are upserted into `video_styles`
(migration `20261221000000_video_styles.sql`), stamped, and rows an earlier
publish wrote that this index no longer lists are deleted. The database is the
published copy the site and other readers search (`moody_video_styles_search`);
the agent reads the bundled one.
"""

from __future__ import annotations

import json
import math
import re
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone
from functools import lru_cache
from pathlib import Path
from typing import Any, Callable

DATA = Path(__file__).with_name("video_styles.json")
BUCKET = "styles"
TABLE = "video_styles"
GROUPS = ("visual", "subject", "mood", "color")
# The styles one lookup answers where no number is asked for, each with its recipe
USUAL = 3
# The most styles one lookup answers: what a `style_picker` card offers
MOST = 8
QUERY_CHARACTERS = 200
# The recipe fields a code film's answer carries, which the code-film skill builds from
AGENT_RECIPE = ("number", "signature", "form", "surface", "optics", "timing", "check", "entry", "source")
# How much a word counts where it is found in a style, before its rarity
WEIGHTS = {"name": 6.0, "words": 3.0, "labels": 3.0, "line": 2.0, "recipe": 1.2}
# What a prefix match counts against a whole word's
PREFIX = 0.6
SHORTEST_PREFIX = 4
# Words a query says nothing with
IGNORED = frozenset(
    "a an and as at by do for from i in into is it its like look looks make me my of on or our please show some "
    "something style styles that the this to video videos want with".split()
)
ID = re.compile(r"(?:cf-[0-9]{1,4}|(?:mo|mf|as)-[a-z0-9]+(?:-[a-z0-9]+)*)")
WEBP_TYPE, MP4_TYPE = "image/webp", "video/mp4"
POSTER_BYTES, CLIP_BYTES = 1024 * 1024, 8 * 1024 * 1024
UPLOADS_AT_ONCE = 8
READS_AT_ONCE = 32
ROWS_AT_ONCE = 200


class Unpublishable(Exception):
    """A staging folder that cannot be published, with every reason, a sentence each."""

    def __init__(self, problems: list[str]) -> None:
        super().__init__("; ".join(problems))
        self.problems = problems


def words(text: str) -> list[str]:
    """A text's words, lowercase, each a run of letters and digits, a plural's `s` taken off, said-nothing words left out."""
    found = []
    for word in re.findall(r"[a-z0-9]+", str(text).lower()):
        if word in IGNORED:
            continue
        found.append(word[:-1] if len(word) > 3 and word.endswith("s") and not word.endswith("ss") else word)
    return found


@lru_cache(maxsize=1)
def styles() -> tuple[dict[str, Any], ...]:
    """The bundled catalog's styles, in its order (Moody's own first, then code films by number)."""
    return tuple(json.loads(DATA.read_text())["styles"])


@lru_cache(maxsize=1)
def index() -> tuple[dict[str, dict[str, float]], dict[str, float]]:
    """Each style's words with the weight of where they are found, and each word's rarity across the catalog."""
    found: dict[str, dict[str, float]] = {}
    seen: dict[str, int] = {}
    for style in styles():
        recipe = style.get("recipe") or {}
        labels = [label for values in (style.get("labels") or {}).values() for label in values]
        labels += [value.replace("-", " ") for group in GROUPS for value in style[group]]
        places = {
            "name": style["name"],
            "words": " ".join(style.get("words") or []),
            "labels": " ".join([*labels, style["made_with"], style["skill"].replace("-", " ")]),
            "line": style["line"],
            "recipe": " ".join(str(recipe.get(field, "")) for field in ("signature", "mechanism", "action")),
        }
        weights: dict[str, float] = {}
        for place, text in places.items():
            for word in words(text):
                weights[word] = max(weights.get(word, 0.0), WEIGHTS[place])
        found[style["id"]] = weights
        for word in weights:
            seen[word] = seen.get(word, 0) + 1
    total = len(found)
    return found, {word: 1.0 + math.log((total + 1) / (count + 1)) for word, count in seen.items()}


def by_id(style_id: str) -> dict[str, Any] | None:
    """The bundled style with this id, or nothing."""
    wanted = str(style_id or "").strip().lower()
    return next((style for style in styles() if style["id"] == wanted), None)


def narrowed(filters: dict[str, Any] | None) -> tuple[dict[str, set[str]], bool]:
    """A lookup's filters as each group's wanted value ids, and whether only simple styles are wanted.

    Raises:
        ValueError: A filter names a group the catalog has not, or a value no style of its group carries.
    """
    wanted: dict[str, set[str]] = {}
    simple = False
    for group, given in (filters or {}).items():
        if group == "simple":
            simple = bool(given)
            continue
        if group not in GROUPS:
            raise ValueError(f"No filter {group!r}: filter by {', '.join(GROUPS)}, or simple.")
        values = given if isinstance(given, list) else [given]
        known = {value for style in styles() for value in style[group]}
        ids = {"-".join(re.findall(r"[a-z0-9]+", str(value).lower())) for value in values if str(value).strip()}
        unknown = sorted(ids - known)
        if unknown:
            raise ValueError(f"No {group} {', '.join(unknown)}: it is one of {', '.join(sorted(known))}.")
        if ids:
            wanted[group] = ids
    return wanted, simple


def kept(style: dict[str, Any], wanted: dict[str, set[str]], simple: bool) -> bool:
    """Whether a style passes the filters: a value of each named group, and simple where asked."""
    return (style["simple"] or not simple) and all(set(style[group]) & ids for group, ids in wanted.items())


def score(style_id: str, terms: list[str]) -> float:
    """How well a style matches a query's words: each word's best weight in the style times its rarity, summed."""
    weights, rarity = index()
    mine = weights[style_id]
    total = 0.0
    for term in terms:
        best = mine.get(term, 0.0) * rarity.get(term, 1.0)
        if len(term) >= SHORTEST_PREFIX:
            for word, weight in mine.items():
                if word != term and word.startswith(term):
                    best = max(best, weight * PREFIX * rarity.get(word, 1.0))
        total += best
    return total


def search(query: str = "", filters: dict[str, Any] | None = None, limit: int = USUAL) -> list[dict[str, Any]]:
    """The bundled styles that best match words and filters, best first, at most `limit` (up to `MOST`).

    With no words, the filtered styles in the catalog's order. A style whose
    name is the query outright comes first.

    Raises:
        ValueError: as `narrowed` does.
    """
    wanted, simple = narrowed(filters)
    limit = max(1, min(int(limit), MOST))
    asked = " ".join(str(query or "").split())[:QUERY_CHARACTERS]
    terms = list(dict.fromkeys(words(asked)))
    candidates = [style for style in styles() if kept(style, wanted, simple)]
    if not terms:
        return candidates[:limit]
    ranked = []
    for place, style in enumerate(candidates):
        points = score(style["id"], terms)
        if style["name"].lower() == asked.lower():
            points += 1000.0
        if points > 0:
            ranked.append((-points, place, style))
    ranked.sort(key=lambda item: (item[0], item[1]))
    return [style for _, _, style in ranked[:limit]]


def answer(style: dict[str, Any], recipe: bool = True) -> dict[str, Any]:
    """A style as the agent is told of it: what it is, the skill that makes it, and, for a code film, its recipe's fields.

    `recipe` false leaves the recipe out, for the longer list a card is
    filled from: the agent reads the chosen style by its id afterwards.
    """
    told: dict[str, Any] = {
        "id": style["id"],
        "name": style["name"],
        "line": style["line"],
        "skill": style["skill"],
        "made_with": style["made_with"],
        "filters": {group: style[group] for group in GROUPS},
        "simple": style["simple"],
    }
    if style.get("style"):
        told["ready_made_style"] = style["style"]
    fields = style.get("recipe") if recipe else None
    if fields:
        told["recipe"] = {field: fields.get(field) for field in AGENT_RECIPE}
    return told


def lookup(
    query: str | None = None, filters: dict[str, Any] | None = None, id: str | None = None, limit: int = USUAL
) -> dict[str, Any]:
    """What the agent's `video_styles` answers: one style by its id, or up to `limit` found by words and filters.

    The answer is `{said, styles}`: `said` is a sentence for the agent, and
    `styles` the matches (`answer`). An unknown id, or nothing found, is an
    answer with no styles that says so. More than `USUAL` matches come
    without their recipes, which would crowd out the list itself: such a
    list is for a `style_picker` card, and the style the person picks is
    read by its id.

    Raises:
        ValueError: as `narrowed` does, for a filter that names nothing.
    """
    if id:
        style = by_id(id)
        if style is None:
            return {"said": f"No video style has the id {id!r}; look it up by words instead.", "styles": []}
        return {"said": f"{style['name']} ({style['id']}), made with the {style['skill']} skill.", "styles": [answer(style)]}
    found = search(query or "", filters, limit)
    asked = f" for {query!r}" if query and query.strip() else ""
    if not found:
        return {"said": f"No video style matches{asked}; try other words or fewer filters.", "styles": []}
    full = len(found) <= USUAL
    read = "" if full else " Read the one that is chosen by its id for its recipe."
    return {
        "said": f"{len(found)} video style{'s' if len(found) > 1 else ''}{asked}, best first. Make one with the skill each names.{read}",
        "styles": [answer(style, recipe=full) for style in found],
    }


def first_turn(style_id: str | None) -> tuple[dict[str, Any], str] | None:
    """A project's chosen style and the sentence its first turn's state carries, or nothing for no style or an unknown id.

    The sentence names the style and its skill. The page asks what the video
    is about before anything is sent (`StyleQuestion.tsx`), so the person's
    first message is normally the answer: the sentence sends the agent
    straight to work, and has it ask only where the message names no subject.
    """
    style = by_id(style_id) if style_id else None
    if style is None:
        return None
    ready = f", its ready-made style `{style['style']}`" if style.get("style") else ""
    sentence = (
        f"Video style: the person chose \"{style['name']}\" ({style['id']}) on the landing page: {style['line']} "
        f"It is made with the `{style['skill']}` skill{ready}; video_styles with id {style['id']} gives its details. "
        "The page already asked them what the video is about, so their message is the answer: go straight to work in this "
        "style. Ask, in one line, only if the message names no subject."
    )
    return answer(style), sentence


def published(store: Any, query: str = "", filters: dict[str, Any] | None = None, limit: int = MOST) -> list[dict[str, Any]]:
    """The published copy searched in the database (`moody_video_styles_search`), as its rows, best first."""
    wanted, simple = narrowed(filters)
    found = store.rpc(
        "moody_video_styles_search",
        p_query=" ".join(str(query or "").split())[:QUERY_CHARACTERS],
        p_visual=sorted(wanted.get("visual", [])) or None,
        p_subject=sorted(wanted.get("subject", [])) or None,
        p_mood=sorted(wanted.get("mood", [])) or None,
        p_color=sorted(wanted.get("color", [])) or None,
        p_simple=True if simple else None,
        p_limit=max(1, min(int(limit), 60)),
        p_offset=0,
    ) or {}
    return list(found.get("items") or [])


# Publishing


def inside(folder: Path, path: Any) -> Path | None:
    """The file a row names, where it lies inside the staging folder with every link followed; nothing otherwise."""
    if not isinstance(path, str) or not path or path.startswith("/") or "\\" in path:
        return None
    root = folder.resolve()
    target = (root / path).resolve()
    return target if target.is_relative_to(root) and target.is_file() else None


def file_problem(folder: Path, style_id: str, field: str, path: Any) -> str | None:
    """What is wrong with one file a shown code film names, or nothing: its path, its place, its size, and what it is."""
    folder_name, ending, most = ("posters", ".webp", POSTER_BYTES) if field == "poster" else ("clips", ".mp4", CLIP_BYTES)
    if path != f"{folder_name}/{style_id}{ending}":
        return f"{style_id} {field} is {path!r}, not {folder_name}/{style_id}{ending}"
    target = inside(folder, path)
    if target is None:
        return f"{style_id} {field} {path} is no file inside the staging folder"
    size = target.stat().st_size
    if not 0 < size <= most:
        return f"{style_id} {field} {path} is {size} bytes, not between 1 and {most}"
    with target.open("rb") as file:
        head = file.read(12)
    if field == "poster" and not (head[:4] == b"RIFF" and head[8:12] == b"WEBP"):
        return f"{style_id} poster {path} is not a WebP picture"
    if field == "clip" and head[4:8] != b"ftyp":
        return f"{style_id} clip {path} is not an MP4 file"
    return None


def row_problems(folder: Path, row: Any) -> list[str]:
    """What is wrong with one row of an index and its files, a sentence each."""
    if not isinstance(row, dict) or not isinstance(row.get("id"), str) or not ID.fullmatch(row["id"]):
        return [f"a row has no style id: {row.get('id') if isinstance(row, dict) else row!r}"]
    named = row["id"]
    problems = []
    for field in ("name", "line", "skill", "made_with"):
        if not (isinstance(row.get(field), str) and 0 < len(row[field].strip()) <= 300):
            problems.append(f"{named} has no {field}")
    for group in GROUPS:
        if not (isinstance(row.get(group), list) and all(isinstance(value, str) and re.fullmatch(r"[a-z0-9]+(?:-[a-z0-9]+)*", value) for value in row[group])):
            problems.append(f"{named} has a {group} that is not a list of slugs")
    if not isinstance(row.get("simple"), bool) or not isinstance(row.get("hidden"), bool):
        problems.append(f"{named} has no simple and hidden flags")
    if named.startswith("cf-") and not isinstance(row.get("recipe"), dict):
        problems.append(f"{named} is a code film with no recipe")
    if named.startswith("cf-") and not row.get("hidden"):
        problems += [wrong for field in ("poster", "clip") if (wrong := file_problem(folder, named, field, row.get(field)))]
    elif not named.startswith("cf-") and not str(row.get("poster", "")).startswith("/media/"):
        problems.append(f"{named} is Moody's own and names no film under /media/")
    return problems


def read_index(folder: Path) -> list[dict[str, Any]]:
    """The staging folder's rows, checked whole, files in parallel.

    Raises:
        Unpublishable: The folder has no index that reads, it has no notice, or a row has problems; every one is named.
    """
    try:
        index_data = json.loads((folder / "index.json").read_text())
    except (OSError, UnicodeDecodeError, ValueError) as error:
        raise Unpublishable([f"the index does not read: {error}"]) from None
    rows = index_data.get("styles") if isinstance(index_data, dict) else None
    if not isinstance(rows, list) or not rows:
        raise Unpublishable(["the index has no styles list"])
    found: list[str] = [] if (folder / "LICENSE").is_file() else ["the staging folder has no LICENSE beside the media"]
    with ThreadPoolExecutor(READS_AT_ONCE) as pool:
        for wrong in pool.map(lambda row: row_problems(folder, row), rows):
            found += wrong
    seen: set[str] = set()
    for row in rows:
        named = row.get("id") if isinstance(row, dict) else None
        if isinstance(named, str):
            if named in seen:
                found.append(f"{named} is listed twice")
            seen.add(named)
    if found:
        raise Unpublishable(found)
    return rows


def publish(store: Any, folder: Path, say: Callable[[str], None] = print) -> dict[str, int]:
    """Publish a staging folder: check it, upload its files and its notice, upsert its rows, and delete rows it no longer lists.

    Nothing is uploaded or written unless the whole index passes
    (`read_index`). Files go first, so a shown row never names a file the
    bucket lacks; every row is stamped with this publish's start
    (`published_at`), and rows stamped before it are then deleted, so a
    publish run again changes nothing. Files of styles no longer listed stay
    in the bucket.

    Raises:
        Unpublishable: as `read_index` does.
    """
    rows = read_index(folder)
    started = datetime.now(timezone.utc).isoformat()
    uploads = [
        (row[field], WEBP_TYPE if field == "poster" else MP4_TYPE)
        for row in rows
        if row["id"].startswith("cf-") and not row["hidden"]
        for field in ("poster", "clip")
    ]
    uploads.append(("LICENSE", "text/plain"))
    say(f"publish_styles: {len(rows)} styles, {len(uploads)} files to upload")

    def upload(item: tuple[str, str]) -> None:
        path, content_type = item
        store.upload(BUCKET, path, (folder / path).read_bytes(), content_type)

    with ThreadPoolExecutor(UPLOADS_AT_ONCE) as pool:
        list(pool.map(upload, uploads))
    fields = ("id", "name", "line", "skill", "made_with", *GROUPS, "simple", "poster", "clip", "width", "height", "seconds",
              "words", "recipe", "style", "hidden")
    table_rows = [
        {**{field: row.get(field) for field in fields}, "words": row.get("words") or [], "place": place, "published_at": started}
        for place, row in enumerate(rows)
    ]
    for start in range(0, len(table_rows), ROWS_AT_ONCE):
        store.upsert_many(TABLE, table_rows[start : start + ROWS_AT_ONCE], "id")
    stale = store.every(TABLE, published_at=f"lt.{started}", select="id")
    if stale:
        store.delete(TABLE, published_at=f"lt.{started}")
    said = {"styles": len(table_rows), "hidden": sum(1 for row in rows if row["hidden"]), "files": len(uploads), "removed": len(stale)}
    say(f"publish_styles: done, {said}")
    return said
