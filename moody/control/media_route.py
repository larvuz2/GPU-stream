# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Select a production path from the agent's interpretation of a brief, without generating anything.

The agent interprets words in the person's language. This module checks the
deliverable against the renderer and preserves the different jobs of the
attached files. A plan suggests the next call. It grants no permission to
spend and does not replace the selected tool's live preflight.

A video a model makes has a look the person chooses on the card they approve,
never on a card of its own. A plan for a clip, an animation, or a production
whose look is still open (which the caller reads from the project,
`Agent.look_unsettled`) says where the choice goes (`look_first`): a clip's on
its take card, already chosen, and a production's as a picker on the one card
that locks its story and faces. An explainer is drawn in code and has no take
card, so its plan leads with the picker of drawn styles.

Every plan for one of those, and for versions of a finished one, says what its
sound is (`sound`, `soundtrack.planned`): what to design, the tool that makes
it, and that it is listened to before it is delivered. One asked for with
`audio` false says the opposite, for the reason that lets it
(`soundtrack.REASON`), which `Agent.silence_refused` holds to being one.

A production (`PRODUCTIONS`) is developed with the person in pictures before
anything is animated, in one stop: one card with the story, a face for each
lead, one picture of the story in the recommended look, kept in the library as
`STYLE_TAG` with a line of its look, and the look picker with that look chosen,
all made at 1K, on the person's image model, in one message and locked
together. Production then makes everything
else from what was locked, with nothing to approve until the take: the
character sheets, the places, the props, the voices, and, for a film of
several takes, a storyboard each, every
picture with the style picture attached and its look said in the prompt. Until
the brief says `developed`, a production routes to `development`, whose answer
sends the agent to the cinematic skill's reference for those replies rather
than standing in for it, unless the person asked for it made without stopping
(`direct`). A film can have several places, so `location` takes one library tag
or a list of them (`ONE_OR_MANY`). Every take of a film is sent its place, so
the plan of one `developed` with its cast and no place says to make them
(`UNPLACED`, under `places`) and goes on. A camera rehearsal in gray shapes
(`cinematic_guide`) belongs to production: it is made only when the person asks
for one (`preview`), for a film or commercial once it is `developed`, after its
storyboard.

The plan also names the way of working it is one of (`approach`), from the
list `approaches` holds of every way Moody makes video, film, animation, and
music. `catalog` lists that list briefly beside the workflows, and the
`approach` argument looks it up: with `catalog` it is the answer, and with any
other intent it rides on the plan as `asked`.
"""

from __future__ import annotations

import re
from datetime import datetime, timezone
from fractions import Fraction
from typing import Any

import approaches
import media_models
from media_edit import LIST_ROLES, OPERATIONS, ROLE_KINDS, TAG
from generation import (
    AUDIO_MODELS, AUDIO_SECONDS, DEFAULT_VIDEO_MODEL, HAPPY_WAN, IMAGE_ASPECT_RATIOS, IMAGE_MODELS, IMAGE_REFERENCES, IMAGE_RESOLUTIONS,
    VIDEO_ASPECT_RATIOS, VIDEO_LONGEST, VIDEO_MODELS, VIDEO_PRESETS,
    VIDEO_REFERENCES, VIDEO_RESOLUTIONS, VIDEO_SHORTEST, is_endpoint, preset_named,
)
from guide_plan import ASPECT_RATIOS, FPS, MAX_FRAMES, frame_count
import soundtrack
import video_look

# A catalog entry is also the instruction returned when the agent asks for just this workflow.
WORKFLOWS = {
    "prompt": "Return the requested explanation, script or prompt in text. No production.",
    "library": "Inspect or reuse project assets with library_list and library_look.",
    "review": "Assess the existing clip. Use cutroom inspect and the review brief. Report evidence and unknowns.",
    "resume": "Check kept files and the previous job state. Rejoin pending work before attempting a new take.",
    "image": "Generate one image or reference-based variation.",
    "clip": ("Show one take on its card and generate the approved one, preserving the exact anchors and reference "
             "roles; the card carries the look. The plan carries the clip's recipe: open no guide for it. Rehearse the "
             "camera only on request."),
    "speech": "Speak only the displayed words in the authorized voice.",
    "sound": "Make a sound effect.",
    "music": "Make a score or song.",
    "mesh": "Use fal.search for a mesh with the required format and views, then fal.read and fal.run.",
    "edit": "Use Cut Room for a local change. For a specialized transformation preflight media_edit.",
    "dialogue": "Replace one line in a timeline shot using an approved audio tag and shot.dialogue.",
    "variants": "Keep one approved body and build only the requested hooks with cutroom variants.",
    "commercial": ("Resolve the product, approved claims, presenter, and placement. Lock the story, the key picture, the "
                   "faces, and the look on one card, then make the references, the "
                   "storyboards of a film of several takes, and the takes (a held video: that clip first). Rehearse the camera "
                   "only on request."),
    "film": ("Lock the story, the key picture, the faces, and the look on one card, then "
             "make the references, the storyboards of a film of several takes, and the takes (where one short clip with sound is held for them, that clip "
             "first). Choose finals by dialogue, runtime, and geometry. Rehearse the camera only on request."),
    "series": "Build a production library for an episode, series or multi-placement campaign.",
    "music_video": "Build shots to the supplied track and cut on its timing.",
    "explainer": "Plan drawn scenes around the narration with motion or code-film.",
    "animation": "Keep illustrated characters consistent with animated-short.",
}
# Several images can describe the cast. An anchor, editable source, or motion guide occupies one slot.
ROLES = {
    **ROLE_KINDS,
    "cast": "image", "wardrobe": "image", "product": "image", "location": "image", "style": "image",
    "voice": "audio", "soundtrack": "audio", "mask": "image", "sketch": "image",
}
DELIVERY_RATIOS = sorted(set(VIDEO_ASPECT_RATIOS) | set(IMAGE_ASPECT_RATIOS))
PRESERVE = ["picture", "audio", "dialogue", "timing", "identity", "product", "logo", "text", "outside_mask", "boundaries"]
MANY = {"cast", "wardrobe", *LIST_ROLES}
# Roles that take one library tag as it is or several as a list: a film can have more than one place.
ONE_OR_MANY = {"location"}
GUIDE_INTENTS = {"clip", "film", "commercial"}
PRODUCTIONS = {"film", "commercial", "series", "music_video"}
# The library tag of the picture that holds a production's chosen art style
STYLE_TAG = "@style"
DEVELOPMENT = ("Read the cinematic skill's references/development.md and nothing else: it holds the opening whole, its "
               "calls and cards ready to copy. Where the story is yours to make up, first read what is trending with its two "
               "calls, for the hook. The message after it shows their film before it asks: the brief on a card to "
               f"read, one picture of their story in it (its strongest moment, kept as {STYLE_TAG} with a one-sentence look "
               f"line, resolution 1K, no model named), the leads' faces, one each, with {STYLE_TAG} attached, and one card "
               "with the story, that picture, the faces, and the look picker with the picture's art style chosen, which locks them "
               "all. Where they pick another style, draw the picture and the faces again in it and show them once to lock before any sheet; where they named the "
               "style, draw in it and leave the picker out. Then plan "
               "again with developed=true and their tags by role, the style picture as style. Where one short clip with sound "
               "is held for them, that clip is made from the key picture before any sheet. A message that already holds the "
               "story, the style, and the length is planned with direct=true instead.")
# What a film developed with its cast and no place is told: production makes its places, since a take is sent its own
UNPLACED = ("Every take is sent its place, and this film has none yet: make one picture of each place it uses, in one "
            f"message with the character sheets, {STYLE_TAG} attached and the look said in the prompt, and go on. Options of a "
            "place only when the person asks for them.")
# What a plan whose look is open says of a clip: the take card asks, so nothing stops before it
TAKE_LOOK = ("No look is chosen yet, and no card asks for it: write the take in the art style you recommend "
             "(hyper-realistic, mf-hyperreal, when nothing suggests otherwise) and give show_take its id as style. The take "
             "card shows it chosen, with a Change control. Where their own words settled it (\"as an anime\", \"you "
             "choose\"), also give show_take those words as `look`.")
# The same for a production, whose one card locks its story, faces, and look together
FILM_LOOK = ("No look is chosen yet, and no card asks it alone: put the look picker on the film card, with the style your "
             "key picture is drawn in chosen. Where their own words settled it, leave the picker out.")
# The deliverables whose plan says where its look is chosen while it is open
LOOK_INTENTS = {"clip", "animation", "explainer", *PRODUCTIONS}
# The deliverables whose plan says what their sound is
SOUND_INTENTS = LOOK_INTENTS | {"variants"}
# How the card of a video drawn in code is filled, from the set of styles that are drawn
DRAWN_LOOKS = ("A drawn video takes drawn styles, not art styles: fill styles with four to eight ids video_styles answers for "
               "the subject with kind drawn, a whiteboard, a chart, and a map among them where they fit.")
LOOK_ROLES = {"cast", "wardrobe", "product", "location", "style", "reference_image", "reference_images"}
GUIDE_SECONDS = MAX_FRAMES / FPS
# The most characters of an `approach` lookup: a pasted link with what the person said around it
APPROACH_CHARACTERS = 4000
PROPERTIES = {
    "preserve": {"type": "array", "items": {"type": "string", "enum": PRESERVE}, "uniqueItems": True,
                 "description": "Material that must survive unchanged. Supply a mask for outside_mask."},
    "language": {"type": "string", "description": "Requested spoken or target language, e.g. es or es-MX."},
    "output_format": {"type": "string", "description": "Required delivery file format, e.g. mp4 or png."},
    "preference": {"type": "string", "enum": ["quality", "speed", "price"]},
    "intent": {"type": "string", "enum": ["catalog", *WORKFLOWS]},
    "media": {
        "type": "object",
        "description": "Existing library tags by intended role. Use start_frame for an exact opening, cast for identity, "
                       "and location for one place or a list of several.",
        "properties": {
            role: ({"type": "array", "items": {"type": "string"}, "minItems": 1} if role in MANY else
                   {"type": ["string", "array"], "items": {"type": "string"}, "minItems": 1} if role in ONE_OR_MANY else
                   {"type": "string"})
            for role in ROLES
        },
        "additionalProperties": False,
    },
    "seconds": {"type": "number", "exclusiveMinimum": 0, "description": "Required final runtime in seconds."},
    "aspect_ratio": {"type": "string", "enum": DELIVERY_RATIOS},
    "resolution": {"type": "string", "description": "Required output tier, e.g. 1080p."},
    "width": {"type": "integer", "minimum": 1, "description": "Exact delivery width in pixels. Include height."},
    "height": {"type": "integer", "minimum": 1, "description": "Exact delivery height in pixels. Include width."},
    "fps": {"type": ["number", "string"],
            "description": "Delivery frames per second, e.g. 24 or 30000/1001."},
    "on_camera": {"type": "boolean", "description": "Visible synchronized speech."},
    "audio": {"type": "boolean", "description": "Leave out: a video is delivered with sound. False only with "
              f"{soundtrack.REASON}."},
    soundtrack.REASON: soundtrack.REASON_SCHEMA,
    "model": {"type": "string", "description": "A model the person chose, including an earlier choice for this work."},
    "operation": {"type": "string", "enum": list(OPERATIONS), "description": "For a specialist edit, the media_edit operation to preflight."},
    "local_only": {"type": "boolean", "description": "Keep original pixels or tracks. No generative edit."},
    "direct": {"type": "boolean", "description": "The person asked for it made without stopping to agree first."},
    "preview": {"type": "boolean", "description": "The person asked for a camera rehearsal."},
    "developed": {"type": "boolean", "description": "True once the person has locked the card with the story, the "
                  "cast's faces, and the key picture in the art style they chose."},
    "approach": {"type": "string", "description": "A way of making video, film, animation, or music the person points to: "
                 "an approach's id, a creator's name, a tutorial's link, or what they said. Answers its steps, the skill to "
                 "open, and where it comes from."},
}


def bindings(media: dict[str, Any]) -> list[tuple[str, str]]:
    """Validate role cardinality before resolving any library or model references.

    A role in `MANY` takes a list, a role in `ONE_OR_MANY` a bare tag or a list,
    and any other role exactly one bare tag. Returns each role and tag in order.
    """
    if not isinstance(media, dict):
        raise ValueError("Supply media as a map of roles to library tags.")
    found = []
    for role, value in media.items():
        if role not in ROLES:
            raise ValueError(f"Unknown media role {role}. Keep its purpose explicit.")
        tags = value if role in MANY or (role in ONE_OR_MANY and isinstance(value, list)) else [value]
        if not isinstance(tags, list) or not tags or not all(isinstance(tag, str) and TAG.fullmatch(tag) for tag in tags):
            raise ValueError(f"{role} needs " + ("a list of @tags." if role in MANY else
                                                 "one @tag or a list of @tags." if role in ONE_OR_MANY else
                                                 "exactly one @tag."))
        found.extend((role, tag) for tag in tags)
    return found


def candidates(intent: str, media: dict[str, Any], seconds: float | None, resolution: str | None) -> dict[str, str]:
    """Return eligible interchangeable defaults by endpoint, preserving the curated order for a cold start.

    Moody's own choice leads each list (`generation.DEFAULT_IMAGE_MODEL`, `DEFAULT_VIDEO_MODEL`).
    """
    count = len(bindings(media))
    if intent == "image":
        if resolution and resolution.upper() not in IMAGE_RESOLUTIONS:
            return {}
        return {pair[bool(media)]: name for name, pair in IMAGE_MODELS.items()
                if count <= IMAGE_REFERENCES[name] and (name != "quick" or resolution is None)}
    if intent == "clip" and count <= VIDEO_REFERENCES:
        first = {}
        if (resolution is None or resolution in VIDEO_PRESETS[DEFAULT_VIDEO_MODEL].resolutions) and takes_media(
            DEFAULT_VIDEO_MODEL, media, seconds
        ):
            first = {VIDEO_PRESETS[DEFAULT_VIDEO_MODEL].endpoint(bool(media)): DEFAULT_VIDEO_MODEL}
        return first | {VIDEO_MODELS[name][bool(media)]: name for name in ("standard", "fast")
                        if (seconds is None or VIDEO_SHORTEST <= seconds <= VIDEO_LONGEST[name] and int(seconds) == seconds)
                        and (resolution is None or resolution in VIDEO_RESOLUTIONS[name])}
    return {}


def takes_media(name: str, media: dict[str, Any], seconds: float | None) -> bool:
    """Whether a preset takes this many references of each kind, for a whole number of seconds it makes."""
    offer = media_models.preset_offer(name)
    kinds = [ROLES[role] for role, _ in bindings(media)]
    need = media_models.Need(
        "video", seconds=None if seconds is None else int(seconds),
        pictures=kinds.count("image"), clips=kinds.count("video"), sounds=kinds.count("audio"),
    )
    return offer is not None and (seconds is None or int(seconds) == seconds) and media_models.fits(offer, need) is None


def resolve(
    intent: str, media: dict[str, Any] | None = None, seconds: float | None = None, aspect_ratio: str | None = None,
    resolution: str | None = None, on_camera: bool = False, audio: bool | None = None, model: str | None = None,
    operation: str | None = None, local_only: bool = False,
    width: int | None = None, height: int | None = None, fps: float | str | None = None,
    preserve: list[str] | None = None, language: str | None = None, output_format: str | None = None,
    direct: bool = False, preview: bool = False, developed: bool = False, silent_because: str | None = None,
    approach: str | None = None, tuned: approaches.Tuning = approaches.AS_SHIPPED,
) -> dict[str, Any]:
    """Return the next step and the constraints it must preserve. Routes never execute a tool.

    A production that is neither `developed` nor `direct` returns `development` once the brief is
    valid, after the routes that only edit or extend existing work (`variants`, `local_only`,
    `dialogue`). `preview` reaches `cinematic_guide` for a clip, and for a film or commercial
    only when it is `developed`, whatever its length. The plan of a film `developed` with a cast
    and no `location` says under `places` to make them (`UNPLACED`).
    `approach` is looked up as `approaches.answer` reads it, weighed as the operator has it
    (`tuned`). `audio` false with a
    recording's tag as `silent_because` is a video of clips with no sound of their own, delivered
    with that recording; with the person's words, one delivered silent.
    """
    if approach is not None and (not isinstance(approach, str) or not 0 < len(approach.strip()) <= APPROACH_CHARACTERS):
        raise ValueError(f"Give the approach as text of at most {APPROACH_CHARACTERS} characters.")
    if intent == "catalog":
        if approach is not None:
            return approaches.answer(approach, tuned)
        return {"workflows": WORKFLOWS, "approaches": approaches.catalog(tuned), "operations": {
            key: {"roles": spec.required_roles, "one_of": spec.one_of, "controls": spec.required_controls}
            for key, spec in OPERATIONS.items()
        }}
    if not isinstance(intent, str) or intent not in WORKFLOWS:
        raise ValueError("Choose an intent from media_route with intent=catalog.")
    media = {} if media is None else media
    model = preset_named(model) if isinstance(model, str) else model
    if model == "cinematic" and intent in ("film", "commercial"):
        # The film route names no model: a film is planned as one that pins none
        model = None
    bound = bindings(media)
    if seconds is not None and (type(seconds) not in (int, float) or not 0 < seconds < float("inf")):
        raise ValueError("The final duration must be positive and finite.")
    if aspect_ratio is not None and aspect_ratio not in DELIVERY_RATIOS:
        raise ValueError("Unsupported frame. Check the intended delivery format.")
    if width is not None or height is not None:
        if type(width) is not int or type(height) is not int or min(width, height) < 1:
            raise ValueError("Supply both width and height as positive whole pixels.")
        ratio = Fraction(width, height)
        if aspect_ratio in (None, "auto"):
            aspect_ratio = f"{ratio.numerator}:{ratio.denominator}"
        elif ratio != Fraction(aspect_ratio.replace(":", "/")):
            raise ValueError("The requested dimensions and aspect ratio disagree.")
    rate = None
    if fps is not None:
        try:
            if type(fps) not in (int, float) and not (isinstance(fps, str) and re.fullmatch(r"[0-9]+/[0-9]+", fps)):
                raise ValueError
            rate = Fraction(fps)
            if rate <= 0:
                raise ValueError
        except (OverflowError, ValueError, ZeroDivisionError) as error:
            raise ValueError("Supply a positive frame rate like 24 or 30000/1001.") from error
    if preserve is not None:
        if not isinstance(preserve, list) or any(item not in PRESERVE for item in preserve) or len(set(preserve)) != len(preserve):
            raise ValueError("Give each protected element once using the listed preserve values.")
        if "outside_mask" in preserve and "mask" not in media:
            raise ValueError("Bind the allowed edit region as mask before changing the image.")
        if audio is False and {"audio", "dialogue"} & set(preserve):
            raise ValueError("Resolve whether to retain the protected audio or deliver a silent file.")
    if silent_because is not None and audio is not False:
        raise ValueError(f"{soundtrack.REASON} goes with audio false alone. Leave both out for a video with sound.")
    for value in (resolution, model, operation, language, output_format, silent_because):
        if value is not None and (not isinstance(value, str) or not value.strip()):
            raise ValueError("Supply nonempty text for the selected model, operation, language, reason and format settings.")
    if (not all(type(flag) is bool for flag in (local_only, on_camera, direct, preview, developed))
            or audio is not None and type(audio) is not bool):
        raise ValueError("Use true or false for audio, on_camera, local_only, direct, preview, and developed.")
    if direct and preview:
        raise ValueError("Choose either a camera rehearsal or direct generation.")
    constraints = {name: value for name, value in {
        "seconds": seconds, "aspect_ratio": aspect_ratio, "resolution": resolution, "audio": audio,
        soundtrack.REASON: silent_because, "model": model,
        "language": language, "output_format": output_format, "preserve": preserve,
        "width": width, "height": height, "fps": fps, "local_only": local_only or None, "on_camera": on_camera or None,
        "direct": direct or None, "preview": preview or None, "developed": developed or None,
    }.items() if value is not None}
    plan = {"intent": intent, "media": media, "constraints": constraints, "instruction": WORKFLOWS[intent]}
    if approach is not None:
        plan["asked"] = approaches.answer(approach, tuned)
    mute = audio is False and not soundtrack.names_recording(silent_because)

    if intent in SOUND_INTENTS and not local_only:
        plan["sound"] = soundtrack.planned(audio, silent_because)
    if intent == "commercial":
        plan.update(reference="video/references/commercials.md",
                    delivery="Verify approved claims and rights. Composite exact logos and copy locally. Check final length.")
    if width or rate or audio is False or output_format or language or preserve:
        plan["verify"] = ("Plan the local export before generation. Compare protected material with the originals. "
                          "Verify format, frame rate, audio and requested language on the export.")

    def choose(route: str, tool: str | None = None, **steps: Any) -> dict[str, Any]:
        """Keep delivery constraints and reference roles even when a renderer is ruled out."""
        fits = approaches.for_plan(intent, route, steps.get("operation"), tuned)
        return {**plan, "route": route, "next": tool, **({"approach": fits} if fits else {}), **steps}

    if intent in ("prompt", "library", "review", "resume"):
        return choose(intent, {"library": "library_list", "review": "library_look", "resume": "library_list"}.get(intent))
    if operation and (operation not in OPERATIONS or intent != "edit"):
        raise ValueError("Choose a supported operation with intent=edit for a specialized transformation.")
    if intent == "variants":
        return choose("variants", "workspace", skill="video", reference="references/variants.md",
                      check="Use only existing material." if local_only else "Approve the common body before making hooks.",
                      flags=["--no-audio"] if mute else [])
    if local_only:
        return choose("local_edit", "workspace", skill="cutroom", check="Use only existing media. Verify unchanged regions.")
    if "mask" in media and intent in ("image", "edit", "clip"):
        return choose("field_binding", "fal_model" if model and is_endpoint(model) else "fal_models",
                      check="Verify the mask slot and polarity. Composite original pixels outside the mask and compare.")
    if intent == "dialogue":
        if model and model != OPERATIONS["lip_sync"].candidates[0].endpoint:
            return choose("check_pin", "fal_model" if is_endpoint(model) else "fal_models",
                          check="Verify the selected model supports the approved audio and preserves shot timing.")
        return choose("dialogue", "shot_dialogue", skill="cinematic", consent_required=True,
                      check="Verify voice rights, exact words, stems and sync.")
    if intent in PRODUCTIONS and not (developed or direct):
        return choose("development", "Skill", skill="cinematic", reference="references/development.md",
                      check=DEVELOPMENT + (" The camera rehearsal belongs to production, after the storyboard."
                                           if preview else ""))
    if intent == "film" and not direct and "cast" in media and "location" not in media:
        plan["places"] = UNPLACED
    if intent in ("series", "music_video") or (
        intent in ("commercial", "film") and seconds and seconds > GUIDE_SECONDS and not preview
    ):
        return choose("production", "Skill", skill="movie", check=(
            "Preserve the requested delivery and selected model." if direct else
            "With the art style chosen and the story, the key picture, and the faces locked, make the character sheets and "
            "the places, storyboard each sequence, then make its takes, with nothing to approve until the first. "
            "Preserve the requested delivery. Rehearse the camera only on request."
        ))
    if intent in ("explainer", "animation"):
        return choose(intent, "Skill", skill="motion" if intent == "explainer" else "animated-short")
    if intent == "mesh":
        return choose("mesh", "fal_models")
    if intent in GUIDE_INTENTS and preview and set(media) <= LOOK_ROLES:
        guide_settings: dict[str, Any] = {"action": "plan"}
        note = "Carry each look tag's role into the guide brief. Review the local preview before preparing a provider draft."
        if seconds is not None and seconds <= GUIDE_SECONDS:
            frames = frame_count(seconds)
            guide_settings["seconds"] = seconds
            if frames / FPS != seconds:
                note += f" The preview rounds to {frames} frames at {FPS} fps. Check the exact delivery duration separately."
        if aspect_ratio in ASPECT_RATIOS:
            guide_settings["aspect_ratio"] = aspect_ratio
        if aspect_ratio not in (None, "auto", *ASPECT_RATIOS):
            note += " Choose a preview frame and agree on the conversion to the requested delivery frame."
        if seconds is not None and seconds > GUIDE_SECONDS:
            note += f" Plan the first sequence within the guide's {GUIDE_SECONDS:g}-second limit."
        return choose("cinematic_guide", "cinematic_guide", input=guide_settings, check=note,
                      handoff={key: constraints[key] for key in ("model", "audio") if key in constraints})
    if intent in ("film", "commercial"):
        if model in (*VIDEO_MODELS, *VIDEO_PRESETS):
            pinned = VIDEO_MODELS[model][bool(media)] if model in VIDEO_MODELS else VIDEO_PRESETS[model].endpoint(bool(media))
            return choose("check_pin", "fal_model", endpoint=pinned,
                          check="Plan cuts within the selected model's take limits. Verify all supplied roles and delivery constraints.")
        if model:
            return choose("check_pin" if is_endpoint(model) else "find_pin", "fal_model" if is_endpoint(model) else "fal_models",
                          check="Plan shots for the selected model. Verify every role, take limit, and delivery format before generation.")
        if seconds is not None and seconds < 2:
            return choose("custom_cut", "Skill", skill="video", rejected=["An acted take needs at least two seconds."],
                          check="Use a local cut or trim a longer source to the requested duration.")
        if on_camera or (seconds and seconds > 60):
            if aspect_ratio not in (None, "auto", "9:16", "16:9", "21:9") or resolution not in (None, "480p", "720p", "1080p"):
                return choose("custom_cut", "Skill", skill="video", rejected=["Acted recipe frame or resolution mismatch."],
                              check="Verify the model and assembler support native delivery before casting.")
            return choose("acted", "Skill", skill="cinematic", check="One take up to 43s (45 on Happy Wan), its shots as beats; longer, the fewest takes, "
                          "cut where a scene changes. Confirm dialogue.")
        rejected = []
        if seconds is not None and not 10 <= seconds <= 90:
            rejected.append("Mini films require 10 to 90 seconds.")
        if (aspect_ratio not in (None, "auto", "9:16") or resolution not in (None, "1080p")
                or width and (width, height) != (1080, 1920)):
            rejected.append("Mini films use a vertical 1080x1920 edit with 720p source clips.")
        if rate is not None and rate != 24:
            rejected.append("Mini films use 24 frames per second.")
        if rejected or intent == "commercial":
            return choose("spot" if intent == "commercial" else "custom_cut", "Skill", skill="video",
                          rejected=rejected, check="Plan shots for the exact frame and duration. Composite locked marks locally.")
        check = "Plan timed beats, animate each shot and check the cut."
        if mute:
            check += " Export video only with ffmpeg -i CUT.mp4 -map 0:v:0 -c:v copy -an SILENT.mp4 and inspect --audio absent."
        return choose("minifilm", "Skill", skill="cinematic", check=check)
    if "end_frame" in media and "start_frame" not in media:
        raise ValueError("A closing anchor requires the opening frame. Do not turn it into a reference.")
    if "motion_video" in media and "subject_image" not in media:
        raise ValueError("Motion transfer needs the subject_image as well as the performance.")
    if operation is None:
        if "end_frame" in media:
            operation = "transition"
        elif "motion_video" in media:
            operation = "motion_control"
        elif "dialogue_audio" in media and "source_video" in media:
            operation = "lip_sync"
        elif intent == "clip" and media.keys() & LIST_ROLES:
            operation = "multimodal_reference"
        elif set(media) == {"start_frame"} and intent == "clip":
            operation = "animate"
    if operation:
        spec = OPERATIONS[operation]
        compatible = [c for c in spec.candidates if set(media) <= c.fields.keys()]
        if not media or not set(spec.required_roles) <= media.keys() or (spec.one_of and len(set(spec.one_of) & media.keys()) != 1):
            raise ValueError(f"Check {operation} inputs. Required roles {spec.required_roles}, choose one of {spec.one_of}.")
        if not compatible or model and model not in {c.endpoint for c in compatible}:
            return choose("field_binding", "fal_model" if model and is_endpoint(model) else "fal_models",
                          check="Verify every anchor and reference. Do not drop a role or change the model.")
        settings = {"duration_seconds": seconds, "aspect_ratio": aspect_ratio, "resolution": resolution, "generate_audio": audio}
        check = "Check roles, endpoint, settings and rights before submitting."
        if operation == "dubbing" and language and re.fullmatch("[a-z]{2}", language):
            settings["target_lang"] = language
        if operation == "extend":
            settings.pop("duration_seconds")
            check = "Probe the source. Pass only additional seconds to media_edit, then verify final runtime and join."
        if operation in ("animate", "transition"):
            # The provider takes geometry from the first frame. Keep the requested delivery in constraints.
            settings.pop("aspect_ratio")
            check = "Verify and size the anchors to the final aspect first. Inspect the delivered frame and boundaries."
        return choose("specialist", "media_edit", operation=operation, preflight=True,
                      input={key: value for key, value in settings.items() if key in spec.controls and value is not None},
                      endpoints=[c.endpoint for c in compatible if not model or c.endpoint == model],
                      required_controls=spec.required_controls, controls=spec.controls, checks=spec.checks,
                      prompt=spec.prompt, consent_required=spec.consent,
                      check=check)
    if intent == "edit":
        return choose("local_edit", "workspace", skill="cutroom")
    if set(media) & {"mask", "sketch", "source_video", "source_audio", "soundtrack", "dialogue_audio"}:
        return choose("field_binding", "fal_model" if model and is_endpoint(model) else "fal_models",
                      check="Inspect required fields. Use fal.run with explicit media fields, or edit the existing timeline.")
    if intent in AUDIO_MODELS and bound:
        return choose("field_binding", "fal_model" if model and is_endpoint(model) else "fal_models",
                      check="Use explicit fields for audio conditioning. Check rights and voice consent.")
    if model:
        if intent == "clip" and model == "cinematic":
            if set(media) <= LOOK_ROLES and (seconds is None or 2 <= seconds <= 45 and int(seconds) == seconds) and (
                resolution is None or resolution in ("480p", "720p", "1080p")
            ) and aspect_ratio in (None, *VIDEO_ASPECT_RATIOS):
                return choose("clip", "generate_video", references=[tag for _, tag in bound], model=model)
            return choose("check_pin", "fal_model", endpoint=HAPPY_WAN,
                          check="Check the selected model's clip, reference and delivery constraints before generation.")
        if (model in IMAGE_MODELS and intent == "image") or (model in VIDEO_MODELS and intent == "clip"):
            if model not in candidates(intent, media, seconds, resolution).values() and not (
                model == "draft" and resolution in (None, "480p") and "standard" in candidates(intent, media, seconds, resolution).values()
            ):
                return choose("check_pin", "fal_models", check="Verify constraints on the selected model before spending.")
        elif intent == "clip" and model in VIDEO_PRESETS:
            if not takes_media(model, media, seconds) or resolution not in (None, *VIDEO_PRESETS[model].resolutions):
                return choose("check_pin", "fal_models", check="Verify constraints on the selected model before spending.")
        elif not is_endpoint(model):
            return choose("find_pin", "fal_models", check="Verify aliases and version. Keep the pin or ask before substitution.")
        else:
            return choose("check_pin", "fal_model", check="Verify active status, exact roles and format on this endpoint.")
    if intent in AUDIO_MODELS:
        if intent in AUDIO_SECONDS and seconds is not None:
            shortest, longest = AUDIO_SECONDS[intent]
            if not shortest <= seconds <= longest:
                return choose("discover", "fal_models", check="Verify actual length limits or plan a timed assembly.")
        return choose("audio", "generate_audio", kind=intent)
    if intent == "clip" and set(media) & {"source_image", "subject_image"}:
        return choose("field_binding", "fal_models", check="Resolve the image as identity, opening frame or editable source.")
    if intent == "image" and any(ROLES[role] != "image" for role in media):
        return choose("field_binding", "fal_models")
    if "start_frame" in media:
        return choose("field_binding", "fal_models", check="Require an explicit opening slot and every other supplied role.")
    if aspect_ratio and aspect_ratio not in (IMAGE_ASPECT_RATIOS if intent == "image" else VIDEO_ASPECT_RATIOS):
        return choose("discover", "fal_models", check="Verify native aspect support or plan an approved local crop or pad.")
    options = candidates(intent, media, seconds, resolution)
    if not options:
        return choose("discover", "fal_models", check="Check length, format and reference limits. Keep the requested output.")
    return choose(intent, "generate_image" if intent == "image" else "generate_video",
                  references=[tag for _, tag in bound], **({"model": model} if model else {}))


def asks_look(plan: dict[str, Any]) -> bool:
    """Whether a plan is for a video whose look is the person's to choose first, where nothing has settled it.

    One made without stopping to agree (`direct`) or by a local cut chooses
    nothing, a camera rehearsal is gray shapes, a change to existing footage
    keeps the look it has, and a production past its development has its own.
    """
    return (
        plan["intent"] in LOOK_INTENTS
        and (plan["intent"] not in PRODUCTIONS or plan["route"] == "development")
        and plan["next"] != "cinematic_guide"
        and not {"direct", "local_only"} & plan["constraints"].keys()
        and not {"source_video", "mask"} & plan["media"].keys()
    )


def look_first(plan: dict[str, Any]) -> dict[str, Any]:
    """A plan whose look is still open, saying where the person chooses it.

    A clip and an animation stop once, at their take card, so the plan keeps
    its own next step and `look` says how the take names the look. A
    production's `look` carries the picker for its one film card
    (`video_look.card`), with how to fit it to the subject, each style shown on
    a person but for a commercial, since a story has one. An explainer is drawn
    and has no take card, so its plan leads with the picker of drawn styles,
    which the agent looks up, and names its own next step as `then`. The rest
    of the plan is as it was resolved.
    """
    intent = plan["intent"]
    if intent == "explainer":
        card = video_look.card(drawn=True)
        card["components"]["styles"] = []
        first = {
            "why": ("No look is chosen for this video yet. Where their own words already settled it (\"you choose\"), show "
                    "no card: go on to `then`."),
            "show_ui": card,
            "fit": DRAWN_LOOKS,
        }
        return {"intent": intent, "next": "show_ui", "first": first, "then": plan["next"],
                **{key: value for key, value in plan.items() if key not in ("intent", "next")}}
    if intent not in PRODUCTIONS:
        return {**plan, "look": {"where": TAKE_LOOK}}
    someone = intent != "commercial" or {"cast", "subject_image"} & plan["media"].keys() or plan["constraints"].get("on_camera")
    card = video_look.card("person" if someone else "place")
    return {**plan, "look": {"where": FILM_LOOK, "picker": card["components"], "fit": video_look.fitting()}}


def outstanding(store: Any, project_id: str) -> dict[str, Any]:
    """Show a bounded, project-only list of recoverable jobs, never a private URL, billing reference or provider ID."""
    actions = {
        "ready": "resume_same_settings",
        "sending": "wait_for_acknowledgement",
        "uncertain": "reconcile_with_provider",
        "acknowledged": "resume_same_settings",
        "canceling": "confirm_cancellation",
        "result": "recover_existing_result",
    }
    limit = 50
    rows = store.rows(
        "fal_jobs", project_id=f"eq.{project_id}", state=f"in.({','.join(actions)})",
        select="reference,member,state,created_at,retry_at,lease_until", order="created_at.desc", limit=str(limit + 1),
    )
    groups: dict[str, list[dict[str, Any]]] = {}
    for row in rows[:limit]:
        member = {
            "position": row["member"] + 1, "state": row["state"], "action": actions[row["state"]],
            "created_at": row["created_at"],
        }
        if row["state"] == "sending" and (not row.get("lease_until")
                or datetime.fromisoformat(row["lease_until"]) <= datetime.now(timezone.utc)):
            member["action"] = "reconcile_with_provider"
        if row.get("retry_at"):
            member["retry_at"] = row["retry_at"]
        groups.setdefault(row["reference"], []).append(member)
    return {"incomplete": [sorted(group, key=lambda item: item["position"]) for group in groups.values()],
            "truncated": len(rows) > limit}
