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
(Seedance 2.5 and its Flash, Happy Wan, the cinematic preset, and Muse Video
2, the long preset), laid out
as the cinematic skill's chunk prompt (`skills/cinematic/references/prompt.md`);
`paragraph` for every other endpoint, which reads one flowing paragraph with
the times said in words.

A take the agent writes thin makes a thin video, so one it shows for a model
that follows a shot list is held to being written in full, its shots and the
general part around them (`thin`).

A take of a film on the cinematic preset (`CINEMATIC`) is held to the
cinematic route's rules here (`cinematic_refusal`), since steps written only
in a skill get skipped and a take is where they meet what is sent:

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
- A piece one generation can make is one take: a card of several cinematic
  takes that run no longer together than the longest take is refused.

What a take costs is computed here too (`quote`), from the same units the
generation reserves and is charged by (`video_units`), so the number on the
card is the number charged. Approval is keyed by the take's content
(`content_hash`): an approved take that the agent later shows changed is not
approved until the person approves it again.

What a take costs in time is on the card too (`expected_minutes`), wherever
its model's pace was measured, since an acted take runs from minutes to most
of an hour by its length and its resolution, and the person choosing both is
the one who waits. Two things follow from it where a take is long to make
(`LONG_WAIT`): a resolution over `USUAL_RESOLUTION` that nobody asked for
comes down to it as the card is written (`long_for_sharpness`), and an acted
take is offered as a fast first version (`fast_first`), so the person sees
their film move before they wait for it.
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

import looks
from guide_spec import WRITTEN_CAMERA
from approval import STATUS, STATUSES, normal_status, settled_metadata
from generation import (
    VIDEO_ASPECT_RATIOS,
    VIDEO_FRAME,
    VIDEO_LONGEST,
    VIDEO_MODELS,
    VIDEO_PRESETS,
    VIDEO_REFERENCES,
    VIDEO_RESOLUTIONS,
    VIDEO_SHORTEST,
    Price,
    counted_cost,
    video_kilotokens,
    video_preset,
)

# A take's id, which the agent chooses so a revised take keeps it: lowercase letters, digits, and dashes
TAKE_ID = re.compile(r"[a-z0-9][a-z0-9-]{0,39}")
# A library tag as written in a take's text, as the generation tools read one (`agent.replace_tags`)
TAG_IN_TEXT = re.compile(r"@[A-Za-z0-9][A-Za-z0-9_-]{0,47}")
# What a reference is to the take, which the card labels it by
ROLES = ("character", "place", "style", "frame", "prop", "voice", "other")
# The preset whose takes are held to the cinematic route's rules (`cinematic_refusal`)
CINEMATIC = "cinematic"
# What an entry's metadata says it is of another (the cinematic skill's casting.md): the entry it is a variant of,
# which view of it, and the view that is a character's sheet
VARIANT_OF, VIEW, SHEET = "variant_of", "view", "sheet"
# What `video_frame` writes on the media item of a frame it keeps, which marks it as one a take may continue from
CONTINUATION_MARK = "video_frame"
# What a cinematic take's reference line says to take from each, where the take gives no note of its own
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
# The most characters of the prompt a take is sent as, which is what cinematic's endpoints take (the `maxLength` of
# `prompt` in fal's schema of Happy Wan; Seedance 2.5's states none), so a long text a person wrote fits whole in one beat
PROMPT_CHARACTERS = 25_000
# The part of it kept for each reference's name and label, which the prompt gains as it is sent (`Agent.labeled`)
REFERENCE_CHARACTERS = 200
# The most characters the takes of one card come to, which leaves an answer carrying them all, with its note, under the
# most a message may lock in for a take card (`service.MESSAGE_LIMIT`)
CARD_CHARACTERS = 150_000
TITLE_CHARACTERS = 120
# The most references one take uses
MOST_REFERENCES = 50
# The longest take the cinematic preset makes, and its shortest, in seconds (`generate_video`'s schema)
CINEMATIC_SECONDS = (2, 45)
# The preset of a fast first version, Muse Video 2, and its shortest and longest take, in seconds
LONG = "long"
LONG_SECONDS = (4, 30)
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
        "hands, and eyelines match across cuts. Three things happen in every shot: the main action, a second one in "
        "another plane, and the living backdrop. Everything is alive and never in sync: each element moves with its own "
        "direction, speed, and rhythm. Lips move only on a spoken line, in sync with it.",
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
# The video presets, each with the shortest and longest take it makes
PRESET_SECONDS: dict[str, tuple[int, int]] = {
    **{model: (VIDEO_SHORTEST, VIDEO_LONGEST[model]) for model in VIDEO_MODELS},
    "cinematic": CINEMATIC_SECONDS,
    LONG: LONG_SECONDS,
}
# The longest and shortest take a fal endpoint named by its id is held to here; the endpoint's schema holds it further
ENDPOINT_SECONDS = (2, 45)


class Invalid(ValueError):
    """A take that cannot be shown or approved as given, with what to fix in a sentence."""

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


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
    """The shortest and longest take a model makes: a preset's own (`PRESET_SECONDS`), else `ENDPOINT_SECONDS`."""
    return PRESET_SECONDS.get(model, ENDPOINT_SECONDS)


def resolutions_for(model: str) -> tuple[str, ...]:
    """The resolutions a model makes a take at: cinematic's priced ones, long's one, a preset's own, else standard's."""
    if model == "cinematic":
        return tuple(VIDEO_PRESETS["cinematic"].second_prices or {})
    if model == LONG:
        return (USUAL_RESOLUTION,)
    return VIDEO_RESOLUTIONS.get(model, VIDEO_RESOLUTIONS["standard"])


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


def read_take(raw: Any, where: str = "The take") -> Take:
    """A take from JSON, as the agent writes one or the person's answer sends one back, checked whole.

    Standing paragraphs left out or empty take their house default
    (`STANDING_DEFAULTS`). The Avoid paragraph's default says "No music." only
    where the take has no music paragraph, and either form of it given back,
    as a card does, is read as the default, so music written on a card is not
    contradicted by the default it was shown with. A take with music whose own
    Avoid paragraph or a beat's sound says there is none is refused. Every tag written in a beat is one of the take's
    references, so nothing is sent that the card did not show. The text is
    bounded as a whole, by the prompt it assembles to (`PROMPT_CHARACTERS`),
    since that is what the model bounds: how it is divided among the beats
    is the writer's.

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
        raise Invalid(f"{where}'s model is a preset or a fal endpoint id.")
    shortest, longest = seconds_for(model)
    duration = raw.get("duration_seconds")
    if isinstance(duration, float) and duration.is_integer():
        duration = int(duration)
    if isinstance(duration, bool) or not isinstance(duration, int) or not shortest <= duration <= longest:
        raise Invalid(f"{where} runs a whole number of seconds, {shortest} to {longest} on {model}.")
    aspect = raw.get("aspect_ratio") or VIDEO_FRAME
    if aspect not in VIDEO_ASPECT_RATIOS:
        raise Invalid(f"{where}'s aspect_ratio is one of {', '.join(VIDEO_ASPECT_RATIOS)}.")
    resolution = raw.get("resolution") or ("480p" if model == "draft" else "720p")
    allowed = resolutions_for(model)
    if resolution not in allowed:
        raise Invalid(f"{where}'s resolution on {model} is {' or '.join(allowed)}.")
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
    take = Take(take_id, title, model, duration, aspect, resolution, audio, tuple(references), tuple(beats), standing, scene, look_key)
    room = PROMPT_CHARACTERS - REFERENCE_CHARACTERS * len(references)
    written = len(assemble(take, {}))
    if written > room:
        raise Invalid(
            f"{where}'s prompt comes to {written} characters with its references, beats, and standing paragraphs, and may be "
            f"at most {room}."
        )
    return take


# The keys of a take that one like it need not say again. Its beats, standing paragraphs, and references are filled in
# by their own rules (`filled`)
INHERITED = ("title", "model", "duration_seconds", "aspect_ratio", "resolution", "audio", "scene")


def filled(raw: Any, earlier: Mapping[str, Any] | None) -> Any:
    """A take as the agent gives it, with what it leaves out taken from `earlier`, the take it is like.

    A key left out, or null, is left out; one given empty is emptied on
    purpose. That goes for each standing paragraph and each reference's note
    too, and references given as none at all are the earlier take's. The
    resolution does not follow to a model that does not make it.

    Beats left out are the earlier take's. Where `earlier` has the same
    take_id, this is a revision: a beat given takes the place of the one at
    its start, with what it leaves out kept from that one, and the others
    stay, unless the beats given run from 0 to the length by themselves, when
    they are all the take has. The beats of any other take are its own.

    Both are a take as data (`Take.as_data`, with its `scene`, or as an agent
    wrote one). What is not shaped as a take is left as it is for `read_take`
    to refuse.
    """
    if not isinstance(raw, dict) or earlier is None:
        return raw
    take = {key: value for key, value in raw.items() if value is not None}
    for key in INHERITED:
        if key in take or earlier.get(key) is None:
            continue
        if key == "resolution" and earlier[key] not in resolutions_for(str(take.get("model") or earlier.get("model") or "standard")):
            continue
        take[key] = earlier[key]
    standing = take.get("standing", {})
    if isinstance(standing, dict):
        given = {key: value for key, value in standing.items() if value is not None}
        take["standing"] = {**(earlier.get("standing") or {}), **given}
    references = take.get("references")
    if not references:
        take["references"] = earlier.get("references") or []
    elif isinstance(references, list):
        take["references"] = [_like_reference(item, earlier.get("references") or []) for item in references]
    if "beats" not in take:
        take["beats"] = earlier.get("beats")
    elif earlier.get("take_id") == take.get("take_id") and isinstance(take["beats"], list):
        take["beats"] = _revised(take["beats"], earlier.get("beats") or [], take.get("duration_seconds"))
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


def read_takes(raw: Any) -> list[Take]:
    """The takes of one card, each checked (`read_take`), at least one and at most `MOST_TAKES`, each id once, within `CARD_CHARACTERS`.

    Raises:
        Invalid: with what to fix.
    """
    if not isinstance(raw, list) or not raw:
        raise Invalid("takes is a list of at least one take.")
    if len(raw) > MOST_TAKES:
        raise Invalid(f"One card proposes at most {MOST_TAKES} takes; show the rest on another after these.")
    takes = [read_take(item, f"Take {number}") for number, item in enumerate(raw, 1)]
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
    is added where the take has no room. A card lists an entry once, by the
    first frame of the look (`looks.sent_as`), and a second one follows as the
    take is made. A take on the cinematic preset is given no picture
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
    for picture in looks.pictures(look, rows) if look is not None and take.model != CINEMATIC else ():
        tag = picture.tag if picture.line == looks.APPROVED else looks.entry_of(look, held)
        if tag not in (reference.tag for reference in references) and len(references) < VIDEO_REFERENCES:
            references = (*references, Reference(tag, "other", picture.line))
    return replace(
        take, scene=look.scene if look is not None else "", look_key=look.key() if look is not None else "", references=references,
        standing=tuple((key, {"look": paragraph, "lighting": lighting}.get(key, said)) for key, said in take.standing),
    )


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


def approval_status(metadata: Mapping[str, Any]) -> Any:
    """The status an entry's metadata carries, as `approval` stores it."""
    return settled_metadata(metadata).get(STATUS)


def cinematic_refusal(take: Take, library: list[dict[str, Any]]) -> str | None:
    """Why a take on the cinematic preset may not be made from the library as it stands, or nothing where it may.

    The rules are the module's: each character has a sheet, which is sent
    for them; a sheet is named by its character, and a character as one; no
    picture but a sheet, a place, a prop, and the one frame the take
    continues from (no style picture or other); and a place. `library` is every entry
    of the project. A take on another model is held to none of them.
    """
    if take.model != CINEMATIC:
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
            "has no place yet, make one picture of it on best, in the film's style, and show the take again with it; make "
            "options only where the person asks for them."
        )
    return None


def card_refusal(proposed: list[Take]) -> str | None:
    """Why a card's cinematic takes should be one take, or nothing: several that together run no longer than one take can.

    One generation plays a whole performance with its cuts inside it, which a
    piece stitched from several never matches at its joins, so a piece that
    fits the longest take is one take with its shots as beats.
    """
    cinematic = [take for take in proposed if take.model == CINEMATIC]
    total = sum(take.duration_seconds for take in cinematic)
    if len(cinematic) < 2 or total > CINEMATIC_SECONDS[1]:
        return None
    return (
        f"These {len(cinematic)} takes run {total} seconds together, which one generation makes: show them as one take of "
        f"{total} seconds, their shots as its beats. A film is split into takes only past {CINEMATIC_SECONDS[1]} seconds, "
        "into the fewest that hold it, each cut where a scene changes."
    )


def long_refusal(take: Take, rows: Mapping[str, Mapping[str, Any]]) -> str | None:
    """Why the long preset cannot make a take as it stands, or nothing where it can or the take is on another model.

    Muse Video 2 takes pictures and sounds as references and no video, makes
    every video with sound, and has no `auto` frame. Its endpoint refuses each
    when the video is asked for, which is after the person approved it, so the
    card says it first. What is left it takes as cinematic does: a voice, a
    place, a prop, and the frame a take continues from. A character it is sent
    by their own picture and not their sheet, since it reads references best
    that show one thing each (the previs-film skill). `rows` are the take's
    library entries by tag.
    """
    if take.model != LONG:
        return None
    clip = next((tag for tag in take.tags() if _sends_video(rows.get(tag, {}))), None)
    if clip is not None:
        return f"{clip} is a video, and Muse Video 2 takes only pictures and sounds as references: leave it out, or choose another model."
    if take.audio is False:
        return "Muse Video 2 always has sound, and this take asks for none: choose another model, or mute it in the edit."
    if take.aspect_ratio == "auto":
        return f"Muse Video 2 makes no auto frame: choose {VIDEO_FRAME}, 16:9, or another by name."
    return None


def _sends_video(row: Mapping[str, Any]) -> bool:
    """Whether an entry's file as a reference is a video, which it is where it has one and no picture (`agent.reference_media`)."""
    kinds = {item.get("kind") for item in row.get("media") or [] if isinstance(item, Mapping)}
    return "video" in kinds and "image" not in kinds


# Prompt families


class PromptFamily(Protocol):
    """How a family of video models reads a prompt: the one place a take becomes the text it is sent as."""

    name: str

    def assemble(self, take: Take, names: dict[str, str]) -> str:
        """The take as this family's prompt; `names` is each reference's library name by its tag."""


def _reference_lines(take: Take, names: dict[str, str]) -> list[str]:
    """One line a reference: its tag, its name, the part it plays, and what to take from it.

    What to take is the reference's own note, or on the cinematic preset the
    role's (`CINEMATIC_NOTES`), so a character's line says a sheet is sent.
    """
    lines = []
    for reference in take.references:
        note = reference.note or (CINEMATIC_NOTES.get(reference.role, "") if take.model == CINEMATIC else "")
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
    | {endpoint for preset in VIDEO_PRESETS.values() for endpoint in (preset.plain, preset.referenced)}
)


def family_for(model: str) -> PromptFamily:
    """The prompt family a model reads: `TIMED` for the presets and their endpoints, `PARAGRAPH` for any other endpoint."""
    return TIMED if model in PRESET_SECONDS or model in TIMED_ENDPOINTS else PARAGRAPH


def assemble(take: Take, names: dict[str, str]) -> str:
    """The prompt a take is sent as, in its model's family (`family_for`): the one place a take becomes text."""
    return family_for(take.model).assemble(take, names)


# The detail check

# The words a shot is at least written in over its camera, frame, action, and world: so many a second of it, never
# under the least and never needing more than the most. A full shot comes to 140 to 220 words
SHOT_WORDS_A_SECOND, LEAST_SHOT_WORDS, MOST_SHOT_WORDS = 24, 60, 160
# The words the whole prompt of a staged take is at least written in: so many besides so many a second, which at 45
# seconds is about 12,000 characters of English, where a full one comes to 18,000 to 22,000
PROMPT_WORDS, PROMPT_WORDS_A_SECOND = 400, 37
# The words a character's or a place's note takes at least to say who or what it is
NOTE_WORDS = 20
# How many times that floor a shot's camera and action alone come to where they say its frame and world too
SPELLED_OUT = 2
# The longest a shot lasts on average in a take cut into shots
LONGEST_AVERAGE_SHOT = 6
# The length, in seconds, from which a take of any model is staged; one on the cinematic or long preset is from above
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
    if written < needed:
        lacking.append(f"the whole prompt is {written} words, {needed - written} short of the {needed} it needs at least")
    return lacking


def thin(take: Take, said: Sequence[str] = ()) -> str | None:
    """What a take lacks to be written in full, every shot and the take itself in one message, or nothing where it lacks nothing.

    It holds what the agent writes (`Agent.tool_show_take`), never what the
    person edits or approves, and not a visit to someone away (`away.py`),
    whose workers answer once: a take refused there would be lost rather than
    rewritten.

    Only a model that follows a shot list (`TIMED`) is judged. A shot needs
    its camera, frame, action, and world, and words for its seconds
    (`SHOT_WORDS_A_SECOND`); one whose camera and action alone come to
    `SPELLED_OUT` times that says its frame and world in them. The take needs
    shots no longer than `LONGEST_AVERAGE_SHOT` on average unless it is one
    continuous shot, and at most a third of them locked off. A staged take (a
    long or cinematic one, not one shot animating a frame) needs its general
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
    staged = take.duration_seconds >= STAGED_SECONDS or take.model in (CINEMATIC, LONG) and take.duration_seconds > SHORT_TAKE
    if staged and not animates:
        lacking += _general_lacking(take)
    fewest = math.ceil(take.duration_seconds / LONGEST_AVERAGE_SHOT)
    if 1 < shots < fewest:
        lacking.append(
            f"{shots} shots are too few for {take.duration_seconds} seconds: write at least {fewest} (45 seconds is 10 to 15 shots, "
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
        if written < floor:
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


def quote(
    take: Take, price_of: Callable[[str], Price | None], clip_seconds: float, referenced: bool,
) -> tuple[str, dict[str, float], float | None]:
    """What a take will cost Moody before the margin: its endpoint, the units it asks for, and the dollars, or none unknown.

    The units are those the generation reserves and, where fal says nothing of
    what it billed, is charged by: a preset built here by `video_units`, the
    cinematic preset by the seconds it bills with its reference clips'
    (`CatalogPreset.billed_seconds`), any other endpoint by the seconds asked
    for. `clip_seconds` is the length of the take's reference videos together.
    """
    endpoint = endpoint_of(take.model, referenced)
    price = price_of(endpoint)
    if take.model in VIDEO_MODELS:
        units = video_units(take.duration_seconds, take.aspect_ratio, take.resolution)
    elif take.model in VIDEO_PRESETS:
        preset = VIDEO_PRESETS[take.model]
        units = {"video": 1.0, "second": preset.billed_seconds(float(take.duration_seconds), clip_seconds, take.resolution, price)}
    else:
        units = {"video": 1.0, "second": float(take.duration_seconds)}
    return endpoint, units, counted_cost(price, units)


def models_offered(model: str) -> list[dict[str, Any]]:
    """The models a take's card offers to switch to: the presets, and the take's own endpoint where it is one, each with its lengths and resolutions."""
    labels = {"standard": "Seedance 2.5", "fast": "Seedance 2.5 Flash", "draft": "Seedance 2.5 draft (480p)", "cinematic": "Happy Wan (cinematic)", "long": "Muse Video 2 (long)"}
    offered = [
        {"id": name, "label": label, "seconds": list(PRESET_SECONDS[name]), "resolutions": list(resolutions_for(name))}
        for name, label in labels.items()
    ]
    if model not in labels:
        offered.insert(0, {"id": model, "label": model, "seconds": list(ENDPOINT_SECONDS), "resolutions": list(resolutions_for(model))})
    return offered


def model_label(model: str) -> str:
    """The name a take's model goes by on its card."""
    return next((offered["label"] for offered in models_offered(model) if offered["id"] == model), model)


def headline(take: Take) -> str:
    """What a take makes, in plain words: `A 10-second video on Seedance 2.5, 9:16 at 720p`, and that it has no sound if so."""
    article = "An" if take.duration_seconds in (8, 11, 18) else "A"
    made = f"{article} {take.duration_seconds}-second video on {model_label(take.model)}, {take.aspect_ratio} at {take.resolution}"
    return f"{made}, with no sound of its own" if take.audio is False else made


def expected_seconds(take: Take) -> float | None:
    """How long a take usually takes to make (`CatalogPreset.expected_seconds`), or nothing where its model's pace was not measured."""
    preset = video_preset(take.model)
    return None if preset is None else preset.expected_seconds(take.duration_seconds, take.resolution)


def expected_minutes(take: Take) -> int | None:
    """`expected_seconds` in the whole minutes the person is told, rounded up so that it never says less."""
    seconds = expected_seconds(take)
    return None if seconds is None else math.ceil(seconds / 60)


def expected_time(take: Take) -> str | None:
    """`expected_minutes` in words, as the agent tells the person: `about 24 minutes`."""
    minutes = expected_minutes(take)
    return None if minutes is None else f"about {minutes} minute{'' if minutes == 1 else 's'}"


def long_to_make(take: Take) -> bool:
    """Whether a take is expected to take longer than `LONG_WAIT`; never where its model's pace was not measured."""
    return (expected_seconds(take) or 0) > LONG_WAIT


def fast_first(take: Take, rows: Mapping[str, Mapping[str, Any]]) -> dict[str, Any] | None:
    """The fast first version a card offers beside an acted take that is long to make, or nothing.

    It is the same take on the long preset, in as many takes made at the same
    time as its length needs, with how many minutes they take. Where one holds
    it and nothing the take carries is refused there (`long_refusal`), the
    person's own card can switch to it (`switch`): its beats, its references,
    and its standing paragraphs are the same data on either preset, so the
    switch is a change of model like any other on the card, priced and timed by
    the same preview, and Generate makes it with no turn of the agent between.
    One take cannot hold more than its longest without squeezing the beats, and
    the card holds the takes it was shown with and no new ones, so a longer
    piece, or one with something Muse Video 2 is not sent, is the agent's to
    write: the page sends the request as the person's answer.
    """
    if video_preset(take.model) is not VIDEO_PRESETS[CINEMATIC] or not long_to_make(take):
        return None
    parts = math.ceil(take.duration_seconds / LONG_SECONDS[1])
    seconds = max(LONG_SECONDS[0], math.ceil(take.duration_seconds / parts))
    fast = replace(take, model=LONG, resolution=USUAL_RESOLUTION, duration_seconds=seconds)
    return {
        "model": LONG, "takes": parts, "expected_minutes": expected_minutes(fast),
        "switch": parts == 1 and long_refusal(fast, rows) is None,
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
    return sharper and long_to_make(take)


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

    `fast` holds the takes the card showed on the cinematic preset and the
    person switched to the fast first version of (`fast_first`).
    """

    action: str
    takes: tuple[Take, ...]
    approve: tuple[str, ...]
    note: str
    fast: tuple[str, ...]


def read_answer(value: Any, card: dict[str, Any]) -> Answer:
    """A take card's answer, checked against the card it answers.

    Each take is one the card showed, as the person left it, checked whole, in
    the scene and the look (`Take.look_key`) this card showed it in, whatever the
    answer says and whatever a later card shows; `approve` names takes of the
    answer, at least one to generate.

    Raises:
        Invalid: with what is wrong.
    """
    if not isinstance(value, dict) or value.get("action") not in ACTIONS:
        raise Invalid(f"A take card's answer is an object whose action is {' or '.join(ACTIONS)}.")
    edited = read_takes(value.get("takes"))
    shown = {str(item.get("take_id")): item for item in card.get("takes") or [] if isinstance(item, dict)}
    stray = [take.take_id for take in edited if take.take_id not in shown]
    if stray:
        raise Invalid(f"The card showed no take {stray[0]}.")
    edited = [
        replace(take, scene=str(shown[take.take_id].get("scene") or ""), look_key=str(shown[take.take_id].get("look_key") or ""))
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
    acted = VIDEO_PRESETS[CINEMATIC]
    fast = tuple(
        take.take_id for take in edited
        if take.model == LONG and video_preset(str(shown[take.take_id].get("model") or "")) is acted
    )
    return Answer(value["action"], tuple(edited), tuple(dict.fromkeys(approve)), note, fast)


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
        fast = [take_id for take_id in answer.fast if take_id in answer.approve]
        rest += (
            f" {', '.join(fast)} {'is a fast first version' if len(fast) == 1 else 'are fast first versions'} of the take you showed "
            f"on {CINEMATIC}: once it is made, offer the full version in one line, and show it again on {CINEMATIC} when they want it."
        ) if fast else ""
        return (
            f"[The person approved the takes {approved} on the card {title}, as they edited them: call generate_video with "
            f"take set to each, all in one step, and nothing else beside it.{rest} The takes as they stand: {edited}]"
        )
    return (
        f"[The person asks for changes to the takes on the card {title}: {json.dumps(answer.note)}. Revise them from how "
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
                        current = read_take(item)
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
