# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The tools that start, list, and drive engines and the workspace.

The agent drives every engine through the same tools. `engine_call` reaches
the command channel of whichever app the engine runs, found by the app's id
on the launcher (`Launcher.engine_call`), so a new app with a channel needs no
tool of its own; an engine without one is driven through `engine_exec` and its
screen. Work passes between engines as files in the project's folder, which
`engine_files` lists as an engine sees it. Each running engine sees that
folder as it was when it started, so what one writes reaches another that is
already running through `engine_send`, which carries the file or folder from
one machine into the other's folder; an engine started afterwards finds it
there by itself, since every machine's writes are committed to the Volume
within seconds. Work also passes through the library, which every app takes
media in from: `library_keep` keeps a file an engine made as the newest media
of an entry, the reverse of `engine_import`, which then brings it into any
app. That is how a file reaches an engine in the person's browser, which has
no folder for `engine_send` to fill, and how an export is kept with the
project. The turn's worker holds the file whole while it stores it, so what
it keeps is bounded (`Config.library_file_limit_bytes`); a larger file stays
where it is, and `engine_send` carries it between machines.

The agent's own commands run on its workspace (`workspace`, and the engine id
`"workspace"` that every tool taking an engine accepts): a machine of the
project's own, opened in the same folder, that no person sees or starts, and
which none of the apps is started for. Its minutes are charged to the account
at its tier's price, as every machine's are, so an account out of credits is
refused a new one, which the tool that asked is told as every spend refused at
a balance of nothing is (`OUT_OF_CREDITS_CALL`). A tool that names it waits
for it to run (`Agent.running_workspace`), starting it where none is open
(`Sessions.workspace`, which the database keeps to one per project however
many ask at once); nothing of it reaches the project's log as an engine, and
the end of a turn does not raise it as open.
"""

from __future__ import annotations

import base64
import json
import shlex
import time
from datetime import datetime, timezone
from pathlib import PurePosixPath
from typing import TYPE_CHECKING

import free
import browser
from proving import changes_sound
from looking import LOOK_BYTES, NoPicture, picture_of
from service import DESKTOP, GAME_VIEW, OPEN, PICTURE_BOARD, UNREAL_VIEW, WORKSPACE as WORKSPACE_ID, Refused, safe_name
from agent_base import (
    NO_MACHINE, NO_SUCH_PATH, OUTPUT_LIMIT, PICTURE_SIGNATURES, UNREAL_MCP_CLOSED, Result, Shown, TurnStopped, editor_note, folder_path, project_folder, readable_size, without_encoded_files,
)
from agent_tools import EXEC_SECONDS

if TYPE_CHECKING:
    from typing import Any
    from agent_base import Turn

ENGINE_START_SECONDS = 300
ENGINE_POLL_SECONDS = 3
# The status Modal's `ContainerProcess.wait` gives a command its `timeout` cut off (it raises no error there)
CUT_OFF_STATUS = -1
# How often a tool waiting for the project's workspace to come up looks again
WORKSPACE_POLL_SECONDS = 2
# What a tool that shows or drives an engine for the person answers for the workspace, which is the agent's alone
ONLY_YOURS = (
    "Your workspace is yours alone: nothing of it is shown to the person, it has no command channel, and it stops "
    "itself when unused. Run commands there with the workspace tool, and use an engine for what the person sees."
)
# How long `engine_stop` waits for a machine to keep its apps' work and end (stop_session gives it 120 s), and how
# often it looks
STOP_WAIT_SECONDS = 150
STOP_POLL_SECONDS = 2.0
# How long the editor's view of its level may take: an idle editor renders it in a few seconds, and one that takes
# longer is busy on its game thread (building textures, a long script), so waiting more only holds the call
VIEW_SECONDS = 15
# What an Unreal machine's report calls an editor that is not there, where its desktop is all a look can see
NO_EDITOR = ("not_open", "ended")
# The Unreal Editor's tool that renders its active camera offscreen, and its input: the lit view, at the stream's shape
EDITOR_VIEW_TOOL = "SceneCaptureToolset.SceneCaptureToolset.CaptureActiveEditorView"
EDITOR_VIEW = {"mode": "Lit", "options": {"width": 1280, "height": 720}}
# Entries engine_files gives of one folder
FILES_LIMIT = 500
# One line per entry: its type, size in bytes, modification time in seconds, and name
FILES_FORMAT = r"%y\t%s\t%T@\t%f\n"


def listed_file(line: str) -> dict[str, Any] | None:
    """One entry of an engine's listing (`FILES_FORMAT`) as `engine_files` gives it, or nothing for another line.

    A folder has no size of its own worth giving, and anything that is neither
    a file nor a folder (a link, a socket) is `other`.
    """
    parts = line.split("\t", 3)
    if len(parts) != 4 or not parts[3]:
        return None
    kind, size, seconds, name = parts
    try:
        modified = datetime.fromtimestamp(float(seconds), timezone.utc).isoformat(timespec="seconds")
        entry = {"name": name, "kind": {"f": "file", "d": "folder"}.get(kind, "other"), "size": int(size)}
    except (ValueError, OverflowError):
        return None
    if entry["kind"] == "folder":
        del entry["size"]
    return {**entry, "modified": modified}


def shell_answer(status: int, output: str, seconds: int, took: float) -> Result:
    """What a shell command gives back, on an engine or the workspace: its status and its output's last `OUTPUT_LIMIT` characters.

    A command still running at its limit of `seconds` comes back with
    `CUT_OFF_STATUS`, so its answer says what happened rather than leaving a
    bare number to be guessed at: the command was stopped there, and what it
    started in the background may still run. Modal gives that status also to
    a command whose shell ended without one (killed, for one), so it means
    the limit only where the call took (`took`, in seconds) the whole limit;
    one that came back sooner says it ended without a status.
    """
    shown = output if len(output) <= OUTPUT_LIMIT else f"[the first {len(output) - OUTPUT_LIMIT} characters left out]\n{output[-OUTPUT_LIMIT:]}"
    limit = f"{seconds // 60}-minute" if seconds % 60 == 0 else f"{seconds}-second"
    if status == CUT_OFF_STATUS and took < seconds:
        told = (
            f"The command ended without an exit status after {round(took)} s, before its {limit} limit (its own shell "
            "was ended, for one)."
        )
        return Result(f"{told}\n{shown}", "Ended without an exit status", ok=False)
    if status == CUT_OFF_STATUS:
        told = (
            f"Cut off: the command was still running at its {limit} limit and was stopped there. What it started may "
            "still be running on the machine: check before running it again. Run long work as a job "
            "(selkies-modal-job start NAME -- COMMAND)."
        )
        return Result(f"{told}\n{shown}", f"Stopped at the {limit} limit", ok=False)
    return Result(f"exit status {status}\n{shown}", f"Exit status {status}", ok=status == 0)


class EngineTools:
    """The project's engines and its workspace: started, listed, driven, and handed files."""

    def open_engines(self, turn: Turn) -> list[str]:
        """The project's engines on machines that are open now, each as a line for the model.

        An engine in the person's browser is not among them: it costs nothing to leave open. Nor is
        one this turn already asked to stop, which is keeping its work on its way out.
        """
        return [
            f"- {engine['id']}: {self.app_name(engine['app'])}, {engine['status']}"
            for engine in self.sessions.engines(turn.user, turn.project_id)
            if engine["status"] in OPEN and engine["id"] not in turn.stopping
        ]

    @staticmethod
    def channel_command(method: str, params: Any) -> str:
        """What a call of an app's command channel runs, by name: the command `engine.execute` is given, else the method.

        Nearly every call an app's skill makes is `engine.execute`, the method that runs any of the
        app's commands by its id (`params.command`), so the method alone names a dozen different
        edits alike; the command is what tells the person one call from the next.
        """
        command = params.get("command") if method == "engine.execute" and isinstance(params, dict) else None
        return command if isinstance(command, str) and command else method

    # Engines

    def app_name(self, app: str) -> str:
        return self.sessions.catalog.apps.get(app, {}).get("name", app)

    def engine_sandbox(self, turn: Turn, engine_id: str) -> tuple[dict[str, Any], str]:
        """One of the project's engines and its Sandbox, or the project's workspace and its Sandbox.

        An engine in the person's browser has no Sandbox. A call that names one is parted from
        this before it gets here (`serving`), so the one that does is named inside another input
        (a file of an interactive card), and is told the same. `WORKSPACE_ID` names the agent's own
        workspace, which every tool that comes here reaches, started and waited for where it
        does not run yet (`running_workspace`).

        Raises:
            Refused: 404 for an engine that is not this project's, 409 for one that is not running or
                that runs in the person's browser, and as `running_workspace` does.
        """
        if engine_id == WORKSPACE_ID:
            row = self.running_workspace(turn)
            return row, row["sandbox_id"]
        if browser.app_of(engine_id) is not None:
            raise Refused(409, NO_MACHINE)
        row = self.sessions.project_engine(turn.user, turn.project_id, engine_id)
        if row["status"] != "running":
            raise Refused(409, f"That engine is {row['status']}, not running.")
        return row, row["sandbox_id"]

    def running_workspace(self, turn: Turn) -> dict[str, Any]:
        """The project's workspace once it runs, started where none is open and waited for (`Sessions.workspace`).

        The wait lasts at most `Config.workspace_start_seconds` and ends with the turn. It reads the
        session it is waiting on by its id, so a start that fails is told as failed rather than asked
        for again behind the agent's back. Nothing of it reaches the project's log: the person never
        sees the workspace come or go.

        Raises:
            Refused: 409 where the account has open all the workspaces it may, 402 (`OUT_OF_CREDITS_CALL`) where
                its credits do not pay a minute of a new one, 503 where it is still waiting for room or starting
                when the wait ends, 502 where it did not start.
            TurnStopped: The person stopped the turn while it waited.
        """
        sessions = self.sessions
        row = sessions.workspace(turn.user, turn.project_id)
        deadline = time.monotonic() + sessions.config.workspace_start_seconds
        while row["status"] in ("queued", "starting"):
            if not turn.alive():
                raise TurnStopped()
            if time.monotonic() > deadline:
                waiting = "waiting for room" if row["status"] == "queued" else "still starting"
                raise Refused(503, f"Your workspace is {waiting}; try again in a minute, or go on with what needs none.")
            time.sleep(WORKSPACE_POLL_SECONDS)
            row = sessions.workspace_row(turn.user, row["id"])
        if row["status"] != "running":
            raise Refused(502, f"Your workspace did not start ({row.get('end_reason') or row['status']}); try again.")
        return row

    def tool_workspace(self, turn: Turn, command: str, seconds: int | None = None) -> Result:
        """Run a command of the agent's own on the project's workspace, from the project's folder.

        The workspace is started and waited for where it does not run yet (`running_workspace`). The
        command runs as its user in its environment (`Launcher.exec`), which carries the relay's address
        and proxy, so `treg` and the connected services answer there as on any engine, for at most
        `seconds`, bounded by `Config.workspace_command_seconds`. What it does is told to the page in the
        agent's own words, its `description`, which is the call's title (`title`).
        """
        row = self.running_workspace(turn)
        folder = shlex.quote(project_folder(turn.project_id))
        allowed = turn.within(max(1, min(int(seconds or EXEC_SECONDS), self.sessions.config.workspace_command_seconds)))
        return self.shell(turn, row["sandbox_id"], f"mkdir -p {folder} && cd {folder} || exit 1\n{command}", allowed)

    def started_engine(self, turn: Turn, app: str, tier: str) -> dict[str, Any]:
        """Start an engine for the project and wait, at most `ENGINE_START_SECONDS`, while it is starting; returns it as it then stands.

        The one way an agent's call starts a machine: `Sessions.start_engine`
        holds the plan and credit gates (a 402 `PlanNeeded`, or a balance of
        nothing), so `engine_start` and `unreal_new` refuse alike. The page
        is told of the engine as it starts and again once its status moves.

        Raises:
            Refused: as `Sessions.start` does.
            TurnStopped: for a turn the person stopped while it waited.
        """
        engine = self.sessions.start_engine(turn.user, turn.project_id, app, tier, "auto")
        turn.event("engine", {"engine": engine})
        return self.awaited_engine(turn, engine)

    def awaited_engine(self, turn: Turn, engine: dict[str, Any]) -> dict[str, Any]:
        """An engine that is starting, waited for at most `ENGINE_START_SECONDS`, with the page told once its status moves.

        Raises:
            TurnStopped: for a turn the person stopped while it waited.
        """
        deadline = time.monotonic() + ENGINE_START_SECONDS
        while engine["status"] == "starting":
            engine = self.sessions.public(self.sessions.owned(turn.user, engine["id"]))
            if engine["status"] != "starting":
                turn.event("engine", {"engine": engine})
            elif time.monotonic() > deadline:
                break
            elif not turn.alive():
                raise TurnStopped()
            else:
                time.sleep(ENGINE_POLL_SECONDS)
        return engine

    def tool_engine_start(self, turn: Turn, app: str, tier: str | None = None) -> Result:
        if tier is None:
            # The machine the app starts on unless one is named (`Catalog.app_tiers`): the agent chooses a dearer one
            # only by naming it
            fitting = self.sessions.catalog.app_tiers(app, self.sessions.config.tiers)
            if not fitting:
                raise Refused(409, f"No machine here runs {self.app_name(app)}.")
            tier = fitting[0]
            taste = self.sessions.catalog.free
            if app in taste.engine_minutes and taste.engine_tier in fitting and free.held(self.sessions, turn.user.id):
                tier = taste.engine_tier
        engine = self.started_engine(turn, app, tier)
        name = self.app_name(app)
        notes = {
            "running": "It runs, and the person can watch it in the Screen panel.",
            "queued": "Every machine is in use, so it waits in a queue; check engines.list in a while.",
            "starting": "It is still starting; check engines.list in a while.",
        }
        reason = engine.get("end_reason") or ""
        answer = {**engine, "note": notes.get(engine["status"], f"It did not start: {reason}")}
        if engine["status"] == "running":
            answer["ready"] = self.started_ready(turn, engine, name)
        return Result(
            json.dumps(answer),
            f"{name} is {engine['status']}" + (f": {reason}" if engine["status"] == "failed" else ""),
            ok=engine["status"] in ("running", "queued", "starting"),
        )

    def started_ready(self, turn: Turn, engine: dict[str, Any], name: str) -> str:
        """What a machine that just started has ready, as it reports it: for Unreal, what its editor is opening and when it answers.

        Every app but Unreal is up on the project folder once its machine
        runs, since the machine counts as running only once its desktop
        streams. Unreal's editor opens after that, on what the last session
        left open or on what `unreal_open` names, so its machine is asked what
        it is doing (`editor_state`), and the answer says so plainly, with
        whether anything must be done first; an answer the machine did not
        give is not guessed at.
        """
        if engine["app"] != "unreal":
            return f"{name} is up on the project folder; its tools work now."
        editor = self.editor_state(self.sessions.owned(turn.user, engine["id"])["sandbox_id"])
        if editor is None:
            return "The machine did not say what its Unreal Editor is doing; unreal_project.list lists the projects, and unreal_project.open opens one."
        return editor_note(editor)

    def tool_engine_list(self, turn: Turn) -> Result:
        engines = [
            {
                **{key: engine[key] for key in ("id", "app", "tier", "status", "started_at", "queue_position")},
                "command_channel": self.sessions.launcher.has_channel(engine["app"]),
            }
            for engine in self.sessions.engines(turn.user, turn.project_id)
            if engine["status"] in OPEN
        ]
        engines += [
            {
                "id": browser.engine_id(app), "app": app, "tier": browser.TIER, "status": "running",
                "started_at": said["created_at"], "queue_position": None, "command_channel": True,
            }
            for app, said in self.page(turn).ready(self.sessions.catalog.tab_apps).items()
        ]
        running = sum(engine["status"] == "running" for engine in engines)
        elsewhere = self.sessions.open_machines(turn.user, outside=turn.project_id)
        engines += [
            {"id": machine["id"], "app": machine["app"], "tier": machine["tier"], "status": machine["status"],
             "started_at": machine["since"], "elsewhere": machine["project"] or "another project"}
            for machine in elsewhere
        ]
        said = f"{running} running" if running or len(engines) > len(elsewhere) else "No engines open"
        return Result(json.dumps(engines), said + (f", {len(elsewhere)} open in another project" if elsewhere else ""))

    def tool_engine_stop(self, turn: Turn, engine_id: str) -> Result:
        """Stop one of the project's engines, and answer once it has stopped.

        A running engine's stop is a job: its machine first has every app keep its work, which can take
        a couple of minutes for a large Unreal project, and only then ends. The answer waits for that
        (`ended`), so what the agent tells the person is so: a stop that answered with the engine still
        running had the agent say it was stopped and then, told at the turn's end that it was open,
        stop it again. Past the wait, the answer says it is still stopping, and the end of the turn does
        not raise it again (`Turn.stopping`).
        """
        if engine_id == WORKSPACE_ID:
            raise Refused(409, ONLY_YOURS)
        self.sessions.project_engine(turn.user, turn.project_id, engine_id)
        self.sessions.stop(turn.user, engine_id)
        turn.stopping.add(engine_id)
        engine = self.sessions.public(self.ended(turn, engine_id))
        turn.event("engine", {"engine": engine})
        name = self.app_name(engine["app"])
        if engine["status"] in OPEN:
            engine["note"] = "It is keeping its apps' work and stopping; it need not be stopped again."
            return Result(json.dumps(engine), f"Stopping {name}")
        return Result(json.dumps(engine), f"Stopped {name}")

    def ended(self, turn: Turn, engine_id: str) -> dict[str, Any]:
        """An engine's row once its stop has ended it, or as it stands when `STOP_WAIT_SECONDS` pass or the turn is stopped."""
        deadline = time.monotonic() + STOP_WAIT_SECONDS
        row = self.sessions.owned(turn.user, engine_id)
        while row["status"] in OPEN and time.monotonic() < deadline and not turn.stopped.is_set():
            time.sleep(STOP_POLL_SECONDS)
            row = self.sessions.owned(turn.user, engine_id)
        return row

    def tool_engine_screenshot(self, turn: Turn, engine_id: str, caption: str | None = None) -> Result:
        """Look at what a running engine shows now, and show the person an Unreal level view the agent captions.

        A picture for the person is a picture of the work, never the
        program's window: an Unreal engine with no editor picture
        (`PICTURE_BOARD`) has none to give, and its desktop goes to the model
        alone with a word on what does show the work; an Unreal engine's editor renders its camera
        offscreen with no interface in it (`editor_view`), which is shown as
        a step under the agent's `caption`, a line saying what it shows. A
        machine's desktop is the program's window, handed to the model
        alone. An editor that is there but gives no view (busy, or still
        opening) gives no picture at all: its desktop shows nothing of the
        work, so it stands in only where no editor is open, beside the
        machine's report on the editor (`editor_note`), which names a crash.
        An editor that answered that its capture failed (no level viewport,
        a game playing) gives none either, and the agent is told its error
        rather than that it is busy.

        Raises:
            Refused: 409 for the agent's workspace, which no one sees, and as `engine_sandbox` does.
        """
        if engine_id == WORKSPACE_ID:
            raise Refused(409, ONLY_YOURS)
        row, sandbox = self.engine_sandbox(turn, engine_id)
        name = self.app_name(row["app"])
        caption = (caption or "").strip() or None
        said = ""
        if row["app"] == "unreal" and self.sessions.catalog.unreal_picture(row["tier"]) == PICTURE_BOARD:
            said = (
                "This Unreal engine runs with no editor picture, so the editor's view cannot be captured. Show the "
                "person the work with unreal_editor.picture, or publish it; offer unreal_editor.open if they want to watch. "
            )
        elif row["app"] == "unreal":
            picture, editor, failed = self.editor_view(sandbox)
            if picture is not None:
                note = f"Shown to the person as: {caption}" if caption else (
                    "The editor's view of the level, for you alone: nothing was shown to the person. To show them the "
                    "work, aim the editor's camera at it and call again with a `caption` saying what it shows."
                )
                return self.screen_shown(turn, engine_id, picture, caption, note)
            if failed:
                return Result(
                    f"The editor could not capture its view: {failed} Nothing was shown to the person.",
                    "The editor could not capture its view",
                    ok=False,
                )
            if editor is None or editor.get("editor") not in NO_EDITOR:
                said = editor_note(editor) + " " if editor else f"The Unreal Editor is open but busy: it gave no view within {VIEW_SECONDS} s. "
                return Result(
                    said + "Nothing was shown to the person. Tell them in a line what the editor is doing, and look "
                    "again when the step ends.",
                    "No picture while the editor is busy",
                )
            said = editor_note(editor) + " "
        note = (
            f"{said}{name}'s desktop, the program's window, for you alone: nothing was shown to the person. Show them the "
            "work with a frame you export and `preview`."
        )
        return self.screen_shown(turn, engine_id, self.sessions.launcher.screenshot(sandbox), None, note)

    def editor_view(self, sandbox: str) -> tuple[bytes | None, dict[str, Any] | None, str | None]:
        """The open Unreal Editor's view of its level now, as a picture, the machine's report on its editor, and the capture's error.

        The editor's Unreal MCP renders its active camera offscreen
        (`CaptureActiveEditorView`), which the machine's client writes under
        `renders/mcp/` and names in `files`; the file is removed once read, as
        the conversation keeps the picture. It is asked without waiting and
        given `VIEW_SECONDS` to answer, since a look that waited on an editor
        still opening or busy would hold the turn for a picture that is not
        coming. An editor closed, opening, busy, or refusing gives no
        picture, and so does an answer that is no picture; where the
        machine's client says its editor is not answering, its report
        (`editor_state`'s) comes back beside, so a caller can tell an editor
        that is not open from one that is busy. An editor that answered that
        its capture tool failed (`ok` false with an `error`) gives that error
        third, so it is not taken for a busy one. An editor that took the
        request and did not answer in time is busy, and gives neither.
        """
        encoded = base64.b64encode(json.dumps(EDITOR_VIEW).encode()).decode()
        command = shlex.join(["selkies-modal-unreal-mcp", "call", EDITOR_VIEW_TOOL, "--arguments-base64", encoded])
        status, output = self.sessions.launcher.exec(sandbox, command, VIEW_SECONDS)
        lines = output.strip().splitlines()
        try:
            answer = json.loads(lines[-1]) if lines else {}
        except json.JSONDecodeError:
            return None, None, None
        if not isinstance(answer, dict):
            return None, None, None
        if status == UNREAL_MCP_CLOSED:
            editor = answer.get("editor")
            return None, editor if isinstance(editor, dict) else None, None
        error = answer.get("error")
        if answer.get("ok") is False and isinstance(error, str) and error.strip():
            return None, None, error.strip()
        files = answer.get("files") if status == 0 and answer.get("ok") else None
        if not isinstance(files, list) or not files or not isinstance(files[0], str):
            return None, None, None
        try:
            picture = self.sessions.launcher.read_file(sandbox, files[0], self.sessions.config.preview_limit_bytes)
        except (OSError, ValueError):
            picture = b""
        self.sessions.launcher.exec(sandbox, f"rm -f {shlex.quote(files[0])}", EXEC_SECONDS)
        return (picture if any(picture.startswith(start) for start, _, _ in PICTURE_SIGNATURES) else None), None, None

    def screen_shown(self, turn: Turn, engine_id: str, picture: bytes, caption: str | None, note: str) -> Result:
        """Hand a picture of an engine to the model with `note`, and show it to the person as a step where it has a caption.

        Only a picture of the work is given a caption (`tool_engine_screenshot`),
        so the person never sees a program's window under a line that says
        nothing of the work. It is stored as it is, under the type its first
        bytes say it is (JPEG unless they say PNG), since a picture sent to the
        model under a wrong type is refused with the whole request it is in.
        One larger than a picture the model is handed (`LOOK_BYTES`) is handed
        over as the smaller one the turn's worker makes of it (`picture_of`).
        """
        content_type, ending = next(
            ((kind, end) for start, kind, end in PICTURE_SIGNATURES if picture.startswith(start)), ("image/jpeg", "jpg")
        )
        if caption:
            shown = Shown({"kind": "image", "name": f"screen.{ending}"}, picture, content_type, f"screen.{ending}", {})
            self.show_preview(turn, engine_id, caption, [shown], compare=False, step=True)
        summary = "Shown" if caption else "Looked"
        if len(picture) <= LOOK_BYTES:
            return Result([self.picture_block(picture, content_type), {"type": "text", "text": note}], summary)
        try:
            return Result([self.picture_block(picture_of(picture, "image")), {"type": "text", "text": note}], summary)
        except NoPicture as reason:
            return Result(
                f"{note} The picture is {readable_size(len(picture))}, more than you can be handed, and no smaller "
                f"picture could be made of it: {reason}",
                summary,
            )

    def tool_engine_exec(self, turn: Turn, engine_id: str, command: str) -> Result:
        _, sandbox = self.engine_sandbox(turn, engine_id)
        return self.shell(turn, sandbox, command, turn.within(EXEC_SECONDS))

    def shell(self, turn: Turn, sandbox: str, command: str, seconds: int) -> Result:
        """Run a shell command of a turn's on a machine for at most `seconds`, and answer as `shell_answer` does with the time it took.

        The command gets the account's secrets as variables of its own
        (`Launcher.exec`), and the page is shown its last line of output
        while it runs (`Turn.output_line`).
        """
        env = turn.secrets()
        began = time.monotonic()
        try:
            status, output = self.sessions.launcher.exec(sandbox, command, seconds, env or None, progress=turn.output_line())
        finally:
            turn.output_done()
        return shell_answer(status, output, seconds, time.monotonic() - began)

    def tool_engine_show(self, turn: Turn, engine_id: str, stream: str = DESKTOP) -> Result:
        if engine_id == WORKSPACE_ID:
            raise Refused(409, ONLY_YOURS)
        row, _ = self.engine_sandbox(turn, engine_id)
        name = self.app_name(row["app"])
        board = row["app"] == "unreal" and self.sessions.catalog.unreal_picture(row["tier"]) == PICTURE_BOARD
        shown = (*self.sessions.stream_names(row), *((GAME_VIEW,) if board else ()))
        if stream not in shown:
            if board and stream == UNREAL_VIEW:
                raise Refused(
                    400,
                    "This Unreal engine runs with no editor picture: show Game, or offer the person the Unreal Editor "
                    "(unreal_editor.open).",
                )
            raise Refused(400, f"{name} streams its desktop only." if shown == (DESKTOP,) else f"{name} shows {', '.join(shown)}.")
        self.show_on_screen(turn, engine_id, stream)
        return Result(f"The person's Screen panel shows {name}'s {stream} view now.", f"{stream} on the screen")

    @staticmethod
    def show_on_screen(turn: Turn, engine_id: str, stream: str) -> None:
        """Have the studio put an engine, in one of its pictures, on the person's screen."""
        turn.event("screen", {"engine_id": engine_id, "stream": stream})

    def tool_engine_import(self, turn: Turn, engine_id: str, tags: list[str]) -> Result:
        _, sandbox = self.engine_sandbox(turn, engine_id)
        rows = self.sessions.assets_by_tags(turn.project, tags)
        links = self.sessions.links(rows)
        folder = f"{project_folder(turn.project_id)}/library"
        lines = ["set -e"]
        files = []
        for row in rows:
            for index, item in enumerate(row["media"]):
                # Numbered from the oldest, so a file keeps its name when newer media are added
                target = f"{folder}/{row['tag'].lstrip('@')}/{len(row['media']) - index:02d}-{safe_name(item['name'])}"
                lines.append(f"mkdir -p {shlex.quote(str(PurePosixPath(target).parent))}")
                lines.append(f"curl -fsSL --max-time 600 -o {shlex.quote(target)} {shlex.quote(links[item['path']])}")
                files.append(target)
        if not files:
            return Result("Those entries have no media to import.", "Nothing to import")
        status, output = self.sessions.launcher.exec(sandbox, "\n".join(lines), EXEC_SECONDS)
        if status != 0:
            raise RuntimeError(f"the copy stopped with status {status}: {output[-500:]}")
        return Result(
            json.dumps({"folder": folder, "files": files}),
            f"{len(files)} file{'s' if len(files) != 1 else ''} in the project's library folder",
        )

    def tool_library_keep(self, turn: Turn, engine_id: str, path: str, save_to: dict[str, Any], asked: bool = False) -> Result:
        """Keep a file of the project's folder on an engine as the newest media of a library entry (`library_keep`).

        The entry is held to being one before the engine is asked anything
        (`keeping_in`), and the engine is asked what is at the path as a
        preview asks it (`file_on_engine`), so a wrong entry, a missing file,
        a folder, or a file over `Config.library_file_limit_bytes` is refused
        before a byte moves. The file is then read whole, up to that limit,
        and stored (`kept`, which says what `asked` does).

        Raises:
            Refused: as `engine_sandbox`, `keeping_in`, `file_on_engine`, and `kept` do; 400 for a path
                outside the folder or the folder itself, 413 for a file over the limit.
        """
        _, sandbox = self.engine_sandbox(turn, engine_id)
        folder = project_folder(turn.project_id)
        inside = folder_path(path, folder)
        if not inside:
            raise Refused(400, "Name a file inside the project's folder to keep, not the folder itself.")
        entry = self.keeping_in(turn, save_to)
        limit = self.sessions.config.library_file_limit_bytes
        size, _ = self.file_on_engine(sandbox, folder, inside, [], "name the file in it to keep")
        stays = (
            "The file stays where it is. engine_files.send carries large files between machines, into another running "
            "engine; or export something lighter and keep that."
        )
        if size > limit:
            raise Refused(413, f"{inside} is {readable_size(size)}, over the {readable_size(limit)} the library keeps from an engine. {stays}")
        try:
            data = self.sessions.launcher.read_file(sandbox, f"{folder}/{inside}", limit)
        except ValueError:
            raise Refused(413, f"{inside} grew past the {readable_size(limit)} the library keeps from an engine while it was read. {stays}") from None
        return self.kept(turn, inside, data, save_to, entry, asked)

    def channel_call(
        self, turn: Turn, engine_id: str, method: str, params: dict[str, Any] | None, only: str | None = None
    ) -> Result:
        """Call the command channel of the engine's app, or of `only` that app where a tool is one app's own.

        The model is sent the answer's facts, not the files it carries (`without_encoded_files`).

        Raises:
            Refused: as `engine_sandbox` does, and 409 for an engine of another app than `only`, or
                one whose app has no command channel, saying how such an engine is driven.
        """
        if engine_id == WORKSPACE_ID:
            raise Refused(409, ONLY_YOURS)
        row, sandbox = self.engine_sandbox(turn, engine_id)
        name = self.app_name(row["app"])
        self.check_only(row["app"], only)
        if not self.sessions.launcher.has_channel(row["app"]):
            raise Refused(
                409,
                f"This engine has no command channel: {name} is driven with engine_exec, or by the person on its "
                "screen (engine_show).",
            )
        answer = self.sessions.launcher.engine_call(sandbox, row["app"], method, params)
        turn.unheard = turn.unheard or changes_sound(row["app"], method, params)
        return self.channel_answer(row["app"], self.channel_command(method, params), answer)

    def channel_answer(self, app: str, command: str, answer: Any) -> Result:
        """What a call of an app's command channel gives back, wherever the app runs: the answer's facts, bounded.

        The page's summary names the command the call ran (`channel_command`), as its title does.
        """
        text = json.dumps(without_encoded_files(answer))
        return Result(text if len(text) <= OUTPUT_LIMIT else text[:OUTPUT_LIMIT] + " [cut]", f"{self.app_name(app)}: {command} done")

    def check_only(self, app: str, only: str | None) -> None:
        """Refuse, with 409, an engine of another app than the one a tool of one app's own is for."""
        if only is not None and app != only:
            raise Refused(409, f"That engine is not {self.app_name(only)}.")

    def tool_engine_call(self, turn: Turn, engine_id: str, method: str, params: dict[str, Any] | None = None) -> Result:
        return self.channel_call(turn, engine_id, method, params)

    def tool_filmcraft(self, turn: Turn, engine_id: str, method: str, params: dict[str, Any] | None = None) -> Result:
        return self.channel_call(turn, engine_id, method, params, only="filmcraft")

    def tool_engine_files(self, turn: Turn, engine_id: str, path: str = "") -> Result:
        """List the project's folder, or a path inside it, on the engine's machine.

        The machine is asked rather than the workspace Volume read from here: what an engine has
        written is on its own mount first, and what the agent has to know is whether the engine it
        is about to tell to open a file can see it.

        Raises:
            Refused: as `engine_sandbox` does, 400 for a path outside the folder, 404 for one not there.
        """
        _, sandbox = self.engine_sandbox(turn, engine_id)
        folder = project_folder(turn.project_id)
        inside = folder_path(path, folder)
        # From ./, so a name that starts with a dash is never an option
        target = shlex.quote(f"./{inside}")
        script = "\n".join(
            [
                f"cd {shlex.quote(folder)} 2>/dev/null && [ -e {target} ] || exit {NO_SUCH_PATH}",
                f"if [ -d {target} ]; then find {target} -mindepth 1 -maxdepth 1 -printf '{FILES_FORMAT}'",
                f"else find {target} -maxdepth 0 -printf '{FILES_FORMAT}'; fi",
            ]
        )
        status, output = self.sessions.launcher.exec(sandbox, script, EXEC_SECONDS)
        where = inside or "the project folder"
        if status == NO_SUCH_PATH:
            raise Refused(
                404,
                f"There is no {inside} in the project's folder on this engine."
                if inside
                else f"The project's folder, {folder}, is not on this engine.",
            )
        if status != 0:
            raise RuntimeError(f"the listing stopped with status {status}: {output[-500:]}")
        found = sorted(filter(None, map(listed_file, output.splitlines())), key=lambda entry: entry["name"])
        listing: dict[str, Any] = {"folder": folder, "path": inside, "entries": found[:FILES_LIMIT]}
        if len(found) > FILES_LIMIT:
            listing["more"] = len(found) - FILES_LIMIT
        return Result(json.dumps(listing), f"{len(found)} entr{'y' if len(found) == 1 else 'ies'} in {where}")

    def tool_engine_send(
        self, turn: Turn, from_engine_id: str, to_engine_id: str, path: str = "", to_path: str | None = None
    ) -> Result:
        """Carry a file or a folder of the project's folder from one running engine of the project to another.

        Both engines are found through the project, so neither can be another
        project's or another user's. What is sent is measured on the sending
        engine first and refused over `Config.transfer_limit_bytes`, before a
        byte moves. The launcher carries it (`Launcher.send`), asking between
        pieces whether the turn still runs, and the receiving engine is then
        asked for the entry, which is what the agent is told: the proof that
        the engine about to open the file has it.

        Raises:
            Refused: as `engine_sandbox` does for either engine, 400 for one engine named twice or
                a path outside the folder, 404 for nothing at the path, 413 over the limit.
        """
        sender, source = self.engine_sandbox(turn, from_engine_id)
        receiver, target = self.engine_sandbox(turn, to_engine_id)
        if source == target:
            raise Refused(400, "That is one engine, which already has the file; name the engine that should receive it.")
        folder = project_folder(turn.project_id)
        inside = folder_path(path, folder)
        there = folder_path(to_path, folder) if to_path else inside
        if not inside or not there:
            raise Refused(400, "Name a file or a folder inside the project's folder, not the folder itself.")
        launcher = self.sessions.launcher
        quoted = shlex.quote(f"./{inside}")
        status, output = launcher.exec(
            source,
            f"cd {shlex.quote(folder)} 2>/dev/null && [ -e {quoted} ] || exit {NO_SUCH_PATH}\n"
            f"if [ -d {quoted} ]; then du -sb {quoted} | cut -f1; else stat -c %s {quoted}; fi",
            EXEC_SECONDS,
        )
        sending, receiving = self.app_name(sender["app"]), self.app_name(receiver["app"])
        if status == NO_SUCH_PATH:
            raise Refused(404, f"There is no {inside} in the project's folder on the {sending} engine.")
        try:
            size = int(output.strip().splitlines()[-1])
        except (ValueError, IndexError):
            raise RuntimeError(f"measuring {inside} stopped with status {status}: {output[-500:]}") from None
        limit = self.sessions.config.transfer_limit_bytes
        if size > limit:
            raise Refused(
                413,
                f"{inside} is {readable_size(size)}, over the {readable_size(limit)} that passes between running engines. "
                f"Send only what {receiving} needs, or a lighter export; or stop the {receiving} engine and start it "
                "again, since an engine opens on everything the project's folder holds when it starts.",
            )
        started = time.monotonic()
        try:
            carried = launcher.send(source, f"{folder}/{inside}", target, f"{folder}/{there}", turn.alive)
        except FileNotFoundError:
            raise Refused(404, f"There is no {inside} in the project's folder on the {sending} engine.") from None
        except InterruptedError:
            raise TurnStopped() from None
        seconds = round(time.monotonic() - started, 1)
        arrived = shlex.quote(f"./{there}")
        status, output = launcher.exec(
            target, f"cd {shlex.quote(folder)} && find {arrived} -maxdepth 0 -printf '{FILES_FORMAT}'", EXEC_SECONDS
        )
        entry = next(filter(None, map(listed_file, output.splitlines())), None)
        if status != 0 or entry is None:
            raise RuntimeError(f"{there} is not on the {receiving} engine after the transfer: {output[-500:]}")
        answer = {
            "sent": inside,
            "from": {"engine_id": from_engine_id, "app": sender["app"]},
            "to": {"engine_id": to_engine_id, "app": receiver["app"], "path": there},
            "bytes": carried,
            "seconds": seconds,
            "entry": {**entry, "name": there},
            "note": f"{receiving} has it at {folder}/{there} now, and it is on the project's storage for any engine "
            "started later. Open it there by that path.",
        }
        return Result(json.dumps(answer), f"{PurePosixPath(inside).name} is in {receiving}'s folder: {readable_size(size)} in {seconds:g} s")
