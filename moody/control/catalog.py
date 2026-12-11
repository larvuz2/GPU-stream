# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The ready-made catalog: CC0 pieces a person adds to a project with a click, and the agent finds before it generates.

The catalog is two tables and a public bucket (migration
`20261220000000_catalog.sql`): packs (Kenney's and KayKit's first), each with
its source, theme, author, and license, and their pieces, each with its kind
(`model` alone for now), name, tags, the paths of its file and its picture in
the bucket `catalog`, and its bounds. It holds third-party files, served as
they are, which is why what goes into it is checked before anything is
uploaded (`problems`).

**Finding a piece** (`search`) is one call of the database's
`moody_catalog_search`, Postgres's full-text search over a piece's name, tags,
and pack name, which also takes a short or partial word as the start of one
("buildi" finds a building); it ranks what it finds and orders ties by name,
and with no words lists every piece by pack, then name. The paths it answers
are turned here into the bucket's public addresses: the files are CC0, so
their pictures need no signed link.

**Adding a piece** (`add`) is one function the route
(`POST /v1/projects/{pid}/catalog`, `Sessions.add_from_catalog`) and the
agent's `catalog_add` both call. It makes the piece an entry of the project's
library in the section `SECTION`, as a generated prop's entry looks: its model
(`model/gltf-binary`) newest, then its picture, so the game, the Unreal
import, and a download take it as any model of the library. Its files are
copied inside Storage from the catalog's bucket to the library's
(`Store.copy`), so no byte of them passes through the control plane on the
person's request; the add is a handful of requests to Supabase, a few hundred
milliseconds, whatever the model weighs. Where the piece came from is kept
with the entry, in the fields the library already has: its description says it
is a ready-made piece, its author's and pack's, under its license, and its
metadata holds the same as data (`catalog_id`, `catalog_pack`, `author`,
`license`, `source_url`, `bounds`). That `catalog_id` is also how an add finds
the entry an earlier add of the same piece made, so adding a piece twice gives
the same entry; two adds at once each make one, and the later one gives way to
the earlier and is deleted before its files are copied.

Where a `World` is given (a Three.js game project, and for the route only
when `place` asks), one thing of the piece's model goes into the game's world
through the same checks `game_world` holds every thing to (`put`). Its size
is the model's bounds in meters (`world_size`), since glTF's unit is the
meter: a model whose largest side is out of `SIDE_RANGE` is scaled evenly into
it, a hundredth first, so one modeled in centimeters arrives at its size and
neither a 40-unit model arrives 40 meters tall nor a 0.02-unit one vanishes;
the game then fits the model inside that size, as it fits every model. It
stands where the agent's things stand when given no place, ahead of the
player (`game.placed`), stepping aside from what already stands there.
Nothing about an add is charged: it costs nothing and is counted against
nothing.

**Publishing** (`publish`, the operator's `modal run
moody/control/app.py::publish_catalog`) reads a staging folder: its
`index.json` names every pack and piece, beside the files. The folder is data,
so the whole index is checked before anything is uploaded (`problems`): ids of
lowercase slugs, only the licenses `LICENSES` names, each file's path under
its pack's folder and inside the staging folder with every link followed, a
GLB that is a self-contained binary glTF 2.0 needing no decoder the game frame
lacks, a WebP picture, and each within its size. Then the files are uploaded
(replacing what is there), the rows upserted, and the pieces of a published
pack that the index no longer lists removed, so a publish run again changes
nothing.
"""

from __future__ import annotations

import json
import re
import struct
import uuid
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass
from datetime import date, datetime, timezone
from pathlib import Path
from typing import Any, Callable, Protocol

import httpx

import game
from service import GAME_EVENT, LIBRARY_BUCKET, Refused, Sessions, Store, Taken, now

# The public bucket the catalog's files are kept in, at the index's paths
BUCKET = "catalog"
# The library section a piece added from the catalog is kept in
SECTION = "Ready-made"
# How many pieces a page lists unless asked for another number, and at most
LISTED = 30
MOST = 60
# The longest words a search takes, and the longest id, pack, or kind it is narrowed by
QUERY_CHARACTERS = 200
ID_CHARACTERS = 120
# A piece's or a pack's id: lowercase slugs joined by `/`
ID = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*(?:/[a-z0-9]+(?:-[a-z0-9]+)*)+")
SLUG = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
# The kinds of piece the catalog holds now
KINDS = frozenset({"model"})
# The licenses a published pack may carry, by SPDX id, and how a library entry names each
LICENSES = {"CC0-1.0": "CC0"}
# The content types of a piece's model and of its picture, and the endings of their files
MODEL_TYPE = "model/gltf-binary"
THUMB_TYPE = "image/webp"
# The largest model and the largest picture a piece may have, which the bucket also holds them to
MODEL_BYTES = 32 * 1024 * 1024
THUMB_BYTES = 2 * 1024 * 1024
# The most pieces one index publishes, tags one piece has, and characters of a name
MOST_ASSETS = 20000
MOST_TAGS = 32
NAME_CHARACTERS = 120
# The largest side a piece's bounds may give, in its own units
MOST_BOUND = 100000.0
# The glTF extensions a model may not need: each asks for a decoder (Draco, meshopt, Basis Universal for KTX2) that
# runs as WebAssembly, which the game frame does not run
NEEDS_DECODER = frozenset({"KHR_draco_mesh_compression", "EXT_meshopt_compression", "KHR_meshopt_compression", "KHR_texture_basisu"})
# How large, in meters, the largest side of a piece placed in a game may be before it is scaled into the range
SIDE_RANGE = (0.25, 12.0)
# How many files a publish uploads at once
UPLOADS_AT_ONCE = 8
# How many of a staging folder's files a publish checks at once: a network volume is slow to answer each one
READS_AT_ONCE = 32
# How many rows one upsert of a publish writes
ROWS_AT_ONCE = 500


class Unpublishable(Exception):
    """A staging folder whose index cannot be published as it is: every problem found, one sentence each."""

    def __init__(self, problems: list[str]) -> None:
        super().__init__(f"{len(problems)} problem(s): " + "; ".join(problems[:20]))
        self.problems = problems


@dataclass
class Added:
    """What `add` did: the library entry, whether this add made it, and the thing put in the game and the game after, if any."""

    entry: dict[str, Any]
    new: bool
    asset: dict[str, Any]
    pack: dict[str, Any]
    placed: str | None = None
    thing: dict[str, Any] | None = None
    manifest: dict[str, Any] | None = None


class World(Protocol):
    """A project's Three.js game as `add` changes it: whoever asks reads it, says where the player stands, and writes it.

    The agent's turn is one (`agent.TurnWorld`): it asks the person's page
    where the player is, takes library tags in a thing's file fields, and
    writes in the turn. The route's is `LogWorld`.
    """

    def manifest(self) -> dict[str, Any] | None:
        """The game's manifest as the log keeps it, its files by their paths, or nothing before its first change."""
        ...

    def standing(self, manifest: dict[str, Any]) -> tuple[tuple[float, float, float], tuple[float, float]]:
        """Where the player's feet are, and the level way it faces as `(x, z)`."""
        ...

    def things(self, files: list[dict[str, Any]], given: dict[str, Any] | None) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        """The game's files and the thing `given` as `game_world` takes it, its file fields' library tags brought in."""
        ...

    def write(self, previous: dict[str, Any] | None, **fields: Any) -> dict[str, Any]:
        """Write the manifest after a change (`game.changed`) as a `game` event, and return it."""
        ...


class LogWorld:
    """The game as the catalog's route changes it, with no turn: read from the log and written to it, the player at its start.

    No page is asked where the player is, since a request does not wait on
    one; the piece stands ahead of where the player starts (`game.start`).
    A game event keeps the turn whose build it carries: where the project's
    running turn wrote the newest one (a model being built), the event
    written here names that turn too, so the build reads as still under way
    (`Sessions.settled_game`) and the turn writes its end over this change.
    """

    def __init__(self, sessions: Sessions, project: dict[str, Any]) -> None:
        self.sessions = sessions
        self.project = project
        self.turn_id: str | None = None

    def manifest(self) -> dict[str, Any] | None:
        newest = self.sessions.newest_game(self.project)
        if not newest:
            return None
        alive = self.sessions.turn_running(self.project) and self.project.get("turn_id") == newest[0]["turn_id"]
        self.turn_id = newest[0]["turn_id"] if alive else None
        return self.sessions.settled_game(newest[0]["data"], alive)

    def standing(self, manifest: dict[str, Any]) -> tuple[tuple[float, float, float], tuple[float, float]]:
        return game.start(manifest.get("world")), game.START_FACING

    def things(self, files: list[dict[str, Any]], given: dict[str, Any] | None) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        return files, [dict(given)] if given else []

    def write(self, previous: dict[str, Any] | None, **fields: Any) -> dict[str, Any]:
        manifest = game.changed(previous, **fields)
        self.sessions.add_event(self.project["id"], self.turn_id, GAME_EVENT, manifest)
        return manifest


# Finding pieces


def shown(store: Store, item: dict[str, Any]) -> dict[str, Any]:
    """A piece as a page lists it: the database's row with its picture and its file as the bucket's public addresses."""
    return {**item, "thumb": store.public_url(BUCKET, item["thumb"]), "file": store.public_url(BUCKET, item["file"])}


def search(store: Store, query: str, kind: str | None = None, pack: str | None = None, limit: int = LISTED, offset: int = 0) -> dict[str, Any]:
    """A page of the catalog: `{items, total, packs}`, as the module's docblock says, in one call of the database.

    An empty catalog, or words nothing matches, is a page with no items.
    """
    found = store.rpc(
        "moody_catalog_search",
        p_query=" ".join(str(query or "").split())[:QUERY_CHARACTERS],
        p_kind=kind or None,
        p_pack=pack or None,
        p_limit=max(1, min(int(limit), MOST)),
        p_offset=max(0, int(offset)),
    ) or {}
    return {
        "items": [shown(store, item) for item in found.get("items") or []],
        "total": int(found.get("total") or 0),
        "packs": list(found.get("packs") or []),
    }


# Adding a piece


def found(store: Store, asset_id: str) -> tuple[dict[str, Any], dict[str, Any]]:
    """A piece of the catalog and its pack.

    Raises:
        Refused: 404 for an id the catalog lacks, or one not shaped as an id, which is never looked up.
    """
    if not (isinstance(asset_id, str) and len(asset_id) <= ID_CHARACTERS and ID.fullmatch(asset_id)):
        raise Refused(404, "That piece is not in the catalog.")
    assets = store.rows("catalog_assets", id=f"eq.{asset_id}")
    packs = store.rows("catalog_packs", id=f"eq.{assets[0]['pack']}") if assets else []
    if not assets or not packs:
        raise Refused(404, "That piece is not in the catalog.")
    return assets[0], packs[0]


def provenance(asset: dict[str, Any], pack: dict[str, Any]) -> tuple[str, dict[str, Any]]:
    """Where a piece came from, as its library entry keeps it: a sentence for its description, and the same as metadata."""
    license_name = LICENSES.get(pack["license"], pack["license"])
    author = pack.get("author") or pack["source"]
    said = f"Ready-made model from {author}'s {pack['name']}, {license_name}."
    return said, {
        "catalog_id": asset["id"],
        "catalog_pack": pack["name"],
        "author": author,
        "license": pack["license"],
        "source_url": pack.get("source_url") or "",
        "bounds": asset.get("size"),
    }


def held(store: Store, project: dict[str, Any], asset_id: str) -> list[dict[str, Any]]:
    """The project's library entries made from a piece, oldest first."""
    return store.rows("assets", project_id=f"eq.{project['id']}", order="created_at.asc", **{"metadata->>catalog_id": f"eq.{asset_id}"})


def copied(store: Store, project: dict[str, Any], row: dict[str, Any], asset: dict[str, Any]) -> list[dict[str, Any]]:
    """Copy a piece's model and picture from the catalog's bucket into the entry's folder of the library's, and return its media.

    The model comes first, as the newest file of the entry. The picture is
    small already (the catalog's 384 pixels square), so it is its own
    picture (`thumb`), and no picture is made of it.
    """
    stem = asset["id"].rsplit("/", 1)[-1]
    folder = f"{project['user_id']}/{project['id']}/{row['id']}"
    model, picture = (f"{folder}/{uuid.uuid4().hex[:12]}-{stem}{ending}" for ending in (".glb", ".webp"))
    store.copy(BUCKET, asset["file"], LIBRARY_BUCKET, model)
    store.copy(BUCKET, asset["thumb"], LIBRARY_BUCKET, picture)
    return [
        {"kind": "file", "path": model, "name": f"{stem}.glb", "content_type": MODEL_TYPE, "size": asset["bytes"]},
        {"kind": "image", "path": picture, "name": f"{stem}.webp", "content_type": THUMB_TYPE, "thumb": picture},
    ]


def entry(sessions: Sessions, project: dict[str, Any], asset: dict[str, Any], pack: dict[str, Any]) -> tuple[dict[str, Any], bool]:
    """The project's library entry of a piece, made where it has none; returns it and whether this call made it.

    Raises:
        Refused: 409 where another entry was being made under every tag tried; 502 where Storage would not copy
            the piece's files, which leaves no entry behind.
    """
    store = sessions.store
    earlier = held(store, project, asset["id"])
    if earlier:
        return earlier[0], False
    said, metadata = provenance(asset, pack)
    try:
        row = sessions.tagged_entry(project, SECTION, asset["name"], asset["id"].rsplit("/", 1)[-1], said, metadata)
    except Taken:
        raise Refused(409, "That piece is being added already. Try again.") from None
    first = held(store, project, asset["id"])
    if first and first[0]["id"] != row["id"]:
        store.delete("assets", id=f"eq.{row['id']}", project_id=f"eq.{project['id']}")
        return first[0], False
    try:
        media = copied(store, project, row, asset)
    except httpx.HTTPStatusError:
        store.delete("assets", id=f"eq.{row['id']}", project_id=f"eq.{project['id']}")
        raise Refused(502, "That piece could not be copied into the library just now. Try again.") from None
    changed = store.update("assets", {"media": media, "updated_at": now()}, id=f"eq.{row['id']}")
    sessions.touch(project["id"])
    return changed[0], True


def world_size(bounds: Any) -> list[float] | None:
    """The size a piece stands in a game, in meters, from its bounds in its own units; nothing for bounds that are not three numbers.

    The bounds are taken as meters, glTF's unit. Where the largest side is
    outside `SIDE_RANGE`, every side is scaled by one factor: a hundredth
    where that lands it in the range (a model in centimeters), else what
    brings it to the range's nearer end. No side is below the smallest a
    thing may be, so a flat piece keeps a thickness.
    """
    if not (isinstance(bounds, list) and len(bounds) == 3 and all(game.number(side) and side >= 0 for side in bounds)):
        return None
    largest = max(bounds)
    if largest <= 0:
        return None
    low, high = SIDE_RANGE
    scale = 1.0
    if largest > high:
        scale = 0.01 if low <= largest * 0.01 <= high else high / largest
    elif largest < low:
        scale = low / largest
    smallest = float(game.world_tables()["thing"].get("size", {}).get("min", 0.01))
    return [round(max(side * scale, smallest), 3) for side in bounds]


def put(world: World, asset: dict[str, Any], row: dict[str, Any], thing: dict[str, Any] | None) -> tuple[str, dict[str, Any], dict[str, Any]]:
    """Put one thing of an entry's model in the game's world, as one `game` event; returns its id, the thing, and the manifest.

    The thing is of `prop.shape`, with the model in `prop.model_field` and
    the picture, which stands in until the model is in, in
    `prop.picture_field`. `thing` gives any field `game_world` takes, and its
    id; without one, the thing is named after the entry's tag, a fresh id
    where that one is taken. Without a size it takes `world_size`, and without
    a place it stands ahead of the player, aside from what stands there
    (`game.placed`). The change is held to the world's tables whole
    (`game.world_changed`).

    Raises:
        Refused: 400 for a `thing` that is no object or that the tables refuse; 409 for an id another thing has,
            or an entry whose model was taken out of it; 413 past the world's limit of things.
    """
    if thing is not None and not isinstance(thing, dict):
        raise Refused(400, 'thing is an object of fields: {"id": "tree-1", "at": [-4, 0, 3]}.')
    model = next((item for item in row["media"] if item.get("content_type") == MODEL_TYPE or item["name"].lower().endswith(".glb")), None)
    if model is None:
        raise Refused(409, f"{row['tag'] or row['name']} has no model any more. Delete the entry and add the piece again.")
    picture = next((item for item in row["media"] if item["kind"] == "image"), None)
    prop = game.prop()
    previous = world.manifest()
    current = {**game.EMPTY, **(previous or {})}
    files, model_name = game.file_added(list(current["files"]), model["name"], model["path"])
    asked: dict[str, Any] = {}
    if picture is not None:
        files, asked[prop["picture_field"]] = game.file_added(files, picture["name"], picture["path"])
    files, given = world.things(files, thing)
    asked.update(given[0] if given else {})
    standing = (current["world"] or game.base_world())["things"]
    taken = {one["id"] for one in standing}
    if asked.get("id") in taken:
        raise Refused(409, f"The world already has {asked['id']}: give the piece another id, or change {asked['id']} with game_world.")
    asked["id"] = asked.get("id") or game.id_from((row["tag"] or "").lstrip("@") or asset["id"].rsplit("/", 1)[-1], taken)
    asked.update({"shape": prop["shape"], prop["model_field"]: model_name})
    size = world_size(asset.get("size"))
    if size is not None and "size" not in asked:
        asked["size"] = size
    if prop["place"] not in asked:
        at, facing = world.standing(current)
        (asked,) = game.placed([asked], at, facing, standing)
    changed, _ = game.world_changed(current["world"], [file["name"] for file in files], add=[asked])
    manifest = world.write(previous, world=changed, files=game.kept_files({**current, "world": changed, "files": files}))
    return asked["id"], asked, manifest


def add(
    sessions: Sessions, project: dict[str, Any], asset_id: str, world: World | None = None, thing: dict[str, Any] | None = None
) -> Added:
    """Add a piece of the catalog to a project's library, and where `world` is given put one thing of it in the game (`put`).

    The entry is made once per piece and project (`entry`); a second add
    gives the first's entry and, with a world, puts one more thing of it.

    Raises:
        Refused: as `found`, `entry`, and `put` do. A refusal of `put` leaves the entry in the library.
    """
    asset, pack = found(sessions.store, asset_id)
    row, new = entry(sessions, project, asset, pack)
    added = Added(entry=row, new=new, asset=asset, pack=pack)
    if world is not None:
        added.placed, added.thing, added.manifest = put(world, asset, row, thing)
    return added


# Publishing


def glb_problem(data: bytes) -> str | None:
    """What keeps a file from being a model the game frame plays, or nothing: a self-contained binary glTF 2.0 needing no decoder."""
    if len(data) < 20 or data[:4] != b"glTF":
        return "is not a binary glTF"
    version, length = struct.unpack_from("<II", data, 4)
    if version != 2 or length != len(data):
        return "is not a whole glTF 2.0 file"
    chunk_length, chunk_type = struct.unpack_from("<II", data, 12)
    if chunk_type != 0x4E4F534A or 20 + chunk_length > len(data):
        return "has no glTF JSON chunk first"
    try:
        document = json.loads(data[20 : 20 + chunk_length])
    except (UnicodeDecodeError, ValueError):
        return "has a glTF JSON chunk that does not read"
    if not isinstance(document, dict):
        return "has a glTF JSON chunk that is no object"
    extensions = {str(name) for key in ("extensionsRequired", "extensionsUsed") for name in document.get(key) or []}
    if extensions & NEEDS_DECODER:
        return f"needs a decoder the game does not run ({', '.join(sorted(extensions & NEEDS_DECODER))})"
    for key in ("buffers", "images"):
        for part in document.get(key) or []:
            uri = part.get("uri") if isinstance(part, dict) else None
            if isinstance(uri, str) and not uri.startswith("data:"):
                return f"names a file outside itself ({key})"
    return None


def webp_problem(data: bytes) -> str | None:
    """What keeps a file from being a WebP picture, or nothing."""
    return None if len(data) >= 12 and data[:4] == b"RIFF" and data[8:12] == b"WEBP" else "is not a WebP picture"


def inside(folder: Path, path: Any) -> Path | None:
    """The file a path of the index names, where it lies inside the staging folder with every link followed; nothing otherwise."""
    if not isinstance(path, str) or not path or path.startswith("/") or "\\" in path:
        return None
    root = folder.resolve()
    target = (root / path).resolve()
    return target if target.is_relative_to(root) and target.is_file() else None


def file_problem(folder: Path, asset: dict[str, Any], field: str, ending: str, most: int, check: Callable[[bytes], str | None]) -> str | None:
    """What is wrong with one file a piece names, or nothing: its path's shape, its place, its size, and what it is."""
    path = asset.get(field)
    pack = str(asset.get("pack"))
    if not (isinstance(path, str) and path.endswith(ending) and path.startswith(f"{pack}/") and ID.fullmatch(path[: -len(ending)])):
        return f"{field} is not a path of slugs under its pack's folder ending in {ending}"
    target = inside(folder, path)
    if target is None:
        return f"{field} {path} is no file inside the staging folder"
    size = target.stat().st_size
    if not 0 < size <= most:
        return f"{field} {path} is {size} bytes, not between 1 and {most}"
    if field == "file" and size != asset.get("bytes"):
        return f"{field} {path} is {size} bytes, not the {asset.get('bytes')} the index says"
    wrong = check(target.read_bytes())
    return f"{field} {path} {wrong}" if wrong else None


def pack_problems(pack: Any) -> list[str]:
    """What is wrong with one pack of an index, a sentence each."""
    if not isinstance(pack, dict):
        return ["a pack is not an object"]
    named = pack.get("id")
    problems = []
    if not (isinstance(named, str) and len(named) <= ID_CHARACTERS and ID.fullmatch(named)):
        return [f"pack {named!r} has no id of lowercase slugs joined by /"]
    if not (isinstance(pack.get("source"), str) and SLUG.fullmatch(pack["source"]) and named.startswith(f"{pack['source']}/")):
        problems.append(f"pack {named} has no source its id starts with")
    if not (isinstance(pack.get("name"), str) and 0 < len(pack["name"].strip()) <= NAME_CHARACTERS):
        problems.append(f"pack {named} has no name of 1 to {NAME_CHARACTERS} characters")
    if pack.get("license") not in LICENSES:
        problems.append(f"pack {named} has license {pack.get('license')!r}, not one of {', '.join(LICENSES)}")
    if not (isinstance(pack.get("author"), str) and 0 < len(pack["author"].strip()) <= 80):
        problems.append(f"pack {named} has no author")
    if not (isinstance(pack.get("source_url"), str) and pack["source_url"].startswith("https://")):
        problems.append(f"pack {named} has no https source_url")
    if not isinstance(pack.get("theme", ""), str) or len(pack.get("theme", "")) > 40:
        problems.append(f"pack {named} has a theme that is no short word")
    try:
        date.fromisoformat(str(pack.get("fetched")))
    except ValueError:
        problems.append(f"pack {named} has no fetched date")
    return problems


def asset_problems(folder: Path, asset: Any, packs: set[str]) -> list[str]:
    """What is wrong with one piece of an index and its files, a sentence each."""
    if not isinstance(asset, dict):
        return ["a piece is not an object"]
    named = asset.get("id")
    if not (isinstance(named, str) and len(named) <= ID_CHARACTERS and ID.fullmatch(named)):
        return [f"piece {named!r} has no id of lowercase slugs joined by /"]
    if asset.get("pack") not in packs or not named.startswith(f"{asset.get('pack')}/"):
        return [f"piece {named} is not of a pack the index lists, by its id"]
    problems = []
    if asset.get("kind") not in KINDS:
        problems.append(f"piece {named} is of kind {asset.get('kind')!r}, not one of {', '.join(sorted(KINDS))}")
    if not (isinstance(asset.get("name"), str) and 0 < len(asset["name"].strip()) <= NAME_CHARACTERS and asset["name"].isprintable()):
        problems.append(f"piece {named} has no name of 1 to {NAME_CHARACTERS} printable characters")
    tags = asset.get("tags")
    if not (isinstance(tags, list) and len(tags) <= MOST_TAGS and all(isinstance(tag, str) and SLUG.fullmatch(tag) for tag in tags)):
        problems.append(f"piece {named} has tags that are not up to {MOST_TAGS} lowercase words")
    if not (isinstance(asset.get("bytes"), int) and not isinstance(asset["bytes"], bool) and 0 < asset["bytes"] <= MODEL_BYTES):
        problems.append(f"piece {named} has no size in bytes from 1 to {MODEL_BYTES}")
    triangles = asset.get("triangles")
    if triangles is not None and not (isinstance(triangles, int) and not isinstance(triangles, bool) and triangles >= 0):
        problems.append(f"piece {named} has triangles that are no count")
    size = asset.get("size")
    if size is not None and (world_size(size) is None or max(size) > MOST_BOUND):
        problems.append(f"piece {named} has bounds that are not three sizes up to {MOST_BOUND:g}, one above 0")
    for field, ending, most, check in (("file", ".glb", MODEL_BYTES, glb_problem), ("thumb", ".webp", THUMB_BYTES, webp_problem)):
        wrong = file_problem(folder, asset, field, ending, most, check)
        if wrong:
            problems.append(f"piece {named}: {wrong}")
    return problems


def problems(index: Any, folder: Path) -> list[str]:
    """Everything that keeps an index from being published from its staging folder, a sentence each; none for one that may be."""
    if not isinstance(index, dict) or not isinstance(index.get("packs"), list) or not isinstance(index.get("assets"), list):
        return ["the index is not an object with packs and assets lists"]
    found_problems: list[str] = []
    packs: set[str] = set()
    for pack in index["packs"]:
        wrong = pack_problems(pack)
        found_problems += wrong
        if not wrong:
            if pack["id"] in packs:
                found_problems.append(f"pack {pack['id']} is listed twice")
            packs.add(pack["id"])
    if len(index["assets"]) > MOST_ASSETS:
        return [*found_problems, f"the index lists {len(index['assets'])} pieces, more than {MOST_ASSETS}"]
    seen: set[str] = set()
    with ThreadPoolExecutor(READS_AT_ONCE) as pool:
        checked = list(pool.map(lambda asset: asset_problems(folder, asset, packs), index["assets"]))
    for asset, wrong in zip(index["assets"], checked, strict=True):
        found_problems += wrong
        named = asset.get("id") if isinstance(asset, dict) else None
        if isinstance(named, str):
            if named in seen:
                found_problems.append(f"piece {named} is listed twice")
            seen.add(named)
    return found_problems


def read_index(folder: Path) -> dict[str, Any]:
    """The staging folder's `index.json`, checked whole (`problems`).

    Raises:
        Unpublishable: The folder has no index that reads, or the index has problems; every one is named.
    """
    try:
        index = json.loads((folder / "index.json").read_text())
    except (OSError, UnicodeDecodeError, ValueError) as error:
        raise Unpublishable([f"the index does not read: {error}"]) from None
    wrong = problems(index, folder)
    if wrong:
        raise Unpublishable(wrong)
    return index


def publish(store: Store, folder: Path, say: Callable[[str], None] = print) -> dict[str, int]:
    """Publish a staging folder: check its index, upload its files, upsert its rows, and remove what its packs no longer list.

    Nothing is uploaded or written unless the whole index passes
    (`read_index`). Files go first, so a row never names a file the bucket
    lacks; then the packs and the pieces, each stamped with this publish's
    start (`published_at`); then each published pack's pieces stamped before
    it, which this index no longer lists, are deleted. Their files stay in
    the bucket, as an entry copied from one before keeps its own copy.

    Raises:
        Unpublishable: as `read_index` does.
    """
    index = read_index(folder)
    started = datetime.now(timezone.utc).isoformat()
    uploads = [
        (asset[field], content_type)
        for asset in index["assets"]
        for field, content_type in (("file", MODEL_TYPE), ("thumb", THUMB_TYPE))
    ]
    say(f"publish_catalog: {len(index['packs'])} packs, {len(index['assets'])} pieces, {len(uploads)} files to upload")

    def upload(item: tuple[str, str]) -> None:
        path, content_type = item
        store.upload(BUCKET, path, (folder / path).read_bytes(), content_type)

    with ThreadPoolExecutor(UPLOADS_AT_ONCE) as pool:
        list(pool.map(upload, uploads))
    names = {pack["id"]: pack["name"] for pack in index["packs"]}
    pack_rows = [
        {
            "id": pack["id"], "source": pack["source"], "name": pack["name"], "theme": pack.get("theme", ""),
            "license": pack["license"], "source_url": pack["source_url"], "author": pack["author"],
            "fetched": str(pack["fetched"]), "published_at": started,
        }
        for pack in index["packs"]
    ]
    store.upsert_many("catalog_packs", pack_rows, "id")
    asset_rows = [
        {
            "id": asset["id"], "pack": asset["pack"], "pack_name": names[asset["pack"]], "kind": asset["kind"],
            "name": asset["name"].strip(), "tags": asset["tags"], "file": asset["file"], "thumb": asset["thumb"],
            "bytes": asset["bytes"], "triangles": asset.get("triangles"), "size": asset.get("size"), "published_at": started,
        }
        for asset in index["assets"]
    ]
    for start in range(0, len(asset_rows), ROWS_AT_ONCE):
        store.upsert_many("catalog_assets", asset_rows[start : start + ROWS_AT_ONCE], "id")
    removed = 0
    for pack in index["packs"]:
        stale = store.every("catalog_assets", pack=f"eq.{pack['id']}", published_at=f"lt.{started}", select="id")
        if stale:
            store.delete("catalog_assets", pack=f"eq.{pack['id']}", published_at=f"lt.{started}")
            removed += len(stale)
    said = {"packs": len(pack_rows), "pieces": len(asset_rows), "files": len(uploads), "removed": removed}
    say(f"publish_catalog: done, {said}")
    return said
