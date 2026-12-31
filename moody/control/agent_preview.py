# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""What the agent shows the person.

The agent shows its work as it goes with `preview`: any files an engine wrote
in the project's folder, of whatever length or size the agent chose to render,
become a `preview` event, a work-in-progress card in the conversation. The
tool knows nothing of any one engine; it reads each file with ffprobe on the
engine's machine, and where a file is heavier than a conversation should carry
or in a format browsers do not play, has that machine's ffmpeg encode a
lighter copy outside the project's folder (`PREVIEW_ENCODINGS`), the original
staying where it is. What bounds it is the deployment's configuration alone
(`Config.preview_limit_bytes` and its neighbors), never a duration. The copy
is stored in the bucket under the project's `previews/` folder, apart from the
library's entries, and the event keeps its path, which each reading of the log
signs afresh (`Sessions.shown_events`). The model gets the file's facts as
text, not the pixels or the sound, which would cost tokens on every later
request of the conversation; `look` adds one small picture of each file when
it has to judge the result. A preview marked `step` is a look at work in
progress, which the page draws small among the agent's steps rather than as a
result: every `engine_screenshot` is one, showing the engine's screen, or for
an Unreal engine the editor's own view of its level, which its desktop does
not show, wherever the editor answers. A preview that shows a version kept with v2 also carries what v2
recorded of it (`edits`, `Agent.version_edit`): the changes with their times
and kinds and the bars of its sound, read from the engine at that moment, so
the page draws the version's tracks afterwards with no engine running.
"""

from __future__ import annotations

import base64
import json
import math
import mimetypes
import re
import shlex
import unicodedata
import uuid
from pathlib import PurePosixPath
from typing import TYPE_CHECKING

import edits
import frames
import genui
import reading
import soundtrack
import takes as takes_module
import timeline
from looking import LOOK_BYTES, look_arguments
from service import LIBRARY_BUCKET, PREVIEWS, WORKSPACE as WORKSPACE_ID, Refused, media_kind as typed_kind, normal_tag, safe_name
from agent_base import (
    ARTIFACT_MARK, LOOK_SOURCE_BYTES, MEDIA_KINDS, NO_SUCH_PATH, PREVIEW_SCRATCH, Result, Shown, file_of, folder_path, made_with_mark, media_kind, media_stream, plays_in_browser, project_folder,
    readable_size, sounds_of,
)
from agent_tools import ARTIFACT_BYTES, ARTIFACT_NAME_CHARACTERS, EXEC_SECONDS, public_words

if TYPE_CHECKING:
    from typing import Any
    from service import Sessions
    from agent_base import Turn

# How long an engine listens to a previewed video for how loud it is; one it does not get through in that is not measured
LISTEN_SECONDS = 60
# The longest label a preview's version carries
VERSION_CHARACTERS = 40
# The exit status a probe ends with for a path that is a folder, not a file
NOT_A_FILE = 45
# The line a probe prints in place of ffprobe's answer where the engine has no ffmpeg
NO_FFMPEG = "NO-FFMPEG"
# What ffprobe is asked of a file: enough to say what it is, how long, and how large
PROBE_ENTRIES = "format=format_name,duration:stream=codec_type,codec_name,pix_fmt,width,height,sample_rate,channels"
# The lighter copy an engine's ffmpeg encodes of each kind: its ending, its content type, what it is called, and
# ffmpeg's arguments between the input and the output. A comma inside a filter's expression is escaped for ffmpeg.
PREVIEW_ENCODINGS: dict[str, tuple[str, str, str, list[str]]] = {
    "image": (".webp", "image/webp", "a WebP", ["-frames:v", "1", "-vf", "scale=min(2048\\,iw):-2", "-c:v", "libwebp", "-q:v", "82"]),
    "audio": (".m4a", "audio/mp4", "an AAC", ["-vn", "-c:a", "aac", "-b:a", "160k", "-movflags", "+faststart"]),
    "video": (
        ".mp4",
        "video/mp4",
        "an H.264",
        ["-vf", "scale=trunc(min(1280\\,iw)/2)*2:-2", "-c:v", "libx264", "-preset", "veryfast", "-crf", "27", "-pix_fmt",
         "yuv420p", "-c:a", "aac", "-b:a", "128k", "-movflags", "+faststart"],
    ),
}


def library_file_of(
    sessions: Sessions, project: dict[str, Any], catalog: genui.UiCatalog, request: genui.MediaRequest
) -> dict[str, Any]:
    """The library file a card's or a page's `media` names by its tag (`file_of`).

    Raises:
        Refused: 404 for a tag no entry has; and as `file_of` does.
    """
    (row,) = sessions.assets_by_tags(project, [request.tag or ""])
    return file_of(row, catalog, request)


# The library section an artifact's entry is kept in, and the mark in its metadata that makes an entry one
ARTIFACTS = "Artifacts"
# An artifact's name, which is its entry's tag without the `@`, and the largest page one may be
ARTIFACT_NAME = re.compile(r"[a-z0-9]+(?:-[a-z0-9]+)*")
# What a preview of a video reminds the agent of: the card reads as work in progress (`Agent.previewed`)
DELIVER_NOT_PREVIEW = (
    "If this is the finished video, deliver it now: show it on a card with nothing to choose (show_ui, the file from "
    "the engine) and keep it with library_keep. "
)


def frame_place(at: Any) -> str | float:
    """Which frame `video_frame`'s `at` names: one of `frames.ENDS`, or a time in seconds from the video's start.

    The schema lets a model give a time as a number or as words ("12.5",
    "12.5s"), so both are read here, and anything else is refused in words.

    Raises:
        Refused: 400 for anything that is not an end, or not a time of 0 or more seconds.
    """
    if isinstance(at, str) and at.strip().lower() in frames.ENDS:
        return at.strip().lower()
    try:
        seconds = float(at.strip().lower().removesuffix("s")) if isinstance(at, str) else float(at)
    except (TypeError, ValueError):
        seconds = math.nan
    if isinstance(at, bool) or not math.isfinite(seconds) or seconds < 0:
        raise Refused(400, f'at is "last", "first", or a time in seconds from the video\'s start, like 12.5, not {at!r}.')
    return seconds


def probed(output: str) -> dict[str, Any] | None:
    """What an engine's ffprobe printed of a file, as its answer, or nothing where the engine has no ffmpeg.

    A file ffprobe cannot read answers with no streams, which is an answer.
    """
    if output.strip() == NO_FFMPEG:
        return None
    try:
        answer = json.loads(output)
    except ValueError:
        answer = {}
    return answer if isinstance(answer, dict) else {}


def media_facts(kind: str, probe: dict[str, Any]) -> dict[str, Any]:
    """What ffprobe's answer says of a file of a kind: its length, its size on screen, what it is encoded as, and a video's sound.

    A picture has no length worth giving (ffprobe reports one frame's), and
    sound has no size on screen. What a video has for sound is said of every
    one ffprobe reads, a video with none too (`reading.sound_said`).
    """
    facts: dict[str, Any] = {}
    picture, sound = media_stream(probe, "video"), media_stream(probe, "audio")
    try:
        seconds = float(probe.get("format", {}).get("duration") or 0)
    except ValueError:
        seconds = 0.0
    if kind in ("audio", "video") and seconds > 0:
        facts["seconds"] = round(seconds, 2)
    if kind in ("image", "video") and picture.get("width") and picture.get("height"):
        facts["width"], facts["height"] = picture["width"], picture["height"]
    if kind in ("image", "video") and picture.get("codec_name"):
        facts["codec"] = picture["codec_name"]
    if kind == "audio" and sound:
        facts["codec"] = sound.get("codec_name")
    if kind == "video" and picture:
        facts["sound"] = reading.sound_said(sound.get("codec_name"), None)
    if kind in ("audio", "video") and sound.get("sample_rate"):
        facts["sample_rate"], facts["channels"] = int(sound["sample_rate"]), sound.get("channels")
    return facts


def loudness(output: str) -> dict[str, float]:
    """The integrated loudness and true peak in the summary ffmpeg's `ebur128` filter prints, as far as it has them."""
    found = {}
    for name, pattern in (("loudness_lufs", r"^\s+I:\s+(-?[\d.]+) LUFS"), ("true_peak_dbfs", r"^\s+Peak:\s+(-?[\d.]+) dBFS")):
        matches = re.findall(pattern, output, flags=re.MULTILINE)
        if matches:
            found[name] = float(matches[-1])
    return found


def version_label(version: str | None) -> str:
    """The label a preview's version carries: on one line and kept short, or empty for a preview that is no version."""
    return " ".join((version or "").split())[:VERSION_CHARACTERS]


class PreviewTools:
    """What the agent shows: previews, cards, pages, and files kept in the library."""

    @staticmethod
    def picture_block(picture: bytes, media_type: str = "image/jpeg") -> dict[str, Any]:
        """A picture as the model takes one in a tool's result: a JPEG, unless it is said to be of another type."""
        return {"type": "image", "source": {"type": "base64", "media_type": media_type, "data": base64.b64encode(picture).decode()}}

    # Previews

    def show_preview(
        self, turn: Turn, engine_id: str, caption: str, files: list[Shown], compare: bool, version: str | None = None,
        step: bool = False, board: str | None = None, *, guide: dict[str, Any] | None = None,
    ) -> None:
        """Store a preview's files under the project's `previews/` folder and put its card in the conversation.

        The event keeps each file's path in the bucket, and its picture's
        (`Sessions.thumbnailed`), which a reading of the log signs
        (`Sessions.shown_events`); nothing is written to the library.
        `version` marks what is shown as a version of the piece itself, by a
        short label the event carries, which is how the page knows the latest
        one from a step along the way. `step` marks a look at work in
        progress (a screen, a viewport as the work goes), which the page draws
        small among the steps rather than as a result; a version is never one.
        `board` marks a picture of an Unreal engine's work that the page's
        Game view shows too (`asset` or `overview`, `tool_unreal_preview`).
        The person has seen the work, which the call that showed it tells the
        picture note (`run_tool`) by the turn's count of pictures. A preview
        a call shows of what it ran on fal (a shot made again) carries the
        record of what it sent (`made_with`), as a file it keeps does.
        """
        items = []
        made = made_with_mark(turn)
        for shown in files:
            path = f"{turn.project['user_id']}/{turn.project_id}/{PREVIEWS}/{uuid.uuid4().hex[:12]}-{safe_name(shown.stored_as)}"
            self.store.upload(LIBRARY_BUCKET, path, shown.data, shown.content_type)
            items.append(self.sessions.thumbnailed({**shown.item, "path": path, **sounds_of([shown.facts]), **made}, shown.data))
        data: dict[str, Any] = {"engine_id": engine_id, "caption": caption, "items": items, "compare": compare}
        label = version_label(version)
        if label:
            data["version"] = label
        elif step:
            data["step"] = True
        if board:
            data["board"] = board
        if guide:
            data.update(guide)
        turn.event("preview", data)
        turn.showed_picture()

    def version_edit(self, sandbox: str, folder: str, version: str | None, chosen: list[str], files: list[Shown]) -> int | None:
        """Put on the file a v2 version's record names as its render what that record says of it (`edits`).

        The page draws it as the version's tracks on the person's Screen, with
        no engine running. The engine is asked only for a label that is a v2
        version's name, so every other preview costs it nothing more, and the
        file's sound is measured only where there is a record and it has sound.

        Returns:
            How many changes the edit holds, or nothing where the preview shows no v2 version.
        """
        label = version_label(version)
        if not edits.is_version(label):
            return None
        launcher = self.sessions.launcher
        status, record = launcher.exec(sandbox, edits.record_command(folder, label), EXEC_SECONDS)
        found = edits.edit_of(record, chosen) if status == 0 else None
        if found is None:
            return None
        render, edit = found
        shown = files[chosen.index(render)]
        if shown.item["kind"] not in ("audio", "video"):
            return None
        bars = self.sound_of(sandbox, folder, render, shown)
        if bars:
            edit["sound"] = bars
        shown.item["edit"] = edit
        return len(edit["changes"])

    def sound_of(self, sandbox: str, folder: str, inside: str, shown: Shown) -> list[int]:
        """The bars of a shown file's sound (`edits.sound_bars`), measured on the engine; none for a file with no sound."""
        if not (shown.facts.get("seconds") and shown.facts.get("sample_rate")):
            return []
        _, heard = self.sessions.launcher.exec(sandbox, edits.bars_command(folder, inside, shown.facts["seconds"]), EXEC_SECONDS)
        return edits.sound_bars(heard)

    def edit_timeline(self, sandbox: str, folder: str, chosen: list[str], files: list[Shown]) -> list[str]:
        """Put on each shown file that is a Cut Room edit's render or glimpse that edit's timeline (`timeline`), with its sound's bars.

        The engine is asked only for a path `timeline.shown_edit` names, so
        every other preview costs it nothing more, and the timeline is kept
        only where it names that very file (`timeline.timeline_of`); a
        timeline that is missing or malformed leaves the file as it is.

        Returns:
            The names of the edits whose timelines the preview carries.
        """
        carried = []
        for inside, shown in zip(chosen, files):
            name = timeline.shown_edit(inside)
            if name is None or shown.item["kind"] != "video":
                continue
            status, text = self.sessions.launcher.exec(sandbox, timeline.timeline_command(folder, name), EXEC_SECONDS)
            drawn = timeline.timeline_of(text, inside) if status == 0 else None
            if drawn is None:
                continue
            bars = self.sound_of(sandbox, folder, inside, shown)
            if bars:
                drawn["sound"] = bars
            shown.item["timeline"] = drawn
            carried.append(name)
        return carried

    def tool_preview(
        self,
        turn: Turn,
        engine_id: str,
        caption: str,
        path: str | None = None,
        paths: list[str] | None = None,
        kind: str | None = None,
        compare: bool = False,
        look: bool = False,
        version: str | None = None,
        step: bool = False,
    ) -> Result:
        """Show files of the project's folder on an engine as one work-in-progress card (`preview`).

        Every file is prepared before any is stored, so a preview one of whose
        files is refused shows nothing rather than part of itself, and the
        copies the engine encoded are removed from it whatever happened.

        Raises:
            Refused: as `engine_sandbox`, `check_preview`, `prepared`, and `check_pair` do.
        """
        _, sandbox = self.engine_sandbox(turn, engine_id)
        folder = project_folder(turn.project_id)
        chosen = [folder_path(given, folder) for given in ([path] if path else []) + (paths or [])]
        self.check_preview(chosen, compare, "inside the project's folder")
        scratch = f"{PREVIEW_SCRATCH}/{uuid.uuid4().hex[:12]}"
        try:
            files = [self.prepared(sandbox, folder, inside, kind, f"{scratch}/{index}", look) for index, inside in enumerate(chosen)]
        finally:
            self.sessions.launcher.exec(sandbox, f"rm -rf {shlex.quote(scratch)}", EXEC_SECONDS)
        self.check_pair(files, compare)
        tracks = self.version_edit(sandbox, folder, version, chosen, files)
        drawn = self.edit_timeline(sandbox, folder, chosen, files)
        return self.previewed(turn, engine_id, caption, files, compare, look, version, tracks, step, timelines=drawn)

    def check_preview(self, chosen: list[str], compare: bool, where: str) -> None:
        """Hold the files a preview names to what one may show, before any is read.

        `where` says how a file is named for the engine at hand, for the refusal of none.

        Raises:
            Refused: 400 for no file, more files than a preview may show, or a pair that is not two files.
        """
        most = self.sessions.config.preview_files
        if not chosen or not all(chosen):
            raise Refused(400, f"Name the file to show, or several, {where}.")
        if len(chosen) > most:
            raise Refused(400, f"A preview shows at most {most} files; show the ones that matter, or make two previews.")
        if compare and len(chosen) != 2:
            raise Refused(400, "A before and after pair is exactly two files: the one before, then the one after.")

    @staticmethod
    def check_pair(files: list[Shown], compare: bool) -> None:
        """Refuse a before and after pair whose two files, once read, are not of one kind, with 400."""
        if compare and files[0].item["kind"] != files[1].item["kind"]:
            raise Refused(400, "A before and after pair is two files of one kind.")

    def previewed(
        self,
        turn: Turn,
        engine_id: str,
        caption: str,
        files: list[Shown],
        compare: bool,
        look: bool,
        version: str | None,
        tracks: int | None,
        step: bool = False,
        board: str | None = None,
        timelines: list[str] | None = None,
    ) -> Result:
        """Put a preview's files in the conversation as its card, and tell the model what was shown.

        The files are ready to store, from whichever kind of engine holds them. `tracks` is how
        many changes a v2 version's edit holds, where the preview shows one (`version_edit`), and
        `timelines` the Cut Room edits whose timelines it carries (`edit_timeline`). `step`
        draws it small, as a look at the work on its way, and `board` shows it in an Unreal engine's
        Game view too (`show_preview`).

        The card reads as work in progress, never as a deliverable, so a preview of a video that is
        not a step carries a reminder in its answer (`DELIVER_NOT_PREVIEW`): a finished video is
        delivered on a card and kept, not left under this one. A preview is never counted as a
        delivery (`delivered`), even one that names a version: the skills show a draft the person
        is still judging that way, and the question that follows it is theirs to ask.
        """
        words = caption.strip()[:300]
        self.show_preview(turn, engine_id, words, files, compare, version, step, board)
        for shown in files if not step else []:
            self.note_sound(turn, shown.item["kind"], shown.facts.get("sound"))
        videos = [shown for shown in files if shown.item["kind"] == "video"] if not step else []
        answer = {
            "shown": words,
            "files": [shown.facts for shown in files],
            "note": "The person sees this as a work-in-progress card in the conversation. "
            + (DELIVER_NOT_PREVIEW if videos else "")
            + (
                "The pictures above are yours to judge by: an image itself, four frames of a video, a sound's waveform."
                if look
                else "You were given the facts, not the media; call again with look: true only if you must judge it yourself."
            ),
        }
        if turn.mute and videos:
            answer["sound"] = soundtrack.MUTE_SHOWN
        if tracks is not None:
            answer["screen"] = (
                f"The person's Screen in the app now plays this version with its tracks, drawn from v2's record of it "
                f"({tracks} change{'s' if tracks != 1 else ''}), and keeps showing it with no engine running."
            )
        if timelines:
            answer["timeline"] = (
                f"The person's Screen draws the timeline of {', '.join(timelines)} under it: its shots, takes, and sound "
                "lanes, with a playhead. Their next message may say where they were looking."
            )
        pictures = [self.picture_block(shown.picture) for shown in files if shown.picture is not None]
        kinds = [shown.item["kind"] for shown in files]
        counted = ", ".join(f"{kinds.count(one)} {one}{'s' if kinds.count(one) != 1 else ''}" for one in dict.fromkeys(kinds))
        summary = f"Showed {counted}{' as before and after' if compare else ''}: {words}"
        text = json.dumps(answer)
        return Result([*pictures, {"type": "text", "text": text}] if pictures else text, summary[:200])

    def prepared(self, sandbox: str, folder: str, inside: str, kind: str | None, scratch: str, look: bool) -> Shown:
        """One file of a preview, read from the engine: itself, or the lighter copy the engine's ffmpeg encodes of it.

        The engine is asked what the file is (`file_on_engine`, `probed`), and
        the file is shown as it is where a browser shows it and it is light
        (`plays_in_browser`, `Config.preview_original_bytes`). Otherwise the
        engine encodes a copy of its kind (`PREVIEW_ENCODINGS`) outside the
        project's folder, and that is what is read. An engine without ffmpeg
        cannot encode one: there the file is shown as it is, as a plain file
        where a browser would not play it, and its facts say so. Whatever is
        shown has to fit `Config.preview_limit_bytes`; the refusal tells the
        agent to render less, since how much to render is its choice.

        Raises:
            Refused: as `file_on_engine` does; 400 for a file that is not of the kind given, 413 for a
                preview over the limit, 422 where ffmpeg could not encode the copy.
        """
        launcher, config = self.sessions.launcher, self.sessions.config
        name = PurePosixPath(inside).name
        target = shlex.quote(f"./{inside}")
        size, answer = self.file_on_engine(
            sandbox,
            folder,
            inside,
            [
                f"command -v ffmpeg >/dev/null 2>&1 && command -v ffprobe >/dev/null 2>&1 || {{ echo {NO_FFMPEG}; exit 0; }}",
                f"ffprobe -v error -print_format json -show_entries {PROBE_ENTRIES} {target} 2>/dev/null || true",
            ],
            "name the files in it to show",
        )
        probe = probed(answer)
        chosen = kind or media_kind(name)
        plays = plays_in_browser(chosen, name, probe)
        # Whether this engine's ffmpeg reads the file as its kind, and so can measure it and encode a copy
        ffmpeg = probe is not None and bool(media_stream(probe, "audio" if chosen == "audio" else "video"))
        if chosen in MEDIA_KINDS and probe is not None and not ffmpeg and not plays:
            if kind is not None:
                raise Refused(400, f"{inside} is not {'an' if chosen[0] in 'aeiou' else 'a'} {chosen} file, as far as ffprobe reads it.")
            # Named like media, but ffprobe finds none in it and no browser would show it: the file it is
            chosen = "file"
        facts: dict[str, Any] = {"path": inside, "kind": chosen, "size": readable_size(size), **media_facts(chosen, probe or {})}
        item = {"kind": chosen, "name": name, **{key: facts[key] for key in ("seconds", "width", "height") if key in facts}}
        limit = config.preview_limit_bytes
        source = f"{folder}/{inside}"
        stored_as, content_type = name, mimetypes.guess_type(name)[0] or "application/octet-stream"
        heavy = chosen in MEDIA_KINDS and (not plays or size > config.preview_original_bytes)
        if heavy and ffmpeg:
            ending, content_type, encoding, arguments = PREVIEW_ENCODINGS[chosen]
            source = f"{scratch}{ending}"
            command = shlex.join(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-i", f"./{inside}", *arguments, source])
            status, output = launcher.exec(
                sandbox,
                f"cd {shlex.quote(folder)} && mkdir -p {shlex.quote(str(PurePosixPath(scratch).parent))} && {command} 2>&1 "
                f"&& stat -c %s {shlex.quote(source)}",
                EXEC_SECONDS,
            )
            if status != 0:
                raise Refused(422, f"ffmpeg could not encode a preview copy of {inside}: {output.strip()[-500:] or f'status {status}'}")
            size = int(output.strip().splitlines()[-1])
            stored_as = f"{PurePosixPath(name).stem}{ending}"
            facts["shown_as"] = f"{encoding} copy of {readable_size(size)}; the original is untouched"
        elif heavy:
            facts["note"] = (
                ("This engine has no ffmpeg" if probe is None else "This engine's ffmpeg does not read the file")
                + ", so no lighter copy was encoded and nothing was measured: it is shown as it is"
                + ("." if plays else ", as a file to open, since browsers do not play it.")
            )
            if not plays:
                item = {"kind": "file", "name": name}
        if size > limit:
            raise Refused(
                413,
                f"{inside} is {readable_size(size)} as a preview, over the {readable_size(limit)} a preview may be. Render "
                "or export something lighter and preview that: a shorter range, a lower resolution, or a lower bitrate. "
                "The file itself stays where it is.",
            )
        if ffmpeg and (chosen == "audio" or chosen == "video" and media_stream(probe or {}, "audio")):
            bounded = f"timeout -s KILL {LISTEN_SECONDS} " if chosen == "video" else ""
            _, heard = launcher.exec(
                sandbox,
                f"cd {shlex.quote(folder)} && {bounded}ffmpeg -nostdin -hide_banner -nostats -i {target} -map 0:a:0 "
                "-af ebur128=peak=true:framelog=verbose -f null - 2>&1 | grep -E '^ +(I|Peak):'",
                EXEC_SECONDS,
            )
            measured = loudness(heard)
            facts.update(measured)
            if chosen == "video" and measured:
                peak = measured.get("true_peak_dbfs", -math.inf)
                facts["sound"] = reading.sound_said(media_stream(probe or {}, "audio").get("codec_name"), peak)
        try:
            data = launcher.read_file(sandbox, source, limit)
        except ValueError:
            raise Refused(413, f"{inside} grew past the {readable_size(limit)} a preview may be while it was read.") from None
        shown = Shown(item, data, content_type, stored_as, facts)
        if look and ffmpeg and chosen in MEDIA_KINDS:
            picture = f"{scratch}-look.jpg"
            command = shlex.join(
                ["ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-i", f"./{inside}", *look_arguments(chosen, facts.get("seconds", 0)), picture]
            )
            status, output = launcher.exec(
                sandbox,
                f"cd {shlex.quote(folder)} && mkdir -p {shlex.quote(str(PurePosixPath(scratch).parent))} && {command} 2>&1",
                EXEC_SECONDS,
            )
            if status == 0:
                shown.picture = launcher.read_file(sandbox, picture, LOOK_BYTES)
            else:
                facts["look"] = f"No picture could be made of it: {output.strip()[-300:]}"
        elif look:
            facts["look"] = "There is no picture of it to give: " + (
                "it is not an image, a video, or a sound." if chosen == "file" else "this engine's ffmpeg does not read it."
            )
        return shown

    def file_on_engine(self, sandbox: str, folder: str, inside: str, then: list[str], instead: str) -> tuple[int, str]:
        """Hold a path of the project's folder on an engine to being a file there, and run a tool's lines on it.

        One script asks the engine everything: it works from the folder and
        names the file from `./`, so a name that starts with a dash is never
        an option, stops where nothing is at the path (`NO_SUCH_PATH`) or a
        folder is (`NOT_A_FILE`), prints the file's size, and then runs the
        lines of `then`. The two stops are refused in the words `preview` and
        `library_keep` share; `instead` says what to name in place of a
        folder.

        Returns:
            The file's size in bytes, and what `then` printed.

        Raises:
            Refused: 404 for nothing at the path, 400 for a folder.
            RuntimeError: The script stopped otherwise, or printed no size first.
        """
        target = shlex.quote(f"./{inside}")
        script = "\n".join(
            [
                f"cd {shlex.quote(folder)} 2>/dev/null && [ -e {target} ] || exit {NO_SUCH_PATH}",
                f"[ -f {target} ] || exit {NOT_A_FILE}",
                f"stat -c %s {target}",
                *then,
            ]
        )
        status, output = self.sessions.launcher.exec(sandbox, script, EXEC_SECONDS)
        if status == NO_SUCH_PATH:
            raise Refused(404, f"There is no {inside} in the project's folder on this engine. Export or render it there first.")
        if status == NOT_A_FILE:
            raise Refused(400, f"{inside} is a folder; {instead}.")
        if status != 0:
            raise RuntimeError(f"the probe stopped with status {status}: {output[-500:]}")
        first, _, rest = output.partition("\n")
        try:
            return int(first.strip()), rest
        except ValueError:
            raise RuntimeError(f"the engine's probe answered {output[:200]!r}") from None

    # Interactive cards

    def tool_show_ui(
        self,
        turn: Turn,
        title: str,
        components: dict[str, Any] | None = None,
        html: str | None = None,
        submit: str | None = None,
        waits: bool = False,
        media: list[dict[str, Any]] | None = None,
        height: int | None = None,
        instant: bool = False,
        public: bool = False,
        approves: list[str] | None = None,
    ) -> Result:
        """Show an interactive card (`ui`), checked against the catalog before any of its files is read (`genui.py`).

        A card's files are library entries' media, kept where they are in the bucket, and files
        an engine wrote in the project's folder, brought into the bucket the way a preview's are
        (`prepared`), under the project's `previews/` folder. What each file is has to be known to
        check the card, so it is read from the entry or from the file's name first, and an
        engine's files are fetched only once the card is valid: a card that is refused costs no
        upload. The event keeps each file's path, which a reading of the log signs
        (`Sessions.shown_events`). A card that waits ends the turn (`Result.ends_turn`). An
        `instant` card has no lock-in button: the person's choice locks it, and comes back the
        same way. A card with nothing to lock in that shows an engine's video is a delivery, and
        one of a short video is noted as such (`delivered`).

        A card whose lock-in, pressed before anything is touched, sends an answer the page
        accepts (`genui.sendable_as_shown`) carries `decide_seconds` (the operator's dial `decide_seconds`): its
        starting values are the agent's recommendation, and the page locks it in with them once
        that long has passed untouched. A `public` card, one whose answer has something done in
        the person's name that others see, carries none and waits for them, and so does one that
        `approves` entries: what is made for good from a cast follows its approval, which is only
        theirs to give. Those entries are found in the library as it is shown, so a tag no entry
        has is said while the agent can still set it right (`approval.approved_whole`).

        Raises:
            Refused: 400 with what to fix for a card the catalog does not allow, 404 for a tag no
                entry has, 409 for an entry with no file of the kind wanted, 422 for an engine's
                file a browser does not show as the kind the card needs, and as `engine_sandbox`
                and `prepared` do.
        """
        catalog = genui.catalog()
        folder = project_folder(turn.project_id)
        try:
            asked = genui.media_requests(catalog, media or [])
        except genui.Invalid as invalid:
            raise Refused(400, invalid.message) from None
        approved = [row["tag"] for row in self.sessions.assets_by_tags(turn.project, approves or [])]
        # Each file as the event names it; an engine's file has where it comes from in place of a path until it is stored
        files: list[dict[str, Any]] = []
        for request in asked:
            if request.tag is not None:
                files.append(self.library_file(turn, catalog, request))
            else:
                _, sandbox = self.engine_sandbox(turn, request.engine_id or "")
                inside = folder_path(request.path or "", folder)
                named = catalog.kind_of(inside)
                kind = request.kind or (named if named != "file" else media_kind(inside))
                files.append({"name": request.name, "kind": kind, "from": (sandbox, inside)})
        try:
            data, inputs = genui.card(
                catalog, uuid.uuid4().hex[:12], title, components, html, submit, waits, height,
                {file["name"]: file["kind"] for file in files}, instant, list(dict.fromkeys(approved)),
            )
        except genui.Invalid as invalid:
            raise Refused(400, invalid.message) from None
        scratch = f"{PREVIEW_SCRATCH}/{uuid.uuid4().hex[:12]}"
        engines = {file["from"][0] for file in files if "from" in file}
        try:
            for index, file in enumerate(files):
                if "from" not in file:
                    continue
                sandbox, inside = file.pop("from")
                shown = self.prepared(sandbox, folder, inside, file["kind"] if file["kind"] in MEDIA_KINDS else "file", f"{scratch}/{index}", False)
                if file["kind"] in MEDIA_KINDS and shown.item["kind"] != file["kind"]:
                    raise Refused(422, f"{inside} cannot be shown as {genui.article(file['kind'])} in a browser: {shown.facts.get('note', 'it is not one')}")
                if data["submit"] is None and not data.get("instant"):
                    self.delivered(turn, shown.item["kind"], shown.item.get("seconds"))
                    self.note_sound(turn, shown.item["kind"], shown.facts.get("sound"))
                file.update(sounds_of([shown.facts]))
                file["path"] = f"{turn.project['user_id']}/{turn.project_id}/{PREVIEWS}/{uuid.uuid4().hex[:12]}-{safe_name(shown.stored_as)}"
                self.store.upload(LIBRARY_BUCKET, file["path"], shown.data, shown.content_type)
                files[index] = self.sessions.thumbnailed(file, shown.data)
        finally:
            for sandbox in engines:
                self.sessions.launcher.exec(sandbox, f"rm -rf {shlex.quote(scratch)}", EXEC_SECONDS)
        decides = not public and not approved and genui.sendable_as_shown(catalog, data)
        seconds = turn.dial("decide_seconds") if decides else 0
        turn.event("ui", {**data, "media": files, **({"decide_seconds": seconds} if seconds else {})})
        ends = bool(waits)
        # An instant card is locked by the choice itself, any other by its button
        locks = "choose" if data.get("instant") else "lock it in"
        if data["submit"] is None and not data.get("instant"):
            note = "The person sees the card in the conversation. It has no lock-in button, so nothing comes back from it."
        elif ends:
            note = (
                f"The person sees the card in the conversation. Your turn ends here: when they {locks}, their next "
                "message carries what they chose, and you go on from it."
            )
        else:
            note = (
                f"The person sees the card in the conversation and may {locks} whenever they like; what they chose then "
                "arrives in a message of theirs. Go on meanwhile."
            )
        answer = {"shown": data["title"], "ui_id": data["ui_id"], "kind": data["kind"], "files": [file["name"] for file in files], "note": note}
        if turn.mute and data["submit"] is None and any(file["kind"] == "video" for file in files):
            answer["sound"] = soundtrack.MUTE_SHOWN
        if data["kind"] == genui.KINDS[0]:
            answer["answers_with"] = {given: f"{component}: {catalog.components[component]['input']}" for given, component in inputs.items()}
        return Result(json.dumps(answer), f"Showed {data['title']}"[:200], ends_turn=ends)

    def library_file(self, turn: Turn, catalog: genui.UiCatalog, request: genui.MediaRequest) -> dict[str, Any]:
        """A card's or a page's library file in this turn's project (`library_file_of`)."""
        return library_file_of(self.sessions, turn.project, catalog, request)

    def tool_artifact(
        self,
        turn: Turn,
        title: str,
        html: str | None = None,
        path: str | None = None,
        name: str | None = None,
        media: list[dict[str, Any]] | None = None,
    ) -> Result:
        """Publish a page the person opens beside the chat (`artifact`), as `published_page` publishes one, and say so.

        The page is given one way: as text in `html`, or as a file of the
        project's folder on the workspace in `path` (`page_on_workspace`).
        How the agent changes it later follows from which: a page from a file
        is changed in the file and published from it again, so what is
        published stays the file that was built and tested.

        Raises:
            Refused: 400 for both or neither of `html` and `path`, and as `page_on_workspace` and
                `published_page` do.
        """
        if (html is None) == (path is None):
            raise Refused(
                400,
                "Give the page one way: html with its whole text, or path to the file a build wrote in the project's "
                "folder on your workspace.",
            )
        page = html if path is None else self.page_on_workspace(turn, path)
        title, name, tag, created, link = self.published_page(turn, title, page, name, media)
        change = (
            "read it back with library_read and publish it again with this name"
            if path is None
            else "change the file and publish it again with this name and path"
        )
        answer = {
            "published" if created else "updated": title,
            "name": name,
            "tag": tag,
            "note": "The person sees a card for it in the conversation, and it opens beside the chat. Say in a line what "
            f"it is; do not paste the page's code into your reply. To change it, {change}; with no name, a new "
            "artifact is published.",
            **public_words(link),
        }
        return Result(json.dumps(answer), f"{'Published' if created else 'Updated'} {title}"[:200])

    def page_on_workspace(self, turn: Turn, path: str) -> str:
        """The text of a page a build wrote in the project's folder on the workspace, read as it is, for `artifact`.

        The path is bounded to the folder (`folder_path`) before the
        workspace is reached, and the workspace is asked what is at it as
        `library_keep` asks an engine (`file_on_engine`), so a path outside
        the folder, the folder itself, a folder, a missing file, or a file
        over `ARTIFACT_BYTES` is refused before a byte moves. The file is
        then read whole, up to that limit, and taken as UTF-8 text, which
        `published_page` stores as the same bytes.

        Raises:
            Refused: as `folder_path`, `engine_sandbox`, and `file_on_engine` do; 400 for the folder
                itself, an empty file, or one that is not UTF-8 text, 413 for a file over the limit.
        """
        folder = project_folder(turn.project_id)
        inside = folder_path(path, folder)
        if not inside:
            raise Refused(400, "Name the page's file inside the project's folder, like dist/index.html, not the folder itself.")
        _, sandbox = self.engine_sandbox(turn, WORKSPACE_ID)
        size, _ = self.file_on_engine(sandbox, folder, inside, [], "name the page's HTML file in it")
        lighter = (
            "Make it lighter: show pictures as library files through media, not as data: addresses, or load a library "
            "from a host. The file stays where it is, and library_keep keeps it for the person to download."
        )
        if size > ARTIFACT_BYTES:
            raise Refused(413, f"{inside} is {readable_size(size)}, over the {readable_size(ARTIFACT_BYTES)} an artifact may be. {lighter}")
        try:
            data = self.sessions.launcher.read_file(sandbox, f"{folder}/{inside}", ARTIFACT_BYTES)
        except ValueError:
            raise Refused(413, f"{inside} grew past the {readable_size(ARTIFACT_BYTES)} an artifact may be while it was read. {lighter}") from None
        try:
            text = data.decode()
        except UnicodeDecodeError:
            raise Refused(400, f"{inside} is not UTF-8 text. Publish the page's HTML file, saved as UTF-8.") from None
        if not text.strip():
            raise Refused(400, f"{inside} is empty. Build the page again, and publish it once it is written.")
        return text

    def published_page(
        self, turn: Turn, title: str, html: str, name: str | None, media: list[dict[str, Any]] | None
    ) -> tuple[str, str, str, bool, str | None]:
        """Publish a page the person opens beside the chat as the newest file of its library entry: its title, name, tag, whether it is new, and its public link.

        The link is nothing while the page is private, as a new one is; only the
        owner makes a page public (`Sessions.share_page`), and a public one shows
        each version published here to anyone who has its link.

        An artifact is the entry of the section `ARTIFACTS` tagged with its
        name, marked as one in its metadata (`ARTIFACT_MARK`), so the library's
        own tools list it and read it back, and the person's Library panel
        shows and downloads it, with nothing kept anywhere else. Publishing a
        name again stores the page as that entry's newest file and retitles
        the entry, and one whose tag the person changed since is found by the
        name itself (`Sessions.named_artifact`) and keeps the person's tag, so
        a page stays one entry and its public link its newest version. A name
        left out is made from the title and then made free of every entry's
        tag and every page's name by `-2`, `-3`, and so on, within
        `ARTIFACT_NAME_CHARACTERS`: titles slug alike ("Launch page",
        "Launch Page!"), and every title without ASCII letters slugs to
        `page`, so a derived name that updated would silently replace a
        different page. Leaving the name out always publishes a new artifact;
        updating takes the name. The earlier files stay, so an earlier card in the
        conversation still opens what it showed. Everything that can be
        refused is checked before anything is written: the name, the title,
        the page and its size, and each `media` file, which is a library
        entry's as a card's is (`library_file`) and which every
        `moody-media://<name>` address in the page has to be one of. The
        `artifact` event keeps the page's path and its files' paths, which a
        reading of the log signs (`Sessions.shown_events`); a `library` event
        puts the entry, as changed, in the person's Library panel.

        Raises:
            Refused: 400 for a name that is no name, an empty title or page, a `media` that is not a list
                of library entries, or a page that names a file `media` does not give; 404 for a tag no
                entry has; 409 for a name given that another kind of entry's tag has, or an entry with no file of the kind
                wanted; 413 for a page over `ARTIFACT_BYTES`.
        """
        title = " ".join(title.split())[: genui.catalog().limits["title_chars"]]
        if not title:
            raise Refused(400, "Give the artifact a title: a few words that say what the page is.")
        if not html.strip():
            raise Refused(400, "html is empty. Give the whole page, or a fragment of one.")
        page = html.encode()
        if len(page) > ARTIFACT_BYTES:
            raise Refused(
                413,
                f"The page is {readable_size(len(page))}, over the {readable_size(ARTIFACT_BYTES)} an artifact may be. Make it "
                "lighter: show pictures as library files through media, not as data: addresses, or load a library from a host.",
            )
        derived = name is None
        if name is None:
            plain = unicodedata.normalize("NFKD", title).encode("ascii", "ignore").decode().lower()
            name = re.sub(r"[^a-z0-9]+", "-", plain)[:ARTIFACT_NAME_CHARACTERS].strip("-") or "page"
        if len(name) > ARTIFACT_NAME_CHARACTERS or not ARTIFACT_NAME.fullmatch(name):
            raise Refused(
                400,
                f"name is lowercase letters, digits, and hyphens, up to {ARTIFACT_NAME_CHARACTERS}, like launch-page; "
                f"{json.dumps(name)} is not one.",
            )
        catalog = genui.catalog()
        try:
            asked = genui.media_requests(catalog, media or [])
        except genui.Invalid as invalid:
            raise Refused(400, "The artifact was not published. Fix this and publish it again:\n" + "\n".join(f"- {one}" for one in invalid.problems)) from None
        if any(request.tag is None for request in asked):
            raise Refused(400, 'media takes library files, each by its entry\'s tag: {"name": "hero", "tag": "@mara"}. Keep an engine\'s file in the library first (library_keep).')
        given = {request.name for request in asked}
        missing = sorted({found for found in genui.MEDIA_REFERENCE.findall(html) if found not in given})
        if missing:
            listed = ", ".join(f"moody-media://{found}" for found in missing)
            raise Refused(
                400,
                f"The page uses {listed}, which media does not give. Add each to media by its library tag, like "
                f'{{"name": "{missing[0]}", "tag": "@..."}}, or take it out of the page.',
            )
        files = [self.library_file(turn, catalog, request) for request in asked]
        entries = {row["tag"]: row for row in self.sessions.project_assets(turn.project)}
        stem, count = name, 1
        while (held := entries.get(f"@{name}") or self.sessions.named_artifact(turn.project["id"], name)) and derived:
            count += 1
            suffix = f"-{count}"
            name = stem[: ARTIFACT_NAME_CHARACTERS - len(suffix)].rstrip("-") + suffix
        if f"@{name}" in entries and not held["metadata"].get(ARTIFACT_MARK):
            raise Refused(409, f"@{name} is another library entry's tag, not an artifact's. Publish under another name.")
        tag = held["tag"] if held and held["tag"] else f"@{name}"
        if held:
            changes = {"section": ARTIFACTS, "name": title, "tag": tag, "metadata": {**held["metadata"], ARTIFACT_MARK: True}}
            row = self.sessions.change_asset(turn.project, held, changes)
        else:
            row = self.sessions.new_asset(turn.project, ARTIFACTS, title, tag, "", {ARTIFACT_MARK: True})
        row = self.sessions.store_media(turn.project, row, page, "text/html", f"{name}.html")
        turn.event("library", {"asset": self.sessions.kept_asset(row)})
        turn.event("artifact", {"name": name, "title": title, "path": row["media"][0]["path"], "tag": tag, "media": files})
        return title, name, tag, held is None, self.sessions.page_sharing(row.get("page_share"))["url"]

    def keeping_in(self, turn: Turn, save_to: dict[str, Any]) -> dict[str, Any] | None:
        """The entry `library_keep` keeps a file in, as far as it is known before the file is read.

        That is the existing entry `save_to` names, or nothing where it asks
        for a new one, which is made only once the file is in hand (`kept`),
        so a call that reads nothing leaves the library as it was. A new entry
        has to have a tag: a tag is how `engine_import` names an entry, and
        bringing the file into another app is what keeping it is for.

        Raises:
            Refused: 400 for a new entry without a tag, and as `saved_entry` does.
        """
        found = self.saved_entry(turn, save_to)
        if found is None and not normal_tag(save_to.get("tag")):
            raise Refused(
                400, "A new entry needs a tag, which is how engine_import names it: give save_to a tag beside its section and name."
            )
        return found

    def kept(
        self, turn: Turn, inside: str, data: bytes, save_to: dict[str, Any], entry: dict[str, Any] | None, asked: bool = False
    ) -> Result:
        """Store a file an engine made as the newest media of an entry, and tell the model and the page what was kept.

        This is where a file read from a machine and one read through the
        person's page meet. The file is named by its own name and typed by its
        ending, as a preview's file is, and the library calls it by that type
        (`service.media_kind`). `entry` is what `keeping_in` found; where it
        is none, the entry `save_to` describes is made now. The `library`
        event puts the entry, as changed, on the person's page, as
        `library_upsert`'s does. Most of what is kept is kept for the work,
        and a download the person never asked for reads as something they have
        to deal with, so only a file they asked for (`asked`) is handed over:
        the event then carries `asked: true`, by which the page draws a file
        it does not play or show with its download, as the turn's answer
        (`delivered`). Without it the event has no such key.

        Raises:
            Refused: 400 for an empty file, which an export that has not finished leaves.
        """
        if not data:
            raise Refused(400, f"{inside} is empty. Export it again, and keep it once it is written.")
        name = PurePosixPath(inside).name
        content_type = mimetypes.guess_type(name)[0] or "application/octet-stream"
        facts = reading.facts(data, name, content_type, typed_kind(content_type))
        row = self.sessions.store_media(turn.project, self.written_entry(turn, save_to, entry), data, content_type, name, facts)
        turn.event("library", {"asset": self.sessions.kept_asset(row), **({"asked": True} if asked else {})})
        item = row["media"][0]
        self.note_sound(turn, item["kind"], facts.get("sound"))
        if asked:
            self.delivered(turn, item["kind"], None)
        size = readable_size(len(data))
        answer = {
            "tag": row["tag"],
            "section": row["section"],
            "name": row["name"],
            "kept": {"name": item["name"], "kind": item["kind"], "size": size, **sounds_of([item])},
            "note": "It is the entry's newest media now, and the person sees it in the library"
            + (", and in the chat with its download" if asked and item["kind"] == "file" else "")
            + ". engine_import brings it into any app by the entry's tag, one in the person's browser included.",
            **({"sound": soundtrack.MUTE_SHOWN} if turn.mute and item["kind"] == "video" else {}),
        }
        return Result(json.dumps(answer), f"Kept {item['name']} in {row['tag']} ({row['section']}), {size}"[:200])

    def tool_video_frame(
        self,
        turn: Turn,
        save_to: dict[str, Any],
        tag: str | None = None,
        name: str | None = None,
        engine_id: str | None = None,
        path: str | None = None,
        at: Any = frames.ENDS[0],
    ) -> Result:
        """Keep one frame of a video, at its full size, as the newest image of a library entry (`video_frame`).

        Which frame is `frames.take`'s to choose: the last or the first that
        shows the picture, past a fade and black, or the one at a time. The
        frame and the entry are held to being ones before the video is read
        (`frame_place`, `keeping_in`), and the video is read as `library_look`
        reads an entry's file or `library_keep` an engine's (`video_source`).
        The model is handed the small picture `look` hands it of the frame,
        after a line that says which second it is, and the facts after it;
        the person sees the entry change in the library, as `library_keep`
        shows it. It spends nothing, so it is no spending tool and asks no
        one. The kept picture is marked as a video's frame
        (`takes.CONTINUATION_MARK`: which video and which second), which is
        what lets a cinematic take name it as the frame it continues from
        where a storyboard panel is refused (`takes.cinematic_refusal`).

        Raises:
            Refused: as `frame_place`, `keeping_in`, and `video_source` do; 422 for a video no frame
                can be taken of (black throughout, too short, not a video), in `frames.NoFrame`'s
                words; 503 where this machine cannot read one now.
        """
        place = frame_place(at)
        entry = self.keeping_in(turn, save_to)
        data, label, source = self.video_source(turn, tag, name, engine_id, path)
        try:
            frame = frames.take(data, place)
        except frames.NoFrame as reason:
            raise Refused(422, f"{label}: {reason}") from None
        except frames.Unavailable as reason:
            raise Refused(503, f"No frame can be taken on the machine this turn runs on now: {reason}.") from None
        stem = re.sub(r"[^a-z0-9]+", "-", PurePosixPath(source).stem.lower()).strip("-")[:60] or "video"
        filename = f"{stem}-{frame.seconds:.2f}s.png"
        mark = {takes_module.CONTINUATION_MARK: {"of": label, "seconds": frame.seconds}}
        row = self.sessions.store_media(turn.project, self.written_entry(turn, save_to, entry), frame.picture, "image/png", filename, mark)
        turn.event("library", {"asset": self.sessions.kept_asset(row)})
        of = f" of {frame.length:.2f} s" if frame.length else ""
        answer = {
            "seconds": frame.seconds,
            "why": frame.why,
            "tag": row["tag"],
            "section": row["section"],
            "kept": {"name": row["media"][0]["name"], "kind": "image", "size": readable_size(len(frame.picture))},
            "note": "The picture above is the frame, made small for you; the entry keeps it at the video's full size as its "
            "newest image. Give the entry's tag in references to continue from it.",
        }
        return Result(
            [
                {"type": "text", "text": f"{label}, the frame at {frame.seconds:.2f} s{of}: {frame.why}"},
                self.picture_block(frame.look),
                {"type": "text", "text": json.dumps(answer)},
            ],
            f"Took the frame at {frame.seconds:.2f} s into {row['tag'] or row['name']}"[:200],
        )

    def video_source(
        self, turn: Turn, tag: str | None, name: str | None, engine_id: str | None, path: str | None
    ) -> tuple[bytes, str, str]:
        """The video a `video_frame` call names, a label that says which, and its file's name: an entry's, or an engine's.

        An entry's is its newest video, or the one of its videos `name`
        names, fetched as `library_look` fetches one. An engine's is a file
        of the project's folder on a running machine, or the workspace, held
        to being one as `library_keep` holds it (`file_on_engine`) before it
        is read. Either is read up to `LOOK_SOURCE_BYTES`, what the worker
        reads to make any picture of.

        Raises:
            Refused: 400 for both forms or neither, or a path outside the folder; 404 for a tag no
                entry has or a file that is not there; 409 for an entry with no such video; 413 for
                a file over the limit; and as `engine_sandbox` does.
        """
        if tag and (engine_id or path):
            raise Refused(400, "Name the video by its library tag, or by engine_id and path, not both.")
        if tag:
            (row,) = self.sessions.assets_by_tags(turn.project, [tag])
            videos = [item for item in row["media"] if item["kind"] == "video"]
            chosen = next((item for item in videos if item["name"] == name), None) if name else (videos or [None])[0]
            if chosen is None:
                held = ", ".join(item["name"] for item in videos)
                raise Refused(409, f"{row['tag']} has no video {name}; its videos are {held}." if name and held else
                              f"{row['tag']} has no video to take a frame of.")
            label = f"{row['tag']}: {chosen['name']}"
            try:
                return self.store.download(LIBRARY_BUCKET, chosen["path"], LOOK_SOURCE_BYTES), label, chosen["name"]
            except ValueError:
                raise Refused(413, f"{label} is larger than the {readable_size(LOOK_SOURCE_BYTES)} a frame is taken of here.") from None
        if not (engine_id and path):
            raise Refused(400, "Name the video by its library tag, or by engine_id and path in the project's folder.")
        _, sandbox = self.engine_sandbox(turn, engine_id)
        folder = project_folder(turn.project_id)
        inside = folder_path(path, folder)
        if not inside:
            raise Refused(400, "Name a video inside the project's folder, not the folder itself.")
        size, _ = self.file_on_engine(sandbox, folder, inside, [], "name the video in it")
        too_large = f"{inside} is larger than the {readable_size(LOOK_SOURCE_BYTES)} a frame is taken of here."
        if size > LOOK_SOURCE_BYTES:
            raise Refused(413, too_large)
        try:
            return self.sessions.launcher.read_file(sandbox, f"{folder}/{inside}", LOOK_SOURCE_BYTES), inside, inside
        except ValueError:
            raise Refused(413, too_large) from None
