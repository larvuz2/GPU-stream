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

**Editor or daemon.** `selkies-modal-unreal-open` opens a project in the
streamed editor on a GPU machine and in Moody's MCP daemon elsewhere, and
writes which to `/tmp/selkies-modal/unreal-mode` (`OPEN_MODE`). Both run as
the same job and serve MCP on the same port, so everything here reads them
alike; `mode` names which (`headless`, `editor`, or None where nothing was
opened on this machine), `picture` what the person sees of it (`none` for the
daemon, `stream` for the editor), and the editor's process is the daemon's
`UnrealEditor-Cmd` in `headless` mode (`editor_process`). The daemon writes the
same log as the editor, and says it has started with its own line
(`STARTED`).

**What the editor is doing, asking it nothing** (`activity`). An editor whose
game thread is building what a project just brought in (textures, meshes and
their distance fields, shaders) takes no call for minutes, and a call that
times out cannot tell that from a dialog, a hang, a crash, or no editor. So
the editor's own log (`<project>.log` under the project's `Saved/Logs`, else
the newest there) is read instead, its last `TAIL_BYTES`, with whether its job
runs: how long since the log last grew, how many lines each log category wrote
in the last minute of it (`BUILDS` names the ones that mean a build in plain
words), whether the editor got past its start (its "Total Editor Startup Time"
line, or a line of a frame past the first, the second bracket of every line),
and the first line of a crash (`CRASH`, the engine's own lines alone, so a
script's output cannot read as one). That reads as one of `not_open`,
`opening`, `idle`, `busy` (with what), `silent` (its log still for
`SILENT_SECONDS`, no C++ build and no shader compiler running, and no answer:
a long call running in it, which writes nothing to the log, a dialog waiting
for an answer, or a hang, which the log cannot tell apart; an editor stuck
before its start, on a dialog on its first frame, reads so too), and `crashed`
(with the fatal line), in milliseconds and whatever the editor is doing. While
its job runs, a crash line reads as `crashed` only when the editor does not
answer, since an editor that answers is not down whatever its log says; once
the job has ended, a crash in this run's log is `crashed` without asking
anything. `state` carries it (`activity` and its fields, `detail` its
sentence), and a call that times out says it (`editor.py`, `render.py`).

A still log alone does not mean a hang. Measured on the first open of a map
fetched from a game's branch, on a T4's four cores: the editor wrote
`LogTexture` and `LogMeshUtilities` lines for six minutes on one frame, then
nothing for four while its four shader compilers worked through 2,823
shaders, and took no call in all ten. So a running `ShaderCompileWorker`
reads as busy whatever the log does; the workers end soon after their last
job, so they are not there beside a dialog. That run then ended in a crash
whose lines `CRASH` matches (`appError called: Assertion failed:`, the
`=== Critical error: ===` banner, `Unhandled Exception: SIGSEGV`).

The editor renames its last run's log as it starts and writes a new one, so a
log last written before this machine's editor job started is the run
before's, a crash in it included, and is not read.
"""

from __future__ import annotations

import calendar
import json
import os
import re
import subprocess
import sys
import time
import urllib.error
import urllib.request
from collections.abc import Callable
from pathlib import Path

JOB = "unreal-editor"
OPEN_PROJECT = Path(os.environ.get("SELKIES_MODAL_UNREAL_OPEN_PROJECT", "/tmp/selkies-modal/unreal-project"))
OPEN_MODE = Path(os.environ.get("SELKIES_MODAL_UNREAL_OPEN_MODE", "/tmp/selkies-modal/unreal-mode"))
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
DAEMON_PROCESS = "Binaries/Linux/UnrealEditor-Cmd .*-run=McpDaemon"
BUILD_PROCESS = "UnrealBuildTool|Build/BatchFiles/Linux/Build.sh"
SHADER_PROCESS = "Binaries/Linux/ShaderCompileWorker"
# How much of the end of the editor's log is read: more than a minute of a build's lines, read in milliseconds
TAIL_BYTES = 2 * 1024**2
# The span of the log's newest lines whose categories are counted
WINDOW_SECONDS = 60
# How long an editor that does not answer may keep its log still before it reads as silent rather than busy
SILENT_SECONDS = 120
# How many of the busiest categories a reading names
CATEGORIES_MOST = 8
# A line of the editor's log: `[2026.12.01-04.39.25:951][ 42]LogTexture: Display: ...`, its time, frame, and category
LOG_LINE = re.compile(r"^\[(\d{4}\.\d\d\.\d\d-\d\d\.\d\d\.\d\d):(\d{3})\]\[\s*(\d+)\]([A-Za-z0-9_]+):")
# The lines the editor and the daemon write once they have started
STARTED = ("Total Editor Startup Time", "MCP daemon ready")
# What the person sees of the project, by how it was opened
PICTURES = {"headless": "none", "editor": "stream"}
# The lines of a crash, its time and frame taken off: the engine's own (`LogCore`) error, banner, assertion, or fatal error,
# and the crash handler's unprefixed exception, assertion, and fatal error, which a script's output under its own
# category never matches
CRASH = re.compile(r"LogCore:.*(?:appError called|=== Critical error: ===|Assertion failed:|Fatal error)"
                   r"|Unhandled Exception: SIG|Assertion failed:|Fatal error")
# The log categories that mean the editor is building content, by the plain name a reading gives them: the ones the
# measured build wrote, by their whole names (every start writes `LogTextureFormatASTC` lines, which are no build)
BUILDS = (("textures", frozenset({"LogTexture"})), ("meshes", frozenset({"LogStaticMesh", "LogMeshUtilities"})),
          ("shaders", frozenset({"LogShaderCompilers"})))


# What a command that looks at the editor's picture answers where the project is open in the daemon, which has none
NEEDS_EDITOR = "This needs the Unreal Editor's picture, which runs on a GPU machine; open the Unreal Editor to do it."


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


def open_mode() -> str | None:
    """How this machine's project was opened (`headless` or `editor`), or None where none was opened here."""
    try:
        said = OPEN_MODE.read_text().strip()
    except OSError:
        return None
    return said if said in PICTURES else None


def editor_process(mode: str | None) -> str:
    """The command line of the process that is the editor in `mode`: the daemon's `UnrealEditor-Cmd` in `headless`."""
    return DAEMON_PROCESS if mode == "headless" else EDITOR_PROCESS


def editor_job() -> dict[str, str]:
    """The editor job's state as `selkies-modal-job` reports it here (`running` only for this machine's), and when it started."""
    fields = command("selkies-modal-job", "status", JOB).strip().split("\t")
    state = fields[1] if len(fields) > 1 else ""
    started = fields[2].removeprefix("started ").strip() if len(fields) > 2 else ""
    return {"state": state, "started": started}


def started_at(job: dict[str, str]) -> float | None:
    """When a running editor job started, as seconds since the epoch, or None where it does not run or does not say."""
    try:
        return float(calendar.timegm(time.strptime(job["started"], "%Y-%m-%dT%H:%M:%SZ"))) if job["state"] == "running" else None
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


def editor_log(project_path: str) -> Path | None:
    """The editor's log of this run, or None where there is none yet.

    It is the log named for the project file (`Capystone.log` for
    `Capystone.uproject`) under the project's `Saved/Logs`, else the newest
    log there: another one there, such as a browser component's, can be
    written after the editor's.
    """
    if not project_path:
        return None
    folder = Path(project_path).parent / "Saved" / "Logs"
    own = folder / f"{Path(project_path).stem}.log"
    if own.is_file():
        return own
    logs = list(folder.glob("*.log"))
    try:
        return max(logs, key=lambda log: log.stat().st_mtime) if logs else None
    except OSError:
        return None


def log_reading(log: Path | None, since: float | None = None) -> dict:
    """What the end of the editor's log says: seconds since it grew, its last minute's categories, its start, and a crash.

    The fields are `log_seconds`, `log_categories` (lines per category over
    the minute ending at its newest line, busiest first), `building` (the plain
    names of `BUILDS` among them), `started`, and `fatal`, the first line of a
    crash that says what it was (the line after Unreal's banner where the
    banner comes first), without its time and frame. A log last written
    before `since`, when the running editor's job started, is an earlier
    run's and reads as no log.
    """
    found: dict = {"log_seconds": None, "log_categories": {}, "building": [], "started": False, "fatal": None}
    try:
        grown = log.stat() if log else None
        if grown is None or (since is not None and grown.st_mtime < since):
            return found
        with log.open("rb") as read:
            read.seek(max(0, grown.st_size - TAIL_BYTES))
            text = read.read().decode("utf-8", "replace")
    except OSError:
        return found
    found["log_seconds"] = max(0, round(time.time() - grown.st_mtime))
    lines = text.splitlines()
    stamped = []
    for line in lines:
        match = LOG_LINE.match(line)
        if match:
            at = calendar.timegm(time.strptime(match[1], "%Y.%m.%d-%H.%M.%S")) + int(match[2]) / 1000
            stamped.append((at, int(match[3]), match[4]))
    found["started"] = any(line in text for line in STARTED) or any(frame > 0 for _, frame, _ in stamped)
    counts: dict[str, int] = {}
    for at, _, category in stamped:
        if at >= stamped[-1][0] - WINDOW_SECONDS:
            counts[category] = counts.get(category, 0) + 1
    found["log_categories"] = dict(sorted(counts.items(), key=lambda item: -item[1])[:CATEGORIES_MOST])
    found["building"] = [name for name, categories in BUILDS if categories & counts.keys()]
    plain = [re.sub(r"^\[[^\]]*\]\[[^\]]*\]", "", line).strip() for line in lines]
    for index, line in enumerate(plain):
        if CRASH.match(line):
            said = [rest for rest in plain[index + 1:] if rest and "Critical error" not in rest][:1] if "Critical error" in line else []
            found["fatal"] = (said or [line])[0][:300]
            break
    return found


def classify(reading: dict, running: bool, answering: bool, compiling: bool = False, cpp: bool = False) -> tuple[str, str]:
    """What a log reading means, as `activity` names it, and one plain sentence saying so.

    `running` is whether the editor's job runs here, `answering` whether the
    editor answered a call, and `compiling` and `cpp` whether a shader
    compiler or a C++ build runs, which is work the log may say nothing of.
    No call runs in an editor before its first frame, so a still log there
    is said as what a start does in silence (reading a large project's
    assets, loading its shaders), a dialog on that frame, or a hang.
    """
    building = reading["building"] + (["shaders"] if compiling and "shaders" not in reading["building"] else [])
    still, what = reading["log_seconds"], ", ".join(building)
    moving = still is not None and still < SILENT_SECONDS
    if reading["fatal"] and not (running and answering):
        return "crashed", (f"The Unreal Editor crashed: {reading['fatal']} Restart it: selkies-modal-job stop {JOB}, "
                           "then open the project again.")
    if not running:
        return "not_open", "No Unreal Editor runs on this machine."
    if answering:
        if what:
            return "busy", (f"The Unreal Editor answers while it builds {what} in the background, which does not hold up "
                            "reading or editing the project.")
        return "idle", "The Unreal Editor is open and answers."
    if not reading["started"] and (still is None or moving or compiling or cpp):
        return "opening", "The Unreal Editor is still opening" + (f"; its log moved {still} s ago." if still is not None else ".")
    if compiling or moving:
        doing = f"building {what}" if what else f"working (its log: {', '.join(list(reading['log_categories'])[:3])})"
        proof = f"its log moved {still} s ago" if moving else "its shader compilers are running"
        return "busy", f"The Unreal Editor is busy {doing} and takes no call until it finishes; {proof}, so it is moving."
    if not reading["started"]:
        return "silent", (f"The Unreal Editor has not reached its first frame and its log has been still for {still} s: it "
                          "may be reading a large project's assets or loading its shaders, which write no log for minutes, "
                          "a dialog may be waiting on its first frame (the Unreal view shows it), or it hangs; the log "
                          "cannot tell which.")
    return "silent", (f"The Unreal Editor does not answer and its log has been still for {still} s: a long call may still be "
                      "running in it (a script writes nothing to the log), a dialog may be waiting for an answer (the Unreal "
                      "view shows it), or it hangs; the log cannot tell which.")


def activity(answering: bool = False) -> dict:
    """What the editor is doing by its job and its log alone, asking it nothing (the module docblock).

    `answering` is whether it answered the caller: a call that timed out did
    not. The fields are `log_reading`'s, `activity`, and `sentence`.
    """
    job = editor_job()
    path = OPEN_PROJECT.read_text().strip() if OPEN_PROJECT.exists() else ""
    reading = log_reading(editor_log(path), started_at(job))
    here = job["state"] == "running"
    reading["activity"], reading["sentence"] = classify(
        reading, here, answering, here and running(SHADER_PROCESS), here and running(BUILD_PROCESS))
    return reading


def overdue_said(reading: dict) -> str:
    """What a start that has outrun `MCP_TYPICAL_SECONDS` is doing, by its log, with no time promised for it.

    A start is measured against a project of ordinary size. One that links
    a whole game's content is indexed asset by asset before its first frame,
    for many minutes, and a report that kept saying "about 10 s more" through
    all of them had its caller wait on it in silence. So past the usual time
    the report says the start is late, whether the log still moves and with
    what, and what makes a start that long.
    """
    still, busiest = reading["log_seconds"], ", ".join(list(reading["log_categories"])[:3])
    moving = "It has written no log yet" if still is None else f"Its log moved {still} s ago" + (f" ({busiest})" if busiest else "")
    return (
        f"That is past the {MCP_TYPICAL_SECONDS} s a start usually takes, and it has not reached its first frame. {moving}. "
        "The editor indexes every asset under the project's Content folder before it answers, so a project that holds a "
        "whole game's content takes many minutes the first time, and no time can be given for it."
    )


def state() -> dict:
    """What this machine says of its editor now: whether it is open, opening, reopening, ended, or not open, and why.

    Its fields are `reading`'s. Where the project was opened in the daemon, the sentences name what runs as Unreal
    Engine rather than the Unreal Editor, since there is no editor to see (`said_for`).
    """
    found = reading()
    if found["mode"] == "headless":
        found["detail"] = said_for(found["detail"])
    return found


def said_for(sentence: str) -> str:
    """A sentence about the editor said of the daemon, which is Unreal Engine with no editor on screen."""
    return sentence.replace("The Unreal Editor", "Unreal Engine").replace("the Unreal Editor", "Unreal Engine")


def reading() -> dict:
    """What this machine says of its editor now, worded for the streamed editor (`state` says it for either).

    The fields are `editor`, `project` (its name) and `project_path`, `phase`,
    `mode` and `picture` (how it was opened, and what the person sees of it;
    the module docblock), `mcp` and `remote_control` (whether each answers), `seconds` since the
    editor's job started, `ready_in_seconds` (about how long until MCP answers,
    where that can be told), `overdue` (a start that has outrun its usual
    time, which is given no estimate: `overdue_said`), and `detail`, a
    sentence saying it all; then
    what its log says (`log_reading`'s fields, and `activity`), which keeps an
    open editor that does not answer from reading as one still opening, one
    stuck before its start from reading as one about to answer, and a
    crashed one from being waited for (`editor` reads `ended`, `phase`
    `crashed`, without asking it once its job has ended).
    """
    job = editor_job()
    path = OPEN_PROJECT.read_text().strip() if OPEN_PROJECT.exists() else ""
    since = started_at(job)
    reading = log_reading(editor_log(path), since)
    here = job["state"] == "running"
    shaders, cpp = here and running(SHADER_PROCESS), here and running(BUILD_PROCESS)
    mcp, remote = (mcp_answers(), remote_control_answers()) if here else (False, False)
    mode = open_mode()
    found: dict = {"editor": "not_open", "project": None, "project_path": None, "phase": "", "mode": mode,
                   "picture": PICTURES.get(mode or ""), "mcp": False,
                   "remote_control": False, "seconds": None, "ready_in_seconds": None, "overdue": False, "detail": "",
                   **{key: reading[key] for key in ("log_seconds", "log_categories", "building", "fatal")}}
    found["activity"], said = classify(reading, here, mcp or remote, shaders, cpp)
    if found["activity"] == "crashed":
        found.update(editor="ended", phase="crashed", project=Path(path).stem if path else None, project_path=path or None, detail=said)
        return found
    if here:
        name = Path(path).stem if path else "the project"
        elapsed = max(0, int(time.time() - since)) if since is not None else None
        found.update(project=name if path else None, project_path=path or None, mcp=mcp, remote_control=remote, seconds=elapsed)
        if mcp or remote:
            found.update(editor="open", phase="compiling shaders" if shaders else "ready")
            found["detail"] = f"The Unreal Editor is open on {name}." + (f" {said}" if found["activity"] == "busy" else "")
        elif cpp and not running(editor_process(mode)):
            found.update(editor="opening", phase="building C++ modules", activity="opening")
            found["detail"] = f"{name} is building its C++ modules before the editor starts, which takes longest the first time."
        elif reading["started"] or found["activity"] == "silent":
            found.update(editor="open", phase="busy" if found["activity"] == "busy" else "not answering", detail=said)
        else:
            overdue = elapsed is not None and elapsed > MCP_TYPICAL_SECONDS
            left = None if elapsed is None or overdue else max(10, MCP_TYPICAL_SECONDS - elapsed)
            found.update(editor="opening", phase="starting the daemon" if mode == "headless" else "starting the editor",
                         ready_in_seconds=left, overdue=overdue)
            found["detail"] = f"The Unreal Editor is starting on {name}" + (f", {elapsed} s so far" if elapsed is not None else "") + (
                f"; it usually answers in about {left} s more." if left is not None else f". {overdue_said(reading)}" if overdue else "."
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
            found.update(editor="reopening", phase="waiting for the clone", ready_in_seconds=MCP_TYPICAL_SECONDS, activity="opening")
            found["detail"] = f"{name} reopens once the repository's clone is up to date, then takes about a minute to answer."
        elif not said:
            found.update(editor="reopening", phase="about to reopen", ready_in_seconds=MCP_TYPICAL_SECONDS, activity="opening")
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
            say(f"waiting for {'Unreal Engine' if found['mode'] == 'headless' else 'the Unreal Editor'}: {found['detail']}")
            said_at = time.monotonic()
        time.sleep(min(POLL_SECONDS, max(0.0, deadline - time.monotonic())))
