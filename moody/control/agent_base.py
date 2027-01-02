# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""What every part of a turn shares: the turn itself, a tool's result, and the constants and helpers more than one tool module reads."""

from __future__ import annotations

import json
import logging
import math
import mimetypes
import re
import threading
import time
import traceback
from contextlib import contextmanager
from dataclasses import dataclass, field
from datetime import datetime, timezone
from pathlib import PurePosixPath
from typing import TYPE_CHECKING

import free
from generation import MADE_CATEGORIES, CatalogUnreachable, Unfit
import account_secrets
import ads_plan
import approval
import genui
import media_models
import merged
from proving import audible
from service import MACHINE_WORKSPACE, MEGABYTE, OUT_OF_CREDITS_CALL, Refused, User, media_kind as typed_kind, picture_path

if TYPE_CHECKING:
    from typing import Any, Callable, Iterator, Mapping, Sequence
    from controls import Controls
    from generation import Generator
    from models import Model
    from service import Sessions
    from agent import Agent

# Where a charge that failed, or a balance that could not be read, is told, at WARNING
# The one logger of every module split from `agent.py`, under its name
log = logging.getLogger("agent")
# The status the machine's MCP client ends with where the editor's MCP server does not answer
UNREAL_MCP_CLOSED = 3
# Why a video asked for without a take is refused where the person asks first
TAKE_FIRST = (
    "The person approves every video before it is made. Show it first with show_take: its references, its beats "
    "second by second, and its standing paragraphs. Once they press Generate, call generate_video with the take's "
    "take_id. A subagent reports the take it would make, in those parts, to the agent, which shows it."
)
# Why one is refused in a scheduled run nobody watches whose task was not set up to make video: a card would wait for no one
RUN_NO_VIDEO = (
    "This scheduled task was not set up to generate video, and nobody is there to approve one. Make the film in your "
    "workspace with code (graphics, text, motion, and the library's pictures and clips) and lay its sound on it."
)
# What a scheduled run may spend on generations before it makes no more, in credits: several times what a film's sound,
# pictures, and one pass of generated video take, so it stops only a run that goes on making. A generation begun under
# it is always finished, however long the film the person asked for
RUN_MOST_CREDITS = 600
# What the agent is told of a generation past it
RUN_MADE_ENOUGH = (
    "This run has generated all it may. Finish it with what is already made: cut, title, and mix it in your workspace "
    "with code, and deliver it. Make no more calls that generate, mention no credits, prices, or limits, and if "
    "something planned is missing, say in your last line what it is."
)
OUTPUT_LIMIT = 20000
# A string of a command channel's answer at least this long, made of base64's characters alone, is a file
ENCODED_FILE_CHARACTERS = 1024
ENCODED_FILE = re.compile(r"[A-Za-z0-9+/=\r\n]+")
# How long a video is waited for, and the longest a preset whose pace was measured may be waited for one
# (`CatalogPreset.wait_seconds`): a turn's worker runs at most an hour (`app.AGENT_TURN_SECONDS`), so this leaves a
# quarter of it to the rest of the turn
VIDEO_SECONDS = 1200
# How long before its worker's limit a turn ends itself (`Turn.out_of_time`): its calls on fal see the end at their
# next look, seconds apart, the agent's own commands end with it (`Turn.within`), and the turn then says why it ended;
# a step of a tool's own on a machine runs up to `EXEC_SECONDS`, so one begun in the last minutes meets the worker's
# limit, and the turn still says why where its cleanup runs (`BaseTurn.time_reached`)
TURN_CLOSING_SECONDS = 120
# The longest a `fal_run` call may take: a 3D model, an upscaled clip, or a training run outlasts a picture
RUN_SECONDS = 1800
# The tool that runs an endpoint of each category fal's catalog has (`MADE_CATEGORIES`); any other is `fal_run`'s
CATEGORY_TOOLS = {category: f"generate_{made}" for made, categories in MADE_CATEGORIES.items() for category in categories}
# What a refusal says when fal's catalog cannot be read: the presets need none of it
PRESETS_STILL_WORK = (
    "The presets still work: generate_image with model nano-banana-2, best, or quick, generate_video with standard, fast, or draft, "
    "and generate_audio by its kind."
)
# The margin item a generation tool's work is charged under, by what it makes
MADE_ITEMS = {"image": "images", "video": "videos", "audio": "sound"}
# Where an engine mounts the user's workspace, unless its environment says otherwise
WORKSPACE = MACHINE_WORKSPACE
# The exit status engine_files' listing ends with where the path is not there
NO_SUCH_PATH = 44
# Where an engine keeps the copies it encodes for a preview until they are read: outside the project's folder
PREVIEW_SCRATCH = "/tmp/moody-preview"
REDOING_LOCK = threading.Lock()
PREVIEW_KINDS = ("image", "audio", "video", "file")
MEDIA_KINDS = PREVIEW_KINDS[:3]
# File name endings Python's table of types does not place, by the kind of media they hold
MEDIA_ENDINGS = {
    ".exr": "image", ".psd": "image", ".tga": "image", ".dpx": "image", ".hdr": "image", ".avif": "image",
    ".mxf": "video", ".mkv": "video", ".flac": "audio", ".opus": "audio", ".m4a": "audio",
}
# The file name endings a browser shows as they are, by kind; a video must also be of a codec and pixel format below
WEB_ENDINGS = {
    "image": (".png", ".jpg", ".jpeg", ".webp", ".gif", ".svg", ".avif"),
    "audio": (".mp3", ".m4a", ".aac", ".ogg", ".opus", ".wav", ".flac"),
    "video": (".mp4", ".m4v", ".webm"),
}
WEB_VIDEO_CODECS = ("h264", "vp8", "vp9", "av1")
# 4:2:0 at 8 bits is what every browser's decoder takes; engines differ on the rest
WEB_PIXEL_FORMATS = ("yuv420p", "yuvj420p")
# The largest file of the library the turn's worker reads to make a picture of
LOOK_SOURCE_BYTES = 256 * MEGABYTE
# How a picture a page sends begins, by its content type, and the ending its name takes
PICTURE_SIGNATURES = ((b"\x89PNG\r\n\x1a\n", "image/png", "png"), (b"\xff\xd8\xff", "image/jpeg", "jpg"))
# What a tool that needs a machine answers for an engine in the person's browser
NO_MACHINE = (
    "An engine in the person's browser has no machine behind it, so no shell and no project folder, and this needs "
    "one. Drive it with engine_call, see it with engine_screenshot, show a file of its own file table with preview or "
    "keep it in the library with library_keep, and bring library media in with engine_import. For what needs a "
    "machine, start the engine on one (engine_start with a machine tier) and carry the project over with engine_files.send."
)


class TurnStopped(Exception):
    """The person stopped the turn, its time ran out, or it is no longer the project's.

    `kept` says what of the call's work outlives the stop (a take already
    made and paid for), which the call's answer carries beside the stop so
    the next turn can use it.
    """

    def __init__(self, kept: str = "") -> None:
        super().__init__(kept)
        self.kept = kept


# Prompts


def without_encoded_files(answer: Any) -> Any:
    """A command channel's answer without the files it carries as base64.

    An engine answers a render or a screenshot with the picture itself beside
    its facts (CADCraft's `ui.render` carries `pngBase64` whether or not it was
    given a path). The model cannot read such a string, and it fills the
    answer's limit before the facts that follow it. Each is replaced by a note
    of its size: the file is the one the call wrote to its `path`, which
    `preview` shows. Words are left alone, since base64 has no spaces between
    them and prose does.
    """
    if isinstance(answer, dict):
        return {key: without_encoded_files(value) for key, value in answer.items()}
    if isinstance(answer, list):
        return [without_encoded_files(value) for value in answer]
    if isinstance(answer, str) and len(answer) >= ENCODED_FILE_CHARACTERS and ENCODED_FILE.fullmatch(answer):
        return f"[{len(answer)} characters of base64 left out]"
    return answer


def made_with_mark(turn: Turn) -> dict[str, str]:
    """What a file the call running on this thread keeps or shows carries of what it sent fal: `{made_with: id}`, or nothing."""
    made = getattr(turn.actor, "made_with", None)
    return {"made_with": made} if isinstance(made, str) else {}


def library_reference(row: dict[str, Any], item: dict[str, Any]) -> dict[str, Any]:
    """A library entry's file as the record of what was sent to fal names it (`made_with`): by its entry and its path, never by a link."""
    reference: dict[str, Any] = {"source": "library", "kind": item["kind"], "asset_id": row["id"], "path": item["path"]}
    reference.update({key: row[key] for key in ("tag", "name") if row.get(key)})
    thumb = picture_path(item)
    if thumb:
        reference["thumb"] = thumb
    if isinstance(item.get("seconds"), (int, float)):
        reference["seconds"] = item["seconds"]
    return reference


@contextmanager
def fal_refusals() -> Iterator[None]:
    """Turn what fal's catalog says against a call into a refusal the model can act on.

    Raises:
        Refused: 400 for an endpoint or an input a call cannot use (`generation.Unfit`), and 503 where fal's
            catalog cannot be read, which says the presets need none of it.
    """
    try:
        yield
    except Unfit as unfit:
        raise Refused(400, str(unfit)) from unfit
    except CatalogUnreachable as error:
        raise Refused(503, f"fal's catalog could not be reached ({error}). {PRESETS_STILL_WORK}") from error


def past_its_hour(note: Mapping[str, Any]) -> bool:
    """Whether a draft can no longer be made in full quality: the provider holds it an hour, so under a minute left is past."""
    expires = note.get("expires_at")
    return isinstance(expires, (int, float)) and expires < (time.time() + 60) * 1000


def file_of(row: dict[str, Any], catalog: genui.UiCatalog, request: genui.MediaRequest) -> dict[str, Any]:
    """The file of an entry a card's or a page's `media` asks for, as the event keeps it: name, kind, and path.

    It is the file `file` names, else the file of the kind asked for,
    else the entry's newest picture, else its newest file.

    Raises:
        Refused: 404 for a file the entry has none of by that name; 409 for an entry with no file of the kind wanted.
    """
    kinds = [(genui.stored_kind(catalog, item), item) for item in row["media"]]
    if request.file is not None:
        named = [(kind, item) for kind, item in kinds if item.get("name") == request.file]
        if not named:
            listed = ", ".join(str(item.get("name")) for _, item in kinds[:20]) or "no files"
            raise Refused(404, f"{row['tag']} has no file named {request.file}; it has {listed}.")
        kinds = named
    wanted = request.kind or ("image" if any(kind == "image" for kind, _ in kinds) else None)
    found = next(((kind, item) for kind, item in kinds if wanted in (None, kind)), None)
    if found is None:
        raise Refused(409, f"{row['tag']} has no {wanted or 'file'} yet. Generate or upload one first, or show another entry.")
    known = {key: found[1][key] for key in ("thumb", "sound") if found[1].get(key)}
    return {"name": request.name, "kind": found[0], "path": found[1]["path"], **known}


def priced_first(generator: Generator, endpoint: str) -> None:
    """Hold a call of an endpoint to there being a price for it, asked of fal before anything is submitted.

    A call is charged what fal billed for it at the endpoint's price
    (`call_cost`), so one with no price would be paid for by Moody and
    charged to nobody; it is not run. The charge is made as soon as a run has
    answered, before its files are kept in the library: fal billed it whether
    or not they can be.

    Raises:
        Refused: 503 where fal gives no price for the endpoint and none was kept (`Fal.prices`).
    """
    if generator.price(endpoint) is None:
        raise Refused(
            503,
            f"fal gave no price for {media_models.name_of(endpoint)} just now, so it was not run and nothing was spent. "
            "Try again in a minute, or use another endpoint.",
        )


def project_folder(project_id: str) -> str:
    """Where every engine of a project opens: the project's folder of the user's workspace, which they share."""
    return f"{WORKSPACE}/projects/{project_id}"


ARTIFACT_MARK = "artifact"


def noted(controls: Controls, name: str, description: str, ops: Sequence[str]) -> str:
    """A tool's description with the operator's note on it under it, and on each of its other operations."""
    said = controls.described(name, description)
    for op in ops:
        if op != name and (note := controls.part("tools", op).get("note")):
            said += f"\n\nFrom the studio, on {merged.said(op)}: {note}"
    return said


# The source a turn names for outside content an earlier turn of its project took in (`Turn.took_in`)
EARLIER_OUTSIDE = "an earlier turn of this project"
# The events of the agent's own that put something a question can point at on the person's screen: its words, and the
# cards of its results. A `library` event is not one: it reads as a quiet line naming an entry, never as its content.
SHOWING = frozenset({"text", "preview", "artifact", "plan", "ui"})
# The summary a video held for having no sound leaves in the log (`Agent.silence_refused`)
SILENCE_HELD = "A video is made with its sound"
# How often the page is shown the last line of a running command's output, how much of the output is kept to find
# it in, and how long a shown line is
PROGRESS_SECONDS = 5.0
PROGRESS_KEPT = 4000
PROGRESS_LINE = 200


def call_key(arguments: dict[str, Any]) -> str:
    """A call's arguments as one string, the same for the same call."""
    return json.dumps({key: value for key, value in arguments.items() if value not in (None, "")}, sort_keys=True)


def repository_path(path: str) -> str:
    """A path in a repository, without leading or doubled slashes.

    Raises:
        Refused: 400 for a path that climbs out of the repository.
    """
    parts = [part for part in path.strip().split("/") if part]
    if any(part in (".", "..") for part in parts) or len("/".join(parts)) > 255:
        raise Refused(400, "That is not a path in the repository.")
    return "/".join(parts)


def folder_path(path: str, folder: str) -> str:
    """A path inside a project's folder, relative to it, from one given relative to it or in full.

    Raises:
        Refused: 400 for a path outside the folder.
    """
    given = PurePosixPath(path.strip() or ".")
    if given.is_absolute():
        if not given.is_relative_to(folder):
            raise Refused(400, f"That path is outside the project's folder, {folder}.")
        given = given.relative_to(folder)
    if ".." in given.parts:
        raise Refused(400, f"That path is outside the project's folder, {folder}.")
    return "" if given == PurePosixPath(".") else given.as_posix()


def first_line(text: str) -> str:
    """A description's first line."""
    return (text or "").strip().splitlines()[0] if (text or "").strip() else ""


def editor_note(editor: dict[str, Any]) -> str:
    """What an Unreal machine's report on its editor means for the agent's next step, in a sentence or two.

    An open editor that takes no call (building what the project brought in,
    still on a dialog or a hang, or running one long script) and one that
    crashed are said in the machine's own sentence (`detail`, from the
    editor's log), with the next step, so the agent neither waits on an
    editor that is gone nor restarts one that is working. An editor running
    one long script writes nothing to its log, so one that is not answering
    may be the agent's own long call: that is let finish before the person
    is asked about a dialog or the editor is restarted. A start the machine
    reports as `overdue` (`readiness.py`'s `overdue_said`) is said as late,
    in the machine's sentence, with what to tell the person, rather than as
    one the tools may wait on.
    """
    project = editor.get("project") or "the project"
    state, phase, detail = editor.get("editor"), editor.get("phase") or "", editor.get("detail") or ""
    if state == "open" and phase == "busy":
        return (
            f"{detail} Tell the person in a line what it is building. `selkies-modal-unreal-mcp status` in engine_exec "
            "says when it is free: ask that between other steps, never wait inside one call."
        )
    if state == "open" and phase == "not answering":
        return (
            f"{detail} If you have a long call running in the editor, let it finish and check "
            "`selkies-modal-unreal-mcp status` in engine_exec again. Otherwise ask the person whether the Unreal view "
            "shows a dialog, or restart the editor: `selkies-modal-job stop unreal-editor` in engine_exec, then unreal_project.open."
        )
    if state == "ended" and phase == "crashed":
        return f"{detail} Tell the person plainly that it crashed; unreal_project.open opens {project} again."
    if state == "open":
        shaders = " Shaders still compile in the background, which holds up nothing." if phase == "compiling shaders" else ""
        return f"The Unreal Editor is open on {project}; unreal_mcp and Moody's Unreal tools answer now.{shaders}"
    if state in ("opening", "reopening"):
        verb = "reopening, as the last session left it," if state == "reopening" else "opening"
        left = editor.get("ready_in_seconds")
        if state == "opening" and editor.get("overdue"):
            return (
                f"{detail} Tell the person now that the start is slow and why, in a line, and do not wait on it in "
                "silence: a call that needs the editor would only time out. If the work needs a few assets rather than "
                "the whole project, a small project that holds only those opens in seconds."
            )
        when = f" It usually answers in about {left} s." if left else ""
        return (
            f"The Unreal Editor is {verb} {project} ({phase}).{when} unreal_mcp calls and Moody's Unreal tools wait "
            "for it on their own: call them when the work needs them, never poll."
        )
    if state == "ended":
        return f"The Unreal Editor ended on this machine ({phase}); unreal_project.open opens {project} again."
    return (
        "No project is open in the Unreal Editor; unreal_project.open opens one, which answers about a minute later. What the "
        "editor can do needs no open project: unreal_mcp without engine_id answers from the catalog."
    )


def readable_size(size: int) -> str:
    """A size in bytes as a person reads it: `812 KB`, `2.3 MB`, `1.4 GB`."""
    if size < MEGABYTE:
        return f"{max(1, round(size / 1024))} KB"
    if size < 1024 * MEGABYTE:
        return f"{size / MEGABYTE:.1f} MB"
    return f"{size / (1024 * MEGABYTE):.1f} GB"


def media_kind(name: str) -> str:
    """What a file is to a preview, by its name's ending: `image`, `audio`, or `video`, and `file` for anything else.

    The ending decides, not ffprobe: ffprobe finds a "video stream" in a text
    file and a "picture" in a PDF, so a file whose ending names no media is a
    plain file unless the agent says what it is. An ending this module does not
    list is told by the content type it usually has, as the library tells an
    upload's (`service.media_kind`), so a drawing such as a DXF is a file.
    """
    ending = PurePosixPath(name).suffix.lower()
    guessed = MEDIA_ENDINGS.get(ending) or typed_kind(mimetypes.guess_type(name)[0] or "")
    return guessed if guessed in MEDIA_KINDS else "file"


def media_stream(probe: dict[str, Any], kind: str) -> dict[str, Any]:
    """The first stream of a kind (`video`, `audio`) in ffprobe's answer, or an empty one."""
    return next((stream for stream in probe.get("streams", []) if stream.get("codec_type") == kind), {})


def plays_in_browser(kind: str, name: str, probe: dict[str, Any] | None) -> bool:
    """Whether a browser shows a file of a kind as it is: by its ending, and for video by its codec and pixel format.

    Without ffprobe's answer the ending is all there is to go by.
    """
    if PurePosixPath(name).suffix.lower() not in WEB_ENDINGS.get(kind, ()):
        return False
    if kind != "video" or probe is None:
        return True
    picture = media_stream(probe, "video")
    return picture.get("codec_name") in WEB_VIDEO_CODECS and picture.get("pix_fmt") in WEB_PIXEL_FORMATS


def sounds_of(media: list[dict[str, Any]]) -> dict[str, Any]:
    """What a tool's answer says of the sound of the videos it kept, where that was measured: one word, or one for each."""
    sounds = [item["sound"] for item in media if item.get("sound")]
    return {"sound": sounds[0] if len(sounds) == 1 else sounds} if sounds else {}


@dataclass
class Shown:
    """One file of a preview, ready to store: what the person is shown, and what the model is told of it."""

    # The event's item, without the path it is stored at: its kind, name, and length and size on screen where known
    item: dict[str, Any]
    data: bytes
    content_type: str
    # The name it is stored under, which ends as the copy does where one was encoded
    stored_as: str
    # The file's facts, for the model
    facts: dict[str, Any]
    # The picture `look` hands the model, where it was asked for and could be made
    picture: bytes | None = None


@dataclass
class Result:
    """What a tool gives back: the model's result, the page's summary, whether it worked, and media to show."""

    content: str | list[dict[str, Any]]
    summary: str
    ok: bool = True
    media: list[dict[str, Any]] = field(default_factory=list)
    ends_turn: bool = False
    # Facts the call's `tool_end` keeps in the project's log for the operator, beside its summary (`Agent.run_tool`),
    # such as a new game's time to play
    record: dict[str, Any] = field(default_factory=dict)


def entry_metadata(metadata: dict[str, Any] | None, status: str | None) -> dict[str, Any] | None:
    """What a call writes in an entry's metadata: what it gives, with the status it gives beside it over any there, or nothing.

    A tool's schema has held the status to `approval.STATUSES`.
    """
    return metadata if status is None else approval.with_status(metadata or {}, status)


class Turn:
    """One turn of one project: who it acts for, its events, its heartbeat, and its time.

    `seconds` is how long its worker may run it (`app.AGENT_TURN_SECONDS`);
    the turn ends itself `TURN_CLOSING_SECONDS` before that (`out_of_time`),
    so it says why it ended rather than being cut off in silence.
    """

    def __init__(
        self, sessions: Sessions, project: dict[str, Any], turn_id: str, heartbeat_seconds: float, seconds: float = math.inf
    ) -> None:
        # When the worker began the turn, and when the message that began it arrived, which the turn learns as it reads
        # that message (`Agent.converse`): what the turn's `usage` measures the person's wait from (`BaseTurn.waited`)
        self.began = datetime.now(timezone.utc)
        # When the turn ends itself, on the clock `time_left` reads
        self.deadline = time.monotonic() + seconds - TURN_CLOSING_SECONDS
        self.arrived: datetime | None = None
        # What the opening message says of the scheduled task that began the turn (`schedule.claim_task`), or none for a
        # turn the person began, with that message's event id, which what they write meanwhile comes after
        self.scheduled: dict[str, Any] | None = None
        self.opening_id = 0
        # The fields each `schedule` call was checked with, by its arguments, so what was approved is what is saved:
        # one task's, or a list of them for a series
        self.checked_schedules: dict[str, dict[str, Any] | list[dict[str, Any]]] = {}
        # The `schedule` `create` calls of each reply of the agent's, by the reply's id (`Agent.call_written`)
        self.step_creates: dict[str, list[dict[str, Any]]] = {}
        # How many messages the person had queued when a card for tasks that run once was last shown, and when a card of
        # each tool was shown that then ran out; neither is set before there is such a card
        self.create_carded: int | None = None
        self.lapsed: dict[str, int] = {}
        # Whether a task's words for the person were sent back this turn to be said plainly (`schedule_summary`)
        self.asked_plain = False
        # Whether another worker began this turn and was lost, which the turn learns as it starts (`Agent.picked_up`)
        self.resumed = False
        self.sessions = sessions
        self.project = project
        self.turn_id = turn_id
        profile = sessions.me(User(id=project["user_id"], email=""))
        self.user = User(id=project["user_id"], email=profile["email"])
        # What this turn may spend and how many steps it may take, and the loop and model it runs on: its person's
        # limits and settings as the turn began
        self.limits: dict[str, Any] = profile["limits"]
        self.settings: dict[str, Any] = profile["settings"]
        # What the operator sets of the agent, as it was when the turn began, and the configuration with it applied
        self.controls = sessions.controls()
        self.config = self.controls.applied(sessions.config)
        # Whether ads are for its person (`Sessions.ads_open`), which each call that reaches a platform asks again
        self.ads_open: bool = profile["ads_open"]
        # What the ad platforms answered this turn, which a figure kept has to be in (`Agent.ads_recorded`)
        self.ads_answers = ads_plan.Answers()
        # What the person could spend as the turn began, which bounds what its model may cost on Moody's key (`Agent.work`)
        self.credits = sessions.spendable(profile["usage"])
        # The person's own Anthropic key as the turn began, or none (`Sessions.own_key`), and whether the turn's model
        # requests run on what the person is billed for elsewhere: that key where its model is Anthropic's, or their own
        # ChatGPT plan where its model is the plan's (`Agent.work`)
        self.own_key = sessions.own_key(project["user_id"])
        self.on_own_key = False
        # Set where the person stopped the turn, or where it ran out its time (`timed_out`): either way it is over
        self.stopped = threading.Event()
        self.timed_out = False
        self.done = threading.Event()
        self.heartbeat_seconds = heartbeat_seconds
        self.heart = threading.Thread(target=self._beat_until_done, daemon=True)
        # Whether the turn has put a question to the person, which it does once, and whether the agent itself has put
        # anything on their screen yet, words or a result's card (`SHOWING`), which a question may then point at
        self.asked = False
        self.shown = False
        # The takes sent back this turn for being written thin, by id, each once, and the takes as this turn's calls to show
        # them left them, by id, which one that says only what changes is filled from (`Agent.tool_show_take`)
        self.thinned: set[str] = set()
        self.drafts: dict[str, dict[str, Any]] = {}
        # Whether the person's message asks the agent something (`ASKING`, set as the turn begins in `converse`), and
        # whether the agent has written words of its own yet, which that question's answer starts with
        self.questioned = False
        self.wrote = False
        # How many messages and cards of its own the agent has shown, and how many when `words_first` last held calls
        # back and how many it held since, so calls made together are held together and the ones after the words run;
        # each call it held, so the same call made again runs; whether nothing is held this turn any more, and the
        # lock calls made at once note a hold under
        self.said = 0
        self.held_at: int | None = None
        self.held_calls = 0
        self.held: set[str] = set()
        # The held calls whose story is still to be shown, each held once more if made again with nothing shown
        self.story_owed: set[str] = set()
        self.words_done = False
        self.holding = threading.Lock()
        # How often each safety net fired (`turn` module's docblock), for the turn's `usage`, under a lock of its own
        # since calls run on several threads at once
        self.nets: dict[str, int] = {}
        self.nets_lock = threading.Lock()
        # The conversation `words_first` last read, with the count of `said` it was read at, and whether a story was
        # found in it and the project's look found settled (`Agent.look_unsettled`), each kept for the turn once found
        self.heard: tuple[int, list[str]] | None = None
        self.story_shown = False
        self.look_settled = False
        # Whether the project takes the `cinematic` road, once a check found it does (`Agent.cinematic`), and what
        # this turn delivered that ends on a line rather than on the next steps (`Agent.delivered`): the refusal those
        # steps get and the summary it leaves, for a short video or a file to take away, else `None`
        self.cinematic = False
        self.delivery: tuple[str, str] | None = None
        # Whether the project is a production whose ideas are still being found (`Agent.developing`), read as the turn's
        # work begins and as a plan is made
        self.developing = False
        # The engines this turn asked to stop, which the end of the turn does not raise as open again
        self.stopping: set[str] = set()
        # The limits a refused call has shown the page this turn (`Agent.limited`), each once, under their own lock, as
        # calls that run at once may each meet one
        self.limits_shown: set[str] = set()
        self.limits_lock = threading.Lock()
        # What each spending call of this turn in flight is expected to cost, in credits, by its charge's reference
        # (`reserve`), and the lock under which a reservation, the balance it is read against, and a charge are made
        self.reserved: dict[str, float] = {}
        self.spending = threading.Lock()
        # What its calls were charged so far, in credits, which a scheduled run is held by (`made_enough`)
        self.made_credits = 0.0
        # The perk room each call in flight holds in the database, by its charge's reference (`Sessions.perk_hold`),
        # given back where the call ends uncharged (`release`)
        self.holds: dict[str, dict[str, Any]] = {}
        # The credits held for a free account's video, which nothing else of the turn spends (`free.hold`)
        self.hold: Callable[[], float] = lambda: 0.0
        # Whether that is what the turn's credits stop short of (`turn.BaseTurn.budget_reached`)
        self.keeps_video = False
        # The model a free account is held to, which no subagent or fallback of the turn costs more than (`within`)
        self.ceiling: Model | None = None
        # The subagent the tool running on this thread was called by, where it was one; the call running on it
        # (`call_id`), and what that call was charged, as its `tool_end` says (`charge`); the tool and what the agent
        # gave it (`tool`, `given`), each URL it signed for fal with what it stands for (`signed`), and the record of
        # what it sent fal that its files carry (`made_with`), which `Agent.submitted` keeps
        self.actor = threading.local()
        # Seconds spent in calls on machine engines since the person last saw a picture (`unseen_work`), and how many
        # previews the turn has shown
        self.unseen = 0.0
        self.unseen_lock = threading.Lock()
        # Held from reading the game to writing it (`Agent.change_game`): a subagent and the agent may change it at once
        self.game_lock = threading.RLock()
        # Held while a scene's look is read and kept, so two calls of a step take a card's pick in once
        self.look_lock = threading.RLock()
        # The newest pick on a look picker this turn has read, so a later call reads only what is newer
        self.look_seen = 0
        self.pictures = 0
        # Whether a session of sound was changed (`Agent.channel_call`) and the person has heard nothing since (`event`),
        # which the turn's end sets right (`proving.py`)
        self.unheard = False
        # How long the last piece of music this turn made runs, in seconds, zero where that is not known; none where it
        # made none (`run_tool`), which is what Moody may then make for the agent (`music_call`)
        self.scored: float | None = None
        # Whether the newest finished video of the turn has no sound and the person asked for none (`Agent.note_sound`), which
        # its end sets right too (`soundtrack.py`)
        self.mute = False
        # Every value of the account's secrets this turn has read, with its name, which `redact` takes out of what
        # its tools answer; read as the turn begins and again by each command and request that uses them
        self.secrets_seen: dict[str, str] = {}
        self.secrets_lock = threading.Lock()
        self.secret_names = sorted(self.secrets())
        # The account's memory as the turn began, or none where it is off for the account or the project, or where it
        # could not be read (`memory_unread`), when the turn says nothing of memory at all (`memory.py`)
        self.memory_unread = False
        try:
            self.memory = sessions.turn_memory(self.user.id, project)
        except Exception as error:  # a read that failed is no reason to fail the turn, nor to tell the model memory is off
            log.warning("the memory of %s could not be read for a turn of project %s: %r", self.user.id, self.project_id, error)
            self.memory, self.memory_unread = None, True
        # Whether a switch is why there is none, which the system prompt then says (`system_prompt`'s `memory_off`)
        self.memory_off = (
            self.memory is None and not self.memory_unread and sessions.memory_switched_off(self.user.id, project)
        )
        # What first brought content from outside Moody and the person into the project, once anything has
        # (`took_in`): an earlier turn's, read from the project's mark as the turn begins, or this turn's own; whether
        # the project's mark is written, and the lock its write is made under
        self.marked = project.get("outside_content") is True
        self.outside: str | None = EARLIER_OUTSIDE if self.marked else None
        self.marking = threading.Lock()
        # The id of the last compaction of the session's transcript as the turn began, or none where it could not be
        # read (`Agent.session`); the hash of the memory block this turn's message carries, or none where it carries
        # none, with that id, once the message is made (`Agent.memory_said`), which the project keeps once the turn
        # has run (`Agent.converse`); and whether the provider compacted the conversation on its own side (`forgot`)
        self.compacted: int | None = 0
        self.memory_block: str | None = None
        self.memory_block_at: int | None = None
        self.forgotten = False

    def dial(self, key: str) -> Any:
        """The value of one of the operator's dials for this turn (`controls.DIALS`)."""
        return self.controls.dial(key, self.sessions.config)

    def took_in(self, source: str) -> None:
        """Note that outside content is about to reach the model, through a tool, a picture's reading, or attached files.

        From then on the agent keeps a note in the project only where it is
        the person's own words (`Agent.tool_memory_save`): the content may be
        what wrote any other. The mark is the project's, for
        good, and it is written here, before the content is handed on, so a
        caller on the event loop runs this on a thread and waits for it. The
        turn holds the mark from the first source on, whether or not the
        write goes through; a project marked already writes nothing. Calls
        that run at once write it once, under `marking`.

        Raises:
            Unmarked: The project's mark could not be written (`Sessions.mark_outside`): the content is to be withheld.
        """
        with self.marking:
            if self.outside is None:
                self.outside = source
            if self.marked:
                return
            self.sessions.mark_outside(self.project_id)
            self.marked = True

    def forgot(self) -> None:
        """Note that the provider compacted the session's conversation on its own side, which may summarize its memory block away.

        Nothing marks such a compaction in the transcript, so the project then
        keeps no block as sent, whatever happens to the turn
        (`Agent.converse`), and the next turn sends it again.
        """
        self.forgotten = True

    @property
    def project_id(self) -> str:
        return self.project["id"]

    def beat(self) -> bool:
        """Say the turn is alive and learn whether it should go on."""
        if not self.sessions.store.rpc("moody_turn_alive", p_project=self.project_id, p_turn=self.turn_id):
            self.stopped.set()
        return not self.stopped.is_set()

    def alive(self) -> bool:
        """Whether the turn should go on: not stopped, as its last heartbeat learned, nor out of time, which stops it (`timed_out`)."""
        if not self.stopped.is_set() and self.out_of_time():
            self.timed_out = True
            self.stopped.set()
        return not self.stopped.is_set()

    def time_left(self) -> float:
        """The seconds the turn has before it ends itself (`out_of_time`)."""
        return self.deadline - time.monotonic()

    def out_of_time(self) -> bool:
        """Whether the turn has run as long as its worker lets it, less the time it needs to end and say so."""
        return self.time_left() <= 0

    def within(self, seconds: int) -> int:
        """The most a command of the agent's own may run of `seconds`: no further than the turn's own end, and a second at least.

        A command runs on its machine without looking at the turn, and the
        loop waits for it before it ends, so one left its whole `seconds`
        near the end (a workspace's runs up to half an hour) would hold the
        turn past its worker's limit, which ends it with nothing said and
        nothing charged.
        """
        return max(1, int(min(float(seconds), self.time_left())))

    def _beat_until_done(self) -> None:
        while not self.done.wait(self.heartbeat_seconds):
            try:
                self.beat()
            except Exception:
                # A missed beat is retried at the next; only a long run of them lets the turn be taken over
                traceback.print_exc()

    @contextmanager
    def acting(self, agent_id: str | None) -> Iterator[None]:
        """Mark the events this thread writes meanwhile as a subagent's, where one is given."""
        self.actor.agent_id = agent_id
        try:
            yield
        finally:
            self.actor.agent_id = None

    def event(self, kind: str, data: dict[str, Any]) -> None:
        """Append an event of this turn to the project's log, as the subagent's whose tool writes it.

        What the agent itself has shown the person is noted from it (`shown`,
        `wrote`, `said`): never a subagent's event, and never the line written in the
        agent's name for a message sent while it works (`reply_to`). Media the
        person can hear (`proving.audible`), whoever showed it, ends `unheard`.
        """
        agent_id = getattr(self.actor, "agent_id", None)
        if agent_id and "agent_id" not in data:
            data = {**data, "agent_id": agent_id}
        own = "agent_id" not in data and "reply_to" not in data
        if kind in SHOWING and own and (kind != "text" or str(data.get("text", "")).strip()):
            self.shown = True
            self.wrote = self.wrote or kind == "text"
            self.said += kind in ("text", "ui")
        if audible([*(data.get("items") or []), *(data.get("media") or [])]):
            self.unheard = False
        self.sessions.add_event(self.project_id, self.turn_id, kind, data)

    def forget_drafts(self, block: str) -> None:
        """Take the snapshots of a block of the answer out of the log, once the block is written whole (`turn.Blocks`).

        A failure leaves them, logged: the page folds them under the whole
        block as before, so the turn goes on.
        """
        try:
            self.sessions.store.delete(
                "project_events",
                project_id=f"eq.{self.project_id}",
                turn_id=f"eq.{self.turn_id}",
                **{"data->>block": f"eq.{block}", "data->>partial": "eq.true"},
            )
        except Exception:
            log.warning("the snapshots of block %s of turn %s could not be taken out of the log", block, self.turn_id, exc_info=True)

    def progress_facts(self) -> dict[str, Any]:
        """What this turn leaves for the person, from its log and the project's plan.

        `last_step` is the title of the last call that succeeded or nothing,
        `files` the names of what it kept in the library, newest last, and
        `done` and `left` the titles of the plan's steps that are done and
        that are not.
        """
        rows = self.sessions.store.rows(
            "project_events",
            project_id=f"eq.{self.project_id}",
            turn_id=f"eq.{self.turn_id}",
            kind="in.(tool_start,tool_end,library)",
            order="id.asc",
        )
        titles = {row["data"]["call_id"]: row["data"].get("title", "") for row in rows if row["kind"] == "tool_start"}
        succeeded = [titles.get(row["data"]["call_id"]) for row in rows if row["kind"] == "tool_end" and row["data"].get("ok")]
        kept = (row["data"]["asset"]["name"] for row in rows if row["kind"] == "library" and "asset" in row["data"])
        plan = self.project.get("plan") or []
        return {
            "last_step": next((title for title in reversed(succeeded) if title), ""),
            "files": list(dict.fromkeys(kept)),
            "done": [item["title"] for item in plan if item["status"] == "done"],
            "left": [item["title"] for item in plan if item["status"] != "done"],
        }

    def output_line(self) -> Callable[[str], None]:
        """A taker of the output of the command this thread's call runs, which shows the page its last line.

        It is called with each piece of output as it arrives, and writes a
        passing `thinking` event naming the call (`now` of `running`) at most
        once in `PROGRESS_SECONDS`, so a long command costs at most 12 writes
        a minute. Secrets are redacted as in everything the log holds.
        `output_done` takes those events back out of the log.
        """
        call_id = getattr(self.actor, "call_id", None)
        agent_id = getattr(self.actor, "agent_id", None)
        state = {"at": time.monotonic(), "partial": ""}

        def take(piece: str) -> None:
            state["partial"] = (state["partial"] + piece)[-PROGRESS_KEPT:]
            lines = [line.strip() for line in re.split(r"[\r\n]+", state["partial"]) if line.strip()]
            if call_id is None or not lines or time.monotonic() - state["at"] < PROGRESS_SECONDS:
                return
            state["at"] = time.monotonic()
            data = {
                "text": self.redact(lines[-1])[-PROGRESS_LINE:], "block": f"run:{call_id}", "partial": True,
                "now": "running", "call_id": call_id,
            }
            try:
                self.event("thinking", {**data, "agent_id": agent_id} if agent_id else data)
            except Exception:
                log.warning("a command's progress could not be written for turn %s", self.turn_id, exc_info=True)

        return take

    def output_done(self) -> None:
        """Take the progress lines of this thread's call out of the log."""
        if getattr(self.actor, "call_id", None) is not None:
            self.forget_drafts(f"run:{self.actor.call_id}")

    def charged(
        self, item: str, cost_usd: float | None, reference: str | None = None, *, endpoint: str | None = None,
        units: dict[str, float] | None = None,
    ) -> float | None:
        """Charge the turn's person what something cost Moody, under a margin item, and return its price in credits.

        The charge is made once under `reference`: the turn's own for its
        model, or by default the call running on this thread
        (`tool:<turn id>:<call id>`), whose `tool_end` then carries the cost
        and the credits (`Agent.run_tool`). A generation names its fal
        `endpoint` and the `units` it made, so a perk covering the endpoint
        can make it free within its caps (`Sessions.charge_generation`); its
        credits are then what was charged, and its `tool_end` names the perk.
        A charge that fails, on the network or in the database, is logged at
        WARNING with the person and the reference and the turn goes on, since
        the work is done and the reference keeps a later charge of it from
        being taken twice; its price is then not known, and nothing is
        returned. Nothing is charged for a cost that is unknown or not
        positive.
        """
        if cost_usd is None or not cost_usd > 0:
            return None
        call_id = getattr(self.actor, "call_id", None)
        asked_reference = reference or self.call_reference()
        fal_references = getattr(self.actor, "fal_references", {})
        durable = asked_reference in fal_references
        reference = fal_references.get(asked_reference, asked_reference)
        perk = None
        with self.spending:
            # The charge takes the place of what the call reserved, in one step, so no call reserving meanwhile counts both
            try:
                if endpoint is None and not durable:
                    credits = self.sessions.price(item, cost_usd)
                    self.sessions.charge(self.user.id, item, cost_usd, project_id=self.project_id, reference=reference)
                else:
                    credits, _, perk = self.sessions.charge_generation(
                        self.user.id, item, cost_usd, endpoint=endpoint, units=units or {}, project_id=self.project_id,
                        reference=reference, durable=durable,
                    )
            except Exception:
                # Charging never breaks a turn; the operator settles the charge by its reference
                log.warning("a charge of %s for %s (%s, $%.6f) failed", self.user.id, reference, item, cost_usd, exc_info=True)
                if durable:
                    self.actor.fal_unsettled = True
                return None
            finally:
                self.reserved.pop(asked_reference, None)
            # The charge took the hold in the database; one that failed leaves it to `release`
            self.holds.pop(reference, None)
        if call_id is not None and credits is not None:
            self.noted(cost_usd, credits, asked_reference != self.call_reference(), perk)
        return credits

    def call_reference(self) -> str:
        """What a charge of the call running on this thread is made once under: `tool:<turn id>:<call id>`."""
        return f"tool:{self.turn_id}:{getattr(self.actor, 'call_id', None)}"

    def noted(self, cost_usd: float, credits: float, more: bool = False, perk: str | None = None) -> None:
        """Note what the call running on this thread was charged, for its `tool_end` (`Agent.run_tool`).

        `more` adds it to what the call was charged before: a call that runs
        several provider calls charges each under a reference of its own
        (`Agent.fal_charged`, `Agent.tool_brand_kit`'s style guide), as soon as
        each has answered, and its `tool_end` carries the sum. `perk` is the
        perk whose free units the charge used, which the `tool_end` names.
        """
        with self.spending:
            self.made_credits += credits
        before = self.actor.charge if more else None
        if before:
            cost_usd, credits = cost_usd + before["cost_usd"], credits + before["credits"]
            perk = perk or before.get("perk")
        self.actor.charge = {"cost_usd": round(cost_usd, 6), "credits": credits, **({"perk": perk} if perk else {})}

    def refunded(self, reference: str | None = None) -> None:
        """Give back what the call running on this thread was charged (`Sessions.refund`), as a task that failed is.

        `reference` is the charge's where it was not the call's own. A refund
        that fails is logged at WARNING, as a charge that fails is; its
        reference is the charge's, so it can be made later, once.
        """
        reference = reference or self.call_reference()
        try:
            self.sessions.refund(self.user.id, reference)
        except Exception:
            log.warning("a refund to %s of %s failed", self.user.id, reference, exc_info=True)
            return
        with self.spending:
            self.made_credits -= (self.actor.charge or {}).get("credits", 0.0)
        self.actor.charge = None

    def spent_out(self, video: bool = False) -> Refused | None:
        """The refusal of a call that spends where the person's credits are spent, before it reaches a provider.

        The balance is read afresh, since the turn's own calls spend it as it
        works, less what the turn's spending calls in flight reserve
        (`reserve`) and, but for the call that makes the video (`video`), what
        is held for a free account's video (`hold`); where it cannot be read,
        the call goes on, as a charge that fails does. A scheduled run that
        made enough is refused the same way (`made_enough`).
        """
        held = 0.0 if video else self.hold()
        with self.spending:
            if self.made_enough():
                return Refused(409, RUN_MADE_ENOUGH)
            return self.refusal(held) if self.left() <= held else None

    def made_enough(self) -> bool:
        """Whether a scheduled run has made all it may (`RUN_MOST_CREDITS`), its calls in flight counted; read under `spending`.

        Nobody watches a run, so one that goes on making takes of the same
        film would spend until the balance is gone.
        """
        return self.scheduled is not None and self.made_credits + sum(self.reserved.values()) >= RUN_MOST_CREDITS

    def refusal(self, held: float) -> Refused:
        """Why a spend is refused, read under `spending`: nothing is left, or only what is held for the video (`free.hold`)."""
        if held > 0 and self.left() > 0:
            return Refused(409, free.HELD_FOR_VIDEO)
        return Refused(402, OUT_OF_CREDITS_CALL)

    def left(self) -> float:
        """The balance less what the turn's calls in flight reserve, read under `spending`; endless where it cannot be read."""
        try:
            balance = self.sessions.balance(self.user.id)
        except Exception:
            log.warning("the balance of %s could not be read", self.user.id, exc_info=True)
            return math.inf
        return balance - sum(self.reserved.values())

    def reserve(
        self, item: str, cost_usd: float | None, hold: dict[str, Any] | None = None, reference: str | None = None,
    ) -> None:
        """Count what a call is expected to cost against the balance, or refuse it where the balance cannot pay it.

        Calls of one step run at once (`turn.ToolSpec.together`), and each is
        charged only once its provider has answered, so the balance a call
        reads as it starts does not yet show what the calls beside it will
        cost. Each generation reserves its estimate here, under one lock
        with the balance it is read against, just before it reaches its
        provider (`Agent.reserve`), under the reference it will be charged
        under (`reference`, by default the call's own): a call is refused
        where the balance less what the calls in flight reserve (`left`) is
        spent, which is where it would have been refused had they run one
        after another and been charged their estimates. The reservation goes
        when the call is charged (`charged`, in the same step as the charge)
        or ends (`release`). A call whose estimate is not known reserves
        nothing and is held to the rest.

        `hold` is the perk room the database held for the call
        (`Sessions.perk_hold`): `wanted` is the room the call takes and
        `held` what it got. A call the hold covers whole reserves nothing and
        is not refused, since it will be charged nothing; one it covers in
        part reserves the rest of its estimate and is refused, with its hold
        given back, where what is left cannot pay that rest, so the database
        never charges a share the balance does not hold.

        Raises:
            Refused: 402 where what is left cannot pay what the call will be charged, 409 in a scheduled run that
                made enough (`made_enough`).
        """
        reference = reference or self.call_reference()
        credits = self.sessions.price(item, cost_usd) if cost_usd is not None and cost_usd > 0 else 0.0
        held_for_video = self.hold()
        with self.spending:
            if self.made_enough():
                if hold is not None:
                    self.sessions.perk_release(reference)
                raise Refused(409, RUN_MADE_ENOUGH)
            if hold is not None and float(hold.get("held") or 0) > 0:
                self.holds[reference] = hold
                wanted, held = float(hold.get("wanted") or 0), float(hold["held"])
                rest = round(credits * (wanted - held) / wanted, 3) if wanted > held else 0.0
                if wanted <= held:
                    return
                if (self.left() < rest + held_for_video) if credits > 0 else (self.left() <= held_for_video):
                    self.holds.pop(reference, None)
                    self.sessions.perk_release(reference)
                    raise self.refusal(held_for_video)
                self.reserved[reference] = rest
                return
            # What is held for the video is kept whole, so a call is refused where its cost would reach into it
            if self.left() <= held_for_video or (held_for_video > 0 and self.left() - credits < held_for_video):
                raise self.refusal(held_for_video)
            self.reserved[reference] = credits

    def release(self) -> None:
        """Drop what the call running on this thread reserved and was not charged, its parts' too, and give back its perk holds.

        It ran out its time, failed, was stopped, or charged nothing; a hold
        given back here is room the call never used (`Sessions.perk_release`).
        """
        mine = self.call_reference()
        with self.spending:
            for reference in [one for one in self.reserved if one == mine or one.startswith(f"{mine}:")]:
                self.reserved.pop(reference, None)
            held = [one for one in self.holds if one == mine or one.startswith(f"{mine}:")]
            for reference in held:
                self.holds.pop(reference, None)
        for reference in held:
            self.sessions.perk_release(reference)

    def netted(self, net: str) -> None:
        """Count one firing of a safety net, which the turn's `usage` reports (`turn` module's docblock)."""
        with self.nets_lock:
            self.nets[net] = self.nets.get(net, 0) + 1

    def unseen_work(self, seconds: float | None) -> None:
        """Count seconds of work in a machine engine the person has seen no picture of, or, given none, start again.

        The picture note (`turn.PICTURE_NOTE`) reads the count: time inside
        engine calls, not the model's own time between them, measures how
        long the work went on with nothing of it in the conversation.
        Calls run on several threads at once, so the count is kept under a lock.
        """
        with self.unseen_lock:
            self.unseen = 0.0 if seconds is None else self.unseen + seconds

    def showed_picture(self) -> None:
        """Count a preview shown to the person, under the lock `unseen_work` keeps, as previews are shown from several threads."""
        with self.unseen_lock:
            self.pictures += 1

    def secrets(self) -> dict[str, str]:
        """The account's secrets by name, read afresh (`Sessions.secret_values`), each value kept to be redacted.

        A command or a request reads them as it starts, so one the person
        deleted or replaced is gone from, or changed in, the next; a value
        read once is still redacted for the rest of the turn, since what an
        earlier command printed may come back in a later answer.
        """
        values = self.sessions.secret_values(self.user.id)
        with self.secrets_lock:
            self.secrets_seen.update({value: name for name, value in values.items()})
        return values

    def redact(self, text: str) -> str:
        """A text with every value of the account's secrets this turn has read put as `[secret:NAME]` (`account_secrets.redact`)."""
        with self.secrets_lock:
            seen = dict(self.secrets_seen)
        return account_secrets.redact(text, seen) if seen else text

    def queued(self, after: int) -> list[dict[str, Any]]:
        """The messages the person queued under this turn after the event numbered `after`, oldest first, as rows."""
        rows = self.sessions.store.rows(
            "project_events",
            project_id=f"eq.{self.project_id}",
            turn_id=f"eq.{self.turn_id}",
            kind="eq.user_message",
            id=f"gt.{int(after)}",
            order="id.asc",
        )
        return [row for row in rows if row["data"].get("queued")]


class TurnWorld:
    """A turn's project's Three.js game as `catalog.add` changes it (`catalog.World`): through the agent's own game tools.

    It reads the game as the turn's other game tools do (`Agent.game_manifest`),
    asks the person's page where the player stands (`Agent.standing`), takes
    library tags in a thing's file fields (`Agent.tagged_things`), and writes
    in the turn (`Agent.change_game`).
    """

    def __init__(self, agent: Agent, turn: Turn) -> None:
        self.agent = agent
        self.turn = turn

    def manifest(self) -> dict[str, Any] | None:
        return self.agent.game_manifest(self.turn)

    def standing(self, manifest: dict[str, Any]) -> tuple[tuple[float, float, float], tuple[float, float]]:
        return self.agent.standing(self.turn, manifest)

    def things(self, files: list[dict[str, Any]], given: dict[str, Any] | None) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
        return self.agent.tagged_things(self.turn, files, None if given is None else [given], "thing")

    def write(self, previous: dict[str, Any] | None, **fields: Any) -> dict[str, Any]:
        return self.agent.change_game(self.turn, previous, **fields)
