# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Publishing the session's Unreal project as a web site: `selkies-modal-unreal-tool web-publish`.

    selkies-modal-unreal-tool web-publish --project-id ID [--if-changed]

The project is packaged for the browser with Epic's own command for it,
`RunUAT.sh BuildCookRun -platform=Wasm -clientconfig=Shipping` (`uat_command`),
which builds, cooks, stages, packs into IoStore containers, packages (the
page's manifests and the `.br` siblings), and archives the staged site, `Wasm`,
beside the files that must never go public, `Wasm-Debug`. The engine's own
check of a stage (`check_stage.py`: manifests, SHA-1s, `.br` siblings, no debug
files, the release scan) runs on the result, and only a stage that passes is
copied into the workspace as `web/<project id>/<build id>/`, from where Moody's
play site serves it (`moody/UNREAL.md`, The game on the web).

**What it answers.** One JSON object on the last line of standard output,
exit 0, whatever became of the publish; nothing on standard error ever looks
like one, so a reader that takes the last such line finds it:

- `{"ok": true, "changed": true, "build", "seconds", "bytes", "files"}`: a
  new build is in place;
- `{"ok": true, "changed": false, "build"}`: with `--if-changed`, the files
  the build is made of are the ones the build in place was made of
  (`source_digest`);
- `{"ok": false, "error", "log"}`: one sentence a person can act on, read from
  what failed (`failure`), and the whole of the publish's log,
  `web/<project id>/publish.log`, a failure nothing foresaw among them, its
  traceback in the log; `{"ok": false, "error"}` alone where no publish
  started (another holds the machine's lock, or the project has no game to
  publish), so no log of an earlier publish is named for it.

It exits nonzero, with no JSON, only where it could not run at all (a project
id that is not one).

**The build id** is the UTC second the publish starts packaging, after the
editor saved (`build_id`). Beside each build, `<build id>.sources` holds the
digest of the files it was made of (`source_digest`: every source file's
place, size, and time written), which `--if-changed` compares the project's
files with now, so a deleted, renamed, or moved asset is a change as much as
an edited one. The two newest builds are kept (the one the link plays and
the one before, which a tab opened before the switch still reads), and every
build `--keep` names, since the control plane decides which build the link
plays and a publish it recorded as failed is not it; older ones are deleted
(`prune`).

**Into place without a half-written folder.** The site is copied into a
dotted folder beside the builds (`.<build id>.<machine>.part`, which no
reader serves), written to the Volume, and only then renamed to its id, so a
build's folder is whole whenever it exists under that name. A person runs
several machines at once, all on one workspace, so a part is deleted by the
next publish of the machine that wrote it (`MACHINE`), or by any publish once
it is older than a publish may run. A stage holding a link is refused, and
nothing is copied through one: the site is public, and a link's target is
not the game's.

**Where the rest stays.** The stage and the archive with `Wasm-Debug` live
on the machine's own disk (`local_root`), never on the Volume, whose file
count is shared by every user. The cook writes its output into the project's
`Saved/Cooked` (45 files for the Third Person template), where it stays,
and its incremental state into the Zen server's data,
which is kept in the workspace after each successful publish and brought back
on a machine that has none (`zen_storage`). A first publish of the template
added 315 files to the workspace, a republish about 15.

**One at a time, bounded, counted as use.** A publish holds an exclusive lock
on the machine's own disk (`LOCK`) and a second one answers at once that one
runs. The whole publish runs against one deadline, `PUBLISH_SECONDS` after it
began, well inside the control plane's own bound on the command: packaging
is ended, its whole process group, at the deadline, and every step after it
(keeping Zen's data, the Brotli siblings, the engine's check, the copy) runs
on what is left (`left`), so the answer is this module's sentence rather than
a cut. While it runs it
marks the session as in use (`clone.keep_session_in_use`), so the idle stop
does not end the machine under it.

**The open editor.** Its unsaved work is saved first (`moody_unreal.keep`,
without quitting), and it stays open: the cook is a process of its own beside
it. A play session in the editor is not stopped for a publish: the files as
last saved are published, and the log says so.
"""

from __future__ import annotations

import errno
import fcntl
import hashlib
import io
import json
import os
import re
import shutil
import signal
import subprocess
import sys
import time
import traceback
from collections.abc import Callable, Iterator
from contextlib import AbstractContextManager, contextmanager
from dataclasses import dataclass
from pathlib import Path
from typing import IO, Any

import project_index

# Where a project's builds lie in the workspace: `web/<project id>/<build id>/`
WEB = "web"
BUILD_ID = re.compile(r"[0-9]{8}-[0-9]{6}")
BUILD_FORMAT = "%Y%m%d-%H%M%S"
# A Moody project id as the control plane names the project folder (`projects/<id>`)
PROJECT_ID = re.compile(r"[A-Za-z0-9][A-Za-z0-9_-]{0,63}")
# The builds kept: the one the link plays, and the one before it, which a page opened before the switch still reads
KEEP_BUILDS = 2
# How long a whole publish may run, from the save to the answer (`left`): the control plane cuts the command at
# 2700 s (`PUBLISH_SECONDS` in moody/control/service.py), and the 300 s between cover ending packaging's process
# group at the deadline (up to `GROUP_END_SECONDS`), ending the Zen server this publish started (up to
# `ZEN_STOP_SECONDS`), and copying the log, so the answer is always this module's
PUBLISH_SECONDS = 40 * 60
GROUP_END_SECONDS = 30
ZEN_STOP_SECONDS = 60
TIMED_OUT = f"The publish took longer than {PUBLISH_SECONDS // 60} minutes and was stopped; make the game lighter, then publish again."
# What a publish that stopped on a failure nothing foresaw answers; its traceback is in the log
UNEXPECTED = "Publishing stopped on an unexpected error; the publish log says where. Try again."
# What tells this machine's half-written folders in the workspace from another machine's: its Sandbox's id, which
# it keeps while it runs (a process's own id stands in off Modal)
MACHINE = re.sub(r"[^A-Za-z0-9-]", "", os.environ.get("MODAL_SANDBOX_ID", "")) or f"pid{os.getpid()}"
# What the publish answers while another one holds the machine
BUSY = "A publish is already running."
LOCK = Path("/tmp/selkies-modal/web-publish.lock")
# The folders and the file whose change makes a new build, under the project's folder: `Platforms` among them, since
# BuildCookRun reads the project's web settings there (`brotli_quality` too)
SOURCES = ("Content", "Config", "Platforms", "Plugins", "Source")
# The file beside a build that holds the digest of what it was made of
SOURCES_RECORD = "{build}.sources"
ENGINE = Path("/opt/unreal")
# Under the engine: Epic's packaging command, its check of a stage, the emscripten release it takes, and its Python
RUN_UAT = Path("Engine/Build/BatchFiles/RunUAT.sh")
CHECK_STAGE = Path("Engine/Platforms/Wasm/Build/Tools/deploy/check_stage.py")
WASM_SDK = Path("Engine/Platforms/Wasm/Config/Wasm_SDK.json")
ENGINE_PYTHON = Path("Engine/Binaries/ThirdParty/Python3/Linux/bin/python3")
# How long a running editor has to answer before the publish goes on with the files as last saved
EDITOR_ANSWER_SECONDS = 5.0
# Brotli siblings as the engine writes them (`WriteBrotliSiblings` in its WasmPlatform.Automation.cs): files of at least
# this many bytes, at the project's `BrotliQualityRelease` (the engine's default for Shipping) and a 24-bit window, kept
# only where they come out under three quarters of the file; never for an IoStore container (.ucas), whose chunks are
# compressed already
BROTLI_SMALLEST = 1024
BROTLI_QUALITY = 11
BROTLI_WINDOW = 24
BROTLI_SKIPPED = (".br", ".tmp", ".symbols", ".ucas", ".ucas.body", ".ucas.tail")
# The packaging switch that leaves the siblings to this module, and the engine's setting of their quality
NO_BROTLI = "-WasmNoBrotli"
# Siblings compressed as the image is built, named by the SHA-1 of the file each compresses: the engine's prebuilt
# game, the same bytes in every Blueprint-only project; the image names their folder (`emscripten_layer` in
# sandbox.py), and a machine whose image has none compresses the game once and takes it from its earlier builds
BAKED_SIBLINGS = Path(os.environ["SELKIES_MODAL_UNREAL_BROTLI"]) if os.environ.get("SELKIES_MODAL_UNREAL_BROTLI") else None
BROTLI_SETTING = re.compile(r"^\s*BrotliQualityRelease\s*=\s*(\d+)\s*$", re.M)
# The free space on the machine's own disk below which a publish does not start: about twice the 0.9 GB a publish
# of the Third Person template keeps there (its stage, archive, and log, 565 MB, and Zen's data, 341 MB)
MIN_FREE_BYTES = 2 * 2**30


# Unreal Zen Storage, which the cook keeps its output in: the port the engine reaches it on, and its readiness
ZEN_PORT = 8558
ZEN_READY = f"http://127.0.0.1:{ZEN_PORT}/health/ready"
# Where a Zen server this module starts keeps its data, where the engine's own launch keeps it: the machine's disk
ZEN_DATA = Path.home() / ".config" / "Epic" / "UnrealEngine" / "Common" / "Zen" / "Data"
ZEN_BINARY = Path("Engine/Binaries/Linux/zenserver")
ZEN_START_SECONDS = 30
# Where the workspace keeps a copy of Zen's data between machines, and the record of a whole copy in it
ZEN_KEPT = Path(".cache") / "zen"
ZEN_RECORD = "kept.json"


def local_root() -> Path:
    """Where a project's cook, stage, and archive stay between publishes: the machine's own disk, outside the workspace."""
    return Path(os.environ.get("SELKIES_MODAL_WEB_CACHE", str(Path.home() / ".cache" / "moody-web")))


class Refused(Exception):
    """A publish that did not happen, with the one sentence a person reads."""


@dataclass
class Outcome:
    """What a publish answers, as the JSON object `answer` prints."""

    fields: dict[str, Any]

    def line(self) -> str:
        """The answer as one line of JSON."""
        return json.dumps(self.fields)


def build_folders(web_dir: Path) -> list[Path]:
    """The project's builds, oldest first: the folders named like a build id with a page in them."""
    if not web_dir.is_dir():
        return []
    return sorted(
        (entry for entry in web_dir.iterdir() if BUILD_ID.fullmatch(entry.name) and (entry / "index.html").is_file()),
        key=lambda entry: entry.name,
    )


def source_files(project: Path) -> Iterator[Path]:
    """The files a build is made of: the `.uproject`, and what lies under `SOURCES`, without what Unreal regenerates there.

    The walk is the workspace's (`project_index.skipped`): no links followed, hidden folders and `Intermediate`,
    `Saved`, `Binaries`, and `DerivedDataCache` left out, which a plugin's build writes into.
    """
    yield project
    pending = [project.parent / name for name in SOURCES]
    while pending:
        folder = pending.pop()
        try:
            entries = list(os.scandir(folder))
        except OSError:
            continue
        for entry in entries:
            if entry.is_dir(follow_symlinks=False):
                if not project_index.skipped(entry.name):
                    pending.append(Path(entry.path))
            elif entry.is_file(follow_symlinks=False):
                yield Path(entry.path)


def source_digest(project: Path) -> str:
    """The digest of the files a build is made of: each one's place under the project's folder, size, and time written.

    A newest-time comparison misses what leaves no newer file behind: an asset deleted, renamed, or moved, and a
    file copied in with its time kept. Every one of those changes the sorted list this digests.
    """
    root = project.parent
    listed = []
    for path in source_files(project):
        try:
            written = path.stat(follow_symlinks=False)
        except OSError:
            continue
        listed.append((path.relative_to(root).as_posix(), written.st_size, written.st_mtime_ns))
    return hashlib.sha256(json.dumps(sorted(listed)).encode()).hexdigest()


def recorded_digest(web_dir: Path, build: str) -> str | None:
    """The digest of the files `build` was made of, `None` where it has no record."""
    try:
        return (web_dir / SOURCES_RECORD.format(build=build)).read_text().strip()
    except OSError:
        return None


def build_id(now: Callable[[], float] = time.time, sleep: Callable[[float], None] = time.sleep) -> str:
    """The id of a build started now: the next whole UTC second, waited for.

    The wait keeps the publishes of a machine, which run one at a time, from sharing an id.
    """
    epoch = int(now()) + 1
    wait = epoch - now()
    if wait > 0:
        sleep(wait)
    return time.strftime(BUILD_FORMAT, time.gmtime(epoch))


def prune(web_dir: Path, keep: int = KEEP_BUILDS, named: frozenset[str] = frozenset()) -> list[str]:
    """Delete all but the `keep` newest builds and the builds `named`, and the parts publishes left half-copied.

    A part is this machine's (`MACHINE`), whose publish runs one at a time, or one older than any publish may run;
    another machine's part may be a copy under way. Returns the builds deleted.
    """
    builds = build_folders(web_dir)
    kept = {folder.name for folder in builds[max(0, len(builds) - keep):]} | named if keep else set(named)
    gone = [folder.name for folder in builds if folder.name not in kept]
    for name in gone:
        shutil.rmtree(web_dir / name, ignore_errors=True)
        (web_dir / SOURCES_RECORD.format(build=name)).unlink(missing_ok=True)
    for part in web_dir.glob(".*.part"):
        try:
            abandoned = part.name.endswith(f".{MACHINE}.part") or part.stat().st_mtime < time.time() - PUBLISH_SECONDS
        except OSError:
            continue
        if abandoned:
            shutil.rmtree(part, ignore_errors=True)
    return gone


def left(deadline: float) -> float:
    """The seconds a publish has left before `deadline`, a `time.monotonic` reading.

    Raises:
        subprocess.TimeoutExpired: none are left.
    """
    remaining = deadline - time.monotonic()
    if remaining <= 0:
        raise subprocess.TimeoutExpired("web-publish", PUBLISH_SECONDS)
    return remaining


def bounded_copy(deadline: float) -> Callable[[str, str], object]:
    """A `copytree` copy function that copies a file as `shutil.copy2` does, while the publish has time left."""

    def copy(source: str, target: str) -> object:
        left(deadline)
        return shutil.copy2(source, target)

    return copy


def place(site: Path, web_dir: Path, build: str, deadline: float) -> tuple[int, int]:
    """Copy the staged site to `web_dir/<build>`, whole or not at all under that name; returns its files and bytes.

    The copy is written under `.<build>.<machine>.part` and renamed: a reader that finds the build's folder finds
    every file of it. Nothing more is needed for another container to see it: a running Sandbox's files reached a
    container that reloads the Volume in 2 to 8 s, and `sync` made no measurable difference. The site is public,
    so a stage holding a link is refused rather than copied through it, and no link is ever followed.

    Raises:
        Refused: the stage holds a link, or the copy did not fit, with why.
        subprocess.TimeoutExpired: the publish ran out of time (`left`); no part is left behind.
    """
    if any(path.is_symlink() for path in site.rglob("*")):
        raise Refused("The packaged game holds a link to a file outside it, which a public site must not carry; "
                      "remove links from the project's folders, then publish again.")
    part = web_dir / f".{build}.{MACHINE}.part"
    shutil.rmtree(part, ignore_errors=True)
    web_dir.mkdir(parents=True, exist_ok=True)
    try:
        shutil.copytree(site, part, symlinks=True, copy_function=bounded_copy(deadline))
        os.rename(part, web_dir / build)
    except subprocess.TimeoutExpired:
        shutil.rmtree(part, ignore_errors=True)
        raise
    except OSError as error:
        shutil.rmtree(part, ignore_errors=True)
        raise Refused(disk_sentence(error) or f"The site could not be written to the workspace: {error.strerror or error}.") from None
    files = [path for path in (web_dir / build).rglob("*") if path.is_file()]
    return len(files), sum(path.stat().st_size for path in files)


def disk_sentence(error: OSError) -> str | None:
    """The sentence for a write that found no room, or `None` for any other failure."""
    if error.errno in (errno.ENOSPC, errno.EDQUOT):
        return "The machine ran out of disk space while packaging; free space in the project or restart Unreal Engine, then publish again."
    return None


def find_project(folder: Path, open_project: Path | None) -> Path:
    """The `.uproject` to publish in the project's folder: the one the editor has open, else the only one there.

    Raises:
        Refused: none is there, the editor has another open, or several are there and none is open.
    """
    if open_project is not None:
        try:
            open_project.resolve().relative_to(folder.resolve())
        except ValueError:
            raise Refused("The Unreal Editor has a project of another folder open; open this project's game, then publish again.") from None
        return open_project
    found = [Path(entry["path"]) for entry in project_index.find(folder) if entry["app"] == "unreal"]
    if not found:
        raise Refused("This project has no Unreal game to publish yet; make or clone one first.")
    if len(found) > 1:
        record = folder / ".moody" / "open.json"
        try:
            kept = (json.loads(record.read_text()).get("unreal") or {}).get("project")
        except (OSError, ValueError, AttributeError):
            kept = None
        if kept and Path(kept) in found:
            return Path(kept)
        raise Refused("This project holds several Unreal games; open the one to publish in the editor, then publish again.")
    return found[0]


def emscripten_problem(engine: Path, environment: dict[str, str]) -> str | None:
    """Why emscripten cannot package for this engine, as a sentence, or `None` where it is the release the engine takes."""
    try:
        wanted = json.loads((engine / WASM_SDK).read_text())["MainVersion"]
    except (OSError, ValueError, KeyError):
        return "This Unreal Engine has no web platform; publishing needs Unreal Engine 5.9 or newer."
    root = environment.get("WASM_EMSDK_ROOT")
    try:
        installed = (Path(root or "/nonexistent") / "upstream" / "emscripten" / "emscripten-version.txt").read_text().strip().strip('"')
    except OSError:
        installed = None
    if installed != wanted:
        return f"This machine lacks emscripten {wanted}, which publishing to the web needs; restart Unreal Engine so it starts from the current image."
    return None


def is_code_project(project: Path) -> bool:
    """Whether the project has C++ modules of its own, which BuildCookRun compiles for its editor and for the web."""
    try:
        return bool(json.loads(project.read_text(encoding="utf-8-sig")).get("Modules"))
    except (OSError, ValueError, AttributeError):
        return False


# What the cook, a commandlet of the editor's binary, is started with: no window, no prompt, no GPU of its own
COOKER_OPTIONS = "-unattended -nopause -nosplash -nullrhi"


def uat_command(engine: Path, project: Path, archive: Path, extra: list[str]) -> list[str]:
    """Epic's packaging of `project` for the web into `archive`, as a Shipping build, which is what may go public.

    A content-only project runs the engine's prebuilt game and editor, so `-nocompileeditor` leaves the editor out of
    the build; a project with C++ has its editor modules built too (a check that costs seconds once the editor was
    built to open it), since the cook runs its game module in the editor. The stage goes beside the archive on
    the machine's own disk rather than in the project's `Saved/StagedBuilds`, which is on the Volume.
    `-cookincremental` is Zen's dependency-tracked cook, which cooks again only the packages a change reaches
    (one actor added: 20 s for 1 of 624 packages, against 111 s for all), and every package where a global
    setting changed.
    """
    command = [
        str(engine / RUN_UAT), "BuildCookRun", f"-project={project}", "-platform=Wasm", "-clientconfig=Shipping",
        "-build", "-cook", "-stage", f"-stagingdirectory={archive.parent / 'stage'}", "-pak", "-iostore", "-package",
        "-archive", f"-archivedirectory={archive}",
        "-unattended", "-utf8output", "-cookincremental", NO_BROTLI, f"-AdditionalCookerOptions={COOKER_OPTIONS}",
    ]
    if not is_code_project(project):
        command.append("-nocompileeditor")
    return command + extra


# What a failed packaging's log says, in order, and the sentence each is told with; `{line}` is the line that said it
FAILURES: tuple[tuple[re.Pattern[str], str], ...] = (
    (re.compile(r"No space left on device|Disk quota exceeded|not enough (free )?(disk )?space", re.I),
     "The machine ran out of disk space while packaging; free space in the project or restart Unreal Engine, then publish again."),
    (re.compile(r"needs emscripten|emscripten .*not installed|Wasm needs emscripten", re.I),
     "This machine lacks the emscripten release the engine needs; restart Unreal Engine so it starts from the current image."),
    (re.compile(r"(?:\.(?:cpp|h|hpp|cs)\(\d+[,)]|\.(?:cpp|h|hpp):\d+:\d+:).*\berror\b", re.I),
     "The game's C++ did not compile for the web: {line}"),
    (re.compile(r"content-only project, and .*UnrealGame.*\.target is missing", re.I),
     "This engine has no prebuilt web game for a Blueprint-only project; add one C++ class to the project, then publish again."),
    (re.compile(r"(LogCook|LogInit|LogLinker|LogBlueprint|LogPackageName|LogAssetRegistry): Error: .*", re.I),
     "The game did not cook for the web: {line}"),
)
FALLBACK = "Packaging for the web failed; the publish log says where."


def failure(log: str, status: int | None) -> str:
    """The one sentence a failed packaging is told with, from its log and its exit status (`None`: it ran out of time)."""
    if status is None:
        return TIMED_OUT
    if status in (-signal.SIGKILL, 137):
        return "The machine ran out of memory while packaging; close what else runs in the editor, then publish again."
    for pattern, sentence in FAILURES:
        for line in log.splitlines():
            if pattern.search(line):
                said = re.sub(r"^\[[^\]]*\]\[[^\]]*\]", "", line).strip()
                return sentence.format(line=shorten(said))
    return FALLBACK


def shorten(text: str, most: int = 200) -> str:
    """One line of a log fit into a sentence: at most `most` characters, ending with a full stop."""
    text = " ".join(text.split())
    if len(text) > most:
        text = text[: most - 1].rstrip() + "…"
    return text if text.endswith((".", "…")) else text + "."


def brotli_quality(project: Path) -> int:
    """The quality the project asks for its Shipping siblings (`BrotliQualityRelease`), the engine's default where unset.

    Read as the engine's settings read it: the project's `Config/DefaultEngine.ini`, then its web settings,
    `Platforms/Wasm/Config/WasmEngine.ini`, the later winning.
    """
    quality = BROTLI_QUALITY
    for ini in (project.parent / "Config" / "DefaultEngine.ini", project.parent / "Platforms" / "Wasm" / "Config" / "WasmEngine.ini"):
        try:
            found = BROTLI_SETTING.findall(ini.read_text(encoding="utf-8-sig", errors="replace"))
        except OSError:
            continue
        if found:
            quality = int(found[-1])
    return min(max(quality, 1), 11)


def sha1_of(path: Path) -> str:
    """The SHA-1 of a file, as the stage's lists carry it."""
    digest = hashlib.sha1()
    with path.open("rb") as read:
        for block in iter(lambda: read.read(1 << 20), b""):
            digest.update(block)
    return digest.hexdigest()


def cache_list(site: Path) -> list[dict[str, Any]]:
    """A stage's `wasm-cache.json`, empty where it has none or it is not a list."""
    try:
        entries = json.loads((site / "wasm-cache.json").read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return []
    return [entry for entry in entries if isinstance(entry, dict)] if isinstance(entries, list) else []


def known_siblings(sites: list[Path]) -> dict[str, Path]:
    """The Brotli siblings earlier stages hold, by the SHA-1 of the file each compresses, the first stage named winning.

    A file `wasm-cache.json` lists counts by the SHA-1 and `br` size it gives, so the game's large files are not read
    again; the page's own scripts, which it does not list (a few hundred kilobytes, the same in every build), are
    hashed here, since compressing them again at quality 11 costs more than reading them.
    """
    known: dict[str, Path] = {}
    for site in sites:
        listed: set[str] = set()
        for entry in cache_list(site):
            url, sha1, size = entry.get("url"), entry.get("sha1"), entry.get("br")
            if isinstance(url, str):
                listed.add(url)
            if not (isinstance(url, str) and isinstance(sha1, str) and isinstance(size, int) and size > 0) or sha1 in known:
                continue
            sibling = site / f"{url}.br"
            try:
                if sibling.resolve().is_relative_to(site.resolve()) and sibling.stat().st_size == size:
                    known[sha1] = sibling
            except OSError:
                continue
        for sibling in site.rglob("*.br"):
            source = sibling.with_suffix("")
            if source.relative_to(site).as_posix() in listed or not source.is_file() or sibling.is_symlink():
                continue
            try:
                known.setdefault(sha1_of(source), sibling)
            except OSError:
                continue
    return known


def not_worth_compressing(sites: list[Path]) -> set[str]:
    """The files earlier builds of this project compressed and kept no sibling for, by the SHA-1 of their bytes.

    The engine keeps a sibling only where it saves a quarter, and its pak of loose files is already compressed: at
    quality 11 its 9 MB took 25 s to be thrown away. The same bytes are not compressed again; `wasm-cache.json`'s
    `br` of 0 for a file at least `BROTLI_SMALLEST` long is the record that they were tried. A file whose bytes
    changed is tried anew, wherever it lies.
    """
    tried: set[str] = set()
    for site in sites:
        for entry in cache_list(site):
            sha1, size, sibling = entry.get("sha1"), entry.get("size"), entry.get("br")
            if isinstance(sha1, str) and isinstance(size, int) and size >= BROTLI_SMALLEST and sibling == 0:
                tried.add(sha1)
    return tried


def baked_siblings(folder: Path) -> dict[str, Path]:
    """The siblings the image carries, by the SHA-1 their names give."""
    if not folder.is_dir():
        return {}
    return {path.stem: path for path in folder.glob("*.br") if re.fullmatch(r"[0-9a-f]{40}", path.stem)}


def earlier_sites(web_dir: Path) -> list[Path]:
    """The sites whose siblings a new build may take: this project's builds, newest first, then each other project's newest.

    The engine's prebuilt game is the same bytes in every Blueprint-only project, so a person's second project takes
    its sibling from their first.
    """
    others = sorted(web_dir.parent.iterdir()) if web_dir.parent.is_dir() else []
    return build_folders(web_dir)[::-1] + [builds[-1] for other in others if other != web_dir and (builds := build_folders(other))]


def compress(source: Path, target: Path, quality: int, deadline: float) -> None:
    """Brotli `source` into `target` at `quality` with the engine's window, while the publish has time left.

    Raises:
        OSError: the encoder failed, with what it said.
        subprocess.TimeoutExpired: the publish ran out of time (`left`).
    """
    made = subprocess.run(
        ["brotli", "--force", f"--quality={quality}", f"--lgwin={BROTLI_WINDOW}", f"--output={target}", str(source)],
        capture_output=True, text=True, timeout=left(deadline),
    )
    if made.returncode != 0:
        raise OSError(made.returncode, f"brotli: {made.stderr.strip()[-200:]}")


def write_siblings(
    site: Path, quality: int, known: dict[str, Path], workers: int, deadline: float, not_worth: frozenset[str] = frozenset(),
) -> dict[str, Any]:
    """Write the stage's Brotli siblings, taking each from `known` where its file's bytes did not change, and list their sizes.

    The engine compresses every file again on every package, and at quality 11 its prebuilt game alone (145 MB,
    the same bytes in every Blueprint-only project) takes minutes; so packaging leaves them out (`NO_BROTLI`) and
    they are written here by the engine's rules (`BROTLI_SMALLEST`, `BROTLI_SKIPPED`, the three-quarters rule), a
    file whose SHA-1 an earlier stage compressed taking that stage's sibling as it is. `wasm-cache.json`'s `br`,
    which the page reads to choose the sibling, is then written with their sizes, one entry a line as the engine
    writes it; like the engine's, it has no sibling of its own, being written after them. A file whose SHA-1
    `not_worth` holds (`not_worth_compressing`) gets none. Returns how many siblings were taken, made, and their
    bytes.

    Raises:
        OSError: a file could not be compressed or written.
        subprocess.TimeoutExpired: the publish ran out of time (`left`).
    """
    from concurrent.futures import ThreadPoolExecutor

    entries = cache_list(site)
    listed = {entry["url"]: entry.get("sha1") for entry in entries if isinstance(entry.get("url"), str)}
    files = [
        path for path in site.rglob("*")
        if path.is_file() and not path.name.endswith(BROTLI_SKIPPED) and not path.name.startswith("Manifest_")
        and path.relative_to(site).as_posix() != "wasm-cache.json"
        and path.stat().st_size >= BROTLI_SMALLEST
    ]
    taken: list[Path] = []
    made: list[Path] = []

    def sibling(path: Path) -> None:
        relative = path.relative_to(site).as_posix()
        sha1 = listed.get(relative) or sha1_of(path)
        if sha1 in not_worth:
            return
        target = path.with_name(path.name + ".br")
        earlier = known.get(sha1)
        if earlier is not None:
            shutil.copyfile(earlier, target)
            taken.append(target)
            return
        temporary = path.with_name(path.name + ".br.tmp")
        compress(path, temporary, quality, deadline)
        if temporary.stat().st_size * 4 < path.stat().st_size * 3:
            os.replace(temporary, target)
            made.append(target)
        else:
            temporary.unlink()

    with ThreadPoolExecutor(max_workers=max(1, workers)) as pool:
        list(pool.map(sibling, sorted(files, key=lambda path: path.stat().st_size, reverse=True)))
    if entries:
        for entry in entries:
            target = site / f"{entry.get('url')}.br"
            entry["br"] = target.stat().st_size if target.is_file() else 0
        text = "[\n" + ",\n".join("  " + json.dumps(entry) for entry in entries) + "\n]\n"
        (site / "wasm-cache.json.tmp").write_text(text, encoding="utf-8")
        os.replace(site / "wasm-cache.json.tmp", site / "wasm-cache.json")
    return {"taken": len(taken), "made": len(made), "bytes": sum(path.stat().st_size for path in taken + made)}


def zen_answers(timeout: float = 2.0) -> bool:
    """Whether a Zen server answers ready on the loopback address the cook reaches."""
    import urllib.error
    import urllib.request

    try:
        with urllib.request.urlopen(ZEN_READY, timeout=timeout) as response:
            return response.status == 200
    except (urllib.error.URLError, ConnectionError, TimeoutError, OSError):
        return False


def start_zen(engine: Path, log: IO[str]) -> subprocess.Popen[bytes]:
    """Start a Zen server on the engine's port over `ZEN_DATA` and return it once it answers.

    Raises:
        Refused: it did not answer within `ZEN_START_SECONDS`.
    """
    ZEN_DATA.mkdir(parents=True, exist_ok=True)
    zen_log = ZEN_DATA.parent / "publish-zenserver.log"
    with zen_log.open("ab") as written:
        process = subprocess.Popen(
            [str(engine / ZEN_BINARY), "--port", str(ZEN_PORT), "--data-dir", str(ZEN_DATA), "--http", "asio", "--quiet"],
            stdout=written, stderr=written, stdin=subprocess.DEVNULL, start_new_session=True,
        )
    began = time.monotonic()
    while time.monotonic() < began + ZEN_START_SECONDS and process.poll() is None:
        if zen_answers():
            log.write(f"== Zen started on 127.0.0.1:{ZEN_PORT} (pid {process.pid}) in {time.monotonic() - began:.1f} s\n")
            return process
        time.sleep(0.5)
    stop_zen(process, log)
    raise Refused("The engine's storage server did not start; restart Unreal Engine, then publish again.")


def stop_zen(process: subprocess.Popen[bytes], log: IO[str]) -> None:
    """End the Zen server this publish started, and wait until it has written its data."""
    began = time.monotonic()
    if process.poll() is None:
        process.terminate()
        try:
            process.wait(timeout=ZEN_STOP_SECONDS)
        except subprocess.TimeoutExpired:
            process.kill()
            process.wait()
    log.write(f"== Zen ended ({process.returncode}) in {time.monotonic() - began:.1f} s\n")


def tree(folder: Path) -> dict[str, int]:
    """Every file under `folder` by its relative path, with its size."""
    return {path.relative_to(folder).as_posix(): path.stat().st_size for path in folder.rglob("*") if path.is_file()} if folder.is_dir() else {}


def keep_zen(data: Path, kept: Path, log: IO[str], deadline: float) -> None:
    """Copy Zen's data, stopped, into the workspace whole, so a machine that starts without it cooks incrementally.

    A person runs several machines at once on one workspace, and each keeps its own Zen data, so a reader must
    only ever find one machine's whole copy. The copy is written under a name of this machine's (`MACHINE`), with
    the record of what it holds, `ZEN_RECORD`, written last, and then swapped in: the copy in place is renamed
    aside and this one renamed to `kept`. A rename onto a folder that exists fails, so of two machines keeping at
    once the second keeps none, and a reader between the two renames finds no copy and cooks everything. The
    whole copy is written each time (354 MB in 1.1 s for the Third Person template's first publish).

    Raises:
        OSError: the copy or a rename failed; no part of this copy is left behind.
        subprocess.TimeoutExpired: the publish ran out of time (`left`); no part of this copy is left behind.
    """
    began = time.monotonic()
    part = kept.with_name(f".{kept.name}.{MACHINE}.part")
    aside = kept.with_name(f".{kept.name}.{MACHINE}.old")
    kept.parent.mkdir(parents=True, exist_ok=True)
    for stale in (part, aside):
        shutil.rmtree(stale, ignore_errors=True)
    try:
        shutil.copytree(data, part, symlinks=True, copy_function=bounded_copy(deadline))
        files = tree(part)
        (part / ZEN_RECORD).write_text(json.dumps(files))
        try:
            os.rename(kept, aside)
        except FileNotFoundError:
            pass
        os.rename(part, kept)
    finally:
        shutil.rmtree(part, ignore_errors=True)
        shutil.rmtree(aside, ignore_errors=True)
    log.write(f"== Zen's data kept: {len(files)} files, {sum(files.values())} bytes, {time.monotonic() - began:.1f} s\n")


def restore_zen(kept: Path, data: Path, log: IO[str], deadline: float) -> None:
    """Bring Zen's data back from the workspace where this machine has none, and the copy there is whole.

    It is copied beside the data folder (`<data>.part`), checked against the copy's record, and only then renamed
    into place, so a copy that fails halfway leaves the folder empty, and a later publish tries again; this one
    goes on without it, cooking everything, which is slower but correct.

    Raises:
        subprocess.TimeoutExpired: the publish ran out of time (`left`); no part is left behind.
    """
    if any(data.rglob("*")) if data.is_dir() else False:
        return
    try:
        record = json.loads((kept / ZEN_RECORD).read_text())
    except (OSError, ValueError):
        return
    began = time.monotonic()
    part = data.with_name(f"{data.name}.part")
    shutil.rmtree(part, ignore_errors=True)
    try:
        part.parent.mkdir(parents=True, exist_ok=True)
        shutil.copytree(kept, part, symlinks=True, ignore=shutil.ignore_patterns(ZEN_RECORD), copy_function=bounded_copy(deadline))
        if tree(part) != record:
            log.write("== Zen's kept data does not match its record; cooking without it\n")
            return
        if data.is_dir():
            data.rmdir()
        os.rename(part, data)
    except OSError as error:
        log.write(f"== Zen's data could not be restored ({error}); cooking without it\n")
        return
    finally:
        shutil.rmtree(part, ignore_errors=True)
    log.write(f"== Zen's data restored from the workspace: {len(record)} files, {time.monotonic() - began:.1f} s\n")


@contextmanager
def zen_storage(engine: Path, workspace: Path, log: IO[str], deadline: float) -> Iterator[list[str]]:
    """Have a Zen server answer for the cook while the block runs; yields the flags that point the cook at it.

    The engine's own launch of Zen reaches it at `localhost`, which a Sandbox resolves to [::1] and does not
    route, so the cook exits (25); `-NoZenAutoLaunch=127.0.0.1` points it at a server on the loopback address
    instead. A server that answers there already is used as it is and never ended. Otherwise one is started
    for the publish and ended after it: Zen's data is the cook's incremental state and the derived data
    together (341 MB in about 100 files for the Third Person template), so it is brought back from the workspace on
    a machine that has none (`restore_zen`), and once a publish succeeds the stopped server's data is kept
    there (`keep_zen`), outside every project folder. A machine with the project alone cooked everything
    again (106 s); with Zen's data it cooked only what changed.
    """
    flags = ["-NoZenAutoLaunch=127.0.0.1"]
    if zen_answers():
        log.write("== a Zen server answers on 127.0.0.1 already; the cook uses it, and its data is not kept\n")
        yield flags
        return
    kept = workspace / ZEN_KEPT
    restore_zen(kept, ZEN_DATA, log, deadline)
    process = start_zen(engine, log)
    succeeded = False
    try:
        yield flags
        succeeded = True
    finally:
        stop_zen(process, log)
    if succeeded:
        try:
            keep_zen(ZEN_DATA, kept, log, deadline)
        except OSError as error:
            log.write(f"== Zen's data was not kept: {error}\n")


# Runs the engine's check of a stage as itself, but for the machine's host name, which its release scan looks for in
# every public file: Modal names every container `modal`, a word the engine's own page and game carry, so the scan
# would find the engine's text rather than a leak. What names this machine is its Sandbox's id, which the check is
# given instead, so the rule still fails a stage that carries it; every other rule runs as the engine wrote it
CHECK_STAGE_RUNNER = (
    "import os, runpy, socket, sys; host = socket.gethostname(); "
    "socket.gethostname = lambda: os.environ.get('MODAL_SANDBOX_ID') or 'sandbox' if host == 'modal' else host; "
    "script = sys.argv[1]; sys.argv = sys.argv[1:]; sys.path.insert(0, script.rsplit('/', 1)[0]); "
    "runpy.run_path(script, run_name='__main__')"
)


def check_stage(engine: Path, stage: Path, log: IO[str], deadline: float) -> str | None:
    """Run the engine's check of a stage on `stage`; `None` where it passes, else the sentence saying what it found.

    Raises:
        subprocess.TimeoutExpired: the publish ran out of time (`left`); the check is ended.
    """
    python = engine / ENGINE_PYTHON
    began = time.monotonic()
    checked = subprocess.run(
        [str(python) if python.exists() else sys.executable, "-c", CHECK_STAGE_RUNNER, str(engine / CHECK_STAGE), str(stage)],
        capture_output=True, text=True, timeout=left(deadline),
    )
    log.write(f"\n== check_stage.py exited {checked.returncode} in {time.monotonic() - began:.1f} s\n{checked.stdout}{checked.stderr}")
    if checked.returncode == 0:
        return None
    lines = [line.strip() for line in (checked.stdout + "\n" + checked.stderr).splitlines() if line.strip()]
    finding = next((line for line in lines if re.search(r"error|fail|missing|found|mismatch", line, re.I)), lines[-1] if lines else "")
    return f"The packaged game failed the engine's own check: {shorten(finding)}" if finding else "The packaged game failed the engine's own check."


def run_bounded(command: list[str], log: IO[str], seconds: float, environment: dict[str, str] | None = None) -> int | None:
    """Run `command` with its output into `log`; its exit status, or `None` where it ran past `seconds` and was ended.

    It runs in a process group of its own, which is ended whole at the bound, so no child of it is left cooking.
    """
    process = subprocess.Popen(command, stdout=log, stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL, start_new_session=True, env=environment)
    try:
        return process.wait(timeout=max(seconds, 1.0))
    except subprocess.TimeoutExpired:
        os.killpg(process.pid, signal.SIGTERM)
        try:
            process.wait(timeout=GROUP_END_SECONDS)
        except subprocess.TimeoutExpired:
            os.killpg(process.pid, signal.SIGKILL)
            process.wait()
        return None


@contextmanager
def held(lock: Path) -> Iterator[bool]:
    """Hold the machine's publish lock while the block runs; yields whether it was free."""
    lock.parent.mkdir(parents=True, exist_ok=True)
    with lock.open("a") as handle:
        try:
            fcntl.flock(handle, fcntl.LOCK_EX | fcntl.LOCK_NB)
        except BlockingIOError:
            yield False
            return
        try:
            yield True
        finally:
            fcntl.flock(handle, fcntl.LOCK_UN)


@dataclass
class Machine:
    """What a publish reaches on its machine, given so tests stand in for each.

    `save` saves the editor's unsaved work and returns the `.uproject` it has open, `None` where no editor answers;
    `storage` holds what the cook keeps its output in for the length of the packaging, given the log and the
    publish's deadline, and yields the flags BuildCookRun takes for it (`zen_storage`).
    """

    workspace: Path
    engine: Path
    local: Path
    save: Callable[[IO[str]], Path | None]
    storage: Callable[[IO[str], float], AbstractContextManager[list[str]]]
    lock: Path = LOCK
    environment: dict[str, str] | None = None


def publish(project_id: str, if_changed: bool, machine: Machine, keep: frozenset[str] = frozenset()) -> Outcome:
    """Publish the project of `project_id` as a web site, or answer why not; see the module's docblock.

    The editor saves first, whether or not a publish runs already, so `--if-changed` compares what the editor
    holds, not only what it last wrote. `keep` names builds no prune deletes: the ones the control plane serves.
    Whatever stops a publish once it holds the lock is answered with the log: a refusal with its sentence, the
    deadline with `TIMED_OUT`, and any other failure with `UNEXPECTED` and its traceback in the log.
    """
    began = time.monotonic()
    web_dir = machine.workspace / WEB / project_id
    folder = machine.workspace / "projects" / project_id
    log_path = web_dir / "publish.log"
    notes = io.StringIO()
    try:
        project = find_project(folder, machine.save(notes))
        notes.write(f"== saved in {time.monotonic() - began:.1f} s\n")
    except Refused as refused:
        return Outcome({"ok": False, "error": str(refused)})
    digest = source_digest(project)
    builds = build_folders(web_dir)
    if if_changed and builds and recorded_digest(web_dir, builds[-1].name) == digest:
        return Outcome({"ok": True, "changed": False, "build": builds[-1].name})
    with held(machine.lock) as free:
        if not free:
            return Outcome({"ok": False, "error": BUSY})
        from clone import keep_session_in_use

        keep_session_in_use()
        work = machine.local / project_id
        work.mkdir(parents=True, exist_ok=True)
        local_log = work / "publish.log"
        with local_log.open("w", encoding="utf-8") as log:
            log.write(notes.getvalue())
            sentence = None
            try:
                fields = packaged(project, machine, web_dir, work, log, began, digest, keep)
            except Refused as refused:
                sentence = str(refused)
            except subprocess.TimeoutExpired:
                sentence = TIMED_OUT
            except Exception:  # every failure is answered with the log, which holds its traceback
                log.write(f"\n{traceback.format_exc()}")
                sentence = UNEXPECTED
            if sentence is not None:
                log.write(f"\n== refused: {sentence}\n")
                fields = {"ok": False, "error": sentence, "log": str(log_path)}
        try:
            web_dir.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(local_log, log_path)
        except OSError:
            pass
        return Outcome(fields)


def packaged(
    project: Path, machine: Machine, web_dir: Path, work: Path, log: IO[str], began: float, digest: str, keep: frozenset[str],
) -> dict[str, Any]:
    """The publish under its lock: package, check, place, record its sources, prune; the answer's fields.

    Every step runs against the deadline `PUBLISH_SECONDS` after `began`. The digest of the build's sources is
    written beside it once it is in place, so a build without one is never taken as unchanged.

    Raises:
        Refused: it stopped short, with the sentence.
        subprocess.TimeoutExpired: it ran out of time.
    """
    deadline = began + PUBLISH_SECONDS
    log.write(f"== project {project}\n")
    environment = dict(os.environ if machine.environment is None else machine.environment)
    problem = emscripten_problem(machine.engine, environment)
    if problem:
        raise Refused(problem)
    if shutil.disk_usage(machine.local).free < MIN_FREE_BYTES:
        raise Refused(disk_sentence(OSError(errno.ENOSPC, "")) or FALLBACK)
    build = build_id()
    archive = work / "archive"
    shutil.rmtree(archive, ignore_errors=True)
    with machine.storage(log, deadline) as extra:
        command = uat_command(machine.engine, project, archive, extra)
        log.write(f"== build {build}\n== {' '.join(command)}\n")
        log.flush()
        packaging = time.monotonic()
        status = run_bounded(command, log, left(deadline), environment)
        log.flush()
        if status != 0:
            text = Path(log.name).read_text(encoding="utf-8", errors="replace")
            raise Refused(failure(text, status))
        log.write(f"== packaged in {time.monotonic() - packaging:.0f} s\n")
    site = archive / "Wasm"
    if not (site / "index.html").is_file():
        raise Refused("Packaging finished without a web page; the publish log says why.")
    began_siblings = time.monotonic()
    try:
        known = {**(baked_siblings(BAKED_SIBLINGS) if BAKED_SIBLINGS else {}), **known_siblings(earlier_sites(web_dir))}
        not_worth = frozenset(not_worth_compressing(build_folders(web_dir)))
        siblings = write_siblings(site, brotli_quality(project), known, max(1, (os.cpu_count() or 2) // 2), deadline, not_worth)
    except OSError as error:
        raise Refused(disk_sentence(error) or f"The game's files could not be compressed for the web: {shorten(str(error))}") from None
    log.write(f"== Brotli siblings: {siblings['taken']} taken from earlier builds, {siblings['made']} made, "
              f"{siblings['bytes']} bytes, {time.monotonic() - began_siblings:.0f} s\n")
    problem = check_stage(machine.engine, site, log, deadline)
    if problem:
        raise Refused(problem)
    placing = time.monotonic()
    files, size = place(site, web_dir, build, deadline)
    (web_dir / SOURCES_RECORD.format(build=build)).write_text(digest)
    gone = prune(web_dir, named=keep)
    log.write(f"== placed {build}: {files} files, {size} bytes, {time.monotonic() - placing:.1f} s; deleted {', '.join(gone) or 'none'}\n")
    return {"ok": True, "changed": True, "build": build, "seconds": round(time.monotonic() - began, 1), "bytes": size, "files": files}
