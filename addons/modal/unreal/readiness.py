# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""How far the Unreal Editor on this machine is, and a bounded wait for it, for every command that needs it.

The editor takes a while to be useful: the project's C++ modules build first
where it has any, then the editor starts (54 to 83 s for a project of a few
thousand assets on a T4, from its own log's "Total Editor Startup Time"), its
MCP server answering about 55 s after launch and its Remote Control a moment
later, and shaders go on compiling in the background for minutes after that.
A command that needs the editor waits here instead of failing, or instead of
the agent writing a loop of its own around `curl`:

- **`state`** reads what this machine says, cheaply and without waiting:
  whether the editor job runs here (`selkies-modal-job status unreal-editor`,
  whose record of another machine never reads as running), the project it
  was started on (`/tmp/selkies-modal/unreal-project`, this machine's own),
  which of the build, the editor, and a shader compiler run, and whether its
  MCP server and its Remote Control answer. With no editor here, the
  project's record (`.moody/open.json`, `selkies-modal-keep`) and the clone
  at start say whether one is about to reopen, so "nothing is open" is told
  apart from "it opens after the clone".
- **`wait`** polls that until what the caller needs answers (`mcp`, or
  `remote_control`), the time given runs out, or there is nothing to wait
  for: no editor open or opening. What it waited on is said every
  `PROGRESS_SECONDS` on standard error, and what it found is returned, so a
  caller that gave up says what the editor was doing and how long is left.

Ready means answering, not finished: MCP and Remote Control take requests
while shaders compile, so reading the project never waits for them (`phase`
says `compiling shaders` while they do).
"""

from __future__ import annotations

import calendar
import json
import os
import subprocess
import sys
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from pathlib import Path

JOB = "unreal-editor"
OPEN_PROJECT = Path(os.environ.get("SELKIES_MODAL_UNREAL_OPEN_PROJECT", "/tmp/selkies-modal/unreal-project"))
KEEP_LOG = Path(os.environ.get("SELKIES_MODAL_KEEP_LOG", "/tmp/selkies-modal/keep.log"))
MCP_URL = os.environ.get("MOODY_UNREAL_MCP_URL", "http://127.0.0.1:8000/mcp")
REMOTE_CONTROL = os.environ.get("MOODY_UNREAL_REMOTE_CONTROL", "http://127.0.0.1:30010").rstrip("/")
# When the editor's MCP server answers after its job starts, measured on a T4 (its log: about 55 s after launch)
MCP_TYPICAL_SECONDS = 60
# How often the wait asks again, and how often it says what it is waiting on
POLL_SECONDS = 3.0
PROGRESS_SECONDS = 15.0
# How long one check of an answering server may take
CHECK_SECONDS = 2.0
# The processes of each phase, as their command lines name them
EDITOR_PROCESS = "Binaries/Linux/UnrealEditor( |$)"
BUILD_PROCESS = "UnrealBuildTool|Build/BatchFiles/Linux/Build.sh"
SHADER_PROCESS = "Binaries/Linux/ShaderCompileWorker"


def command(*argv: str, seconds: float = 10.0) -> str:
    """What a command printed, or nothing where it failed or is not on this machine."""
    try:
        done = subprocess.run(argv, capture_output=True, text=True, timeout=seconds, check=False)
    except (OSError, subprocess.TimeoutExpired):
        return ""
    return done.stdout if done.returncode == 0 else ""


def running(pattern: str) -> bool:
    """Whether a process whose command line matches `pattern` runs on this machine."""
    try:
        return subprocess.run(["pgrep", "-f", pattern], capture_output=True, timeout=5, check=False).returncode == 0
    except (OSError, subprocess.TimeoutExpired):
        return False


def editor_job() -> dict[str, str]:
    """The editor job's state as `selkies-modal-job` reports it here (`running` only for this machine's), and when it started."""
    fields = command("selkies-modal-job", "status", JOB).strip().split("\t")
    state = fields[1] if len(fields) > 1 else ""
    started = fields[2].removeprefix("started ").strip() if len(fields) > 2 else ""
    return {"state": state, "started": started}


def seconds_since(stamp: str) -> int | None:
    """Whole seconds since a UTC time as `selkies-modal-job` writes it (`2026-12-01T21:44:17Z`), or None."""
    try:
        return max(0, int(time.time() - calendar.timegm(time.strptime(stamp, "%Y-%m-%dT%H:%M:%SZ"))))
    except ValueError:
        return None


def mcp_answers() -> bool:
    """Whether the editor's MCP server takes a session now; the session it opens is ended at once."""
    body = {
        "jsonrpc": "2.0", "id": 1, "method": "initialize",
        "params": {"protocolVersion": "2025-06-18", "capabilities": {}, "clientInfo": {"name": "moody-readiness", "version": "1"}},
    }
    request = urllib.request.Request(
        MCP_URL, data=json.dumps(body).encode(), method="POST",
        headers={"Content-Type": "application/json", "Accept": "application/json, text/event-stream"},
    )
    try:
        with urllib.request.urlopen(request, timeout=CHECK_SECONDS) as answer:
            session = answer.headers.get("Mcp-Session-Id")
            answer.read()
    except (urllib.error.URLError, ConnectionError, TimeoutError, OSError):
        return False
    if session:
        ending = urllib.request.Request(MCP_URL, method="DELETE", headers={"Mcp-Session-Id": session})
        try:
            urllib.request.urlopen(ending, timeout=CHECK_SECONDS).read()
        except (urllib.error.URLError, ConnectionError, TimeoutError, OSError):
            pass
    return True


def remote_control_answers() -> bool:
    """Whether the editor's Remote Control answers now."""
    try:
        with urllib.request.urlopen(f"{REMOTE_CONTROL}/remote/info", timeout=CHECK_SECONDS) as answer:
            return answer.status == 200
    except (urllib.error.URLError, ConnectionError, TimeoutError, OSError):
        return False


def kept_record() -> dict:
    """The project's record of what its last session of this app had open (`selkies-modal-keep`), or nothing."""
    folder = command("selkies-modal-project").strip()
    if not folder:
        return {}
    try:
        record = json.loads((Path(folder) / ".moody" / "open.json").read_text())
    except (OSError, ValueError):
        return {}
    if not isinstance(record, dict) or record.get("app") not in (None, "", os.environ.get("SELKIES_MODAL_APP", "unreal")):
        return {}
    return record


def clone_state() -> str:
    """The clone at start's state (`cloning`, `done`, `failed`), where the session clones a repository, or nothing."""
    if not os.environ.get("MOODY_GIT_REPO"):
        return ""
    try:
        return str(json.loads(command("selkies-modal-unreal-clone", "--status") or "{}").get("state") or "")
    except ValueError:
        return ""


def reopen_said() -> str:
    """The last line the reopen at start wrote about the editor, or nothing yet."""
    try:
        lines = KEEP_LOG.read_text(errors="replace").splitlines()
    except OSError:
        return ""
    return next((line for line in reversed(lines) if "reopen" in line and "Blender" not in line and "GitHub" not in line), "")


def state() -> dict:
    """What this machine says of its editor now: whether it is open, opening, reopening, ended, or not open, and why.

    The fields are `editor`, `project` (its name) and `project_path`, `phase`,
    `mcp` and `remote_control` (whether each answers), `seconds` since the
    editor's job started, `ready_in_seconds` (about how long until MCP answers,
    where that can be told), and `detail`, a sentence saying it all.
    """
    job = editor_job()
    found: dict = {"editor": "not_open", "project": None, "project_path": None, "phase": "", "mcp": False,
                   "remote_control": False, "seconds": None, "ready_in_seconds": None, "detail": ""}
    if job["state"] == "running":
        path = OPEN_PROJECT.read_text().strip() if OPEN_PROJECT.exists() else ""
        name = Path(path).stem if path else "the project"
        elapsed = seconds_since(job["started"])
        mcp, remote = mcp_answers(), remote_control_answers()
        shaders = running(SHADER_PROCESS)
        found.update(project=name if path else None, project_path=path or None, mcp=mcp, remote_control=remote, seconds=elapsed)
        if mcp or remote:
            found.update(editor="open", phase="compiling shaders" if shaders else "ready")
            found["detail"] = f"The Unreal Editor is open on {name}" + (
                "; shaders are still compiling in the background, which does not hold up reading or editing the project."
                if shaders else "."
            )
        elif running(BUILD_PROCESS) and not running(EDITOR_PROCESS):
            found.update(editor="opening", phase="building C++ modules")
            found["detail"] = f"{name} is building its C++ modules before the editor starts, which takes longest the first time."
        else:
            left = max(10, MCP_TYPICAL_SECONDS - elapsed) if elapsed is not None else None
            found.update(editor="opening", phase="starting the editor", ready_in_seconds=left)
            found["detail"] = f"The Unreal Editor is starting on {name}" + (f", {elapsed} s so far" if elapsed is not None else "") + (
                f"; it usually answers in about {left} s more." if left is not None else "."
            )
        return found
    record = kept_record()
    project = (record.get("unreal") or {}).get("project") if isinstance(record.get("unreal"), dict) else None
    ended_here = job["state"] and "another machine" not in job["state"] and not job["state"].startswith("not running")
    if ended_here:
        found.update(editor="ended", phase=job["state"])
        found["detail"] = f"The Unreal Editor ended on this machine ({job['state']}); selkies-modal-unreal-open opens a project again."
        return found
    if project:
        name = Path(project).stem
        found.update(project=name, project_path=project)
        said, clone = reopen_said(), clone_state()
        if "did not reopen" in said:
            found["detail"] = f"{name} did not reopen as the session started ({said}); selkies-modal-unreal-open opens it."
        elif clone == "cloning":
            found.update(editor="reopening", phase="waiting for the clone", ready_in_seconds=MCP_TYPICAL_SECONDS)
            found["detail"] = f"{name} reopens once the repository's clone is up to date, then takes about a minute to answer."
        elif not said:
            found.update(editor="reopening", phase="about to reopen", ready_in_seconds=MCP_TYPICAL_SECONDS)
            found["detail"] = f"{name} is about to reopen, as the last session left it, and takes about a minute to answer."
        else:
            found["detail"] = f"No project is open in the Unreal Editor on this machine; selkies-modal-unreal-open opens {name}."
        return found
    found["detail"] = "No project is open in the Unreal Editor on this machine; selkies-modal-unreal-open opens one."
    return found


def ready(found: dict, need: str) -> bool:
    """Whether what a caller needs (`mcp` or `remote_control`) answers in a state."""
    return bool(found.get(need))


def wait(seconds: float, need: str = "mcp", say: Callable[[str], None] | None = None) -> dict:
    """Wait up to `seconds` for the editor to answer as `need` says, and return the state it ended on.

    It returns at once where the editor answers already, and where nothing is
    open or opening (`not_open`, `ended`), since nothing would come of waiting.
    """
    say = say or (lambda line: print(f"selkies-modal-unreal: {line}", file=sys.stderr, flush=True))
    deadline = time.monotonic() + max(0.0, seconds)
    said_at = time.monotonic()
    while True:
        found = state()
        if ready(found, need) or found["editor"] in ("not_open", "ended") or time.monotonic() >= deadline:
            return found
        if time.monotonic() - said_at >= PROGRESS_SECONDS:
            say(f"waiting for the Unreal Editor: {found['detail']}")
            said_at = time.monotonic()
        time.sleep(min(POLL_SECONDS, max(0.0, deadline - time.monotonic())))
