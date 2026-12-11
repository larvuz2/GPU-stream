#!/usr/bin/env python3
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Moody's Unreal tools, for the project open in this machine's Unreal Editor.

    selkies-modal-unreal-tool catalog [--limit N]
    selkies-modal-unreal-tool turntable ASSET [--seconds S] [--animation ANIM]
    selkies-modal-unreal-tool anim-sheet SKELETAL_MESH [--limit N]
    selkies-modal-unreal-tool shot CHARACTER [--animation ANIM] [--move MOVE] [--seconds S] [--at stage|player_start|X,Y,Z] [--travel CM] [--name NAME]
    selkies-modal-unreal-tool flythrough [--seconds S]
    selkies-modal-unreal-tool still SEQUENCE [--frame N]
    selkies-modal-unreal-tool looks SEQUENCE [--frame N] [--moods warm,cool,night,noir]
    selkies-modal-unreal-tool import FILE...
    selkies-modal-unreal-tool playtest [--seconds S] [--rate PICTURES_PER_SECOND] [--at X,Y,Z] [--console COMMAND]...
    selkies-modal-unreal-tool health
    selkies-modal-unreal-tool fetch ASSET --branch BRANCH [--overwrite] [--look] [--seconds S]
    selkies-modal-unreal-tool keep [--quit]
    selkies-modal-unreal-tool handover --nonce HEX32
    selkies-modal-unreal-tool web-publish --project-id ID [--if-changed] [--keep BUILD]...
    selkies-modal-unreal-tool new TEMPLATE NAME [--play]

Each runs its part inside the editor (`moody_unreal.py`, through the editor's
Remote Control API, `editor.py`) and finishes here: a glimpse rendered and
encoded (`render.py`), pictures laid out on a contact sheet, files converted
before Unreal imports them, a report written. Everything it writes goes under
`renders/` in the project folder (`selkies-modal-project`), where the agent's
`preview` shows it and `library_keep` keeps it. The last line it prints is one
line of JSON: what it made and where.

- `catalog`: a picture of each character and prop, one contact sheet of each
  kind (`renders/catalog/characters.png`, `props.png`), and the levels by name.
- `turntable`, `anim-sheet`, `shot`, `flythrough`: a sequence under
  `/Game/Moody/Sequences`, rendered as a glimpse, with the minutes its full
  render would take (`selkies-modal-unreal-render SEQUENCE --final` renders it).
  A glimpse is captured in the editor's world (`sequence_capture.py`), so it
  runs no game and works whatever the project's Blueprints do.
- `still`: one frame of a sequence at 3840x2160 with the cinematic settings,
  the middle one unless given.
- `looks`: one frame of a sequence under each mood, side by side, labeled,
  each mood's copy of the sequence kept for its full render.
- `import`: files of the project folder as assets under `/Game/Moody/Imported`.
  WebP and AVIF pictures are made PNG and MP3, M4A, and AAC sounds WAV first,
  since Unreal's importers do not read them.
- `playtest`: the open level played in the editor for a while, the player
  walking by itself, filmed from its camera into a video, with the editor's
  frame rate meanwhile, how far the player got, the errors and warnings the
  editor logged while it played (the whole of that log in
  `renders/playtest.log`), and a verdict, `passed` or `problems` with why. A
  scenario makes it repeatable after a fix: `--at` is where the player starts,
  and each `--console` a command run as play begins.
- `health`: a report (`renders/health.md`) of what the project holds, the
  references that lead nowhere, missing meshes and plugins, the heaviest
  assets, and the errors in the editor's log.
- `fetch`: an asset of another branch of the game's repository, with every
  package it references, written into the open project at their paths on that
  branch and loaded in the editor (`fetch.py` says how, without checking
  anything out). `--look` leaves out what does not change how it looks
  (Blueprints, sounds, animation sequences) and lists it; the walk says each
  round on standard error and stops cleanly after `--seconds`.
- `keep`: every change the editor holds unsaved saved, a level that never had
  a file under `/Game/Moody/Kept`, and the open project and level named, which
  is what a session does as it ends so the next one reopens them
  (`selkies-modal-keep`); `--quit` has the editor quit after and waits, up to
  `QUIT_SECONDS`, for its job to end (`ended` says whether it did).
- `handover`: what a machine does before another machine takes its project
  over (a machine with a GPU for the editor's picture, or back): everything
  saved as `keep` saves it, the project and level recorded in
  `.moody/open.json` for the next machine's reopen, the engine quit and its
  job waited for, up to `QUIT_SECONDS`, and `.moody/handover.json` written in
  the project folder with the `--nonce` the control plane gave, which it waits
  to see in its own view of the Volume before it starts the next machine. Its
  one line is `ok`, `project`, `level`, `nonce`, `seconds`; where the save
  failed, `ok` false and `error`, status 1, with the engine left running and
  nothing lost; where the engine did not quit in time, the same, after the
  save; a nonce that is not 32 hexadecimal digits is status 2.
- `web-publish`: the session's project packaged for the browser and put in
  the workspace as `web/<project id>/<build id>/`, the site Moody's public
  link serves; `--if-changed` answers at once where nothing changed since
  the build in place (`web_publish.py` says how, and what it answers).
- `new`: a project named NAME in the session's project folder, made from one
  of the game templates (`templates.json`, `templates.py`): the store's
  pre-built copy for this engine, whose shaders are compiled already, else
  assembled from Epic's template, saying so; Unreal's `.gitignore` and the
  Git LFS `.gitattributes` written beside it; opened in the editor through
  `selkies-modal-unreal-open`; and with `--play`, played in the editor's
  streamed viewport, so the person in the Unreal view controls the player at
  once. NAME is refused unless Unreal takes it as a project name, and so is a
  folder that exists. Its one line of JSON is `ok`, `project_path`,
  `template`, `prebuilt`, `playing`, `mode` and `picture` (as
  `selkies-modal-unreal-mcp status` names them), `seconds` (each phase:
  `copy`, `open`, `play`), and `error`, a plain sentence, where it failed
  (status 1). On a machine with no GPU the project opens in the daemon,
  which has no viewport to play in, so `--play` is passed over there
  (`playing` false, `picture` `none`).

Where the project is open in the daemon (`readiness.open_mode` is `headless`),
the commands that run in the engine reach it through its MCP server: Python
through Epic's Python toolset (`editor.py`), `keep` and `handover` through the
plugin's `headless_save_all` and `headless_shutdown`. The commands that need
the editor's picture (`PICTURE_COMMANDS`) answer that they do with `needs`
`editor` and status 6, so the agent offers to open the Unreal Editor.

Every tool but `keep`, `web-publish`, and `new` first waits for an editor that is still opening, up to
`EDITOR_WAIT_SECONDS`, saying on standard error what it is doing (building,
starting, about to reopen; `readiness.py`), so a tool run just after a project
opens does its work rather than failing. Where no editor is open or opening it
ends at once, saying how to open one. `keep` runs as a session ends, where
waiting would only hold up the end, and `web-publish` publishes the files as
last saved where no editor answers.

Exit status: 0 done, 1 the editor did not do it (not open, or the tool
refused, in the editor's words), 2 an argument that is not one (`handover`'s
nonce), 6 a command that needs the editor's picture asked of the daemon, and
the render statuses of `render.py`.
"""

from __future__ import annotations

import argparse
import json
import math
import os
import re
import shutil
import subprocess
import sys
import time
from collections.abc import Callable
from pathlib import Path
from typing import IO, NamedTuple

HERE = Path(__file__).resolve().parent
sys.path[:0] = ["/usr/local/share/selkies-modal/unreal", "/usr/local/share/selkies-modal", str(HERE), str(HERE.parent)]

from editor import EditorError, answers, run  # noqa: E402
import mcp  # noqa: E402
from render import render_sequence  # noqa: E402
from render_kit import contact_sheet, encode, fail, renders, side_by_side  # noqa: E402
import project_index  # noqa: E402
import readiness  # noqa: E402
import templates  # noqa: E402
import web_publish  # noqa: E402

RESULT_PREFIX = "MOODY_TOOL "
# What Unreal's importers do not read, and what each is made into first
CONVERT_PICTURES = (".webp", ".avif", ".heic")
CONVERT_SOUNDS = (".mp3", ".m4a", ".aac", ".opus")
# How long a playtest may take beyond its own length before it is called stuck
PLAYTEST_GRACE_SECONDS = 120
# What a playtest calls playable: an average frame rate, and one for its slowest frames, below which it says so
PLAYABLE_FPS = 30.0
CHOPPY_FPS = 15.0
# The most errors and warnings of the play log a playtest names; the whole log is in renders/playtest.log
PLAY_LOG_MOST = 25
# How many times `keep` asks a playing editor to end its play session before giving up, two seconds apart
KEEP_TRIES = 10
# What the editor answers while a slow task of its own (loading, compiling) holds its tools, and how long `keep` asks
# again: the editor finishing an open holds them for seconds after it first answers
SLOW_TASK = "running a slow task"
SLOW_TASK_SECONDS = 30.0
# What the health report reads in the editor's log as an error worth naming, at most this many
LOG_ERROR = re.compile(r"(Error|error):.*(Shader|shader|Material|material|Blueprint|Compil|compil|Failed to load|Missing)")
LOG_ERRORS_MOST = 40
# The commands that look at the editor's picture, which the daemon has none of
PICTURE_COMMANDS = frozenset({"catalog", "turntable", "anim-sheet", "shot", "flythrough", "still", "looks", "playtest"})
NEEDS_EDITOR = "This needs the Unreal Editor's picture, which runs on a GPU machine; open the Unreal Editor to do it."
# A hand-over's nonce, which the control plane makes and waits to see in the Volume
NONCE = re.compile(r"[0-9a-f]{32}")
# How long `keep --quit` and `handover` wait for the engine's job to end once it was asked to quit
QUIT_SECONDS = 90.0
JOB = "unreal-editor"


def ask(which: str, /, **arguments: object) -> dict:
    """Run one of `moody_unreal.TOOLS` in the editor and return its answer.

    Raises:
        EditorError: the editor did not run it, or the tool refused, in the editor's words.
    """
    command = f"import moody_unreal\nmoody_unreal.run_json({which!r}, {json.dumps(arguments)!r})\n"
    ran = run(command)
    for line in ran.lines:
        if line.startswith(RESULT_PREFIX):
            answer = json.loads(line[len(RESULT_PREFIX):])
            if "error" in answer:
                raise EditorError(f"The Unreal Editor did not run {which}: {answer['error']}")
            return answer
    raise EditorError(f"The Unreal Editor did not run {which}: {ran.traceback.splitlines()[-1] if ran.traceback else 'it said nothing'}")


def tool(which: str, /, **arguments: object) -> dict:
    """`ask`, ending the command with why where the editor did not run the tool.

    Raises:
        SystemExit: 1 where the editor did not run it or the tool refused.
    """
    try:
        return ask(which, **arguments)
    except EditorError as error:
        fail(1, str(error))


def converted(files: list[str]) -> tuple[list[str], list[dict]]:
    """The files as Unreal's importers read them: WebP and the like made PNG, MP3 and the like made WAV.

    Returns the files to import and those that could not be made so, with why.
    """
    ready, refused = [], []
    for name in files:
        path = Path(name).absolute()
        if not path.is_file():
            refused.append({"file": name, "reason": "no such file"})
            continue
        suffix = path.suffix.lower()
        if suffix in CONVERT_PICTURES:
            target = path.with_suffix(".png")
            try:
                from PIL import Image

                with Image.open(path) as picture:
                    picture.save(target)
                ready.append(str(target))
            except Exception as error:  # a picture Pillow cannot read is refused, not guessed at
                refused.append({"file": name, "reason": f"could not be made PNG: {error}"})
        elif suffix in CONVERT_SOUNDS:
            target = path.with_suffix(".wav")
            made = subprocess.run(["ffmpeg", "-y", "-loglevel", "error", "-i", str(path), str(target)], capture_output=True, text=True)
            if made.returncode == 0:
                ready.append(str(target))
            else:
                refused.append({"file": name, "reason": f"could not be made WAV: {made.stderr.strip()[-200:]}"})
        else:
            ready.append(str(path))
    return ready, refused


def heaviest(content: Path, most: int = 15) -> list[dict]:
    """The largest assets and levels of a project's Content folder, largest first, in megabytes."""
    files = [path for path in content.rglob("*") if path.suffix in (".uasset", ".umap") and path.is_file()]
    files.sort(key=lambda path: path.stat().st_size, reverse=True)
    return [{"file": str(path.relative_to(content)), "mb": round(path.stat().st_size / 1e6, 1)} for path in files[:most]]


def log_errors(logs: Path) -> list[str]:
    """The editor's log lines that report a shader, material, Blueprint, or loading error, each once, newest log first."""
    found: list[str] = []
    for log in sorted(logs.glob("*.log"), key=lambda path: path.stat().st_mtime, reverse=True)[:1]:
        for line in log.read_text(errors="replace").splitlines():
            text = re.sub(r"^\[[^\]]*\]\[[^\]]*\]", "", line).strip()
            if LOG_ERROR.search(text) and text not in found:
                found.append(text[:300])
                if len(found) >= LOG_ERRORS_MOST:
                    return found
    return found


def newest_log(project_dir: Path) -> Path | None:
    """The editor's log of this run, the newest in the project's `Saved/Logs`."""
    logs = sorted((project_dir / "Saved" / "Logs").glob("*.log"), key=lambda path: path.stat().st_mtime, reverse=True)
    return logs[0] if logs else None


def play_log(log: Path | None, offset: int, kept: Path) -> dict[str, list[str]]:
    """The errors and warnings the editor logged after `offset`, each once, the whole of it written to `kept`."""
    if log is None or not log.exists():
        return {"errors": [], "warnings": []}
    with log.open("rb") as read:
        read.seek(min(offset, log.stat().st_size))
        text = read.read().decode("utf-8", "replace")
    kept.write_text(text)
    found: dict[str, list[str]] = {"errors": [], "warnings": []}
    for line in text.splitlines():
        message = re.sub(r"^\[[^\]]*\]\[[^\]]*\]", "", line).strip()
        kind = "errors" if re.search(r"\bError\b:|: error:|Script Msg|Accessed None", message) else "warnings" if "Warning:" in message else ""
        if kind and message[:300] not in found[kind] and len(found[kind]) < PLAY_LOG_MOST:
            found[kind].append(message[:300])
    return found


def playtest_verdict(ended: dict, logged: dict[str, list[str]], failing: list[str]) -> dict:
    """`passed`, or `problems` with each reason in words, from how the play session went."""
    reasons = []
    if not ended.get("success"):
        reasons.append(f"the play session did not end cleanly: {ended.get('error') or 'no reason given'}")
    if logged["errors"]:
        reasons.append(f"{len(logged['errors'])} error(s) in the log while it played")
    if failing:
        reasons.append(f"{len(failing)} Blueprint(s) do not compile and were played past")
    if ended.get("average_fps", 0) < PLAYABLE_FPS:
        reasons.append(f"it ran at {ended.get('average_fps')} fps on average, under {PLAYABLE_FPS:g}")
    if ended.get("low_fps", 0) < CHOPPY_FPS:
        reasons.append(f"its slowest frames ran at {ended.get('low_fps')} fps")
    if ended.get("travelled_m", 0) < 1.0:
        reasons.append("the player did not move")
    return {"verdict": "passed" if not reasons else "problems", "reasons": reasons}


def missing_plugins(project_dir: Path, engine: Path = Path("/opt/unreal/Engine")) -> list[str]:
    """The plugins the project's .uproject turns on that neither the project nor the engine has."""
    uprojects = list(project_dir.glob("*.uproject"))
    if not uprojects:
        return []
    wanted = [p.get("Name") for p in json.loads(uprojects[0].read_text()).get("Plugins", []) if p.get("Enabled", True)]
    have = {path.stem for root in (project_dir / "Plugins", engine / "Plugins") if root.exists() for path in root.rglob("*.uplugin")}
    return sorted(name for name in wanted if name and name not in have)


def health_report(found: dict) -> tuple[dict, Path]:
    """Add what the files show to the editor's answer, and write it as `renders/health.md`."""
    project_dir = Path(found["project_dir"])
    found["heaviest"] = heaviest(project_dir / "Content")
    found["log_errors"] = log_errors(project_dir / "Saved" / "Logs")
    found["missing_plugins"] = missing_plugins(project_dir)
    lines = [f"# Project health: {project_dir.name}", "", f"Level open: `{found['level']}`. Packages: {found['packages']}.", ""]
    lines += ["## What it holds", ""] + [f"- {kind}: {count}" for kind, count in list(found["counts"].items())[:15]] + [""]
    sections = (
        ("References that lead nowhere", [f"- `{b['package']}` needs `{b['missing']}`" for b in found["broken_references"]]),
        ("Actors of the open level with no mesh", [f"- {name}" for name in found["actors_missing_meshes"]]),
        ("Plugins the project turns on that are missing", [f"- {name}" for name in found["missing_plugins"]]),
        ("Errors in the editor's log", [f"- {line}" for line in found["log_errors"]]),
        ("Heaviest assets", [f"- `{h['file']}`: {h['mb']} MB" for h in found["heaviest"]]),
    )
    for title, rows in sections:
        lines += [f"## {title}", ""] + (rows or ["None found."]) + [""]
    report = renders() / "health.md"
    report.write_text("\n".join(lines))
    return found, report


def brightened(folder: Path, target: float = 120.0) -> float:
    """Lift a playtest's dark pictures toward the game's own brightness, by one gamma curve for them all.

    The curve is chosen from the pictures' median brightness, so every frame gets the same one and the
    video does not flicker as a per-frame stretch would; pictures already bright enough are left alone.
    Returns the gamma used (1.0 for none).
    """
    import statistics

    from PIL import Image, ImageStat

    pictures = sorted(folder.glob("*.png"))
    if not pictures:
        return 1.0
    sample = pictures[:: max(1, len(pictures) // 12)]
    median = statistics.median(ImageStat.Stat(Image.open(path).convert("L")).mean[0] for path in sample)
    if median >= target * 0.8 or median <= 0.5:
        return 1.0
    gamma = max(0.3, math.log(target / 255) / math.log(median / 255))
    table = [round(255 * (value / 255) ** gamma) for value in range(256)] * 3
    for path in pictures:
        with Image.open(path) as picture:
            picture.convert("RGB").point(table).save(path)
    return round(gamma, 2)


def wait_for_marker(marker: Path, limit: float) -> dict:
    """What a playtest's marker says once it is written.

    Raises:
        SystemExit: 4 where it is not written within `limit` seconds.
    """
    began = time.monotonic()
    while time.monotonic() - began < limit:
        if marker.exists():
            return json.loads(marker.read_text())
        time.sleep(1)
    fail(4, f"The playtest did not end within {round(limit)} s.")


def fetched(asset: str, branch: str, overwrite: bool, look: bool, seconds: float | None) -> dict:
    """Fetch an asset of another branch with what it references (`fetch.py`), then have the editor take it in.

    The files are written from the LFS store without Git's index knowing, so
    the fetch is noted for the project (`project_index.touch`) where it wrote
    any, or failed after it may have, and the next listing describes the
    project anew.

    Raises:
        SystemExit: 1 where nothing could be fetched, with why.
    """
    from fetch import FETCH_SECONDS, FetchError, fetch

    project_dir = Path(tool("project_dir")["project_dir"])
    workspace = os.environ.get("SELKIES_MODAL_WORKSPACE")
    began = time.monotonic()
    done = None
    try:
        done = fetch(project_dir, asset, branch, overwrite, look, FETCH_SECONDS if seconds is None else seconds)
    except FetchError as error:
        fail(1, str(error))
    finally:
        if workspace and (done is None or done.written):
            project_index.touch(Path(workspace), project_dir)
    report = done.report()
    folders = sorted({"/Game/" + str(Path(name).parent).strip(".").strip("/") for name in done.written})
    loaded = tool("take_in", folders=[folder.rstrip("/") for folder in folders], asset=asset)
    return {**report, **loaded, "seconds": round(time.monotonic() - began, 1)}


def in_daemon() -> bool:
    """Whether this machine's project was opened in the daemon, which has no picture (`unreal/open.sh`)."""
    return readiness.open_mode() == "headless"


def daemon_call(name: str, arguments: dict | None = None) -> tuple[dict, dict]:
    """Call one of the plugin's `headless_*` tools in the daemon; its answer, and what the engine said of itself.

    Raises:
        EditorError: the engine did not answer, or the tool refused, in its words.
    """
    try:
        with mcp.Session(timeout=QUIT_SECONDS) as session:
            result = session.tool("call_tool", {"tool_name": name, "arguments": arguments or {}})
            instance = session.instance or {}
    except (mcp.Unavailable, mcp.Refused) as error:
        raise EditorError(f"Unreal Engine did not run {name}: {error}") from None
    text = mcp.text_of(result)
    if result.get("isError"):
        raise EditorError(f"Unreal Engine did not run {name}: {text}")
    try:
        answer = json.loads(text)
    except json.JSONDecodeError:
        answer = {"text": text}
    return (answer if isinstance(answer, dict) else {"answer": answer}), instance


def job_running() -> bool:
    """Whether the engine's job (the editor or the daemon) runs on this machine."""
    return readiness.editor_job()["state"] == "running"


def job_ended(seconds: float = QUIT_SECONDS) -> bool:
    """Wait up to `seconds` for the engine's job to end; whether it did."""
    deadline = time.monotonic() + seconds
    while job_running():
        if time.monotonic() >= deadline:
            return False
        time.sleep(1)
    return True


def saved_now() -> dict:
    """Save what the open engine holds unsaved and name its project and level, ending a play session first.

    The editor saves through `moody_unreal.keep`, asked again while a play
    session it was asked to end still runs, and for up to `SLOW_TASK_SECONDS`
    while a slow task of its own holds its tools, as it does for seconds after
    an open first answers; the daemon through the plugin's `headless_save_all`,
    its project from what its MCP server says of itself.

    Raises:
        EditorError: nothing was saved, in the engine's words, or the editor kept playing.
    """
    if in_daemon():
        saved, instance = daemon_call("headless_save_all")
        project = instance.get("projectFile") or readiness.OPEN_PROJECT.read_text().strip()
        return {"project": project, "level": saved.get("map"), "saved": saved.get("saved") or []}
    held_until = time.monotonic() + SLOW_TASK_SECONDS
    tries = 0
    while tries < KEEP_TRIES:
        try:
            answer = ask("keep")
        except EditorError as error:
            if SLOW_TASK not in str(error) or time.monotonic() >= held_until:
                raise
            time.sleep(2)
            continue
        if not answer.get("playing"):
            return answer
        tries += 1
        time.sleep(2)
    raise EditorError("The Unreal Editor kept playing, so nothing was saved; stop the play session, then keep again")


def quit_engine() -> None:
    """Have the open editor or daemon quit once it has answered.

    Raises:
        EditorError: it did not take the request.
    """
    if in_daemon():
        daemon_call("headless_shutdown")
    else:
        ask("quit_editor")


def kept(quit_after: bool) -> dict:
    """Save what the engine holds unsaved (`saved_now`), then, where asked, quit it and wait for its job to end.

    Raises:
        SystemExit: 1 where the engine did not save, kept playing, or did not take the request to quit.
    """
    try:
        answer = saved_now()
        if quit_after:
            quit_engine()
    except EditorError as error:
        fail(1, str(error))
    if quit_after:
        answer["ended"] = job_ended()
    return answer


def handed_over(nonce: str, folder: Callable[[], Path]) -> tuple[dict, int]:
    """Save, record, and quit the open engine for another machine to take the project over; the answer and its status.

    Where no engine runs the project is as last saved, and the record `selkies-modal-keep` keeps names it.
    """
    began = time.monotonic()
    if not NONCE.fullmatch(nonce):
        return {"ok": False, "error": f"{nonce!r} is not a hand-over nonce, 32 hexadecimal digits."}, 2
    mode = readiness.open_mode()
    if job_running():
        try:
            answer = saved_now()
        except EditorError as error:
            return {"ok": False, "error": str(error)}, 1
        subprocess.run(["selkies-modal-keep", "--opened", answer["project"], *([answer["level"]] if answer.get("level") else [])], capture_output=True)
        try:
            quit_engine()
        except EditorError as error:
            return {"ok": False, "error": f"The project was saved, but the engine did not quit: {error}"}, 1
        if not job_ended():
            return {"ok": False, "error": f"The project was saved, but the engine did not quit within {QUIT_SECONDS:g} s."}, 1
    else:
        answer = (readiness.kept_record().get("unreal") or {})
        if not answer.get("project"):
            return {"ok": False, "error": "No Unreal project is open on this machine, and none was recorded."}, 1
    record = folder() / ".moody" / "handover.json"
    record.parent.mkdir(parents=True, exist_ok=True)
    said = {
        "nonce": nonce, "project": answer["project"], "level": answer.get("level"),
        "saved_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
        "machine": os.environ.get("MODAL_SANDBOX_ID", ""), "mode": mode,
    }
    part = record.with_suffix(".json.part")
    part.write_text(json.dumps(said))
    part.replace(record)
    # Best effort: the control plane's wait for the nonce is what proves the writes arrived
    subprocess.run(["sync", "-f", str(record)], capture_output=True)
    return {"ok": True, "project": answer["project"], "level": answer.get("level"), "nonce": nonce,
            "seconds": round(time.monotonic() - began, 1)}, 0


def saved_for_publish(log: IO[str]) -> Path | None:
    """Save the editor's unsaved work for a web publish and return its open `.uproject`, `None` where no editor answers.

    A play session running in the editor is left running, and what was last saved is published. The daemon
    saves through the plugin's `headless_save_all`, and names its project as its MCP server says of itself.

    Raises:
        web_publish.Refused: the editor answered but did not save.
    """
    if in_daemon() and job_running() and readiness.mcp_answers():
        try:
            saved, instance = daemon_call("headless_save_all")
        except EditorError as error:
            log.write(f"== the engine did not save: {error}\n")
            raise web_publish.Refused("Unreal Engine did not save the project's changes; publish again in a moment.") from None
        log.write(f"== the engine saved its work: {len(saved.get('saved') or [])} package(s)\n")
        return Path(instance.get("projectFile") or readiness.OPEN_PROJECT.read_text().strip())
    if not answers(web_publish.EDITOR_ANSWER_SECONDS):
        log.write("== no editor answers; publishing the files as last saved\n")
        return None
    try:
        answer = ask("keep", end_play=False)
    except EditorError as error:
        log.write(f"== the editor did not save: {error}\n")
        raise web_publish.Refused("The Unreal Editor did not save the project's changes; save them in the editor, then publish again.") from None
    log.write("== the editor is playing; publishing the files as last saved\n" if answer.get("playing") else "== the editor saved its work\n")
    return Path(answer["project"])


def web_published(project_id: str, if_changed: bool, keep: list[str]) -> int:
    """Run `web-publish` and print its one line of JSON; 2, with no JSON, where the project id or a kept build id is not one.

    `keep` names the builds no prune deletes, the ones the control plane serves (`web_publish.prune`).
    """
    if not web_publish.PROJECT_ID.fullmatch(project_id):
        print(f"{project_id!r} is not a Moody project id", file=sys.stderr)
        return 2
    wrong = [build for build in keep if not web_publish.BUILD_ID.fullmatch(build)]
    if wrong:
        print(f"{wrong[0]!r} is not a build id", file=sys.stderr)
        return 2
    workspace = Path(os.environ.get("SELKIES_MODAL_WORKSPACE", str(Path.home() / "workspace")))
    machine = web_publish.Machine(
        workspace=workspace,
        engine=web_publish.ENGINE,
        local=web_publish.local_root(),
        save=saved_for_publish,
        storage=lambda log, deadline: web_publish.zen_storage(web_publish.ENGINE, workspace, log, deadline),
    )
    try:
        outcome = web_publish.publish(project_id, if_changed, machine, frozenset(keep))
    except Exception as error:  # every failure is answered as JSON, the control plane's one way to read it
        outcome = web_publish.Outcome({"ok": False, "error": "Publishing stopped on an unexpected error; try again.", "detail": f"{type(error).__name__}: {error}"[:300]})
    sys.stdout.flush()
    print(outcome.line(), flush=True)
    return 0


class Machine(NamedTuple):
    """What `new` does on the machine, each step a callable so that its logic runs without an editor.

    `folder` is the session's project folder; `open` opens a `.uproject` in
    the editor and returns a failure's sentence, or None; `ready` waits for
    the editor to answer and returns a failure's sentence, or None; `ask` runs
    one of `moody_unreal.TOOLS` in the editor (raising `EditorError`); `mode`
    says how the project was opened (`readiness.open_mode`).
    """

    folder: Callable[[], Path]
    open: Callable[[Path], str | None]
    ready: Callable[[], str | None]
    ask: Callable[..., dict]
    mode: Callable[[], str | None] = readiness.open_mode
    store: Path = templates.STORE
    engine: Path = templates.ENGINE
    play_seconds: float = 120.0


def opened(project: Path) -> str | None:
    """Open `project` in the editor with `selkies-modal-unreal-open`, the one path every open takes; its refusal, or None."""
    done = subprocess.run(["selkies-modal-unreal-open", str(project)], capture_output=True, text=True)
    if done.returncode == 0:
        return None
    said = [line.removeprefix("selkies-modal-unreal-open: ") for line in done.stderr.strip().splitlines() if line.strip()]
    return said[0] if said else f"The Unreal Editor did not open {project.name} (status {done.returncode})."


def answering() -> str | None:
    """Wait for the editor that is opening to run Python, up to `EDITOR_WAIT_SECONDS`; why it did not, or None.

    The streamed editor runs it through Remote Control, the daemon through its MCP server (`editor.py`).
    """
    if answers(5.0):
        return None
    if not in_daemon():
        found = readiness.wait(EDITOR_WAIT_SECONDS, "remote_control")
        return None if found["remote_control"] else f"The Unreal Editor did not get ready: {found['detail']}"
    found = readiness.wait(EDITOR_WAIT_SECONDS, "mcp")
    # Its MCP server answers a few seconds before the Python toolset is registered (`mcp.registered`)
    if found["mcp"] and mcp.registered() and answers(30.0):
        return None
    return f"Unreal Engine did not get ready: {found['detail']}"


def new_project(template_id: str, name: str, play: bool, machine: Machine) -> dict:
    """Make a project from a template, open it in the editor, and with `play` start playing it; the answer `new` prints.

    The project is the store's pre-built copy of the template for this engine
    where the store has one (`templates.stored`), else assembled from Epic's
    template, which the answer says (`note`), since its first open then
    compiles what the store's would not. Each phase it ran is timed in
    `seconds`: `copy` (making the folder), `open` (until the editor answers),
    `play` (until the player controls its pawn).
    """
    began = time.monotonic()
    seconds: dict[str, float] = {}
    answer: dict = {
        "ok": False, "project_path": None, "template": template_id, "prebuilt": False, "playing": False,
        "mode": None, "picture": None, "seconds": seconds,
    }

    def failed(error: str) -> dict:
        answer["error"] = error
        return answer

    refusal = templates.name_refusal(name)
    if refusal:
        return failed(refusal)
    try:
        template = templates.find(template_id)
    except templates.Refused as error:
        return failed(str(error))
    try:
        folder = machine.folder() / name
    except (OSError, subprocess.CalledProcessError) as error:
        return failed(f"The session's project folder could not be found: {error}")
    if folder.exists() or folder.is_symlink():
        return failed(f"{folder} exists already; choose another name, or open that project.")
    built = templates.stored(template, machine.store, machine.engine)
    try:
        project = templates.from_store(built, folder) if built else templates.assemble(template, folder, machine.engine)
        templates.write_git_files(folder)
    except templates.Refused as error:
        shutil.rmtree(folder, ignore_errors=True)
        return failed(str(error))
    except OSError as error:
        shutil.rmtree(folder, ignore_errors=True)
        return failed(f"The project could not be written to {folder.parent}, so nothing was made: {error.strerror or error}.")
    seconds["copy"] = round(time.monotonic() - began, 1)
    answer.update(project_path=str(project), prebuilt=built is not None)
    if built is None:
        answer["note"] = (
            f"The pre-built store has no {template.id} for this engine, so it was assembled from Epic's template; "
            "its first open compiles its shaders, which the store's copy would not."
        )
    began = time.monotonic()
    error = machine.open(project) or machine.ready()
    seconds["open"] = round(time.monotonic() - began, 1)
    answer["mode"] = machine.mode()
    answer["picture"] = readiness.PICTURES.get(answer["mode"] or "")
    if error:
        return failed(error)
    if play and answer["mode"] != "headless":
        began = time.monotonic()
        try:
            started = machine.ask("play")
            answer["blueprints_with_errors"] = started.get("blueprints_with_errors") or []
            while not machine.ask("play_state").get("controlled"):
                if time.monotonic() - began > machine.play_seconds:
                    seconds["play"] = round(time.monotonic() - began, 1)
                    return failed(f"The game did not give the player control within {machine.play_seconds:g} s of starting to play.")
                time.sleep(0.5)
        except EditorError as error:
            seconds["play"] = round(time.monotonic() - began, 1)
            return failed(str(error))
        seconds["play"] = round(time.monotonic() - began, 1)
        answer["playing"] = True
    answer["ok"] = True
    return answer


def project_folder() -> Path:
    """The session's project folder, as `selkies-modal-project` makes and names it."""
    return Path(subprocess.run(["selkies-modal-project"], capture_output=True, text=True, check=True).stdout.strip())


def built_and_glimpsed(answer: dict, name: str) -> dict:
    """Render a sequence a tool built as a glimpse, and report both."""
    report = render_sequence(answer["sequence"], "glimpse", name)
    return {**answer, **report}


# How long a tool waits for an editor that is still opening before it gives up, saying what the editor is doing
EDITOR_WAIT_SECONDS = float(os.environ.get("SELKIES_MODAL_UNREAL_WAIT", "240"))


def editor_ready() -> None:
    """Return once the editor answers, waiting for one that is opening; end with why where it cannot.

    Raises:
        SystemExit: 1 where no editor is open or opening, or it did not answer within `EDITOR_WAIT_SECONDS`.
    """
    refusal = answering()
    if refusal is not None:
        fail(1, refusal)


def main() -> int:
    """Run the tool asked for and print what it made."""
    parser = argparse.ArgumentParser(description="Moody's Unreal tools, for the project open in this machine's editor.")
    commands = parser.add_subparsers(dest="command", required=True)
    commands.add_parser("catalog").add_argument("--limit", type=int, default=48)
    turn = commands.add_parser("turntable")
    turn.add_argument("asset")
    turn.add_argument("--seconds", type=float, default=4.0)
    turn.add_argument("--animation", default="")
    sheet = commands.add_parser("anim-sheet")
    sheet.add_argument("asset")
    sheet.add_argument("--limit", type=int, default=16)
    shot = commands.add_parser("shot")
    shot.add_argument("character")
    shot.add_argument("--animation", default="")
    shot.add_argument("--move", default="push_in")
    shot.add_argument("--seconds", type=float, default=4.0)
    shot.add_argument("--at", default="stage")
    shot.add_argument("--travel", type=float, default=0.0)
    shot.add_argument("--name", default="")
    commands.add_parser("flythrough").add_argument("--seconds", type=float, default=8.0)
    still = commands.add_parser("still")
    still.add_argument("sequence")
    still.add_argument("--frame", type=int)
    moods = commands.add_parser("looks")
    moods.add_argument("sequence")
    moods.add_argument("--frame", type=int)
    moods.add_argument("--moods", default="")
    commands.add_parser("import").add_argument("files", nargs="+")
    play = commands.add_parser("playtest")
    play.add_argument("--seconds", type=float, default=20.0)
    play.add_argument("--rate", type=float, default=8.0)
    play.add_argument("--at", default="", help="where the player starts, X,Y,Z in centimeters")
    play.add_argument("--console", action="append", default=[], help="a console command run as play begins")
    commands.add_parser("health")
    commands.add_parser("keep").add_argument("--quit", action="store_true")
    commands.add_parser("handover").add_argument("--nonce", required=True)
    get = commands.add_parser("fetch")
    get.add_argument("asset")
    get.add_argument("--branch", required=True)
    get.add_argument("--overwrite", action="store_true")
    get.add_argument("--look", action="store_true", help="leave out Blueprints, sounds, and animation sequences")
    get.add_argument("--seconds", type=float, help="stop cleanly after this long, keeping what was fetched")
    publish = commands.add_parser("web-publish")
    publish.add_argument("--project-id", required=True)
    publish.add_argument("--if-changed", action="store_true", help="answer at once where nothing changed since the build in place")
    publish.add_argument("--keep", action="append", default=[], metavar="BUILD", help="a build no prune deletes; repeatable")
    fresh = commands.add_parser("new")
    fresh.add_argument("template", help="a template's id, from templates.json")
    fresh.add_argument("name", help="the project's name, which is its folder's and its .uproject's")
    fresh.add_argument("--play", action="store_true", help="start playing it in the Unreal view once it is open")
    options = parser.parse_args()
    if options.command == "web-publish":
        return web_published(options.project_id, options.if_changed, options.keep)
    if options.command == "handover":
        said, status = handed_over(options.nonce, project_folder)
        print(json.dumps(said), flush=True)
        return status
    if options.command in PICTURE_COMMANDS and in_daemon():
        print(json.dumps({"ok": False, "needs": "editor", "error": NEEDS_EDITOR}), flush=True)
        return 6
    if options.command == "new":
        machine = Machine(folder=project_folder, open=opened, ready=answering, ask=ask)
        made = new_project(options.template, options.name, options.play, machine)
        print(json.dumps(made), flush=True)
        return 0 if made["ok"] else 1
    if options.command != "keep":
        editor_ready()

    if options.command == "catalog":
        folder = renders() / "catalog"
        shutil.rmtree(folder, ignore_errors=True)
        found = tool("catalog", folder=str(folder), limit=options.limit)
        for kind in ("characters", "props"):
            sheet = contact_sheet(found[kind], folder / f"{kind}.png")
            found[f"{kind}_sheet"] = str(sheet) if sheet else None
        result = found
    elif options.command == "turntable":
        answer = tool("turntable", asset=options.asset, seconds=options.seconds, animation=options.animation)
        result = built_and_glimpsed(answer, answer["sequence"].split(".")[-1])
    elif options.command == "anim-sheet":
        answer = tool("anim_sheet", asset=options.asset, limit=options.limit)
        result = built_and_glimpsed(answer, answer["sequence"].split(".")[-1])
    elif options.command == "shot":
        answer = tool(
            "shot", character=options.character, animation=options.animation, move=options.move,
            seconds=options.seconds, at=options.at, travel=options.travel, name=options.name,
        )
        result = built_and_glimpsed(answer, answer["sequence"].split(".")[-1])
    elif options.command == "flythrough":
        answer = tool("flythrough", seconds=options.seconds)
        result = built_and_glimpsed(answer, "SEQ_Flythrough")
    elif options.command == "still":
        name = options.sequence.rstrip("/").split("/")[-1].split(".")[0]
        frame = options.frame
        if frame is None:
            frame = tool("sequence_range", sequence=options.sequence)["middle_frame"]
        result = render_sequence(options.sequence, "still", name, frame=frame)
    elif options.command == "looks":
        chosen = [mood for mood in options.moods.split(",") if mood] or None
        answer = tool("looks", sequence=options.sequence, moods=chosen)
        frame = options.frame if options.frame is not None else answer["middle_frame"]
        pictures = []
        for look in answer["looks"]:
            name = look["sequence"].split(".")[-1]
            rendered = render_sequence(look["sequence"], "glimpse", name, frame=frame)
            pictures.append((look["mood"], Path(rendered["picture"])))
        base = options.sequence.rstrip("/").split("/")[-1].split(".")[0]
        sheet = side_by_side(pictures, renders() / f"{base}-looks.jpg")
        result = {"picture": str(sheet), "looks": answer["looks"], "frame": frame}
    elif options.command == "import":
        ready, refused = converted(options.files)
        answer = tool("import_files", files=ready) if ready else {"imported": [], "refused": [], "folder": "/Game/Moody/Imported"}
        result = {**answer, "refused": refused + answer["refused"]}
    elif options.command == "playtest":
        folder = renders() / "playtest"
        shutil.rmtree(folder, ignore_errors=True)
        marker = renders() / ".playtest.done"
        start = [float(part) for part in options.at.split(",")] if options.at else None
        if start is not None and len(start) != 3:
            fail(1, "--at is a world location, X,Y,Z in centimeters, such as 0,0,200")
        log = newest_log(Path(tool("project_dir")["project_dir"]))
        offset = log.stat().st_size if log else 0
        answer = tool(
            "playtest", folder=str(folder), marker=str(marker), seconds=options.seconds, rate=options.rate,
            start=start, commands=options.console,
        )
        ended = wait_for_marker(marker, options.seconds + PLAYTEST_GRACE_SECONDS)
        logged = play_log(log, offset, renders() / "playtest.log")
        if not ended.get("pictures"):
            fail(3, f"The playtest took no pictures: {ended.get('error') or 'no reason given'}")
        video = renders() / "playtest.mp4"
        gamma = brightened(folder)
        encode(folder, ended.get("actual_rate") or options.rate, video, "glimpse")
        verdict = playtest_verdict(ended, logged, answer.get("blueprints_with_errors") or [])
        result = {
            **verdict, **answer, **ended, **logged, "log": str(renders() / "playtest.log"), "video": str(video),
            "brightened_gamma": gamma,
        }
    elif options.command == "fetch":
        result = fetched(options.asset, options.branch, options.overwrite, options.look, options.seconds)
    elif options.command == "keep":
        result = kept(options.quit)
    else:
        found, report = health_report(tool("health"))
        result = {**found, "report": str(report)}
    print(json.dumps(result))
    return 0


if __name__ == "__main__":
    sys.exit(main())
