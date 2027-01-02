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
import random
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
# How long a playtest with no steps of its own aims and fires (`Agent.tool_game_play`)
PLAY_SECONDS = 20
# What a manifest holds before its first change, and what a key a manifest written before it existed reads as
EMPTY: dict[str, Any] = {"rev": 0, "character": None, "tuning": {}, "world": None, "scripts": [], "files": []}
# What the agent is told of where a thing shows in the chase camera's picture, beside the fields
IN_VIEW = (
    "Within about 6 m of the player the camera shows things up to about 3 m high, so hang something overhead at 2.5 to "
    "3.5 m, or 10 m or more away to go higher; the picture a change returns is the check."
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
# Where an added animal's `count` is scattered when it names no `spread`, and how near the player's start none stands
HERD_SPREAD = (30.0, 30.0)
HERD_CLEAR = 8.0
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
    """The world's tables (`world` in `game.json`): `look`, `play`, `thing`, `shapes`, `natural`, `weapons`, `base`, and `limits`.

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
    if kind == "extent":
        return f"a number or [across, up], each{spanned(field)}"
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
    if kind == "points":
        fewest, most = field["count"]
        return f"a list of {fewest} to {most} places, each [x, z] or [x, y, z]{spanned(field)}"
    return f"a value of the type {kind}"


# How `field_line` writes a field, told once above the lists
FIELDS_READ = (
    'A field below reads `name: what it takes (its default). What it does.` A color is a string like "#ff2bd6", a range '
    "is a number within it, and `x2` or `x3` a list of that many."
)


def kind_listed(name: str, field: dict[str, Any]) -> str:
    """What a value of a field is, as the lists of fields write it once `FIELDS_READ` is told: `0 to 10 m`, `0 to 10 m x3`.

    The choices of a field whose names the natural sizes list are not written twice.
    """
    kind = field.get("type")
    if kind == "choice" and set(field["choices"]) == set(world_tables().get("natural", {}).get(name, ())):
        return "a name under Natural sizes"
    if kind == "extent":
        return f"{spanned(field).removeprefix(' from').strip()} or [across, up]"
    if kind in ("number", "vector"):
        span = spanned(field).removeprefix(" from").strip() or "number"
        return f"{span} x{field['size']}" if kind == "vector" else span
    if kind == "color":
        return "color"
    if kind == "choice":
        return ", ".join(str(choice) for choice in field["choices"])
    if kind == "text":
        return f"text up to {field.get('max', FILE_NAME_CHARACTERS)}"
    if kind == "points":
        return f"{field['count'][0]} to {field['count'][1]} [x,z]"
    return kind_said(field)


def field_line(name: str, field: dict[str, Any]) -> str:
    """One field of a table as the agent is told it: its name, what it takes, its default, and its note.

    A hundred of these are in `game_world`'s definition, which a project that
    may become a game carries from its first request, so each is written as
    shortly as `FIELDS_READ` lets it be; a refusal says it in full (`kind_said`).
    """
    default = field.get("default")
    shown = "" if default in (None, "") else f" ({default if isinstance(default, str) else json.dumps(default, separators=(',', ':'))})"
    only = f" ({', '.join(field['shapes'])} only)" if field.get("shapes") else ""
    return f"{name}{only}: {kind_listed(name, field)}{shown}. {field.get('note', '')}".rstrip()


def number(value: Any) -> bool:
    """Whether a value is a finite number that is not a flag."""
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value)


def within(field: dict[str, Any], value: float) -> bool:
    """Whether a number is in the range a field allows."""
    return (field.get("min") is None or value >= field["min"]) and (field.get("max") is None or value <= field["max"])


def places(name: str, field: dict[str, Any], value: Any) -> list[Any]:
    """A list of places as a field of the type `points` takes it: `[x, z]` or `[x, y, z]` each, `count` of them.

    Raises:
        Refused: 400 saying which of those it breaks: not a list, too few or too many, or the first place that is not one.
    """
    fewest, most = field["count"]
    if not isinstance(value, list):
        raise Refused(400, f"{name} is {kind_said(field)}, like [[0, 0], [20, 5]].")
    if not fewest <= len(value) <= most:
        raise Refused(400, f"{name} has {len(value)}; it takes {fewest} to {most} places.")
    for number_of, place in enumerate(value, 1):
        if not (isinstance(place, list) and len(place) in (2, 3) and all(number(one) and within(field, one) for one in place)):
            raise Refused(400, f"{name}: place {number_of} is {json.dumps(place)[:40]}, not [x, z] or [x, y, z]{spanned(field)}.")
    return value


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
    elif kind == "extent":
        sides = value if isinstance(value, list) else [value]
        good = (not isinstance(value, list) or len(value) == 2) and all(number(one) and within(field, one) for one in sides)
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
    elif kind == "points":
        taken = places(name, field, value)
        good = True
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


def faulted(faults: list[Refused]) -> None:
    """Raise every fault found as one refusal, a line each; none is nothing to raise.

    The status is the faults' own where they share one, else 400.

    Raises:
        Refused: for any fault.
    """
    if faults:
        statuses = {fault.status for fault in faults}
        raise Refused(statuses.pop() if len(statuses) == 1 else 400, "\n".join(dict.fromkeys(fault.message for fault in faults)))


def looked(current: dict[str, Any], changes: dict[str, Any]) -> dict[str, Any]:
    """The look settings that differ from their defaults once `changes` are made: each a value its setting takes, or `null` for its default.

    Raises:
        Refused: 400 for each setting the table does not have and each value it does not take, in its words.
    """
    table = world_tables()["look"]
    unknown = [name for name in changes if name not in table]
    faults = [Refused(400, f"The world's look has no setting {', '.join(unknown)}. Its settings: {', '.join(table)}.")] if unknown else []
    result = dict(current)
    for name, value in changes.items():
        if name in unknown:
            continue
        if value is None:
            result.pop(name, None)
            continue
        try:
            value = held(name, table[name], value, ())
        except Refused as refused:
            faults.append(refused)
            continue
        default = table[name].get("default")
        if value == (default.lower() if isinstance(default, str) and table[name].get("type") == "color" else default):
            result.pop(name, None)
        else:
            result[name] = value
    faulted(faults)
    return result


def played(current: dict[str, Any], changes: dict[str, Any]) -> dict[str, Any]:
    """The play settings a game sets once `changes` are made: each a value its setting takes, or `null` to leave it out.

    A setting left out takes its default, or for how a shot behaves the one
    its `action` comes with (`weapons`), so one set to its default is not
    kept.

    Raises:
        Refused: 400 for each setting the table does not have and each value it does not take, in its words.
    """
    table = world_tables().get("play", {})
    unknown = [name for name in changes if name not in table]
    faults = [Refused(400, f"The game's play has no setting {', '.join(unknown)}. Its settings: {', '.join(table)}.")] if unknown else []
    result = dict(current)
    for name, value in changes.items():
        if name in unknown:
            continue
        if value is None:
            result.pop(name, None)
            continue
        try:
            value = held(name, table[name], value, ())
        except Refused as refused:
            faults.append(refused)
            continue
        if "default" in table[name] and value == table[name]["default"]:
            result.pop(name, None)
        else:
            result[name] = value
    faulted(faults)
    return result


def plain_play(current: dict[str, Any], changes: dict[str, Any]) -> dict[str, Any]:
    """Play settings with each yes or no that has a plain meaning written as the setting takes it.

    `blood` true is the default red (and turns blood back on where `gore` was
    `none`), false is no gore; `gore` true is `much`, false `none`; `zoom`
    true is the weapon's own, false none at all. A setting the call gives
    beside them wins.
    """
    plain = dict(changes)
    blood = plain.get("blood")
    if isinstance(blood, bool):
        if blood:
            plain["blood"] = None
            if current.get("gore") == "none":
                plain.setdefault("gore", None)
        else:
            del plain["blood"]
            plain.setdefault("gore", "none")
    if isinstance(plain.get("gore"), bool):
        plain["gore"] = "much" if plain["gore"] else "none"
    if isinstance(plain.get("zoom"), bool):
        plain["zoom"] = None if plain["zoom"] else 1
    return plain


def plain_fields(fields: dict[str, Any], shape: Any) -> dict[str, Any]:
    """A thing's fields with the other word for a species or a kind, and one number for a square `spread`, written as the table takes them."""
    plain = dict(fields)
    other, own = {"animal": ("kind", "species"), "scenery": ("species", "kind")}.get(str(shape), (None, None))
    if other and other in plain and own not in plain:
        plain[own] = plain.pop(other)
    if number(plain.get("spread")):
        plain["spread"] = [plain["spread"], plain["spread"]]
    return plain


def herd(asked: dict[str, Any], taken: set[str], clear: tuple[float, float, float]) -> list[dict[str, Any]]:
    """The separate things an `animal` asked for with a `count` is: `deer-1` and on, scattered over `spread` around `at`.

    Each is a thing of its own, so each is hit and falls by itself, unlike a
    piece of scenery, whose `count` draws copies of one. The places come from
    the id, so the same call scatters the same way, and one that would stand
    within `HERD_CLEAR` of `clear`, the player's start, is moved out to it.
    """
    kind = asked.get("species") or world_tables()["thing"].get("species", {}).get("default") or asked["shape"]
    stem = re.sub(r"-\d+$", "", str(asked.get("id") or kind))
    middle = asked.get("at") or [0.0, 0.0, 0.0]
    wide, deep = asked.get("spread") or HERD_SPREAD
    spots = random.Random(stem)
    made = []
    for _ in range(int(asked["count"])):
        named = fresh_id(taken, stem)
        taken.add(named)
        x = middle[0] + (spots.random() - 0.5) * wide
        z = middle[2] + (spots.random() - 0.5) * deep
        away = math.hypot(x - clear[0], z - clear[2])
        if away < HERD_CLEAR:
            x, z = (clear[0], clear[2] + HERD_CLEAR) if away < 1e-6 else (
                clear[0] + (x - clear[0]) * HERD_CLEAR / away, clear[2] + (z - clear[2]) * HERD_CLEAR / away)
        one = {name: value for name, value in asked.items() if name not in ("count", "spread")}
        made.append({**one, "id": named, "at": [round(x, 2), middle[1], round(z, 2)]})
    return made


def scattered(things: list[dict[str, Any]]) -> int:
    """How many copies the things that scatter (`count`) draw between them."""
    return sum(int(thing["count"]) for thing in things if number(thing.get("count")) and thing["count"] > 1)


def a(word: Any) -> str:
    """A word with its article: `a box`, `an animal`."""
    return f"{'an' if str(word)[:1].lower() in 'aeiou' else 'a'} {word}"


def thing_faults(thing: dict[str, Any], files: Collection[str]) -> tuple[dict[str, Any], dict[str, Refused]]:
    """A thing as the world keeps it, and what is wrong with it, by the field at fault (`id`, `shape`, or a field's name).

    A field left out, or `null`, takes its default, so it is not kept. A field
    a table gives `shapes` is for those shapes only. The fields a build
    writes (`build_fields`) are kept as they are: the agent's input never
    carries them (`world_changed` refuses them there). Under a shape the
    table does not have, a field is held to its value alone.
    """
    tables = world_tables()
    fields, shapes = tables["thing"], tables["shapes"]
    faults: dict[str, Refused] = {}
    named = thing.get("id")
    if not isinstance(named, str) or not SLUG.fullmatch(named):
        faults["id"] = Refused(400, f"A thing's id is a slug of lowercase letters, digits, and hyphens, up to 40, like disco-ball (not {json.dumps(named)}).")
    shape = thing.get("shape")
    if shape not in shapes:
        faults["shape"] = Refused(400, f"{named}: shape is one of {', '.join(shapes)}.")
    kept: dict[str, Any] = {"id": named, "shape": shape}
    for name, value in thing.items():
        if name in ("id", "shape") or value is None:
            continue
        if name in build_fields().values():
            kept[name] = value
            continue
        field = fields.get(name)
        if field is None:
            faults[name] = Refused(400, f"{named}: a thing has no field {name}. Its fields: {', '.join(field_names())}.")
        elif shape in shapes and field.get("shapes") and shape not in field["shapes"]:
            faults[name] = Refused(400, f"{named}: {name} is for {', '.join(field['shapes'])} only, and {named} is {a(shape)}.")
        else:
            try:
                kept[name] = held(f"{named}'s {name}", field, value, files)
            except Refused as refused:
                faults[name] = refused
    if shape == "path" and thing.get("points") is None:
        faults["points"] = Refused(400, f"{named}: a path needs points, like [[0, 0], [20, 5], [30, 25]].")
    return kept, faults


def thing_held(thing: dict[str, Any], files: Collection[str]) -> dict[str, Any]:
    """A thing as the world keeps it, every field held to the `thing` table (`thing_faults`): its `id`, its `shape`, and the fields it sets.

    Raises:
        Refused: 400 for each of an id that is no slug, a shape the table does not have, a field it does not have
            or does not give this shape, and a value its field does not take.
    """
    kept, faults = thing_faults(thing, files)
    faulted(list(faults.values()))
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


def needs_place(thing: dict[str, Any], place: str) -> bool:
    """Whether a thing added with no place is given one: a path is where its points are."""
    return place not in thing and thing.get("shape") != "path"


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
    loose = [thing for thing in things if place and needs_place(thing, place)]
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
    play: dict[str, Any] | None = None,
    faults: list[Refused] | None = None,
) -> tuple[dict[str, Any] | None, list[str]]:
    """The world after one change, and what changed, a phrase each: reset, then removals, changes, additions, and the look.

    A game that never changed its world plays the base (`world: null`), so
    its first change starts from the base things (`base_world`), and from
    then on the manifest holds the whole list, base pieces included, so every
    later change is by id on one list. A reset with nothing else goes back
    to `null`. The base things are a playground for jumping about, so the
    call that first makes them a game of its own (`game_of_its_own`) takes them
    out, unless it changes or removes
    things itself. A change of `all` sets each field only on the things whose
    shape takes it. Every thing changed or added is held to the tables
    whole (`thing_faults`), so a thing never holds what its shape does not
    take; a thing's id stays its own, and the fields a build writes are not
    the agent's. An `animal` added with a `count` becomes that many things
    (`herd`), and the plain forms of `plain_play` and `plain_fields` are
    taken. `play` sets the play settings (`played`); a world keeps them
    under `play` only while it sets some.

    The whole call is checked before it is refused, so one answer names
    everything to put right. `faults` are those the caller already found.

    Raises:
        Refused: a line for each fault: as `thing_faults`, `targets`, `looked`, and `played` find; 400 for a
            field a change of `all` gives no thing, for a build's field, or for an argument of the wrong type; 409
            for an id the world already has; 413 past the table's limit of things, of lights (`lit`), or of
            scattered copies (`scattered`).
    """
    tables = world_tables()
    faults = list(faults or [])
    said: list[str] = []
    if look is not None and not isinstance(look, dict):
        faults.append(Refused(400, 'look is an object of settings: {"sky": "#0b0720"}.'))
        look = None
    if play is not None and not isinstance(play, dict):
        faults.append(Refused(400, 'play is an object of settings: {"action": "rifle"}.'))
        play = None
    if remove is not None and not (isinstance(remove, list) and all(isinstance(one, str) for one in remove)):
        faults.append(Refused(400, "remove is a list of ids."))
        remove = None
    if reset:
        said.append("back to the base world and its default look")
    current = copy.deepcopy(world) if world and not reset else base_world()
    things: list[dict[str, Any]] = current["things"]
    play = plain_play(current.get("play", {}), play) if play else play
    if not (change or remove) and things == tables["base"] and game_of_its_own(
        {**current.get("play", {}), **(play or {})}, {**current["look"], **(look or {})}
    ) and not game_of_its_own(current.get("play", {}), current["look"]):
        things.clear()
        said.append("took the base world's blocks out (a change of them would have kept them)")
    for given in remove or []:
        try:
            gone = targets(current, given)
        except Refused as refused:
            faults.append(refused)
            continue
        things[:] = [thing for thing in things if thing not in gone]
        said.append(f"removed {', '.join(thing['id'] for thing in gone)}")
    for asked in change or []:
        fields = {name: value for name, value in asked.items() if name != "id"}
        if not fields:
            faults.append(Refused(400, "A change gives the fields to set beside the id: {\"id\": \"crate-1\", \"color\": \"#ff00aa\"}."))
            continue
        barred = [name for name in fields if name in build_fields().values()]
        if barred or "shape" in fields and asked.get("id") == "all":
            faults.append(Refused(400, f"{', '.join(barred) or 'shape'} cannot be changed so: a build writes its own fields, and each thing's shape is changed by its id."))
            fields = {name: value for name, value in fields.items() if name not in barred and name != "shape"}
        try:
            chosen = targets(current, asked.get("id"))
        except Refused as refused:
            faults.append(refused)
            continue
        every = asked.get("id") == "all"
        took: set[str] = set()
        found: set[str] = set()
        for thing in chosen:
            fitting = {}
            for name, value in fields.items():
                ((plain, taken_value),) = plain_fields({name: value}, fields.get("shape", thing["shape"])).items()
                only = tables["thing"].get(plain, {}).get("shapes")
                if not every or not only or thing["shape"] in only:
                    fitting[plain] = taken_value
                    took.add(name)
            kept, wrong = thing_faults({**thing, **fitting}, files)
            faults.extend(fault for field, fault in wrong.items() if field not in found)
            found |= set(wrong)
            if not wrong:
                things[things.index(thing)] = kept
        if every and set(fields) - took:
            faults.append(Refused(400, f"No thing in the world takes {', '.join(sorted(set(fields) - took))}."))
        said.append(f"changed {', '.join(fields)} of {'every thing' if every else ', '.join(thing['id'] for thing in chosen)}")
    taken = {thing["id"] for thing in things}
    added: list[str] = []
    if add is not None and not (isinstance(add, list) and all(isinstance(one, dict) for one in add)):
        faults.append(Refused(400, "add is a list of objects, one a thing."))
        add = None
    most = tables.get("limits", {}).get("things")
    for given in add or []:
        if any(name in build_fields().values() for name in given):
            faults.append(Refused(400, "A build writes its own fields: a thing is added without started, finished, or failed."))
            given = {name: value for name, value in given.items() if name not in build_fields().values()}
        shape = str(given.get("shape", ""))
        asked = plain_fields(given, shape)
        many = asked.pop("count", None) if shape == "animal" else None
        spread = asked.pop("spread", None) if many is not None else None
        named = asked.get("id") or fresh_id(taken, shape)
        if many is None and named in taken:
            faults.append(Refused(409, f"The world already has {named}: change it by its id, or give the new thing another."))
        thing, wrong = thing_faults({**asked, "id": named}, files)
        faults.extend(wrong.values())
        if many is not None:
            for name, value in (("count", many), ("spread", spread)):
                if value is not None:
                    try:
                        held(f"{named}'s {name}", tables["thing"][name], value, files)
                    except Refused as refused:
                        wrong[name] = refused
                        faults.append(refused)
        if wrong:
            continue
        if many is None:
            several = [thing]
        elif most is not None and len(things) + many > most:
            faults.append(Refused(413, f"A world holds at most {most} things; this change would make it {len(things) + int(many)}. Remove some first."))
            continue
        else:
            spawn = start({"look": {**current["look"], **(look or {})}})
            several = herd({**thing, "count": many, "spread": spread, "id": asked.get("id")}, set(taken), spawn)
        things.extend(several)
        taken |= {one["id"] for one in several}
        added += [one["id"] for one in several] if len(several) < 4 else [f"{several[0]['id']}…{several[-1]['id']} ({len(several)})"]
    if added:
        said.append(f"added {', '.join(added)}")
    if look:
        try:
            current["look"] = looked(current["look"], look)
        except Refused as refused:
            faults.append(refused)
        said.append(f"look: {', '.join(look)}")
    if play:
        try:
            settings = played(current.get("play", {}), play)
        except Refused as refused:
            faults.append(refused)
        else:
            current.pop("play", None)
            if settings:
                current["play"] = settings
        said.append(f"play: {', '.join(play)}")
    copies = tables.get("limits", {}).get("scattered")
    if copies is not None and scattered(things) > copies:
        faults.append(Refused(
            413,
            f"A world scatters at most {copies} copies (every thing's count together); this change would make it "
            f"{scattered(things)}. Lower a count.",
        ))
    if most is not None and len(things) > most:
        faults.append(Refused(413, f"A world holds at most {most} things; this change would make it {len(things)}. Remove some first."))
    lights = tables.get("limits", {}).get("lights")
    shining = [thing["id"] for thing in things if lit(thing)]
    if lights is not None and len(shining) > lights:
        faults.append(Refused(
            413,
            f"A world holds at most {lights} lights (things whose light is above 0); this change would make it "
            f"{len(shining)}: {', '.join(shining)}. Turn some off (light null) or remove them first.",
        ))
    faulted(faults)
    if reset and not (remove or change or add or look or play):
        return None, said
    return current, said


def game_of_its_own(play: dict[str, Any], look: dict[str, Any]) -> bool:
    """Whether a world's settings say it is a game rather than the playground.

    An action to take, a ground of its own, a flat view, or a way of moving other than walking is one.
    """
    return (play.get("action") not in (None, "none") or look.get("ground") not in (None, "grid")
            or play.get("view") in ("top", "side", "fixed") or play.get("move") not in (None, "walk"))


def played_line(facts: dict[str, Any]) -> str:
    """One line of what a playtest found: the shots where there were any, what the screen said, and how it ended."""
    parts = []
    if facts.get("shots"):
        parts.append(f"{facts.get('hits', 0)} hits from {facts['shots']} shots, {facts.get('down', 0)} down")
    else:
        parts.append(f"{facts.get('seconds', 0):g} seconds")
    shown = [str(line).replace("\n", " ") for line in facts.get("hud") or [] if isinstance(line, str)]
    if shown:
        parts.append("; ".join(shown[:3]))
    if facts.get("won"):
        parts.append("won")
    elif facts.get("lost"):
        parts.append("lost")
    return f"Played it: {', '.join(parts)}"[:200]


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
    play = [f"- {field_line(name, field)}" for name, field in tables.get("play", {}).items()]
    natural = [
        f"- {group}: " + ", ".join(f"{name} {'x'.join(f'{side:g}' for side in one['size'])}" for name, one in listed.items())
        for group, listed in tables.get("natural", {}).items()
    ]
    hidden = ("id", "shape", *build_fields().values())
    things = [f"- {field_line(name, field)}" for name, field in tables["thing"].items() if name not in hidden]
    limits = ", ".join(f"{count} {name}" for name, count in tables.get("limits", {}).items())
    base = [thing_line(thing) for thing in tables["base"]]
    return "\n".join(
        ["Shapes:", *shapes, FIELDS_READ, "Look settings:", *look, "Play settings:", *play,
         "A thing's fields beside its id and shape:", *things, "Natural sizes, in meters:", *natural, IN_VIEW]
        + ([f"A world holds at most {limits}."] if limits else [])
        + ["The base world, a playground of blocks, played until the world is changed. The first call with a play "
           "action or its own ground takes the blocks out, unless it changes or removes things:", *base]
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
        f"{name} {value if COLOR.fullmatch(str(value)) else json.dumps(value, separators=(',', ':'))}"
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
    play = ", ".join(f"{name} {json.dumps(value)}" for name, value in world.get("play", {}).items())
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
    if play:
        lines.insert(1, f"Play settings: {play}")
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
        "a 3D model from a picture with game_model.prop, its rules, behavior, and sound with game_play.script, its character "
        "with game_model.character, and how it moves with game_set. Look at it with engine_screenshot, and read what it "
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
