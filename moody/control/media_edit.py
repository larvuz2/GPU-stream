# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Curated media edits with explicit library roles and live provider validation."""

from __future__ import annotations

import math
import re
from dataclasses import dataclass, field
from typing import Any

from generation import Schema, Unfit, names_for, placed, reference_name


@dataclass(frozen=True)
class Candidate:
    """A provider mode's exact role bindings and expected output kind.

    `listed` are the single roles its endpoint takes in a list field, sent as
    a list of one; every other single role needs a field that takes one file,
    so a schema that turns it into a list is a drift, not a fit. `named` says
    its prompt names the media by the endpoint's own reference names
    (`@Video1`, `@Image1`) rather than by role words. `source_seconds` is the
    role, shortest, and longest seconds its endpoint takes for a source clip,
    where it differs from what the operation allows (`check_source_lengths`).
    """

    endpoint: str
    makes: str
    fields: dict[str, str]
    listed: frozenset[str] = frozenset()
    named: bool = False
    source_seconds: tuple[str, float, float] | None = None


@dataclass(frozen=True)
class Operation:
    """What an edit needs, which provider modes can do it, and what to check afterward."""

    candidates: tuple[Candidate, ...]
    required_roles: tuple[str, ...]
    checks: tuple[str, ...]
    controls: tuple[str, ...] = ()
    required_controls: tuple[str, ...] = ()
    one_of: tuple[str, ...] = ()
    prompt: str = ""
    consent: bool = False


# Role kinds are independent of provider field names so a drifting schema cannot change which media is sent.
ROLE_KINDS = {
    "source_image": "image",
    "source_video": "video",
    "source_audio": "audio",
    "subject_image": "image",
    "motion_video": "video",
    "start_frame": "image",
    "end_frame": "image",
    "dialogue_audio": "audio",
    "reference_image": "image",
    "reference_images": "image",
    "reference_videos": "video",
    "reference_audio": "audio",
}
LIST_ROLES = frozenset(("reference_images", "reference_videos", "reference_audio"))
REFERENCE_LIMITS = {"reference_images": 30, "reference_videos": 10, "reference_audio": 10}
PROMPT_ROLES = {
    "source_video": "the source clip",
    "subject_image": "the subject image",
    "motion_video": "the motion guide",
    "start_frame": "the opening frame",
    "end_frame": "the closing frame",
    "reference_image": "the reference image",
}
MARGINS = ("expand_left", "expand_right", "expand_top", "expand_bottom")
VIDEO_CONTROLS = ("aspect_ratio", "duration_seconds", "duration", "generate_audio", "resolution", "codec", "bitrate_mode")
KLING_TRANSITION = "fal-ai/kling-video/v3/pro/image-to-video"
TAG = re.compile(r"@[a-zA-Z0-9][a-zA-Z0-9_-]{0,47}")
TAG_IN_PROMPT = re.compile(r"(?<![\w@])" + TAG.pattern + r"(?![A-Za-z0-9_-])")

OPERATIONS = {
    "upscale": Operation(
        (Candidate("topaz/upscale/video/precision", "video", {"source_video": "video_url"}),),
        ("source_video",),
        ("dimensions", "frame_count", "duration", "original_audio"),
        ("upscale_factor",),
    ),
    "outpaint": Operation(
        (Candidate("fal-ai/flux-2-pro/outpaint", "image", {"source_image": "image_url"}),),
        ("source_image",),
        ("original_region", "dimensions"),
        (*MARGINS, "output_format", "mode"),
    ),
    "reframe": Operation(
        (Candidate("fal-ai/ltx-2.3/reframe", "video", {"source_video": "video_url"}),),
        ("source_video",),
        ("aspect_ratio", "subject_framing", "duration", "original_audio"),
        ("aspect_ratio", "resolution"),
        ("aspect_ratio",),
    ),
    "remove_background": Operation(
        (
            Candidate("fal-ai/imageutils/rembg", "image", {"source_image": "image_url"}),
            Candidate("bria/video/background-removal", "video", {"source_video": "video_url"}),
        ),
        (),
        ("alpha", "subject_edges"),
        ("crop_to_bbox", "output_codec", "refine_foreground_edges", "subject_is_person"),
        one_of=("source_image", "source_video"),
    ),
    "motion_control": Operation(
        (Candidate("fal-ai/kling-video/v3/pro/motion-control", "video", {"subject_image": "image_url", "motion_video": "video_url"}),),
        ("subject_image", "motion_video"),
        ("subject_identity", "motion_match"),
        ("character_orientation", "keep_original_sound"),
        ("character_orientation",),
        prompt="optional",
    ),
    "voice_change": Operation(
        (Candidate("fal-ai/elevenlabs/voice-changer", "audio", {"source_audio": "audio_url"}),),
        ("source_audio",),
        ("voice", "original_words", "duration"),
        ("voice", "output_format", "remove_background_noise", "seed"),
        ("voice",),
        consent=True,
    ),
    "dubbing": Operation(
        (
            Candidate("fal-ai/elevenlabs/dubbing", "video", {"source_video": "video_url"}),
            Candidate("fal-ai/elevenlabs/dubbing", "audio", {"source_audio": "audio_url"}),
        ),
        (),
        ("translated_words", "speaker_timing", "duration"),
        ("target_lang", "source_lang", "num_speakers", "highest_resolution"),
        ("target_lang",),
        one_of=("source_video", "source_audio"),
        consent=True,
    ),
    "transition": Operation(
        (
            Candidate(
                KLING_TRANSITION, "video",
                {"start_frame": "start_image_url", "end_frame": "end_image_url"},
            ),
            Candidate(
                "bytedance/seedance-2.5/us/image-to-video", "video",
                {"start_frame": "image_url", "end_frame": "end_image_url"},
            ),
        ),
        ("start_frame", "end_frame"),
        ("first_frame", "last_frame", "duration", "aspect_ratio", "audio"),
        VIDEO_CONTROLS,
        prompt="optional",
    ),
    "animate": Operation(
        (Candidate("bytedance/seedance-2.5/us/image-to-video", "video", {"start_frame": "image_url"}),),
        ("start_frame",),
        ("first_frame", "duration", "aspect_ratio", "audio"),
        VIDEO_CONTROLS,
        prompt="optional",
    ),
    "lip_sync": Operation(
        (Candidate("fal-ai/sync-lipsync/v3", "video", {"source_video": "video_url", "dialogue_audio": "audio_url"}),),
        ("source_video", "dialogue_audio"),
        ("transcript", "face", "lip_sync", "duration"),
        ("sync_mode",),
        consent=True,
    ),
    "extend": Operation(
        (Candidate("xai/grok-imagine-video/extend-video", "video", {"source_video": "video_url"}),),
        ("source_video",),
        ("join", "continuity", "extension_length"),
        ("duration_seconds", "duration"),
        prompt="required",
    ),
    # Kling first: on the one clip measured it kept every cut on its source frame, where Wan drifted by frames.
    # Wan takes the shorter clips and the output settings Kling has none of. The lengths are each schema's own.
    "instruction_edit": Operation(
        (
            Candidate(
                "fal-ai/kling-video/o3/pro/video-to-video/edit", "video",
                {"source_video": "video_url", "reference_image": "image_urls"},
                listed=frozenset(("reference_image",)), named=True, source_seconds=("source_video", 3, 15.05),
            ),
            Candidate(
                "fal-ai/wan/v2.7/edit-video", "video",
                {"source_video": "video_url", "reference_image": "reference_image_url"},
                source_seconds=("source_video", 2, 10),
            ),
        ),
        ("source_video",),
        ("requested_change", "protected_content", "duration", "audio"),
        ("aspect_ratio", "duration_seconds", "duration", "keep_audio", "audio_setting", "resolution", "seed"),
        prompt="required",
    ),
    "multimodal_reference": Operation(
        (
            Candidate(
                "bytedance/seedance-2.5/us/reference-to-video", "video",
                {"reference_images": "image_urls", "reference_videos": "video_urls", "reference_audio": "audio_urls"},
            ),
        ),
        (),
        ("reference_identity", "reference_order", "duration", "aspect_ratio", "audio"),
        (*VIDEO_CONTROLS, "seed"),
        prompt="required",
    ),
}

TOOL_DESCRIPTION = (
    "Apply one specialized edit to media already in the project library. Choose by intent and give library tags by "
    "role. Use animate for one opening anchor, transition for distinct opening and closing anchors, or "
    "multimodal_reference for ordered guidance without frame anchors. Use lip_sync to match a clip to a recorded "
    "line, and dubbing to translate the speech. For animate and transition, size the anchors for the required frame "
    "and verify the rendered aspect ratio. "
    "Use the person's exact endpoint pin when one was requested. Preflight validates roles, live schema and pricing "
    "without reserving credits or submitting a job. For timeline edits that also swap a take, use the Cut Room tools."
)

ROLE_DESCRIPTIONS = {
    "source_image": "Image to outpaint or remove its background.",
    "source_video": "Clip to upscale, reframe, dub, remove its background, lip sync, extend, or edit.",
    "source_audio": "Recording to change its voice or dub.",
    "subject_image": "Appearance of the subject for motion control.",
    "motion_video": "Performance to transfer for motion control.",
    "start_frame": "Opening anchor for an animation or transition.",
    "end_frame": "Closing anchor for a transition.",
    "dialogue_audio": "Recorded line to fit to the mouth in source_video.",
    "reference_image": "Optional visual guidance for instruction_edit.",
    "reference_images": "Ordered visual references for multimodal_reference, named @Image1, @Image2, and so on in the prompt.",
    "reference_videos": "Ordered clip references for multimodal_reference, named @Video1, @Video2, and so on in the prompt.",
    "reference_audio": "Ordered sound references for multimodal_reference, named @Audio1, @Audio2, and so on in the prompt.",
}

TOOL_PROPERTIES = {
    "operation": {"type": "string", "enum": list(OPERATIONS)},
    "media": {
        "type": "object",
        "additionalProperties": False,
        "properties": {
            role: {
                "description": description,
                **(
                    {"type": "array", "minItems": 1, "maxItems": REFERENCE_LIMITS[role], "items": {"type": "string"}}
                    if role in LIST_ROLES else {"type": "string"}
                ),
            }
            for role, description in ROLE_DESCRIPTIONS.items()
        },
        "description": "Project library tags, like @opening. Use a single tag per source and ordered tag lists for multimodal references.",
    },
    "prompt": {"type": "string", "description": "Creative directions. Required for extend, instruction_edit, and multimodal_reference."},
    "input": {
        "type": "object",
        "description": (
            "Edit settings only. Give aspect_ratio for reframe, one or more positive expand_left/right/top/bottom "
            "margins for outpaint, character_orientation ('image' or 'video') for motion_control, voice for "
            "voice_change, and target_lang for dubbing. For duration use duration_seconds where supported. "
            "For extend, duration_seconds controls the length added to the source clip. For instruction_edit, "
            "keep_audio true keeps the source clip's sound."
        ),
    },
    "endpoint": {"type": "string", "description": "Exact curated fal endpoint id to pin. A pin is never substituted."},
    "preflight": {"type": "boolean", "description": "Validate and describe the chosen plan without reserving or spending credits."},
    "confirmed": {
        "type": "boolean",
        "description": "True once the person confirmed permission to use the voice and likeness needed for voice_change, dubbing, or lip_sync.",
    },
}


@dataclass(frozen=True)
class EditRequest:
    """A request whose operation, roles, settings, and any model pin are internally consistent."""

    name: str
    operation: Operation
    candidates: tuple[Candidate, ...]
    media: dict[str, list[str]]
    prompt: str | None
    controls: dict[str, Any]


@dataclass
class EditError(Exception):
    """An actionable pre-submit failure with a machine-readable category."""

    code: str
    message: str
    rejected: list[dict[str, str]] = field(default_factory=list)


def request(
    name: str, media: dict[str, str | list[str]], prompt: str | None, controls: dict[str, Any] | None, endpoint: str | None,
) -> EditRequest:
    """Reject ambiguity and pin violations before asking the provider or looking up library media."""
    if not isinstance(name, str) or (operation := OPERATIONS.get(name)) is None:
        raise EditError("unknown_operation", f"Choose one of {', '.join(OPERATIONS)}.")
    if not isinstance(media, dict) or not media:
        raise EditError("invalid_media", "Give at least one library tag in its media role.")
    missing = set(operation.required_roles) - media.keys()
    if missing:
        raise EditError("missing_roles", f"Give {', '.join(sorted(missing))} for {name}.")
    if operation.one_of and len(media.keys() & set(operation.one_of)) != 1:
        raise EditError("invalid_media", f"Give exactly one of {' or '.join(operation.one_of)} for {name}.")
    candidates = tuple(candidate for candidate in operation.candidates if media.keys() <= candidate.fields.keys())
    if not candidates:
        raise EditError("unsupported_roles", f"{name} does not accept this combination of roles.")
    if endpoint is not None:
        candidates = tuple(candidate for candidate in candidates if candidate.endpoint == endpoint)
        if not candidates:
            raise EditError("incompatible_pin", f"{endpoint} is not a curated endpoint for {name} with these roles.")
    references = {}
    for role, value in media.items():
        if role in LIST_ROLES:
            tags = value if isinstance(value, list) else []
        else:
            tags = [value] if isinstance(value, str) else []
        if not tags or any(not isinstance(tag, str) or not TAG.fullmatch(tag) for tag in tags):
            expected = "a nonempty list of library tags" if role in LIST_ROLES else "one library tag"
            raise EditError("invalid_media", f"{role} needs {expected}, such as @shot.")
        if role in LIST_ROLES and len(tags) > REFERENCE_LIMITS[role]:
            raise EditError("invalid_media", f"{role} takes up to {REFERENCE_LIMITS[role]} tags.")
        references[role] = tags
    if prompt is not None and not isinstance(prompt, str):
        raise EditError("invalid_settings", "Give the prompt as text.")
    if prompt is not None and not operation.prompt:
        raise EditError("invalid_settings", f"Use structured input settings for {name}.")
    if operation.prompt == "required" and not (prompt and prompt.strip()):
        raise EditError("invalid_settings", f"Give a prompt for {name}.")
    settings = controls if controls is not None else {}
    if not isinstance(settings, dict):
        raise EditError("invalid_settings", "Give edit settings as an object.")
    unknown = settings.keys() - set(operation.controls)
    if unknown:
        raise EditError("invalid_settings", f"{name} does not allow these settings: {', '.join(sorted(unknown))}.")
    missing = set(operation.required_controls) - settings.keys()
    if missing:
        raise EditError("invalid_settings", f"Give {', '.join(sorted(missing))} in input for {name}.")
    if "duration_seconds" in settings:
        seconds = settings["duration_seconds"]
        if type(seconds) not in (int, float) or not 0 < seconds < math.inf or "duration" in settings:
            raise EditError("invalid_settings", "Give one positive finite duration_seconds value, without duration.")
    if "keep_audio" in settings and (type(settings["keep_audio"]) is not bool or "audio_setting" in settings):
        raise EditError("invalid_settings", "Give keep_audio as true or false, without audio_setting.")
    if name == "extend" and "duration" in settings:
        duration = settings["duration"]
        if type(duration) not in (int, float) or not 0 < duration < math.inf:
            raise EditError("invalid_settings", "Give the positive number of seconds to add as duration_seconds.")
    if name in ("animate", "transition") and settings.get("aspect_ratio", "auto") != "auto":
        raise EditError(
            "native_aspect_unsupported",
            "These anchor modes derive the frame geometry. Size the input anchor images for the required frame and verify the output.",
        )
    if name == "outpaint":
        margins = [settings.get(side, 0) for side in MARGINS]
        if not all(type(margin) is int and margin >= 0 for margin in margins) or not any(margins):
            raise EditError("invalid_settings", "Give nonnegative integer expansion margins with at least one positive margin.")
    return EditRequest(name, operation, candidates, references, prompt, settings)


def prompt_with_roles(prompt: str, requested: EditRequest, candidate: Candidate) -> str:
    """Write library tags as role labels or ordered reference labels in a single pass.

    A list role's tags, and every tag of a candidate whose endpoint names its
    media itself (`Candidate.named`), become the endpoint's reference names by
    kind and place (`@Video1`); a single role's tag otherwise becomes its role
    words (`PROMPT_ROLES`).
    """
    labels: dict[str, set[str]] = {}
    for role, tags in requested.media.items():
        for place, tag in enumerate(tags, start=1):
            label = (
                reference_name(names_for(candidate.endpoint), ROLE_KINDS[role], place)
                if role in LIST_ROLES or candidate.named else PROMPT_ROLES[role]
            )
            labels.setdefault(tag.lower(), set()).add(label)

    def label_tag(match: re.Match[str]) -> str:
        tag = match.group()
        choices = labels.get(tag.lower())
        if not choices:
            return tag
        if len(choices) != 1:
            raise EditError("ambiguous_prompt_reference", f"{tag} has several roles. Use {' or '.join(sorted(choices))} in the prompt.")
        return next(iter(choices))

    return TAG_IN_PROMPT.sub(label_tag, prompt)


def bind(
    requested: EditRequest, candidate: Candidate, schema: Schema,
) -> tuple[dict[str, Any], dict[str, list[str]]]:
    """Translate semantic roles to fields whose kinds and cardinality still match the live schema.

    Keeping the source's sound is one setting across endpoints that spell it
    differently: `keep_audio` goes to an endpoint with only an `audio_setting`
    as `origin` (kept) or `auto` (the model decides), and an `audio_setting`
    of `origin` to one with only `keep_audio` as true. An `auto` there has no
    equivalent, so that endpoint is unfit rather than told to keep or drop
    the sound the request left to the model.
    """
    references = {}
    for role, tags in requested.media.items():
        name = candidate.fields[role]
        field = schema.fields.get(name)
        if not field or field.takes != ROLE_KINDS[role] or field.many != (role in LIST_ROLES or role in candidate.listed):
            raise Unfit(f"{candidate.endpoint} no longer takes {role} in {name}.")
        references[name] = tags

    arguments = dict(requested.controls)
    if "keep_audio" in arguments and "keep_audio" not in schema.fields and "audio_setting" in schema.fields:
        arguments["audio_setting"] = "origin" if arguments.pop("keep_audio") else "auto"
    if "audio_setting" in arguments and "audio_setting" not in schema.fields and "keep_audio" in schema.fields:
        if arguments["audio_setting"] != "origin":
            raise Unfit(f"{candidate.endpoint} keeps or drops the source's sound and cannot take audio_setting {arguments['audio_setting']}.")
        del arguments["audio_setting"]
        arguments["keep_audio"] = True
    if requested.name in ("transition", "animate") and arguments.get("aspect_ratio") == "auto" and "aspect_ratio" not in schema.fields:
        arguments.pop("aspect_ratio")
    if requested.name == "outpaint" and "auto_crop" in schema.fields:
        arguments["auto_crop"] = False
    # The upscaler's own default is H.265, which many browsers do not play
    if requested.name == "upscale" and "H264_output" in schema.fields:
        arguments["H264_output"] = True
    if candidate.endpoint == KLING_TRANSITION and not (requested.prompt and requested.prompt.strip()):
        raise Unfit(f"{candidate.endpoint} requires a motion prompt for this edit.")
    if "duration_seconds" in arguments:
        seconds = arguments.pop("duration_seconds")
        field = schema.role("duration_seconds")
        if field and field.kind == "integer":
            scale = 1000 if field.name.endswith("_ms") else 1
            if round(seconds * scale) / scale != seconds:
                unit = "milliseconds" if scale == 1000 else "seconds"
                raise Unfit(f"{candidate.endpoint} takes a whole number of {unit}.")
        if assignment := placed(schema, "duration_seconds", seconds):
            arguments[assignment[0]] = assignment[1]
    if requested.prompt is not None:
        prompt = schema.prompt()
        if prompt is None:
            raise Unfit(f"{candidate.endpoint} does not take a prompt.")
        arguments[prompt.name] = prompt_with_roles(requested.prompt, requested, candidate)
    if requested.name == "multimodal_reference":
        arguments["task"] = "reference"
    if requested.name == "lip_sync" and "sync_mode" in arguments:
        mode = schema.fields.get("sync_mode")
        if mode is None or mode.kind != "string":
            raise Unfit(f"{candidate.endpoint} no longer has a lip-sync timing mode.")
    for name in arguments:
        field = schema.fields.get(name)
        if field is None or field.takes is not None or field.kind in ("object", "array"):
            raise Unfit(f"{candidate.endpoint} does not take {name} as an edit setting.")
    return arguments, references


def check_source_lengths(requested: EditRequest, candidate: Candidate, roles: dict[str, list[Any]]) -> None:
    """Apply documented reference and source runtime limits to measured library durations.

    A candidate's own source range (`Candidate.source_seconds`) holds where it
    has one, so a clip one endpoint of an operation cannot take is that
    candidate's refusal and the next is tried; otherwise the operation's.

    Raises:
        EditError: `source_duration_unsupported` for a measured clip outside the range.
    """
    known = {
        role: [seconds for seconds in durations if type(seconds) in (int, float) and 0 < seconds < math.inf]
        for role, durations in roles.items()
    }
    checks = {
        "reframe": ("source_video", 0, 60),
        "extend": ("source_video", 2, 15),
        "motion_control": ("motion_video", 0, 10 if requested.controls.get("character_orientation") == "image" else 30),
    }
    limit = candidate.source_seconds or checks.get(requested.name)
    if limit:
        role, minimum, maximum = limit
        if any(not minimum <= seconds <= maximum for seconds in known.get(role, ())):
            length = f"{minimum} to {maximum} seconds" if minimum else f"up to {maximum} seconds"
            raise EditError("source_duration_unsupported", f"{role} needs a clip {length}. Choose a clip in that range.")
    if requested.name == "multimodal_reference":
        for role in ("reference_videos", "reference_audio"):
            seconds = known.get(role, [])
            if any(not 1.8 <= value <= 30.2 for value in seconds) or sum(seconds) > 30.2:
                raise EditError(
                    "source_duration_unsupported",
                    f"{role} needs clips from 1.8 to 30.2 seconds and at most 30.2 seconds combined.",
                )
