# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Describe and validate the fixed scene data shared by the planner and Cut Room."""

from __future__ import annotations

import json
import math
import re
from typing import Any

FPS = 24
MAX_FRAMES = 4320
MAX_PLAN_BYTES = 4 * 1024 * 1024
ASPECT_RATIOS = ("9:16", "16:9", "1:1", "4:5", "21:9")
SHAPES = ("person", "box", "ball", "cylinder", "tree", "car", "plane")
POSES = ("stand", "walk", "run", "reach", "point", "crouch", "turn", "sit", "idle")
ID_PATTERN = r"^[a-z][a-z0-9_-]{0,31}$"
TAG_PATTERN = r"^(@[a-z0-9][a-z0-9_-]{0,47})?$"

Schema = dict[str, Any]


def _obj(**properties: Schema) -> Schema:
    return {"type": "object", "properties": properties, "required": list(properties), "additionalProperties": False}


def _array(items: Schema, minimum: int, maximum: int) -> Schema:
    return {"type": "array", "items": items, "minItems": minimum, "maxItems": maximum}


def _number(kind: str, minimum: int | float, maximum: int | float) -> Schema:
    return {"type": kind, "minimum": minimum, "maximum": maximum}


def _string(maximum: int, *, required_text: bool = True) -> Schema:
    return {"type": "string", "maxLength": maximum, **({"pattern": r"\S"} if required_text else {})}


_ID = {"type": "string", "pattern": ID_PATTERN}
_FRAME = _number("integer", 0, MAX_FRAMES - 1)
_METRES = _array(_number("number", -100_000, 100_000), 3, 3)
_ANGLE = _number("number", -36_000, 36_000)
_CAMERA = _obj(frame=_FRAME, eye=_METRES, target=_METRES, lens=_number("number", 12, 150), roll=_ANGLE)
_OBJECT_KEY = _obj(
    frame=_FRAME,
    position=_METRES,
    rotation=_array(_ANGLE, 3, 3),
    pose={"type": "string", "enum": list(POSES)},
    visible={"type": "boolean"},
)
_OBJECT = _obj(
    id=_ID,
    shape={"type": "string", "enum": list(SHAPES)},
    color={"type": "string", "pattern": r"^#[0-9a-fA-F]{6}$"},
    size=_array(_number("number", 0.000001, 100_000), 3, 3),
    keys=_array(_OBJECT_KEY, 1, 16),
)
_REFERENCE = _obj(role=_string(80), description=_string(2000), tag={"type": "string", "pattern": TAG_PATTERN})
_NOTE = _string(2000, required_text=False)

SHOT_SCHEMA = _obj(
    id=_ID,
    frames=_number("integer", 1, MAX_FRAMES),
    action=_string(2000),
    reveal=_string(2000),
    movement=_string(2000),
    camera=_array(_CAMERA, 1, 16),
    objects=_array(_OBJECT, 1, 32),
)
PLAN_SCHEMA = _obj(
    title=_string(200),
    fps=_number("integer", FPS, FPS),
    aspect_ratio={"type": "string", "enum": list(ASPECT_RATIOS)},
    shots=_array(SHOT_SCHEMA, 1, 48),
    references=_array(_REFERENCE, 0, 32),
    style=_NOTE,
    continuity=_NOTE,
    audio=_NOTE,
    exclusions=_NOTE,
)


def frame_count(seconds: int | float) -> int:
    """Round a requested duration to the nearest frame, rounding a tie up."""
    if type(seconds) not in (int, float) or not 0 < seconds <= MAX_FRAMES / FPS:
        raise ValueError(f"Duration must be positive and at most {MAX_FRAMES / FPS:g} seconds.")
    frames = math.floor(seconds * FPS + 0.5)
    if not frames:
        raise ValueError("Duration must cover at least one frame at 24 fps.")
    return frames


def _shape(value: Any, schema: Schema, path: str) -> None:
    """Check the JSON Schema subset used above before applying scene invariants."""
    kind = schema["type"]
    if kind == "object":
        properties = schema["properties"]
        if type(value) is not dict or value.keys() != properties.keys():
            raise ValueError(f"{path} must have exactly these fields: {', '.join(properties)}.")
        for key, item in properties.items():
            _shape(value[key], item, f"{path}.{key}")
    elif kind == "array":
        if type(value) is not list or not schema["minItems"] <= len(value) <= schema["maxItems"]:
            raise ValueError(f"{path} must be an array of {schema['minItems']} to {schema['maxItems']} items.")
        for index, item in enumerate(value):
            _shape(item, schema["items"], f"{path}[{index}]")
    elif kind in ("integer", "number"):
        types = (int,) if kind == "integer" else (int, float)
        if type(value) not in types or not schema["minimum"] <= value <= schema["maximum"]:
            raise ValueError(f"{path} must be a {kind} from {schema['minimum']} through {schema['maximum']}.")
    elif kind == "string":
        if type(value) is not str:
            raise ValueError(f"{path} must be a string.")
        if "maxLength" in schema and len(value) > schema["maxLength"]:
            raise ValueError(f"{path} must have at most {schema['maxLength']} characters.")
        if "enum" in schema and value not in schema["enum"]:
            raise ValueError(f"{path} must be one of {', '.join(schema['enum'])}.")
        if "pattern" in schema:
            pattern = schema["pattern"]
            match = re.search(pattern, value)
            if not match or (pattern.startswith("^") and match.end() != len(value)):
                raise ValueError(f"{path} does not match the required text format.")
        try:
            value.encode("utf-8")
        except UnicodeEncodeError:
            raise ValueError(f"{path} must be valid UTF-8 text.") from None
    elif kind == "boolean" and type(value) is not bool:
        raise ValueError(f"{path} must be a boolean.")


def _unique(items: list[dict[str, Any]], field: str, path: str) -> None:
    if len(items) != len({item[field] for item in items}):
        raise ValueError(f"{path} must have unique {field} values.")


def _track(keys: list[dict[str, Any]], frames: int, path: str) -> None:
    indices = [key["frame"] for key in keys]
    if indices[0] != 0 or indices[-1] >= frames or indices != sorted(set(indices)):
        raise ValueError(f"{path} frames must start at 0, increase, and stay inside the shot.")


def _check_shot(shot: dict[str, Any], path: str) -> None:
    """Check track timing and geometry after all field types have been checked."""
    frames = shot["frames"]
    _track(shot["camera"], frames, f"{path}.camera")
    for key in shot["camera"]:
        if math.dist(key["eye"], key["target"]) <= 1e-9:
            raise ValueError(f"{path}.camera eye and target must be distinct.")
    _unique(shot["objects"], "id", f"{path}.objects")
    for index, item in enumerate(shot["objects"]):
        _track(item["keys"], frames, f"{path}.objects[{index}].keys")


def validate(plan: Any, *, seconds: int | float | None = None, aspect_ratio: str | None = None) -> dict[str, Any]:
    """Return a complete guide plan or raise ValueError before it can reach the renderer."""
    _shape(plan, PLAN_SCHEMA, "plan")
    _unique(plan["references"], "role", "plan.references")
    _unique(plan["shots"], "id", "plan.shots")
    for index, shot in enumerate(plan["shots"]):
        _check_shot(shot, f"plan.shots[{index}]")
    frames = sum(shot["frames"] for shot in plan["shots"])
    if frames > MAX_FRAMES:
        raise ValueError(f"Plans can cover at most {MAX_FRAMES} frames.")
    if seconds is not None:
        expected = frame_count(seconds)
        if frames != expected:
            raise ValueError(f"The shot frames must add up to {expected} for the requested duration.")
    if aspect_ratio is not None and aspect_ratio != plan["aspect_ratio"]:
        raise ValueError("The plan aspect ratio must match the requested aspect ratio.")
    if len(json.dumps(plan, ensure_ascii=False, separators=(",", ":")).encode("utf-8")) > MAX_PLAN_BYTES:
        raise ValueError("The plan exceeds 4 MiB.")
    return plan


def _pairs(items: list[tuple[str, Any]]) -> dict[str, Any]:
    data = dict(items)
    if len(data) != len(items):
        raise ValueError("Guide JSON contains a duplicate field.")
    return data


def _constant(_: str) -> Any:
    raise ValueError("Guide JSON numbers must be finite.")


def decode(raw: str | bytes) -> Any:
    """Read a bounded UTF-8 JSON value and reject duplicate keys and nonfinite literals."""
    try:
        if isinstance(raw, bytes) and len(raw) <= MAX_PLAN_BYTES:
            raw = raw.decode("utf-8")
        if not isinstance(raw, str) or len(raw) > MAX_PLAN_BYTES or len(raw.encode("utf-8")) > MAX_PLAN_BYTES:
            raise ValueError("Guide JSON exceeds 4 MiB.")
        return json.loads(raw, object_pairs_hook=_pairs, parse_constant=_constant)
    except (UnicodeError, RecursionError, json.JSONDecodeError):
        raise ValueError("Supply valid UTF-8 JSON for the guide.") from None


def loads(raw: str | bytes) -> dict[str, Any]:
    """Read and validate an entire guide plan from its JSON representation."""
    return validate(decode(raw))
