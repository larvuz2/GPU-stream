#!/usr/bin/env python3
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Build the store of pre-built game templates for this machine's engine.

    selkies-modal-unreal-templates build --store FOLDER [--only ID]...

Each template of the registry (`templates.json`) is assembled from Epic's
(`templates.assemble`) under the store's project name, opened in the editor
the way every project opens (`selkies-modal-unreal-open --run`, the editor's
command line, with its derived data cache pointed into the store), played
once in the editor so that what playing needs is compiled too, left until its
shader compilers have had nothing to do for `SETTLED_SECONDS`, saved, and
closed. The project, with the folders the editor wrote beside it
(`Intermediate`, `Saved` without its logs), goes to
`FOLDER/<engine key>/<id>/MoodyTemplate/`, and `built.json` is written in it
last, which is what makes it count as built (`templates.stored`); the cache
the six share is `FOLDER/<engine key>/DerivedDataCache/`. Folders of other
engines are removed once this one's is complete, since no editor reads them.

It runs on a machine with the editor and a GPU, as the editor does: the
operator's `selkies-modal unreal-templates` starts one for it, with the
store's folder of the workspace Volume mounted, and builds the Unreal image
after, which copies the store in (`templates_layer` in `sandbox.py`).

It prints a line per step on standard error and one line of JSON at the end:
each template's `seconds` (open, play, settle) and whether it was built, or
why not. Exit status: 0 every template built, 1 one or more did not.
"""

from __future__ import annotations

import argparse
import importlib.machinery
import importlib.util
import json
import os
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path[:0] = ["/usr/local/share/selkies-modal/unreal", "/usr/local/share/selkies-modal", str(HERE)]

import readiness  # noqa: E402
import templates  # noqa: E402
from editor import EditorError, answers  # noqa: E402

OPEN = os.environ.get("SELKIES_MODAL_UNREAL_OPEN", "/usr/local/bin/selkies-modal-unreal-open")
TOOL = os.environ.get("SELKIES_MODAL_UNREAL_TOOL", "/usr/local/bin/selkies-modal-unreal-tool")
SHARE = Path(os.environ.get("SELKIES_MODAL_UNREAL_SHARE", "/usr/local/share/selkies-modal/unreal"))
# How long an editor may take to answer, a play session to give the player control, and shaders to settle
OPEN_SECONDS = 1200
PLAY_SECONDS = 180
SETTLE_MOST_SECONDS = 1800
# How long the shader compilers must have used no CPU for the editor to count as done compiling
SETTLED_SECONDS = 30
# How long the store's build plays each template, so the play world's own materials are drawn and compiled
PLAY_FOR_SECONDS = 10
QUIT_SECONDS = 120


def say(text: str) -> None:
    """One line of progress on standard error."""
    print(f"selkies-modal-unreal-templates: {text}", file=sys.stderr, flush=True)


def tool_module():
    """`unreal_tool.py`, for its `ask` of the editor, from beside this file or where the image installs it."""
    path = HERE / "unreal_tool.py"
    if not path.exists():
        path = Path(TOOL)
    spec = importlib.util.spec_from_loader("unreal_tool", importlib.machinery.SourceFileLoader("unreal_tool", str(path)))
    module = sys.modules[spec.name] = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def compiler_ticks() -> dict[str, int]:
    """The CPU time, in clock ticks, each running shader compiler has used, by its process id."""
    ticks = {}
    listed = subprocess.run(["pgrep", "-f", readiness.SHADER_PROCESS], capture_output=True, text=True).stdout.split()
    for pid in listed:
        try:
            fields = Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()
            ticks[pid] = int(fields[11]) + int(fields[12])
        except (OSError, IndexError, ValueError):
            continue
    return ticks


def compiling(before: dict[str, int], after: dict[str, int]) -> bool:
    """Whether a shader compiler worked between two readings: one used CPU, or one that came since has.

    A compiler waits idle for a while after its last job and then ends, so one
    that ended, or one still there using nothing, is no work.
    """
    return any(used > before.get(pid, 1) for pid, used in after.items())


def settle() -> float:
    """Wait until the shader compilers have done no work for `SETTLED_SECONDS`, `SETTLE_MOST_SECONDS` at most; how long it took."""
    began = time.monotonic()
    last, still = compiler_ticks(), time.monotonic()
    while time.monotonic() - still < SETTLED_SECONDS and time.monotonic() - began < SETTLE_MOST_SECONDS:
        time.sleep(2)
        now = compiler_ticks()
        if compiling(last, now):
            still = time.monotonic()
        last = now
    return round(still - began, 1)


def build_one(template: templates.Template, root: Path, cache: Path, ask) -> dict:
    """Assemble, open, play, settle, save, and close one template into `root/<id>`; what it took, or why it failed."""
    staging = root / ".building" / template.id
    shutil.rmtree(staging, ignore_errors=True)
    staging.mkdir(parents=True)
    project = templates.assemble(template, staging / templates.STORE_NAME)
    # The settings the tools' calls need, which `selkies-modal-unreal-open` writes for every project it opens
    remote_control = project.parent / "Config" / "DefaultRemoteControl.ini"
    shutil.copyfile(SHARE / "DefaultRemoteControl.ini", remote_control)
    seconds: dict[str, float] = {}
    environment = {**os.environ, "SELKIES_MODAL_UNREAL_DDC": str(cache), "SELKIES_MODAL_WORKSPACE": str(root)}
    began = time.monotonic()
    editor = subprocess.Popen([OPEN, "--run", str(project)], env=environment, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
                              start_new_session=True)
    try:
        while not answers(3.0):
            if editor.poll() is not None:
                return {"built": False, "error": f"the editor ended as it started (status {editor.returncode})"}
            if time.monotonic() - began > OPEN_SECONDS:
                return {"built": False, "error": f"the editor did not answer within {OPEN_SECONDS} s"}
            time.sleep(2)
        seconds["open"] = round(time.monotonic() - began, 1)
        say(f"{template.id}: the editor answers after {seconds['open']} s; playing it")
        began = time.monotonic()
        ask("play")
        while not ask("play_state").get("controlled"):
            if time.monotonic() - began > PLAY_SECONDS:
                return {"built": False, "error": f"the player had no control within {PLAY_SECONDS} s of playing", "seconds": seconds}
            time.sleep(1)
        seconds["play"] = round(time.monotonic() - began, 1)
        time.sleep(PLAY_FOR_SECONDS)
        seconds["settle"] = settle()
        say(f"{template.id}: played after {seconds['play']} s; shaders settled after {seconds['settle']} s more")
        for _ in range(10):
            if not ask("keep").get("playing"):
                break
            time.sleep(2)
        ask("quit_editor")
        editor.wait(QUIT_SECONDS)
    except (EditorError, subprocess.TimeoutExpired) as error:
        return {"built": False, "error": str(error), "seconds": seconds}
    finally:
        if editor.poll() is None:
            os.killpg(editor.pid, signal.SIGTERM)
            editor.wait(30)
    folder = project.parent
    remote_control.unlink()
    for left in ("Logs", "Crashes", "Autosaves"):
        shutil.rmtree(folder / "Saved" / left, ignore_errors=True)
    (folder / "built.json").write_text(json.dumps({"template": template.id, "engine": templates.engine_key(), "seconds": seconds}) + "\n")
    target = root / template.id
    shutil.rmtree(target, ignore_errors=True)
    staging.rename(target)
    return {"built": True, "seconds": seconds}


def build(store: Path, only: list[str]) -> int:
    """Build every template of the registry, or those of `only`, into the store; print the outcome as JSON."""
    if readiness.running(readiness.EDITOR_PROCESS):
        say("an Unreal Editor runs on this machine already; close it first, since the build opens each template in one of its own")
        return 1
    key = templates.engine_key()
    root = store / key
    cache = root / "DerivedDataCache"
    cache.mkdir(parents=True, exist_ok=True)
    ask = tool_module().ask
    chosen = [template for template in templates.registry() if not only or template.id in only]
    outcome = {}
    for template in chosen:
        say(f"{template.id}: assembling {template.template}{f' ({template.variant})' if template.variant else ''} for {key}")
        try:
            outcome[template.id] = build_one(template, root, cache, ask)
        except (templates.Refused, OSError) as error:
            outcome[template.id] = {"built": False, "error": str(error)}
        say(f"{template.id}: {'built' if outcome[template.id]['built'] else outcome[template.id]['error']}")
    shutil.rmtree(root / ".building", ignore_errors=True)
    complete = all((root / template.id / templates.STORE_NAME / "built.json").is_file() for template in templates.registry())
    if complete:
        for other in store.iterdir():
            if other.is_dir() and other.name != key and not other.name.startswith("."):
                say(f"removing {other.name}, another engine's store")
                shutil.rmtree(other, ignore_errors=True)
    (root / "store.json").write_text(json.dumps({"engine": key, "built_at": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime()),
                                                 "templates": sorted(path.name for path in root.iterdir() if (path / templates.STORE_NAME / "built.json").is_file())}) + "\n")
    print(json.dumps({"engine": key, "store": str(root), "complete": complete, "templates": outcome}), flush=True)
    return 0 if all(result["built"] for result in outcome.values()) else 1


def main() -> int:
    """Parse the command line and build."""
    parser = argparse.ArgumentParser(description="Build the store of pre-built game templates for this machine's engine.")
    commands = parser.add_subparsers(dest="command", required=True)
    make = commands.add_parser("build")
    make.add_argument("--store", type=Path, required=True, help="the store's folder, which holds one folder per engine")
    make.add_argument("--only", action="append", default=[], metavar="ID", help="only this template; repeatable")
    options = parser.parse_args()
    return build(options.store, options.only)


if __name__ == "__main__":
    sys.exit(main())
