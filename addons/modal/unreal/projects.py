#!/usr/bin/env python3
# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Describe the Unreal projects in the workspace, as JSON.

    selkies-modal-unreal-projects [--quick | --warm] [FOLDER]

A developer clones their team's repository into the workspace with the GitHub
client, wherever they choose, so the session finds the `.uproject` files
rather than being told where they are: Moody's agent reads this
(`unreal_projects` in `addons/modal/sandbox.py`) to say which project it found
and what opening it will take. FOLDER is the workspace
(`SELKIES_MODAL_WORKSPACE`) unless given.

**Finding.** The `.uproject` files are those the workspace's walk finds
(`project_index.py`, `selkies-modal-projects`), which owns the rule: no links
followed, hidden and regenerated folders skipped, and nothing searched under a
folder that holds a `.uproject`.

**Describing.** The output is a list, one object per project, sorted by path:

- `path`, `name` (the file's name without `.uproject`), and `folder`.
- `engine_association`: the engine the project was last saved with, as the file
  has it; `engine_version` is that when it is a version such as `5.4`, and null
  for a source build's identifier or none at all.
- `modules`: its C++ modules (`name`, `type`, `loading_phase`); a project with
  none is Blueprints only.
- `plugins`: the plugins it enables, each with `in_repository` (its
  `.uplugin` is in the project's `Plugins` folder), `source_in_repository` (that
  folder has its `Source`, so the engine's toolchain can build it), `path`, and
  `marketplace` (the `.uproject` names a Fab or Marketplace page for it). A
  plugin the `.uproject` enables is listed, and so is one in `Plugins` that it
  does not disable and whose descriptor does not leave off by default, as Unreal
  treats a project's own plugins. One that is in neither place comes from the
  engine, or from an install the engine machine does not have.
- `repository`: null outside Git, otherwise its `root`, `branch`, `remote`
  (without any credentials in it), its `submodules` and whether each is checked
  out, and `lfs`: whether files under the project are Git LFS files
  (`uses_lfs`, from the repository's attributes), how many (`files`), and how
  many hold their content rather than LFS's pointer (`fetched`, and
  `not_fetched`, which a clone without LFS, or with its download skipped, leaves).
- `size_bytes` and `size`: the project's files, without the folders the walk
  skips, so the content actually checked out.

**What it costs.** The workspace is a Modal Volume, which a new machine reads
over the network: a file's metadata is cheap, but the first read of its
content fetches it. So an LFS file is told from LFS's pointer by its size, a
pointer being a few hundred bytes at most (`POINTER_MOST_BYTES`), and only a
file that small is read to be sure. Reading the head of every asset instead
fetched each one, which held a project of a few thousand assets for minutes
before its editor could start. `--quick` leaves out what needs a walk of every
file, `size_bytes` and the repository's `lfs` (both null), for a caller that
needs only what the descriptors say: opening a project, and the listing at
the start of each of the agent's turns. Measured on a fresh machine with a
repository of 12,000 LFS files: `--quick` took 5.2 s on the machine's first
ask (Git reading the repository over the network) and 0.04 s after; the full
description took 5.9 s on one machine's first ask and 12.3 s on another's, and
3.5 to 4.3 s after, growing with the project.

**Stored descriptions.** So a description is computed once per change rather
than once per ask, each is stored in the workspace's index file as its entry's
`described`, under a fingerprint read without running Git (`fingerprint`):
the `.uproject`'s modification time and size, its `Plugins` folder's
modification time, when a tool last wrote the project's files outside Git
(`project_index.touched`, which `selkies-modal-unreal-tool fetch` notes), and,
for a project in a repository whose `.git` folder is found walking up to
FOLDER, that repository's `HEAD` text, the modification time and size of its
`index` and `config`, and the same of each submodule's own index. The Volume
keeps file times to the nanosecond across machines, so a fingerprint made on
one machine matches on the next. A description is served while its fingerprint
matches. For a project in a repository the full description is stored too:
every Git operation, `git lfs pull` and `git lfs checkout` included, rewrites
the index file, and `git submodule update` the submodule's, so the fingerprint
sees it. Outside one nothing cheap says its files changed, so only the quick
part is stored and the size is measured on every full ask. A project whose
`.git` is a file (a worktree or a submodule) has no fingerprint and is
described anew on every ask. Nothing is stored for a fingerprint one of whose
files changed in the `FRESH_SECONDS` before it was read, since whole changes
inside that window could leave the same stamp, as Git's own index has it; nor
for a description Git did not answer for (a command that timed out, or a
repository Git would not read), which would otherwise be served as the
project's state until its next change. The index is a file the person's own
programs can write, so what it stores is served only in the shape this stores
it, for the path the walk found. Measured on a fresh
machine with that repository, its descriptions stored by the machine before:
the first `--quick` took 0.5 s and the first full description 0.15 s.

What the fingerprint does not see: a plugin's descriptor edited in place by
hand, a submodule's own submodules, and files the editor saves without a Git
operation, so a size and an LFS count are as of the project's last Git
operation or fetch.

**Warming ahead.** A `--quick` ask that finds a project in a repository whose
full description is not stored for its current fingerprint starts this command
with `--warm` in a session of its own, its output discarded, and the clone
(`clone.py`) does the same once it is done. `--warm` describes in full and
stores, and exits at once where another lister holds the index's lock: the
full lister holds it while it describes, and a full ask waits for it and reads
the index again once it has it, so nothing is measured twice. `--quick` never
waits: where the lock is held it answers without storing.

A `.uproject` that is not readable JSON is still listed, with `error` saying
why and its fields empty. Git is asked with `safe.directory` open, so the
description reads the same whichever user runs it; nothing of a project is
written.

This is Python because the base image has it, and the descriptors are JSON.
"""

from __future__ import annotations

import json
import os
import re
import subprocess
import sys
import time
from pathlib import Path
from typing import Any
from urllib.parse import urlsplit, urlunsplit

sys.path[:0] = ["/usr/local/share/selkies-modal", str(Path(__file__).resolve().parent.parent)]

import project_index  # noqa: E402
from project_index import skipped  # noqa: E402

LFS_POINTER = b"version https://git-lfs.github.com/spec/"
# The largest a Git LFS pointer file is: its spec caps one at 1024 bytes, and a larger file holds content
POINTER_MOST_BYTES = 1024
VERSION = re.compile(r"\d+\.\d+(\.\d+)?")
# How recent a change to a file the fingerprint reads keeps it from being stored
FRESH_SECONDS = 2
# The Git commands of this run that gave no answer where one was due, so what was described without them is not stored
unanswered: list[str] = []


def read_json(path: Path) -> dict[str, Any]:
    """A descriptor's JSON object, which Unreal may write with a byte order mark.

    Raises:
        ValueError: The file is not a JSON object.
        OSError: The file cannot be read.
    """
    value = json.loads(path.read_text(encoding="utf-8-sig"))
    if not isinstance(value, dict):
        raise ValueError("not a JSON object")
    return value


def walk_files(folder: Path):
    """Every file under `folder`, with its `os.DirEntry`, skipping the folders `skipped` names and links."""
    pending = [folder]
    while pending:
        current = pending.pop()
        try:
            entries = list(os.scandir(current))
        except OSError:
            continue
        for entry in entries:
            if entry.is_dir(follow_symlinks=False):
                if not skipped(entry.name):
                    pending.append(Path(entry.path))
            elif entry.is_file(follow_symlinks=False):
                yield entry


def project_plugins(folder: Path) -> dict[str, dict[str, Any]]:
    """The plugins in the project's own `Plugins` folder, by name, with where each is and what it holds."""
    plugins: dict[str, dict[str, Any]] = {}
    for entry in walk_files(folder / "Plugins"):
        if not entry.name.endswith(".uplugin"):
            continue
        path = Path(entry.path)
        try:
            descriptor = read_json(path)
        except (OSError, ValueError):
            descriptor = {}
        plugins[path.stem] = {
            "path": str(path.relative_to(folder)),
            "has_source": (path.parent / "Source").is_dir(),
            # A project's own plugin is on unless its descriptor says otherwise
            "enabled_by_default": descriptor.get("EnabledByDefault", True) is not False,
        }
    return plugins


def enabled_plugins(descriptor: dict[str, Any], folder: Path) -> list[dict[str, Any]]:
    """The plugins the project runs with, and where each comes from."""
    declared = {
        entry["Name"]: entry
        for entry in descriptor.get("Plugins") or []
        if isinstance(entry, dict) and isinstance(entry.get("Name"), str)
    }
    local = project_plugins(folder)
    names = [name for name, entry in declared.items() if entry.get("Enabled", True) is not False]
    names += [name for name, plugin in local.items() if name not in declared and plugin["enabled_by_default"]]
    result = []
    for name in sorted(names, key=str.lower):
        plugin = local.get(name)
        result.append(
            {
                "name": name,
                "in_repository": plugin is not None,
                "source_in_repository": bool(plugin and plugin["has_source"]),
                "path": plugin["path"] if plugin else None,
                "marketplace": bool(declared.get(name, {}).get("MarketplaceURL")),
            }
        )
    return result


def modules(descriptor: dict[str, Any]) -> list[dict[str, Any]]:
    """The project's C++ modules, as its descriptor lists them."""
    return [
        {"name": entry.get("Name"), "type": entry.get("Type"), "loading_phase": entry.get("LoadingPhase")}
        for entry in descriptor.get("Modules") or []
        if isinstance(entry, dict)
    ]


def git(root: Path, *arguments: str, data: bytes | None = None) -> bytes | None:
    """What a read-only Git command printed in `root`, or None where it failed or Git is missing.

    A command that timed out or could not be run is no answer about the
    repository, and is noted in `unanswered`; one that ran and failed is an
    answer for most of what this asks (no remote, no submodules).
    """
    try:
        done = subprocess.run(
            ["git", "-c", "safe.directory=*", "-C", str(root), *arguments],
            input=data,
            capture_output=True,
            check=False,
            timeout=120,
        )
    except (OSError, subprocess.TimeoutExpired):
        unanswered.append(arguments[0])
        return None
    return done.stdout if done.returncode == 0 else None


def without_credentials(url: str) -> str:
    """A remote's URL with any user name or token taken out of it."""
    parts = urlsplit(url)
    if not parts.netloc or "@" not in parts.netloc:
        return url
    host = parts.netloc.rsplit("@", 1)[1]
    return urlunsplit((parts.scheme, host, parts.path, parts.query, parts.fragment))


def lfs_state(root: Path, folder: Path) -> dict[str, Any]:
    """Which files under `folder` Git LFS keeps, and how many of them hold their content rather than a pointer.

    The files are the ones Git tracks there whose `filter` attribute is `lfs`;
    one still holding LFS's pointer text was never fetched. A file larger than
    a pointer can be holds content, so only the small ones are read (the
    module docblock's "What it costs"). Git is asked from `folder`, which
    names its files relative to it.
    """
    listed = git(folder, "ls-files", "-z")
    attributes = git(folder, "check-attr", "-z", "--stdin", "filter", data=listed) if listed else b""
    if listed is None or attributes is None:
        # Git lists the files of any repository it can read, and their attributes, so a failure is not "no files"
        unanswered.append("ls-files")
    fields = (attributes or b"").split(b"\0")
    lfs_files = [fields[i] for i in range(0, len(fields) - 2, 3) if fields[i + 2] == b"lfs"]
    fetched = 0
    for name in lfs_files:
        path = folder / os.fsdecode(name)
        try:
            if path.stat().st_size > POINTER_MOST_BYTES:
                fetched += 1
                continue
            with open(path, "rb") as file:
                fetched += not file.read(len(LFS_POINTER)).startswith(LFS_POINTER)
        except OSError:
            pass
    attributes_text = ""
    for candidate in {root / ".gitattributes", folder / ".gitattributes"}:
        try:
            attributes_text += candidate.read_text(errors="replace")
        except OSError:
            pass
    return {
        "uses_lfs": bool(lfs_files) or "filter=lfs" in attributes_text,
        "files": len(lfs_files),
        "fetched": fetched,
        "not_fetched": len(lfs_files) - fetched,
    }


def submodules(root: Path) -> list[dict[str, Any]]:
    """The repository's submodules, and whether each is checked out."""
    listed = git(root, "config", "-f", ".gitmodules", "--get-regexp", r"^submodule\..*\.path$") or b""
    result = []
    for line in listed.decode(errors="replace").splitlines():
        path = line.split(" ", 1)[1] if " " in line else ""
        if path:
            checked_out = (root / path).is_dir() and any((root / path).iterdir())
            result.append({"path": path, "checked_out": checked_out})
    return result


def repository(folder: Path, quick: bool = False) -> dict[str, Any] | None:
    """The Git repository the project is in, or None outside one.

    Its root is found as the way up from the project folder (`--show-cdup`),
    so it is named by the same path the project is: Git's own name for it is
    the real path, which in a session is the Volume's mount point rather than
    the workspace's.
    """
    up = git(folder, "rev-parse", "--show-cdup")
    if up is None:
        return None
    root = Path(os.path.normpath(folder / up.decode().strip())) if up.strip() else folder
    branch = git(root, "rev-parse", "--abbrev-ref", "HEAD")
    remote = git(root, "remote", "get-url", "origin")
    return {
        "root": str(root),
        "branch": branch.decode().strip() if branch else None,
        "remote": without_credentials(remote.decode().strip()) if remote else None,
        "submodules": submodules(root),
        "lfs": None if quick else lfs_state(root, folder),
    }


def size_text(size: int) -> str:
    """A size in bytes as people read it, in decimal units."""
    if size < 1000:
        return f"{size} bytes"
    value = size / 1000
    for unit in ("kB", "MB", "GB"):
        if value < 1000:
            return f"{value:.1f} {unit}"
        value /= 1000
    return f"{value:.1f} TB"


def size_of(folder: Path) -> dict[str, Any]:
    """The `size_bytes` and `size` of a project's files, which walks every one of them."""
    size = sum(entry.stat(follow_symlinks=False).st_size for entry in walk_files(folder))
    return {"size_bytes": size, "size": size_text(size)}


def describe(path: Path, quick: bool = False) -> dict[str, Any]:
    """Everything this reports about one `.uproject`; with `quick`, without its size and LFS state."""
    folder = path.parent
    project: dict[str, Any] = {"path": str(path), "name": path.stem, "folder": str(folder)}
    try:
        descriptor = read_json(path)
    except (OSError, ValueError) as error:
        descriptor = {}
        project["error"] = f"{path.name} is not readable as a project descriptor: {error}"
    association = descriptor.get("EngineAssociation")
    association = association if isinstance(association, str) else ""
    project.update(
        {
            "engine_association": association,
            "engine_version": association if VERSION.fullmatch(association) else None,
            "modules": modules(descriptor),
            "plugins": enabled_plugins(descriptor, folder),
            "repository": repository(folder, quick),
            **({"size_bytes": None, "size": None} if quick else size_of(folder)),
        }
    )
    return project


def quick_of(project: dict[str, Any]) -> dict[str, Any]:
    """A description as `--quick` prints it: its size and its repository's LFS state null."""
    quick = {**project, "size_bytes": None, "size": None}
    if quick["repository"] is not None:
        quick["repository"] = {**quick["repository"], "lfs": None}
    return quick


def stamp(path: Path) -> list[int] | None:
    """A file's modification time in nanoseconds and its size, or None where it is not there."""
    try:
        status = path.stat()
    except OSError:
        return None
    return [status.st_mtime_ns, status.st_size]


def submodule_stamps(repository: Path) -> list[list[Any]]:
    """Each submodule `repository`'s `.gitmodules` names, with the stamp of its own Git index, read without Git.

    `git submodule update` checks a submodule out, or moves it to another
    commit, and rewrites nothing of the repository's own; it does write the
    submodule's index, which is in the Git folder the submodule's `.git` file
    names. One not checked out has no such file, and no stamp.
    """
    try:
        listed = (repository / ".gitmodules").read_text(errors="replace")
    except OSError:
        return []
    stamps = []
    for path in re.findall(r"^\s*path\s*=\s*(.*?)\s*$", listed, re.MULTILINE):
        dot = repository / path / ".git"
        try:
            store = dot if dot.is_dir() else dot.parent / dot.read_text().partition("gitdir:")[2].strip()
        except OSError:
            store = None
        stamps.append([path, store and stamp(store / "index")])
    return stamps


def fingerprint(path: Path, root: Path) -> dict[str, Any] | None:
    """What changes when a project's description may have, read without Git; None where it cannot be told.

    The module docblock's "Stored descriptions" says what it holds and what
    it misses. The repository is the first `.git` folder walking up from the
    project's folder to `root`; a `.git` file there (a worktree or a
    submodule) leaves the project with no fingerprint.
    """
    repository = None
    for folder in (path.parent, *path.parent.parents):
        dot = folder / ".git"
        if dot.is_dir():
            try:
                head = (dot / "HEAD").read_text(errors="replace")
            except OSError:
                return None
            repository = {
                "head": head,
                "index": stamp(dot / "index"),
                "config": stamp(dot / "config"),
                "submodules": submodule_stamps(folder),
            }
            break
        if dot.exists():
            return None
        if folder == root:
            break
    plugins = stamp(path.parent / "Plugins")
    return {
        "uproject": stamp(path),
        "plugins": plugins and plugins[0],
        "touched": project_index.touched(root, path.parent),
        "git": repository,
    }


def settled(current: dict[str, Any]) -> bool:
    """Whether every file a fingerprint reads last changed more than `FRESH_SECONDS` ago."""
    git = current["git"]
    git_stamps = [git["index"], git["config"], *(each for _, each in git["submodules"])] if git else []
    times = [current["plugins"], current["touched"], *(each[0] for each in (current["uproject"], *git_stamps) if each)]
    return time.time_ns() - max((each for each in times if each is not None), default=0) > FRESH_SECONDS * 10**9


def stored_description(entry: dict[str, Any], current: dict[str, Any] | None) -> tuple[dict[str, Any] | None, bool]:
    """The description an index entry stored under the fingerprint `current`, and whether it is whole.

    Nothing where the entry stored none, stored it under another fingerprint,
    or holds anything but what `described` stores: a description of the
    entry's own path, its `repository` an object or null.
    """
    stored = entry.get("described")
    if current is None or not isinstance(stored, dict) or stored.get("fingerprint") != current:
        return None, False
    project = stored.get("description")
    if not isinstance(project, dict) or project.get("path") != entry["path"]:
        return None, False
    if not isinstance(project.get("repository", ""), (dict, type(None))):
        return None, False
    return project, stored.get("full") is True


def described(entry: dict[str, Any], root: Path, quick: bool) -> tuple[dict[str, Any], bool]:
    """A project's description, served from the index entry where its fingerprint matches, and whether it is cold.

    The entry's `described` becomes what is to be stored: the fingerprint,
    the description (whole for a project in a repository, its quick part
    otherwise), and whether it is whole (`full`); nothing where the module
    docblock's "Stored descriptions" says none is. Cold means the project is
    in a repository and its full description is not stored, which a `--quick`
    ask warms ahead.
    """
    path = Path(entry["path"])
    current = fingerprint(path, root)
    storable = current is not None and settled(current)
    in_git = current is not None and current["git"] is not None
    project, full = stored_description(entry, current)
    if project is None or (in_git and not quick and not full):
        asked = len(unanswered)
        project = describe(path, quick)
        full = in_git and not quick
        # A repository the fingerprint cannot see (above FOLDER), or cannot be read as one, is never stored for
        if storable and len(unanswered) == asked and in_git == (project["repository"] is not None):
            entry["described"] = {"fingerprint": current, "full": full, "description": project if full else quick_of(project)}
        else:
            full = False
            entry.pop("described", None)
    elif not quick and not in_git:
        project = {**project, **size_of(path.parent)}
    return (quick_of(project) if quick else project), in_git and not full


def warm_ahead(root: Path) -> None:
    """Start the full lister for `root` in a session of its own, its output discarded, to store the full descriptions."""
    subprocess.Popen(
        [sys.executable, str(Path(__file__).resolve()), "--warm", str(root)],
        stdin=subprocess.DEVNULL,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
        start_new_session=True,
    )


def projects(root: Path, quick: bool = False, warm: bool = False) -> list[dict[str, Any]]:
    """The description of every Unreal project under `root`, served from the index where it still holds.

    A full ask waits for the index's lock and a `--quick` one never does;
    `warm` tries it without waiting and does nothing where it is held.
    """
    cold = False
    found = []
    with project_index.locked(root, wait=not (quick or warm)) as held:
        if warm and not held:
            return []
        entries = project_index.listing(root)
        for entry in entries:
            if entry["app"] == "unreal":
                project, entry_cold = described(entry, root, quick)
                found.append(project)
                cold |= entry_cold
        if held:
            project_index.save(root, entries)
    if quick and cold:
        warm_ahead(root)
    return found


def main() -> int:
    """Print the description of every project under the folder given, or the workspace."""
    arguments = sys.argv[1:]
    quick, warm = "--quick" in arguments, "--warm" in arguments
    arguments = [argument for argument in arguments if argument not in ("--quick", "--warm")]
    if len(arguments) > 1 or arguments[:1] in (["-h"], ["--help"]) or (quick and warm):
        print("usage: selkies-modal-unreal-projects [--quick | --warm] [FOLDER]", file=sys.stderr)
        return 2
    root = Path(arguments[0] if arguments else os.environ.get("SELKIES_MODAL_WORKSPACE") or Path.cwd())
    if not root.is_dir():
        print(f"selkies-modal-unreal-projects: {root} is not a folder", file=sys.stderr)
        return 2
    json.dump(projects(root, quick, warm), sys.stdout, indent=2)
    sys.stdout.write("\n")
    return 0


if __name__ == "__main__":
    sys.exit(main())
