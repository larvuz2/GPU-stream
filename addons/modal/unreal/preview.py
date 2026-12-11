#!/usr/bin/env python3
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Pictures of an Unreal project for the person, made where the machine shows no editor picture.

    selkies-modal-unreal-preview asset FILE [--name SLUG] [--views] [--size PX]
    selkies-modal-unreal-preview unreal-asset /Game/PATH/ASSET [--name SLUG] [--views] [--size PX]
    selkies-modal-unreal-preview overview [--size PX] [--scene FILE] [--render]

A machine without a GPU runs Unreal as a daemon with no viewport, so nothing
the editor draws can be shown; these are the pictures that stand in for it,
made beside the daemon rather than by it.

- `asset`: a file of the project folder (`.glb`, `.gltf`, `.fbx`, `.obj`,
  `.blend`) rendered on its own in Blender (`preview_blender.py`, which says
  how it is lit and framed): Cycles on the CPU, `ASSET_THREADS` threads, a
  square picture `--size` pixels on a side (`ASSET_SIZE` unless given, at most
  `ASSET_SIZE_MOST`), laid over a studio backdrop here. `--views` adds a sheet
  of four views, front, right, back, and top.
- `unreal-asset`: a static or skeletal mesh of the open project, rendered as
  `asset` renders a file. The Unreal daemon's own Python exports it to glTF
  (Epic's glTF exporter) and names the file it was imported from; where that
  file is still in the project folder it is what is rendered
  (`rendered_from`), since the export carries no textures or material colors:
  baking a material into glTF draws it, and a machine without a GPU draws
  nothing (an editor with a picture bakes them). Otherwise the export is
  rendered, and `note` says where its materials are plain. Where the
  exporter is not enabled it says so.
- `overview`: a top-down map of the open level, drawn from what the daemon's
  `headless_inspect_scene` answers (`preview_overview.py` says what is drawn
  and how), `--size` pixels on its long side (`OVERVIEW_SIZE` unless given, at
  most `OVERVIEW_SIZE_MOST`). `--scene` draws a saved answer instead of asking
  the daemon. `--render` is the level itself instead, as a model seen from a
  high corner: exported to glTF by Unreal Engine as `unreal-asset` exports a
  mesh, rendered in Blender as `asset` renders a file, in clay where its
  materials could not be baked (`rendered_overview`), `--size` as an asset's;
  where the glTF exporter is not enabled it ends with status 4.

Every picture goes under `renders/previews/` in the project folder
(`selkies-modal-project`), where the agent's `preview` shows it:
`assets/<name>.png` and `assets/<name>-views.png`, and
`overview/<level>-<YYYYmmdd-HHMMSS>.png` (`-render.png` for `--render`), a new
file each time so a turn's map never replaces the one the person saw last. `renders/previews/index.json` lists
the pictures made, newest first, at most `INDEX_MOST`: `kind`, `name`,
`picture`, `made_at`, and `source` (the file, the `/Game` asset, or the level).

A name (`--name`) is `NAME`: lowercase letters, digits, and hyphens, at most
40, and the file's or asset's own name made one where none is given. A file
must resolve, links followed, inside the project folder; a `/Game` path must
match `UNREAL_ASSET`. A render is bounded at `ASSET_SECONDS`, an export of a
mesh at as long again and of a level at `OVERVIEW_SECONDS`, and the map at
`OVERVIEW_SECONDS`, so none holds the agent's command limit.

The last line printed is one line of JSON: `{"ok": true, "kind": "asset",
"name", "picture", "sheet", "seconds", "device": "CPU", "triangles",
"size_cm", "peak_mb"}` for an asset (with `source`, and `rendered_from` or
`note`, for `unreal-asset`; `note` also where a picture came out black or
empty), `{"ok": true, "kind": "overview", "picture", "level", "actors",
"extent_m", "bounds", "seconds"}` for a map (`"rendered": true`, `triangles`,
and `peak_mb` in place of `actors` and `bounds` for `--render`), else
`{"ok": false, "error"}`, a sentence.

Exit status: 0 made, 1 failed, 2 bad arguments, 3 the Unreal daemon is not
answering (`overview`, `unreal-asset`), 4 `--render` is not offered here
(Unreal Engine's glTF exporter is not enabled).
"""

from __future__ import annotations

import argparse
import contextlib
import fcntl
import json
import os
import re
import resource
import shutil
import signal
import subprocess
import sys
import tempfile
import time
from pathlib import Path
from typing import NoReturn

HERE = Path(__file__).resolve().parent
SHARE = Path("/usr/local/share/selkies-modal/unreal")
sys.path[:0] = [str(SHARE), str(HERE)]

RESULT_PREFIX = "MOODY_TOOL "
# The part that runs in Blender: where the image puts it, else beside this file
INSIDE = next((path for path in (SHARE / "preview_blender.py", HERE / "preview_blender.py") if path.exists()), HERE / "preview_blender.py")
NAME = re.compile(r"^[a-z0-9-]{1,40}$")
UNREAL_ASSET = re.compile(r"^/Game/[A-Za-z0-9_/.-]{1,200}$")
READABLE = (".glb", ".gltf", ".fbx", ".obj", ".blend")
ASSET_SIZE, ASSET_SIZE_MOST = 768, 1024
OVERVIEW_SIZE, OVERVIEW_SIZE_MOST = 1024, 2048
ASSET_THREADS = 4
ASSET_SECONDS = 120.0
OVERVIEW_SECONDS = 30.0
INDEX_MOST = 50
# What an `unreal-asset` preview says where it shows Unreal Engine's export rather than the file the asset came from
FLAT_MATERIALS = (
    "Its materials are shown as plain colors: Unreal Engine bakes materials into a glTF file only where it draws pictures, "
    "which this machine does not."
)
# The studio backdrop an asset is laid over: its top and bottom colors
BACKDROP = ((70, 75, 84), (30, 32, 37))


class Failed(Exception):
    """What the command could not do, in a sentence, and the status it ends with."""

    def __init__(self, message: str, status: int = 1) -> None:
        super().__init__(message)
        self.status = status


def finish(answer: dict, status: int) -> NoReturn:
    """Print the answer as the last line and end with `status`."""
    print(json.dumps(answer), flush=True)
    sys.exit(status)


def project_folder() -> Path:
    """The session's project folder (`selkies-modal-project`), or the current directory outside a session.

    It is kept as the session names it, not resolved, so the pictures are named under the workspace the agent
    sees rather than under the Volume's mount the workspace links to.
    """
    try:
        found = subprocess.run(["selkies-modal-project"], capture_output=True, text=True, check=True, timeout=10).stdout.strip()
        return Path(found)
    except (OSError, subprocess.SubprocessError):
        return Path.cwd()


def previews() -> Path:
    """`renders/previews/` in the project folder, made if it is not there yet."""
    folder = project_folder() / "renders" / "previews"
    folder.mkdir(parents=True, exist_ok=True)
    return folder


def inside_project(given: str, kinds: tuple[str, ...] = READABLE) -> Path:
    """A file of the project folder, of one of `kinds`, its links followed, named under the folder as the session names it.

    Raises:
        Failed: (2) it resolves outside the project folder, is not a file, or is of a kind no preview reads.
    """
    folder = project_folder()
    root = folder.resolve()
    candidate = Path(given)
    path = (candidate if candidate.is_absolute() else folder / candidate).resolve()
    if not str(path).startswith(str(root) + os.sep):
        raise Failed(f"{given} is outside this project's folder; a preview reads files of {folder}.", 2)
    if not path.is_file():
        raise Failed(f"{given} is not a file in this project's folder.", 2)
    if path.suffix.lower() not in kinds:
        raise Failed(f"This reads {', '.join(kinds)} files, not {path.suffix or 'a file with no extension'}.", 2)
    return folder / path.relative_to(root)


def named(given: str | None, fallback: str) -> str:
    """The name asked for, checked against `NAME`, else one made from `fallback`.

    Raises:
        Failed: (2) the name asked for is not lowercase letters, digits, and hyphens, 1 to 40 of them.
    """
    if given is not None:
        if not NAME.match(given):
            raise Failed(f"--name {given!r} is not a name: use 1 to 40 lowercase letters, digits, and hyphens.", 2)
        return given
    made = re.sub(r"[^a-z0-9]+", "-", re.sub(r"([a-z0-9])([A-Z])", r"\1-\2", fallback).lower()).strip("-")[:40].strip("-")
    return made or "asset"


def sized(given: int | None, default: int, most: int) -> int:
    """A picture's size in pixels, `default` unless given, between 64 and `most`.

    Raises:
        Failed: (2) outside those limits.
    """
    if given is None:
        return default
    if not 64 <= given <= most:
        raise Failed(f"--size is between 64 and {most} pixels, not {given}.", 2)
    return given


def indexed(kind: str, name: str, picture: Path, source: str) -> None:
    """Put a picture at the head of `renders/previews/index.json`, newest first, at most `INDEX_MOST`, under a lock.

    The index is rewritten whole into a file beside it and moved over it, so a reader never sees half of one.
    """
    folder = previews()
    index = folder / "index.json"
    with open(folder / ".index.lock", "w") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        try:
            entries = json.loads(index.read_text())
            entries = [entry for entry in entries if isinstance(entry, dict)] if isinstance(entries, list) else []
        except (OSError, ValueError):
            entries = []
        made_at = time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())
        entries = [{"kind": kind, "name": name, "picture": str(picture), "made_at": made_at, "source": source}] + [
            entry for entry in entries if entry.get("picture") != str(picture)
        ]
        written = folder / ".index.json.new"
        written.write_text(json.dumps(entries[:INDEX_MOST], indent=1))
        written.replace(index)


def bounded(command: list[str], seconds: float) -> subprocess.CompletedProcess:
    """Run a command in a process group of its own, ended whole after `seconds`.

    Raises:
        subprocess.TimeoutExpired: it ran past `seconds`; it and every process it started were ended.
    """
    process = subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True, errors="replace", start_new_session=True)
    try:
        said, _ = process.communicate(timeout=seconds)
    except subprocess.TimeoutExpired:
        with contextlib.suppress(ProcessLookupError):
            os.killpg(process.pid, signal.SIGKILL)
        process.communicate()
        raise
    return subprocess.CompletedProcess(command, process.returncode, said, "")


def backdropped(rendered: Path, out: Path) -> dict:
    """Lay a render with a transparent film over the studio backdrop and save it; how bright the asset came out.

    The backdrop is a vertical gradient (`BACKDROP`). The brightness is the mean of the asset's pixels' brightest
    channel, of 1, where the render is opaque, which says whether the asset came out black.
    """
    from PIL import Image, ImageChops, ImageStat

    with Image.open(rendered) as opened:
        picture = opened.convert("RGBA")
    width, height = picture.size
    top, bottom = BACKDROP
    ramp = Image.linear_gradient("L").resize((width, height))
    backdrop = Image.composite(Image.new("RGB", (width, height), bottom), Image.new("RGB", (width, height), top), ramp)
    backdrop.paste(picture, (0, 0), picture)
    backdrop.save(out)
    alpha = picture.getchannel("A").point(lambda level: 255 if level > 200 else 0)
    red, green, blue, _ = picture.split()
    brightest = ImageChops.lighter(ImageChops.lighter(red, green), blue)
    covered = ImageStat.Stat(alpha).mean[0] / 255
    mean = ImageStat.Stat(brightest, mask=alpha).mean[0] / 255 if covered > 0 else 0.0
    return {"brightness": round(mean, 3), "covered": round(covered, 3)}


def views_sheet(views: list[dict], out: Path) -> Path:
    """Lay the four views out two by two, each labeled in its corner, over the backdrop, and save the sheet."""
    from PIL import Image, ImageDraw

    from preview_overview import font

    laid = []
    for view in views:
        flat = Path(view["picture"]).with_suffix(".flat.png")
        backdropped(Path(view["picture"]), flat)
        laid.append((view["name"], Image.open(flat).convert("RGB")))
    side = laid[0][1].size[0]
    sheet = Image.new("RGB", (side * 2, side * 2), BACKDROP[1])
    draw = ImageDraw.Draw(sheet)
    lettering = font(max(12, side // 22))
    for index, (label, picture) in enumerate(laid):
        row, column = divmod(index, 2)
        sheet.paste(picture, (column * side, row * side))
        draw.text((column * side + side // 28, row * side + side // 28), label, font=lettering, fill=(235, 238, 242),
                  stroke_width=2, stroke_fill=(20, 22, 26))
        picture.close()
    draw.line([(side, 0), (side, side * 2)], fill=BACKDROP[1], width=2)
    draw.line([(0, side), (side * 2, side)], fill=BACKDROP[1], width=2)
    sheet.save(out)
    return out


def blender_preview(file: Path, name: str, views: bool, size: int, scratch: Path, folder: Path | None = None,
                    level: dict | None = None) -> dict:
    """Render a file in a Blender without a window (`preview_blender.py`) and lay it over the backdrop.

    The picture goes into `folder`, `renders/previews/assets/` unless given. `level`, for a level's render, says
    so and whether its materials are to be clay (`{"level": true, "clay": bool}`).

    Raises:
        Failed: (1) no Blender, Blender refused the file, ended without an answer, or ran past `ASSET_SECONDS`.
    """
    if shutil.which("blender") is None:
        raise Failed("This machine has no Blender to render a preview with.")
    folder = folder or previews() / "assets"
    folder.mkdir(parents=True, exist_ok=True)
    asked = {
        "file": str(file), "out": str(scratch / f"{name}.png"), "views": views, "views_out": str(scratch / name),
        "size": size, "threads": ASSET_THREADS, **(level or {}),
    }
    command = [
        "blender", "-b", "--factory-startup", "-noaudio", "-t", str(ASSET_THREADS), "--python-exit-code", "1",
        "--python", str(INSIDE), "--", json.dumps(asked),
    ]
    try:
        ran = bounded(command, ASSET_SECONDS)
    except subprocess.TimeoutExpired:
        raise Failed(f"The preview of {file.name} took longer than {ASSET_SECONDS:g} s and was stopped; the asset may be too heavy to preview here.") from None
    answer = next((json.loads(line[len(RESULT_PREFIX):]) for line in ran.stdout.splitlines() if line.startswith(RESULT_PREFIX)), None)
    if answer is None:
        said = [line for line in ran.stdout.splitlines() if re.match(r"\w+(\.\w+)*(Error|Exception)\b", line) or "ERROR" in line]
        tail = (said or ran.stdout.strip().splitlines() or ["it said nothing"])[-1][:300]
        raise Failed(f"Blender ended with status {ran.returncode} and no preview: {tail}")
    if "error" in answer:
        raise Failed(answer["error"])
    picture = folder / f"{name}.png"
    light = backdropped(Path(answer["picture"]), picture)
    sheet = views_sheet(answer["views"], folder / f"{name}-views.png") if answer["views"] else None
    if light["covered"] == 0:
        answer["note"] = "The picture came out empty: the asset may be transparent, or too thin to see at this size."
    elif light["brightness"] < 0.04:
        answer["note"] = "The asset came out nearly black: its materials may be dark or need textures that did not load."
    return {**answer, "picture": str(picture), "sheet": str(sheet) if sheet else None, **light}


def peak_mb() -> int:
    """The most memory any one finished child process held, in megabytes (Linux reports kilobytes)."""
    return round(resource.getrusage(resource.RUSAGE_CHILDREN).ru_maxrss / 1024)


def asset(file_given: str, name_given: str | None, views: bool, size_given: int | None) -> dict:
    """Preview a file of the project folder."""
    began = time.monotonic()
    file = inside_project(file_given)
    name = named(name_given, file.stem)
    size = sized(size_given, ASSET_SIZE, ASSET_SIZE_MOST)
    with tempfile.TemporaryDirectory(prefix="moody-preview-") as scratch:
        made = blender_preview(file, name, views, size, Path(scratch))
    indexed("asset", name, Path(made["picture"]), str(file))
    return result("asset", name, made, began)


def result(kind: str, name: str, made: dict, began: float) -> dict:
    """What an asset preview prints."""
    answer = {
        "ok": True, "kind": kind, "name": name, "picture": made["picture"], "sheet": made["sheet"],
        "seconds": round(time.monotonic() - began, 1), "device": "CPU", "triangles": made["triangles"],
        "size_cm": made["size_cm"], "peak_mb": peak_mb(),
    }
    if made.get("note"):
        answer["note"] = made["note"]
    return answer


def editor_python(source: str, seconds: float) -> None:
    """Run Python in the open Unreal daemon or editor (`selkies-modal-unreal-python`).

    What the Python has to say it writes to a file it is told of, rather than prints: Epic's MCP runs Python
    with its prints going to the engine's log, not back to the caller, so a file is the one way back that every
    transport keeps.

    Raises:
        Failed: (3) nothing answers, or it is busy past `seconds`; (1) the Python raised, with its last line.
    """
    runner = shutil.which("selkies-modal-unreal-python")
    command = [runner] if runner else [sys.executable, str(HERE / "python.py")]
    with tempfile.TemporaryDirectory(prefix="moody-preview-") as scratch:
        script = Path(scratch) / "export.py"
        script.write_text(source)
        try:
            ran = bounded([*command, str(script)], seconds)
        except subprocess.TimeoutExpired:
            raise Failed(f"Unreal Engine did not finish the export within {seconds:g} s.", 3) from None
    lines = ran.stdout.splitlines()
    if ran.returncode == 1:
        raise Failed(f"Unreal Engine is not answering: {(lines or ['it said nothing'])[-1][:300]}", 3)
    if ran.returncode != 0:
        raise Failed(f"The export raised in Unreal Engine: {(lines or ['no traceback'])[-1][:300]}")


# The export, run in Unreal Engine's Python: its imports at the top, as Epic's MCP requires of a script it runs
EXPORT = r'''
import json
import os

import unreal

path, out, answer = {path!r}, {out!r}, {answer!r}


def say(said):
    with open(answer, "w") as written:
        json.dump(said, written)


def exported(thing):
    options = unreal.GLTFExportOptions()
    baked = "-nullrhi" not in unreal.SystemLibrary.get_command_line().lower()
    if not baked:
        options.set_editor_property("bake_material_inputs", unreal.GLTFMaterialBakeMode.DISABLED)
    messages = unreal.GLTFExporter.export_to_gltf(thing, out, options, set())
    errors = [str(error) for error in (getattr(messages, "errors", None) or [])]
    return os.path.isfile(out), baked, "; ".join(errors)


if getattr(unreal, "GLTFExporter", None) is None:
    say({{"unsupported": "Unreal Engine's glTF exporter is not enabled here."}})
elif not path:
    world = unreal.UnrealEditorSubsystem().get_editor_world()
    if world is None:
        say({{"error": "No level is open in Unreal Engine."}})
    else:
        ok, baked, errors = exported(world)
        level = world.get_path_name().split(".")[0]
        say({{"file": out, "level": level, "baked": baked}} if ok else {{"error": f"Unreal Engine did not export {{level}}: {{errors or 'no reason given'}}"}})
else:
    asset = unreal.EditorAssetLibrary.load_asset(path)
    if asset is None:
        say({{"error": f"{{path}} is not an asset of this project."}})
    elif not isinstance(asset, (unreal.StaticMesh, unreal.SkeletalMesh)):
        say({{"error": f"{{path}} is a {{asset.get_class().get_name()}}; a preview renders static and skeletal meshes."}})
    else:
        ok, baked, errors = exported(asset)
        imported = asset.get_editor_property("asset_import_data")
        source = imported.get_first_filename() if imported is not None else ""
        say({{"file": out, "source_file": source, "baked": baked}} if ok else {{"error": f"Unreal Engine did not export {{path}}: {{errors or 'no reason given'}}"}})
'''


def exported(path: str, glb: Path, seconds: float) -> dict:
    """Export a `/Game` mesh, or the open level where `path` is empty, to `glb` in Unreal Engine; what it said.

    Raises:
        Failed: (4) the glTF exporter is not enabled; (3) Unreal Engine is not answering; (1) the export failed.
    """
    answer = glb.with_name("answer.json")
    editor_python(EXPORT.format(path=path, out=str(glb), answer=str(answer)), seconds)
    try:
        said = json.loads(answer.read_text())
    except (OSError, ValueError):
        raise Failed(f"Unreal Engine ran the export of {path or 'the level'} and said nothing of it.") from None
    if "unsupported" in said:
        raise Failed(said["unsupported"] + (" A rendered overview is not offered here; the map is drawn without --render." if not path
                                            else " Preview the asset's source file instead."), 4 if not path else 1)
    if "error" in said:
        raise Failed(said["error"])
    return said


def unreal_asset(path: str, name_given: str | None, views: bool, size_given: int | None) -> dict:
    """Export a `/Game` mesh to glTF in the open Unreal daemon and preview it."""
    began = time.monotonic()
    if not UNREAL_ASSET.match(path) or ".." in path:
        raise Failed(f"{path} is not a /Game asset path such as /Game/Characters/SK_Hero.", 2)
    name = named(name_given, path.rstrip("/").rsplit("/", 1)[-1].split(".")[0])
    size = sized(size_given, ASSET_SIZE, ASSET_SIZE_MOST)
    with tempfile.TemporaryDirectory(prefix="moody-preview-") as scratch:
        os.chmod(scratch, 0o755)
        glb = Path(scratch) / f"{name}.glb"
        said = exported(path, glb, ASSET_SECONDS)
        original = source_file(said.get("source_file") or "")
        made = blender_preview(original or glb, name, views, size, Path(scratch))
    indexed("asset", name, Path(made["picture"]), path)
    answer = {**result("asset", name, made, began), "source": path}
    if original is not None:
        answer["rendered_from"] = str(original)
    elif not said.get("baked"):
        answer["note"] = " ".join(filter(None, [made.get("note"), FLAT_MATERIALS]))
    return answer


def source_file(named_by_unreal: str) -> Path | None:
    """The file an asset was imported from, where it is still in the project folder and a preview reads it, else `None`."""
    if not named_by_unreal:
        return None
    try:
        return inside_project(named_by_unreal)
    except Failed:
        return None


def inspected(seconds: float) -> dict:
    """What `headless_inspect_scene` answers in the open Unreal daemon, as a dictionary.

    It is asked through `selkies-modal-unreal-mcp call`, whose one line of JSON carries the tool's answer as
    `structured` or as JSON `text`; an answer longer than its text limit is written to a file named in
    `full_text`, which is read and then removed, since it was made only for this.

    Raises:
        Failed: (3) the daemon is not answering or ran past `seconds`; (1) it answered with an error or no scene.
    """
    runner = shutil.which("selkies-modal-unreal-mcp")
    command = [runner] if runner else [sys.executable, str(HERE / "mcp.py")]
    try:
        ran = bounded([*command, "call", "headless_inspect_scene", "{}"], seconds)
    except subprocess.TimeoutExpired:
        raise Failed(f"Unreal Engine did not describe the level within {seconds:g} s.", 3) from None
    lines = [line for line in ran.stdout.splitlines() if line.startswith("{")]
    try:
        answer = json.loads(lines[-1])
    except (IndexError, ValueError):
        raise Failed(f"Unreal Engine's MCP answered nothing readable (status {ran.returncode}).", 3) from None
    if ran.returncode == 3:
        raise Failed(answer.get("error") or "Unreal Engine is not answering.", 3)
    if not answer.get("ok"):
        raise Failed(f"Unreal Engine could not describe the level: {str(answer.get('error') or answer.get('text') or 'no reason given')[:300]}")
    return scene_of(answer)


def scene_of(answer: dict) -> dict:
    """The scene in an answer of `selkies-modal-unreal-mcp call`: its structured content, its whole text, or its text.

    Raises:
        Failed: (1) the answer holds no scene.
    """
    structured = answer.get("structured")
    if isinstance(structured, dict) and "actors" in structured:
        return structured
    text = answer.get("text") or ""
    whole = answer.get("full_text")
    if whole:
        whole_path = Path(whole)
        with contextlib.suppress(OSError):
            text = whole_path.read_text()
            whole_path.unlink()
    try:
        scene = json.loads(text)
    except ValueError:
        raise Failed("Unreal Engine's description of the level is not JSON.") from None
    if not isinstance(scene, dict) or not isinstance(scene.get("actors"), list):
        raise Failed("Unreal Engine's description of the level lists no actors.")
    return scene


def overview(size_given: int | None, scene_file: str | None, render: bool) -> dict:
    """Draw the open level, or a saved description of one, as a top-down map."""
    began = time.monotonic()
    if render:
        if scene_file is not None:
            raise Failed("--scene draws a saved description and --render renders the open level: give one of them.", 2)
        return rendered_overview(size_given, began)
    size = sized(size_given, OVERVIEW_SIZE, OVERVIEW_SIZE_MOST)
    if scene_file is not None:
        path = inside_project(scene_file, (".json",))
        try:
            loaded = json.loads(path.read_text())
        except (OSError, ValueError) as error:
            raise Failed(f"{scene_file} is not a level description: {error}", 2) from None
        scene = loaded if isinstance(loaded, dict) and "actors" in loaded else scene_of(loaded)
    else:
        scene = inspected(OVERVIEW_SECONDS - 4)
    from preview_overview import draw, level_slug

    picture, shown = draw(scene, size)
    folder = previews() / "overview"
    folder.mkdir(parents=True, exist_ok=True)
    out = folder / f"{level_slug(shown['level'])}-{time.strftime('%Y%m%d-%H%M%S')}.png"
    picture.save(out)
    indexed("overview", level_slug(shown["level"]), out, str(scene.get("level") or scene.get("world") or shown["level"]))
    return {
        "ok": True, "kind": "overview", "picture": str(out), "level": scene.get("level") or shown["level"],
        "actors": shown["actors"], "extent_m": shown["extent_m"], "bounds": shown["bounds"],
        "seconds": round(time.monotonic() - began, 1),
    }


def rendered_overview(size_given: int | None, began: float) -> dict:
    """The open level exported to glTF by Unreal Engine and rendered in Blender from a high corner, as a model.

    Its materials are clay where Unreal Engine could not bake them; its lights are the studio's, since a level's
    own are in its units and scale.
    """
    from preview_overview import level_slug

    size = sized(size_given, ASSET_SIZE, ASSET_SIZE_MOST)
    with tempfile.TemporaryDirectory(prefix="moody-preview-") as scratch:
        os.chmod(scratch, 0o755)
        said = exported("", Path(scratch) / "level.glb", OVERVIEW_SECONDS)
        name = f"{level_slug(said['level'].rsplit('/', 1)[-1])}-{time.strftime('%Y%m%d-%H%M%S')}-render"
        made = blender_preview(Path(said["file"]), name, False, size, Path(scratch), previews() / "overview",
                               {"level": True, "clay": not said.get("baked")})
    indexed("overview", level_slug(said["level"].rsplit("/", 1)[-1]), Path(made["picture"]), said["level"])
    return {
        "ok": True, "kind": "overview", "picture": made["picture"], "level": said["level"], "rendered": True,
        "triangles": made["triangles"], "extent_m": [round(axis / 100, 1) for axis in made["size_cm"][:2]],
        "seconds": round(time.monotonic() - began, 1), "peak_mb": peak_mb(),
    }


class Arguments(argparse.ArgumentParser):
    """An argument parser whose refusals are the command's own: one line of JSON and status 2."""

    def error(self, message: str) -> NoReturn:
        finish({"ok": False, "error": f"{message} (selkies-modal-unreal-preview asset|unreal-asset|overview --help)"}, 2)


def main() -> None:
    """Make the picture asked for and print what was made."""
    parser = Arguments(prog="selkies-modal-unreal-preview", description="Pictures of an Unreal project for the person.")
    commands = parser.add_subparsers(dest="command", required=True, parser_class=Arguments)
    for kind in ("asset", "unreal-asset"):
        made = commands.add_parser(kind)
        made.add_argument("source", help="a file of the project folder" if kind == "asset" else "a /Game mesh")
        made.add_argument("--name", help="what the picture is called: 1 to 40 lowercase letters, digits, and hyphens")
        made.add_argument("--views", action="store_true", help="also a sheet of four views: front, right, back, and top")
        made.add_argument("--size", type=int, help=f"pixels on a side, {ASSET_SIZE} unless given, at most {ASSET_SIZE_MOST}")
    drawn = commands.add_parser("overview")
    drawn.add_argument("--size", type=int, help=f"pixels on the long side, {OVERVIEW_SIZE} unless given, at most {OVERVIEW_SIZE_MOST}")
    drawn.add_argument("--scene", help="a saved headless_inspect_scene answer to draw instead of asking Unreal Engine")
    drawn.add_argument("--render", action="store_true", help="render the level in Blender from Unreal Engine's glTF export")
    options = parser.parse_args()
    try:
        if options.command == "asset":
            answer = asset(options.source, options.name, options.views, options.size)
        elif options.command == "unreal-asset":
            answer = unreal_asset(options.source, options.name, options.views, options.size)
        else:
            answer = overview(options.size, options.scene, options.render)
    except Failed as failed:
        finish({"ok": False, "error": str(failed)}, failed.status)
    finish(answer, 0)


if __name__ == "__main__":
    main()
