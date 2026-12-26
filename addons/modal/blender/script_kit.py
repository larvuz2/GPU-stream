# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""A person's or the agent's own Python, run in Blender with no window, on a file or an empty scene, and saved.

`run` execs the script as `__main__` with `bpy.ops` swapped (`fast_ops`), so a
script written for the window runs here unchanged and fast:

- The slow operators are done through the data API, with the same result.
- What would surprise is held. A render of the script's own is not started (it
  could take an hour); the report says so and which command renders. A file it
  saves or exports goes into the project folder, under the name it gave.
  Operators that only move a viewport do nothing.
- The run is never blind: a line of progress every `PROGRESS_SECONDS`, and at
  `within` seconds the script is interrupted, what it made so far is saved,
  and the report says where the time went. The interrupt is an alarm signal,
  which Python takes between two of its own steps, so a single operator that
  runs on is interrupted when it returns.

Whatever ends the script, the scene is saved, so there is always a `.blend`
of what was made.
"""

from __future__ import annotations

import os
import re
import signal
import sys
import time
import traceback
from pathlib import Path

import bpy

import convert_kit
import fast_ops

# How often a running script says how far it is, in seconds
PROGRESS_SECONDS = 5.0
# The operators that save or export a file, each with a `filepath` that is kept inside the project
WRITERS = (
    "wm.save_as_mainfile", "export_scene.gltf", "export_scene.fbx", "wm.obj_export", "wm.stl_export", "wm.usd_export",
    "wm.ply_export", "wm.alembic_export",
)
# The operators that only move a window's view or play it: there is no window
VIEWPORT = (
    "screen.animation_play", "screen.animation_cancel", "wm.redraw_timer", "view3d.view_all", "view3d.view_selected",
    "view3d.view_camera", "view3d.view_axis",
)


class TimeUp(BaseException):
    """Raised into a script that has run as long as it was given; not an `Exception`, so a script's own handler leaves it."""


def inside(project: Path, given: str) -> Path:
    """Where in the project folder a path a script named goes: as named where it is inside already, else by its file name."""
    plain = given.replace("\\", "/")
    path = Path(plain[2:] if plain.startswith("//") else plain)
    full = (path if path.is_absolute() else project / path).resolve()
    # A drive letter is another computer's path, which here would be a folder named `C:`
    if full.is_relative_to(project.resolve()) and not re.match(r"[A-Za-z]:", plain):
        return full
    return project / (plain.rstrip("/").rsplit("/", 1)[-1] or "scene.blend")


def replacements(project: Path, target: list[Path], named: bool, held: list[dict], written: list[str]) -> dict:
    """The operators this module holds or redirects, under `fast_ops`'s signature.

    `target` holds one path, where the scene is saved at the end: the script's
    own `save_as_mainfile` moves it unless it was `named` on the command line.
    """

    def render(_maker: object, _args: tuple, asked: dict) -> object:
        held.append({"animation": bool(asked.get("animation"))})
        return {"FINISHED"}

    def writer(operator: str):
        def redirected(_maker: object, _args: tuple, asked: dict) -> object:
            if asked.get("filepath"):
                path = inside(project, str(asked["filepath"]))
                path.parent.mkdir(parents=True, exist_ok=True)
                asked["filepath"] = str(path)
                if operator == "wm.save_as_mainfile":
                    if not named:
                        target[0] = path
                else:
                    written.append(str(path))
            return fast_ops.PASS

        return redirected

    def save(_maker: object, _args: tuple, asked: dict) -> object:
        # A plain save would overwrite the file the script was run on: the run's own save at the end covers it
        return {"FINISHED"}

    return {
        "render.render": render,
        "render.opengl": render,
        "wm.save_mainfile": save,
        **{operator: writer(operator) for operator in WRITERS},
        **{operator: lambda _maker, _args, _asked: {"FINISHED"} for operator in VIEWPORT},
    }


def where(ledger: fast_ops.Ledger, elapsed: float) -> str:
    """Where a run's time went, in a sentence: the slowest operator and its count, or the script's own Python."""
    slowest = ledger.slowest()
    if slowest is None or slowest[2] < elapsed / 4:
        return "Most of the time went in the script's own Python, not in Blender's operators: look at its loops."
    name, count, seconds = slowest
    return f"The slowest was bpy.ops.{name}: {count:,} calls, {seconds:.0f} s of {elapsed:.0f} s. Do that step with bpy.data or bmesh."


def failure(script: Path, error: BaseException) -> str:
    """An exception of the script as a sentence with the line of it that failed."""
    lines = [frame.lineno for frame in traceback.extract_tb(error.__traceback__) if frame.filename == str(script)]
    at = f"line {lines[-1]}: " if lines else ""
    return f"{at}{type(error).__name__}: {error}"[:400]


def run(asked: dict) -> dict:
    """Run `script` within `within` seconds, save the scene to the target, and report what it made.

    `source` is the `.blend` to run on, or nothing for an empty scene. `save`
    names the file to save; without it `default` is used, unless the script
    saves under a name of its own. `slow` leaves the operators as they are,
    for comparing.
    """
    project = Path(asked["project"])
    script = Path(asked["script"])
    target = [inside(project, asked.get("save") or asked["default"])]
    if asked.get("source"):
        bpy.ops.wm.open_mainfile(filepath=asked["source"], load_ui=False)
    else:
        convert_kit.empty_scene()
    held: list[dict] = []
    written: list[str] = []
    ledger = fast_ops.Ledger()
    code = compile(script.read_bytes(), str(script), "exec")
    within = float(asked["within"])
    began = time.monotonic()
    over = False
    running = True
    said = began

    def tick(*_: object) -> None:
        nonlocal over, said
        now = time.monotonic()
        if not running:
            return
        if now - began >= within:
            over = True
            raise TimeUp()
        if now - said >= PROGRESS_SECONDS:
            said = now
            doing = f", in bpy.ops.{ledger.running}" if ledger.running else ""
            print(f"PROGRESS {len(bpy.data.objects):,} objects after {now - began:.0f} s{doing}", flush=True)

    stopped, error = False, ""
    os.chdir(project)
    sys.argv = [str(script)]
    sys.path.insert(0, str(script.parent))
    previous = signal.signal(signal.SIGALRM, tick)
    signal.setitimer(signal.ITIMER_REAL, 0.5, 0.5)
    try:
        with fast_ops.swapped(ledger, replacements(project, target, bool(asked.get("save")), held, written), fast=not asked.get("slow")):
            exec(code, {"__name__": "__main__", "__file__": str(script), "__builtins__": __builtins__})
    except TimeUp:
        stopped = True
    except SystemExit:
        pass
    except Exception as raised:
        # The alarm raised inside an operator written in Python comes out as that operator's own failure
        stopped, error = over, "" if over else failure(script, raised)
    finally:
        running = False
        signal.setitimer(signal.ITIMER_REAL, 0)
        signal.signal(signal.SIGALRM, previous)
    elapsed = time.monotonic() - began
    bpy.context.view_layer.update()
    target[0].parent.mkdir(parents=True, exist_ok=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(target[0]))
    scene = bpy.context.scene
    report = {
        "saved": str(target[0]), **convert_kit.holds(), "fps": round(scene.render.fps / scene.render.fps_base, 3), "seconds": round(elapsed, 1),
        "operators": sum(int(count) for count, _ in ledger.calls.values()),
    }
    report.pop("names")
    if stopped:
        report["stopped"] = f"Stopped at {within:.0f} s with {len(scene.objects):,} objects made and saved; the script did not finish. {where(ledger, elapsed)}"
    if error:
        report["script_error"] = error
        report["traceback_saved"] = f"What it made before that line is saved in {target[0].name}."
    if held:
        animation = any(entry["animation"] for entry in held)
        report["held"] = (
            "The script's own render was not run. For a clip or a picture to deliver: selkies-modal-blender-tool render "
            f"{target[0].name} {'--animation --good' if animation else ''}".rstrip() + "; in full, the same with --final, as a job."
        )
    if written:
        report["written"] = sorted(set(written))
    kit = sys.modules.get("asset_kit")
    if kit is not None and kit.finished():
        report["asset"] = kit.finished()
    return report
