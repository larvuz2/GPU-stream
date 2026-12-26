# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""What was sent to fal for a generated file: the record of one run, and the record as its owner's page reads it.

Every run of a model on fal from a tool goes through `Agent.submitted`, which
builds a record here from the run's final input, the arguments after every
preset default and label were applied, stores it in `generation_inputs`, and
puts the row's id on each file the call keeps or previews (`made_with` on the
media item). The page asks for a record by that id (`Sessions.made_with`) and
draws the references, the frames, the prompt as sent, and the settings.

A record never holds a link. The input names its files by URLs signed for an
hour, which would let anyone who read the record read the file, so the agent
registers each URL it signs with what it stands for (`signed`: a library
entry's file by its entry and path, or a machine file by its name and the
picture made of it before it was removed), and `record` puts that identity in
the URL's place. Any other URL is reduced to its host and file name, since its
query or path can carry another service's signature, and a `data:` URI to its
size; a URL inside a longer text is reduced the same way. The links the page
needs are signed when it reads the record (`shown`), as every reading of a
project signs its files.

A record keeps the prompt the agent wrote (`prompt`) and the prompt fal
received (`sent_prompt`) where the two differ: a reference's tag becomes its
place among its kind (`Image 1`, `@Image1`) and a line naming each is added
(`Agent.labeled`). Each reference carries the label the model was given in the
plain form (`Image 1`), which the page matches both forms of the sent prompt
to. The common settings are kept by name (`SETTINGS`), the rest of the input
as name and value pairs (`other`). A record is bounded (`TEXT_CHARACTERS`,
`OTHER_PAIRS`, `RECORD_BYTES`), cut with an ellipsis and marked `cut` where a
bound took something, and has the account's secrets redacted before it is
stored.
"""

from __future__ import annotations

import json
import re
from typing import Any, Callable
from urllib.parse import unquote, urlsplit

import media_models
from generation import (
    ASPECT_FIELDS,
    COUNT_FIELDS,
    IMAGE_MODELS,
    IMAGE_PRESETS,
    INSTRUMENTAL_FIELDS,
    MODEL_NAMES,
    PROMPT_FIELDS,
    SOUND_TRACK_FIELDS,
    STYLE_FIELDS,
    VIDEO_MODELS,
    VIDEO_PRESETS,
    preset_named,
    video_preset,
)

# The shape of a record, which a reader checks before it trusts the rest
VERSION = 1
# The most characters of a prompt, of the prompt as sent, and of a setting's text such as lyrics
TEXT_CHARACTERS = 8000
# The most references a record names: Happy Wan takes up to 70, with room for the frames
REFERENCES = 80
# The most pairs of `other`, characters of a pair's name, and characters of its value as JSON
OTHER_PAIRS = 40
NAME_CHARACTERS = 64
VALUE_CHARACTERS = 500
# The most characters of a file's name or a host where a URL is reduced to them
FILE_NAME_CHARACTERS = 120
# A URL's last segment that reads as a file's name: it ends in a short extension
FILE_NAME = re.compile(r"\.[A-Za-z0-9]{1,5}$")
# The most bytes of a whole record as JSON; the table holds it to twice this (`generation_inputs`)
RECORD_BYTES = 16384
CUT = "…"
# The common settings by the name a record gives them, each with the input fields that carry it, the first present
# taken; the sound track is a switch only, since a field of that name may take a file
SETTINGS: dict[str, tuple[str, ...]] = {
    "aspect_ratio": ASPECT_FIELDS,
    "resolution": ("resolution",),
    "duration": ("duration", "duration_seconds", "seconds"),
    "audio": SOUND_TRACK_FIELDS,
    "count": COUNT_FIELDS,
    "seed": ("seed",),
    "voice": ("voice",),
    "style": STYLE_FIELDS,
    "lyrics": ("lyrics",),
    "instrumental": INSTRUMENTAL_FIELDS,
}
SWITCHES = frozenset({"audio", "instrumental"})
# A URL or a `data:` URI inside a text, reduced where it stands
ADDRESS = re.compile(r"(?:https?://|data:)[^\s\"'<>`]+", re.IGNORECASE)
# The fields that name a frame of a clip, by a word of their name
FIRST_FRAME = re.compile(r"(^|_)(start|first|init)(_|$)")
LAST_FRAME = re.compile(r"(^|_)(end|last|tail)(_|$)")
MASK = re.compile(r"(^|_)mask(_|$)")
# The single file fields that are the source a call works on: the clip a shot is made again from, a sound to separate
SOURCE_FIELDS = frozenset({"video_url", "audio_url"})
# The tools whose references the prompt names by their place among their kind (`Agent.labeled`)
PLACED_TOOLS = frozenset({"generate_image", "generate_video", "generate_audio", "shot_redo", "audio_stems"})
# How a file the page has no other name for is labeled, by its role and kind
ROLE_LABELS = {"first_frame": "First frame", "last_frame": "Last frame", "mask": "Mask"}
SOURCE_LABELS = {"video": "Clip", "audio": "Sound", "image": "Picture"}
# Input fields a record leaves out: a provider's private id of a result it can finish (`Agent.tool_finish_draft`)
PRIVATE_FIELDS = frozenset({"draft_id"})
# The presets of each tool that has them, by every endpoint each runs, the first named where two run one (the video
# `draft` runs `standard`'s, and is told by its own switch): what a call that named no model ran on, its tool's default
PRESETS: dict[str, dict[str, str]] = {
    "generate_image": {
        **{endpoint: name for name, pair in reversed(IMAGE_MODELS.items()) for endpoint in pair},
        **{endpoint: name for name, preset in reversed(IMAGE_PRESETS.items()) for endpoint in (preset.plain, preset.referenced)},
    },
    "generate_video": {
        **{endpoint: name for name, pair in reversed(VIDEO_MODELS.items()) for endpoint in pair},
        **{endpoint: name for name, preset in reversed(VIDEO_PRESETS.items()) for endpoint in (preset.plain, preset.referenced)},
    },
}
# The makers' names of the models the tools choose between, by every endpoint each runs: without references and with
MAKERS = {
    **MODEL_NAMES,
    **{edit: MODEL_NAMES[plain] for plain, edit in (*IMAGE_MODELS.values(), *VIDEO_MODELS.values()) if plain in MODEL_NAMES},
    **{preset.referenced: MODEL_NAMES[preset.plain] for preset in (*IMAGE_PRESETS.values(), *VIDEO_PRESETS.values()) if preset.plain in MODEL_NAMES},
}


def record(
    tool: str,
    endpoint: str,
    arguments: dict[str, Any],
    given: dict[str, Any],
    signed: dict[str, dict[str, Any]],
    catalog_name: str | None = None,
    category: str | None = None,
    redact: Callable[[str], str] | None = None,
) -> dict[str, Any]:
    """The record of one run on fal: what was sent, with every file named by its identity and never by a link.

    `arguments` is the final input fal is sent; `given` is what the agent
    gave its tool, whose `prompt` is the agent's own and whose `model` names
    a preset where it was one. `signed` is each URL the call signed with what
    it stands for (module docblock). `catalog_name` and `category` are the
    endpoint's from fal's catalog where they are known; a model the tools
    choose between is named by its maker (`MAKERS`). `redact` takes the
    account's secrets out of every text (`Turn.redact`), and the record is
    then held to its bounds (`bounded`).
    """
    references: list[dict[str, Any]] = []
    frames: dict[str, int] = {}
    places: dict[str, int] = {}
    settings: dict[str, Any] = {}
    taken: set[str] = set()
    arguments = {name: value for name, value in arguments.items() if name not in PRIVATE_FIELDS}
    prompt_field = next((name for name in PROMPT_FIELDS if isinstance(arguments.get(name), str)), None)
    if prompt_field:
        taken.add(prompt_field)
    for name, value in arguments.items():
        files = file_values(value)
        if files is None or name in taken:
            continue
        taken.add(name)
        for one in files:
            reference = referenced(tool, name, one, signed, category, places)
            if len(references) < REFERENCES:
                if reference["role"] in ("first_frame", "last_frame"):
                    frames.setdefault(reference["role"].split("_")[0], len(references))
                references.append(reference)
    for setting, fields in SETTINGS.items():
        field = next((name for name in fields if name in arguments and name not in taken and is_setting(setting, arguments[name])), None)
        if field is not None:
            taken.add(field)
            settings[setting] = scrubbed(arguments[field], signed)
    other = [[scrubbed(name, signed)[:NAME_CHARACTERS], valued(scrubbed(value, signed))] for name, value in arguments.items() if name not in taken]
    sent = scrubbed(arguments[prompt_field], signed) if prompt_field else None
    own = given.get("prompt")
    prompt = scrubbed(own, signed) if isinstance(own, str) else sent
    made: dict[str, Any] = {
        "v": VERSION,
        "tool": tool,
        "call": category or call_of(tool, endpoint, given, references),
        "endpoint": endpoint,
        "model": MAKERS.get(endpoint) or catalog_name or media_models.name_of(endpoint),
    }
    presets = PRESETS.get(tool, {})
    preset = given.get("model")
    if preset is None or preset == "cinematic":
        # Two presets run one Kling endpoint, told apart by the resolution sent
        ran = video_preset(endpoint, arguments.get("resolution")) if tool == "generate_video" else None
        preset = next((name for name, one in VIDEO_PRESETS.items() if one is ran), None) or presets.get(endpoint)
    elif isinstance(preset, str):
        preset = preset_named(preset)
    if isinstance(preset, str) and preset in presets.values():
        made["preset"] = preset
    if prompt is not None:
        made["prompt"] = prompt
    if sent is not None and sent != prompt:
        made["sent_prompt"] = sent
    made["references"] = references
    if frames:
        made["frames"] = frames
    made["settings"] = settings
    made["other"] = other[:OTHER_PAIRS]
    made["cut"] = len(other) > OTHER_PAIRS or len(references) < sum(len(file_values(value) or ()) for value in arguments.values())
    if redact is not None:
        made = redacted(made, redact)
    return bounded(made)


def file_values(value: Any) -> list[str] | None:
    """The files a top-level input field holds, as its URLs, where it holds files and nothing else; nothing otherwise."""
    if isinstance(value, str):
        return [value] if is_address(value) else None
    if isinstance(value, list) and value and all(isinstance(one, str) and is_address(one) for one in value):
        return list(value)
    return None


def is_address(text: str) -> bool:
    """Whether a text is a URL or a `data:` URI, whole."""
    return ADDRESS.fullmatch(text.strip()) is not None


def is_setting(setting: str, value: Any) -> bool:
    """Whether an input's value is one of the common settings: a switch for a switch, a short scalar for the rest."""
    if setting in SWITCHES:
        return isinstance(value, bool)
    if isinstance(value, bool) or value is None:
        return False
    return isinstance(value, (int, float)) or (isinstance(value, str) and not is_address(value))


def referenced(
    tool: str, field: str, url: str, signed: dict[str, dict[str, Any]], category: str | None, places: dict[str, int]
) -> dict[str, Any]:
    """One file of the input as a record names it: its role, its label, and its identity in place of its URL.

    A URL the call signed is the library entry's file or the machine file it
    stands for (`signed`); any other is its host and file name, and a `data:`
    URI its size (`outside`). A reference of the generic lists is labeled
    by its place among its kind, as the prompt names it (`Agent.labeled`),
    for the tools that number them, and `places` counts each kind's. So is
    a library file such a tool sent in a field of one file, a frame or a
    clip to work on, since its prompt numbers every library file it sends
    whatever field the endpoint takes it in (`endpoint_input`); the field
    still gives its role.
    """
    identity = signed.get(url)
    found = dict(identity) if identity else outside(url)
    kind = found.get("kind", "url")
    role = role_of(field, category)
    if role == "reference" and field in SOURCE_FIELDS:
        role = "source"
    if role == "reference" and tool not in PLACED_TOOLS:
        role = "input"
    placed = role == "reference" or (tool in PLACED_TOOLS and found.get("source") == "library")
    if placed and kind in ("image", "video", "audio"):
        places[kind] = places.get(kind, 0) + 1
        label = f"{kind.capitalize()} {places[kind]}"
    elif role == "reference":
        label = field
    elif role in ROLE_LABELS:
        label = ROLE_LABELS[role]
    elif role == "source":
        label = SOURCE_LABELS.get(kind, field)
    else:
        label = field
    return {"role": role, "label": label, "field": field, **found}


def role_of(field: str, category: str | None) -> str:
    """What a file field is to its call, by its name: a frame, a mask, or a reference (`record`'s roles)."""
    if LAST_FRAME.search(field):
        return "last_frame"
    if FIRST_FRAME.search(field) or (field == "image_url" and category == "image-to-video"):
        return "first_frame"
    if MASK.search(field):
        return "mask"
    return "reference"


def outside(url: str) -> dict[str, Any]:
    """A URL the call did not sign, as a record names it: `{kind: url, host, name}`, or `{kind: inline, bytes}` for a `data:` URI.

    The query and the rest of the path are dropped, since they can carry
    another service's signature, and so is a last segment that does not read
    as a file's name (`FILE_NAME`): a hook's address ends in its secret.
    """
    text = url.strip()
    if text[:5].lower() == "data:":
        head, _, payload = text.partition(",")
        size = len(payload) * 3 // 4 if head.lower().endswith(";base64") else len(unquote(payload))
        return {"kind": "inline", "bytes": size}
    parts = urlsplit(text)
    name = unquote(parts.path.rstrip("/").rsplit("/", 1)[-1])
    if not FILE_NAME.search(name):
        name = ""
    return {"kind": "url", "host": (parts.hostname or "")[:FILE_NAME_CHARACTERS], "name": name[:FILE_NAME_CHARACTERS]}


def said(url: str, signed: dict[str, dict[str, Any]]) -> str:
    """A URL inside a text as the record writes it: what it stands for, its host and file name, or a `data:` URI's size."""
    identity = signed.get(url)
    if identity:
        return str(identity.get("tag") or identity.get("name") or identity.get("kind") or "file")
    found = outside(url)
    if found["kind"] == "inline":
        return f"(inline data, {found['bytes']} bytes)"
    return "/".join(part for part in (found["host"], found["name"]) if part) or "(address)"


def scrubbed(value: Any, signed: dict[str, dict[str, Any]]) -> Any:
    """A value of the input with every URL and `data:` URI in it, at any depth and inside any text or key, reduced (`said`)."""
    if isinstance(value, str):
        return ADDRESS.sub(lambda found: said(found.group(0), signed), value)
    if isinstance(value, list):
        return [scrubbed(one, signed) for one in value]
    if isinstance(value, dict):
        return {scrubbed(str(key), signed): scrubbed(one, signed) for key, one in value.items()}
    return value


def valued(value: Any) -> str:
    """A value of `other` as JSON text, at most `VALUE_CHARACTERS`, cut with an ellipsis."""
    text = json.dumps(value, ensure_ascii=False, default=str)
    return text if len(text) <= VALUE_CHARACTERS else text[: VALUE_CHARACTERS - 1] + CUT


def call_of(tool: str, endpoint: str, given: dict[str, Any], references: list[dict[str, Any]]) -> str:
    """The kind of call a run was where fal's catalog did not say: by the endpoint's id, else by the tool and its references."""
    for part in reversed(endpoint.split("/")):
        if re.fullmatch(r"[a-z]+-to-[a-z]+", part):
            return part
        if part == "edit":
            return "image-to-image"
    with_files = any(one["role"] != "input" for one in references)
    if tool == "generate_image":
        return "image-to-image" if with_files else "text-to-image"
    if tool == "generate_video":
        return "reference-to-video" if with_files else "text-to-video"
    if tool == "generate_audio":
        return "text-to-speech" if given.get("kind") == "speech" else "text-to-audio"
    if tool == "audio_stems":
        return "separate"
    return "other"


def redacted(value: Any, redact: Callable[[str], str]) -> Any:
    """A record with every text in it redacted, keys included."""
    if isinstance(value, str):
        return redact(value)
    if isinstance(value, list):
        return [redacted(one, redact) for one in value]
    if isinstance(value, dict):
        return {redact(key): redacted(one, redact) for key, one in value.items()}
    return value


def cut_text(text: str, most: int) -> str:
    """A text held to `most` characters, ending with an ellipsis where it was cut."""
    return text if len(text) <= most else text[: most - 1] + CUT


def size_of(made: dict[str, Any]) -> int:
    """A record's size as JSON in UTF-8, which the table's bound is held against."""
    return len(json.dumps(made, ensure_ascii=False).encode())


def bounded(made: dict[str, Any]) -> dict[str, Any]:
    """A record held to its bounds, marked `cut` where any took something.

    Each text is held to `TEXT_CHARACTERS`, then the whole record to
    `RECORD_BYTES`: the other inputs are shortened and then dropped, the
    texts halved down to a few hundred characters, and the references
    thinned to the first few, in that order, each only while the record is
    still over.
    """
    made = dict(made)
    cut = bool(made.get("cut"))
    texts = [("prompt", None), ("sent_prompt", None), *((setting, "settings") for setting in made.get("settings", {}))]

    def hold(most: int) -> None:
        nonlocal cut
        for key, under in texts:
            holder = made[under] if under else made
            value = holder.get(key)
            if isinstance(value, str) and len(value) > most:
                holder[key], cut = cut_text(value, most), True

    made["settings"] = dict(made.get("settings", {}))
    hold(TEXT_CHARACTERS)
    if size_of(made) > RECORD_BYTES:
        made["other"] = [[name, cut_text(value, 80)] for name, value in made.get("other", [])]
        cut = True
    if size_of(made) > RECORD_BYTES:
        made["other"] = []
    most = TEXT_CHARACTERS
    while size_of(made) > RECORD_BYTES and most > 250:
        most //= 2
        hold(most)
    if size_of(made) > RECORD_BYTES:
        made["references"] = made.get("references", [])[:8]
        made["frames"] = {key: place for key, place in made.get("frames", {}).items() if place < 8}
        if not made["frames"]:
            made.pop("frames")
    made["cut"] = cut or size_of(made) > RECORD_BYTES
    return made


def shown(made: dict[str, Any], links: dict[str, str]) -> dict[str, Any]:
    """A record as its owner's page reads it: every reference without its paths, and with links signed for this reading.

    `links` are the links signed for the reading by path in the bucket
    (`Sessions.made_with`), each only for a path under the record's own
    project. A library file gets its link as `url`, to play or enlarge in
    the page's own view, and its picture's as `thumb_url`, an image with no
    picture of its own standing for itself; a machine file, which was
    removed once fal answered, has only its picture. A reference with
    neither is `gone`: its entry's file was replaced or removed, or a machine
    file had no picture. A URL from outside and inline data are text and
    have neither. A preset is named as it is called now (`preset_named`),
    whatever the record was kept under.
    """
    references = []
    for reference in made.get("references", []):
        one = {key: value for key, value in reference.items() if key not in ("path", "thumb")}
        source = reference.get("source")
        if source in ("library", "machine"):
            url = links.get(reference.get("path") or "") if source == "library" else None
            thumb = links.get(reference.get("thumb") or "") or (url if reference.get("kind") == "image" else None)
            if url:
                one["url"] = url
            if thumb:
                one["thumb_url"] = thumb
            if not url and not thumb:
                one["gone"] = True
        references.append(one)
    preset = made.get("preset")
    named = {"preset": preset_named(preset)} if isinstance(preset, str) else {}
    return {**made, **named, "references": references}


def paths_of(made: dict[str, Any]) -> list[str]:
    """Every path in the bucket a record's references name, files and pictures, to sign for a reading."""
    return [
        path
        for reference in made.get("references", [])
        if isinstance(reference, dict)
        for path in (reference.get("path"), reference.get("thumb"))
        if isinstance(path, str) and path
    ]
