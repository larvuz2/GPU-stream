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

import json
import math
from functools import cache
from pathlib import Path
from typing import Any

from service import Refused

HERE = Path(__file__).resolve().parent
# The stage of a character whose model is being built, or whose build failed, and of one whose model is in the game
IMAGE_STAGE = "image"
MODEL_STAGE = "model"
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
    """The manifest after a change: the previous one (or a new game's) with `fields` replaced and its `rev` one higher."""
    base = previous or {"rev": 0, "character": None, "tuning": {}}
    return {**base, **fields, "rev": base["rev"] + 1}


def rigged(answer: Any) -> bool:
    """Whether a build's result says its model came with its skeleton, at the place `character.rigged` names."""
    found = answer
    for key in character()["rigged"]:
        found = found.get(key) if isinstance(found, dict) else None
    return found is True


def state_lines(manifest: dict[str, Any] | None, engine_id: str) -> list[str]:
    """What a turn's start says of the game: where it plays and how to look at it, its character, and the knobs that differ from their defaults.

    Only a project whose kind plays the game is told any of it, so the
    tools that reach the game are named here rather than in the system
    prompt every project of the discipline shares.
    """
    lines = [
        f"Game: a Three.js game, playing in the person's page now as `{engine_id}`, open by itself and free: look at it "
        f"with engine_screenshot, and read what it shows with engine_call method game.state, both with engine_id "
        f"`{engine_id}`; it takes no files"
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
    return lines
