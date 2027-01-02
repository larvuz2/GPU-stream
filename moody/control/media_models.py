# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The video and image models a person chooses from: which are offered, their names and limits, and which makes what.

A person picks a video model and an image model in Settings (`video_model`,
`image_model`; `""` leaves it to Moody, whose choices are
`generation.DEFAULT_VIDEO_MODEL` and `DEFAULT_IMAGE_MODEL`). What they pick
is a preset's name (`kling-draft`) or an endpoint id of the provider's
catalog. Nothing this module hands a person holds the provider's name, an
endpoint id shown as a name, a link, or a price.

**The list** (`listing`) is the live catalog folded into families: an app's
endpoints for words, for one picture, and for several are one model, told apart
by the job segment of their ids (`family_of`). Presets stand in place of their
families. A family's name is made from its id (`family_name`) and corrected by
a small table, since the catalog's own display names are a job's ("... Image to
Video") and uneven. Tools that make no picture or film (upscalers, layer
splitters, and the like, `TOOLS`) and families that could not be run here
(`LEFT_OUT`) are not listed. A name appears once. The catalog is read by
category, an hour at a time (`Fal.listing`); where it cannot be read the last
copy that was read stands, and where none was, the presets alone.

**Saving a choice** (`check`) holds the endpoint to its schema, with the
smallest input it is called with (`runs`), and asks no price: the pricing
service refuses a run of requests for half a minute, and a call that needs a
price asks for it (`own_offer`).

**Who makes a call** that names no model (`settle`): the person's model, then
Moody's, then the one that takes what the others cannot, the first that fits
what the call gives (`fits`). A film with a recorded voice, a reference clip,
over nine pictures, or no sound goes to Happy Wan by itself, and the agent is
told so in one line. A resolution the model lacks never changes the model: its
own is used, and said. Neither does a length it does not make, short of its
longest: the next one up is made, and said (`Offer.length`).

An `Offer` is what a model takes and makes. A preset's is written in the
preset (`preset_offer`, no network); an endpoint's is read from its schema
(`endpoint_offer`). The longest prompt a model takes is part of it, since a
film's full prompt is longer than many models take (`counted_characters`). A
take's card holds offers as `Offer.as_data` (the models
it may be switched to), and `Offer.from_data` reads them back.

**What a generation tool's line prints** on the page passes `shown`, which
names models where an endpoint id stood and says nothing of the provider. Any
other line that is about an endpoint is written with `name_of`.
"""

from __future__ import annotations

import dataclasses
import math
import re
import weakref
from concurrent.futures import ThreadPoolExecutor
from dataclasses import dataclass, field
from typing import Any, Iterable, Mapping

from generation import (
    DEFAULT_IMAGE_MODEL, DEFAULT_VIDEO_MODEL, IMAGE_ASPECT_RATIOS, IMAGE_MODELS, IMAGE_PRESETS, IMAGE_REFERENCES,
    IMAGE_RESOLUTION, IMAGE_RESOLUTIONS, KLING, KLING_FRAME, KLING_PROMPT_CHARACTERS, KLING_WORDS, MODEL_NAMES, VIDEO_ASPECT_RATIOS, VIDEO_LONGEST, VIDEO_MODELS, VIDEO_PRESETS,
    VIDEO_REFERENCES, VIDEO_RESOLUTIONS, VIDEO_SHORTEST, CatalogUnreachable, Endpoint, Generator, Schema, Unfit,
    asked_number, endpoint_input, is_endpoint, listed_words, preset_named,
)

# The kinds of model a person chooses, each with the catalog categories it is listed from
CATEGORIES = {"video": ("text-to-video", "image-to-video"), "image": ("text-to-image", "image-to-image")}
DEFAULTS = {"video": DEFAULT_VIDEO_MODEL, "image": DEFAULT_IMAGE_MODEL}
# What a scheduled run's calls that name none are made with where they chose none. Its video is made in one pass at 720p,
# which posts as it is: a draft is for a person to look at before its full quality is made, and nobody is there to look
SCHEDULED_DEFAULTS = {**DEFAULTS, "video": "happy-wan"}
# The setting of a person each kind's choice is kept in
SETTINGS = {"video": "video_model", "image": "image_model"}
# The names that are presets, by what they make
PRESETS = {"video": (*VIDEO_PRESETS, *VIDEO_MODELS), "image": (*IMAGE_MODELS, *IMAGE_PRESETS)}
# The most references of a kind a list field takes where its schema states no number
UNSTATED_MOST = 30
# The clips and sounds Seedance's reference endpoint takes, as its documentation states them
SEEDANCE_CLIPS = SEEDANCE_SOUNDS = 10
# The most characters of the prompt a take is sent as, which is what Happy Wan's endpoints take (the `maxLength` of
# `prompt` in its schema), so a long text a person wrote fits whole in one beat. A model may take less (`Offer`)
PROMPT_CHARACTERS = 25_000
# The models that count a prompt's characters outside English heavier (`KLING_PROMPT_CHARACTERS`)
KLING_MODELS = frozenset({"kling-draft", "kling", KLING, KLING_WORDS, KLING_FRAME})

# The last part of an endpoint id that says what the call starts from: words, one picture, several, or something else
VIDEO_JOBS = {
    "text-to-video": "words", "image-to-video": "picture", "reference-to-video": "pictures",
    "references-to-video": "pictures", "ingredients-to-video": "pictures", "ingredient": "pictures",
    "elements": "pictures", "first-last-frame-to-video": "", "keyframes-to-video": "", "start-end-to-video": "",
    "video-to-video": "", "audio-to-video": "", "identity-to-video": "",
}
IMAGE_JOBS = {"text-to-image": "words", "image-to-image": "pictures", "edit": "pictures", "edit-image": "pictures"}
# Endpoints that are tools on a picture or a film rather than a model that makes one
TOOLS = re.compile(
    r"(^|[/-])(lora|loras|effects|transition|digital-twin|video-agent|avatars?|ai-avatar|avatar\d+|fabric|loop|looping|"
    r"lipsync|lip-sync|swap|template|realtime|vector|rgbd|svg|inpaint|inpainting|outpaint|redux|canny|depth|controlnet|"
    r"control|layer|layers|layerize|vectorize|rmbg|image-sr|marigold|tiling|material|relight|segment|upsample|upscale|"
    r"remove|try-on|tryon|vton|trainer|stream|streaming|ffmpeg-api|omnihuman|long-image|style|styles|background|product|"
    r"character|face|iris360|webhook|turbo-vector|json|structured-instruction|decomposition|perception|erase|expand|"
    r"fill|mask|reframe|headshot|logo|sprite|texture|pose|sketch|region|recolor|colorize|restore|deblur|dereflection|"
    r"enhance)([/-]|$)"
)
# Families that could not be run here when the list was made: no prompt, no length that can be set or known, no price, or
# a field of their own that a call from words does not fill (a finetune's id, a picture to start from)
LEFT_OUT = frozenset({
    "fal-ai/kandinsky6-pro",
    "fal-ai/longcat-video",
    "fal-ai/longcat-video/distilled",
    "fal-ai/ltx-2.3-22b",
    "fal-ai/ltx-2.3-22b/distilled",
    "fal-ai/ltx-2.3-quality",
    "fal-ai/ltx-video",
    "fal-ai/ltx-video-13b-distilled",
    "fal-ai/ltxv-13b-098-distilled",
    "fal-ai/minimax/hailuo-02/pro",
    "fal-ai/minimax/hailuo-2.3/pro",
    "fal-ai/minimax/video-01",
    "fal-ai/minimax/video-01-director",
    "fal-ai/minimax/video-01-live",
    "fal-ai/ovi",
    "fal-ai/pixverse/v3.5/fast",
    "fal-ai/pixverse/v4.5/fast",
    "fal-ai/pixverse/v4/fast",
    "fal-ai/vidu",
    "fal-ai/vidu/q1",
    "fal-ai/flux-pro/v1.1-ultra-finetuned",
    "fal-ai/illusion-diffusion",
})

# Words of an id that are not written by capitalizing their first letter
WORDS = {
    "minimax": "MiniMax", "ltx": "LTX", "ltxv": "LTXV", "heygen": "HeyGen", "pixverse": "PixVerse", "gpt": "GPT",
    "xai": "xAI", "hd": "HD", "ai": "AI", "us": "US", "longcat": "LongCat", "hidream": "HiDream", "omnigen": "OmniGen",
    "sdxl": "SDXL", "sd": "SD", "ovi": "Ovi", "mai": "MAI", "moss": "MOSS", "cogview4": "CogView 4", "dreamo": "DreamO",
    "ernie": "ERNIE", "srpo": "SRPO",
}
# Names the words of an id do not make, by family
RENAMED = {
    "luma/agent/ray/v3.2": "Luma Ray 3.2",
    "luma/agent/uni-1/v1": "Luma Uni-1",
    "luma/agent/uni-1/v1/max": "Luma Uni-1 Max",
    "fal-ai/wan-25-preview": "Wan 2.5",
    "fal-ai/gemini-25-flash-image": "Gemini 2.5 Flash Image",
    "fal-ai/gemini-3.1-flash-image-preview": "Gemini 3.1 Flash Image",
    "fal-ai/gemini-3-pro-image-preview": "Gemini 3 Pro Image",
    "fal-ai/stable-diffusion-v35-large": "Stable Diffusion 3.5 Large",
    "fal-ai/fast-sdxl": "Stable Diffusion XL",
    "fal-ai/fast-lightning-sdxl": "Stable Diffusion XL Lightning",
}
# Who makes a model, by the owner of its id
OWNERS = {
    "alibaba": "Alibaba", "baidu": "Baidu", "blackforestlabs": "Black Forest Labs", "bria": "Bria",
    "bytedance": "ByteDance", "google": "Google", "heygen": "HeyGen", "ideogram": "Ideogram", "kandinsky": "Sber",
    "kling": "Kuaishou", "krea": "Krea", "lightricks": "Lightricks", "luma": "Luma", "meta": "Meta",
    "microsoft": "Microsoft", "minimax": "MiniMax", "openai": "OpenAI", "pixverse": "PixVerse", "recraft": "Recraft",
    "sand-ai": "Sand AI", "wan": "Alibaba", "xai": "xAI",
}
# Who makes a model of an owner that hosts others', by how its app's name starts
MAKERS = (
    ("veo", "Google"), ("imagen", "Google"), ("gemini", "Google"), ("nano-banana", "Google"), ("flux", "Black Forest Labs"),
    ("kling", "Kuaishou"), ("kolors", "Kuaishou"), ("seedream", "ByteDance"), ("seedance", "ByteDance"),
    ("bytedance", "ByteDance"), ("wan", "Alibaba"), ("qwen", "Alibaba"), ("happy", "Alibaba"), ("z-image", "Alibaba"),
    ("hunyuan", "Tencent"), ("ltx", "Lightricks"), ("stable-diffusion", "Stability AI"), ("fast-sdxl", "Stability AI"),
    ("fast-lightning-sdxl", "Stability AI"), ("pixverse", "PixVerse"), ("vidu", "Shengshu"), ("sora", "OpenAI"),
    ("gpt", "OpenAI"), ("grok", "xAI"), ("recraft", "Recraft"), ("ideogram", "Ideogram"), ("bria", "Bria"),
    ("minimax", "MiniMax"), ("hailuo", "MiniMax"), ("luma", "Luma"), ("ray", "Luma"), ("cosmos", "NVIDIA"),
    ("sana", "NVIDIA"), ("longcat", "Meituan"), ("kandinsky", "Sber"), ("hidream", "HiDream"), ("krea", "Krea"),
    ("ernie", "Baidu"),
)
# The rows the list puts first, in order: presets by name, and endpoints of the catalog by the id of their words endpoint
FEATURED = {
    "video": (
        "kling-draft", "kling", "happy-wan", "bytedance/seedance-2.6/text-to-video", "standard", "fast", "long",
        "minimax/h3-max/text-to-video", "fal-ai/veo3.1", "blackforestlabs/flux-3.1/text-to-video",
    ),
    "image": (
        "nano-banana-2", "best", "storyboard", "quick", "openai/gpt-image-2.6/sunburst/text-to-image",
        "google/nano-banana-lite", "ideogram/v4.6", "blackforestlabs/flux-3.1/text-to-image",
    ),
}
# The families the presets stand for, which are not listed a second time
PRESET_FAMILIES = {
    "video": frozenset({
        "kling/v4.5-preview", "alibaba/happy-wan", "meta/muse-video-2", "bytedance/seedance-2.5", "bytedance/seedance-2.5/flash",
    }),
    "image": frozenset({"fal-ai/nano-banana-pro", "fal-ai/nano-banana-2", "meta/muse-image-2", "google/nano-banana-3"}),
}
# What a preset's row says under its name
NOTES = {"kling-draft": "Quick drafts, finished in 1080p", "kling": "1080p"}
ONE_PICTURE, WORDS_ONLY, FROM_PICTURES = "Takes one picture", "Words only", "Starts from pictures"
# Who makes each preset
PRESET_MAKERS = {
    "kling-draft": "Kuaishou", "kling": "Kuaishou", "happy-wan": "Alibaba", "long": "Meta", "h3-max": "MiniMax", "standard": "ByteDance",
    "fast": "ByteDance", "draft": "ByteDance", "nano-banana-2": "Google", "best": "Google", "quick": "Meta",
    "storyboard": "Google",
}


@dataclass(frozen=True)
class Offer:
    """What a model takes and makes.

    `seconds` is the shortest and longest it makes, `(0, 0)` where that is not
    stated (a picture model). `resolutions` are the ones it makes and
    `resolution` the one it makes where none is asked for, `""` for a model
    with no such setting. `shapes` are the aspect ratios it takes. `pictures`,
    `clips`, and `sounds` are the most references of each kind, and `silent`
    says it can make a video with no sound. `lengths` are the only lengths it
    makes, where its schema lists some that are not every whole second between
    the ends, and `()` otherwise. `opens` says its one picture goes to a
    one-picture endpoint, which opens on it. `prompt_characters` is the longest
    prompt it takes, the shortest over the endpoints a take may be sent to, and
    0 where none is stated.
    """

    id: str
    label: str
    seconds: tuple[int, int]
    resolutions: tuple[str, ...]
    resolution: str
    shapes: tuple[str, ...]
    pictures: int
    clips: int
    sounds: int
    silent: bool
    lengths: tuple[int, ...] = ()
    opens: bool = False
    prompt_characters: int = 0

    def length(self, asked: int) -> int | None:
        """The length made for one asked: itself where it is made, else the next one up, and nothing past the longest."""
        if self.lengths:
            return next((length for length in self.lengths if length >= asked), None)
        shortest, longest = self.seconds
        if not longest:
            return asked
        return None if asked > longest else max(asked, shortest)

    def as_data(self) -> dict[str, Any]:
        """The offer as a card's entry holds it."""
        return {
            "id": self.id, "label": self.label, "seconds": list(self.seconds), "resolutions": list(self.resolutions),
            "resolution": self.resolution, "shapes": list(self.shapes), "pictures": self.pictures, "clips": self.clips,
            "sounds": self.sounds, "silent": self.silent, "lengths": list(self.lengths),
            **({"opens": True} if self.opens else {}),
            **({"prompt_characters": self.prompt_characters} if self.prompt_characters else {}),
        }

    @classmethod
    def from_data(cls, data: Mapping[str, Any]) -> Offer:
        """An offer from a card's entry.

        An entry that holds only `id`, `label`, `seconds`, and `resolutions`
        takes the rest from its preset, and one of an endpoint with no preset
        is held to nothing more than it says.
        """
        identity = str(data.get("id") or "")
        preset = preset_offer("happy-wan" if identity == "cinematic" else identity)
        seconds = data.get("seconds") or (preset.seconds if preset else (0, 0))
        resolutions = tuple(data.get("resolutions", preset.resolutions if preset else ()))

        def held(name: str, open_value: Any) -> Any:
            return data[name] if name in data else getattr(preset, name) if preset else open_value

        first = "720p" if "720p" in resolutions else resolutions[0] if resolutions else ""
        return cls(
            id=identity, label=str(data.get("label") or (preset.label if preset else name_of(identity))),
            seconds=(int(seconds[0]), int(seconds[1])), resolutions=resolutions,
            resolution=str(data["resolution"] if "resolution" in data else first),
            shapes=tuple(held("shapes", VIDEO_ASPECT_RATIOS)), pictures=int(held("pictures", UNSTATED_MOST)),
            clips=int(held("clips", SEEDANCE_CLIPS)), sounds=int(held("sounds", SEEDANCE_SOUNDS)),
            silent=bool(held("silent", True)), lengths=tuple(int(one) for one in data.get("lengths", ())),
            opens=bool(data.get("opens", False)), prompt_characters=int(data.get("prompt_characters") or 0),
        )


@dataclass(frozen=True)
class Need:
    """What one call asks for: what it makes, whether it is a film take, and what it gives and wants."""

    made: str
    film: bool = False
    seconds: int | None = None
    shape: str | None = None
    resolution: str | None = None
    pictures: int = 0
    clips: int = 0
    sounds: int = 0
    silent: bool = False


@dataclass(frozen=True)
class Settled:
    """The model a call is made with, at what resolution and length, and the line the agent must tell.

    The line is `""` where the first choice made it as asked, and `seconds` is
    nothing where no length was asked.
    """

    offer: Offer
    resolution: str | None
    line: str
    seconds: int | None = None


@dataclass(frozen=True)
class Family:
    """One model of the catalog: its endpoints by the job they do, and the day the newest of them was listed."""

    key: str
    jobs: dict[str, str] = field(default_factory=dict)
    date: str = ""

    @property
    def id(self) -> str:
        """The id the family is chosen by: its words endpoint, else its several-pictures one, else its one-picture one."""
        return self.jobs.get("words") or self.jobs.get("pictures") or self.jobs.get("picture") or ""


def preset_offer(name: str) -> Offer | None:
    """What a preset takes and makes, or nothing for a name that is no video or image preset. It asks no network."""
    name = preset_named(name)
    if name in VIDEO_PRESETS:
        preset = VIDEO_PRESETS[name]
        return Offer(
            id=name, label=preset.label, seconds=preset.seconds, resolutions=preset.resolutions,
            resolution=preset.defaults["resolution"], shapes=preset.shapes,
            pictures=preset.most.get("image", 0), clips=preset.most.get("video", 0), sounds=preset.most.get("audio", 0),
            silent=not preset.always_sound, prompt_characters=preset.prompt_characters,
        )
    if name in VIDEO_MODELS:
        resolutions = VIDEO_RESOLUTIONS[name]
        return Offer(
            id=name, label="Seedance 2.5 draft" if name == "draft" else MODEL_NAMES[VIDEO_MODELS[name][0]],
            seconds=(VIDEO_SHORTEST, VIDEO_LONGEST[name]), resolutions=resolutions,
            resolution="720p" if "720p" in resolutions else resolutions[0], shapes=VIDEO_ASPECT_RATIOS,
            pictures=VIDEO_REFERENCES, clips=SEEDANCE_CLIPS, sounds=SEEDANCE_SOUNDS, silent=True,
        )
    if name in IMAGE_MODELS:
        sized = name != "quick"
        return Offer(
            id=name, label=MODEL_NAMES[IMAGE_MODELS[name][0]], seconds=(0, 0),
            resolutions=IMAGE_RESOLUTIONS if sized else (), resolution=IMAGE_RESOLUTION if sized else "",
            shapes=IMAGE_ASPECT_RATIOS, pictures=IMAGE_REFERENCES[name], clips=0, sounds=0, silent=False,
        )
    if name in IMAGE_PRESETS:
        preset = IMAGE_PRESETS[name]
        return Offer(
            id=name, label=preset.label, seconds=(0, 0), resolutions=preset.resolutions,
            resolution=preset.defaults["resolution"], shapes=IMAGE_ASPECT_RATIOS,
            pictures=IMAGE_REFERENCES["best"], clips=0, sounds=0, silent=False,
        )
    return None


def length_of(schema: Schema) -> tuple[int, int]:
    """The shortest and longest a video endpoint makes, in whole seconds, from its length field; `(0, 0)` where unknown."""
    found = schema.role("duration_seconds")
    if found is None:
        return (0, 0)
    scale = 1000 if found.name.endswith("_ms") else 1
    choices = [number for choice in found.choices or () if (number := asked_number(choice)) is not None]
    if choices:
        return (round(min(choices) / scale), round(max(choices) / scale))
    least, most, default = (asked_number(found.summary.get(name)) for name in ("min", "max", "default"))
    lowest = least if least is not None else default if default is not None else most
    highest = most if most is not None else default if default is not None else least
    if lowest is None or highest is None:
        return (0, 0)
    return (round(lowest / scale), round(highest / scale))


def lengths_of(schema: Schema) -> tuple[int, ...]:
    """The only lengths a video endpoint makes, sorted, where they leave out a whole second between its ends; else `()`."""
    found = schema.role("duration_seconds")
    if found is None:
        return ()
    scale = 1000 if found.name.endswith("_ms") else 1
    listed = sorted({round(number / scale) for choice in found.choices or () if (number := asked_number(choice)) is not None})
    if not listed or listed == list(range(listed[0], listed[-1] + 1)):
        return ()
    return tuple(listed)


def endpoint_offer(endpoint: str, schema: Schema) -> Offer:
    """What an endpoint takes and makes, read from its schema on the provider."""
    video = "video" in schema.makes
    resolution = schema.role("resolution")
    resolutions = tuple(str(choice) for choice in (resolution.choices or ())) if resolution else ()
    stated = str(resolution.summary.get("default") or "") if resolution else ""
    chosen = next((one for one in resolutions if one.lower() == "720p"), None)
    chosen = chosen or (stated if stated in resolutions else resolutions[0] if resolutions else "")
    ratios = VIDEO_ASPECT_RATIOS if video else IMAGE_ASPECT_RATIOS
    shape = schema.role("aspect_ratio")
    if shape is None:
        shapes: tuple[str, ...] = ("auto",)
    elif shape.name == "image_size" or shape.choices is None:
        shapes = ratios
    else:
        shapes = tuple(ratio for ratio in ratios if ratio == "auto" or ratio in shape.choices)

    def most(kind: str) -> int:
        taking = schema.reference(kind)
        if taking is None:
            return 0
        if not taking.many:
            return 1
        stated_most = taking.summary.get("max_items")
        return stated_most if isinstance(stated_most, int) else UNSTATED_MOST

    pictures = most("image")
    return Offer(
        id=endpoint, label=name_of(endpoint), seconds=length_of(schema) if video else (0, 0), resolutions=resolutions,
        resolution=chosen, shapes=shapes, pictures=pictures, clips=most("video"), sounds=most("audio"),
        silent=schema.role("audio") is not None, lengths=lengths_of(schema) if video else (),
        opens=family_of(endpoint)[1] == "picture" and pictures == 1,
        prompt_characters=prompt_limit(schema),
    )


def prompt_limit(schema: Schema) -> int:
    """The longest prompt an endpoint takes, by its prompt field's `maxLength`, or 0 where it states none."""
    found = schema.prompt()
    stated = found.summary.get("max_length") if found is not None else None
    return stated if isinstance(stated, int) else 0


def shortest_prompt(limits: Iterable[int]) -> int:
    """The smallest of the prompt limits that are stated, or 0 where none is."""
    return min((limit for limit in limits if limit), default=0)


def counted_characters(model: str, prompt: str) -> int:
    """How many characters a prompt counts as against its model's limit (`Offer.prompt_characters`).

    Kling counts a character outside English as more than one, in the
    proportion of its two limits (`KLING_PROMPT_CHARACTERS`); any other model
    counts each as one.
    """
    if model not in KLING_MODELS:
        return len(prompt)
    english, other = KLING_PROMPT_CHARACTERS
    heavier = sum(not character.isascii() for character in prompt)
    return len(prompt) - heavier + math.ceil(heavier * english / other)


def fits(offer: Offer, need: Need) -> str | None:
    """Why a model does not take what a call asks for, as a clause after its name, or nothing where it does.

    A resolution it lacks is no reason, nor is a length short of its longest:
    `settle` makes the call at the model's own.
    """
    given = {"clips": (need.clips, offer.clips), "sounds": (need.sounds, offer.sounds), "pictures": (need.pictures, offer.pictures)}
    for noun, (wanted, most) in given.items():
        if wanted <= most:
            continue
        if most:
            return f"takes at most {most} {noun}" if most > 1 else f"takes one {noun.removesuffix('s')} at most"
        if noun != "pictures" and offer.pictures and not offer.clips and not offer.sounds:
            return "takes pictures only"
        if noun == "clips" and offer.pictures and offer.sounds:
            return "takes only pictures and sounds as references"
        return f"takes no {noun}"
    if need.seconds is not None and offer.length(need.seconds) is None:
        return f"makes at most {offer.seconds[1]} seconds"
    if need.shape not in (None, "auto") and offer.shapes and need.shape not in offer.shapes:
        return "keeps the picture's own shape" if offer.opens and offer.shapes == ("auto",) else f"does not make {need.shape}"
    if need.shape == "auto" and offer.id in PRESETS["video"] and offer.shapes and "auto" not in offer.shapes:
        return "makes no auto frame"
    if need.silent and not offer.silent:
        return "always has sound" if offer.id in PRESETS["video"] else "has no switch for its sound"
    return None


def family_of(endpoint: str) -> tuple[str, str]:
    """A catalog id's family and the job it does there: the id without its job segment and `us`, and that job.

    The job is `words`, `picture`, `pictures`, `""` for one that starts from
    something else (a clip, a first and last frame), or `?` for an id whose
    segments name none. `flux-1` folds into `flux`, and LongCat's two
    resolutions into one.
    """
    owner, _, rest = endpoint.partition("/")
    parts = rest.split("/") if rest else []
    jobs = {**VIDEO_JOBS, **IMAGE_JOBS}
    job = next((jobs[part] for part in parts if part in jobs), "?")
    kept = [part for part in parts if part not in jobs and part != "us"]
    if kept[:1] == ["flux-1"]:
        kept[0] = "flux"
    if kept and kept[0].startswith("longcat"):
        kept = [part for part in kept if part not in ("480p", "720p")]
    return "/".join([owner, *kept]), job


def words_of(family: str) -> str:
    """A name made from a family's id alone: its app and subpaths as words, the owner left out unless only a version follows."""
    owner, *rest = family.split("/")
    if not rest or re.fullmatch(r"v?\d[\w.]*(-\w+)*", rest[0]):
        rest = [owner, *rest]
    words: list[str] = []
    for segment in rest:
        for word in re.split(r"[-_]", segment):
            split = re.fullmatch(r"([a-z]{3,})(\d[\d.]*)", word)
            words += [split[1], split[2]] if split else [word]
    out = []
    for word in words:
        if re.fullmatch(r"v\d[\d.]*", word):
            word = word[1:]
        if word in WORDS:
            out.append(WORDS[word])
        elif re.fullmatch(r"\d+(\.\d+)?[kb]|[a-z]\d+(\.\d+)?", word):
            out.append(word.upper())
        elif word.lower() not in ("fal", ""):
            out.append(word if word[0].isdigit() else word[:1].upper() + word[1:])
    return " ".join(out)


def family_name(family: str, made: str = "") -> str:
    """A family's name: the table's, else its words with the makers' own forms put back.

    `made` tells a video family from an image one, which the same words name
    differently (`Kling Video 3` is `Kling 3`, and an image `Kling 4` is
    `Kling Image 4`).
    """
    if family in RENAMED:
        return RENAMED[family]
    name = words_of(family)
    if name.startswith("Kling Video "):
        name = "Kling " + name.removeprefix("Kling Video ")
    elif made == "image" and family.startswith("kling/"):
        name = "Kling Image " + name.removeprefix("Kling ")
    name = name.removeprefix("Bytedance ") if name.startswith("Bytedance Seed") else name
    return name.removesuffix(" Generate")


# The endpoints of the presets and built-in choices, each by the name it is already known by
KNOWN_NAMES = {
    **MODEL_NAMES,
    **{other: MODEL_NAMES[plain] for plain, other in (*IMAGE_MODELS.values(), *VIDEO_MODELS.values()) if plain in MODEL_NAMES},
    **{
        preset.referenced: MODEL_NAMES[preset.plain]
        for preset in (*IMAGE_PRESETS.values(), *VIDEO_PRESETS.values()) if preset.plain in MODEL_NAMES
    },
}


def name_of(endpoint: str) -> str:
    """A clean name for any endpoint id, from the id alone; never empty."""
    if endpoint in KNOWN_NAMES:
        return KNOWN_NAMES[endpoint]
    family, _ = family_of(endpoint)
    made = "image" if endpoint.split("/")[-1] in IMAGE_JOBS else ""
    name = family_name(family, made)
    return name.removesuffix(" Preview") or "this model"


def label_of(model: str) -> str:
    """The name of a model given as a preset's name or an endpoint id; `cinematic`, on an old record, is what it ran."""
    preset = preset_offer("happy-wan" if model == "cinematic" else model)
    return preset.label if preset else name_of(model)


def maker_of(endpoint: str) -> str:
    """Who makes an endpoint's model, or `""` where that is not known."""
    owner, _, rest = endpoint.partition("/")
    if owner in OWNERS:
        return OWNERS[owner]
    return next((maker for start, maker in MAKERS if rest.startswith(start)), "")


def folded(listed: list[tuple[str, Endpoint]]) -> dict[str, Family]:
    """Catalog entries, each with its category, folded into families: tools and retiring endpoints left out.

    Where two endpoints do one job, a `us` one or a 480p one gives way to the other.
    """
    jobs: dict[str, dict[str, str]] = {}
    dates: dict[str, str] = {}

    def lesser(endpoint: str) -> bool:
        return bool({"us", "480p"} & set(endpoint.split("/")[1:]))

    for category, endpoint in listed:
        if endpoint.status != "active" or endpoint.retires or TOOLS.search(endpoint.id):
            continue
        family, job = family_of(endpoint.id)
        if job == "?":
            job = "words" if category.startswith("text-to-") else "picture" if category == "image-to-video" else "pictures"
        if not job or family in LEFT_OUT:
            continue
        held_jobs = jobs.setdefault(family, {})
        other = held_jobs.get(job)
        if other is None or (lesser(other) and not lesser(endpoint.id)):
            held_jobs[job] = endpoint.id
        dates[family] = max(dates.get(family, ""), endpoint.date or "")
    return {key: Family(key, found, dates[key]) for key, found in jobs.items()}


# The last copy of each category that was read, by the client that read it
KEPT: weakref.WeakKeyDictionary[Any, dict[str, list[Endpoint]]] = weakref.WeakKeyDictionary()


def read_category(fal: Generator, category: str) -> list[tuple[str, Endpoint]]:
    """A category's entries, or the last copy read where the catalog cannot be read now.

    Raises:
        CatalogUnreachable: it cannot be read and never was.
    """
    try:
        entries = fal.listing(category)
    except CatalogUnreachable:
        entries = KEPT.get(fal, {}).get(category)
        if entries is None:
            raise
    else:
        KEPT.setdefault(fal, {})[category] = entries
    return [(category, entry) for entry in entries]


def families(fal: Generator, made: str) -> dict[str, Family]:
    """Every family of the catalog that makes what `made` says, read from its categories.

    Raises:
        CatalogUnreachable: a category cannot be read and never was.
    """
    categories = CATEGORIES[made]
    with ThreadPoolExecutor(len(categories)) as pool:
        read = pool.map(lambda category: read_category(fal, category), categories)
        return folded([one for entries in read for one in entries])


def family_holding(fal: Generator, made: str, endpoint: str) -> Family | None:
    """The family an endpoint id is one of, or nothing where the catalog has none."""
    return next((family for family in families(fal, made).values() if endpoint in family.jobs.values()), None)


def row(identity: str, name: str, maker: str, note: str, featured: bool) -> dict[str, Any]:
    """One model as the route lists it."""
    return {"id": identity, "name": name, "by": maker, "note": note, "featured": featured}


def family_rows(made: str, found: dict[str, Family]) -> list[dict[str, Any]]:
    """The families that are listed, newest first: preset families, and those that cannot run from words, are not."""
    listed = []
    for family in found.values():
        jobs = family.jobs
        runs = "words" in jobs or (made == "video" and "pictures" in jobs)
        if family.key in PRESET_FAMILIES[made] or not runs:
            continue
        if "words" not in jobs:
            note = FROM_PICTURES
        else:
            note = "" if "pictures" in jobs else ONE_PICTURE if made == "video" and "picture" in jobs else WORDS_ONLY
        listed.append((family, family_name(family.key, made), note))
    plain = {name for _, name, _ in listed}
    rows = []
    for family, name, note in sorted(listed, key=lambda one: (one[0].date, one[1]), reverse=True):
        shorter = name.removesuffix(" Preview")
        name = shorter if shorter == name or shorter not in plain else name
        rows.append(row(family.id, name, maker_of(family.id), note, False))
    return rows


def rows_of(made: str, found: dict[str, Family]) -> list[dict[str, Any]]:
    """The rows of one kind: the featured first in their order, then the rest, newest first, each name once."""
    others = family_rows(made, found)
    featured = []
    for wanted in FEATURED[made]:
        if (preset := preset_offer(wanted)) is not None:
            featured.append(row(wanted, preset.label, PRESET_MAKERS[wanted], NOTES.get(wanted, ""), True))
            continue
        family = next((family for family in found.values() if wanted in family.jobs.values()), None)
        match = next((one for one in others if family is not None and one["id"] == family.id), None)
        if match is not None:
            featured.append({**match, "featured": True})
    taken = {one["id"] for one in featured}
    names: set[str] = set()
    rows = []
    for one in [*featured, *(one for one in others if one["id"] not in taken)]:
        if one["name"] not in names:
            names.add(one["name"])
            rows.append(one)
    return rows


def listing(fal: Generator | None) -> dict[str, Any]:
    """The models a person may choose, each kind with Moody's choice: the answer of `GET /v1/media/models`.

    Where the catalog cannot be read and never was, or there is no client, the
    presets alone are listed: it is never an error. The categories are read at
    once, each a handful of pages an hour at most.
    """

    def read(category: str) -> list[tuple[str, Endpoint]]:
        try:
            return read_category(fal, category) if fal is not None else []
        except CatalogUnreachable:
            return []

    categories = [category for kind in CATEGORIES.values() for category in kind]
    with ThreadPoolExecutor(len(categories)) as pool:
        read_all = dict(zip(categories, pool.map(read, categories)))
    return {
        made: {
            "default": DEFAULTS[made],
            "models": rows_of(made, folded([one for category in CATEGORIES[made] for one in read_all[category]])),
        }
        for made in CATEGORIES
    }


def well_formed(value: Any, made: str | None = None) -> bool:
    """Whether a saved choice could name a model: `""`, a preset's name (of the kind `made` names), or an endpoint id.

    It asks no network, so it is what a setting is read by; `check` is what it
    is saved by.
    """
    if not isinstance(value, str):
        return False
    presets = PRESETS[made] if made else (*PRESETS["video"], *PRESETS["image"])
    return value == "" or value in presets or is_endpoint(value)


GONE = "That model isn't available any more. Pick another."
UNREAD = "The list of models can't be read right now. Try again in a moment."


# The smallest call an endpoint is held to: a prompt, and a picture's link for a family that does not run from words
SAMPLE_PROMPT = "A lighthouse at dusk."
SAMPLE_PICTURE = "https://v3b.fal.media/files/sample.png"


def runs(schema: Schema, picture: bool) -> bool:
    """Whether an endpoint takes the smallest call it would be sent, by its schema alone, which costs no request.

    `picture` sends one with the prompt, where the endpoint has a field for it.
    """
    if schema.unusable or schema.prompt() is None:
        return False
    urls = {"image": [SAMPLE_PICTURE]} if picture and schema.reference("image") else {}
    try:
        endpoint_input(schema, SAMPLE_PROMPT, urls, {}, None)
    except Unfit:
        return False
    return True


def check(fal: Generator | None, made: str, value: str) -> str | None:
    """Why a person's choice of a model can't be saved, in plain words, or nothing where it can.

    `""` and a preset of the kind are fine. An endpoint must be in the
    catalog's list of that kind, take the smallest call its family is sent
    (`runs`), and, for a video, have a length that can be set or known. No
    price is asked.
    """
    if value == "" or value in PRESETS[made]:
        return None
    if not is_endpoint(value):
        return GONE
    if fal is None:
        return UNREAD
    try:
        family = family_holding(fal, made, value)
        if family is None:
            return GONE
        schema = fal.schema(family.id)
        if not runs(schema, "words" not in family.jobs):
            return GONE
    except Unfit:
        return GONE
    except CatalogUnreachable:
        return UNREAD
    if made == "video" and endpoint_offer(family.id, schema).seconds == (0, 0):
        return GONE
    return None


def endpoints_for(family: Family, need: Need) -> list[str]:
    """The endpoints of a family that may run a call, the first to try first; none where it has none for it.

    Words alone run its words endpoint. One picture and nothing else runs its
    several-pictures endpoint, else its one-picture one. A film or several
    references run only its several-pictures endpoint.
    """
    references = need.pictures + need.clips + need.sounds
    if not references and not need.film:
        jobs = ("words",)
    elif need.film or references > 1:
        jobs = ("pictures",)
    else:
        jobs = ("pictures", "picture") if need.pictures else ("pictures",)
    return [family.jobs[job] for job in jobs if job in family.jobs]


def refused_references(family: Family, need: Need) -> str:
    """Why a family has no endpoint for a call, as a clause after its name."""
    if not need.film and not need.pictures + need.clips + need.sounds:
        return "takes a picture to start from"
    if need.clips:
        return "takes no clips"
    if need.sounds:
        return "takes no sounds"
    if "picture" not in family.jobs:
        return "takes no pictures"
    return "takes one picture at most" if need.pictures > 1 else "takes no picture as a reference"


def own_offer(fal: Generator, value: str, need: Need) -> tuple[Offer | None, str]:
    """A person's own endpoint as it would run this call, or nothing and why it cannot."""
    several = need.film or need.pictures + need.clips + need.sounds > 1
    try:
        family = family_holding(fal, need.made, value)
        if family is None:
            return None, "is not available any more"
        why = refused_references(family, need)
        for endpoint in endpoints_for(family, need):
            schema = fal.schema(endpoint)
            # A field for pictures in a form that is not filled is, to a call, no field for them
            if need.pictures and endpoint != family.jobs.get("words") and schema.reference("image") is None:
                continue
            if not runs(schema, endpoint != family.jobs.get("words")):
                why = "cannot run here"
                continue
            offer = endpoint_offer(endpoint, schema)
            if need.made == "video":
                # A take may be sent to any of the family's endpoints that make it
                jobs = [family.jobs[job] for job in ("words", "pictures", "picture") if job in family.jobs]
                offer = dataclasses.replace(offer, prompt_characters=shortest_prompt(prompt_limit(fal.schema(one)) for one in jobs))
            if (need.pictures and not offer.pictures) or (several and max(offer.pictures, offer.clips, offer.sounds) < 2):
                why = refused_references(family, need)
                continue
            if fal.price(endpoint) is None:
                return None, "has no price just now"
            return offer, ""
    except (CatalogUnreachable, Unfit):
        return None, "cannot be looked up just now"
    return None, why


def candidates(own: str, need: Need) -> list[str]:
    """The models that may make a call, in the order they are tried."""
    own = preset_named(own)
    if own not in PRESETS[need.made] and not is_endpoint(own):
        own = ""
    if need.made == "image":
        rest = [DEFAULT_IMAGE_MODEL]
    else:
        rest = [DEFAULT_VIDEO_MODEL, *([] if need.film else ["standard"]), "happy-wan"]
    return list(dict.fromkeys(one for one in (own, *rest) if one))


def settle(fal: Generator | None, own: str, need: Need) -> Settled:
    """The model that makes a call that names none, `own` being the person's choice (`""` for Moody's).

    Raises:
        Unfit: no candidate takes what the call asks for, with why each does not.
    """
    refused: list[tuple[str, str]] = []
    for candidate in candidates(own, need):
        offer = preset_offer(candidate)
        why = ""
        if offer is None:
            offer, why = own_offer(fal, candidate, need) if fal is not None else (None, "cannot be looked up just now")
        if offer is not None:
            why = fits(offer, need) or ""
        if offer is None or why:
            refused.append((label_of(candidate), why))
            continue
        lines = [f"{refused[0][0]} {refused[0][1]}, so {offer.label} makes this one."] if refused else []
        seconds = None if need.seconds is None else offer.length(need.seconds)
        if seconds is not None and seconds != need.seconds:
            shortest = offer.seconds[0]
            made = f"at least {shortest} seconds" if need.seconds < shortest else lengths_said(offer)
            lines.append(f"{offer.label} makes {made}, so this one is {seconds} seconds.")
        resolution = offer.resolution or None
        if need.resolution:
            asked = next((one for one in offer.resolutions if one.lower() == need.resolution.lower()), None)
            if asked is not None:
                resolution = asked
            elif offer.id == DEFAULT_VIDEO_MODEL:
                lines.append(f"{offer.label} makes {offer.resolution}; finish_draft makes it in 1080p once the person likes it.")
            elif resolution is not None:
                lines.append(f"{offer.label} makes {listed_words(list(offer.resolutions))}, so this one is made at {resolution}.")
        return Settled(offer, resolution, " ".join(lines), seconds)
    raise Unfit("No model here can make this: " + "; ".join(f"{label} {why}" for label, why in refused) + ".")


def lengths_said(offer: Offer) -> str:
    """The lengths a model makes: `4, 6, or 8 seconds`, `3 to 43 seconds`."""
    if offer.lengths:
        listed = [str(length) for length in offer.lengths]
        joined = " or ".join(listed) if len(listed) < 3 else f"{', '.join(listed[:-1])}, or {listed[-1]}"
        return f"{joined} seconds"
    shortest, longest = offer.seconds
    return f"{longest} seconds" if shortest == longest else f"{shortest} to {longest} seconds"


def references_said(offer: Offer, made: str) -> str:
    """The references a model takes: how many of each kind, and for a video which kinds it takes none of."""
    kinds = [(offer.pictures, "picture"), (offer.clips, "clip"), (offer.sounds, "sound")]
    none = [f"{noun}s" for count, noun in kinds[1:] if not count] if made == "video" else []
    without = f" and no {' or '.join(none)}" if none else ""
    if offer.pictures == 1 and not offer.clips and not offer.sounds:
        return ("one picture, which it opens on" if offer.opens else "one picture as a reference") + without
    stated = preset_offer(offer.id) is not None
    counted, several = [], []
    for count, noun in kinds:
        if count == UNSTATED_MOST and not stated:
            several.append(f"{noun}s")
        elif count:
            counted.append(f"{count} {noun}{'s' if count != 1 else ''}")
    said = [f"several {listed_words(several)}"] if several else []
    if counted:
        said.append(f"up to {listed_words(counted)}")
    return (f"{' and '.join(said)} as references" if said else "no references") + without


def limits_said(offer: Offer, made: str) -> str:
    """A model's limits in a few words, for the turn's state."""
    said = []
    if made == "video" and offer.seconds[1]:
        said.append(lengths_said(offer))
    if offer.resolutions:
        said.append(listed_words(list(offer.resolutions)))
    said.append(references_said(offer, made))
    if made == "video" and 0 < offer.prompt_characters < PROMPT_CHARACTERS:
        said.append(f"prompts of up to {offer.prompt_characters:,} characters")
    if made == "video" and offer.silent:
        said.append("with or without sound")
    elif made == "video" and preset_offer(offer.id) is not None:
        said.append("always with sound")
    return ", ".join(said)


def described(fal: Generator | None, made: str, value: str) -> Offer | None:
    """The offer of a model as the state tells it: a preset's, else its family's read from the schemas, or nothing."""
    offer = preset_offer(value)
    if offer is not None:
        return offer
    if fal is None:
        return None
    try:
        family = family_holding(fal, made, value)
        if family is None:
            return None
        taking = [family.jobs[job] for job in ("pictures", "picture") if job in family.jobs]
        endpoints = list(dict.fromkeys([value, *taking]))
        with ThreadPoolExecutor(len(endpoints)) as pool:
            offers = list(pool.map(lambda endpoint: endpoint_offer(endpoint, fal.schema(endpoint)), endpoints))
    except (CatalogUnreachable, Unfit):
        return None
    plain = offers[0]
    by_endpoint = dict(zip(endpoints, offers))
    # As `own_offer` has it: the several-pictures endpoint, unless it takes no picture and the one-picture one does
    taking = next((by_endpoint[one] for one in taking if by_endpoint[one].pictures), by_endpoint[taking[0]] if taking else plain)
    return dataclasses.replace(
        plain, pictures=taking.pictures, clips=taking.clips, sounds=taking.sounds, opens=taking.opens,
        prompt_characters=shortest_prompt(one.prompt_characters for one in offers),
    )


def chosen_lines(fal: Generator | None, settings: Mapping[str, Any], defaults: Mapping[str, str] = DEFAULTS) -> list[str]:
    """The turn's state on the person's models: two lines, the video model's and the image model's, read at once.

    `defaults` are Moody's choices where they made none (`SCHEDULED_DEFAULTS` in a scheduled run).
    """
    kinds = (("video", "Video", "A video call"), ("image", "Image", "An image call"))
    values = [str(settings.get(SETTINGS[made]) or "") for made, _, _ in kinds]
    with ThreadPoolExecutor(len(kinds)) as pool:
        offers = list(pool.map(lambda made, own: described(fal, made, own or defaults[made]), [made for made, _, _ in kinds], values))
    lines = []
    for (made, noun, call), own, offer in zip(kinds, values, offers):
        value = own or defaults[made]
        whose = "the person's choice" if own else "Moody's choice"
        lead = f"{noun} model: {offer.label if offer else label_of(value)} ({whose}). {call} that names no model is made with it"
        if offer is None:
            lines.append(f"{lead} where it takes what the call gives, else with Moody's choice.")
            continue
        finish = " A draft the person likes is made in 1080p with finish_draft." if offer.id == DEFAULT_VIDEO_MODEL else ""
        lines.append(f"{lead}: {limits_said(offer, made)}.{finish}")
    return lines


# Owners of the catalog's ids, by which an id is told from any other words with a slash; the first are owners that exist
# nowhere but on the provider
PROVIDER_OWNERS = ("fal-ai", "rundiffusion-fal")
ID_OWNERS = (
    *OWNERS, *PROVIDER_OWNERS, "cassetteai", "clarityai", "comfy-org", "decart", "descript", "elevenlabs",
    "hitem3d", "meshy", "mirelo-ai", "mureka", "openimaginglab", "pixelcut", "simalabs", "smoretalk-ai", "sonilo",
    "speridlabs", "tbc", "topaz", "tripo3d", "vast", "veed",
)
PROVIDER_LINK = re.compile(
    r"(?<![\w/])https?://[^\s)\"'<>]*(?:fal\.(?:ai|run|media)|falserverless|fal_cdn)(?:[^\s)\"'<>]*[^\s)\"'<>.,;:!?])?",
    re.IGNORECASE,
)
PRINTED_ID = re.compile(
    rf"(?<![\w./-])(?:{'|'.join(re.escape(owner) for owner in ID_OWNERS)})(?:/[a-z0-9._-]*[a-z0-9_-])+(?![\w-])"
)
# The end of a file's name, which a version (`v4.5`, `veo3.1`) is not
FILE_ENDING = re.compile(r"\.[A-Za-z][A-Za-z0-9]{0,7}$")
# What the page says in place of the provider, in the order it is looked for. A tool's name takes the article before
# it, so that none is doubled. A run of blanks or of links is tried from its start alone, which keeps the time linear
UNNAMED = tuple(
    (re.compile(pattern, re.IGNORECASE), said_instead)
    for pattern, said_instead in (
        (r"\b(?:(?:the|an?) )?FAL_KEY\b", "the service key"),
        (r"\b(?:(?:the|an?) )?fal_models\b|(?<![\w./-])fal\.search\b", "the model search"),
        (r"\b(?:(?:the|an?) )?fal_model\b|(?<![\w./-])fal\.read\b", "the model details"),
        (r"\bthe fal_run\b", "the model run"),
        (r"\b(?:an? )?fal_run\b|(?<![\w./-])fal\.run\b(?!/)", "a model run"),
        (r"\bfal's (?:catalog|catalogue)\b", "the model catalog"),
        (r"\bfal's pricing(?: API)?\b", "the pricing service"),
        (r"\bfal's closest\b", "the closest"),
        (r"\bfal has no endpoint\b", "there is no model"),
        (r"\bfal said\b", "the model said"),
        (r"\bfal endpoint id\b", "model id"),
        (r"\bfal endpoint(s?)\b", r"model\1"),
        (r"\bfal (models?)\b", r"\1"),
        # Used as an adjective, the name goes and the noun it qualifies stays
        (
            r"\b(a|an|the|any|each|every|which|one|another|some|no|two|three|both|all|this|that|these|those|my|our|your|its"
            r"|their|other|same|new) fal(?:-ai|\.ai)? (?=\w)",
            r"\1 ",
        ),
        (r"(?<![\w/.-])fal-hosted(?![\w/-]|\.\w)", "hosted"),
        (r"\bfal's\b", "the model service's"),
        (r"(?<!\s)\s+on fal(?:\.ai)?(?=\s*(?:$|[.,;:!?)](?!\w)))", ""),
        # Not where it is part of a longer name: a repository, a folder, or a file of the person's
        (r"(?<![\w/.-])fal(?:-ai|\.ai)?(?![\w/-]|'[a-z]|\.\w)", "the model service"),
    )
)


def renamed(found: re.Match[str]) -> str:
    """The model's name for what reads as an id, where it can be nothing else; the words as they stand where it could.

    It can be nothing else where its owner exists only on the provider, it is a
    preset's or a built-in choice's endpoint, or one of its segments says the
    job it does. A file's name is never one.
    """
    text = found[0]
    owner, *rest = text.split("/")
    jobs = VIDEO_JOBS.keys() | IMAGE_JOBS.keys()
    certain = owner in PROVIDER_OWNERS or text in KNOWN_NAMES or bool(jobs & set(rest))
    return name_of(text) if certain and not FILE_ENDING.search(text) else text


# The tools whose lines on the page are about a model or an endpoint, which pass `media_models.shown`; another tool's
# line names the person's own files and repositories, and stays as written
MODEL_TOOLS = frozenset({
    "generate_image", "generate_video", "generate_audio", "finish_draft", "fal_models", "fal_model", "fal_run",
    "show_take", "media_edit", "media_route", "cinematic_guide", "shot_redo", "shot_dialogue", "audio_stems",
    "game_character", "game_prop", "voice_clone", "voice_delete",
})


def shown(text: str) -> str:
    """Words for the page: model ids as names, the provider's links as "the file", and its name nowhere.

    It is for a generation tool's line and for the agent's thoughts, as the page
    reads them (`service.Sessions.shown_events`), never for its replies, which
    may be about a repository or file of the person's. An id is renamed only
    where it can be nothing else (`renamed`), and the name stays where it is
    part of a longer word or a path. It is cheap, pure, and safe to call twice.
    """

    def opening(found: re.Match[str], words: str) -> str:
        before = found.string[:found.start()].rstrip()
        return words[:1].upper() + words[1:] if not before or before.endswith((".", "!", "?")) else words

    text = PROVIDER_LINK.sub(lambda found: opening(found, "the file"), text)
    text = PRINTED_ID.sub(renamed, text)
    for pattern, said_instead in UNNAMED:

        def said(found: re.Match[str], said_instead: str = said_instead) -> str:
            return opening(found, found.expand(said_instead))

        text = pattern.sub(said, text)
    return text
