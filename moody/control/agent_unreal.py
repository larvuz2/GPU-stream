# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The Unreal tools and what a turn's state says about Unreal."""

from __future__ import annotations

import base64
import difflib
import functools
import json
import posixpath
import re
import shlex
import time
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import TYPE_CHECKING

import merged
from loop import PREFIX
from service import GAME_VIEW, HANDOVER_OVER, OPEN, PICTURE_BOARD, PICTURE_STREAM, PUBLISH_SECONDS, UNREAL_VIEW, Refused, last_json
import unreal
from agent_base import OUTPUT_LIMIT, PREVIEW_SCRATCH, UNREAL_MCP_CLOSED, WORKSPACE, Result, editor_note, first_line, folder_path, project_folder, readable_size, repository_path
from agent_tools import EXEC_SECONDS, UNREAL_MCP_ACTIONS, UNREAL_PREVIEWS, default_unreal_template, unreal_templates
from gates import moment_of

if TYPE_CHECKING:
    from typing import Any, Callable
    from agent_base import Turn

# How long unreal_open waits for the editor it opened to answer before it answers itself, saying how far the editor is:
# the editor answers about a minute after it starts (54 to 83 s for a project of a few thousand assets on a T4)
UNREAL_OPEN_WAIT_SECONDS = 170
# How long a request of unreal_mcp waits for an editor that is still opening: a read, before the catalog answers it
# instead, and a call, which only the editor can answer
UNREAL_MCP_READ_WAIT_SECONDS = 30
UNREAL_MCP_CALL_WAIT_SECONDS = 150
# How long reading what an Unreal machine's editor is doing may take, past any wait it was asked for
EDITOR_STATUS_SECONDS = 30
# How often unreal_publish reads how the publish it waits on stands, and how long past the publish's own bound it waits
PUBLISH_POLL_SECONDS = 5.0
PUBLISH_GRACE_SECONDS = 120
# Every toolset and tool of the Unreal Editor's MCP, captured from a live editor (`selkies-modal-unreal-mcp catalog`).
# It sits beside the code, not in the Unreal skill, whose folder a turn copies whole and the model can read
UNREAL_MCP_CATALOG = Path(__file__).with_name("unreal_mcp_catalog.json")
# The actions of `unreal_mcp` the catalog answers without an editor
UNREAL_MCP_READS = ("toolsets", "describe", "schema")
# What a new Unreal project may be named: a word of letters, digits, and underscores that starts with a letter, at
# most 20 characters, which is what the editor itself takes as a project's name; it is also the project's folder
UNREAL_PROJECT_NAME = re.compile(r"[A-Za-z][A-Za-z0-9_]{0,19}")
# How long unreal_new's machine command may take to copy a template, open it, and start play: a pre-built template
# opens in about a minute, a first open that compiles shaders in a few
UNREAL_NEW_SECONDS = 480
UNREAL_PREVIEW_COMMAND = "selkies-modal-unreal-preview"
UNREAL_PREVIEW_SECONDS = {"asset": 150, "overview": 60}
# An Unreal asset's path as unreal_preview takes one, and a preview's name, which the machine also checks: neither
# can say more than a path under /Game/ or a slug, and both are quoted for the shell all the same
UNREAL_ASSET_PATH = re.compile(r"/Game/[A-Za-z0-9_/.-]{1,200}")
PREVIEW_SLUG = re.compile(r"[a-z0-9-]{1,40}")
# The status the preview command ends with where the editor does not answer, which a level's map and an Unreal
# asset's picture need
UNREAL_PREVIEW_NO_EDITOR = 3
# What of the machine's answer unreal_preview passes on to the agent beside the card's facts
UNREAL_PREVIEW_FACTS = ("kind", "name", "source", "level", "actors", "extent_m", "triangles", "size_cm", "seconds", "device")
# What the agent is told where an Unreal engine runs with no editor picture (`PICTURE_BOARD`)
NO_PICTURE_NOTE = (
    "This machine has no editor picture: the person's screen is on the Game view. Work through unreal_mcp, show what "
    "you make with unreal_editor.picture, and publish (unreal_publish) for a link they play; if they want to watch, offer "
    "unreal_editor.open."
)
# How long unreal_editor waits for a switch of machines to end, and how often it reads how it stands
UNREAL_EDITOR_WAIT_SECONDS = 480
UNREAL_EDITOR_POLL_SECONDS = 3.0
# The `kind` of the card that offers the templates, which the page draws as its own picker, and what its answer sets
UNREAL_TEMPLATES_KIND = "unreal_templates"
UNREAL_TEMPLATE_FIELD = "template"
# Paths unreal_assets gives of one kind asked for, and of each kind when none is
ASSET_PATHS_ONE_KIND = 250
ASSET_PATHS_EACH = 15


@functools.cache
def unreal_mcp_catalog(path: Path = UNREAL_MCP_CATALOG) -> dict[str, Any]:
    """The Unreal MCP catalog the control plane carries (`UNREAL_MCP_CATALOG`), read once; empty without one."""
    try:
        return json.loads(path.read_text())
    except (OSError, ValueError):
        return {}


def catalog_answer(catalog: dict[str, Any], action: str, match: str | None, names: list[str] | None) -> dict[str, Any]:
    """What the editor's MCP would answer to `toolsets`, `describe`, or `schema`, read from the catalog instead.

    The same shapes the machine's client prints, so the agent reads one kind
    of answer either way, with where it came from: the catalog's engine and
    when it was captured. A name the catalog does not hold comes back under
    `not_found` with the closest names it does, rather than as a failure, so
    a near miss costs no second call.

    Raises:
        Refused: 503 where the deployment carries no catalog; 400 for `describe` or `schema` with no `names`.
    """
    toolsets = catalog.get("toolsets") or []
    if not toolsets:
        raise Refused(503, "No Unreal MCP catalog is installed here: give engine_id to ask a running editor.")
    source = {"source": "catalog", "engine": catalog.get("engine") or "", "captured_at": catalog.get("captured_at") or ""}
    if action == "toolsets":
        words = (match or "").lower().split()
        shown = [entry for entry in toolsets if all(word in f"{entry['name']} {entry.get('description', '')}".lower() for word in words)]
        return {
            "ok": True, **source, "count": len(shown), "of": len(toolsets),
            "tools": sum(len(entry.get("tools") or []) for entry in shown),
            "toolsets": [f"{entry['name']}: {first_line(entry.get('description', ''))}" for entry in shown],
        }
    if not names:
        raise Refused(400, f"`{action}` needs `names`: {'toolsets' if action == 'describe' else 'tools by full name'}.")
    by_toolset = {entry["name"]: entry for entry in toolsets}
    by_tool = {tool["name"]: tool for entry in toolsets for tool in entry.get("tools") or []}
    known = by_toolset if action == "describe" else by_tool
    missing = [name for name in names if name not in known]
    answer: dict[str, Any] = {"ok": True, **source}
    if missing:
        answer["not_found"] = {name: difflib.get_close_matches(name, list(known), n=3, cutoff=0.5) for name in missing}
    if action == "describe":
        answer["toolsets"] = {
            name: {
                "description": first_line(by_toolset[name].get("description", "")),
                "tools": [
                    f"{tool['name'].rsplit('.', 1)[-1]} ({tool.get('mode') or '?'}): {first_line(tool.get('description', ''))}"
                    for tool in by_toolset[name].get("tools") or []
                ],
            }
            for name in names if name in by_toolset
        }
    else:
        answer["tools"] = [by_tool[name] for name in names if name in by_tool]
    return answer


def editor_facts(editor: dict[str, Any] | None) -> dict[str, Any] | None:
    """The fields of an Unreal machine's report on its editor that a tool's answer carries."""
    if editor is None:
        return None
    return {key: editor.get(key) for key in ("editor", "project", "phase", "mcp", "seconds", "ready_in_seconds")}


def project_named(given: str, projects: list[dict[str, Any]], folder: str) -> dict[str, Any] | None:
    """The listed Unreal project a name the agent gave stands for, or nothing where none or several do.

    The machine lists each `.uproject` by its path (`unreal.found_project`),
    which the agent may give otherwise and mean the same one: the same path
    written with `./` or relative to the project's folder or the workspace,
    the file's path without the clone folder it sits in, or the project's
    bare name. Each reading is tried in that order, the first that names
    exactly one project wins, and none guesses between two.
    """
    def normal(path: str, base: str) -> str:
        return posixpath.normpath(posixpath.join(base, path))

    def listed(project: dict[str, Any]) -> str:
        return normal(project["path"], WORKSPACE)

    wanted = {normal(given, base) for base in (folder, WORKSPACE)}
    bare = given.removesuffix(".uproject").casefold()
    readings = (
        lambda project: project["path"] == given,
        lambda project: listed(project) in wanted,
        lambda project: any(
            posixpath.basename(listed(project)) == posixpath.basename(path)
            and posixpath.dirname(listed(project)).startswith(posixpath.dirname(path) + "/")
            for path in wanted
        ),
        lambda project: "/" not in given and str(project.get("name", "")).casefold() == bare,
    )
    for names in readings:
        matched = [project for project in projects if names(project)]
        if len(matched) == 1:
            return matched[0]
    return None


def editor_line(editor: dict[str, Any] | None) -> str:
    """What an Unreal machine's report on its editor says, in the few words a turn's state gives it (`Agent.unreal_state`)."""
    if editor is None:
        return "the machine did not say what it is doing"
    said = str(editor.get("editor") or "unknown").replace("_", " ")
    if editor.get("project"):
        said += f" on {editor['project']}"
    if editor.get("phase"):
        said += f", {editor['phase']}"
    return said + (", its tools answer" if editor.get("mcp") else ", its tools do not answer yet")


def readable_time(seconds: int) -> str:
    """A time in seconds since 1970 as a person reads it, `2026-11-30 01:15 UTC`; `an unknown time` where no date holds it."""
    try:
        return f"{datetime.fromtimestamp(seconds, timezone.utc):%Y-%m-%d %H:%M} UTC"
    except (OverflowError, OSError, ValueError):
        return "an unknown time"


def reported_unreal(history: list[dict[str, Any]]) -> set[str]:
    """The `.uproject` paths that a conversation's `unreal_projects` and `unreal_new` calls returned to the model.

    `history` is the session's messages as the Messages API has them, each a
    role and its content. The tool is named as the loop that wrote the
    session names it: under the SDK's prefix, or plainly on Moody's own. A
    game `unreal_new` made is one the agent already knows, so the turn after
    it is not sent to report it.
    """
    reporting = {"unreal_projects", "unreal_new"}
    calls = {
        block.get("id")
        for message in history
        if message["role"] == "assistant" and isinstance(message["content"], list)
        for block in message["content"]
        if block.get("type") == "tool_use"
        and merged.operation(str(block.get("name", "")).removeprefix(PREFIX), block.get("input") or {})[0] in reporting
    }
    paths: set[str] = set()
    for message in history:
        if message["role"] != "user" or not isinstance(message["content"], list):
            continue
        for block in message["content"]:
            if block.get("type") != "tool_result" or block.get("tool_use_id") not in calls or block.get("is_error"):
                continue
            said = block.get("content")
            if isinstance(said, list):
                said = "".join(part.get("text", "") for part in said if isinstance(part, dict))
            try:
                answer = json.loads(said)
            except (TypeError, ValueError):
                continue
            projects = answer.get("projects") if isinstance(answer, dict) else None
            if isinstance(answer, dict) and isinstance(answer.get("project_path"), str):
                projects = [{"path": answer["project_path"]}]
            paths.update(project["path"] for project in projects or [] if isinstance(project, dict) and "path" in project)
    return paths


class UnrealTools:
    """Unreal: its license, projects, editor, previews, and publishing."""

    def unreal_license_state(self, project: dict[str, Any], account: dict[str, Any]) -> list[str]:
        """The turn state's line on Epic's license, for an Unreal project whose person has not agreed to it, else nothing.

        Only an Unreal project's game is published or shared
        (`Catalog.unreal_project`), and only that waits on the license
        (`Sessions.unreal_license_needed`), so the agent knows before it
        tries that a publish would be refused; an agreed license needs no
        line.
        """
        if not self.sessions.catalog.unreal_project(project) or account["unreal_license"]["accepted"]:
            return []
        return ["Epic's license: not agreed yet, so publishing or sharing the game waits on the person agreeing on the page"]

    def unreal_state(
        self, turn: Turn, engines: list[dict[str, Any]], history: Callable[[], list[dict[str, Any]]]
    ) -> list[str]:
        """What a turn's start says of each running Unreal engine: what it shows, its editor, its projects, and the play link.

        The machine is asked only for a running Unreal engine, once per turn, and the session is read
        back only then. Each engine's first line says its machine and whether it has the editor's
        picture, since an engine without one (`PICTURE_BOARD`) takes no screenshot and renders
        nothing in its editor, and what the person sees of the work there is the agent's previews and
        the play link; the next is what its editor is doing (`editor_state`, one command). A project
        no earlier `unreal_projects` call of the session returned is marked as not reported yet,
        with what to do about it: what the person cloned is what they want to talk about next. A
        clone the engine made as it started and has not finished, or that failed, is said first:
        until it is done the project is not there to report, and a failed one the person clones by
        hand. The project's play link and its last build follow, and a switch of machines under way
        (`Sessions.run_handover`) is said whether or not an engine runs.
        """
        lines = []
        handover = turn.project.get("unreal_handover")
        if self.sessions.handover_under_way(handover):
            toward = (
                "to the Unreal Editor's picture" if handover.get("to") == PICTURE_STREAM else "back to building without a picture"
            )
            lines.append(
                f"Unreal Engine is switching machines {toward} ({handover.get('state')}); it goes on by itself, and the "
                "engine's id changes once it is done."
            )
        running = [engine for engine in engines if engine["app"] == "unreal" and engine["status"] == "running"]
        reported = reported_unreal(history()) if running else set()
        catalog = self.sessions.catalog
        for engine in running:
            board = catalog.unreal_picture(engine["tier"]) == PICTURE_BOARD
            machine = catalog.tiers.get(engine["tier"], {}).get("name", engine["tier"])
            lines.append(
                f"Engine {engine['id']}: Unreal Engine on {machine}; "
                + (
                    "no editor picture: screenshots, renders, and Moody's picture tools (they answer needs: editor) "
                    "are not available; previews (unreal_editor.picture) and the play link are what the person sees."
                    if board
                    else "the Unreal Editor streams to the Unreal view."
                )
            )
            editor = self.editor_state(self.sessions.owned(turn.user, engine["id"])["sandbox_id"])
            lines.append(f"Editor: {editor_line(editor)}.")
            if board:
                lines.append("If the person wants to watch, offer unreal_editor.open.")
            clone = self.sessions.engine_clone(turn.user, turn.project_id, engine["id"])
            repo = turn.project["github_repo"] or "the linked repository"
            if clone is not None and clone["state"] == "cloning":
                lines.append(
                    f"Engine {engine['id']} is still cloning {repo} into {clone['path'] or 'the project folder'}"
                    + (f" ({clone['detail']})" if clone["detail"] else "")
                    + ". Say so if the person asks for the project; it is listed once the clone is done."
                )
            elif clone is not None and clone["state"] == "failed":
                lines.append(
                    f"Engine {engine['id']} could not clone {repo} as it started: {clone['detail'] or 'no reason given'}. "
                    "Tell the person, and that they can clone it in the Desktop view's GitHub client instead."
                )
            try:
                found = self.sessions.unreal_projects(turn.user, turn.project_id, engine["id"], quick=True)
            except Refused as refused:
                lines.append(f"Unreal projects in engine {engine['id']}: not known right now ({refused.message})")
                continue
            if not found:
                lines.append(f"Unreal projects in engine {engine['id']}'s workspace: none yet.")
                continue
            fresh = [project["path"] for project in found if project["path"] not in reported]
            lines.append(f"Unreal projects in engine {engine['id']}'s workspace:")
            lines.extend(
                f"- {project['path']} ({project['name']})" + (", not reported yet" if project["path"] in fresh else "")
                for project in found
            )
            if fresh:
                lines.append(
                    "Before anything else, call unreal_project.list and tell the person what you found in the ones not "
                    "reported yet (engine version, C++ or Blueprints, plugins, Git LFS), and offer to open it in Unreal."
                )
        if running and catalog.unreal_project(turn.project):
            lines.append(self.play_line(turn.project))
        return lines

    def play_line(self, project: dict[str, Any]) -> str:
        """The turn state's line on an Unreal project's play link and its last build, from the project as the turn read it."""
        share = project.get("game_share")
        build = project.get("web_build") or {}
        link = self.sessions.play_link(share) if share else "not published yet"
        state = build.get("state")
        if state == "live":
            last = f"live at {build.get('at') or 'an unknown time'}"
        elif state == "building":
            last = "building"
        elif state == "failed":
            last = f"failed: {build.get('error') or 'no reason given'}"
        else:
            last = "none yet"
        return f"Play link: {link}; last build {last}."

    def project_files_state(self, turn: Turn, engines: list[dict[str, Any]]) -> list[str]:
        """What a turn's start says of the files each running engine of an app other than Unreal can open.

        Each such machine lists its own app's project files in the workspace (`projects` in
        `addons/modal/sandbox.py`, which asks no machine of an app that has none); those inside the
        project's folder are named, newest first, at most `PROJECT_FILES_SHOWN`, as paths
        `engine_files` takes, so the agent opens one without looking folder by folder. Nothing is
        said where there are none or the machine could not be asked, which one started before the
        listing cannot: that is no news to act on. Unreal's projects are `unreal_state`'s.
        """
        folder = project_folder(turn.project_id) + "/"
        lines = []
        for engine in engines:
            if engine["app"] == "unreal" or engine["status"] != "running":
                continue
            try:
                found = self.sessions.engine_project_files(turn.user, turn.project_id, engine["id"])
            except Refused:
                continue
            files = sorted(
                (
                    entry
                    for entry in found
                    if isinstance(entry.get("path"), str)
                    and entry["path"].startswith(folder)
                    and isinstance(entry.get("modified"), int)
                    and isinstance(entry.get("size_bytes"), int)
                ),
                key=lambda entry: entry["modified"],
                reverse=True,
            )
            if not files:
                continue
            lines.append(
                f"Files {self.app_name(engine['app'])} opens in engine {engine['id']}'s project folder, newest first "
                "(paths as engine_files takes them):"
            )
            lines.extend(
                f"- {entry['path'][len(folder):]} "
                f"({readable_time(entry['modified'])}, {readable_size(entry['size_bytes'])})"
                for entry in files[: self.PROJECT_FILES_SHOWN]
            )
            if len(files) > self.PROJECT_FILES_SHOWN:
                lines.append(f"- and {len(files) - self.PROJECT_FILES_SHOWN} more")
        return lines

    def unreal_start(self, manifest: dict[str, Any] | None) -> str:
        """What a turn does the moment its project is an Unreal one: `unreal_new` with the template nearest the game made so far.

        A game played through the player's eyes with something to shoot
        starts from the first-person shooter, any other from the registry's
        default, third person. With no game made yet their words choose it.
        Either way no card of templates is shown, since they asked for their
        own game.
        """
        if manifest is None:
            template = "the template their words name"
        else:
            play = (manifest.get("world") or {}).get("play") or {}
            shoots = play.get("view") == "first" and play.get("action") not in (None, "none", "camera", "ball")
            first_person = next((entry["id"] for entry in unreal_templates() if "first person" in entry["words"]), None)
            template = f'template "{first_person if shoots and first_person else default_unreal_template()}", nearest the game made so far'
        return (
            f"Go on now with the unreal skill, and call unreal_project.new at once with {template}, and a name from their words. "
            "Show no card of templates."
        )

    # Unreal Engine

    def tool_unreal_assets(
        self, turn: Turn, kind: str | None = None, path: str | None = None, repo: str | None = None
    ) -> Result:
        token, repo = self.repository(turn, repo)
        folder = repository_path(path or "")
        github = self.sessions.github
        base = github.repo(token, repo)["default_branch"]
        head = github.head(token, repo, base)
        if head is None:
            raise Refused(409, f"{repo} has no commit on {base} yet, so it holds no Unreal project.")
        entries, whole = github.files(token, repo, head)
        files = [entry["path"] for entry in entries if entry["type"] == "blob"]
        project, others = unreal.find_project(files, folder)
        if project is None:
            raise Refused(
                404,
                f"{repo} has no .uproject within {unreal.PROJECT_DEPTH} folders of its top"
                + (f" for {folder}" if folder else "")
                + ("" if whole else ", as far as GitHub could list it")
                + ", so it holds no Unreal project this tool can read.",
            )
        facts = unreal.read_project(github.read(token, repo, project, ref=head)["text"])
        home = unreal.parent(project)
        attributes = [name for name in dict.fromkeys([".gitattributes", f"{home}/.gitattributes".lstrip("/")]) if name in files]
        lfs = sorted(
            {pattern for name in attributes for pattern in unreal.lfs_patterns(github.read(token, repo, name, ref=head)["text"])}
        )
        found = unreal.survey(files, project, folder, kind, ASSET_PATHS_ONE_KIND if kind else ASSET_PATHS_EACH)
        notes = [
            "Kinds are read from names in the repository: each asset's prefix under Epic's recommended asset naming "
            f"conventions ({unreal.EPIC_NAMING}), the community style guides where Epic's page names none "
            f"({unreal.STYLE_GUIDE}, {unreal.LOOMAN_GUIDE}), and its folder's name as a second hint. A team's own "
            "names can differ; the exact class of each asset comes from the editor's Asset Registry once an Unreal "
            "engine runs on this project.",
            f"The repository stores {', '.join(lfs)} with Git LFS: Git holds a pointer for each, so every path is "
            "here, and their content comes with an LFS clone."
            if lfs
            else "No .gitattributes stores files with Git LFS: the binary assets are in Git itself.",
        ]
        if any(listed["more"] for listed in found["assets"].values()):
            notes.append("A kind's `more` counts its paths left out; ask for that kind, or a folder, to see them.")
        if found["world_partition_files"]:
            notes.append(
                f"{found['world_partition_files']} files are World Partition's one-file-per-actor data of the maps "
                "(__ExternalActors__, __ExternalObjects__), not counted as assets."
            )
        if not whole:
            notes.append("GitHub's listing of the repository was too large to finish, so these counts are of part of it.")
        answer = {
            "repo": repo,
            "branch": base,
            "project": {"file": project, **facts, "project_plugins": found["project_plugins"]},
            "other_projects": others,
            "content_roots": found["content_roots"],
            "git_lfs": lfs,
            "counts": {kind: found["counts"][kind]} if kind else found["counts"],
            "assets": found["assets"],
            "notes": notes,
        }
        if kind:
            summary = f"{found['counts'][kind]} {kind}"
        else:
            counts = ", ".join(f"{count} {name}" for name, count in found["counts"].items() if count)
            summary = f"{sum(found['counts'].values())} assets: {counts}"
        return Result(json.dumps(answer), (summary + ("" if whole else ", in part of the repository"))[:200])

    def tool_unreal_projects(self, turn: Turn, engine_id: str) -> Result:
        found = self.sessions.unreal_projects(turn.user, turn.project_id, engine_id)
        version = self.sessions.catalog.apps["unreal"]["version"]
        notes = [
            "Tell the person what you found in each: the version against this engine's and what `opens` says, C++ "
            "modules (compiled for Linux before the editor opens, the first build the longest) or Blueprints only, "
            "the plugins, and Git LFS. Then offer to open it with unreal_project.open.",
        ]
        if not found:
            notes = [
                "No .uproject in the workspace yet. An Unreal engine of a project linked to the game's repository "
                "clones it as it starts; otherwise the person links the repository in the Environment panel and "
                "starts Unreal again, clones it in the Desktop view's GitHub client into the project's folder, or "
                "you make a new game with unreal_project.new, which has them playing in one call.",
            ]
        answer = {"engine_id": engine_id, "engine_version": version, "projects": found, "notes": notes}
        summary = ", ".join(
            f"{project['name']} ({project['engine_association'] or 'no version'}"
            f"{', C++' if project['cpp_modules'] else ''})"
            for project in found
        )
        return Result(json.dumps(answer), (summary or "No Unreal project yet")[:200])

    def tool_unreal_open(self, turn: Turn, engine_id: str, path: str) -> Result:
        row = self.sessions.running_unreal(turn.user, turn.project_id, engine_id)
        given = path.strip()
        if not given or any(character in given for character in "\0\r\n"):
            raise Refused(400, "Name the project's .uproject file, as unreal_project.list gives it.")
        projects = self.sessions.unreal_projects(turn.user, turn.project_id, engine_id, quick=True)
        found = project_named(given, projects, project_folder(turn.project_id))
        if found is None:
            listed = ", ".join(project["path"] for project in projects)
            raise Refused(404, f"The engine's workspace has no {given}. " + (
                f"Its projects: {listed}." if listed else "It has no Unreal project yet."))
        where = found["path"]
        if found["version"] == "newer":
            raise Refused(409, found["opens"])
        launcher = self.sessions.launcher
        branch = None
        if found["version"] != "same":
            branch = self.agent_branch_in_clone(turn, row["sandbox_id"], where)
        status, output = launcher.exec(row["sandbox_id"], f"selkies-modal-unreal-open {shlex.quote(where)}", EXEC_SECONDS)
        said = output.strip()[-1500:] or f"exit status {status}"
        if status != 0:
            return Result(
                f"The editor did not open: {said}\n\nIf it says the editor is not installed, this engine's machine has "
                "no Unreal Editor yet: the deployment adds it to every Unreal machine once, from Epic's Linux download, "
                "and an engine started after that has it. Tell the person plainly; the desktop and everything in the "
                "workspace stay as they are.",
                "The Unreal Editor did not open",
                ok=False,
            )
        board = self.sessions.catalog.unreal_picture(row["tier"]) == PICTURE_BOARD
        view = GAME_VIEW if board else UNREAL_VIEW
        self.show_on_screen(turn, engine_id, view)
        editor = self.editor_state(row["sandbox_id"], UNREAL_OPEN_WAIT_SECONDS)
        ready = bool(editor and editor.get("mcp"))
        notes = [
            found["opens"],
            NO_PICTURE_NOTE if board else "The person's screen is on the Unreal view, which shows a placeholder until the editor streams.",
        ]
        if editor is not None:
            notes.append(editor_note(editor))
        if branch:
            notes.append(f"The clone is on {branch}, the agent's branch, so what the editor upgrades stays off the team's branches.")
        if found["cpp_modules"]:
            notes.append(
                "Its C++ modules compile for Linux before the editor opens, the first build the longest; where code "
                "written for an older engine fails, show the errors and fix them on the agent's branch."
            )
        answer = {
            "opened": where, "branch": branch, "screen": view, "output": said, "ready": ready,
            "editor": editor_facts(editor), "notes": notes,
        }
        if ready:
            return Result(json.dumps(answer), f"{found['name']} is open in Unreal")
        phase = (editor or {}).get("phase")
        return Result(json.dumps(answer), f"{found['name']} is opening in Unreal" + (f": {phase}" if phase else ""))

    def tool_unreal_new(self, turn: Turn, template: str, name: str, tier: str | None = None) -> Result:
        """Make a new Unreal game from a pre-built template and start play in it, in one call.

        The template is one of the registry's ids (`unreal_templates`) and
        the name matches `UNREAL_PROJECT_NAME`, both checked here before any
        machine is asked, so the machine command is always the fixed
        `selkies-modal-unreal-tool new TEMPLATE NAME [--play]` with two values
        it would also accept. Unreal is started for the project where no
        Unreal engine of it is open (`unreal_engine`), through the same start
        as `engine_start` and its gates. The person's screen switches before
        the command runs, so they watch the work come up rather than a call
        that says nothing: to the Unreal view on a machine with the editor's
        picture, where the machine copies the template (from its pre-built
        copy where it has one), opens it, and starts play (`--play`), and to
        the Game view on one without (`PICTURE_BOARD`), where it copies and
        opens it with nothing to play in, and the published link becomes
        the game's picture. Either is bounded by `UNREAL_NEW_SECONDS`.

        The machine's last line is its answer: the project's path, whether it
        plays, the seconds of each phase (`copy`, `open`, `play`), or its
        sentence of why not, passed on as it is. Where it gives no answer in
        time, the editor's own report (`editor_state`) says how far it is, so
        the turn is never left waiting blind. A game that plays records its
        time to play in the call's `tool_end` (`played`, `Result.record`): the
        seconds from the person's message to play (`Agent.message_arrived`),
        with the engine's start and the machine's phases, which the project's
        log keeps for the operator.

        Raises:
            Refused: 400 for a template the registry has no id for or a name the pattern refuses, and as
                `unreal_engine` does.
        """
        ids = [entry["id"] for entry in unreal_templates()]
        chosen = template.strip()
        if chosen not in ids:
            raise Refused(400, f"There is no template called {chosen!r}. The templates are {', '.join(ids)}; call again with one.")
        given = name.strip()
        if not UNREAL_PROJECT_NAME.fullmatch(given):
            raise Refused(
                400,
                "A new game's name is letters and digits run together, starting with a letter, at most 20 characters, "
                "like EmberRidge. Call again with one made from the person's words.",
            )
        began = time.monotonic()
        engine = self.unreal_engine(turn, tier)
        starting = round(time.monotonic() - began, 1)
        if engine["status"] != "running":
            reason = engine.get("end_reason") or ""
            notes = {
                "queued": "Every machine is in use, so Unreal waits in a queue; call unreal_project.new again once engines.list "
                "says it runs.",
                "starting": "Unreal is still starting; call unreal_project.new again in a minute.",
            }
            answer = {"engine_id": engine["id"], "status": engine["status"],
                      "note": notes.get(engine["status"], f"Unreal did not start: {reason}")}
            return Result(json.dumps(answer), f"Unreal is {engine['status']}", ok=engine["status"] in ("queued", "starting"))
        row = self.sessions.running_unreal(turn.user, turn.project_id, engine["id"])
        sandbox = row["sandbox_id"]
        board = self.sessions.catalog.unreal_picture(row["tier"]) == PICTURE_BOARD
        self.show_on_screen(turn, engine["id"], GAME_VIEW if board else UNREAL_VIEW)
        folder = shlex.quote(project_folder(turn.project_id))
        argv = ["selkies-modal-unreal-tool", "new", chosen, given, *(() if board else ("--play",))]
        command = f"cd {folder} && {shlex.join(argv)}"
        status, output = self.sessions.launcher.exec(sandbox, command, UNREAL_NEW_SECONDS)
        made = last_json(output)
        if made is None:
            editor = self.editor_state(sandbox)
            answer = {
                "engine_id": engine["id"], "playing": False, "editor": editor_facts(editor),
                "note": editor_note(editor) if editor else (
                    f"The machine gave no answer (status {status}): {output.strip()[-600:] or 'nothing'}. "
                    "Tell the person plainly; `selkies-modal-unreal-mcp status` in engine_exec says what the editor is doing."
                ),
            }
            return Result(json.dumps(answer), f"{given} is still opening", ok=editor is not None)
        if not made.get("ok"):
            error = str(made.get("error") or f"the machine's command ended with status {status}")
            return Result(json.dumps({"engine_id": engine["id"], "error": error}), f"{given} could not be made: {error}"[:200], ok=False)
        phases = made.get("seconds") if isinstance(made.get("seconds"), dict) else {}
        playing = made.get("playing") is True
        if board:
            note = (
                "The game is made and open. There is no picture on this machine: make the person's changes, show "
                "previews, then publish (unreal_publish) for a link they play."
            )
        elif playing:
            note = "The person is playing it on their screen now. Say so in a line, then make the changes they asked for."
        else:
            note = "The project is open but play did not start; say so, and the person can press Play in the editor."
        answer = {
            "engine_id": engine["id"], "project_path": made.get("project_path"), "template": chosen,
            "playing": playing, "prebuilt": made.get("prebuilt") is True,
            "picture": PICTURE_BOARD if board else PICTURE_STREAM,
            "seconds": {"engine_start": starting, **phases},
            "note": note,
        }
        record: dict[str, Any] = {}
        if playing:
            arrived = self.message_arrived(turn)
            waited = (datetime.now(timezone.utc) - arrived).total_seconds() if arrived else None
            answer["seconds"]["from_message"] = round(waited, 1) if waited is not None else None
            record = {"played": {"template": chosen, "prebuilt": answer["prebuilt"], "seconds": answer["seconds"]}}
        return Result(
            json.dumps(answer), f"{given} is playing" if playing else f"{given} is open in Unreal Engine", record=record,
        )

    def unreal_engine(self, turn: Turn, tier: str | None) -> dict[str, Any]:
        """The project's Unreal engine to make a new game on: the one running, else one starting, waited for, else a new one.

        A new one starts through `started_engine`, so its plan and credit
        gates are `engine_start`'s, on `tier` where the agent gives one and
        else the tier Unreal starts on here (`Sessions.unreal_tiers`): its
        default, `builder`, where the deployment switched it on, else the
        cheapest that fits.

        Raises:
            Refused: 409 where the deployment has no tier Unreal runs on, and as `Sessions.start` does.
        """
        open_engines = [
            engine for engine in self.sessions.engines(turn.user, turn.project_id)
            if engine["app"] == "unreal" and engine["status"] in OPEN
        ]
        for status in ("running", "starting", "queued"):
            found = next((engine for engine in open_engines if engine["status"] == status), None)
            if found is not None:
                return self.awaited_engine(turn, found) if status == "starting" else found
        tiers = self.sessions.unreal_tiers()
        if not (tier or tiers):
            raise Refused(409, "No machine that runs Unreal is switched on here yet, so a new game cannot start.")
        return self.started_engine(turn, "unreal", tier or tiers[0])

    def message_arrived(self, turn: Turn) -> datetime | None:
        """When the message that began the turn arrived: its `user_message` event's time, or nothing where none is read."""
        rows = self.store.rows(
            "project_events", project_id=f"eq.{turn.project_id}", turn_id=f"eq.{turn.turn_id}", kind="eq.user_message",
            select="created_at", order="id.asc", limit="1",
        )
        return moment_of(rows[0]) if rows else None

    def tool_unreal_templates(self, turn: Turn) -> Result:
        """Show the person the pre-built templates as one card of their own kind, and end the turn on it.

        The card is a `ui` event like any other, so it arrives, is signed,
        and is locked in by the same routes, with `kind`
        `UNREAL_TEMPLATES_KIND` in place of `components` or `html`: the page
        draws its own picker of `templates` (each template's `id`, `name`, and
        `line`, in the registry's order) with `recommended`, the registry's
        default. One press locks it (`instant`), and the message that locks it
        carries `{template: <id>}` (`sets`), which the next turn reads as a
        line naming the template (`Agent.prompt`). It carries
        `decide_seconds` as a card whose untouched answer is valid does, so a
        person who does not choose gets the default and is playing all the
        same. Like a question, it is one per turn.

        Raises:
            Refused: 409 for a second question or card in one turn.
        """
        if turn.asked:
            raise Refused(409, "Ask one question at a time; show the templates after the person answers.")
        turn.asked = True
        data = {
            "ui_id": uuid.uuid4().hex[:12],
            "title": "Pick a kind of game",
            "kind": UNREAL_TEMPLATES_KIND,
            "templates": [{key: entry[key] for key in ("id", "name", "line")} for entry in unreal_templates()],
            "recommended": default_unreal_template(),
            "sets": UNREAL_TEMPLATE_FIELD,
            "submit": None,
            "instant": True,
            "waits": True,
            "media": [],
            **({"decide_seconds": seconds} if (seconds := turn.dial("decide_seconds")) else {}),
        }
        turn.event("ui", data)
        answer = {
            "shown": data["title"], "ui_id": data["ui_id"],
            "note": "The person sees the templates. Your turn ends here: their pick is the next message, and you then "
            "call unreal_project.new with it at once.",
        }
        return Result(json.dumps(answer), "Showed the kinds of game", ends_turn=True)

    def tool_unreal_publish(self, turn: Turn) -> Result:
        """Publish the project to the web from its running Unreal machine, and answer once the publish has ended.

        The publish runs in a job of its own (`Sessions.request_publish`),
        which goes on whatever happens to the turn; this call reads how it
        stands every `PUBLISH_POLL_SECONDS` until it ends, the turn is
        stopped, or its bound (`PUBLISH_SECONDS`) and a grace have passed,
        never waiting blind. A publish already under way is waited on rather
        than started twice. What it answers is the link and how long the
        build took and weighs, or the machine's sentence of why it failed,
        or that it is still under way.

        Raises:
            Refused: 409 for a project that is no Unreal project or has no running Unreal engine.
        """
        answer = self.sessions.request_publish(turn.user, turn.project_id)
        started = answer["build"]["started"]
        deadline = time.monotonic() + PUBLISH_SECONDS + PUBLISH_GRACE_SECONDS
        build = answer["build"]
        while build.get("state") == "building" and build.get("started") == started and time.monotonic() < deadline:
            if turn.stopped.wait(PUBLISH_POLL_SECONDS):
                break
            answer = self.sessions.web(turn.user, turn.project_id)
            build = answer["build"] or {}
        if build.get("state") == "live" and build.get("started") == started:
            whole = round(build["seconds"]) if build.get("seconds") is not None else None
            took = f"{whole // 60} min {whole % 60} s" if whole is not None else "an unknown time"
            size = readable_size(build["bytes"]) if build.get("bytes") is not None else "an unknown size"
            told = {"url": answer["url"], "build": build["id"], "took": took, "size": size}
            return Result(json.dumps(told), f"Published to the web in {took}, {size}")
        if build.get("state") == "failed" and build.get("started") == started:
            return Result(json.dumps({"error": build.get("error")}), "The web publish failed", ok=False)
        still = {
            "publishing": True,
            "note": "The publish goes on on its own; the person's Share control shows when it is live, at the same link.",
            "url": answer["url"],
        }
        return Result(json.dumps(still), "Still publishing to the web")

    def tool_unreal_editor(self, turn: Turn, action: str, tier: str | None = None) -> Result:
        """Open or close the Unreal Editor for the project, and answer once its machine has switched, or how far it is.

        Opening and closing are the project's hand-over between its machine
        without a picture and its machine with the editor's
        (`Sessions.open_unreal_editor`, `Sessions.close_unreal_editor`), a job of
        its own that goes on whatever happens to the turn; this call reads
        the project's record of it every `UNREAL_EDITOR_POLL_SECONDS` until it
        is over, the turn is stopped, or `UNREAL_EDITOR_WAIT_SECONDS` pass.
        The job writes the `engine`, `screen`, and `unreal_handover` events the
        page follows. With no Unreal engine open, opening starts the editor's
        machine directly and waits for it as `engine_start` does.

        Raises:
            Refused: 400 for an action that is neither, or a tier with `close`; and as the service does.
        """
        if action not in ("open", "close"):
            raise Refused(400, "`action` is open or close.")
        if action == "close" and tier:
            raise Refused(400, "`tier` is for open only: closing goes back to Unreal Engine's machine without a GPU.")
        began = time.monotonic()
        if action == "open":
            answer = self.sessions.open_unreal_editor(turn.user, turn.project_id, (tier or "").strip() or None)
        else:
            answer = self.sessions.close_unreal_editor(turn.user, turn.project_id)
        handover = answer["handover"]
        if handover is None:
            turn.event("engine", {"engine": answer["engine"]})
            engine = self.awaited_engine(turn, answer["engine"])
            if engine["status"] == "running":
                self.show_on_screen(turn, engine["id"], UNREAL_VIEW)
            told = {
                "engine_id": engine["id"], "picture": engine.get("picture"),
                "state": "done" if engine["status"] == "running" else engine["status"],
                "seconds": round(time.monotonic() - began, 1),
                "note": "Unreal Engine was not open, so it started with the Unreal Editor, which streams to the "
                "person's Unreal view; open the project with unreal_project.open or make one with unreal_project.new."
                if engine["status"] == "running" else f"Unreal Engine is {engine['status']}; check engines.list in a minute.",
            }
            return Result(json.dumps(told), f"The Unreal Editor is {'starting' if engine['status'] != 'running' else 'open'}")
        deadline = time.monotonic() + UNREAL_EDITOR_WAIT_SECONDS
        while handover.get("state") not in HANDOVER_OVER and time.monotonic() < deadline:
            if turn.stopped.wait(UNREAL_EDITOR_POLL_SECONDS):
                break
            handover = self.sessions.owned_project(turn.user, turn.project_id).get("unreal_handover") or handover
        state = handover.get("state")
        opening = handover.get("to") == PICTURE_STREAM
        engine = next(
            (one for one in self.sessions.engines(turn.user, turn.project_id) if one["app"] == "unreal" and one["status"] in OPEN),
            None,
        )
        if state == "done":
            note = (
                "The Unreal Editor is open and streams to the person's Unreal view. Screenshots and the editor's "
                "renders work now. It costs more an hour than building without a picture: when they are done "
                "watching, offer to close it (unreal_editor.close)."
                if opening else NO_PICTURE_NOTE
            )
            summary = "The Unreal Editor is open" if opening else "The Unreal Editor is closed"
        elif state == "failed":
            note = f"It did not switch machines: {handover.get('error')} Tell the person in a line."
            summary = "The Unreal Editor did not " + ("open" if opening else "close")
        else:
            note = (
                f"It is still switching machines ({state}); that goes on by itself and the person's screen follows. "
                "Check engines.list in a minute rather than waiting."
            )
            summary = "The Unreal Editor is still " + ("opening" if opening else "closing")
        told = {
            "engine_id": engine["id"] if engine else handover.get("engine_id"),
            "picture": engine.get("picture") if engine else None,
            "state": state,
            "seconds": round(time.monotonic() - began, 1),
            "note": note,
        }
        return Result(json.dumps(told), summary, ok=state != "failed")

    def tool_unreal_preview(
        self,
        turn: Turn,
        engine_id: str,
        what: str,
        caption: str,
        file: str | None = None,
        asset: str | None = None,
        name: str | None = None,
    ) -> Result:
        """Picture an asset or the open level on an Unreal machine, and show it as a card the Game view shows too.

        Every value the model chose is checked here before the machine is
        asked, and quoted for its shell all the same: `what` is one of
        `UNREAL_PREVIEWS`; `file` a path inside the project's folder
        (`folder_path`), relative to it; `asset` a path under `/Game/` of
        `UNREAL_ASSET_PATH`'s characters with no `..`; and `name` a slug of
        `PREVIEW_SLUG`. The machine's command
        (`selkies-modal-unreal-preview`, run from the project's folder)
        renders the asset in Blender on the CPU, exports an Unreal asset to
        render it, or draws the level's map from the editor's report of its
        actors, and answers with the picture's path as its last line, which
        must be inside the project's folder before it is read. The picture
        is shown as every preview is (`prepared`, `previewed`), marked
        `board` with its kind.

        Raises:
            Refused: 400 for a value refused here, and as `running_unreal`, `prepared`, and `folder_path` do.
        """
        row = self.sessions.running_unreal(turn.user, turn.project_id, engine_id)
        sandbox = row["sandbox_id"]
        if what not in UNREAL_PREVIEWS:
            raise Refused(400, f"`what` is one of {', '.join(UNREAL_PREVIEWS)}.")
        words = caption.strip()
        if not words:
            raise Refused(400, "Say in `caption` what the picture shows, in a line the person reads.")
        folder = project_folder(turn.project_id)
        given_file, given_asset, given_name = (file or "").strip(), (asset or "").strip(), (name or "").strip()
        if what == "overview":
            if given_file or given_asset:
                raise Refused(400, "An overview maps the open level: it takes no file or asset.")
            argv = [UNREAL_PREVIEW_COMMAND, "overview"]
        else:
            if bool(given_file) == bool(given_asset):
                raise Refused(400, "An asset's picture names one thing: `file`, a file in the project's folder, or `asset`, a /Game/ path.")
            if given_file:
                inside = folder_path(given_file, folder)
                if not inside:
                    raise Refused(400, "Name the file to picture, in the project's folder.")
                argv = [UNREAL_PREVIEW_COMMAND, "asset", inside]
            else:
                if not UNREAL_ASSET_PATH.fullmatch(given_asset) or ".." in given_asset.split("/"):
                    raise Refused(400, "An Unreal asset is named by its path under /Game/, like /Game/Characters/Hero.")
                argv = [UNREAL_PREVIEW_COMMAND, "unreal-asset", given_asset]
            if given_name:
                if not PREVIEW_SLUG.fullmatch(given_name):
                    raise Refused(400, "A picture's name is lowercase letters, digits, and hyphens, at most 40, like red-dragon.")
                argv += ["--name", given_name]
        command = f"cd {shlex.quote(folder)} && {shlex.join(argv)}"
        status, output = self.sessions.launcher.exec(sandbox, command, UNREAL_PREVIEW_SECONDS[what])
        made = last_json(output)
        if made is None or made.get("ok") is not True:
            error = str((made or {}).get("error") or "").strip()[:500] or (
                f"the picture was not made (status {status}): {output.strip()[-300:] or 'no answer'}"
            )
            told = {"engine_id": engine_id, "error": error}
            if status == UNREAL_PREVIEW_NO_EDITOR:
                editor = self.editor_state(sandbox)
                told["note"] = editor_note(editor) if editor else "The editor is not answering; unreal_mcp status says why."
            return Result(json.dumps(told), f"No picture: {error}"[:200], ok=False)
        pictures = [made.get("picture"), made.get("sheet")]
        try:
            chosen = [folder_path(str(path), folder) for path in pictures if isinstance(path, str) and path]
        except Refused:
            chosen = []
        if not chosen or not all(chosen):
            return Result(json.dumps({"engine_id": engine_id, "error": "The machine named no picture in the project's folder."}),
                          "No picture was made", ok=False)
        scratch = f"{PREVIEW_SCRATCH}/{uuid.uuid4().hex[:12]}"
        try:
            files = [self.prepared(sandbox, folder, inside, "image", f"{scratch}/{index}", False) for index, inside in enumerate(chosen)]
        finally:
            self.sessions.launcher.exec(sandbox, f"rm -rf {shlex.quote(scratch)}", EXEC_SECONDS)
        result = self.previewed(turn, engine_id, words, files, False, False, None, None, board=what)
        facts = {key: made[key] for key in UNREAL_PREVIEW_FACTS if key in made}
        if isinstance(result.content, str):
            result.content = json.dumps({**json.loads(result.content), "made": facts})
        return result

    def editor_state(self, sandbox_id: str, wait: float = 0) -> dict[str, Any] | None:
        """What an Unreal machine says its editor is doing (`selkies-modal-unreal-mcp status`), waiting `wait` seconds for it to answer.

        The machine's own report (`readiness.state` in `addons/modal/unreal`):
        whether the editor is open, opening, reopening what the last session
        left, ended, or not open, on which project, in which phase (building,
        starting, compiling shaders), and about how long until it answers.
        Nothing where the machine did not say, as one from before the report
        cannot, so a caller never presents a guess as the machine's word.
        """
        command = "selkies-modal-unreal-mcp status" + (f" --wait {wait:g}" if wait > 0 else "")
        status, output = self.sessions.launcher.exec(sandbox_id, command, int(wait) + EDITOR_STATUS_SECONDS)
        lines = output.strip().splitlines()
        try:
            found = json.loads(lines[-1]) if status == 0 and lines else None
        except json.JSONDecodeError:
            return None
        return found if isinstance(found, dict) and isinstance(found.get("editor"), str) else None

    def tool_unreal_mcp(
        self,
        turn: Turn,
        action: str,
        engine_id: str | None = None,
        match: str | None = None,
        names: list[str] | None = None,
        tool: str | None = None,
        arguments: dict[str, Any] | None = None,
    ) -> Result:
        """Run one request of Epic's Unreal MCP: from the catalog where it only reads, or in the engine's open editor.

        What the editor can do is the same in every editor of a release, so
        `toolsets`, `describe`, and `schema` with no `engine_id` are answered
        from the catalog the Unreal skill carries (`catalog_answer`), at once
        and with no machine; with an `engine_id` they ask that editor, whose
        project may add toolsets of its own, and an editor not answering yet
        falls back to the catalog, saying so. `call` always runs in the
        editor: its MCP server listens on the machine's loopback alone, so the
        request runs there, as `selkies-modal-unreal-mcp`, the arguments
        base64-encoded so no JSON is quoted for a shell. What it answers is
        the result: a tool's error, a request it could not make, and an editor
        that is not answering are refusals in its words.

        Raises:
            Refused: 404 or 409 for an engine that is not a running Unreal engine of the project, 400
                for a request missing what its action needs or one the editor refused, 409 where the
                editor's MCP server does not answer a `call`, and as `catalog_answer` does.
        """
        if action not in UNREAL_MCP_ACTIONS:
            raise Refused(400, f"`action` is one of {', '.join(UNREAL_MCP_ACTIONS)}.")
        if action in UNREAL_MCP_READS and not (engine_id or "").strip():
            return self.unreal_catalog_result(action, match, names)
        if not (engine_id or "").strip():
            raise Refused(400, "`call` runs in a running Unreal engine's editor: give its engine_id.")
        row = self.sessions.running_unreal(turn.user, turn.project_id, engine_id)
        argv = ["selkies-modal-unreal-mcp", UNREAL_MCP_ACTIONS[action]]
        if action == "toolsets" and (match or "").strip():
            argv += ["--match", *match.split()]
        elif action in ("describe", "schema"):
            if not names:
                raise Refused(400, f"`{action}` needs `names`: {'toolsets' if action == 'describe' else 'tools by full name'}.")
            argv += names
        elif action == "call":
            if not (tool or "").strip():
                raise Refused(400, "`call` needs `tool`, the tool's full name, Toolset.Tool.")
            encoded = base64.b64encode(json.dumps(arguments or {}).encode()).decode()
            argv += [tool.strip(), "--arguments-base64", encoded]
        # An editor still opening is waited for on the machine (readiness.py), a call longer than a read, which the catalog answers
        argv += ["--wait", str(UNREAL_MCP_CALL_WAIT_SECONDS if action == "call" else UNREAL_MCP_READ_WAIT_SECONDS)]
        status, output = self.sessions.launcher.exec(row["sandbox_id"], shlex.join(argv), EXEC_SECONDS)
        lines = output.strip().splitlines()
        try:
            answer = json.loads(lines[-1]) if lines else {}
        except json.JSONDecodeError:
            answer = {"ok": False, "error": output.strip()[-600:] or f"the Unreal MCP client ended with status {status}"}
        if status == UNREAL_MCP_CLOSED and action in UNREAL_MCP_READS and unreal_mcp_catalog():
            closed = answer.get("error") or "The Unreal Editor's MCP server is not answering yet."
            result = self.unreal_catalog_result(action, match, names)
            result.content = json.dumps({**json.loads(str(result.content)), "editor": closed})
            return result
        if status == UNREAL_MCP_CLOSED:
            editor = answer.get("editor") if isinstance(answer.get("editor"), dict) else None
            said = editor_note(editor) if editor else ""
            raise Refused(409, f"{answer.get('error') or 'The Unreal Editor is not answering.'} {said}".strip())
        if status != 0 or not answer.get("ok"):
            said = answer.get("error") or answer.get("text") or f"the request ended with status {status}"
            raise Refused(400, f"{tool or action}: {said}")
        if action == "toolsets":
            summary = f"{answer.get('count')} Unreal Editor toolsets" + (f" for “{match.strip()}”" if (match or "").strip() else "")
        elif action == "call":
            summary = f"Unreal Editor: {tool.strip().rsplit('.', 1)[-1]}" + (f", {len(answer['files'])} file(s)" if answer.get("files") else "")
        else:
            summary = f"Unreal Editor tools: {', '.join(name.rsplit('.', 1)[-1] for name in names or [])}"
        return Result(json.dumps(answer), summary[:200])

    @staticmethod
    def unreal_catalog_result(action: str, match: str | None, names: list[str] | None) -> Result:
        """`unreal_mcp`'s answer from the catalog (`catalog_answer`), with its line for the page."""
        answer = catalog_answer(unreal_mcp_catalog(), action, match, names)
        if action == "toolsets":
            summary = f"{answer['count']} Unreal Editor toolsets" + (f" for “{match.strip()}”" if (match or "").strip() else "")
        else:
            summary = f"Unreal Editor tools: {', '.join(name.rsplit('.', 1)[-1] for name in names or [])}"
        return Result(json.dumps(answer)[:OUTPUT_LIMIT], summary[:200])
