# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""A take: what one video will be, second by second, which the person reads, edits, and approves before it is made.

Video is the most expensive thing the studio makes, so a generated video is
proposed first as a take on a card in the conversation (`Agent.tool_show_take`)
and made only from what the person approved there (`Agent.tool_generate_video`
with `take`). A take is plain data the agent writes and the person edits:

- what is made: the model, the length in whole seconds, the frame, the
  resolution, and whether it has its own sound;
- the references it uses, each a library tag with the part it plays
  (`ROLES`: a character, the place, a prop, a voice, the frame it continues
  from, ...);
  A take's references are sent approved library entries first
  (`approved_first`), so the faces, place, and style the project is built
  from lead what the model is given;
- its beats (`Beat`): a timeline from 0 to the length with no gap and no
  overlap, each one shot in five written parts (`BEAT_FIELDS`): the camera
  (size, angle, lens, move, speed), the frame (the composition as a map of
  foreground, middle, and background), the action (who does what where, tags
  written in the text), the world (the light and what moves by itself), and
  what is heard;
- its standing paragraphs (`STANDING`): what holds for the whole clip (look,
  staging, lighting, camera discipline, acting, continuity, music, and what
  to avoid), whose house defaults are kept here, once, and filled in where the
  agent leaves one out. Staging, lighting, and music have no default, and an empty one is not
  in the prompt. The agent is taught them through the tool's description,
  which is built from the same table, so the card and the agent read one
  source.

A take's text runs long, so one the agent shows again, or the next one of a
film, need say only what is new: what it leaves out comes from the take it is
like (`filled`).

The prompt a take is sent as is assembled here alone (`assemble`), from the
same take the card shows, so the words the person approves are the words
sent. Video models read prompts in different shapes, so assembly sits behind
one interface (`PromptFamily`) with one implementation per family of models
(`family_for`): `timed` for the models that follow a timestamped shot list
(Kling 4.5, Seedance 2.5 and its Flash, Happy Wan, and Muse Video 2), laid
out as the cinematic skill's chunk prompt
(`skills/cinematic/references/prompt.md`); `paragraph` for every other
endpoint, which reads one flowing paragraph with the times said in words.

`cinematic` is a route and not a model: the film route. A take on it says so
with `film` (`Take.film`), kept on its card beside it, while its `model`
names what really makes it, the person's own video model or the one that
takes what that cannot (`media_models.settle`, which `Agent.tool_show_take`
asks before a take is read). A take read with the model `cinematic` is a film
on Happy Wan, which is what a card holding that name was made with, so an
approval given for one still holds. A take is held to its model's lengths,
frames, resolutions, and longest prompt (`offer_of`): a preset's own, else
what the card lists for that endpoint.

A take the agent writes thin makes a thin video, so one it shows for a model
that follows a shot list is held to being written in full, its shots and the
general part around them (`thin`).

A film take is held to the cinematic route's rules here
(`cinematic_refusal`), since steps written only in a skill get skipped and a
take is where they meet what is sent:

- A character is sent as their character sheet, never their face alone. The
  take names the character by their own entry's tag, which the card shows by
  that entry's picture (the face the person approved), and the control plane
  sends the entry of the library whose `variant_of` names the character and
  whose `view` is `sheet` (`sheet_of`, `stand_ins`): a turnaround of the whole
  figure from every side, which holds the body and the costume a face cannot.
  The agent names the character rather than the sheet, so the picture sent is
  settled by the library and not by which tag the agent remembered; a sheet
  named in its place is refused, as is a character named in another role.
- A storyboard panel is never sent: the panels are the plan the person
  approved, and the take's beats say what they show (who enters from where,
  the sides of frame, the shot size and lens, the camera move and its speed,
  the composition). The one picture sent as a `frame` is the frame the take
  continues from, which `video_frame` marks on the file it keeps
  (`CONTINUATION_MARK`), so a panel cannot pass for one by its name.
- The pictures a take is sent are its characters' sheets, its places, its
  props (an object the story turns on, a commercial's product), and the frame
  it continues from: a style picture or any other picture is said in the
  beats instead, so the model is given entities of the film and nothing it
  would paste in.
- A take shows its place: one without a `place` reference is refused, so a
  film cannot reach its takes with the places step skipped.
- A piece one generation can make is one take: a card of several film takes
  of one model that run no longer together than its longest take is refused.

What a take costs is computed here too (`quote`), from the same units the
generation reserves and is charged by (`video_units`, and for Kling the board
its film opens on, `board`), so the number on the card is the number charged.
Approval is keyed by the take's content
(`content_hash`): an approved take that the agent later shows changed is not
approved until the person approves it again.

What a take costs in time is on the card too (`expected_minutes`), wherever
its model's pace was measured, since an acted take runs from minutes to most
of an hour by its length and its resolution, and the person choosing both is
the one who waits. Two things follow from it where a take is long to make
(`LONG_WAIT`): a resolution over `USUAL_RESOLUTION` that nobody asked for
comes down to it as the card is written (`long_for_sharpness`), and a film's
take that is not already a draft is offered as a fast first version
(`fast_first`), so the person sees their film move before they wait for it.
"""

from __future__ import annotations

import hashlib
import json
import math
import re
import unicodedata
from collections.abc import Mapping, Sequence
from dataclasses import dataclass, replace
from typing import Any, Callable, Protocol

import board
import looks
import media_models
import styles
from guide_spec import WRITTEN_CAMERA
from approval import STATUS, STATUSES, normal_status, settled_metadata
from generation import (
    KLING,
    KLING_FRAME,
    KLING_PROMPT_CHARACTERS,
    KLING_WORDS,
    VIDEO_ASPECT_RATIOS,
    VIDEO_FRAME,
    VIDEO_MODELS,
    VIDEO_PRESETS,
    VIDEO_REFERENCES,
    VIDEO_RESOLUTIONS,
    Price,
    counted_cost,
    video_kilotokens,
    video_preset,
)
from media_models import PROMPT_CHARACTERS, Need, Offer

# A take's id, which the agent chooses so a revised take keeps it: lowercase letters, digits, and dashes
TAKE_ID = re.compile(r"[a-z0-9][a-z0-9-]{0,39}")
# A library tag as written in a take's text, as the generation tools read one (`agent.replace_tags`)
TAG_IN_TEXT = re.compile(r"@[A-Za-z0-9][A-Za-z0-9_-]{0,47}")
# What a reference is to the take, which the card labels it by
ROLES = ("character", "place", "style", "frame", "prop", "voice", "other")
# The film route's name where a model is named: the agent says it, and a card from before the route had models holds it
CINEMATIC = "cinematic"
# The model `CINEMATIC` named on such a card
CINEMATIC_WAS = "happy-wan"
# The Kling endpoints that make a film of a prompt, billed by the second at a price that differs by resolution
KLING_ENDPOINTS = (KLING, KLING_WORDS, KLING_FRAME)
# The presets a take's card offers to switch to, in the order it lists them
SWITCHABLE = ("kling-draft", "kling", "happy-wan", "standard", "fast", "draft", "long")
# What an entry's metadata says it is of another (the cinematic skill's casting.md): the entry it is a variant of,
# which view of it, and the view that is a character's sheet
VARIANT_OF, VIEW, SHEET = "variant_of", "view", "sheet"
# What `video_frame` writes on the media item of a frame it keeps, which marks it as one a take may continue from
CONTINUATION_MARK = "video_frame"
# What a film take's reference line says to take from each, where the take gives no note of its own
CINEMATIC_NOTES = {
    "character": "Their character sheet: face, body, and costume from the front, three-quarter, profile, and back; "
    "ignore the plain ground and the layout of the views.",
    "place": "Environment, layout, and light only; never copy its framing.",
    "prop": "Shape and material only.",
    "frame": "The last frame of the take before: begin from it, with the same positions, light, and costume.",
    "voice": "Voice, pitch, and manner only; ignore its words.",
}
# The most takes one card proposes, the most beats one take has, and the shortest beat in seconds
MOST_TAKES = 12
MOST_BEATS = 16
SHORTEST_BEAT = 0.5
# The part of the longest prompt (`PROMPT_CHARACTERS`) kept for each reference's name and label, which the prompt gains as it is sent (`Agent.labeled`)
REFERENCE_CHARACTERS = 200
# The most characters the takes of one card come to, which leaves an answer carrying them all, with its note, under the
# most a message may lock in for a take card (`service.MESSAGE_LIMIT`)
CARD_CHARACTERS = 150_000
TITLE_CHARACTERS = 120
# The most references one take uses
MOST_REFERENCES = 50
# The preset of a fast first version, Muse Video 2
LONG = "long"
# How long a take may be expected to take, in seconds, before it is long to wait for: a resolution nobody asked for comes
# down (`long_for_sharpness`) and a faster way to see it first is offered (`fast_first`)
LONG_WAIT = 600
# The resolution a take is made at unless the person asks for a sharper one
USUAL_RESOLUTION = "720p"
# A beat's written parts, in the order the card shows them and the prompt says them
BEAT_FIELDS = ("camera", "frame", "action", "world", "sound")

# The Avoid paragraph's house default for a take with no music paragraph, and for one that has it (`read_take`)
AVOID_SCORED = (
    "No text, subtitles, logos, or watermarks. No morphing, melting, extra limbs or fingers, flicker, or warping. No one "
    "speaks but the characters named."
)
AVOID_QUIET = f"No music. {AVOID_SCORED}"

# The standing paragraphs: each one's key, its label on the card, and the house default where the agent writes none,
# empty for one that has none. The defaults are what the cinematic skill's chunk prompt and motion guide teach a good
# video prompt holds.
STANDING: tuple[tuple[str, str, str], ...] = (
    (
        "look",
        "Look and quality",
        "The same style in every shot, as the references show it: the medium first, then the palette, the light, the "
        "lens, and the texture. Clean, detailed frames with steady exposure and color from the first second to the last.",
    ),
    ("staging", "Staging", ""),
    ("lighting", "Lighting", ""),
    (
        "camera",
        "Camera discipline",
        "The camera moves in most shots, as each shot writes it: smoothly, at its speed, from its start to its end, and a "
        "move in two phases plays them in order. A locked-off shot is alive inside. Cut only where a beat begins, as a "
        "hard cut with no dissolve, and keep the camera on one side of the line between the characters.",
    ),
    (
        "acting",
        "Acting and motion",
        "Natural, motivated movement with weight and follow-through: the eyes lead each turn, then the head, then the "
        "hands, and eyelines match across cuts. Each shot plays one or two large actions and the reaction they cause, "
        "before a living backdrop whose parts move by themselves, each with its own direction, speed, and rhythm. Lips move only on a spoken line, in sync with it.",
    ),
    (
        "continuity",
        "Continuity",
        "The same faces, bodies, costumes, props, and place as the references in every shot. Each character keeps "
        "their side of the frame, what stands where stays there, and the light keeps the place's direction.",
    ),
    ("music", "Music", ""),
    ("avoid", "Avoid", AVOID_QUIET),
)
STANDING_KEYS = tuple(key for key, _, _ in STANDING)
STANDING_DEFAULTS = {key: default for key, _, default in STANDING}
# The longest and shortest take of an endpoint whose lengths are not known here; its schema holds it further
ENDPOINT_SECONDS = (2, 45)


class Invalid(ValueError):
    """A take that cannot be shown or approved as given, with what to fix in a sentence."""

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class WrongLength(Invalid):
    """A take whose length its model does not make, with the take's id and the nearest length the model does make."""

    def __init__(self, message: str, take_id: str, seconds: int) -> None:
        super().__init__(message)
        self.take_id = take_id
        self.seconds = seconds


@dataclass(frozen=True)
class Beat:
    """One shot of a take, from `start` to `end` seconds, in its five written parts (`BEAT_FIELDS`).

    `frame` is the composition and `world` what moves by itself; either may be
    empty, as in a take whose action says everything.
    """

    start: float
    end: float
    action: str
    camera: str
    sound: str
    frame: str = ""
    world: str = ""


@dataclass(frozen=True)
class Reference:
    """A library entry a take uses: its tag (`@mara`), the part it plays (`ROLES`), and what to take from it (`note`)."""

    tag: str
    role: str
    # What of the entry the model takes and what it ignores ("Facial features only."), as the cinematic skill's
    # REFERENCES lines say it; empty for the role alone
    note: str = ""


@dataclass(frozen=True)
class Take:
    """One video as it will be made: what makes it, what it uses, its beats, and what holds for all of it."""

    take_id: str
    title: str
    model: str
    duration_seconds: int
    aspect_ratio: str
    resolution: str
    audio: bool | None
    references: tuple[Reference, ...]
    beats: tuple[Beat, ...]
    standing: tuple[tuple[str, str], ...]
    # The scene whose look the take is made in (`looks.py`), empty where it names none. A take's card keeps it beside
    # the take and not in it (`as_data`): the page sends a take back without it, and it changes nothing that is sent
    scene: str = ""
    # Which look of that scene it was shown in (`looks.Look.key`), kept the same way
    look_key: str = ""
    # Whether it is a film's take, held to the cinematic route's rules; kept the same way
    film: bool = False

    def standing_text(self, key: str) -> str:
        """The standing paragraph under `key` (`STANDING_KEYS`), as the take has it."""
        return dict(self.standing)[key]

    def tags(self) -> list[str]:
        """The references' tags, in the take's order, which is the order the model is sent them in."""
        return [reference.tag for reference in self.references]

    def says_sound(self) -> bool:
        """Whether the take says what is heard: in any beat, or in its music paragraph."""
        return any(beat.sound for beat in self.beats) or bool(self.standing_text("music"))

    def as_data(self) -> dict[str, Any]:
        """The take as JSON, as the card shows it and the person's answer sends it back."""
        return {
            "take_id": self.take_id,
            "title": self.title,
            "model": self.model,
            "duration_seconds": self.duration_seconds,
            "aspect_ratio": self.aspect_ratio,
            "resolution": self.resolution,
            "audio": self.audio,
            "references": [{"tag": reference.tag, "role": reference.role, "note": reference.note} for reference in self.references],
            "beats": [
                {"start": beat.start, "end": beat.end, **{field: getattr(beat, field) for field in BEAT_FIELDS}}
                for beat in self.beats
            ],
            "standing": dict(self.standing),
        }


def seconds_said(value: float) -> str:
    """A time as a take says it: whole seconds without a decimal (`3`), else to a tenth (`2.5`)."""
    rounded = round(value, 1)
    return str(int(rounded)) if rounded == int(rounded) else f"{rounded:g}"


def _text(value: Any, where: str, limit: int, required: bool = False) -> str:
    """A text field of a take, trimmed, held to `limit` characters, and present where `required`."""
    if value is None:
        value = ""
    if not isinstance(value, str):
        raise Invalid(f"{where} is text.")
    value = value.strip()
    if len(value) > limit:
        raise Invalid(f"{where} is at most {limit} characters.")
    if required and not value:
        raise Invalid(f"{where} says what happens; it is empty.")
    return value


def _time(value: Any, where: str) -> float:
    """A beat's time in seconds, to a tenth."""
    if isinstance(value, bool) or not isinstance(value, (int, float)) or not math.isfinite(value) or value < 0:
        raise Invalid(f"{where} is a time in seconds, from 0.")
    return round(float(value), 1)


def either(words: list[str]) -> str:
    """Choices as one phrase with the serial comma: `5`, `5 or 10`, `4, 6, or 8`."""
    if len(words) < 3:
        return " or ".join(words)
    return f"{', '.join(words[:-1])}, or {words[-1]}"


def offer_of(model: str, offers: Sequence[Mapping[str, Any]] = ()) -> Offer:
    """What a take's model takes and makes: a preset's own, else the entry of `offers` for it, else what is open to any endpoint.

    `offers` are entries as a card lists them (`Offer.as_data`). An endpoint
    none of them holds is held to `ENDPOINT_SECONDS` and standard's
    resolutions, and its schema holds it further as it is made. An offer that
    states no length is held to `ENDPOINT_SECONDS` too.
    """
    offer = media_models.preset_offer(CINEMATIC_WAS if model == CINEMATIC else model)
    if offer is None:
        entry = next((entry for entry in offers if isinstance(entry, Mapping) and entry.get("id") == model), None)
        offer = Offer.from_data(entry) if entry is not None else Offer(
            id=model, label=media_models.name_of(model), seconds=ENDPOINT_SECONDS,
            resolutions=VIDEO_RESOLUTIONS["standard"], resolution="720p", shapes=VIDEO_ASPECT_RATIOS,
            pictures=VIDEO_REFERENCES, clips=media_models.SEEDANCE_CLIPS, sounds=media_models.SEEDANCE_SOUNDS, silent=True,
        )
    return offer if offer.seconds[1] else replace(offer, seconds=ENDPOINT_SECONDS)


# Words saying there is no music, alone or ending a short list ("no speech, effects, or music"), and not ones that only
# say where or how it plays ("no music until the door opens"). The list is bounded, so a long text is read in linear time
NO_MUSIC = re.compile(
    r"\b(?:no|without)\s+(?:[\w-]+(?:\s[\w-]+)?(?:,\s(?:or\s|no\s)?|\s(?:or|nor)\s)){0,4}?"
    r"(?:(?:background|any|added|extra)\s){0,2}(?:music|soundtrack|musical score)\b"
    r"(?!\s+(?:with|that|which|until|before|after|under|over|in|on|during|while)\b)",
    re.IGNORECASE,
)
# A spoken line quoted in a text, whose words are a character's and no instruction
QUOTED = re.compile(r'"[^"]*"|“[^”]*”')


def _check_scored(avoid: str, beats: Sequence[Beat]) -> None:
    """Hold a take with a music paragraph to not saying elsewhere that it has none.

    Raises:
        Invalid: naming the paragraph or the beat that says so.
    """
    said = [("its Avoid paragraph", avoid), *((f"beat {number}'s sound", beat.sound) for number, beat in enumerate(beats, 1))]
    for where, text in said:
        if NO_MUSIC.search(QUOTED.sub(" ", text)):
            raise Invalid(f"The take has a music paragraph, and {where} says no music: take those words out, or empty Music.")


def seconds_for(model: str) -> tuple[int, int]:
    """The shortest and longest take a model makes (`offer_of`)."""
    return offer_of(model).seconds


def resolutions_for(model: str) -> tuple[str, ...]:
    """The resolutions a model makes a take at (`offer_of`); none for a model with no such setting."""
    return offer_of(model).resolutions


def check_timeline(beats: list[Beat], duration: int) -> None:
    """Hold beats to a timeline: from 0 to `duration`, in order, each at least `SHORTEST_BEAT` long, with no gap or overlap.

    Raises:
        Invalid: naming the first beat that breaks the timeline, and how.
    """
    if not beats:
        raise Invalid("A take has at least one beat.")
    if len(beats) > MOST_BEATS:
        raise Invalid(f"A take has at most {MOST_BEATS} beats; make it two takes.")
    if beats[0].start != 0:
        raise Invalid(f"The first beat starts at 0, not {seconds_said(beats[0].start)}s.")
    for number, beat in enumerate(beats, 1):
        if beat.end - beat.start < SHORTEST_BEAT:
            raise Invalid(f"Beat {number} runs {seconds_said(beat.start)}s to {seconds_said(beat.end)}s; a beat is at least {seconds_said(SHORTEST_BEAT)}s.")
        if number > 1:
            before = beats[number - 2]
            if beat.start > before.end:
                raise Invalid(f"There is a gap from {seconds_said(before.end)}s to {seconds_said(beat.start)}s before beat {number}.")
            if beat.start < before.end:
                raise Invalid(f"Beat {number} starts at {seconds_said(beat.start)}s, inside beat {number - 1}, which ends at {seconds_said(before.end)}s.")
    if beats[-1].end != duration:
        raise Invalid(f"The beats end at {seconds_said(beats[-1].end)}s and the take runs {duration}s: the last beat ends at {duration}s.")


def read_take(raw: Any, where: str = "The take", offers: Sequence[Mapping[str, Any]] = ()) -> Take:
    """A take from JSON, as the agent writes one or the person's answer sends one back, checked whole.

    Its length, frame, and resolution are held to its model's (`offer_of`, with
    `offers`), a length to one the model makes (`Offer.length`); a frame or
    resolution left out is the model's own. The model `cinematic` is read as a
    film on Happy Wan (module docblock). Standing paragraphs left out or empty
    take their house default (`STANDING_DEFAULTS`). The Avoid paragraph's
    default says "No music." only where the take has no music paragraph, and
    either form of it given back, as a card does, is read as the default, so
    music written on a card is not contradicted by the default it was shown
    with. A take with music whose own Avoid paragraph or a beat's sound says
    there is none is refused. Every tag written in a beat is one of the take's
    references, so nothing is sent that the card did not show. The text is
    bounded as a whole, by the prompt it assembles to, since that is what a
    model bounds (`_check_prompt`): how it is divided among the beats is the
    writer's.

    Raises:
        Invalid: with what to fix.
    """
    if not isinstance(raw, dict):
        raise Invalid(f"{where} is an object.")
    take_id = raw.get("take_id")
    if not isinstance(take_id, str) or not TAKE_ID.fullmatch(take_id):
        raise Invalid(f"{where}'s take_id is lowercase letters, digits, and dashes, like p1-c01.")
    title = _text(raw.get("title"), f"{where}'s title", TITLE_CHARACTERS)
    model = raw.get("model") or "standard"
    if not isinstance(model, str):
        raise Invalid(f"{where}'s model is a preset or an endpoint id.")
    film = raw.get("film") is True or model == CINEMATIC
    if model == CINEMATIC:
        model = CINEMATIC_WAS
    offer = offer_of(model, offers)
    shortest, longest = offer.seconds
    duration = raw.get("duration_seconds")
    if isinstance(duration, float) and duration.is_integer():
        duration = int(duration)
    bounds = f"{where} runs a whole number of seconds, {shortest} to {longest} on {offer.label}."
    if isinstance(duration, bool) or not isinstance(duration, int):
        raise Invalid(bounds)
    if not shortest <= duration <= longest:
        raise WrongLength(bounds, take_id, min(max(duration, shortest), longest))
    if (made := offer.length(duration)) != duration:
        raise WrongLength(
            f"{where} runs {duration} seconds, and {offer.label} makes {either([str(one) for one in offer.lengths])}.", take_id,
            made or longest,
        )
    aspect = raw.get("aspect_ratio") or (
        VIDEO_FRAME if not offer.shapes or VIDEO_FRAME in offer.shapes else offer.shapes[0]
    )
    if aspect not in VIDEO_ASPECT_RATIOS:
        raise Invalid(f"{where}'s aspect_ratio is one of {', '.join(VIDEO_ASPECT_RATIOS)}.")
    if aspect != "auto" and offer.shapes and aspect not in offer.shapes:
        raise Invalid(f"{where}'s aspect_ratio on {offer.label} is one of {', '.join(offer.shapes)}.")
    resolution = (raw.get("resolution") or offer.resolution) if offer.resolutions else ""
    if offer.resolutions and resolution not in offer.resolutions:
        raise Invalid(f"{where}'s resolution on {offer.label} is {' or '.join(offer.resolutions)}.")
    audio = raw.get("audio")
    if audio is not None and not isinstance(audio, bool):
        raise Invalid(f"{where}'s audio is true, false, or left out.")
    given = raw.get("references") or []
    if not isinstance(given, list) or len(given) > MOST_REFERENCES:
        raise Invalid(f"{where}'s references are a list of at most {MOST_REFERENCES}.")
    references: list[Reference] = []
    for item in given:
        tag, role = (item, "other") if isinstance(item, str) else (item.get("tag"), item.get("role") or "other") if isinstance(item, dict) else (None, None)
        if not isinstance(tag, str) or not TAG_IN_TEXT.fullmatch(tag if tag.startswith("@") else f"@{tag}"):
            raise Invalid(f"{where}'s references are library tags, like @mara.")
        if role not in ROLES:
            raise Invalid(f"A reference's role is one of {', '.join(ROLES)}.")
        tag = ("@" + tag.lstrip("@")).lower()
        if tag in (reference.tag for reference in references):
            continue
        note = _text(item.get("note"), f"What to take from {tag}", PROMPT_CHARACTERS) if isinstance(item, dict) else ""
        references.append(Reference(tag, role, note))
    beats_given = raw.get("beats")
    if not isinstance(beats_given, list):
        raise Invalid(f"{where}'s beats are a list, from 0 to its length.")
    beats: list[Beat] = []
    for number, item in enumerate(beats_given, 1):
        if not isinstance(item, dict):
            raise Invalid(f"Beat {number} is an object.")
        beats.append(Beat(
            _time(item.get("start"), f"Beat {number}'s start"),
            _time(item.get("end"), f"Beat {number}'s end"),
            _text(item.get("action"), f"Beat {number}'s action", PROMPT_CHARACTERS, required=True),
            _text(item.get("camera"), f"Beat {number}'s camera", PROMPT_CHARACTERS),
            _text(item.get("sound"), f"Beat {number}'s sound", PROMPT_CHARACTERS),
            _text(item.get("frame"), f"Beat {number}'s frame", PROMPT_CHARACTERS),
            _text(item.get("world"), f"Beat {number}'s world", PROMPT_CHARACTERS),
        ))
    check_timeline(beats, duration)
    standing_given = raw.get("standing") or {}
    if not isinstance(standing_given, dict):
        raise Invalid(f"{where}'s standing paragraphs are an object by {', '.join(STANDING_KEYS)}.")
    unknown = sorted(set(standing_given) - set(STANDING_KEYS))
    if unknown:
        raise Invalid(f"There is no standing paragraph {unknown[0]}; they are {', '.join(STANDING_KEYS)}.")
    written_standing = {
        key: _text(standing_given.get(key), f"The {label.lower()} paragraph", PROMPT_CHARACTERS) for key, label, _ in STANDING
    }
    scored = bool(written_standing["music"])
    if written_standing["avoid"] in ("", AVOID_QUIET, AVOID_SCORED):
        written_standing["avoid"] = AVOID_SCORED if scored else AVOID_QUIET
    if scored:
        _check_scored(written_standing["avoid"], beats)
    standing = tuple((key, written_standing[key] or STANDING_DEFAULTS[key]) for key in STANDING_KEYS)
    named = {reference.tag for reference in references}
    for number, beat in enumerate(beats, 1):
        for field in BEAT_FIELDS:
            for tag in TAG_IN_TEXT.findall(getattr(beat, field)):
                if tag.lower() not in named:
                    raise Invalid(f"Beat {number} names {tag}, which is not among the take's references: add it or write the name in words.")
    scene = _text(raw.get("scene"), f"{where}'s scene", TITLE_CHARACTERS)
    look_key = _text(raw.get("look_key"), f"{where}'s look", TITLE_CHARACTERS)
    take = Take(take_id, title, model, duration, aspect, resolution, audio, tuple(references), tuple(beats), standing, scene, look_key, film)
    _check_prompt(take, where, offer)
    return take


def _check_prompt(take: Take, where: str, offer: Offer) -> None:
    """Hold a take's assembled prompt to what may be sent (`PROMPT_CHARACTERS`) and to what its model takes.

    Both keep room for the name each reference gains as it is sent
    (`REFERENCE_CHARACTERS`).

    Raises:
        Invalid: with how long it is, what may be sent, and what to shorten.
    """
    kept = REFERENCE_CHARACTERS * len(take.references)
    prompt = assemble(take, {})
    comes_to = f"{where}'s prompt comes to {len(prompt)} characters with its references, beats, and standing paragraphs"
    shorten = (
        "Shorten the general part first (the staging, lighting, camera, and acting paragraphs and the references' notes), "
        "then the shots."
    )
    if len(prompt) > PROMPT_CHARACTERS - kept:
        raise Invalid(f"{comes_to}, and may be at most {PROMPT_CHARACTERS - kept}. {shorten}")
    limit = offer.prompt_characters
    counted = media_models.counted_characters(take.model, prompt)
    if not limit or counted <= limit - kept:
        return
    if counted > len(prompt):
        english, others = KLING_PROMPT_CHARACTERS
        held = (
            f"{offer.label} counts letters outside English heavier: it takes {english:,} English characters or "
            f"{others:,} others"
        )
    else:
        held = f"{offer.label} takes at most {limit:,}, {kept:,} of them kept for the references' names"
    raise Invalid(f"{comes_to}, and {held}. {shorten}")


# The keys of a take that one like it need not say again. Its beats, standing paragraphs, and references are filled in
# by their own rules (`filled`), and its model is settled, not copied (`agent.settled_takes`)
INHERITED = ("title", "duration_seconds", "aspect_ratio", "resolution", "audio", "scene", "film")


def filled(raw: Any, earlier: Mapping[str, Any] | None) -> Any:
    """A take as the agent gives it, with what it leaves out taken from `earlier`, the take it is like.

    A key left out, or null, is left out; one given empty is emptied on
    purpose. That goes for each standing paragraph and each reference's note
    too, and references given as none at all are the earlier take's. The model
    is not copied: a take that names none is settled on the earlier one's,
    where that takes what it gives (`agent.settled_takes`). The resolution does
    not follow to another model the take names.

    Beats left out are the earlier take's. Where `earlier` has the same
    take_id, this is a revision: a beat given takes the place of the one at
    its start, with what it leaves out kept from that one, and the others
    stay, unless the beats given run from 0 to the length by themselves, when
    they are all the take has. Earlier beats that begin at or after the take's
    length go, so a take made shorter needs only the beats that change. The
    beats of any other take are its own.

    `earlier` is a take as data (`Take.as_data`, with its `scene` and `film`,
    or as an agent wrote one). What is not shaped as a take is left as it is
    for `read_take` to refuse.
    """
    if not isinstance(raw, dict) or earlier is None:
        return raw
    take = {key: value for key, value in raw.items() if value is not None}
    before = {**earlier, "film": True} if earlier.get("model") == CINEMATIC else earlier
    for key in INHERITED:
        if key in take or before.get(key) is None:
            continue
        if key == "resolution" and take.get("model") not in (None, "", CINEMATIC, before.get("model")):
            continue
        take[key] = before[key]
    standing = take.get("standing", {})
    if isinstance(standing, dict):
        paragraphs = before.get("standing")
        given = {key: value for key, value in standing.items() if value is not None}
        take["standing"] = {**(paragraphs if isinstance(paragraphs, Mapping) else {}), **given}
    listed = before.get("references")
    listed = listed if isinstance(listed, list) else []
    references = take.get("references")
    if not references:
        take["references"] = listed
    elif isinstance(references, list):
        take["references"] = [_like_reference(item, listed) for item in references]
    beats = before.get("beats")
    duration = take.get("duration_seconds")
    if isinstance(beats, list) and isinstance(duration, (int, float)):
        beats = [beat for beat in beats if (start := _start(beat)) is None or start < duration]
    if "beats" not in take:
        take["beats"] = beats
    elif before.get("take_id") == take.get("take_id") and isinstance(take["beats"], list):
        take["beats"] = _revised(take["beats"], beats if isinstance(beats, list) else [], duration)
    return take


def _like_reference(item: Any, earlier: Sequence[Any]) -> Any:
    """A reference as given, with the role and the note it leaves out taken from the earlier reference of its tag."""
    given = {"tag": item} if isinstance(item, str) else item
    if not isinstance(given, dict) or _tag(given.get("tag")) is None:
        return item
    before = next((one for one in earlier if isinstance(one, dict) and _tag(one.get("tag")) == _tag(given["tag"])), None)
    return item if before is None else {**before, **{key: value for key, value in given.items() if value is not None}}


def _start(beat: Any) -> float | None:
    """Where a beat as given starts, to a tenth, or nothing where it does not say."""
    start = beat.get("start") if isinstance(beat, dict) else None
    return round(float(start), 1) if isinstance(start, (int, float)) and math.isfinite(start) else None


def _revised(given: list[Any], earlier: Sequence[Any], duration: Any) -> list[Any]:
    """The beats of a revision (`filled`): those given, over the earlier ones at the same starts."""
    before = {start: beat for beat in earlier if (start := _start(beat)) is not None}
    starts = [_start(beat) for beat in given]
    if None in starts:
        return given
    beats = [
        {**before.get(start, {}), **{key: value for key, value in beat.items() if value is not None}}
        for start, beat in zip(starts, given, strict=True)
    ]
    ordered = sorted(beats, key=lambda beat: _start(beat) or 0)
    reached: Any = 0
    for beat in ordered:
        if _start(beat) != reached or not isinstance(beat.get("end"), (int, float)):
            break
        reached = round(float(beat["end"]), 1)
    else:
        if reached == duration:
            return ordered
    return sorted([*(beat for start, beat in before.items() if start not in starts), *beats], key=lambda beat: _start(beat) or 0)


def read_takes(raw: Any, offers: Sequence[Mapping[str, Any]] = ()) -> list[Take]:
    """The takes of one card, each checked (`read_take`), at least one and at most `MOST_TAKES`, each id once, within `CARD_CHARACTERS`.

    Raises:
        Invalid: with what to fix.
    """
    if not isinstance(raw, list) or not raw:
        raise Invalid("takes is a list of at least one take.")
    if len(raw) > MOST_TAKES:
        raise Invalid(f"One card proposes at most {MOST_TAKES} takes; show the rest on another after these.")
    takes = [read_take(item, f"Take {number}", offers) for number, item in enumerate(raw, 1)]
    ids = [take.take_id for take in takes]
    if len(set(ids)) != len(ids):
        raise Invalid("Each take on a card has its own take_id.")
    written = sum(len(assemble(take, {})) for take in takes)
    if written > CARD_CHARACTERS:
        raise Invalid(
            f"The takes of this card come to {written} characters, and one card holds {CARD_CHARACTERS}; show some on another."
        )
    return takes


def in_look(take: Take, held: Mapping[str, looks.Look], rows: Sequence[Mapping[str, Any]]) -> Take:
    """The take made in the look of the scene it names, of the looks `held` and the library `rows` with their pictures.

    The look's sentences end the take's look paragraph and its pictures are
    references, added here rather than left to the agent, so every take of a
    scene says and shows the same. The approved picture and then the look's own
    entry (`looks.entry_of`) go last, so neither moves a character or a place
    from the front; an entry the take already sends is not sent again, and none
    is added where the take or its model has no room. A card lists an entry
    once, by the first frame of the look (`looks.sent_as`), and a second one
    follows as the take is made. A film take is given no picture
    (`cinematic_refusal`).

    A take revised from one shown before holds the sentences and the pictures
    of the look that one was shown in. They give way to these, or go with
    nothing in their place where the take is now outside every look. The
    lighting paragraph loses any copy of a look's sentences, so the fixed light
    and colors are said once, in the look paragraph.

    Raises:
        looks.NotFixed: as `looks.resolved` does.
    """
    look = looks.resolved(held, take.scene)
    sentences = look.sentences() if look is not None else ""
    paragraph = looks.unsaid(take.standing_text("look"), looks.words_of(held)) or STANDING_DEFAULTS["look"]
    lighting = looks.unsaid(take.standing_text("lighting"), looks.words_of(held))
    if sentences:
        paragraph = f"{_sentence(paragraph)} {sentences}"
    references = tuple(one for one in take.references if one.note not in looks.LINES and not one.tag.startswith(looks.TAG))
    room = min(VIDEO_REFERENCES, offer_of(take.model).pictures)
    for picture in looks.pictures(look, rows) if look is not None and not take.film else ():
        tag = picture.tag if picture.line == looks.APPROVED else looks.entry_of(look, held)
        if tag not in (reference.tag for reference in references) and len(references) < room:
            references = (*references, Reference(tag, "other", picture.line))
    return replace(
        take, scene=look.scene if look is not None else "", look_key=look.key() if look is not None else "", references=references,
        standing=tuple((key, {"look": paragraph, "lighting": lighting}.get(key, said)) for key, said in take.standing),
    )


def in_art_look(take: Take, style_id: str, offers: Sequence[Mapping[str, Any]] = ()) -> Take:
    """The take with the look line of the art style its card shows, said once at the head of its look paragraph.

    The card names a style, so the prompt says that one and no other: the line
    of any other art style, left in a take written over from an earlier one,
    goes. A take with no such style, or one outside the art styles, is as it was.

    Raises:
        Invalid: where the line takes the prompt past what may be sent.
    """
    style = styles.by_id(style_id)
    if style is None or not styles.is_art(style):
        return take
    paragraph = take.standing_text("look")
    if paragraph == STANDING_DEFAULTS["look"]:
        paragraph = ""
    for other in styles.styles():
        if other["id"] != style["id"] and styles.is_art(other):
            paragraph = paragraph.replace(other["look"], "")
    if style["look"] not in paragraph:
        paragraph = f"{style['look'].rstrip('.')}. {paragraph}"
    paragraph = " ".join(paragraph.split()) or STANDING_DEFAULTS["look"]
    made = replace(take, standing=tuple((key, paragraph if key == "look" else said) for key, said in take.standing))
    _check_prompt(made, f"Take {take.take_id}", offer_of(take.model, offers))
    return made


def approved_first(take: Take, statuses: Mapping[str, Any]) -> Take:
    """The take with its references in the library's order of standing: approved, then proposed and unmarked, then rejected.

    `statuses` maps a tag to the `status` of its entry's metadata
    (`approval.STATUSES`, synonyms read as `normal_status` reads them). The
    sort is stable, so the agent's order holds within each standing, and a
    rejected entry the person named still goes in, last.
    """
    def rank(reference: Reference) -> int:
        status = normal_status(statuses.get(reference.tag))
        return {STATUSES[0]: 0, STATUSES[2]: 2}.get(status or "", 1)

    return replace(take, references=tuple(sorted(take.references, key=rank)))


# The cinematic route's rules


def _tag(value: Any) -> str | None:
    """A tag as the library stores one (`@` and lowercase), or nothing for a value that is none."""
    return "@" + value.strip().lstrip("@").lower() if isinstance(value, str) and value.strip().lstrip("@") else None


def _metadata(row: Mapping[str, Any]) -> Mapping[str, Any]:
    """An entry's metadata, or nothing where it has none."""
    metadata = row.get("metadata")
    return metadata if isinstance(metadata, Mapping) else {}


def _picture(row: Mapping[str, Any]) -> Mapping[str, Any] | None:
    """The newest image of an entry, the file a picture reference sends, or nothing where it has none."""
    return next((item for item in row.get("media") or [] if isinstance(item, Mapping) and item.get("kind") == "image"), None)


def is_sheet(row: Mapping[str, Any]) -> bool:
    """Whether an entry is a character sheet: its `view` is `sheet` and it has a picture to send."""
    return str(_metadata(row).get(VIEW) or "").strip().lower() == SHEET and _picture(row) is not None


def sheet_of(tag: str, library: list[dict[str, Any]]) -> dict[str, Any] | None:
    """The character sheet of the entry tagged `tag`, or nothing where it has none.

    A sheet is an entry whose `variant_of` names the character and whose
    `view` is `sheet` (`is_sheet`): the one the library marks approved
    first, then the most recently changed; one it marks rejected is never
    the character's. A character whose own entry is a sheet, with no
    `variant_of` (the layout where the sheet was the character's main entry),
    is its own sheet.
    """
    def standing(row: Mapping[str, Any]) -> str | None:
        return normal_status(approval_status(_metadata(row)))

    sheets = [
        row for row in library
        if is_sheet(row) and _tag(_metadata(row).get(VARIANT_OF)) == tag and standing(row) != STATUSES[2]
    ]
    if sheets:
        sheets.sort(key=lambda row: str(row.get("updated_at") or row.get("created_at") or ""), reverse=True)
        return next((row for row in sheets if standing(row) == STATUSES[0]), sheets[0])
    own = next((row for row in library if row.get("tag") == tag), None)
    if own is not None and is_sheet(own) and _tag(_metadata(own).get(VARIANT_OF)) is None:
        return own
    return None


def stand_ins(tags: list[str], library: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """The entry sent in place of each tag that has a character sheet other than itself: the sheet, by the character's tag."""
    found = {}
    for tag in filter(None, map(_tag, tags)):
        sheet = sheet_of(tag, library)
        if sheet is not None and sheet.get("tag") != tag:
            found[tag] = sheet
    return found


def film_stand_ins(film: bool, model: str, tags: list[str], library: list[dict[str, Any]]) -> dict[str, dict[str, Any]]:
    """What a call on `model` sends in place of each of these tags: in a film, a character's sheet for the character (`stand_ins`).

    Muse Video 2 (`LONG`) is sent each character's own picture instead, since it
    reads references best that show one thing each (the previs-film skill).
    """
    return stand_ins(tags, library) if film and model != LONG else {}


def approval_status(metadata: Mapping[str, Any]) -> Any:
    """The status an entry's metadata carries, as `approval` stores it."""
    return settled_metadata(metadata).get(STATUS)


def cinematic_refusal(take: Take, library: list[dict[str, Any]]) -> str | None:
    """Why a film take may not be made from the library as it stands, or nothing where it may.

    The rules are the module's: each character has a sheet, which is sent
    for them; a sheet is named by its character, and a character as one; no
    picture but a sheet, a place, a prop, and the one frame the take
    continues from (no style picture or other); and a place. `library` is every entry
    of the project. A take that is no film's is held to none of them.
    """
    if not take.film:
        return None
    by_tag = {row.get("tag"): row for row in library if row.get("tag")}
    characters = {_tag(_metadata(row).get(VARIANT_OF)) for row in library if is_sheet(row)} - {None}
    frames = []
    for reference in take.references:
        row = by_tag.get(reference.tag)
        if row is None:
            continue
        of = _tag(_metadata(row).get(VARIANT_OF))
        if is_sheet(row) and of is not None:
            return f"{reference.tag} is the character sheet of {of}: name the character, {of}, with role character, and the sheet is what is sent."
        if reference.role == "style":
            return (f"{reference.tag} is not a reference of a take: the sheets and places are made in the film's style, and the "
                    "look paragraph says its look line word for word.")
        if reference.role == "character":
            if sheet_of(reference.tag, library) is None:
                return (
                    f"{reference.tag} has no character sheet, and the video model is sent a character's sheet, never their "
                    f"face alone. Make it first: a turnaround of {reference.tag} (front, three-quarter, profile, and back, "
                    "full body, the same clothes in every view, on a plain ground, in the film's style, 16:9) made with "
                    f"{reference.tag} and the style picture as references and kept as an entry of its own with metadata "
                    f'{{"variant_of": "{reference.tag}", "view": "sheet"}} (the cinematic skill\'s casting.md). Then show the '
                    f"take again: the card still shows {reference.tag}, and the sheet is sent for it."
                )
            continue
        if reference.tag in characters:
            return f"{reference.tag} is a character: give it role character, and their sheet is what is sent."
        picture = _picture(row)
        if reference.role == "frame":
            if picture is None or not picture.get(CONTINUATION_MARK):
                return (
                    f"{reference.tag} is not the frame this take continues from, and a storyboard panel or key frame is never "
                    "sent to the video model. Leave it out and write what it shows into the beats: who enters from where, "
                    "the sides of frame, the shot size and lens, the camera move and its speed, the composition. The one "
                    "frame a take is sent is the last frame of the take before, kept with video_frame."
                )
            frames.append(reference.tag)
        elif reference.role == "other" and picture is not None:
            return (f"{reference.tag} is a picture with role other, and a take is sent only its characters' sheets, its places, "
                    "its props, and the frame it continues from: give it one of those roles, or leave it out and write what "
                    "it shows into the beats.")
    if len(frames) > 1:
        return (f"A take continues from one frame, and this one names {', '.join(frames)}: keep the last frame of the take "
                "before and write the rest into the beats.")
    if not any(reference.role == "place" for reference in take.references):
        return (
            "A take of a film is sent its place, and this one has none: add the place's tag with role place. Where the film "
            "has no place yet, make one picture of it, in the film's style, and show the take again with it; make "
            "options only where the person asks for them."
        )
    return None


def card_refusal(proposed: list[Take], offers: Sequence[Mapping[str, Any]] = ()) -> str | None:
    """Why a card's film takes should be one take, or nothing: several of one model that together fit one take of it.

    One generation plays a whole performance with its cuts inside it, which a
    piece stitched from several never matches at its joins, so a piece that
    fits the longest take of its model is one take with its shots as beats.
    """
    for model in dict.fromkeys(take.model for take in proposed if take.film):
        films = [take for take in proposed if take.film and take.model == model]
        total, longest = sum(take.duration_seconds for take in films), offer_of(model, offers).seconds[1]
        if len(films) > 1 and total <= longest:
            return (
                f"These {len(films)} takes run {total} seconds together, which one generation makes: show them as one take of "
                f"{total} seconds, their shots as its beats. A film is split into takes only past {longest} seconds, "
                "into the fewest that hold it, each cut where a scene changes."
            )
    return None


def model_refusal(take: Take, sent: Sequence[Mapping[str, Any]], offers: Sequence[Mapping[str, Any]] = ()) -> str | None:
    """Why a take's model does not take the take as it stands, and what to do about it, or nothing where it does.

    What a model does not take is `media_models.fits`'s to say, and a model's
    endpoint would say it only when the video is asked for, after the person
    approved the take, so the card says it first. `sent` are the entries whose
    files the take is sent, in the order of its references (a film's characters
    by their sheets), and `offers` what the take's model takes where it is no
    preset (`offer_of`).
    """
    offer = offer_of(take.model, offers)
    pictures, clips, sounds = reference_counts(sent)
    unfit = media_models.fits(offer, Need(
        "video", pictures=pictures, clips=clips, sounds=sounds, shape=take.aspect_ratio, silent=take.audio is False,
    ))
    if unfit is None:
        return None
    subject, remedy = offer.label, "choose another model, or change the take's references"
    if clips > offer.clips:
        clip = next(tag for tag, row in zip(take.tags(), sent) if reference_counts([row])[1])
        subject, remedy = f"{clip} is a video, and {offer.label}", "leave it out, or choose another model"
    elif pictures <= offer.pictures and sounds <= offer.sounds:
        if take.aspect_ratio == "auto" and offer.shapes and "auto" not in offer.shapes:
            remedy = f"choose {VIDEO_FRAME}, 16:9, or another by name"
        elif take.audio is False and not offer.silent:
            remedy = "choose another model, or mute it in the edit"
    return f"{subject} {unfit}: {remedy}."


# Prompt families


class PromptFamily(Protocol):
    """How a family of video models reads a prompt: the one place a take becomes the text it is sent as."""

    name: str

    def assemble(self, take: Take, names: dict[str, str]) -> str:
        """The take as this family's prompt; `names` is each reference's library name by its tag."""


def _reference_lines(take: Take, names: dict[str, str]) -> list[str]:
    """One line a reference: its tag, its name, the part it plays, and what to take from it.

    What to take is the reference's own note, or on a film take the
    role's (`CINEMATIC_NOTES`), so a character's line says a sheet is sent.
    """
    lines = []
    for reference in take.references:
        note = reference.note or (CINEMATIC_NOTES.get(reference.role, "") if take.film else "")
        lines.append(f"{reference.tag} - {names.get(reference.tag, reference.tag.lstrip('@'))} ({reference.role})." + (f" {_sentence(note)}" if note else ""))
    return lines


def _described(*parts: str) -> str:
    """The parts of a shot that are written, as sentences of one paragraph."""
    return " ".join(_sentence(part) for part in parts if part)


def _sentence(text: str) -> str:
    """A text ending as a sentence does, so parts joined in a paragraph read apart."""
    text = text.strip()
    return text if not text or text[-1] in ".!?\"'”" else f"{text}."


class TimedFamily:
    """The models that follow a timestamped shot list: sections in a fixed order, one numbered line a beat.

    It is the cinematic skill's chunk prompt (header, REFERENCES, LOOK,
    STAGING, LIGHTING, CAMERA, ACTING, SHOTS, SOUND, MUSIC, CONSTRAINTS, an empty one
    left out), a shot being its camera, frame, action, and world as one
    paragraph of prose with no labels, so a take made on Happy
    Wan reads as a chunk the skill teaches, and Seedance, which follows
    timestamps too, reads the same.
    """

    name = "timed"

    def assemble(self, take: Take, names: dict[str, str]) -> str:
        """The take as a timed prompt."""
        header = f"[{take.title.upper() or take.take_id.upper()} - {take.duration_seconds}s - {len(take.beats)} SHOT{'S' if len(take.beats) != 1 else ''}]"
        parts = [header]
        if take.references:
            parts.append("REFERENCES\n" + "\n".join(_reference_lines(take, names)))
        parts.append("LOOK\n" + take.standing_text("look"))
        if take.standing_text("staging"):
            parts.append("STAGING\n" + take.standing_text("staging"))
        if take.standing_text("lighting"):
            parts.append("LIGHTING\n" + take.standing_text("lighting"))
        parts.append("CAMERA\n" + take.standing_text("camera"))
        parts.append("ACTING\n" + take.standing_text("acting"))
        shots = []
        for number, beat in enumerate(take.beats, 1):
            described = _described(beat.camera, beat.frame, beat.action, beat.world)
            shots.append(f"{number}. [{seconds_said(beat.start)}-{seconds_said(beat.end)}s] {described}")
        parts.append("SHOTS\n" + "\n".join(shots))
        heard = [f"[{seconds_said(beat.start)}-{seconds_said(beat.end)}s] {_sentence(beat.sound)}" for beat in take.beats if beat.sound]
        if heard:
            parts.append("SOUND\n" + "\n".join(heard))
        if take.standing_text("music"):
            parts.append("MUSIC\n" + take.standing_text("music"))
        parts.append("CONSTRAINTS\n" + " ".join(filter(None, (_sentence(take.standing_text("continuity")), _sentence(take.standing_text("avoid"))))))
        return "\n\n".join(parts)


class ParagraphFamily:
    """Models that read one paragraph: the look first, then the beats in time order with their times said in words."""

    name = "paragraph"

    def assemble(self, take: Take, names: dict[str, str]) -> str:
        """The take as one paragraph, with a line naming the references after it."""
        sentences = [_sentence(take.standing_text(key)) for key in ("look", "staging", "lighting", "camera", "acting")]
        for number, beat in enumerate(take.beats):
            lead = "From" if number == 0 else "Then, from"
            span = f"{lead} {seconds_said(beat.start)} to {seconds_said(beat.end)} seconds"
            said = f"{span} ({beat.camera.rstrip('.')}): " if beat.camera else f"{span}: "
            said += _described(beat.frame, beat.action, beat.world)
            sentences.append(said + (f" Sound: {_sentence(beat.sound)}" if beat.sound else ""))
        if take.standing_text("music"):
            sentences.append("Music: " + _sentence(take.standing_text("music")))
        sentences.append(_sentence(take.standing_text("continuity")))
        sentences.append("Avoid: " + _sentence(take.standing_text("avoid")))
        paragraph = " ".join(filter(None, sentences))
        if take.references:
            paragraph += "\n\n" + " ".join(_reference_lines(take, names))
        return paragraph


TIMED = TimedFamily()
PARAGRAPH = ParagraphFamily()
# The endpoints of the presets that follow timestamps, which an endpoint id given as the model is matched against
TIMED_ENDPOINTS = frozenset(
    {endpoint for pair in VIDEO_MODELS.values() for endpoint in pair}
    | {endpoint for preset in VIDEO_PRESETS.values() if preset.timed for endpoint in (preset.plain, preset.referenced)}
)


def family_for(model: str) -> PromptFamily:
    """The prompt family a model reads: `TIMED` for the presets that follow timestamps and their endpoints, else `PARAGRAPH`."""
    presets = (*VIDEO_MODELS, *(name for name, preset in VIDEO_PRESETS.items() if preset.timed), CINEMATIC)
    return TIMED if model in presets or model in TIMED_ENDPOINTS else PARAGRAPH


def assemble(take: Take, names: dict[str, str]) -> str:
    """The prompt a take is sent as, in its model's family (`family_for`): the one place a take becomes text."""
    return family_for(take.model).assemble(take, names)


# The detail check

# The words a shot is at least written in over its camera, frame, action, and world: so many a second of it, never
# under the least and never needing more than the most. A full shot comes to 140 to 220 words
SHOT_WORDS_A_SECOND, LEAST_SHOT_WORDS, MOST_SHOT_WORDS = 24, 60, 160
# The share of a floor from which a text is near enough to it: a few words short is not worth a rewrite the person waits for
NEAR_ENOUGH = 0.85
# The words the whole prompt of a staged take is at least written in: so many besides so many a second, which at 43
# seconds is about 12,000 characters of English, where a full one comes to 18,000 to 22,000
PROMPT_WORDS, PROMPT_WORDS_A_SECOND = 400, 37
# The words a character's or a place's note takes at least to say who or what it is
NOTE_WORDS = 20
# How many times that floor a shot's camera and action alone come to where they say its frame and world too
SPELLED_OUT = 2
# The longest a shot lasts on average in a take cut into shots
LONGEST_AVERAGE_SHOT = 6
# The length, in seconds, from which a take of any model is staged; a film's, or one on the long preset, is from above
# `SHORT_TAKE`
STAGED_SECONDS, SHORT_TAKE = 15, 3
# The fewest shots from which the share of locked-off ones is judged
JUDGED_SHOTS = 4
# A camera that does not move, and the words of a move, which a shot locked off for only a part of it also has
LOCKED = re.compile(
    r"\block(?:ed)?[- ]off\b|\blocked\b(?!\s+(?:on|onto)\b)|\bstatic\b|\btripod\b|\bstill camera\b|"
    r"\bcamera\s+(?:is\s+|stays\s+|holds\s+|remains\s+)?(?:completely\s+|perfectly\s+)?still\b|\bfixed (?:camera|frame)\b|"
    r"\bno (?:camera )?(?:move|movement)\b",
    re.IGNORECASE,
)
MOVES = re.compile(
    r"\b(?:push(?:es|ing)?|pull(?:s|ing)?|pans?|panning|tilts?|tilting|dolly|dollies|track(?:s|ing)?|cranes?|craning|orbit\w*|"
    r"slid(?:es?|ing)|zoom\w*|handheld|arcs?|arcing|drift\w*|follow\w*|rises?|rising|descend\w*|booms?|glides?|gliding|whips?)\b",
    re.IGNORECASE,
)
NEGATED = re.compile(r"\b(?:no|without)\s+[\w-]+", re.IGNORECASE)
# Chinese and Japanese characters, written with no spaces between words, two of which count as a word
UNSPACED = re.compile(r"[\u3040-\u30ff\u3400-\u4dbf\u4e00-\u9fff]")
# The fewest words of the beats found in the person's messages for the take to be theirs, and the fewest a part needs to
# count as quoted
OWN_WORDS, QUOTE_WORDS = 40, 5


def _words(text: str) -> int:
    """How many words a text comes to, in a language written with spaces or without."""
    return len(UNSPACED.sub(" ", text).split()) + len(UNSPACED.findall(text)) // 2


def _theirs(take: Take, said: Sequence[str]) -> bool:
    """Whether the take's shots are mostly the person's own words: at least half of them, and `OWN_WORDS`, quoted from a message."""
    messages = [" ".join(text.split()).casefold() for text in said]
    total = quoted = 0
    for beat in take.beats:
        for part in (beat.camera, beat.frame, beat.action, beat.world):
            words = _words(part)
            total += words
            plain = " ".join(part.split()).casefold().strip(" .!?\"'")
            if words >= QUOTE_WORDS and any(plain in message for message in messages):
                quoted += words
    return quoted >= OWN_WORDS and 2 * quoted >= total


def _locked_off(camera: str) -> bool:
    """Whether a shot's camera never moves, by its words."""
    return LOCKED.search(camera) is not None and MOVES.search(NEGATED.sub(" ", camera)) is None


def _general_lacking(take: Take) -> list[str]:
    """What the general part of a staged take lacks: its paragraphs, its references' notes, and words in the whole prompt."""
    lacking = [f"the {key} paragraph is missing" for key in ("staging", "lighting") if not take.standing_text(key)]
    cast = [reference for reference in take.references if reference.role == "character"]
    if cast and take.standing_text("acting") == STANDING_DEFAULTS["acting"]:
        lacking.append("the acting paragraph is the house's, not written for these characters")
    brief = [
        reference.tag for reference in take.references
        if reference.role in ("character", "place") and _words(reference.note) < NOTE_WORDS
    ]
    if brief:
        lacking.append(f"the note of {', '.join(brief)} does not say who or what it is in full (at least {NOTE_WORDS} words)")
    written, needed = _words(assemble(take, {})), PROMPT_WORDS + PROMPT_WORDS_A_SECOND * take.duration_seconds
    if written < NEAR_ENOUGH * needed:
        lacking.append(f"the whole prompt is {written} words, {needed - written} short of the {needed} it needs at least")
    return lacking


def staged(take: Take) -> bool:
    """Whether a take is held to a general part written in full besides its shots: a long one, or a film's past a few seconds.

    Every other take is one clip, whose shots carry it (`thin`).
    """
    return take.duration_seconds >= STAGED_SECONDS or (take.film or take.model == LONG) and take.duration_seconds > SHORT_TAKE


def thin(take: Take, said: Sequence[str] = ()) -> str | None:
    """What a take lacks to be written in full, every shot and the take itself in one message, or nothing where it lacks nothing.

    It holds what the agent writes (`Agent.tool_show_take`), never what the
    person edits or approves, and not a visit to someone away (`away.py`),
    whose workers answer once: a take refused there would be lost rather than
    rewritten.

    Only a model that follows a shot list (`TIMED`) is judged. A shot needs
    its camera, frame, action, and world, and words for its seconds
    (`SHOT_WORDS_A_SECOND`, or `NEAR_ENOUGH` to it); one whose camera and action alone come to
    `SPELLED_OUT` times that says its frame and world in them. The take needs
    shots no longer than `LONGEST_AVERAGE_SHOT` on average unless it is one
    continuous shot, and at most a third of them locked off. A staged take (a
    long one, or a film's or a long preset's past `SHORT_TAKE`, not one shot
    animating a frame) needs its general
    part too: staging and lighting, acting of its own where it has characters,
    each character's and place's note saying what it is (`NOTE_WORDS`), and a
    whole prompt of so many words for its length (`PROMPT_WORDS`).

    Two kinds of take pass as they are: one whose camera paragraph carries the
    written camera's words (`guide_spec.WRITTEN_CAMERA`), which is laid out
    from a 3D draft's numbers and still where the draft is, and one made of
    the person's own words, `said` being their messages.
    """
    if family_for(take.model) is not TIMED or WRITTEN_CAMERA.casefold() in take.standing_text("camera").casefold() or _theirs(take, said):
        return None
    shots = len(take.beats)
    lacking = []
    animates = shots == 1 and any(reference.role == "frame" for reference in take.references)
    if staged(take) and not animates:
        lacking += _general_lacking(take)
    fewest = math.ceil(take.duration_seconds / LONGEST_AVERAGE_SHOT)
    if 1 < shots < fewest:
        lacking.append(
            f"{shots} shots are too few for {take.duration_seconds} seconds: write at least {fewest} (43 seconds is 10 to 15 shots, "
            "30 is 7 to 10, 15 is 4 to 6)"
        )
    locked = sum(_locked_off(beat.camera) for beat in take.beats)
    if shots >= JUDGED_SHOTS and 3 * locked > shots:
        lacking.append(f"{locked} of {shots} shots are locked off, and at most {shots // 3} may be; give the others a move")
    for number, beat in enumerate(take.beats, 1):
        floor = min(MOST_SHOT_WORDS, max(LEAST_SHOT_WORDS, math.ceil(SHOT_WORDS_A_SECOND * (beat.end - beat.start))))
        if _words(beat.camera) + _words(beat.action) >= SPELLED_OUT * floor:
            continue
        short = [f"no {field}" for field in ("camera", "frame", "action", "world") if not getattr(beat, field)]
        written = sum(_words(getattr(beat, field)) for field in ("camera", "frame", "action", "world"))
        if written < NEAR_ENOUGH * floor:
            short.append(f"{written} words over camera, frame, action, and world where it needs at least {floor}")
        if short:
            lacking.append(f"shot {number} ({seconds_said(beat.start)}-{seconds_said(beat.end)}s) has {', '.join(short)}")
    return f"Take {take.take_id}: {'; '.join(lacking)}." if lacking else None


def content_hash(take: Take, names: dict[str, str]) -> str:
    """What an approval is of: a digest of everything that changes what is made (the prompt sent, the references, the settings)."""
    made = {
        "prompt": assemble(take, names),
        "model": take.model,
        "duration_seconds": take.duration_seconds,
        "aspect_ratio": take.aspect_ratio,
        "resolution": take.resolution,
        "audio": take.audio,
        "references": take.tags(),
    }
    return hashlib.sha256(json.dumps(made, sort_keys=True, ensure_ascii=False).encode()).hexdigest()


# What a take costs


def video_units(duration: int, aspect_ratio: str, resolution: str) -> dict[str, float]:
    """The units one take of a preset built here asks fal for, which it reserves and is charged by (`Agent.tool_generate_video`)."""
    return {"video": 1.0, "second": float(duration), "1000 token": video_kilotokens(resolution, aspect_ratio, duration)}


def endpoint_of(model: str, referenced: bool) -> str:
    """The endpoint a take's model runs: a preset's with or without references, or the endpoint id the model is."""
    if model in VIDEO_MODELS:
        plain, with_references = VIDEO_MODELS[model]
        return with_references if referenced else plain
    if model in VIDEO_PRESETS:
        return VIDEO_PRESETS[model].endpoint(referenced)
    return model


def kling_billed(resolution: str, seconds: float, price: Price | None) -> float:
    """The seconds a Kling call of `seconds` is billed as, weighted by its resolution's price (`CatalogPreset.billed_seconds`)."""
    return VIDEO_PRESETS["kling"].billed_seconds(seconds, 0.0, resolution, price)


def quote(
    take: Take, price_of: Callable[[str], Price | None], clip_seconds: float, referenced: bool, pictures: int = 0,
) -> tuple[str, dict[str, float], float | None]:
    """What a take will cost Moody before the margin: its endpoint, the units it asks for, and the dollars, or none unknown.

    The units are those the generation reserves and, where fal says nothing of
    what it billed, is charged by: a preset built here by `video_units`, the
    catalog preset by the seconds it bills with its reference clips'
    (`CatalogPreset.billed_seconds`), an endpoint priced by "1000 token" by
    its tokens at 480p, 720p, or 1080p with no reference clip, and any other
    by the seconds asked for. `clip_seconds` is the length of the take's reference videos together,
    and `pictures` the number of its reference pictures, whose board a Kling
    film is billed for too (`board.lead`).
    """
    endpoint = endpoint_of(take.model, referenced)
    price = price_of(endpoint)
    seconds = float(take.duration_seconds + (board.lead(pictures) if endpoint == KLING else 0))
    if take.model in VIDEO_MODELS:
        units = video_units(take.duration_seconds, take.aspect_ratio, take.resolution)
    elif take.model in VIDEO_PRESETS:
        preset = VIDEO_PRESETS[take.model]
        units = {"video": 1.0, "second": preset.billed_seconds(seconds, clip_seconds, take.resolution, price)}
    elif endpoint in KLING_ENDPOINTS:
        units = {"video": 1.0, "second": kling_billed(take.resolution, seconds, price)}
    elif (
        price is not None and price.unit == "1000 token" and not clip_seconds and take.resolution in ("480p", "720p", "1080p")
        and re.fullmatch(r"auto|\d+:\d+", take.aspect_ratio)
    ):
        # Seedance's tokens by the same formula as a preset's; a reference clip and 4K change the tokens or the price
        units = video_units(take.duration_seconds, take.aspect_ratio, take.resolution)
    else:
        units = {"video": 1.0, "second": seconds}
    return endpoint, units, counted_cost(price, units)


def models_offered(
    model: str, pictures: int = 0, clips: int = 0, sounds: int = 0, offers: Sequence[Mapping[str, Any]] = (),
) -> list[dict[str, Any]]:
    """The models a take's card offers to switch to, each as `Offer.as_data`.

    The take's own model comes first where it is no preset, then the presets
    (`SWITCHABLE`) that take this many references of each kind; its own preset
    is listed whatever it takes.
    """
    need = Need("video", pictures=pictures, clips=clips, sounds=sounds)
    offered = [offer for name in SWITCHABLE if (offer := media_models.preset_offer(name)) is not None]
    offered = [offer for offer in offered if offer.id == model or not media_models.fits(offer, need)]
    if media_models.preset_offer(model) is None:
        offered.insert(0, offer_of(model, offers))
    return [offer.as_data() for offer in offered]


def model_label(model: str) -> str:
    """The name a take's model goes by on its card."""
    return media_models.label_of(model)


def reference_counts(rows: Sequence[Mapping[str, Any]]) -> tuple[int, int, int]:
    """How many pictures, clips, and sounds these entries send: each its picture, else its video, else its sound."""
    sent = [
        next((kind for kind in ("image", "video", "audio") if any(item.get("kind") == kind for item in row.get("media") or [])), None)
        for row in rows
    ]
    return sent.count("image"), sent.count("video"), sent.count("audio")


def headline(take: Take) -> str:
    """What a take makes, in plain words: `A 10-second video on Seedance 2.5, 9:16 at 720p`, and that it has no sound if so."""
    article = "An" if take.duration_seconds in (8, 11, 18) else "A"
    at = f" at {take.resolution}" if take.resolution else ""
    made = f"{article} {take.duration_seconds}-second video on {model_label(take.model)}, {take.aspect_ratio}{at}"
    return f"{made}, with no sound of its own" if take.audio is False else made


def pictured(take: Take) -> int:
    """How many reference pictures a take is taken to send, where its library entries are not at hand: every reference but a voice."""
    return sum(reference.role != "voice" for reference in take.references)


def expected_seconds(take: Take, pictures: int | None = None) -> float | None:
    """How long a take usually takes to make (`CatalogPreset.expected_seconds`), or nothing where its model's pace was not measured.

    The seconds are those that are sent: a Kling film's with the board its
    `pictures` reference pictures open it on (`board.lead`), which are
    `pictured` where the caller has not counted them.
    """
    preset = video_preset(take.model, take.resolution)
    if preset is None:
        return None
    pictures = pictured(take) if pictures is None else pictures
    lead = board.lead(pictures) if endpoint_of(take.model, pictures > 0) == KLING else 0
    return preset.expected_seconds(take.duration_seconds + lead, take.resolution)


def expected_minutes(take: Take, pictures: int | None = None) -> int | None:
    """`expected_seconds` in the whole minutes the person is told, rounded up so that it never says less."""
    seconds = expected_seconds(take, pictures)
    return None if seconds is None else math.ceil(seconds / 60)


def expected_time(take: Take, pictures: int | None = None) -> str | None:
    """`expected_minutes` in words, as the agent tells the person: `about 24 minutes`."""
    minutes = expected_minutes(take, pictures)
    return None if minutes is None else f"about {minutes} minute{'' if minutes == 1 else 's'}"


def long_to_make(take: Take, pictures: int | None = None) -> bool:
    """Whether a take is expected to take longer than `LONG_WAIT`; never where its model's pace was not measured."""
    return (expected_seconds(take, pictures) or 0) > LONG_WAIT


def fast_first(take: Take, sent: Sequence[Mapping[str, Any]]) -> dict[str, Any] | None:
    """The fast first version a card offers beside a film take that is long to make, or nothing.

    It is the same take on the long preset, in as many takes made at the same
    time as its length needs, with how many minutes they take. Where one holds
    it and the long preset takes it as it stands (`model_refusal`, over the
    entries it is `sent`), the person's own card can switch to it (`switch`):
    its beats, its references, and its standing paragraphs are the same data on
    either model, so the switch is a change of model like any other on the
    card, priced and timed by the same preview, and Generate makes it with no
    turn of the agent between. One take cannot hold more than its longest
    without squeezing the beats, and the card holds the takes it was shown with
    and no new ones, so a longer piece, or one with something Muse Video 2 is
    not sent, is the agent's to write: the page sends the request as the
    person's answer. A take on `kling-draft` gets none, however long, since the
    draft is itself the quick first look.
    """
    pictures = reference_counts(sent)[0]
    if not take.film or take.model in (LONG, "kling-draft") or not long_to_make(take, pictures):
        return None
    shortest, longest = offer_of(LONG).seconds
    parts = math.ceil(take.duration_seconds / longest)
    seconds = max(shortest, math.ceil(take.duration_seconds / parts))
    fast = replace(take, model=LONG, resolution=USUAL_RESOLUTION, duration_seconds=seconds)
    return {
        "model": LONG, "takes": parts, "expected_minutes": expected_minutes(fast, pictures),
        "switch": parts == 1 and model_refusal(fast, sent) is None,
    }


# How a person asks for a sharper video than `USUAL_RESOLUTION`, in the languages most requests come in: the lines or the
# name of a format, or a high resolution, definition, or quality. "HD" alone is what 720p is
SHARPER = re.compile(
    r"(?<!\d)(?:1080|1440|2160)(?!\d)|\b[48] ?k\b|\b(?:full|ultra)[ -]?hd\b|\bf?uhd\b|\bfhd\b|\bhi-?res\b|"
    r"\b(?:high|higher|highest|best|max|maximum|top|full)[ -](?:possible |available )?(?:res|resolution|definition|quality)\b|"
    r"\b(?:alta|altísima|mayor|máxima|mejor|melhor|maior|massima|migliore|maggiore) (?:posible )?"
    r"(?:resoluci[oó]n|definici[oó]n|calidad|resoluç[aã]o|definiç[aã]o|qualidade|risoluzione|definizione|qualità)\b|"
    r"\b(?:calidad|resolución|qualidade|resolução|qualità|risoluzione|qualité|résolution) (?:m[aá]xima|massima|maximale)\b|"
    r"\b(?:haute|meilleure|plus haute) (?:résolution|définition|qualité)\b|"
    r"\b(?:hohe[rn]?|höhere[rn]?|höchste[rn]?|beste[rn]?|maximale[rn]?) (?:auflösung|qualität)\b|\bhochauflösend\w*|"
    r"\b(?:высок\w+|лучш\w+|максимальн\w+) (?:разрешени\w+|качеств\w+)|高画質|高解像度|高清|超清|高分辨率|고화질|고해상도",
    re.IGNORECASE,
)


def asks_sharper(said: Sequence[str]) -> bool:
    """Whether any of the person's messages names a quality over `USUAL_RESOLUTION` (`SHARPER`)."""
    return any(SHARPER.search(" ".join(unicodedata.normalize("NFC", text).split())) for text in said)


def long_for_sharpness(take: Take) -> bool:
    """Whether a take names a sharper resolution than `USUAL_RESOLUTION` and is long to make at it, so that coming down saves a wait.

    One that is long at either resolution counts, since its pixels are most of
    what is waited for: 45 acted seconds take about 26 minutes at 720p and 46
    at 1080p. Whether the person asked for the sharper one is the caller's to
    say (`Agent.unasked_resolution`).
    """
    lines = take.resolution.lower().removesuffix("p")
    sharper = lines.isdigit() and int(lines) > int(USUAL_RESOLUTION.removesuffix("p"))
    return sharper and USUAL_RESOLUTION in offer_of(take.model).resolutions and long_to_make(take)


# The card and its answers

# The `kind` of the `ui` event a take card is, and what the person's answer to one does: generate the takes it
# approves, or ask for changes in words
CARD_KIND = "take"
ACTIONS = ("generate", "revise")
# The most characters of what the person asks to change
NOTE_CHARACTERS = 4000


@dataclass(frozen=True)
class Answer:
    """The person's answer to a take card: what it does, every take as they left it, the takes approved, and their words.

    `fast` holds the film takes the card showed on another model and the person
    switched to the fast first version of (`fast_first`), each with the model
    it was shown on.
    """

    action: str
    takes: tuple[Take, ...]
    approve: tuple[str, ...]
    note: str
    fast: tuple[tuple[str, str], ...]
    # The look picked on the card in place of the one it showed, which the takes are then written again in (`read_look`)
    look: Mapping[str, str] | None = None


def read_look(value: Any) -> dict[str, str] | None:
    """A look picked on a take card: `{id, name}` of an art style, or `{own}`, a line of the person's own; none for none.

    Raises:
        Invalid: for anything else.
    """
    if value is None:
        return None
    if isinstance(value, dict):
        own = value.get("own")
        if isinstance(own, str) and (line := " ".join(own.split())[:TITLE_CHARACTERS]):
            return {"own": line}
        style = styles.by_id(str(value.get("id") or ""))
        if style is not None and styles.is_art(style):
            return {"id": style["id"], "name": style["name"]}
    raise Invalid("A look picked on a take card is an art style or a line of your own.")


def read_answer(value: Any, card: dict[str, Any]) -> Answer:
    """A take card's answer, checked against the card it answers.

    Each take is one the card showed, as the person left it, checked whole
    against the models this card lists, in the scene and the look
    (`Take.look_key`) it showed it in and as a film's take where it showed it
    as one, whatever the answer says and whatever a later card shows;
    `approve` names takes of the answer, at least one to generate.

    Raises:
        Invalid: with what is wrong.
    """
    if not isinstance(value, dict) or value.get("action") not in ACTIONS:
        raise Invalid(f"A take card's answer is an object whose action is {' or '.join(ACTIONS)}.")
    shown = {str(item.get("take_id")): item for item in card.get("takes") or [] if isinstance(item, dict)}
    offers = [entry for item in shown.values() for entry in item.get("models") or []]
    edited = read_takes(value.get("takes"), offers)
    stray = [take.take_id for take in edited if take.take_id not in shown]
    if stray:
        raise Invalid(f"The card showed no take {stray[0]}.")
    edited = [
        replace(
            take, scene=str(shown[take.take_id].get("scene") or ""), look_key=str(shown[take.take_id].get("look_key") or ""),
            film=shown[take.take_id].get("film") is True or shown[take.take_id].get("model") == CINEMATIC,
        )
        for take in edited
    ]
    approve = value.get("approve") or []
    if not isinstance(approve, list) or not all(isinstance(item, str) for item in approve):
        raise Invalid("approve lists the take_ids approved.")
    ids = {take.take_id for take in edited}
    if any(item not in ids for item in approve):
        raise Invalid("approve names takes of the answer.")
    if value["action"] == "generate" and not approve:
        raise Invalid("Approve at least one take to generate.")
    note = _text(value.get("note"), "What to change", NOTE_CHARACTERS)
    look = read_look(value.get("look"))
    if look is not None and value["action"] != "revise":
        raise Invalid("A new look is written into the takes before they are generated: ask for the change.")
    fast = tuple(
        (take.take_id, was) for take in edited
        if take.film and take.model == LONG
        and (was := CINEMATIC_WAS if (was := str(shown[take.take_id].get("model") or "")) == CINEMATIC else was) != LONG
    )
    return Answer(value["action"], tuple(edited), tuple(dict.fromkeys(approve)), note, fast, look)


def answer_line(title: str, answer: Answer) -> str:
    """The line the model reads for a take card's answer, after the person's words (`Agent.prompt`).

    It names what to do next in the call it asks for, says how long each
    approved take is expected to take to make (`expected_time`), so the agent
    can tell the person before it begins, and carries the takes as the person
    left them, which a revision starts from. A take switched to its fast first
    version is said to be one, so the full one is offered after it and not
    forgotten, or made unasked.
    """
    edited = json.dumps([take.as_data() for take in answer.takes], ensure_ascii=False)
    if answer.action == "generate":
        approved = ", ".join(json.dumps(take_id) for take_id in answer.approve)
        held = [take.take_id for take in answer.takes if take.take_id not in answer.approve]
        rest = f" Not approved yet: {', '.join(held)}." if held else ""
        times = [f"{take.take_id} {said}" for take in answer.takes if take.take_id in answer.approve and (said := expected_time(take))]
        rest += f" Expected to take, from when it is sent: {', '.join(times)}." if times else ""
        for shown_on in dict.fromkeys(model for take_id, model in answer.fast if take_id in answer.approve):
            fast = [take_id for take_id, model in answer.fast if model == shown_on and take_id in answer.approve]
            rest += (
                f" {', '.join(fast)} {'is a fast first version' if len(fast) == 1 else 'are fast first versions'} of the take you "
                f"showed on {shown_on}: once it is made, offer the full version in one line, and show it again on {shown_on} when "
                "they want it."
            )
        return (
            f"[The person approved the takes {approved} on the card {title}, as they edited them: call generate_video with "
            f"take set to each, all in one step, with one line to them that says how long it takes, and make nothing else beside "
            f"it.{rest} The takes as they stand: {edited}]"
        )
    asked = json.dumps(answer.note)
    if answer.look is not None:
        style = styles.by_id(answer.look.get("id", ""))
        picked = (
            f"the art style {style['name']} (pass style={style['id']}; its look line, word for word in each look paragraph: "
            f"{json.dumps(style['look'])})" if style is not None
            else f"a look in their own words, {json.dumps(answer.look['own'])}"
        )
        asked = f"they changed the look to {picked}. Write every shot again in that look" + (
            f", and also: {asked}" if answer.note else ""
        )
    return (
        f"[The person asks for changes to the takes on the card {title}: {asked}. Revise them from how "
        f"they left them and show them again with show_take, the same take_ids, giving only what changes, and a new one for a take you "
        f"add. The takes as they left them: {edited}]"
    )


@dataclass(frozen=True)
class Standing:
    """Where one take stands in a project's log: as last shown or edited, its prompt, and what the person approved."""

    take: Take
    prompt: str
    hash: str
    # Each approved content's hash, with the ids of the answers that approved it, oldest first
    approvals: dict[str, list[str]]
    save_to: dict[str, Any] | None
    # Whether the person emptied the sound of every beat on a card, so that it says none by their hand
    hushed: bool


def standing_of(events: list[dict[str, Any]], take_id: str, names: dict[str, str]) -> Standing | None:
    """Where a take stands, from the project's `ui` and `user_message` events in their order, or nothing where no card showed it.

    A card that shows the take sets it as the agent wrote it; an answer to a
    take card that carries it sets it as the person left it, and where the
    answer generates it, approves that content. An event that does not read
    as a take is passed over, as the log may hold cards of an earlier shape.
    """
    current: Take | None = None
    hushed = False
    save_to: dict[str, Any] | None = None
    approvals: dict[str, list[str]] = {}
    cards: dict[str, dict[str, Any]] = {}
    for event in events:
        data = event.get("data") or {}
        if event.get("kind") == "ui" and data.get("kind") == CARD_KIND:
            cards[str(data.get("ui_id"))] = data
            for item in data.get("takes") or []:
                if isinstance(item, dict) and item.get("take_id") == take_id:
                    try:
                        current = read_take(item, offers=item.get("models") or ())
                    except Invalid:
                        continue
                    save_to = item.get("save_to") if isinstance(item.get("save_to"), dict) else None
                    hushed = hushed and not current.says_sound()
            continue
        locked = data.get("ui") if event.get("kind") == "user_message" else None
        card = cards.get(str(locked.get("ui_id"))) if isinstance(locked, dict) else None
        if card is None or not isinstance(locked, dict):
            continue
        try:
            answer = read_answer(locked.get("value"), card)
        except Invalid:
            continue
        edited = next((take for take in answer.takes if take.take_id == take_id), None)
        if edited is None:
            continue
        hushed = not edited.says_sound() and (hushed or current is not None and current.says_sound())
        current = edited
        if answer.action == "generate" and take_id in answer.approve:
            approvals.setdefault(content_hash(edited, names), []).append(str(event.get("id")))
    if current is None:
        return None
    return Standing(current, assemble(current, names), content_hash(current, names), approvals, save_to, hushed)
