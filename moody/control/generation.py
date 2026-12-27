# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Image, video, and sound generation on fal.ai, through its queue API.

A generation takes from seconds (an image) to minutes (a video), longer than an
HTTP request should be held open, so each one is submitted to fal's queue and
polled: `POST https://queue.fal.run/<model>` answers at once with the request's
`status_url` and `response_url`, which are followed as given, since fal builds
them from the model's owner and app without the endpoint's subpath. A request
fal reports failed is `COMPLETED` with an `error`.

The models, each checked against its schema on fal
(`fal.ai/api/openapi/queue/openapi.json?endpoint_id=<id>`), are a short choice
the agent makes per call:

- Images (`IMAGE_MODELS`): `nano-banana-2`, Google's Nano Banana 2
  (`fal-ai/nano-banana-2`, its `/edit` with up to 14 reference images), the
  default (`DEFAULT_IMAGE_MODEL`); `best`, Google's Nano Banana Pro, from a
  prompt (`fal-ai/nano-banana-pro`) or guided by up to 14 reference images
  (its `/edit`); `quick`, Meta's Muse Image 2 (`meta/muse-image-2`, its `/edit`
  with references), a picture in about ten seconds, which takes up to 10
  references and any aspect ratio from 1:4 to 4:1, at a size of its own. An
  `auto` aspect ratio is left out of a quick call, since its field takes only
  a ratio and the model chooses the frame where none is sent. Its older name,
  `cheap`, which the conversations and records of earlier projects hold, is
  read as `quick` (`PRESET_ALIASES`) and never offered. ByteDance's Seedream
  5.5 (`SEEDREAM`) is an endpoint like any other, called by its id, and named
  by its maker in the records of the pictures it made.
- Video (`VIDEO_MODELS`): `standard`, ByteDance's Seedance 2.5, from words
  alone (its `us/text-to-video`, the words-only endpoint fal lists and
  prices) or guided by up to 30 references (its `reference-to-video`);
  `fast`, its Flash variant, 480p or 720p, the same two ways; `draft`, Seedance 2.5's own 480p preview (`draft: true`), since
  fal has no separate draft endpoint. Each preset runs the endpoint of the
  pair that fits the call, as an image preset does: the reference endpoints
  take no call without a reference (fal's body validation requires one,
  which their schemas do not show), and the words-only ones have no field
  for one.

- Sound (`AUDIO_MODELS`), by what is made (`AUDIO_KINDS`), and two more for
  music that is chosen by name. `loop` is Stable Audio 3
  (`fal-ai/stable-audio-3/medium/text-to-audio`): one instrument or a short
  piece that holds the tempo and the solo it was asked for, up to 380 seconds,
  the raw matter a beat is cut from. `song` is Mureka v9.5: a whole record,
  sung from lyrics by a man's or a woman's voice
  (`mureka/v9.5/generate/song`), or with no singing (`SONG_INSTRUMENTAL`),
  its length its own. `music` is MiniMax Music 3
  (`minimax/music-3`): a song from a description and lyrics, up to five
  minutes; it requires lyrics, so an instrumental is asked for with a lyric
  sheet that is one `[instrumental]` tag. `sound` is ElevenLabs Sound Effects
  v3: an effect from a description of at most 450 characters, half a second
  to thirty, its length chosen by the model where none is given. `speech` is
  Google's Gemini 3.8 Flash TTS: the words as written, in one of thirty
  voices, with a line of direction for the delivery (tone, pace, accent) that
  is not spoken. Each call makes one file, so several takes are several
  calls (`audio_arguments`, one per take).

- Presets that are endpoints of fal's catalog (`CatalogPreset`,
  `IMAGE_PRESETS`, `VIDEO_PRESETS`), run on the same path as any endpoint
  id (`endpoint_input`, below), with only what Moody sets beyond the
  endpoint's own defaults kept here: `storyboard`, Google's Nano Banana 3
  (`google/nano-banana-3`, its `/edit` with references), at 2K where its
  own default is 1K; `kling-draft`, the default video model
  (`DEFAULT_VIDEO_MODEL`), and `kling`, both Kling 4.5 (`KLING`, or
  `KLING_WORDS` from words alone), takes of 3 to 43 seconds from up to 9
  reference images, always with sound, the first at 480p (its draft mode,
  whose `draft_id` `KLING_FINISH` makes into 1080p) and the second at 1080p;
  `happy-wan`, Alibaba's Happy Wan reference-to-video
  (`alibaba/happy-wan/reference-to-video`), or its text-to-video from words
  alone, which the reference endpoint refuses: takes of 2 to 45 seconds from
  up to 50 reference images, 10 reference videos, and 10 reference sounds (a
  cast's voices), at 720p where its own default is the dearest 1080p, with
  its own sound track unless `audio` is false; `long`, Meta's Muse Video 2
  (`meta/muse-video-2/reference-to-video`), or its text-to-video from words
  alone: takes of 4 to 30 seconds at 720p from up to 20 reference images and 5
  reference sounds, no reference video, always with sound, which the endpoint
  has no switch for; `h3-max`, MiniMax's H3 Max
  (`minimax/h3-max/image-to-video`), or its text-to-video from words alone: a
  glimpse of up to 15 seconds that opens on its one picture and keeps that
  picture's shape, at 480p where its own default is 768p, and back within
  seconds, which is what a free account's video is made with (`free.py`).

Kling's reference endpoint opens every film on a board of its reference
pictures side by side, which no prompt prevents, so a call of it is sent with
that time at its front (`board.led`, in `Fal.submit`, the one place a
submission leaves) and the finished film is cut there (`board.trimmed`).
Everything else (records, prompts, lengths, cards) stays in the film's own
time; only what is charged counts the board's seconds (`boarded`).

Every image and video model names its references in the prompt by position,
in the order their URLs are given: `@Image1`, `@Image2`, `@Video1`
(`REFERENCE_NAMES`), or in the form an endpoint's own documentation writes
them, which its preset's entry holds (`CatalogPreset.names`, `names_for`):
Happy Wan's schema addresses `Image 1`, `Video 1`, and `Audio 1`, and the
storyboard's names them the same way, plain words being what a model reads
where its documentation names no form.

The limits a schema states (the most references of a kind, a length's
bounds) are held by the schema (`endpoint_input`, `checked`); a preset
repeats the kinds and counts it takes (`CatalogPreset.most`) and those only
its documentation states (how long each reference video or sound may be, and
all of them together, and how large, `CatalogPreset.limits`), each refused in
a sentence before anything is spent (`reference_refusal`).

What a generation cost is fal's to say. Its pricing API gives each model's
price per unit (`Fal.prices`), and the answer to a request's result names the
units fal billed for it (`x-fal-billable-units`, `Fal.run`), so a finished
call cost the one times the other, whatever the unit (`call_cost`). The
price is asked for before a call is submitted, and a call fal gives no price
for is not run, so nothing is spent that cannot be charged. Prices are kept
in a price book (`PriceBook`; the service's is its database), so a price fal
gave within `CATALOG_SECONDS` is not asked for again by any client reading the
same book, and one however old stands when fal's pricing API does not answer;
fal's pricing API refuses a key a few requests in quick succession, so asking
it once per client would stall calls made at once. What a person is told
before a call is an estimate (`Fal.cost`): the price times the units a call
will make (images, seconds of video or of sound, thousands of characters
spoken), or fal's own per-call estimate where the unit is not one a call
counts. A unit that is $1 exactly is a bare unit of cost, not a count of
anything made (`Price.counts_dollars`): Nano Banana 3 is priced so, and a
2K image is billed 0.085 of those units and a 1K one 0.056, so its estimate
is fal's from past calls, and a quote never takes its price for an image's.
Happy Wan bills the seconds of its reference videos beside the
seconds it makes, both at the output's resolution, so its estimate counts
both, weighted by its published price at that resolution
(`CatalogPreset.billed_seconds`).

Polling asks the caller whether to go on (`alive`), so a turn that is stopped
cancels what it queued rather than paying for it to finish.

Beside the presets, any endpoint of fal's catalog runs, and the catalog holds
over a thousand and changes every week, so it is read live rather than listed
here. `Fal.models` searches it as fal ranks it (`GET /v1/models?q=&category=`,
which lists retired endpoints too, with their status), `Fal.endpoint` reads
one entry (`?endpoint_id=`), and `Fal.schema` reads an endpoint's OpenAPI
schema into its fields and outputs (`schema_of`). Each answer, and each price,
is kept for `CATALOG_SECONDS`, so a turn that searches, reads, and runs asks
fal once. `Fal.listing` reads every active entry of one category, page by page,
for the list of models a person chooses from (`media_models`). The catalog and
the schemas need no key; a price does.

An endpoint id is held to `ENDPOINT_ID` before any URL is made of it, and a
generation tool runs one only where the catalog has it, active, in a category
the tool makes (`MADE_CATEGORIES`), refusing anything else with fal's closest
matches (`fitted`). The tool's arguments go to the endpoint's fields by role
(`endpoint_input`): the prompt to its prompt field, the references of each
kind to the field that takes files of that kind, and the count, aspect ratio,
length, and resolution each to the field that takes it, as that field's type
and among its choices. References given to an endpoint with no field for them
go to its sibling that has one, found by fal's naming or by searching beside
it (`sibling`); with none, the call is refused with endpoints that take them.
Every other endpoint (3D, upscaling, lip sync) runs with its input as given
and library files placed in the fields a call names (`file_fields`). Either
way the whole input is checked against the schema with jsonschema, a field
the schema does not have included, before anything is spent (`checked`).

What a call made is wherever its endpoint puts it: each object of the result
with a `url`, and each URL under a name that ends in `url`, is a file
(`output_files`). Only fal's own hosts are reached (`fal_url`), which both
clients hold every request to before it is sent, redirects included, and a
file larger than the caller keeps is not fetched whole (`Fal.download`).
"""

from __future__ import annotations

import dataclasses
import math
import mimetypes
import re
import threading
import time
from dataclasses import dataclass
from typing import Any, Callable, Collection, Iterable, Protocol
from urllib.parse import urlsplit

import httpx
import jsonschema
from referencing.exceptions import Unresolvable

import board
import fal_queue
from fal_queue import GenerationStopped as GenerationStopped

PLATFORM_URL = "https://api.fal.ai/v1"
SCHEMA_URL = "https://fal.ai/api/openapi/queue/openapi.json"
# How long an answer of fal's catalog (a search, an entry, a schema, a price) is kept before fal is asked again
CATALOG_SECONDS = 3600.0
# The most entries of one page of the catalog, and the most pages `Fal.listing` reads of a category
LISTING_PAGE = 100
LISTING_PAGES = 20
# The most answers of the catalog kept at once; past it, the oldest go
CATALOG_ANSWERS = 1000
# fal's own hosts, the only ones a call reaches: its APIs, its queue, and its file storage
FAL_DOMAINS = ("fal.ai", "fal.run", "fal.media")
# fal's buckets on Google Cloud Storage, where some endpoints keep the files they make
FAL_BUCKETS = ("falserverless", "fal_cdn")
# An endpoint id: its owner, then its app and the app's subpaths, in fal's lowercase
ENDPOINT_ID = re.compile(r"^[a-z0-9][a-z0-9._-]*(/[a-z0-9._-]+)+$")
# The categories of endpoint each generation tool runs, by what it makes
MADE_CATEGORIES = {
    "image": ("text-to-image", "image-to-image"),
    "video": ("text-to-video", "image-to-video", "video-to-video", "audio-to-video"),
    "audio": ("text-to-audio", "text-to-speech"),
}
# What each makes is called in a refusal
MADE_NOUNS = {"image": "images", "video": "video", "audio": "sound"}
# The last part of an endpoint id that takes references beside one that takes none, by fal's naming: an app's
# `text-to-image` beside its `edit`, or `nano-banana-pro` beside `nano-banana-pro/edit`
SIBLING_PARTS = {"image": ("edit", "image-to-image"), "video": ("image-to-video", "reference-to-video", "edit")}
# How many of a search beside an endpoint are read for its sibling, and how many of those have their schema read
SIBLING_SEARCH = 50
SIBLING_SCHEMAS = 3
# How many of fal's closest endpoints a refusal names, from how many of its search
SUGGESTIONS = 5
SUGGESTION_SEARCH = 50
# The words of a field's name that say which kind of file it holds, looked for in this order
FILE_WORDS = (
    ("archive", frozenset({"zip", "archive", "data", "dataset"})),
    ("video", frozenset({"video", "clip", "footage"})),
    ("audio", frozenset({"audio", "voice", "speech", "sound", "music", "song"})),
    ("image", frozenset({"image", "img", "photo", "picture", "frame", "mask", "texture", "thumbnail"})),
    ("model", frozenset({"glb", "gltf", "fbx", "obj", "usdz", "stl", "ply", "mesh", "model", "3d", "blend"})),
)
# The last word of a field's name that says it takes a file, though the name does not end in url
FILE_NOUNS = frozenset({"image", "images", "video", "videos", "audio", "mask", "file", "files"})
# A field of a kind that is not the reference itself: a mask, the last frame of a clip, a texture
SECONDARY_FIELD = re.compile(r"(^|_)(mask|end|last|tail|texture|negative)(_|$)")
# A field that names a path on a machine of its own, which no call here can give
PATH_FIELD = re.compile(r"(^|_)(path|paths|filepath|dir|directory|folder)$")
# The fields that take each of the generation tools' arguments, the first an endpoint has
PROMPT_FIELDS = ("prompt", "text", "text_prompt", "input_text")
COUNT_FIELDS = ("num_images", "num_outputs", "num_samples", "num_videos", "number_of_images", "n")
ASPECT_FIELDS = ("aspect_ratio", "image_size")
DURATION_FIELDS = ("duration", "duration_seconds", "seconds", "length", "duration_ms", "music_length_ms")
INSTRUMENTAL_FIELDS = ("force_instrumental", "instrumental", "make_instrumental", "is_instrumental")
STYLE_FIELDS = ("style_instructions", "style", "instructions")
# The switch for a video's own sound track, which is a switch where it is not a file
SOUND_TRACK_FIELDS = ("audio", "generate_audio", "with_audio", "enable_audio")
ROLES = {
    "count": COUNT_FIELDS,
    "aspect_ratio": ASPECT_FIELDS,
    "duration_seconds": DURATION_FIELDS,
    "resolution": ("resolution",),
    "lyrics": ("lyrics",),
    "instrumental": INSTRUMENTAL_FIELDS,
    "voice": ("voice",),
    "style": STYLE_FIELDS,
    "audio": SOUND_TRACK_FIELDS,
}
# The switch by which an endpoint hands its files back inline rather than by URL; where it is a switch, it is off
SYNC_FIELD = "sync_mode"
# The limits of a field the model is told, by the schema's keyword
BOUNDS = {
    "minimum": "min", "maximum": "max", "exclusiveMinimum": "above", "exclusiveMaximum": "below",
    "minItems": "min_items", "maxItems": "max_items", "minLength": "min_length", "maxLength": "max_length",
}
# The most choices of a field, and characters of a description, the model is told
SHOWN_CHOICES = 40
DESCRIPTION_CHARACTERS = 200
# The most of what is wrong with an input a refusal names
PROBLEMS = 8
# A link in what jsonschema says of an input, which is written `<url>` for the model
LINK = re.compile(r"https?://[^\s'\"]+")
# The most characters of fal's own account of a failure that a refusal carries
REASON_CHARS = 600
# The model a video, and an image, is made with for a person who chose none
DEFAULT_VIDEO_MODEL = "kling-draft"
DEFAULT_IMAGE_MODEL = "nano-banana-2"
# A choice's models: from a prompt alone, and with reference images, the default first
IMAGE_MODELS = {
    "nano-banana-2": ("fal-ai/nano-banana-2", "fal-ai/nano-banana-2/edit"),
    "best": ("fal-ai/nano-banana-pro", "fal-ai/nano-banana-pro/edit"),
    "quick": ("meta/muse-image-2", "meta/muse-image-2/edit"),
}
# ByteDance's Seedream 5.5, from words and with references, which no preset runs: named for its records and its perks
SEEDREAM = ("bytedance/seedream/v5.5/text-to-image", "bytedance/seedream/v5.5/edit")
IMAGE_REFERENCES = {"nano-banana-2": 14, "best": 14, "quick": 10}
# The names a preset was called by before, each read as the one it is called now: a call or a record of an earlier
# project that names one still works, and no description lists it
PRESET_ALIASES = {"cheap": "quick"}
VIDEO_MODELS = {
    "standard": ("bytedance/seedance-2.5/us/text-to-video", "bytedance/seedance-2.5/reference-to-video"),
    "fast": ("bytedance/seedance-2.5/flash/text-to-video", "bytedance/seedance-2.5/flash/reference-to-video"),
    "draft": ("bytedance/seedance-2.5/us/text-to-video", "bytedance/seedance-2.5/reference-to-video"),
}
VIDEO_RESOLUTIONS = {"standard": ("480p", "720p", "1080p", "4k"), "fast": ("480p", "720p"), "draft": ("480p",)}
# The shortest and the longest clip each video model makes, in seconds (its schema on fal lists 4 up to this)
VIDEO_SHORTEST = 4
VIDEO_LONGEST = {"standard": 30, "fast": 30, "draft": 30}
# The resolutions the best image model makes, and the one it makes where none is asked for
IMAGE_RESOLUTIONS = ("1K", "2K", "4K")
IMAGE_RESOLUTION = "2K"
VIDEO_REFERENCES = 30
# The short side of a resolution not named by it, in lines
VIDEO_SHORT_SIDES = {"4k": 2160}
# Seedance bills a video by tokens, computed at this frame rate whatever the output's
VIDEO_TOKEN_FPS = 24
IMAGE_ASPECT_RATIOS = ("auto", "21:9", "16:9", "3:2", "4:3", "5:4", "1:1", "4:5", "3:4", "2:3", "9:16")
VIDEO_ASPECT_RATIOS = ("auto", "21:9", "16:9", "4:3", "1:1", "3:4", "9:16")
# The frame a video on a preset is made in where the call names none and, on standard, fast, and draft, has no picture
# to follow (`agent.Agent.tool_generate_video`): vertical, the movies' default; widescreen and ultra-wide only when asked
VIDEO_FRAME = "9:16"
# The size class nearest each ratio, for an endpoint that takes a class (`image_size`) where others take a ratio
SIZE_CLASSES = {
    "auto": "auto_2K",
    "21:9": "landscape_16_9",
    "16:9": "landscape_16_9",
    "3:2": "landscape_4_3",
    "4:3": "landscape_4_3",
    "5:4": "landscape_4_3",
    "1:1": "square_hd",
    "4:5": "portrait_4_3",
    "3:4": "portrait_4_3",
    "2:3": "portrait_4_3",
    "9:16": "portrait_16_9",
}
# Sound, by what is made: a song or an instrumental, a sound effect, a spoken line
AUDIO_MODELS = {
    "music": "minimax/music-3",
    "sound": "elevenlabs/sound-effects/v3",
    "speech": "google/gemini-3.8-flash-tts",
    "loop": "fal-ai/stable-audio-3/medium/text-to-audio",
    "song": "mureka/v9.5/generate/song",
}
# The entries a call asks for by kind; the others are chosen as a music call's `model`
AUDIO_KINDS = ("music", "sound", "speech")
# Mureka sings on `AUDIO_MODELS["song"]` and plays without singing on an endpoint of its own
SONG_INSTRUMENTAL = "mureka/v9.5/generate/instrumental"
# What fal bills for one Mureka song or instrumental, in its price's units, whatever its length
SONG_UNITS = 30.0
# The shortest and the longest each model makes, in seconds; speech is as long as its words
AUDIO_SECONDS = {"music": (1, 300), "sound": (0.5, 30), "loop": (1, 380)}
# The lyric sheet of a piece with no singing, which the music model requires lyrics for all the same
INSTRUMENTAL_LYRICS = "[instrumental]"
# The longest description the sound effects model takes
SOUND_PROMPT_CHARACTERS = 450
SPEECH_VOICES = (
    "Achernar", "Achird", "Algenib", "Algieba", "Alnilam", "Aoede", "Autonoe", "Callirrhoe", "Charon", "Despina",
    "Enceladus", "Erinome", "Fenrir", "Gacrux", "Iapetus", "Kore", "Laomedeia", "Leda", "Orus", "Pulcherrima", "Puck",
    "Rasalgethi", "Sadachbia", "Sadaltager", "Schedar", "Sulafat", "Umbriel", "Vindemiatrix", "Zephyr", "Zubenelgenubi",
)
# The voice a line is spoken in where none is chosen, which is the model's own default
SPEECH_VOICE = "Kore"
# The header of a result's answer naming the units fal billed for the request, and the one naming the request
BILLED_HEADER = "x-fal-billable-units"
REQUEST_HEADER = "x-fal-request-id"
# The longest fal's pricing API is waited on in all where it asks to be asked again later (429), and the wait where it names
# none, or one of nothing
PRICE_WAIT_SECONDS = 30.0
PRICE_RETRY_SECONDS = 5.0


class Unfit(ValueError):
    """An endpoint, or an input for one, that a call cannot use; its message says why and what can be used instead."""


class CatalogUnreachable(RuntimeError):
    """fal's catalog or an endpoint's schema could not be read."""


class TooLarge(RuntimeError):
    """A result's file is larger than the caller keeps, so it was not fetched whole; the message is the file's name."""


@dataclass(frozen=True)
class Endpoint:
    """An endpoint of fal's catalog, as the catalog lists it.

    `status` is fal's: `active` runs, anything else (`deprecated`) does not.
    `retires` is the day fal retires an active one, with what replaces it,
    where fal has said; `date` is the day the catalog gives it, by which the
    list of models is ordered.
    """

    id: str
    name: str
    category: str
    description: str
    status: str
    retires: str | None = None
    date: str | None = None

    @classmethod
    def listed(cls, model: dict[str, Any]) -> Endpoint:
        """An endpoint from one model of the catalog's answer, its description cut to a line (`one_line`)."""
        metadata = model.get("metadata") or {}
        retires = str(model.get("retires_at") or "")[:10]
        if retires and model.get("replacement"):
            retires += f", replaced by {model['replacement']}"
        return cls(
            id=str(model["endpoint_id"]),
            name=" ".join(str(metadata.get("display_name") or model["endpoint_id"]).split()),
            category=str(metadata.get("category") or "unknown"),
            description=one_line(str(metadata.get("description") or "")),
            status=str(metadata.get("status") or "unknown"),
            retires=retires or None,
            date=str(metadata.get("date") or "")[:10] or None,
        )

    def named(self) -> str:
        """The endpoint as a refusal names it: its id, its name, and its category."""
        return f"{self.id} ({self.name}, {self.category})"


@dataclass(frozen=True)
class Price:
    """What fal charges for one unit of an endpoint's work: dollars, and the unit in the singular (`image`, `second`)."""

    usd: float
    unit: str

    def counts_dollars(self) -> bool:
        """Whether the unit is a bare unit of cost: a `unit` at exactly $1, so the units fal bills a call are its dollars.

        fal prices a model it bills by tokens, or by anything else a call
        uses, this way (Nano Banana 3: $1 a unit, a 2K image billed 0.085
        units); the units are then no count of what a call makes, so an
        image is never one of them.
        """
        return self.unit == "unit" and self.usd == 1

    def __str__(self) -> str:
        return f"${self.usd:.6f}".rstrip("0").rstrip(".") + f" per {self.unit}"


@dataclass(frozen=True)
class Field:
    """One input of an endpoint, as its schema describes it.

    `kind` is its JSON type (`string`, `integer`, `number`, `boolean`,
    `array`, `object`), the first where it takes several; `choices` are the
    values it takes where the schema lists them; `takes` is the kind of file
    it takes a URL of (`FILE_WORDS`, or `file`), nothing for a field that
    takes none, and `many` says it takes a list. `summary` is what the model
    is told of it: its type, whether it is required, its choices or default,
    its limits, and a line of its description.
    """

    name: str
    kind: str
    required: bool
    choices: tuple[Any, ...] | None
    takes: str | None
    many: bool
    summary: dict[str, Any]


@dataclass(frozen=True)
class Schema:
    """An endpoint's inputs and outputs, as its OpenAPI schema on fal gives them (`schema_of`).

    `fields` are in the order fal lists them. `outputs` say what each field of
    a result holds (`list of image files`, `text`), and `makes` the kinds of
    file among them. `unusable` is why no call here can give the endpoint
    what it needs, or nothing. `checked` is the input's schema with the
    components its references reach, which an input is validated against
    (`problems`).
    """

    endpoint: str
    fields: dict[str, Field]
    outputs: dict[str, str]
    makes: tuple[str, ...]
    unusable: str | None
    checked: dict[str, Any]

    def first(self, names: Iterable[str]) -> Field | None:
        """The first of these fields the endpoint has."""
        return next((self.fields[name] for name in names if name in self.fields), None)

    def prompt(self) -> Field | None:
        """The field a prompt goes to: the first of `PROMPT_FIELDS` that takes text."""
        return next((field for name in PROMPT_FIELDS if (field := self.fields.get(name)) and field.kind == "string"), None)

    def reference(self, kind: str) -> Field | None:
        """The field references of a kind go to: a required one before an optional one, then a list before one file.

        A field of the kind that is not the reference itself (a mask, the
        last frame of a clip, a texture: `SECONDARY_FIELD`) takes none.
        """
        taking = [field for field in self.fields.values() if field.takes == kind and not SECONDARY_FIELD.search(field.name)]
        return min(taking, key=lambda field: (not field.required, not field.many), default=None)

    def roles(self) -> dict[str, Any]:
        """Which field takes each of the generation tools' arguments, where the endpoint has one (`endpoint_input`)."""
        found: dict[str, Any] = {}
        if (prompt := self.prompt()) is not None:
            found["prompt"] = prompt.name
        references = {kind: field.name for kind in ("image", "video", "audio") if (field := self.reference(kind))}
        if references:
            found["references"] = references
        for role in ROLES:
            if (field := self.role(role)) is not None:
                found[role] = field.name
        return found

    def role(self, role: str) -> Field | None:
        """The field that takes one of the generation tools' arguments (`ROLES`): the first of its names the endpoint has.

        A video's sound track is a switch, so a field of its names that takes
        a file (an `audio` reference) is not its field.
        """
        if role == "audio":
            return next((field for name in ROLES[role] if (field := self.fields.get(name)) and field.kind == "boolean"), None)
        return self.first(ROLES[role])

    def problems(self, arguments: dict[str, Any]) -> list[str]:
        """What keeps an input from the endpoint, by its schema: the fields it does not have, then what jsonschema refuses.

        A URL in jsonschema's words (a reference's signed link) is written
        `<url>`, since the model reads these.
        """
        found = [f"{name}: {self.endpoint} has no input of this name" for name in arguments if name not in self.fields]
        try:
            errors = sorted(
                jsonschema.Draft202012Validator(self.checked).iter_errors(arguments),
                key=lambda error: [str(part) for part in error.absolute_path],
            )
        except Unresolvable as error:
            return [*found, f"its schema on fal refers to something it does not hold: {error}"][:PROBLEMS]
        for error in errors:
            where = ".".join(str(part) for part in error.absolute_path) or "input"
            found.append(f"{where}: {LINK.sub('<url>', error.message)[:300]}")
        return found[:PROBLEMS]


@dataclass(frozen=True)
class Made:
    """A file in an endpoint's result: where in the result, its URL, its kind as the result tells it, and its pixels."""

    where: str
    url: str
    kind: str
    pixels: int | None = None


# How a prompt names a reference where its model's entry names no other form, by its kind and its place among its kind
REFERENCE_NAMES = "@{kind}{place}"
# A reference named in plain words, as Happy Wan's schema addresses them: `Image 1`, `Video 1`, `Audio 1`
SPELLED_NAMES = "{kind} {place}"
MEGABYTE = 1024 * 1024
# What a reference of each kind is called in a refusal
REFERENCE_NOUNS = {"image": "picture", "video": "clip", "audio": "sound"}


@dataclass(frozen=True)
class ReferenceLimit:
    """What each reference of a kind may be where only an endpoint's documentation says it, not its schema.

    Each runs from `shortest` to `longest` seconds, all of the kind together
    at most `total`, and each file is at most `largest_bytes`.
    """

    shortest: float
    longest: float
    total: float
    largest_bytes: int


@dataclass(frozen=True)
class CatalogPreset:
    """A preset that is an endpoint of fal's catalog, run as any endpoint id is (`endpoint_input`), with Moody's own settings.

    `plain` runs without references and `referenced` with them (one id where
    the endpoint takes both). `defaults` are the tool's arguments, by role
    (`ROLES`), that the preset sets where a call leaves them out, where the
    endpoint's own default is not the one wanted. `names` is the form the
    prompt names its references in (`names_for`); `limits` what each
    reference video or sound may be beyond what the schema holds
    (`reference_refusal`); `second_prices` the published price a second
    at each resolution, for an endpoint that bills the seconds of its
    reference videos beside those it makes (`billed_seconds`); and `pace`
    how long fal takes to make a video of it, where that was measured: the
    seconds before anything comes, and those each second made adds at 480p
    (`expected_seconds`, `wait_seconds`), which `pace_by_pixels` says grows
    with the frame. `always_sound` marks an endpoint that
    makes every video with sound and has no switch for it, so a call that asks
    for sound is left as it is (`placed`). `opens` marks one whose video opens
    on the picture it is given and keeps that picture's shape, so an aspect
    ratio asked beside a picture is not sent. `timed` says its prompt may be
    written against the clock (`takes.TIMED`).

    The rest is what the preset is offered as (`media_models.preset_offer`):
    `label` its name, `seconds` the shortest and longest it makes, `resolutions`
    those it makes (its default in `defaults`), `shapes` the aspect ratios it
    takes (empty for any), `prompt_characters` the longest prompt it takes (0
    where its schema states none), and `most` the most references of each kind, by
    `image`, `video`, and `audio`: a kind not named is not taken, and an empty
    dict holds nothing here (`reference_refusal`).
    """

    plain: str
    referenced: str
    defaults: dict[str, Any]
    names: str = REFERENCE_NAMES
    limits: dict[str, ReferenceLimit] = dataclasses.field(default_factory=dict)
    second_prices: dict[str, float] | None = None
    pace: tuple[float, float] | None = None
    always_sound: bool = False
    pace_by_pixels: bool = True
    opens: bool = False
    timed: bool = True
    label: str = ""
    seconds: tuple[int, int] = (0, 0)
    resolutions: tuple[str, ...] = ()
    shapes: tuple[str, ...] = ()
    most: dict[str, int] = dataclasses.field(default_factory=dict)
    prompt_characters: int = 0

    def endpoint(self, referenced: bool) -> str:
        """The endpoint a call runs: the one that takes references where it is given any."""
        return self.referenced if referenced else self.plain

    def billed_seconds(self, seconds: float, reference_seconds: float, resolution: str, price: Price | None) -> float:
        """The seconds fal bills a call: those it makes and, where the preset bills them, its reference videos', at the output's resolution.

        fal's pricing API gives one price a second for an endpoint whose
        published price differs by resolution, so the seconds are weighted by
        the published price at the output's resolution over the published
        price nearest fal's, whichever resolution fal's quotes: that is 1 at
        the resolution fal prices, 2 at the one published at twice it. A
        price fal gives in another unit, or none, leaves the seconds as they
        are.
        """
        if self.second_prices is None:
            return seconds
        total, resolution = seconds + reference_seconds, resolution.lower()
        if price is None or price.unit != "second" or price.usd <= 0 or resolution not in self.second_prices:
            return total
        quoted = min(self.second_prices.values(), key=lambda usd: abs(math.log(usd / price.usd)))
        return total * self.second_prices[resolution] / quoted

    def expected_seconds(self, seconds: float, resolution: str) -> float | None:
        """How long a call that makes `seconds` of video at `resolution` usually takes, from its measured pace, or nothing without one.

        The pace (`pace`) is a start and the seconds each second made adds
        at 480p; at a higher resolution each second made costs its pixels
        over 480p's raised to `PIXEL_POWER`, which is what the takes measured
        at 1080p show: the pixels alone overstate them by a third. The figure
        is the upper edge of the runs measured, so a call usually ends a
        little before it. A preset whose pace does not grow with the frame
        (`pace_by_pixels` false, as measured of Kling) is expected the same at
        every resolution. It is what the page shows a call is expected to
        take, what the agent tells the person (`takes.expected_seconds`), and
        what the wait is a multiple of (`wait_seconds`), so none can drift
        from another.
        """
        if self.pace is None:
            return None
        start, each = self.pace
        lines = resolution.lower().removesuffix("p")
        scale = max(1.0, (int(lines) / 480) ** (2 * PIXEL_POWER)) if self.pace_by_pixels and lines.isdigit() else 1.0
        return start + each * seconds * scale

    def wait_seconds(self, seconds: float, resolution: str, shortest: float, longest: float) -> float:
        """How long a call that makes `seconds` of video at `resolution` is waited for: `TAKE_WAIT_MARGIN` times its expected time, within bounds.

        A preset with no pace (`expected_seconds`), or a call whose wait comes
        out shorter, is waited `shortest`; no call is waited past `longest`.
        """
        expected = self.expected_seconds(seconds, resolution)
        if expected is None:
            return shortest
        return min(longest, max(shortest, TAKE_WAIT_MARGIN * expected))


HAPPY_WAN = "alibaba/happy-wan/reference-to-video"
HAPPY_WAN_WORDS = "alibaba/happy-wan/text-to-video"
# Kling 4.5: with references, from words alone, from a first (and last) frame, and a 480p draft made into 1080p
KLING = "kling/v4.5-preview/reference-to-video"
KLING_WORDS = "kling/v4.5-preview/text-to-video"
KLING_FRAME = "kling/v4.5-preview/image-to-video"
KLING_FINISH = "kling/v4.5-preview/draft-to-video"
# How long Kling takes on fal as measured, for a take (at 480p and straight at 1080p alike) and for finishing a draft. A
# card is not to promise less than the person will wait, so each starts above its median. A take starts at 140 s and 12 s a
# second: of 39 drafts of 3 to 45 s, 38 came within its whole minutes, a full 44 s one in 672 s. Finishing starts at 60 s
# with 11 s a second: two drafts of 6 s finished in 91 s and 109 s, and one of 10 s in 172 s
KLING_PACE = (140.0, 12.0)
KLING_FINISH_PACE = (60.0, 11.0)
# How long enlarging a draft to 1080p takes, as measured: about 13 s and 1 s a second of film
ENLARGE_PACE = (13.0, 1.0)
# What Kling publishes it charges a second at each resolution
KLING_PRICES = {"480p": 0.066, "1080p": 0.246}
# The longest prompt Kling takes, of English characters and of others, which it counts heavier: the English ones over the
# first figure and the others over the second may not pass 1 together (`media_models.counted_characters`)
KLING_PROMPT_CHARACTERS = (52_000, 22_000)
# The longest film Kling makes here: its 45 less the longest board cut off the front
KLING_SECONDS = (3, 43)
KLING_SHAPES = ("auto", "16:9", "9:16", "1:1", "4:3", "3:4", "21:9")
# How long Happy Wan takes on fal, from submit to result, as measured at 480p: 187 to 265 s for 2 s takes, 221 s for
# 4 s, and 420 to 466 s for 18 s; a 2 s take at 720p took 246 s, and two 21 s takes at 1080p between about 1,210 and
# 1,370 s. Every one is within 240 s and 15 s a second made at its pixels' cost (`PIXEL_POWER`)
HAPPY_WAN_PACE = (240.0, 15.0)
# The power of a frame's pixels over 480p's that a second made takes at a higher resolution, fitted to those takes: by it
# a 21 s take at 1080p is expected to take 1,393 s, and by the pixels alone 1,835 s
PIXEL_POWER = 0.8
# Meta's Muse Video 2, the `long` preset: with references and from words alone
MUSE = "meta/muse-video-2/reference-to-video"
MUSE_WORDS = "meta/muse-video-2/text-to-video"
# How long Muse Video 2 takes on fal, from submit to result, as measured at 720p, the one resolution it makes: 31 and 35 s
# for 9 s from words alone; 64 s for 8 s and 82 and 86 s for 18 s with three pictures
MUSE_PACE = (55.0, 1.05)
# MiniMax's H3 Max, the `h3-max` preset: opening on a picture and from words alone
H3_FRAME = "minimax/h3-max/image-to-video"
H3_WORDS = "minimax/h3-max/text-to-video"
# How long H3 Max takes on fal at 480p, from submit to result: 4 s for 3 s of video and 6 s for 5 s as measured, with
# room at the start for a queue
H3_PACE = (20.0, 1.0)
# How many times its measured pace a call is waited for, so a busy queue or a slower run is not canceled
TAKE_WAIT_MARGIN = 2.0
# Presets that are endpoints of fal's catalog, by what they make, beside the presets built here (`IMAGE_MODELS`, `VIDEO_MODELS`)
IMAGE_PRESETS = {
    "storyboard": CatalogPreset(
        "google/nano-banana-3", "google/nano-banana-3/edit", {"resolution": IMAGE_RESOLUTION}, SPELLED_NAMES,
        label="Nano Banana 3", resolutions=IMAGE_RESOLUTIONS,
    ),
}


def kling_preset(label: str, resolution: str) -> CatalogPreset:
    """Kling 4.5 as a preset at one of its two resolutions, the draft's 480p or the full 1080p."""
    return CatalogPreset(
        KLING_WORDS,
        KLING,
        {"resolution": resolution, "aspect_ratio": VIDEO_FRAME},
        second_prices=KLING_PRICES,
        pace=KLING_PACE,
        pace_by_pixels=False,
        always_sound=True,
        label=label,
        seconds=KLING_SECONDS,
        resolutions=(resolution,),
        shapes=KLING_SHAPES,
        most={"image": 9},
        prompt_characters=KLING_PROMPT_CHARACTERS[0],
    )


# `kling-draft` and `kling` run the same endpoints, so a preset looked for by its endpoint needs the resolution
VIDEO_PRESETS = {
    "kling-draft": kling_preset("Kling 4.5 draft", "480p"),
    "kling": kling_preset("Kling 4.5", "1080p"),
    "happy-wan": CatalogPreset(
        HAPPY_WAN_WORDS,
        HAPPY_WAN,
        {"resolution": "720p", "aspect_ratio": VIDEO_FRAME},
        SPELLED_NAMES,
        {"video": ReferenceLimit(2, 45, 45, 100 * MEGABYTE), "audio": ReferenceLimit(2, 45, 45, 15 * MEGABYTE)},
        {"480p": 0.05, "720p": 0.10, "1080p": 0.20},
        HAPPY_WAN_PACE,
        label="Happy Wan",
        seconds=(2, 45),
        resolutions=("480p", "720p", "1080p"),
        shapes=VIDEO_ASPECT_RATIOS,
        most={"image": 50, "video": 10, "audio": 10},
        prompt_characters=25_000,
    ),
    "long": CatalogPreset(
        MUSE_WORDS,
        MUSE,
        {"resolution": "720p", "aspect_ratio": VIDEO_FRAME},
        pace=MUSE_PACE,
        always_sound=True,
        label="Muse Video 2",
        seconds=(4, 30),
        resolutions=("720p",),
        shapes=("16:9", "9:16", "1:1", "4:3", "3:4", "21:9"),
        most={"image": 20, "audio": 5},
    ),
    "h3-max": CatalogPreset(
        H3_WORDS,
        H3_FRAME,
        {"resolution": "480p"},
        second_prices={"480p": 0.05, "768p": 0.08, "1080p": 0.16},
        pace=H3_PACE,
        opens=True,
        timed=False,
        label="H3 Max",
        seconds=(1, 15),
        resolutions=("480p", "768p", "1080p"),
        shapes=VIDEO_ASPECT_RATIOS,
        most={"image": 1},
        prompt_characters=50_000,
    ),
}


def video_preset(model: str, resolution: str | None = None) -> CatalogPreset | None:
    """The catalog preset a video model runs as, by its name or the id of an endpoint it runs, or nothing.

    A call may name the endpoint itself (`generate_video` takes any), and fal
    makes the same video in the same time whichever way it was named, so what
    depends on the endpoint alone, its pace, is read through here. Where two
    presets run one endpoint (`kling-draft` and `kling`), `resolution` picks
    the one that makes it, and without one the first is meant.
    """
    named = VIDEO_PRESETS.get(model)
    if named is not None:
        return named
    running = [preset for preset in VIDEO_PRESETS.values() if model in (preset.plain, preset.referenced)]
    return next((preset for preset in running if resolution in preset.resolutions), running[0] if running else None)


# What each model the generation tools choose between is called by its maker, by endpoint
MODEL_NAMES = {
    KLING: "Kling 4.5",
    KLING_WORDS: "Kling 4.5",
    KLING_FRAME: "Kling 4.5",
    KLING_FINISH: "Kling 4.5",
    IMAGE_MODELS["nano-banana-2"][0]: "Nano Banana 2",
    IMAGE_MODELS["best"][0]: "Nano Banana Pro",
    IMAGE_MODELS["quick"][0]: "Muse Image 2",
    **dict.fromkeys(SEEDREAM, "Seedream 5.5"),
    IMAGE_PRESETS["storyboard"].plain: "Nano Banana 3",
    VIDEO_MODELS["standard"][0]: "Seedance 2.5",
    VIDEO_MODELS["fast"][0]: "Seedance 2.5 Flash",
    HAPPY_WAN_WORDS: "Happy Wan",
    MUSE_WORDS: "Muse Video 2",
    H3_WORDS: "H3 Max",
    AUDIO_MODELS["music"]: "MiniMax Music 3",
    AUDIO_MODELS["sound"]: "ElevenLabs Sound Effects v3",
    AUDIO_MODELS["speech"]: "Gemini 3.8 Flash TTS",
    AUDIO_MODELS["loop"]: "Stable Audio 3",
    AUDIO_MODELS["song"]: "Mureka v9.5",
    SONG_INSTRUMENTAL: "Mureka v9.5",
}
# The most models a kind lists as its top (`top_models`)
TOP_MODELS = 5
# The groups a person reads the generation models by: an id, a name, what a generation tool makes (`MADE_CATEGORIES`,
# none for what only `fal_run` makes), and a line of what the group does
MADE_GROUPS = (
    ("images", "Images", "image", "Pictures from words or from references."),
    ("video", "Video", "video", "Shots from words, a picture, or references."),
    ("sound", "Voice, music, and sound", "audio", "Spoken lines, songs, and sound effects."),
    ("3d", "3D", None, "Models from words or a picture."),
)


def preset_named(name: str) -> str:
    """A preset's name as it is called now, for a name it was called by before (`PRESET_ALIASES`); any other as given."""
    return PRESET_ALIASES.get(name, name)


def top_models(made: str) -> list[str]:
    """The top models of what a generation tool makes, by their makers' names, at most `TOP_MODELS`.

    Top is the order the tool reaches for them: the default first
    (`DEFAULT_VIDEO_MODEL`, `DEFAULT_IMAGE_MODEL`), then its other choices in
    the order its table lists them (`IMAGE_MODELS`, `VIDEO_MODELS`,
    `AUDIO_MODELS`), then the presets that are endpoints of fal's catalog
    (`IMAGE_PRESETS`, `VIDEO_PRESETS`). A choice that is a model already
    listed (the video `draft`, `kling` beside `kling-draft`) is not listed
    twice, and an endpoint `MODEL_NAMES` does not name is left out.
    """
    endpoints = {
        "image": [plain for plain, _ in IMAGE_MODELS.values()] + [preset.plain for preset in IMAGE_PRESETS.values()],
        "video": [VIDEO_PRESETS[DEFAULT_VIDEO_MODEL].plain] + [plain for plain, _ in VIDEO_MODELS.values()]
        + [preset.plain for preset in VIDEO_PRESETS.values()],
        "audio": list(AUDIO_MODELS.values()),
    }.get(made, [])
    names = [MODEL_NAMES[endpoint] for endpoint in endpoints if endpoint in MODEL_NAMES]
    return list(dict.fromkeys(names))[:TOP_MODELS]


def names_for(endpoint: str) -> str:
    """The form a prompt names an endpoint's references in: its preset's (`CatalogPreset.names`), else `REFERENCE_NAMES`."""
    presets = (*IMAGE_PRESETS.values(), *VIDEO_PRESETS.values())
    return next((preset.names for preset in presets if endpoint in (preset.plain, preset.referenced)), REFERENCE_NAMES)


def reference_name(names: str, kind: str, place: int) -> str:
    """A reference's name in a prompt, in a form (`names_for`), by its kind and its place among its kind from 1: `Image 1`."""
    return names.format(kind=kind.capitalize(), place=place)


def listed_words(words: list[str]) -> str:
    """Words as one phrase with the serial comma: `pictures`, `pictures and sounds`, `pictures, clips, and sounds`."""
    if len(words) < 3:
        return " and ".join(words)
    return f"{', '.join(words[:-1])}, and {words[-1]}"


def reference_refusal(preset: CatalogPreset, model: str, given: Iterable[tuple[str, str, float | None, int | None]]) -> str | None:
    """Why a preset does not take these references, in one sentence, or nothing where it takes them.

    `given` is each reference's tag, kind, length in seconds where it is
    known, and size in bytes where it is known. The kinds and how many of each
    are held to `CatalogPreset.most`. Each of a kind the preset
    limits (`CatalogPreset.limits`) is held to its size and its length, and
    all of them to their length together; a length not known is fal's to
    check.
    """
    listed = list(given)
    if preset.most:
        counts = {kind: sum(of == kind for _, of, _, _ in listed) for kind in REFERENCE_NOUNS}
        if any(count > preset.most.get(kind, 0) for kind, count in counts.items()):
            taken = [f"{REFERENCE_NOUNS[kind]}s" for kind in REFERENCE_NOUNS if kind in preset.most]
            most = listed_words([f"{preset.most[kind]} {REFERENCE_NOUNS[kind]}s" for kind in REFERENCE_NOUNS if kind in preset.most])
            only = f"{listed_words(taken)} only, " if len(preset.most) < len(REFERENCE_NOUNS) else ""
            if only and len(preset.most) == 1:
                most = str(next(iter(preset.most.values())))
            return f"{preset.label or model} takes {only}at most {most}."
    for kind, limit in preset.limits.items():
        noun = REFERENCE_NOUNS[kind]
        known = 0.0
        for tag, of, seconds, size in listed:
            if of != kind:
                continue
            if size is not None and size > limit.largest_bytes:
                return (
                    f"{tag}'s {noun} is {size / MEGABYTE:.0f} MB, and the {model} model takes a {noun} of at most "
                    f"{limit.largest_bytes // MEGABYTE} MB: use a shorter or smaller one."
                )
            if seconds is not None and not limit.shortest <= seconds <= limit.longest:
                return (
                    f"{tag}'s {noun} runs {seconds:g} second{'s' if seconds != 1 else ''}, and the {model} model takes a "
                    f"{noun} of {limit.shortest:g} to {limit.longest:g} seconds."
                )
            known += seconds or 0.0
        if known > limit.total:
            return (
                f"The {noun}s given run {known:g} seconds together, and the {model} model takes at most {limit.total:g}: "
                "leave one out or use shorter ones."
            )
    return None


class Generator(Protocol):
    """What the agent's generation tools need of fal, which a test stands in for."""

    def run(
        self, model: str, arguments: dict[str, Any], alive: Callable[[], bool], limit_seconds: float
    ) -> tuple[dict[str, Any], float | None]:
        """Run one generation to its end: fal's result for it, and the units fal billed for it, or nothing where it did not say."""

    def download(self, url: str, limit_bytes: int) -> tuple[bytes, str]:
        """A result's bytes and their content type, refused over `limit_bytes` (`TooLarge`)."""

    def cost(self, model: str, units: dict[str, float]) -> float | None:
        """fal's estimate of what a call made of these units costs, in dollars, or nothing where it gives none."""

    def models(self, query: str | None, category: str | None, limit: int) -> list[Endpoint]:
        """fal's catalog searched for words and a category, in fal's order."""

    def endpoint(self, endpoint: str) -> Endpoint | None:
        """The catalog's entry for an endpoint id, or nothing where fal has none."""

    def listing(self, category: str) -> list[Endpoint]:
        """Every active entry of one category of fal's catalog."""

    def schema(self, endpoint: str) -> Schema:
        """An endpoint's inputs and outputs, from its schema on fal."""

    def prices(self, endpoints: Collection[str]) -> dict[str, Price]:
        """fal's price of each of these endpoints that has one."""

    def price(self, endpoint: str) -> Price | None:
        """fal's price of one endpoint, or nothing where it gives none."""


def image_arguments(
    choice: str, prompt: str, urls: list[str], aspect_ratio: str, count: int, resolution: str = IMAGE_RESOLUTION
) -> tuple[str, dict[str, Any]]:
    """The model and the input of an image generation, its references given as URLs.

    `resolution` is one of `IMAGE_RESOLUTIONS`, for every preset but the quick
    one, which has a size of its own and is sent an aspect ratio only where one
    is chosen (module docblock).
    """
    plain, edit = IMAGE_MODELS[choice]
    if choice == "quick":
        arguments: dict[str, Any] = {"prompt": prompt, "num_images": count}
        if aspect_ratio != "auto":
            arguments["aspect_ratio"] = aspect_ratio
    else:
        arguments = {"prompt": prompt, "num_images": count, "aspect_ratio": aspect_ratio, "resolution": resolution}
    arguments["output_format"] = "png"
    if urls:
        arguments["image_urls"] = urls
    return (edit if urls else plain), arguments


def boarded(endpoint: str, arguments: dict[str, Any]) -> int:
    """The pictures a call's film opens on as a board: Kling's reference pictures for its reference endpoint, else none.

    The call is sent longer by their board's time (`board.lead`, `board.led`)
    and the film cut where it ends (`board.trimmed`); those seconds are billed
    like any other.
    """
    return len(arguments.get("image_urls") or ()) if endpoint == KLING else 0


def video_arguments(
    choice: str,
    prompt: str,
    urls: dict[str, list[str]],
    duration_seconds: int | None,
    aspect_ratio: str,
    resolution: str,
    audio: bool | None = None,
) -> tuple[str, dict[str, Any]]:
    """The model and the input of a video generation, its references given as URLs by kind.

    A call with a reference of any kind runs the preset's reference
    endpoint, and one from words alone its words-only endpoint
    (`VIDEO_MODELS`), which is sent only the fields its schema has: the
    prompt, length, frame, resolution, the draft switch, and the sound
    track. `audio` turns Seedance's own sound track on or off; left out, it
    is the model's to choose.
    """
    arguments: dict[str, Any] = {
        "prompt": prompt,
        "duration": str(duration_seconds) if duration_seconds else "auto",
        "aspect_ratio": aspect_ratio,
        "resolution": resolution,
    }
    if choice == "draft":
        arguments["draft"] = True
    if audio is not None:
        arguments["generate_audio"] = audio
    for kind, given in urls.items():
        if given:
            arguments[f"{kind}_urls"] = given
    plain, referenced = VIDEO_MODELS[choice]
    return (referenced if any(urls.values()) else plain), arguments


def audio_arguments(
    kind: str, prompt: str, lyrics: str | None, voice: str | None, style: str | None, seconds: float | None
) -> tuple[str, dict[str, Any]]:
    """The model and the input of one sound of a kind, or of a named music model.

    `prompt` is what each model takes first: a song's description, a sound's
    description, the words of a spoken line. `lyrics` are a song's, or
    `INSTRUMENTAL_LYRICS`; `voice` and `style` are a spoken line's; `seconds`
    is the most a song may run, or how long a sound or a loop is; a `song`
    with no `lyrics` is instrumental, and its `voice` is `male` or `female`.
    """
    if kind == "loop":
        return AUDIO_MODELS[kind], {"prompt": prompt, "output_format": "wav", **({"duration": seconds} if seconds else {})}
    if kind == "song":
        if not lyrics:
            return SONG_INSTRUMENTAL, {"prompt": prompt, "output_format": "wav"}
        return AUDIO_MODELS[kind], {"prompt": prompt, "lyrics": lyrics, "output_format": "wav", **({"gender": voice} if voice else {})}
    if kind == "music":
        arguments: dict[str, Any] = {"prompt": prompt, "lyrics": lyrics or INSTRUMENTAL_LYRICS}
        if seconds:
            arguments["duration"] = seconds
    elif kind == "sound":
        arguments = {"text": prompt}
        if seconds:
            arguments["duration_seconds"] = seconds
    else:
        arguments = {"prompt": prompt, "voice": voice or SPEECH_VOICE}
        if style:
            arguments["style_instructions"] = style
    return AUDIO_MODELS[kind], arguments


def audio_units(kind: str, prompt: str, seconds: float | None) -> dict[str, float]:
    """What one sound counts in the units fal prices its model by: seconds made, thousands of characters spoken, or the
    one loop or the song's units a named model bills however long it runs.

    `seconds` is how long the sound is where that is known: fal's answer
    for a song, what was asked for an effect. A unit that is not known is
    left out, and fal's own estimate of a call stands in (`Fal.cost`).
    """
    if kind == "speech":
        return {"1000 character": len(prompt) / 1000}
    if kind == "loop":
        return {"audio": 1.0}
    if kind == "song":
        return {"unit": SONG_UNITS}
    return {"second": float(seconds)} if seconds else {}


def billed_units(said: str | None) -> float | None:
    """The units an answer's `x-fal-billable-units` says fal billed, or nothing where it is absent or no number of units."""
    try:
        units = float(said) if said else None
    except ValueError:
        return None
    return units if units is not None and math.isfinite(units) and units >= 0 else None


def counted_cost(price: Price | None, units: dict[str, float]) -> float | None:
    """A call's cost as its endpoint's price times the units of the price's kind it counts, or nothing where it counts none.

    It asks fal nothing beyond the price, so it is what a call reserves
    before it runs (`agent.Turn.reserve`) and the first estimate `Fal.cost`
    gives. A price in a bare unit of cost (`Price.counts_dollars`) counts
    nothing a call makes, so it gives none.
    """
    if price is None or price.unit not in units or price.counts_dollars():
        return None
    return round(price.usd * units[price.unit], 4)


def call_cost(fal: Generator, endpoint: str, billed: float | None, units: dict[str, float]) -> float | None:
    """What a finished call of an endpoint cost Moody, in dollars: the one place a fal call's cost is settled.

    In this order: the endpoint's price times the units fal billed for the
    call (`billed`, from its result's answer), whatever the price's unit;
    where fal did not say them, the estimate from the units the call made as
    counted here (`units`), else fal's own estimate of a call (`Fal.cost`);
    and where neither gives a cost, one unit of the price, so a priced call
    is never charged nothing. Nothing only where fal gives no price at all,
    which a call is refused for before it runs.
    """
    price = fal.price(endpoint)
    if price is None:
        return None
    if billed is not None:
        return round(price.usd * billed, 6)
    estimated = fal.cost(endpoint, units)
    return estimated if estimated is not None and estimated > 0 else price.usd


def video_kilotokens(resolution: str, aspect_ratio: str, seconds: float) -> float:
    """Thousands of the tokens Seedance bills a video by: its pixels per frame, times its frames, over 1024.

    A resolution (`720p`) names the frame's short side and the aspect ratio
    its long one; `auto` is costed as 16:9, the widest frame Seedance picks.
    At 720p and 16:9 a second is 21,600 tokens.
    """
    short = VIDEO_SHORT_SIDES.get(resolution) or int(resolution.rstrip("p"))
    wide, tall = (16, 9) if aspect_ratio == "auto" else (int(side) for side in aspect_ratio.split(":"))
    pixels = short * short * max(wide, tall) / min(wide, tall)
    return pixels * VIDEO_TOKEN_FPS * seconds / 1024 / 1000


# Why fal said no


def fal_reason(detail: Any) -> str:
    """Why fal refused or failed a call, in its own words, as the person and the model read it.

    fal's input validation answers a list of entries, each with the field
    it found wrong (`loc`, under `body`), a sentence (`msg`), a kind, and a
    link to fal's documentation of that kind; a single entry comes as one
    such dict. Those read as their sentences, each after its field where
    `loc` names one beyond the body, joined: a Python repr of the list would
    show the person brackets, quotes, and a link they cannot use. Any other
    shape (a text, a dict of another form) is said as it is. The key and
    links are taken out by `Fal.told`, which every reason passes.
    """
    entries = [detail] if isinstance(detail, dict) else detail
    if not (isinstance(entries, list) and entries and all(isinstance(one, dict) and isinstance(one.get("msg"), str) for one in entries)):
        return str(detail)
    said = []
    for entry in entries:
        place = entry.get("loc")
        fields = [str(part) for part in place] if isinstance(place, list) else []
        if fields[:1] == ["body"]:
            fields = fields[1:]
        sentence = entry["msg"].strip().rstrip(".")
        said.append(f"{'.'.join(fields)}: {sentence}" if fields else sentence)
    return "; ".join(said) + "."


def link_name(url: str) -> str:
    """A link in a text fal wrote, reduced to the name of the file it reaches, else its host, any punctuation after it kept.

    A link fal echoes can carry a signature in its query, and one to fal's
    documentation is nothing the person can act on, so neither reaches them
    whole.
    """
    trail = url[len(url.rstrip(".,;:)]")):]
    parts = urlsplit(url[: len(url) - len(trail)])
    return (parts.path.rsplit("/", 1)[-1] or parts.netloc) + trail


# fal's catalog


def is_endpoint(text: str) -> bool:
    """Whether a text is an endpoint id (`ENDPOINT_ID`) with no part of dots alone, so a URL made of it stays put."""
    return bool(ENDPOINT_ID.fullmatch(text)) and all(part.strip(".") for part in text.split("/"))


def fal_url(url: str) -> bool:
    """Whether a URL is fal's own, over HTTPS: its APIs, its queue, its file storage, or its buckets on Google Cloud Storage."""
    try:
        parts = urlsplit(url)
        port = parts.port
    except ValueError:
        return False
    host = (parts.hostname or "").lower()
    if parts.scheme != "https" or port not in (None, 443) or parts.username is not None or parts.password is not None:
        return False
    if any(host == domain or host.endswith(f".{domain}") for domain in FAL_DOMAINS):
        return True
    segments = parts.path.split("/")
    return host == "storage.googleapis.com" and len(segments) > 2 and segments[1] in FAL_BUCKETS and ".." not in segments


def held_to_fal(request: httpx.Request) -> None:
    """Refuse a request to any host but fal's before it is sent: the hook both of `Fal`'s clients run on each request.

    Raises:
        RuntimeError: The request's URL is not fal's (`fal_url`).
    """
    if not fal_url(str(request.url)):
        raise RuntimeError(f"{request.url.host or 'that address'} is not fal's, so nothing was sent there")


def one_line(text: str, limit: int = DESCRIPTION_CHARACTERS) -> str:
    """A description's first sentence on one line, or as much of it as fits `limit`, cut at a word."""
    flat = " ".join(text.split())
    sentence = re.match(r"(.+?[.!?])(\s|$)", flat)
    if sentence and len(sentence.group(1)) <= limit:
        return sentence.group(1)
    if len(flat) <= limit:
        return flat
    return flat[:limit].rsplit(" ", 1)[0].rstrip(",;:") + "..."


def name_words(name: str) -> list[str]:
    """The words a field's or a type's name is made of, lowercase: `start_image_url` and `ImageFile` alike."""
    return [word.lower() for word in re.findall(r"[A-Z]?[a-z0-9]+|[A-Z]+(?![a-z])", name)]


def file_kind(words: Iterable[str]) -> str:
    """The kind of file a name's words say it holds (`FILE_WORDS`): an archive, a video, a sound, a picture, a 3D model, else a file."""
    said = set()
    for word in words:
        said.add(word)
        if word.endswith("s"):
            said.add(word[:-1])
    return next((kind for kind, nouns in FILE_WORDS if said & nouns), "file")


def typed_kind(content_type: str | None, name: str) -> str | None:
    """The kind of file its content type says, else its name's ending, or nothing where neither does."""
    typed = (content_type or "").split(";")[0].strip().lower() or (mimetypes.guess_type(name)[0] or "")
    family, _, subtype = typed.partition("/")
    if family in ("image", "video", "audio"):
        return family
    if family == "model":
        return "model"
    return "archive" if subtype in ("zip", "x-zip-compressed", "x-tar", "gzip") else None


def resolved(root: dict[str, Any], node: Any) -> dict[str, Any]:
    """A schema with its local `$ref` followed and a lone `allOf` taken as its member; `{}` where it leads nowhere."""
    for _ in range(32):
        if not isinstance(node, dict):
            return {}
        reference = node.get("$ref")
        if isinstance(reference, str):
            if not reference.startswith("#/"):
                return {}
            target: Any = root
            for part in reference[2:].split("/"):
                target = target.get(part) if isinstance(target, dict) else None
            node = target
        elif isinstance(node.get("allOf"), list) and len(node["allOf"]) == 1:
            node = node["allOf"][0]
        else:
            return node
    return {}


def alternatives(root: dict[str, Any], node: Any) -> list[dict[str, Any]]:
    """What a schema allows: each of its `anyOf` or `oneOf` but `null`, resolved, or the schema itself."""
    node = resolved(root, node)
    options = node.get("anyOf") or node.get("oneOf")
    if isinstance(options, list):
        allowed = [option for option in (resolved(root, one) for one in options) if option.get("type") != "null"]
        if allowed:
            return allowed
    return [node]


def json_kind(node: dict[str, Any]) -> str:
    """A schema's JSON type, the first but `null` where it names several."""
    kind = node.get("type")
    if isinstance(kind, list):
        kind = next((one for one in kind if one != "null"), None)
    if not kind:
        return "object" if "properties" in node else "string" if "enum" in node else "any"
    return str(kind)


def type_text(root: dict[str, Any], node: Any, depth: int = 0) -> str:
    """A field's type in a few words: `string`, `list of string`, `object (width, height) or string`."""
    texts = []
    for option in alternatives(root, node):
        kind = json_kind(option)
        if kind == "array" and depth < 2:
            texts.append(f"list of {type_text(root, option.get('items') or {}, depth + 1)}")
        elif kind == "object" and option.get("properties") and depth < 1:
            texts.append(f"object ({', '.join(option['properties'])})")
        else:
            texts.append(kind)
    return " or ".join(dict.fromkeys(texts))


def file_taken(root: dict[str, Any], name: str, node: dict[str, Any], options: list[dict[str, Any]]) -> str | None:
    """The kind of file a field takes the URL of, or nothing for a field that takes none.

    A field takes a file where it takes text, or a list of text, and its
    name ends in `url` or is a file's own noun (`input_image`), or fal marks
    it (`_fal_ui_field`), or its format is a URI. The file's kind is fal's
    mark where that is one, else what the rest of the name says
    (`file_kind`).
    """
    def text(option: dict[str, Any]) -> bool:
        kind = json_kind(option)
        return kind == "string" or (kind == "array" and json_kind(resolved(root, option.get("items"))) == "string")

    if not all(text(option) for option in options):
        return None
    marked = node.get("_fal_ui_field") or next((option["_fal_ui_field"] for option in options if option.get("_fal_ui_field")), None)
    words = name_words(name)
    addressed = bool(words) and words[-1] in ("url", "urls", "uri", "uris")
    if not (addressed or marked or words[-1:] and words[-1] in FILE_NOUNS or any(option.get("format") in ("uri", "data-url") for option in options)):
        return None
    if marked in ("image", "video", "audio"):
        return str(marked)
    return file_kind(words[:-1] if addressed else words)


def field_of(root: dict[str, Any], name: str, node: Any, required: bool) -> Field:
    """One input of an endpoint, from its property in the schema (`Field`)."""
    node = node if isinstance(node, dict) else {}
    options = alternatives(root, node)
    kind = json_kind(options[0])
    choices = next((tuple(option["enum"]) for option in options if isinstance(option.get("enum"), list)), None)
    takes = file_taken(root, name, node, options)
    summary: dict[str, Any] = {"name": name, "type": type_text(root, node), "required": required}
    if choices:
        summary["choices"] = [*choices[:SHOWN_CHOICES], *(["..."] if len(choices) > SHOWN_CHOICES else [])]
    plain = resolved(root, node)
    default = next((source["default"] for source in (node, plain) if "default" in source), None)
    if default is not None:
        summary["default"] = default
    for keyword, said in BOUNDS.items():
        bound = next((option[keyword] for option in options if keyword in option), None)
        if bound is not None and not isinstance(bound, bool):
            summary[said] = bound
    if takes:
        summary["takes"] = f"{takes} URL" + ("s" if kind == "array" else "")
    description = one_line(str(node.get("description") or plain.get("description") or ""))
    if description:
        summary["description"] = description
    return Field(name, kind, required, choices, takes, kind == "array", summary)


def holds(root: dict[str, Any], name: str, node: Any, depth: int = 0) -> tuple[str, set[str]]:
    """What a field of an endpoint's result holds, in a few words, and the kinds of file among it.

    An object with a `url` is a file, of the kind its field's name says, else
    its type's (`ImageFile`); an object whose fields hold files holds files.
    """
    option = alternatives(root, node)[0]
    kind = json_kind(option)
    if kind == "array":
        inner, kinds = holds(root, name, option.get("items") or {}, depth + 1)
        return f"list of {inner}{'s' if inner.endswith('file') else ''}", kinds
    properties = option.get("properties") if isinstance(option.get("properties"), dict) else {}
    if "url" in properties:
        file = file_kind(name_words(name))
        if file == "file":
            file = file_kind(name_words(str(option.get("title") or "")))
        return ("file" if file == "file" else f"{file} file"), {file}
    if properties and depth < 2:
        kinds: set[str] = set()
        for child, inner in properties.items():
            kinds |= holds(root, child, inner, depth + 1)[1]
        if kinds:
            return "files", kinds
    return {"string": "text", "integer": "number", "number": "number", "boolean": "true or false"}.get(kind, "data"), set()


def schema_of(endpoint: str, document: dict[str, Any]) -> Schema:
    """An endpoint's `Schema` from its OpenAPI document on fal.

    The input is the body of the queue's `POST /<endpoint>`, and the output
    the answer of its `GET /<endpoint>/requests/{request_id}`. What no call
    here can give makes the endpoint `unusable`: one with no such `POST`
    runs in real time over a connection of its own, which the queue does not
    serve; one whose body is not JSON takes an upload; and one that requires
    a path on a machine (`PATH_FIELD`) or a file's bytes asks for what a call
    here gives only as a URL.
    """
    paths = document.get("paths") if isinstance(document.get("paths"), dict) else {}
    root = {"components": document.get("components") or {}}
    submit = (paths.get(f"/{endpoint}") or {}).get("post")
    body = ((submit or {}).get("requestBody") or {}).get("content") or {}
    request = (body.get("application/json") or {}).get("schema") or {}
    result = (paths.get(f"/{endpoint}/requests/{{request_id}}") or {}).get("get") or {}
    answer = ((((result.get("responses") or {}).get("200") or {}).get("content") or {}).get("application/json") or {}).get("schema")
    shape = resolved(root, request)
    properties = shape.get("properties") if isinstance(shape.get("properties"), dict) else {}
    required = set(shape.get("required") or ())
    listed = [name for name in shape.get("x-fal-order-properties") or () if name in properties]
    ordered = [*listed, *(name for name in properties if name not in listed)]
    fields = {name: field_of(root, name, properties[name], name in required) for name in ordered}
    outputs: dict[str, str] = {}
    makes: set[str] = set()
    for name, node in (resolved(root, answer).get("properties") or {}).items():
        outputs[name], kinds = holds(root, name, node)
        makes |= kinds
    checked = {**root, "allOf": [request]}
    unusable = None
    if submit is None:
        unusable = "it runs in real time over a connection of its own, which fal's queue does not serve"
    elif body and "application/json" not in body:
        unusable = "it takes an upload, not JSON"
    else:
        for field in fields.values():
            plain = resolved(root, properties[field.name])
            if field.required and field.takes is None and PATH_FIELD.search(field.name):
                unusable = f"it requires {field.name}, a path on a machine of its own, which no call here can give"
            elif field.required and (plain.get("format") == "binary" or "contentEncoding" in plain):
                unusable = f"it requires the bytes of a file in {field.name}, where a call here gives files by URL"
            if unusable:
                break
        try:
            jsonschema.Draft202012Validator.check_schema(checked)
        except jsonschema.SchemaError as error:
            unusable = unusable or f"its schema on fal is not one an input can be checked against ({error.message[:200]})"
    return Schema(endpoint, fields, outputs, tuple(sorted(makes)), unusable, checked)


def closest(fal: Generator, query: str, categories: Collection[str] | None, leave_out: str = "") -> str:
    """fal's closest active endpoints to a query, among some categories, as a refusal names them.

    They are what fal's own search ranks first for the query, and where none
    of those fits, the first fal lists of the first category. A catalog that
    does not answer is said to be out of reach, and never fails the refusal
    this is part of.
    """
    try:
        found = [
            endpoint for endpoint in fal.models(query or None, None, SUGGESTION_SEARCH)
            if endpoint.status == "active" and endpoint.id != leave_out and (categories is None or endpoint.category in categories)
        ]
        if not found and categories:
            found = [endpoint for endpoint in fal.models(None, next(iter(categories)), SUGGESTIONS) if endpoint.status == "active"]
    except CatalogUnreachable:
        return "fal's catalog could not be searched just now"
    return "; ".join(endpoint.named() for endpoint in found[:SUGGESTIONS]) or "none, by that search; fal_models searches by other words"


def known(fal: Generator, wanted: str, categories: Collection[str] | None) -> Endpoint:
    """The catalog's entry for an endpoint id that runs.

    Raises:
        Unfit: a text that is no endpoint id, or an endpoint fal does not have or does not run, each with fal's
            closest among `categories`.
        CatalogUnreachable: fal's catalog could not be read.
    """
    if not is_endpoint(wanted):
        raise Unfit(
            f"{wanted!r} is not a fal endpoint id, which is lowercase, like openai/gpt-image-2.5/flare/edit. "
            f"fal's closest: {closest(fal, wanted, categories)}."
        )
    endpoint = fal.endpoint(wanted)
    if endpoint is None:
        raise Unfit(f"fal has no endpoint {wanted}. Its closest: {closest(fal, wanted, categories)}.")
    if endpoint.status != "active":
        raise Unfit(f"{wanted} is {endpoint.status} on fal and does not run. Its closest: {closest(fal, wanted, categories, wanted)}.")
    return endpoint


def sibling(fal: Generator, endpoint: Endpoint, made: str, kinds: Collection[str]) -> tuple[Endpoint, Schema] | None:
    """The endpoint beside one that takes references of every kind given, with its schema, or nothing.

    fal names an app's endpoints under one path, so the one that takes
    references is the same id with `/edit`, or with its last part
    (`text-to-image`) swapped for `edit` or `image-to-image`
    (`SIBLING_PARTS`). Those are looked for in a search of the catalog for
    the path they share, ahead of any other active endpoint under it that
    makes the same; where the search has none of them, each is read by its
    id. A candidate whose schema has a prompt field and a field for each
    kind is the sibling.
    """
    parts = endpoint.id.split("/")
    base = "/".join(parts[:-1]) if parts[-1].startswith("text-to-") and len(parts) > 2 else endpoint.id
    named = [f"{base}/{part}" for part in SIBLING_PARTS.get(made, ())]

    def fits(found: Endpoint | None) -> bool:
        return found is not None and found.status == "active" and found.id != endpoint.id and found.category in MADE_CATEGORIES[made]

    beside = {found.id: found for found in fal.models(base, None, SIBLING_SEARCH) if fits(found) and found.id.startswith(f"{base}/")}
    if not any(name in beside for name in named):
        beside.update({name: found for name in named if is_endpoint(name) and fits(found := fal.endpoint(name)) and found is not None})
    ranked = sorted(beside.values(), key=lambda found: named.index(found.id) if found.id in named else len(named))
    for candidate in ranked[:SIBLING_SCHEMAS]:
        try:
            schema = fal.schema(candidate.id)
        except Unfit:
            continue
        if not schema.unusable and schema.prompt() is not None and all(schema.reference(kind) for kind in kinds):
            return candidate, schema
    return None


def fitted(fal: Generator, wanted: str, made: str, kinds: Collection[str]) -> tuple[Endpoint, Schema, str | None]:
    """The endpoint a generation tool runs for the id it was given, its schema, and a line for the answer where it is another.

    The id must be the catalog's, active, and of a category the tool makes
    (`MADE_CATEGORIES`), and the endpoint must take a prompt. Where
    references of `kinds` are given and it has no field for one of them, its
    sibling that has one runs in its place (`sibling`), and the line says so.

    Raises:
        Unfit: as `known` does; an endpoint of another category, one that cannot run here or takes no
            prompt, or one with no field for the references given and no sibling with one, each with
            endpoints that fit.
        CatalogUnreachable: fal's catalog or the endpoint's schema could not be read.
    """
    categories = MADE_CATEGORIES[made]
    endpoint = known(fal, wanted, categories)
    if endpoint.category not in categories:
        raise Unfit(
            f"{endpoint.id} is {endpoint.category}, not an endpoint that makes {MADE_NOUNS[made]}: run it with fal_run, "
            f"or make them on one of fal's closest: {closest(fal, wanted, categories, wanted)}."
        )
    schema = fal.schema(endpoint.id)
    if schema.unusable:
        raise Unfit(f"{endpoint.id} cannot run here: {schema.unusable}.")
    if schema.prompt() is None:
        raise Unfit(f"{endpoint.id} takes no prompt: run it with fal_run, its input as fal_model lists it.")
    missing = [kind for kind in kinds if schema.reference(kind) is None]
    if not missing:
        return endpoint, schema, None
    found = sibling(fal, endpoint, made, kinds)
    if found is None:
        referenced = [category for category in categories if not category.startswith("text-to-")]
        raise Unfit(
            f"{endpoint.id} takes no {' or '.join(missing)} references, and fal has no endpoint beside it that does. "
            f"These take them: {closest(fal, wanted, referenced, wanted)}."
        )
    other, other_schema = found
    return other, other_schema, f"{endpoint.id} takes no references, so {other.id}, its sibling that does, ran with them."


def runnable(fal: Generator, wanted: str) -> tuple[Endpoint, Schema]:
    """An endpoint `fal_run` runs, of any category, and its schema.

    Raises:
        Unfit: as `known` does, and for an endpoint that cannot run here (`Schema.unusable`).
        CatalogUnreachable: fal's catalog or the endpoint's schema could not be read.
    """
    endpoint = known(fal, wanted, None)
    schema = fal.schema(endpoint.id)
    if schema.unusable:
        raise Unfit(f"{endpoint.id} cannot run here: {schema.unusable}.")
    return endpoint, schema


def placed(schema: Schema, role: str, value: Any) -> tuple[str, Any] | None:
    """The field one of a generation tool's arguments goes to, and its value there; nothing where it is left to the endpoint.

    See `endpoint_input` for the rules.

    Raises:
        Unfit: the endpoint has no field for it, or its field does not take the value.
    """
    field = schema.role(role)
    if role == "audio" and value is True and field is None and (preset := video_preset(schema.endpoint)) and preset.always_sound:
        return None
    spoken = {"duration_seconds": "length", "audio": "switch for a sound track of its own"}.get(role, role.replace("_", " "))
    if role == "count":
        if field is None:
            if value == 1:
                return None
            raise Unfit(f"{schema.endpoint} makes one a call and takes no count: call it {value} times.")
        return field.name, value
    if role == "aspect_ratio":
        if value == "auto" and (field is None or field.choices is None or "auto" not in field.choices):
            return None
        if field is None:
            raise Unfit(f"{schema.endpoint} takes no aspect ratio: leave it out, or give its own size field in input.")
        if field.name == "image_size" and value != "auto":
            value = SIZE_CLASSES.get(value, value)
    elif role == "duration_seconds" and field is not None:
        seconds = value * 1000 if field.name.endswith("_ms") else value
        scale = 1000 if field.name.endswith("_ms") else 1
        least, most = field.summary.get("min"), field.summary.get("max")
        if (isinstance(least, (int, float)) and seconds < least) or (isinstance(most, (int, float)) and seconds > most):
            bounds = " to ".join(f"{bound / scale:g}" for bound in (least, most) if isinstance(bound, (int, float)))
            said = f"from {bounds}" if least is not None and most is not None else f"of at {'most' if most is not None else 'least'} {bounds}"
            raise Unfit(f"{schema.endpoint} makes a length {said} seconds; {value:g} is not.")
        whole = int(seconds) if float(seconds).is_integer() else seconds
        if field.choices is not None:
            # Matched as a number and sent as the schema writes it: `8`, `"8"`, or `"8s"`
            value = next((choice for choice in field.choices if asked_number(choice) == seconds), str(whole))
        else:
            value = {"integer": round(seconds), "string": str(whole)}.get(field.kind, seconds)
    elif role == "resolution" and field is not None and field.choices is not None:
        value = next((choice for choice in field.choices if str(choice).lower() == str(value).lower()), value)
    elif role == "instrumental":
        if not value:
            return None
        value = True
    if field is None:
        raise Unfit(f"{schema.endpoint} takes no {spoken}: leave it out, or give its own field for it in input.")
    if field.choices is not None and value not in field.choices:
        raise Unfit(f"{schema.endpoint}'s {field.name} is one of {', '.join(map(str, field.choices))}; {value} is not.")
    return field.name, value


def endpoint_input(
    schema: Schema, prompt: str, urls: dict[str, list[str]], given: dict[str, Any], extra: dict[str, Any] | None
) -> dict[str, Any]:
    """The input of a generation tool's call of an endpoint, each of its arguments in the field of the schema that takes it.

    The prompt goes to the prompt field (`Schema.prompt`), and the references
    of each kind, in their order, to the field that takes files of that kind
    (`Schema.reference`): a list, as many as its schema takes, or one file
    where it takes one. Each of `given` the call set (`ROLES`: `count`,
    `aspect_ratio`, `duration_seconds`, `resolution`, `lyrics`,
    `instrumental`, `voice`, `style`, `audio`) goes to the first field of its
    role the endpoint has (`Schema.role`), as that field's type and among its
    choices (`placed`): a count of one, an `auto` aspect ratio, and an
    instrumental that is false are left to the endpoint where it has no field
    for them or its field does not take `auto`; an aspect ratio goes to an
    `image_size` as the size class nearest it (`SIZE_CLASSES`); seconds go
    to a field in milliseconds (`_ms`) as milliseconds, refused in a sentence
    past the field's bounds; and a resolution
    matches its choice whatever its case. `extra` is the call's own `input`,
    sent over the rest as given, and the whole is held to the schema
    (`checked`).

    Raises:
        Unfit: an argument the endpoint has no field for, a value its field does not take, several
            references for a field that takes one or more than its field takes, or an input `checked`
            refuses.
    """
    prompt_field = schema.prompt()
    if prompt_field is None:
        raise Unfit(f"{schema.endpoint} takes no prompt: run it with fal_run, its input as fal_model lists it.")
    arguments: dict[str, Any] = {prompt_field.name: prompt}
    for kind, sent in urls.items():
        if not sent:
            continue
        field = schema.reference(kind)
        if field is None:
            raise Unfit(f"{schema.endpoint} takes no {kind} references.")
        if not field.many and len(sent) > 1:
            raise Unfit(
                f"{schema.endpoint} takes one {kind}, in {field.name}, and {len(sent)} were given: give one, or run it "
                "with fal_run, which places files field by field."
            )
        most = field.summary.get("max_items")
        if isinstance(most, int) and len(sent) > most:
            raise Unfit(f"{schema.endpoint} takes at most {most} {kind} references, and {len(sent)} were given: leave some out.")
        arguments[field.name] = sent if field.many else sent[0]
    for role, value in given.items():
        if value is None:
            continue
        found = placed(schema, role, value)
        if found is not None:
            arguments[found[0]] = found[1]
    return checked(schema, {**arguments, **(extra or {})})


def checked(schema: Schema, arguments: dict[str, Any]) -> dict[str, Any]:
    """An input once its schema finds nothing wrong with it, with the endpoint's files asked for by URL.

    An endpoint whose `sync_mode` is a switch hands its files back inline
    while it is on, and the files are kept from their URLs, so it is set off.

    Raises:
        Unfit: an input that turns `sync_mode` on, or one the schema refuses (`Schema.problems`), with
            each thing wrong with it.
    """
    sync = schema.fields.get(SYNC_FIELD)
    if sync is not None and sync.kind == "boolean":
        if arguments.get(SYNC_FIELD) is True:
            raise Unfit("sync_mode hands the files back inline, and they are kept from their URLs: leave it out.")
        arguments = {**arguments, SYNC_FIELD: False}
    problems = schema.problems(arguments)
    if problems:
        raise Unfit(
            f"That input does not fit {schema.endpoint}, so nothing was spent: {'; '.join(problems)}. "
            "fal_model lists its inputs."
        )
    return arguments


def file_fields(schema: Schema, references: dict[str, list[str]], given: dict[str, Any]) -> dict[str, Field]:
    """The fields a `fal_run` call places library files in, by name, each one that takes a file's URL.

    Raises:
        Unfit: a field the endpoint does not have or that takes no file, one the call's `input` sets too, or
            one given no tags, or several where it takes one file.
    """
    fields = {}
    for name, tags in references.items():
        field = schema.fields.get(name)
        if field is None or field.takes is None:
            taking = ", ".join(f"{one.name} ({one.summary['takes']})" for one in schema.fields.values() if one.takes)
            raise Unfit(f"references.{name}: {schema.endpoint} has no input of that name that takes a file; those that do: {taking or 'none'}.")
        if name in given:
            raise Unfit(f"{name} is in both input and references: give it once.")
        if not tags or (not field.many and len(tags) > 1):
            raise Unfit(f"references.{name} takes {'tags' if field.many else 'one tag'}, and {len(tags)} were given.")
        fields[name] = field
    return fields


def output_files(result: Any, sent: Collection[str] = ()) -> list[Made]:
    """Every file an endpoint's result holds, wherever its fields put it, once each, in the result's order.

    A file is an object with a `url` (fal's File, whose other fields are not
    files of their own), or a URL under a name that ends in `url`. Its kind
    is what its content type or its name's ending says, else the words of
    where it is (`file_kind`). A URL the call sent (a reference the result
    repeats) is none of its files.
    """
    found: dict[str, Made] = {}

    def add(url: str, where: str, content_type: Any, name: Any, width: Any, height: Any) -> None:
        if url in found or url in sent:
            return
        typed = typed_kind(content_type if isinstance(content_type, str) else None, str(name or urlsplit(url).path))
        kind = typed or file_kind(word for part in re.split(r"[.\[\]]", where) for word in name_words(part))
        sized = isinstance(width, int) and isinstance(height, int)
        found[url] = Made(where, url, kind, width * height if sized else None)

    def walk(node: Any, where: str, name: str) -> None:
        if isinstance(node, dict):
            if isinstance(node.get("url"), str):
                add(node["url"], where, node.get("content_type"), node.get("file_name"), node.get("width"), node.get("height"))
                return
            for key, value in node.items():
                walk(value, f"{where}.{key}" if where else str(key), str(key))
        elif isinstance(node, list):
            for place, value in enumerate(node):
                walk(value, f"{where}[{place}]", name)
        elif isinstance(node, str) and name_words(name)[-1:] in (["url"], ["urls"]) and node.startswith(("https://", "http://")):
            add(node, where, None, None, None, None)

    walk(result, "", "")
    return list(found.values())


def made_units(result: Any, files: list[Made]) -> dict[str, float]:
    """What one call of an endpoint made, in the units fal prices endpoints by, as far as its result says.

    Its pictures and videos are counted, and the pictures' megapixels added
    up where the result gives each one's size; a length is the result's
    `duration` in seconds, and in minutes. They estimate a call only where
    fal did not say what it billed (`call_cost`); a call priced in another
    unit is left to fal's estimate of a call (`Fal.cost`).
    """
    units: dict[str, float] = {}
    for kind in ("image", "video"):
        count = sum(1 for made in files if made.kind == kind)
        if count:
            units[kind] = float(count)
    sizes = [made.pixels for made in files if made.kind == "image"]
    if sizes and all(size is not None for size in sizes):
        units["megapixel"] = sum(size or 0 for size in sizes) / 1_000_000
    duration = result.get("duration") if isinstance(result, dict) else None
    if isinstance(duration, (int, float)) and not isinstance(duration, bool) and duration > 0:
        units["second"] = float(duration)
        units["minute"] = duration / 60
    return units


# The pixels of fal's named image sizes (`image_size`), by which a call asks for megapixels before it runs
SIZE_PIXELS = {
    "square_hd": 1024 * 1024, "square": 512 * 512, "portrait_4_3": 768 * 1024, "portrait_16_9": 576 * 1024,
    "landscape_4_3": 1024 * 768, "landscape_16_9": 1024 * 576,
}


def asked_number(value: Any) -> float | None:
    """A count or a length as an input states it: a number, or a string that starts with one (`"5"`, `"5s"`)."""
    if isinstance(value, bool):
        return None
    if isinstance(value, (int, float)):
        return float(value)
    if isinstance(value, str):
        found = re.match(r"\s*(\d+(?:\.\d+)?)", value)
        return float(found.group(1)) if found else None
    return None


def asked_units(arguments: dict[str, Any], made: str) -> dict[str, float]:
    """What a call asks an endpoint to make, in the units fal prices endpoints by, read from its whole input before it runs.

    This is what a call reserves and holds perk room by (`agent.Agent.reserve`),
    so it reads the input the endpoint is sent, the agent's own fields merged
    in, never one argument beside it: a count is the first of `COUNT_FIELDS`
    given (one where none is), times `batch_size` where given; a length the
    first of `DURATION_FIELDS`, in seconds (a field in milliseconds divided);
    megapixels the count times the pixels of `image_size`, a preset's or its
    width and height. `made` is what the endpoint makes (`image`, `video`);
    any other kind counts its length alone.
    """
    count = next((asked_number(arguments[name]) for name in COUNT_FIELDS if name in arguments), None) or 1.0
    batch = asked_number(arguments.get("batch_size"))
    if batch and batch > 0:
        count *= batch
    units: dict[str, float] = {}
    if made == "image":
        units = {"image": count, "unit": count}
        size = arguments.get("image_size")
        pixels = SIZE_PIXELS.get(size) if isinstance(size, str) else None
        if isinstance(size, dict):
            width, height = asked_number(size.get("width")), asked_number(size.get("height"))
            pixels = int(width * height) if width and height else None
        if pixels:
            units["megapixel"] = count * pixels / 1_000_000
    elif made == "video":
        units = {"video": count}
    for name in DURATION_FIELDS:
        seconds = asked_number(arguments.get(name))
        if seconds is not None and seconds > 0:
            seconds = seconds / 1000 if name.endswith("_ms") else seconds
            units |= {"second": seconds * (count if made == "video" else 1), "minute": seconds / 60}
            break
    return units


class PriceBook(Protocol):
    """Where the prices fal gave are kept, beyond one client, for `Fal.prices`."""

    def kept(self, endpoints: Collection[str]) -> dict[str, tuple[Price, float]]:
        """The kept price of each of these endpoints that has one, with its age in seconds."""

    def keep(self, prices: dict[str, Price]) -> None:
        """Keep these prices as fal gave them now, each replacing what was kept of its endpoint."""


class MemoryPrices:
    """A price book held by one client, for as long as it runs: `Fal`'s where it is handed none."""

    def __init__(self) -> None:
        self.prices: dict[str, tuple[Price, float]] = {}
        self.lock = threading.Lock()

    def kept(self, endpoints: Collection[str]) -> dict[str, tuple[Price, float]]:
        """The kept price of each of these endpoints that has one, with its age in seconds."""
        now = time.monotonic()
        with self.lock:
            return {endpoint: (self.prices[endpoint][0], now - self.prices[endpoint][1]) for endpoint in endpoints if endpoint in self.prices}

    def keep(self, prices: dict[str, Price]) -> None:
        """Keep these prices as fal gave them now."""
        now = time.monotonic()
        with self.lock:
            self.prices.update({endpoint: (price, now) for endpoint, price in prices.items()})


class Fal:
    """fal's queue API, pricing API, and catalog, with a key (`FAL_KEY`).

    Both clients hold every request they make, redirects included, to fal's
    own hosts (`held_to_fal`). `transport` stands in for the network in a
    test. What fal says of its catalog is kept for `CATALOG_SECONDS`
    (`remembered`), and a price it gave in `book` for longer (`prices`),
    in this client's memory where it is handed no book; two calls that ask at
    once may both ask fal, and neither waits on the other.
    """

    def __init__(self, key: str, transport: httpx.BaseTransport | None = None, book: PriceBook | None = None) -> None:
        hooks = {"request": [held_to_fal]}
        self.key = key
        self.http = httpx.Client(timeout=60, headers={"Authorization": f"Key {key}"}, transport=transport, event_hooks=hooks)
        # Results and schemas are public on fal's hosts: fetched without the key, which goes only to fal's APIs
        self.files = httpx.Client(timeout=300, follow_redirects=True, transport=transport, event_hooks=hooks)
        self.answers: dict[tuple[str, ...], tuple[float, Any]] = {}
        self.book: PriceBook = book or MemoryPrices()
        # How a wait fal's pricing API asks for is waited, which a test replaces
        self.sleep: Callable[[float], None] = time.sleep
        self.queue_sleep: Callable[[float], None] = time.sleep
        self.lock = threading.Lock()

    def run(
        self, model: str, arguments: dict[str, Any], alive: Callable[[], bool], limit_seconds: float
    ) -> tuple[dict[str, Any], float | None]:
        """Submit a generation and poll it until it ends: fal's result, and the units fal billed for it.

        The units are what the answer to the result's request says
        (`BILLED_HEADER`, `billed_units`), which fal's other answers do not
        carry; nothing where it does not say them.

        Raises:
            GenerationStopped: `alive` said to stop; the request was canceled.
            ValueError: `model` is no endpoint id (`is_endpoint`), so no URL was made of it.
            RuntimeError: fal refused the request, reported it failed, or it outlasted `limit_seconds`; or fal
                answered with an address that is not its own (`held_to_fal`).
        """
        return self.resume(self.submit(model, arguments), alive, limit_seconds)

    def submit(self, model: str, arguments: dict[str, Any]) -> fal_queue.QueueHandle:
        """Send a queue submission once and return the private handle to be kept before polling.

        A call whose film opens with a board (`boarded`) is sent with the
        board's time at its front (`board.led`); the caller's arguments stay
        in the film's own time.
        """
        if not is_endpoint(model):
            raise ValueError("The model is not a fal endpoint id.")
        if boarded(model, arguments):
            arguments = board.led(arguments)
        try:
            return fal_queue.submit(self.http, model, arguments)
        except fal_queue.QueueError as error:
            raise self.said(error) from None

    def resume(
        self, handle: fal_queue.QueueHandle, alive: Callable[[], bool], limit_seconds: float,
    ) -> tuple[dict[str, Any], float | None]:
        """Wait for an existing fal request without another paid submission."""
        try:
            return fal_queue.wait(self.http, handle, alive, limit_seconds, self.queue_sleep, billed_units, BILLED_HEADER)
        except fal_queue.QueueError as error:
            raise self.said(error) from None

    def download(self, url: str, limit_bytes: int) -> tuple[bytes, str]:
        """A result's bytes and their content type, from fal's storage, read no further than `limit_bytes`.

        Raises:
            TooLarge: the file is larger, by what fal says of it or by what was read; nothing of it is kept.
            httpx.HTTPError: fal's storage did not hand it over.
            RuntimeError: the URL, or one it redirects to, is not fal's (`held_to_fal`).
        """
        name = urlsplit(url).path.rsplit("/", 1)[-1] or "a file"
        with self.files.stream("GET", url) as response:
            response.raise_for_status()
            declared = response.headers.get("content-length", "")
            if declared.isdigit() and int(declared) > limit_bytes:
                raise TooLarge(name)
            data = bytearray()
            for chunk in response.iter_bytes():
                data += chunk
                if len(data) > limit_bytes:
                    raise TooLarge(name)
            content_type = response.headers.get("content-type", "application/octet-stream").split(";")[0]
        return bytes(data), content_type

    def cost(self, model: str, units: dict[str, float]) -> float | None:
        """fal's estimate of a call's cost: its price per unit times the call's units of that kind.

        `units` counts what the call made, or will make, by unit name, in the
        singular fal's price names (`image`, `unit` for a model priced per
        output, `1000 token` for a video priced in tokens); a model priced in
        another unit, or in a bare unit of cost (`Price.counts_dollars`), whose
        units no count here can stand for, is estimated by fal from past
        calls. It is what a person
        is told before a call, and what a finished call is charged only where
        fal did not say what it billed (`call_cost`); an estimate fal does not
        give is left out, and so is one of nothing or less, which is what fal's
        estimate from past calls says of an endpoint it has no past calls of,
        not a price.
        """
        price = self.price(model)
        if price is None:
            return None
        counted = counted_cost(price, units)
        if counted is not None:
            return counted
        try:
            response = self.http.post(
                f"{PLATFORM_URL}/models/pricing/estimate",
                json={"estimate_type": "historical_api_price", "endpoints": {model: {"call_quantity": 1}}},
            )
            response.raise_for_status()
            estimated = round(float(response.json()["total_cost"]), 4)
        except (httpx.HTTPError, RuntimeError, KeyError, TypeError, ValueError):
            return None
        return estimated if estimated > 0 else None

    def models(self, query: str | None, category: str | None, limit: int) -> list[Endpoint]:
        """fal's catalog searched for words and a category, in fal's order, retired endpoints among them.

        Raises:
            CatalogUnreachable: fal did not answer with its catalog.
        """
        params: dict[str, Any] = {"limit": limit, **({"q": query} if query else {}), **({"category": category} if category else {})}

        def ask() -> list[Endpoint]:
            listed = self.read(self.http, f"{PLATFORM_URL}/models", params)
            try:
                return [Endpoint.listed(model) for model in (listed or {}).get("models") or []]
            except (AttributeError, KeyError, TypeError) as error:
                raise CatalogUnreachable(f"fal's catalog answered with something else: {error}") from error

        return self.remembered(("models", query or "", category or "", str(limit)), ask)

    def listing(self, category: str) -> list[Endpoint]:
        """Every active entry of one category, page by page (`LISTING_PAGE` a page, at most `LISTING_PAGES`), kept an hour.

        Raises:
            CatalogUnreachable: fal did not answer with its catalog.
        """

        def ask() -> list[Endpoint]:
            found: list[Endpoint] = []
            params: dict[str, Any] = {"category": category, "limit": LISTING_PAGE}
            for _ in range(LISTING_PAGES):
                listed = self.read(self.http, f"{PLATFORM_URL}/models", params)
                try:
                    found += [Endpoint.listed(model) for model in (listed or {}).get("models") or []]
                    cursor = (listed or {}).get("next_cursor") if (listed or {}).get("has_more") else None
                except (AttributeError, KeyError, TypeError) as error:
                    raise CatalogUnreachable(f"fal's catalog answered with something else: {error}") from error
                if not cursor:
                    break
                params = {**params, "cursor": cursor}
            return [endpoint for endpoint in found if endpoint.status == "active"]

        return self.remembered(("listing", category), ask)

    def endpoint(self, endpoint: str) -> Endpoint | None:
        """The catalog's entry for an endpoint id, whatever its status, or nothing where fal has none.

        Raises:
            CatalogUnreachable: fal did not answer with its catalog.
        """
        if not is_endpoint(endpoint):
            return None

        def ask() -> Endpoint | None:
            listed = self.read(self.http, f"{PLATFORM_URL}/models", {"endpoint_id": endpoint})
            models = (listed or {}).get("models") if isinstance(listed, dict) else None
            return next((Endpoint.listed(model) for model in models or [] if model.get("endpoint_id") == endpoint), None)

        return self.remembered(("endpoint", endpoint), ask)

    def schema(self, endpoint: str) -> Schema:
        """An endpoint's inputs and outputs, from its OpenAPI schema on fal (`schema_of`).

        Raises:
            Unfit: fal has no schema for it.
            CatalogUnreachable: fal did not answer.
        """
        if not is_endpoint(endpoint):
            raise Unfit(f"{endpoint!r} is not a fal endpoint id.")

        def ask() -> Schema:
            document = self.read(self.files, SCHEMA_URL, {"endpoint_id": endpoint})
            if not isinstance(document, dict):
                raise Unfit(f"fal has no schema for {endpoint}.")
            return schema_of(endpoint, document)

        return self.remembered(("schema", endpoint), ask)

    def prices(self, endpoints: Collection[str]) -> dict[str, Price]:
        """fal's price of each of these endpoints that has one, those not known within the hour asked for at once.

        A call is never run without a price (`call_cost`), so what fal gave is
        kept in the price book (`book`). An endpoint not answered in this
        client's memory within `CATALOG_SECONDS` is read from the book, and a
        price kept there within the hour is taken as fal's answer, with no
        request to fal; the rest are asked of fal, and what it prices is kept.
        Where fal's pricing API does not answer, a kept price stands however
        old. An endpoint fal answers with no price for is not priced, whatever
        the book holds, which is read again only when fal gives no answer. fal
        refuses a request for several where it prices one of them not at all,
        so such an answer is kept for none of them, and each stands on its
        kept price.
        """
        known: dict[str, Price] = {}
        unknown = []
        for endpoint in dict.fromkeys(endpoints):
            recalled = self.recalled(("price", endpoint))
            if recalled is not None:
                if recalled[0] is not None:
                    known[endpoint] = recalled[0]
            elif is_endpoint(endpoint):
                unknown.append(endpoint)
        kept = self.book.kept(unknown) if unknown else {}
        wanted = []
        for endpoint in unknown:
            price, age = kept.get(endpoint, (None, CATALOG_SECONDS))
            if price is not None and age < CATALOG_SECONDS:
                self.remember(("price", endpoint), price, age)
                known[endpoint] = price
            else:
                wanted.append(endpoint)
        if not wanted:
            return known
        listed = self.asked_prices(wanted)
        if listed is None:
            return {**known, **{endpoint: kept[endpoint][0] for endpoint in wanted if endpoint in kept}}
        priced = {endpoint: listed[endpoint] for endpoint in wanted if endpoint in listed}
        if priced:
            self.book.keep(priced)
        for endpoint in wanted:
            self.remember(("price", endpoint), listed.get(endpoint))
            if endpoint in listed:
                known[endpoint] = listed[endpoint]
        return known

    def asked_prices(self, wanted: list[str]) -> dict[str, Price] | None:
        """fal's pricing API's answer for these endpoints, those it does not price left out, or nothing where it gave none.

        Where it asks to be asked again later (429), it is, after the wait
        its `retry-after` names, until the waits would pass
        `PRICE_WAIT_SECONDS` in all: it refuses a key a few requests in
        quick succession, and a call waits on its price.
        """
        waited = 0.0
        while True:
            try:
                response = self.http.get(f"{PLATFORM_URL}/models/pricing", params=[("endpoint_id", endpoint) for endpoint in wanted])
                if response.status_code == 404:
                    return None if len(wanted) > 1 else {}
                if response.status_code != 429:
                    response.raise_for_status()
                    return {
                        str(price["endpoint_id"]): Price(float(price["unit_price"]), str(price["unit"]).lower().rstrip("s"))
                        for price in response.json()["prices"]
                    }
            except (httpx.HTTPError, RuntimeError, KeyError, TypeError, ValueError):
                return None
            said = response.headers.get("retry-after", "")
            wait = (float(said) if said.replace(".", "", 1).isdigit() else 0.0) or PRICE_RETRY_SECONDS
            if waited + wait > PRICE_WAIT_SECONDS:
                return None
            self.sleep(wait)
            waited += wait

    def price(self, endpoint: str) -> Price | None:
        """fal's price of one endpoint, or nothing where it gives none, or does not answer and never did (`prices`)."""
        return self.prices([endpoint]).get(endpoint)

    def read(self, client: httpx.Client, url: str, params: dict[str, Any]) -> Any:
        """fal's JSON answer to a GET of its catalog, or nothing where it has no such thing (404).

        Raises:
            CatalogUnreachable: fal did not answer, or not with JSON.
        """
        try:
            response = client.get(url, params=params)
            if response.status_code == 404:
                return None
            response.raise_for_status()
            return response.json()
        except (httpx.HTTPError, RuntimeError, ValueError) as error:
            raise CatalogUnreachable(self.scrubbed(str(error) or type(error).__name__)) from error

    def remembered(self, question: tuple[str, ...], ask: Callable[[], Any]) -> Any:
        """fal's answer to a question asked within `CATALOG_SECONDS`, else its answer now, kept for the next to ask."""
        kept = self.recalled(question)
        if kept is not None:
            return kept[0]
        answer = ask()
        self.remember(question, answer)
        return answer

    def recalled(self, question: tuple[str, ...]) -> tuple[Any] | None:
        """fal's answer to a question within `CATALOG_SECONDS`, as a one-element tuple, or nothing where there is none."""
        with self.lock:
            kept = self.answers.get(question)
        return (kept[1],) if kept is not None and time.monotonic() - kept[0] < CATALOG_SECONDS else None

    def remember(self, question: tuple[str, ...], answer: Any, age: float = 0.0) -> None:
        """Keep fal's answer to a question, given `age` seconds ago, the oldest answers going once there are `CATALOG_ANSWERS`."""
        with self.lock:
            self.answers[question] = (time.monotonic() - age, answer)
            if len(self.answers) > CATALOG_ANSWERS:
                for stale in sorted(self.answers, key=lambda one: self.answers[one][0])[: len(self.answers) - CATALOG_ANSWERS]:
                    del self.answers[stale]

    def scrubbed(self, text: str) -> str:
        """A text fal or the network wrote, with the key left out wherever it was echoed."""
        return text.replace(self.key, "[key]") if self.key else text

    def told(self, detail: Any) -> str:
        """Why fal refused or failed a call (`fal_reason`), with the key left out and each link reduced (`link_name`)."""
        return self.scrubbed(LINK.sub(lambda found: link_name(found.group(0)), fal_reason(detail)))

    def said(self, error: fal_queue.QueueError) -> fal_queue.QueueError:
        """A queue failure with fal's own account of it after its message, where fal gave one.

        The queue classifies a failure and keeps the provider's words out of
        its message (`fal_queue.rejected`), since it holds no key to take
        out of them. Here the key is known, so what fal said of refused
        inputs or a failed request (`QueueError.detail`) is added as `told`
        reads it, no longer than `REASON_CHARS`: the field and the sentence
        are what the person and the model correct the request from.
        """
        if error.detail:
            error.args = (f"{error} fal said: {self.told(error.detail)[:REASON_CHARS]}",)
        return error
