# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Every way Moody makes video, film, animation, and music, as one list the agent looks up and the owner reads.

The list is `approaches.json` beside this module. An entry says what one way
makes (`what`, `good_for`), what a person says that calls for it (`asks`, and
`words`, the further terms a request is matched by, in English and Spanish,
which nothing shows), how it goes (`steps`), what does the work (the `skill`
and its `references`, `tools`, `cutroom` `commands`, and `models`, each a
preset of `generation` or a fal endpoint), and where it comes from (`source`:
`{"creator": "Moody"}`, or a title and a creator, with the link, date,
language, and length of a tutorial). A `draft` entry is shown to the operator
and never offered to the agent. Adding a way is adding an entry: the tests hold
every name in it to the tree.

A request finds an entry four ways, the surest first: its id or name, a link
to the tutorial it comes from in any form YouTube writes one, its creator's
name, and the words of the request. A link no entry comes from is said to be
unknown, with the nearest ways by the rest of what was said, so a video nobody
here has seen is never guessed at.

The operator may switch a way off or weigh it against the others (`Tuning`),
which every reading of the list for the agent takes; the list itself is as
it is in the file.

`admin_view` is the same list for the operator's admin page, beside the models
the generation tools offer, which are read from `generation` and `takes`.
"""

from __future__ import annotations

import json
import math
import re
import unicodedata
from collections.abc import Mapping
from dataclasses import dataclass, field
from functools import lru_cache
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlsplit

from generation import (
    AUDIO_MODELS, AUDIO_SECONDS, IMAGE_MODELS, IMAGE_PRESETS, IMAGE_REFERENCES, IMAGE_RESOLUTIONS, MODEL_NAMES,
    VIDEO_MODELS, VIDEO_PRESETS, VIDEO_REFERENCES,
)
from styles import words
from takes import resolutions_for, seconds_for

DATA = Path(__file__).with_name("approaches.json")
# The groups of the list, in the order they are shown
GROUPS = ("cinema", "animation", "explainers and motion", "edit and social", "3D and engines", "music")
STATUSES = ("live", "draft")
# Who a way that comes from no one else is credited to
OURS = "Moody"
TEXTS = ("id", "name", "what", "good_for", "skill", "added")
LISTS = ("asks", "words", "steps", "tools", "commands", "models")
# The fewest and the most things a person says that an entry gives
ASKS = (3, 6)
ID = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
LINK = re.compile(r"(?:https?://|(?<![\w@./-])(?=(?:[\w-]+\.)?(?:youtube(?:-nocookie)?\.com|youtu\.be)/))[^\s<>\"'`]+", re.IGNORECASE)
YOUTUBE_HOSTS = {"youtube.com", "youtube-nocookie.com", "youtu.be"}
VIDEO_PATHS = ("shorts", "embed", "live", "v")
VIDEO_ID = re.compile(r"[A-Za-z0-9_-]{11}")
# Words a request is made of that say nothing about which way it asks for, in English and in Spanish
SAID_ANYWAY = frozenset(
    "make me my i want need can you please some this that with like it its video one new do get give create "
    "quiero necesito puedes hazme haz hacer crear crea dame un una unos unas el la los las de del al que con para "
    "por como mi mis su sus y o en es esta este algo".split()
)
# The words after which a creator known by one word is taken to be meant
NAMING = r"(?:by|from|channel|canal|de|del)"
# How much a word counts by where an entry has it
WEIGHTS = (("name", 3.0), ("asks", 3.0), ("words", 3.0), ("good_for", 1.5), ("what", 1.0), ("group", 1.0))
# What a phrase of an entry's `words` said outright adds, and the least a request's words come to for an entry to fit
PHRASE = 6.0
FITS = 4.0
# The most entries an answer names beside the one that fits
ALSO = 3
# The way offered first where a request has nothing to go by
STARTERS = ("long-takes-film", "animated-story", "motion-graphics", "vertical-clips", "composed-score")
# The way a plan's route is one of, by the route, and by the route and its intent or operation where those decide
ROUTES: dict[str | tuple[str, str], str] = {
    "clip": "one-take-clip",
    "acted": "long-takes-film",
    "minifilm": "short-shots-film",
    "spot": "commercial",
    "cinematic_guide": "camera-rehearsal",
    "variants": "ad-openings",
    "local_edit": "edit-by-notes",
    "dialogue": "dub-and-lip-sync",
    "explainer": "motion-graphics",
    "animation": "animated-story",
    ("development", "film"): "long-takes-film",
    ("development", "commercial"): "commercial",
    ("development", "series"): "production-from-library",
    ("development", "music_video"): "music-video",
    ("production", "film"): "production-from-library",
    ("production", "commercial"): "commercial",
    ("production", "series"): "production-from-library",
    ("production", "music_video"): "music-video",
    ("audio", "music"): "generated-song",
    ("audio", "sound"): "found-sounds",
    ("specialist", "animate"): "one-take-clip",
    ("specialist", "transition"): "one-take-clip",
    ("specialist", "multimodal_reference"): "one-take-clip",
    ("specialist", "motion_control"): "motion-transfer",
    ("specialist", "lip_sync"): "dub-and-lip-sync",
    ("specialist", "dubbing"): "dub-and-lip-sync",
    ("specialist", "voice_change"): "dub-and-lip-sync",
    ("specialist", "extend"): "change-a-clip",
    ("specialist", "instruction_edit"): "change-a-clip",
    ("specialist", "reframe"): "change-a-clip",
    ("specialist", "upscale"): "change-a-clip",
    ("specialist", "remove_background"): "change-a-clip",
}


@dataclass(frozen=True)
class Tuning:
    """How the operator has the list weighed against a request (`controls.Controls.tuning`).

    `off` are the ways never offered, `weights` what a way's score is
    multiplied by, `fits` the least score at which one is the answer, and
    `also` how many others an answer names beside it. A way weighed at zero is
    found by its name or its tutorial's link, and by no other words.
    """

    off: frozenset[str] = frozenset()
    weights: Mapping[str, float] = field(default_factory=dict)
    fits: float = FITS
    also: int = ALSO


AS_SHIPPED = Tuning()


def checked(data: Any) -> tuple[dict[str, Any], ...]:
    """The entries of the list's file, each held to the shape the module docblock gives.

    Raises:
        ValueError: naming the entry and what is wrong with it.
    """
    entries = data.get("approaches") if isinstance(data, dict) else None
    if not isinstance(entries, list) or not entries:
        raise ValueError("The list of approaches has no entries.")
    seen: set[str] = set()
    for entry in entries:
        where = f"Approach {entry.get('id')!r}" if isinstance(entry, dict) else "An approach"

        def held(truth: object, wrong: str, where: str = where) -> None:
            if not truth:
                raise ValueError(f"{where} {wrong}.")

        held(isinstance(entry, dict), "is not an object")
        for key in TEXTS:
            held(isinstance(entry.get(key), str) and entry[key].strip(), f"needs {key} as text")
        for key in (*LISTS, "references"):
            value = entry.get(key, [] if key == "references" else None)
            held(isinstance(value, list) and all(isinstance(item, str) and item for item in value), f"needs {key} as a list of text")
        held(ID.fullmatch(entry["id"]) and entry["id"] not in seen, "needs an id of its own, in lowercase words joined by hyphens")
        seen.add(entry["id"])
        held(entry.get("group") in GROUPS, f"needs a group of {', '.join(GROUPS)}")
        held(entry.get("status") in STATUSES, "is live or draft")
        held(ASKS[0] <= len(entry["asks"]) <= ASKS[1], f"gives {ASKS[0]} to {ASKS[1]} things a person says")
        held(entry["steps"], "needs steps")
        source = entry.get("source")
        held(isinstance(source, dict) and isinstance(source.get("creator"), str) and source["creator"], "needs a source with a creator")
        held(source["creator"] == OURS or source.get("title"), "needs its source's title")
        for key in ("url", "channel"):
            held(source.get(key) is None or str(source[key]).startswith("https://"), f"needs its source's {key} to be https")
    return tuple(entries)


@lru_cache(maxsize=1)
def approaches() -> tuple[dict[str, Any], ...]:
    """Every entry of the bundled list, drafts among them, read and checked once."""
    return checked(json.loads(DATA.read_text(encoding="utf-8")))


def offered(tuned: Tuning = AS_SHIPPED) -> tuple[dict[str, Any], ...]:
    """The entries the agent is offered: the live ones the operator has not switched off."""
    return tuple(entry for entry in approaches() if entry["status"] == "live" and entry["id"] not in tuned.off)


def fold(text: str) -> str:
    """A text in lowercase without accents, `&` said as `and`, its spaces single."""
    plain = unicodedata.normalize("NFKD", str(text).replace("&", " and "))
    return " ".join("".join(mark for mark in plain if not unicodedata.combining(mark)).lower().split())


def terms(text: str) -> list[str]:
    """The words of a text that tell one way from another."""
    return [word for word in words(fold(text)) if word not in SAID_ANYWAY]


def link_parts(url: str) -> tuple[str, str, str]:
    """A link's host without `www.`, `m.`, or `music.`, its path without a closing slash, and its query.

    All three are empty for a link that cannot be read as an address, so it leads to no entry.
    """
    try:
        parts = urlsplit(url if "://" in url else "https://" + url)
    except ValueError:
        return "", "", ""
    host = re.sub(r"^(?:www|m|music)\.", "", (parts.hostname or "").lower())
    return host, parts.path.rstrip("/"), parts.query


def video_id(url: str) -> str | None:
    """The id of the video a YouTube link is to, in any form YouTube writes one, or nothing."""
    host, path, query = link_parts(url)
    if host not in YOUTUBE_HOSTS:
        return None
    steps = path.strip("/").split("/")
    if host == "youtu.be":
        found = steps[0]
    elif steps[0] == "watch":
        found = next(iter(parse_qs(query).get("v", [])), "")
    else:
        found = steps[1] if len(steps) > 1 and steps[0] in VIDEO_PATHS else ""
    return found if VIDEO_ID.fullmatch(found) else None


def channel_handle(url: str) -> str | None:
    """The handle of the channel a YouTube link is to, lowercase with its `@`, or nothing."""
    host, path, _ = link_parts(url)
    first = path.strip("/").split("/")[0]
    return first.lower() if host == "youtube.com" and first.startswith("@") else None


def links(text: str) -> list[str]:
    """The links a text holds, without the punctuation a sentence closes them with."""
    return [found.rstrip(".,;:!?)]}>") for found in LINK.findall(str(text))]


def linked(url: str, tuned: Tuning = AS_SHIPPED) -> list[dict[str, Any]]:
    """The entries a link leads to: its tutorial's video, its creator's channel, or the very page of a source."""
    video, handle = video_id(url), channel_handle(url)
    found = []
    for entry in offered(tuned):
        source = entry["source"]
        page = source.get("url")
        if (
            video and page and video_id(page) == video
            or handle and source.get("channel") and channel_handle(source["channel"]) == handle
            or page and link_parts(page) == link_parts(url)
        ):
            found.append(entry)
    return found


def names_creator(entry: dict[str, Any], text: str) -> bool:
    """Whether a text names who an entry comes from, by name or by the channel's handle.

    A name of one word can be an ordinary word, so it counts only written as
    the creator writes it, after a word that introduces a name, or alone.
    """
    source = entry["source"]
    creator = source["creator"]
    if creator == OURS:
        return False
    said = fold(text)
    handle = channel_handle(source["channel"]) if source.get("channel") else None
    if handle and re.search(rf"(?<![\w-]){re.escape(handle.lstrip('@'))}(?![\w-])", said):
        return True
    name = fold(creator.split(" and ")[0] if creator.endswith(" and contributors") else creator)
    bounded = rf"(?<!\w){re.escape(name)}(?!\w)"
    if " " in name:
        return re.search(bounded, said) is not None
    return (
        said == name
        or re.search(rf"(?<!\w){re.escape(creator)}(?!\w)", str(text)) is not None
        or re.search(rf"(?<!\w){NAMING} {bounded}", said) is not None
    )


@lru_cache(maxsize=1)
def index() -> tuple[dict[str, dict[str, float]], dict[str, float]]:
    """Each offered entry's words with the weight of where they are found, and each word's rarity across the list."""
    found: dict[str, dict[str, float]] = {}
    seen: dict[str, int] = {}
    for entry in offered():
        mine = found.setdefault(entry["id"], {})
        for key, weight in WEIGHTS:
            value = entry[key]
            for word in terms(" ".join(value) if isinstance(value, list) else value):
                mine[word] = max(mine.get(word, 0.0), weight)
        for word in mine:
            seen[word] = seen.get(word, 0) + 1
    return found, {word: math.log(1 + len(found) / count) for word, count in seen.items()}


def ranked(request: str, tuned: Tuning = AS_SHIPPED) -> list[tuple[float, dict[str, Any]]]:
    """The offered entries a request's words reach, each with its score, best first and in the list's order among equals.

    A score is what its words come to, times the operator's weight of the way.
    """
    weights, rarity = index()
    said = f" {' '.join(words(fold(request)))} "
    wanted = set(terms(request))
    scored = []
    for entry in offered(tuned):
        mine = weights[entry["id"]]
        points = sum(mine.get(word, 0.0) * rarity.get(word, 0.0) for word in wanted)
        points += PHRASE * sum(
            1 for phrase in entry["words"] if len(run := words(fold(phrase))) > 1 and f" {' '.join(run)} " in said
        )
        points *= tuned.weights.get(entry["id"], 1.0)
        if points > 0:
            scored.append((points, entry))
    return sorted(scored, key=lambda pair: -pair[0])


def brief(entry: dict[str, Any]) -> dict[str, str]:
    """An entry in one line: its id, its name, and what it makes."""
    return {key: entry[key] for key in ("id", "name", "what")}


def shown(entry: dict[str, Any]) -> dict[str, Any]:
    """An entry as it is read: all of it but the terms it is matched by."""
    return {key: value for key, value in entry.items() if key != "words"}


def catalog(tuned: Tuning = AS_SHIPPED) -> dict[str, dict[str, str]]:
    """Every offered way, briefly: by group, each id with what it makes."""
    return {group: {entry["id"]: entry["what"] for entry in offered(tuned) if entry["group"] == group} for group in GROUPS}


def nearest(request: str, tuned: Tuning = AS_SHIPPED) -> list[dict[str, str]]:
    """The ways closest to what a request says, or one to start with from each kind of work where it says nothing to go by."""
    close = [entry for _, entry in ranked(request, tuned)[:tuned.also]]
    return [brief(entry) for entry in close or (found for found in offered(tuned) if found["id"] in STARTERS)]


def answer(request: str, tuned: Tuning = AS_SHIPPED) -> dict[str, Any]:
    """What the list says to a request: an id, a name, a creator, a tutorial's link, or a person's own words.

    Returns `approach`, the entry that fits, with `also` naming others near
    it; `matches` where a creator or a link is behind several ways; `not_ours`
    with `closest` for a link no way comes from; and `none` with `closest`
    where nothing fits.
    """
    request = " ".join(str(request).split())
    exact = [entry for entry in offered(tuned) if fold(request) in (entry["id"], fold(entry["name"]))]
    if exact:
        return {"approach": shown(exact[0])}
    pasted = links(request)
    rest = LINK.sub(" ", request)
    found = [entry for url in pasted for entry in linked(url, tuned)] or [
        entry for entry in offered(tuned) if names_creator(entry, rest)
    ]
    if found:
        found = list({entry["id"]: entry for entry in found}.values())
        if len(found) > 1:
            order = [entry["id"] for _, entry in ranked(rest, tuned)]
            found.sort(key=lambda entry: order.index(entry["id"]) if entry["id"] in order else len(order))
            return {"matches": [brief(entry) for entry in found], "instruction": "Call again with the id that fits."}
        return {"approach": shown(found[0])}
    if pasted:
        return {
            "not_ours": "No way here comes from that link.",
            "instruction": "Say so plainly. Do not guess what it shows. Offer the closest ways, or ask what in it they like.",
            "closest": nearest(rest, tuned),
        }
    scored = ranked(request, tuned)
    if scored and scored[0][0] >= tuned.fits:
        best = shown(scored[0][1])
        return {"approach": best, "also": [brief(entry) for _, entry in scored[1 : 1 + tuned.also]]}
    return {"none": "No way here is named by that.", "closest": nearest(request, tuned)}


def for_plan(intent: str, route: str, operation: str | None = None, tuned: Tuning = AS_SHIPPED) -> dict[str, str] | None:
    """The way a media plan's route is one of, as its id, name, and skill, or nothing for a route that makes none or one switched off."""
    found = ROUTES.get((route, operation or intent)) or ROUTES.get((route, intent)) or ROUTES.get(route)
    entry = next((entry for entry in offered(tuned) if entry["id"] == found), None)
    return {key: entry[key] for key in ("id", "name", "skill")} if entry else None


def model_table() -> dict[str, list[dict[str, Any]]]:
    """The video, picture, and sound models the generation tools offer by name.

    Each row has the name a call says, the maker's name for the model where
    `generation` has one, its endpoints, the shortest and longest it makes in
    seconds, its resolutions, whether what it makes has sound, and how many
    reference files it takes: a number where Moody holds one, else whether it
    takes any.
    """

    def row(name: str, endpoints: tuple[str, ...], **facts: Any) -> dict[str, Any]:
        return {
            "name": name, "title": MODEL_NAMES.get(endpoints[0]), "endpoints": list(dict.fromkeys(endpoints)),
            "seconds": None, "resolutions": [], "sound": False, "references": 0, **facts,
        }

    def video(name: str, endpoints: tuple[str, ...], references: int | bool) -> dict[str, Any]:
        return row(name, endpoints, seconds=list(seconds_for(name)), resolutions=list(resolutions_for(name)),
                   sound=True, references=references)

    return {
        "video": [
            *(video(name, pair, VIDEO_REFERENCES) for name, pair in VIDEO_MODELS.items()),
            *(video(name, (preset.plain, preset.referenced), True) for name, preset in VIDEO_PRESETS.items()),
        ],
        "image": [
            *(row(name, pair, resolutions=list(IMAGE_RESOLUTIONS) if name == "best" else [], references=IMAGE_REFERENCES[name])
              for name, pair in IMAGE_MODELS.items()),
            *(row(name, (preset.plain, preset.referenced), resolutions=list(IMAGE_RESOLUTIONS), references=True)
              for name, preset in IMAGE_PRESETS.items()),
        ],
        "audio": [
            row(name, (endpoint,), seconds=list(AUDIO_SECONDS[name]) if name in AUDIO_SECONDS else None, sound=True)
            for name, endpoint in AUDIO_MODELS.items()
        ],
    }


def admin_view() -> dict[str, Any]:
    """What the operator's admin page reads: the groups, every entry with its drafts, and the models."""
    return {"groups": list(GROUPS), "approaches": [shown(entry) for entry in approaches()], "models": model_table()}
