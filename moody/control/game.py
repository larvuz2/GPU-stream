# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""A Three.js game as the agent changes it: what a game is made of (`moody/game.json`), and its manifest.

A project whose kind plays a game (`Catalog.game_app`) runs a prebuilt
program in the person's page (`moody/web/src/games`), which plays from the
moment the project exists. What makes one such game differ from another is
its manifest: the character it shows and the tuning knobs that differ from
their defaults. The manifest is the payload of a `game` event
(`service.GAME_EVENT`), and the project's newest is the game's state
(`Sessions.newest_game`): the page applies the highest `rev` it has seen in
the log it already polls, and reads the newest back when it opens the project
(`Sessions.game`). So a game needs no table of its own, and every change is
one event, which also tells the conversation what changed and when.

A manifest is `{rev, character, tuning}`. `rev` grows by one with every
change (`changed`). `character` is nothing until the first build, then
`{name, stage, image, model, facing, started, finished, failed}`: `stage` is
`image` while the model is built and after a build that failed, which sets
`failed` to a sentence for the person, and `model` once the model is in; the
picture stays through a failure, so a game never loses the character it
showed. `started` and `finished` are the server's epoch seconds, so the
page's counter and the time the agent reports are one measurement. Each file
is kept by its path in the bucket (`{name, path}`), which the log signs at
each reading (`Sessions.shown_events`), as it does every event's files.

`moody/game.json` is read by both sides. The program takes its knobs and
their defaults from `tuning`, and the agent's changes are held to the same
table here (`tuned`), refused in its own words. `character` names the
service a character is built with (`character`): the endpoint, the field its
picture goes in, the rest of its input, the files of its result to take as
the model, the first one present, the turn its models need to face forward,
and where its result says whether the model came rigged (`rigged`). A faster
or better service is a change to that block alone.
"""

from __future__ import annotations

import copy
import json
import math
import re
from functools import cache
from pathlib import Path
from collections.abc import Collection
from typing import Any

from service import Refused

HERE = Path(__file__).resolve().parent
# The stage of a character whose model is being built, or whose build failed, and of one whose model is in the game
IMAGE_STAGE = "image"
MODEL_STAGE = "model"
# What a manifest holds before its first change, and what a key a manifest written before it existed reads as
EMPTY: dict[str, Any] = {"rev": 0, "character": None, "tuning": {}, "world": None, "scripts": [], "files": []}
# What the agent is told of where a thing shows in the chase camera's picture, beside the fields
IN_VIEW = (
    "A thing's at is the middle of its bottom. Within about 6 m of the player the camera shows things up to about "
    "3 m high, so hang something overhead at about 2.5 to 3.5 m, or put it farther away (10 m or more) to go "
    "higher; the picture a change returns is the check."
)
# A thing's id, a script's name: a slug of lowercase letters, digits, and hyphens
SLUG = re.compile(r"[a-z0-9](?:[a-z0-9-]{0,38}[a-z0-9])?")
# A color as the tables take one
COLOR = re.compile(r"#[0-9a-fA-F]{6}")
# The longest name a file of the game's own has
FILE_NAME_CHARACTERS = 80
# The most things a turn's start lists one by one, with their fields
THINGS_LISTED = 120
# Where a thing given no place lands: this far ahead of the player, in meters, and this far from the next one beside it
PLACE_AHEAD = 4.0
PLACE_APART = 2.0
# How many spots on each side of its own a thing placed among the world's steps across to find one free (`placed`)
PLACE_TRIES = 8
# The level way the player faces where it starts (+z), as `(x, z)`, and wherever a page does not say
START_FACING: tuple[float, float] = (0.0, 1.0)
# What the person reads of a build that did not end in a model, by why; a stopped one's is `service.BUILD_STOPPED`,
# which also marks a build whose turn went away (`Sessions.settled_game`)
BUILD_FAILED = "The 3D model could not be made this time."
NO_MODEL = "The 3D model came back without a file to play."


def definition_path() -> Path:
    """Where `game.json` is: beside this module in the deployed image, `moody/game.json` in the repository."""
    for candidate in (HERE / "game.json", HERE.parent / "game.json"):
        if candidate.is_file():
            return candidate
    return HERE / "game.json"


@cache
def definition() -> dict[str, Any]:
    """What a Three.js game is made of, as `game.json` says: its tuning knobs and the service its characters are built with."""
    return json.loads(definition_path().read_text())


def character() -> dict[str, Any]:
    """The service a character is built with: `endpoint`, `image`, `input`, `model`, `facing`, and `rigged`."""
    return definition()["character"]


def clips_said() -> str:
    """The clips a character's model is asked to come with, as a sentence lists them (`idle, walk, run, and jump`)."""
    names = [str(name) for name in character()["input"].get("animations", [])]
    if len(names) < 3:
        return " and ".join(names)
    return f"{', '.join(names[:-1])}, and {names[-1]}"


def knobs() -> dict[str, dict[str, Any]]:
    """The tuning knobs by name, each with its `default`, `min`, `max`, `unit`, and `note`."""
    return definition()["tuning"]


def measured(knob: dict[str, Any], value: float) -> str:
    """A knob's value with its unit, as the agent reads one (`7 m/s`, `0.6`)."""
    return f"{value:g} {knob['unit']}".rstrip()


def knob_line(name: str) -> str:
    """One knob as the agent is told it: its name, its range and default, and what it does."""
    knob = knobs()[name]
    return f"{name}, from {knob['min']:g} to {measured(knob, knob['max'])}, {knob['default']:g} by default: {knob['note']}"


def tuned(current: dict[str, float], changes: dict[str, Any]) -> dict[str, float]:
    """The knobs that differ from their defaults once `changes` are made: each a number in its range, or `null` for its default.

    A knob set to its default is left out, as one put back with `null` is, so
    the manifest holds only what differs.

    Raises:
        Refused: 400 for a knob the table does not have, or a value that is no number in its knob's range, in the
            table's words; nothing is changed then.
    """
    table = knobs()
    unknown = [name for name in changes if name not in table]
    if unknown:
        raise Refused(
            400,
            f"The game has no knob {', '.join(unknown)}. Its knobs: {', '.join(table)}.",
        )
    result = dict(current)
    for name, value in changes.items():
        knob = table[name]
        if value is None:
            result.pop(name, None)
            continue
        number = (
            isinstance(value, (int, float))
            and not isinstance(value, bool)
            and math.isfinite(value)
        )
        if not number or not knob["min"] <= value <= knob["max"]:
            raise Refused(
                400,
                f"{name} is a number from {knob['min']:g} to {measured(knob, knob['max'])}: {knob['note']}",
            )
        if value == knob["default"]:
            result.pop(name, None)
        else:
            result[name] = value
    return result


def changed(previous: dict[str, Any] | None, **fields: Any) -> dict[str, Any]:
    """The manifest after a change: the previous one (or a new game's) with `fields` replaced and its `rev` one higher.

    A key a manifest written before worlds, scripts, and files lacks reads as
    empty (`EMPTY`), so the manifest returned carries them all.
    """
    base = {**EMPTY, **(previous or {})}
    return {**base, **fields, "rev": base["rev"] + 1}


def rigged(answer: Any) -> bool:
    """Whether a build's result says its model came with its skeleton, at the place `character.rigged` names."""
    found = answer
    for key in character()["rigged"]:
        found = found.get(key) if isinstance(found, dict) else None
    return found is True


# The world: `game.json`'s `world` tables, the values their fields take, and changes held to them


def world_tables() -> dict[str, Any]:
    """The world's tables (`world` in `game.json`): `look`, `thing`, `shapes`, `base`, and `limits`.

    Raises:
        Refused: 503 where the definition holds no world yet, so a deployment without one says so rather than
            failing on a missing key.
    """
    tables = definition().get("world")
    if not isinstance(tables, dict) or not all(key in tables for key in ("look", "thing", "shapes", "base")):
        raise Refused(503, "This deployment's game has no world tables yet, so its world cannot be changed.")
    return tables


def script_limits() -> dict[str, int]:
    """How many scripts a game runs at most (`count`) and how large each may be (`bytes`), as `game.json` says."""
    return dict(definition().get("scripts", {}).get("limits", {}))


def prop() -> dict[str, Any]:
    """The service a prop's model is made with, and the thing fields a build fills (`prop` in `game.json`).

    `place`, `picture_field`, and `model_field` name the thing's fields for
    its place, its picture, and its model; `build_fields` names, by role
    (`started`, `finished`, `failed`), the fields only a build writes.
    """
    return definition()["prop"]


def build_fields() -> dict[str, str]:
    """The thing fields a build writes, never the agent, by their role: `started`, `finished`, and `failed` (`prop.build_fields`)."""
    return dict(prop()["build_fields"])


def unfinished(thing: dict[str, Any]) -> bool:
    """Whether a thing of the world is a build that began and has not ended."""
    build = build_fields()
    return thing.get(build["started"]) is not None and thing.get(build["finished"]) is None


def lit(thing: dict[str, Any]) -> bool:
    """Whether a thing gives off light, which is what counts toward the world's `lights` limit: a `light` above 0."""
    value = thing.get("light")
    return number(value) and value > 0


def spanned(field: dict[str, Any]) -> str:
    """The range a number of a field may take, as a phrase that follows it (` from 0 to 10 m`), or nothing."""
    unit = f" {field['unit']}" if field.get("unit") else ""
    low, high = field.get("min"), field.get("max")
    if low is not None and high is not None:
        return f" from {low:g} to {high:g}{unit}"
    if low is not None:
        return f" of at least {low:g}{unit}"
    if high is not None:
        return f" of at most {high:g}{unit}"
    return f" in {field['unit']}" if field.get("unit") else ""


def kind_said(field: dict[str, Any]) -> str:
    """What a value of a field is, in the words the agent is told and refused in: `a number from 0 to 10 m`."""
    kind = field.get("type")
    if kind == "number":
        return f"a number{spanned(field)}"
    if kind == "vector":
        each = spanned(field)
        return f"a list of {field['size']} numbers" + (f", each{each}" if each else "")
    if kind == "color":
        return 'a color as "#rrggbb"'
    if kind == "choice":
        return f"one of {', '.join(str(choice) for choice in field['choices'])}"
    if kind == "flag":
        return "true or false"
    if kind == "text":
        return f"text of up to {field.get('max', FILE_NAME_CHARACTERS)} characters"
    if kind == "file":
        kinds = ", ".join(f".{ending}" for ending in field.get("kinds", []))
        return "the name of one of the game's files" + (f" ({kinds})" if kinds else "") + ", or a library tag like @poster"
    return f"a value of the type {kind}"


def field_line(name: str, field: dict[str, Any]) -> str:
    """One field of a table as the agent is told it: its name, what it takes, its default, and its note."""
    default = field.get("default")
    shown = "" if default is None else f", {json.dumps(default)} by default"
    only = f" ({', '.join(field['shapes'])} only)" if field.get("shapes") else ""
    return f"{name}{only}: {kind_said(field)}{shown}. {field.get('note', '')}".rstrip()


def number(value: Any) -> bool:
    """Whether a value is a finite number that is not a flag."""
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def within(field: dict[str, Any], value: float) -> bool:
    """Whether a number is in the range a field allows."""
    return (field.get("min") is None or value >= field["min"]) and (field.get("max") is None or value <= field["max"])


def held(name: str, field: dict[str, Any], value: Any, files: Collection[str]) -> Any:
    """A value as a field of the tables takes it, by its `type` alone: the whole vocabulary is here, and no field's name.

    A color is kept in lowercase, so one written either way compares equal.
    A file is a name of the manifest's `files`, with one of the field's
    `kinds` as its ending where it lists them.

    Raises:
        Refused: 400 for a value the field does not take, in the table's words (`kind_said` and its `note`).
    """
    kind = field.get("type")
    taken: Any = value
    if kind == "number":
        good = number(value) and within(field, value)
    elif kind == "vector":
        good = isinstance(value, list) and len(value) == field.get("size") and all(number(one) and within(field, one) for one in value)
    elif kind == "color":
        good = isinstance(value, str) and COLOR.fullmatch(value) is not None
        taken = value.lower() if good else value
    elif kind == "choice":
        good = any(value == choice and type(value) is type(choice) for choice in field.get("choices", []))
    elif kind == "flag":
        good = isinstance(value, bool)
    elif kind == "text":
        good = isinstance(value, str) and len(value) <= field.get("max", FILE_NAME_CHARACTERS)
    elif kind == "file":
        endings = tuple(f".{ending.lower()}" for ending in field.get("kinds", []))
        good = isinstance(value, str) and value in files and (not endings or value.lower().endswith(endings))
        if isinstance(value, str) and value not in files:
            known = ", ".join(sorted(files)) or "none yet"
            raise Refused(400, f"{name} is {kind_said(field)}; the game has no file {value} (its files: {known}).")
    else:
        raise Refused(500, f"{name} has the type {kind} in game.json, which the control plane does not know.")
    if not good:
        raise Refused(400, f"{name} is {kind_said(field)}: {field.get('note', '')}".rstrip())
    return taken


def looked(current: dict[str, Any], changes: dict[str, Any]) -> dict[str, Any]:
    """The look settings that differ from their defaults once `changes` are made: each a value its setting takes, or `null` for its default.

    Raises:
        Refused: 400 for a setting the table does not have, or a value it does not take, in its words.
    """
    table = world_tables()["look"]
    unknown = [name for name in changes if name not in table]
    if unknown:
        raise Refused(400, f"The world's look has no setting {', '.join(unknown)}. Its settings: {', '.join(table)}.")
    result = dict(current)
    for name, value in changes.items():
        if value is None:
            result.pop(name, None)
            continue
        value = held(name, table[name], value, ())
        default = table[name].get("default")
        if value == (default.lower() if isinstance(default, str) and table[name].get("type") == "color" else default):
            result.pop(name, None)
        else:
            result[name] = value
    return result


def thing_held(thing: dict[str, Any], files: Collection[str]) -> dict[str, Any]:
    """A thing as the world keeps it, every field held to the `thing` table: its `id`, its `shape`, and the fields it sets.

    A field left out, or `null`, takes its default, so it is not kept. A field
    a table gives `shapes` is for those shapes only. The fields a build
    writes (`build_fields`) are kept as they are: the agent's input never
    carries them (`world_changed` refuses them there).

    Raises:
        Refused: 400 for an id that is no slug, a shape the table does not have, a field it does not have or
            does not give this shape, or a value its field does not take.
    """
    tables = world_tables()
    fields, shapes = tables["thing"], tables["shapes"]
    named = thing.get("id")
    if not isinstance(named, str) or not SLUG.fullmatch(named):
        raise Refused(400, f"A thing's id is a slug of lowercase letters, digits, and hyphens, up to 40, like disco-ball (not {json.dumps(named)}).")
    shape = thing.get("shape")
    if shape not in shapes:
        raise Refused(400, f"{named}: shape is one of {', '.join(shapes)}.")
    kept: dict[str, Any] = {"id": named, "shape": shape}
    for name, value in thing.items():
        if name in ("id", "shape") or value is None:
            continue
        if name in build_fields().values():
            kept[name] = value
            continue
        field = fields.get(name)
        if field is None:
            raise Refused(400, f"{named}: a thing has no field {name}. Its fields: {', '.join(field_names())}.")
        if field.get("shapes") and shape not in field["shapes"]:
            raise Refused(400, f"{named}: {name} is for {', '.join(field['shapes'])} only, and {named} is a {shape}.")
        kept[name] = held(f"{named}'s {name}", field, value, files)
    return kept


def field_names() -> list[str]:
    """The fields a thing may set, beside its id and shape."""
    return [name for name in world_tables()["thing"] if name not in ("id", "shape")]


def file_fields() -> list[str]:
    """The fields of a thing that name a file of the game (`type` `file`)."""
    return [name for name, field in world_tables()["thing"].items() if field.get("type") == "file"]


def base_world() -> dict[str, Any]:
    """The world a game plays before its first change of world: the base things, the default look."""
    return {"look": {}, "things": copy.deepcopy(world_tables()["base"])}


def targets(world: dict[str, Any], given: Any) -> list[dict[str, Any]]:
    """The things a change names: one id, a list of them, or `all`.

    Raises:
        Refused: 400 for none named, 404 for an id the world does not have.
    """
    things = world["things"]
    if given == "all":
        return list(things)
    ids = [given] if isinstance(given, str) else given if isinstance(given, list) else None
    if not ids or not all(isinstance(one, str) for one in ids):
        raise Refused(400, 'A change names its things by id: "id": "crate-1", a list of ids, or "all".')
    by_id = {thing["id"]: thing for thing in things}
    missing = [one for one in ids if one not in by_id]
    if missing:
        raise Refused(404, f"The world has no thing {', '.join(missing)}. Its things: {', '.join(by_id) or 'none'}.")
    return [by_id[one] for one in dict.fromkeys(ids)]


def slugged(text: str, most: int) -> str:
    """Text as the start of an id: lowercase letters, digits, and single hyphens, at most `most` characters, never ending in a hyphen."""
    return re.sub(r"-+", "-", re.sub(r"[^a-z0-9-]+", "-", text.lower())).strip("-")[:most].strip("-")


def fresh_id(taken: Collection[str], stem: str) -> str:
    """An id no thing has yet, after a stem such as the thing's shape: `sphere-1`, then `sphere-2`."""
    start = slugged(stem, 30) or "thing"
    count = 1
    while f"{start}-{count}" in taken:
        count += 1
    return f"{start}-{count}"


def id_from(text: str, taken: Collection[str]) -> str:
    """The id a thing named after `text` (a library tag) takes: the text as a slug where it is free, else a fresh one after it."""
    wanted = slugged(text, 40)
    return wanted if wanted and SLUG.fullmatch(wanted) and wanted not in taken else fresh_id(taken, wanted or "prop")


def start(world: dict[str, Any] | None) -> tuple[float, float, float]:
    """Where the player starts in a world: on the floor at the look's `spawn`, its table's default where the look sets none."""
    spawn = ((world or {}).get("look") or {}).get("spawn")
    if not (isinstance(spawn, list) and len(spawn) == 2 and all(number(part) for part in spawn)):
        spawn = world_tables()["look"].get("spawn", {}).get("default") or [0, 0]
    return float(spawn[0]), 0.0, float(spawn[1])


def footprint(thing: dict[str, Any]) -> float:
    """How wide a thing stands on the floor, in meters: the larger of its width and depth, its size's default where it sets none."""
    size = thing.get("size")
    if not (isinstance(size, list) and len(size) == 3 and all(number(side) for side in size)):
        size = world_tables()["thing"].get("size", {}).get("default") or [1, 1, 1]
    return float(max(size[0], size[2]))


def placed(
    things: list[dict[str, Any]],
    at: tuple[float, float, float],
    facing: tuple[float, float],
    standing: list[dict[str, Any]] | None = None,
) -> list[dict[str, Any]]:
    """Things with a place for each that has none (`prop.place`): a row `PLACE_AHEAD` along `facing` from `at`, `PLACE_APART` apart.

    `at` is where the player's feet are and `facing` the level unit vector
    they face, `(x, z)`; across the facing is its level perpendicular, which
    is +x for a player facing +z. Where `standing` gives the world's things,
    a thing whose spot one of them (or one placed before it here) already
    holds steps across the row, a `PLACE_APART` at a time on either side,
    to the nearest spot their footprints (`footprint`) leave free, and keeps
    its first spot where none within `PLACE_TRIES` is.
    """
    place = prop().get("place")
    loose = [thing for thing in things if place and place not in thing]
    if not loose:
        return things
    x, y, z = at
    ahead_x, ahead_z = facing
    middle = (len(loose) - 1) / 2
    held: list[tuple[float, float, float]] = [
        (float(one[place][0]), float(one[place][2]), footprint(one))
        for one in standing or []
        if isinstance(one.get(place), list) and len(one[place]) == 3 and all(number(part) for part in one[place])
    ]

    def spot(side: float) -> tuple[float, float]:
        return round(x + ahead_x * PLACE_AHEAD + ahead_z * side, 2), round(z + ahead_z * PLACE_AHEAD - ahead_x * side, 2)

    def free(where: tuple[float, float], wide: float) -> bool:
        return all(math.hypot(where[0] - other_x, where[1] - other_z) >= (wide + other_wide) / 2 for other_x, other_z, other_wide in held)

    for count, thing in enumerate(loose):
        side = (count - middle) * PLACE_APART
        chosen = spot(side)
        if standing is not None:
            wide = footprint(thing)
            steps = [0.0] + [sign * step * PLACE_APART for step in range(1, PLACE_TRIES + 1) for sign in (1, -1)]
            chosen = next((spot(side + step) for step in steps if free(spot(side + step), wide)), chosen)
            held.append((chosen[0], chosen[1], wide))
        thing[place] = [chosen[0], round(max(y, 0.0), 2), chosen[1]]
    return things


def world_changed(
    world: dict[str, Any] | None,
    files: Collection[str],
    look: dict[str, Any] | None = None,
    add: list[dict[str, Any]] | None = None,
    change: list[dict[str, Any]] | None = None,
    remove: list[str] | None = None,
    reset: bool = False,
) -> tuple[dict[str, Any] | None, list[str]]:
    """The world after one change, and what changed, a phrase each: reset, then removals, changes, additions, and the look.

    A game that never changed its world plays the base (`world: null`), so
    its first change starts from the base things (`base_world`), and from
    then on the manifest holds the whole list, base pieces included, so every
    later change is by id on one list. A reset with nothing else goes back
    to `null`. A change of `all` sets each field only on the things whose
    shape takes it. Every thing changed or added is held to the tables
    whole (`thing_held`), so a thing never holds what its shape does not
    take; a thing's id stays its own, and the fields a build writes are not
    the agent's.

    Raises:
        Refused: as `thing_held`, `targets`, and `looked` do; 400 for a field a change of `all` gives no thing,
            for a build's field, or for an id given twice; 409 for an id the world already has; 413 past the
            table's limit of things, or of lights (`lit`).
    """
    tables = world_tables()
    said: list[str] = []
    if reset:
        said.append("back to the base world and its default look")
    current = copy.deepcopy(world) if world and not reset else base_world()
    things: list[dict[str, Any]] = current["things"]
    for given in remove or []:
        gone = targets(current, given)
        things[:] = [thing for thing in things if thing not in gone]
        said.append(f"removed {', '.join(thing['id'] for thing in gone)}")
    for asked in change or []:
        fields = {name: value for name, value in asked.items() if name != "id"}
        if not fields:
            raise Refused(400, "A change gives the fields to set beside the id: {\"id\": \"crate-1\", \"color\": \"#ff00aa\"}.")
        builds = [name for name in fields if name in build_fields().values()]
        if builds or "shape" in fields and asked.get("id") == "all":
            raise Refused(400, f"{', '.join(builds) or 'shape'} cannot be changed so: a build writes its own fields, and each thing's shape is changed by its id.")
        chosen = targets(current, asked.get("id"))
        every = asked.get("id") == "all"
        took: set[str] = set()
        for thing in chosen:
            fitting = {
                name: value
                for name, value in fields.items()
                if not every or name not in tables["thing"] or not tables["thing"][name].get("shapes") or thing["shape"] in tables["thing"][name]["shapes"]
            }
            took |= set(fitting)
            after = {**thing, **fitting}
            things[things.index(thing)] = thing_held(after, files)
        if every and set(fields) - took:
            raise Refused(400, f"No thing in the world takes {', '.join(sorted(set(fields) - took))}.")
        said.append(f"changed {', '.join(fields)} of {'every thing' if every else ', '.join(thing['id'] for thing in chosen)}")
    taken = {thing["id"] for thing in things}
    added = []
    for asked in add or []:
        if any(name in build_fields().values() for name in asked):
            raise Refused(400, "A build writes its own fields: a thing is added without started, finished, or failed.")
        shape = str(asked.get("shape", ""))
        named = asked.get("id") or fresh_id(taken, shape)
        if named in taken:
            raise Refused(409, f"The world already has {named}: change it by its id, or give the new thing another.")
        thing = thing_held({**asked, "id": named}, files)
        things.append(thing)
        taken.add(named)
        added.append(named)
    if added:
        said.append(f"added {', '.join(added)}")
    if look:
        current["look"] = looked(current["look"], look)
        said.append(f"look: {', '.join(look)}")
    most = tables.get("limits", {}).get("things")
    if most is not None and len(things) > most:
        raise Refused(413, f"A world holds at most {most} things; this change would make it {len(things)}. Remove some first.")
    lights = tables.get("limits", {}).get("lights")
    shining = [thing["id"] for thing in things if lit(thing)]
    if lights is not None and len(shining) > lights:
        raise Refused(
            413,
            f"A world holds at most {lights} lights (things whose light is above 0); this change would make it "
            f"{len(shining)}: {', '.join(shining)}. Turn some off (light null) or remove them first.",
        )
    if reset and not (remove or change or add or look):
        return None, said
    return current, said


def world_reference() -> str:
    """What the agent is told of the world's tables, drawn from them alone: the shapes, the look's settings, and a thing's fields.

    It is the one field reference the agent reads, in `game_world`'s own
    description, so it costs a turn nothing once the tools are cached and
    never drifts from what `world_changed` holds a change to. The base
    world's things are listed here too, each as a turn's state lists a
    thing (`thing_line`), so a turn's state names only what differs from
    them (`things_line`). A deployment without the tables is told so.
    """
    try:
        tables = world_tables()
    except Refused as refused:
        return refused.message
    shapes = [f"- {name}: {shape.get('note', '')}".rstrip(": ") for name, shape in tables["shapes"].items()]
    look = [f"- {field_line(name, field)}" for name, field in tables["look"].items()]
    hidden = ("id", "shape", *build_fields().values())
    things = [f"- {field_line(name, field)}" for name, field in tables["thing"].items() if name not in hidden]
    limits = ", ".join(f"{count} {name}" for name, count in tables.get("limits", {}).items())
    base = [thing_line(thing) for thing in tables["base"]]
    return "\n".join(
        ["Shapes:", *shapes, "Look settings:", *look, "A thing's fields beside its id and shape:", *things, IN_VIEW]
        + ([f"A world holds at most {limits}."] if limits else [])
        + ["The base world, which a game plays until its world is changed, and which the turn's state lists only "
           "where it differs:", *base]
    )


def named_files(manifest: dict[str, Any]) -> set[str]:
    """The names of the manifest's files that its things and scripts name, which are the files it keeps."""
    names: set[str] = set()
    fields = file_fields() if manifest.get("world") else []
    for thing in (manifest.get("world") or {}).get("things", []):
        names |= {thing[name] for name in fields if isinstance(thing.get(name), str)}
    for script in manifest.get("scripts") or []:
        names.add(script["file"])
        names |= set(script.get("files", []))
    return names


def kept_files(manifest: dict[str, Any]) -> list[dict[str, Any]]:
    """The manifest's files that something in it still names (`named_files`), so a removed thing's or script's go with it."""
    named = named_files(manifest)
    return [file for file in manifest.get("files") or [] if file["name"] in named]


def file_added(files: list[dict[str, Any]], name: str, path: str) -> tuple[list[dict[str, Any]], str]:
    """The files with one more, kept under a name unique among them, and that name.

    The same path is the same file, kept once under the name it has. A name
    another file holds gets a number before its ending (`ball-2.glb`), so a
    thing or a script names exactly one file.
    """
    for file in files:
        if file["path"] == path:
            return files, file["name"]
    stem, dot, ending = name[:FILE_NAME_CHARACTERS].rpartition(".")
    stem, ending = (stem, f".{ending}") if dot else (ending, "")
    taken, chosen, count = {file["name"] for file in files}, f"{stem}{ending}", 1
    while chosen in taken:
        count += 1
        chosen = f"{stem}-{count}{ending}"
    return [*files, {"name": chosen, "path": path}], chosen


def thing_line(thing: dict[str, Any]) -> str:
    """One thing as the agent reads it: its id, its shape (and whether its model is being built), and the fields it sets."""
    build = build_fields()
    rest = " ".join(
        f"{name} {json.dumps(value, separators=(',', ':'))}"
        for name, value in thing.items()
        if name not in ("id", "shape", build["started"], build["finished"])
    )
    building = ", its model being built" if unfinished(thing) else ""
    return f"- {thing['id']} ({thing['shape']}{building}) {rest}".rstrip()


def things_line(world: dict[str, Any] | None) -> list[str]:
    """The world as a turn's start tells it: whether it is the base, the look that differs, and each thing that differs from the base.

    The base world's things are in `game_world`'s description
    (`world_reference`), which the prompt caches, so a turn names only a
    thing added or changed, and the base things removed.
    """
    try:
        base = base_world()["things"]
    except Refused:
        return []
    if world is None:
        return ["World: the base world, unchanged (game_world's description lists its things); look that differs from the defaults: none"]
    look = ", ".join(f"{name} {json.dumps(value)}" for name, value in world["look"].items())
    by_id = {thing["id"]: thing for thing in base}
    kept = {thing["id"] for thing in world["things"]}
    differs = [thing for thing in world["things"] if by_id.get(thing["id"]) != thing]
    removed = [thing["id"] for thing in base if thing["id"] not in kept]
    lines = [
        f"World: changed, {len(world['things'])} things, {len(world['things']) - len(differs)} of them base things as they were; "
        f"look that differs from the defaults: {look or 'none'}",
        f"Things added or changed from the base: {'none' if not differs else ''}".rstrip(),
    ]
    listed = differs[:THINGS_LISTED]
    lines += [thing_line(thing) for thing in listed]
    if len(differs) > len(listed):
        lines.append(f"- and {len(differs) - len(listed)} more: {', '.join(thing['id'] for thing in differs[len(listed):])}")
    if removed:
        lines.append(f"Base things removed: {', '.join(removed)}")
    return lines


def state_lines(manifest: dict[str, Any] | None, engine_id: str, shared: bool = False) -> list[str]:
    """What a turn's start says of the game: that it is the game, how to look at it and change it, and all it is made of.

    Only a project whose kind plays the game is told any of it, so the
    tools that reach the game are named here rather than in the system
    prompt every project of the discipline shares. The first line says what
    the agent must never do instead (rebuild the game as a page), since the
    world, its things, its scripts, and how it plays all change in place.
    The world is listed thing by thing (`things_line`), so a change names
    what it changes by id.
    """
    lines = [
        f"Game: the Three.js game on the person's Screen, playing in their page now as `{engine_id}`. It is the "
        "game: change it in place, never as an artifact, a page, or a file. Its world and look change with game_world, "
        "a 3D model from a picture with game_prop, its rules, behavior, and sound with game_script, its character "
        "with game_character, and how it moves with game_set. Look at it with engine_screenshot, and read what it "
        f"shows with engine_call method game.state, both with engine_id `{engine_id}`. "
        + ("It is shared by link: the person stops sharing with the Share button at the top of the Screen."
           if shared else "It is not shared; the Share button at the top of the Screen makes a link anyone can play.")
    ]
    built = (manifest or {}).get("character")
    if not built:
        lines.append("Character: none yet; the stand-in figure plays")
    elif built["stage"] == MODEL_STAGE:
        lines.append(f"Character: {built['name']}, as its 3D model")
    elif built.get("failed"):
        lines.append(
            f"Character: {built['name']}, as its picture; its last build failed: {built['failed']}"
        )
    else:
        lines.append(
            f"Character: {built['name']}, as its picture while its 3D model is built"
        )
    table = knobs()
    differs = [
        f"{name} {measured(table[name], value)} (default {table[name]['default']:g})"
        for name, value in ((manifest or {}).get("tuning") or {}).items()
        if name in table
    ]
    lines.append(
        f"Tuning that differs from the defaults: {', '.join(differs) or 'none'}"
    )
    lines += things_line((manifest or {}).get("world"))
    scripts = [
        f"{script['name']} (files {', '.join(script['files'])})" if script.get("files") else script["name"]
        for script in (manifest or {}).get("scripts") or []
    ]
    lines.append(f"Scripts: {', '.join(scripts) or 'none'}")
    return lines
