# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Bring an asset of another branch of the game's repository into the open project, with everything it needs.

`selkies-modal-unreal-tool fetch ASSET --branch BRANCH` (`unreal_tool.py`) runs
this on the clone the project is in. A team keeps characters, props, and levels
on branches the session did not check out, often in Git LFS, where a whole
branch can be tens of gigabytes; fetching it all to show one character costs
the person an hour of machine time. So only the asset's own files are fetched,
and what they reference, and what that references, until nothing new turns up:

1. ASSET, a package (`/Game/Chars/SK_Hero`) or a folder (`/Game/Chars/Hero`),
   names files of BRANCH's tree under the project's `Content/`: every file of
   the package (`.uasset`, `.uexp`, `.ubulk`, `.uptnl`, `.umap`), or every file
   under the folder. The tree is indexed once, by package and by folder, so
   each name the walk meets is a lookup.
2. A package's references are the `/Game/...` package names in its name table,
   which Unreal writes as plain strings (or UTF-16 for a name outside ASCII),
   so they are read from the bytes without Unreal; a name that is no package of
   the branch (a class, a property) is simply not found there. A World
   Partition map keeps its actors in packages of their own, under
   `__ExternalActors__/` and `__ExternalObjects__/` at the map's path, which
   its own file does not name: a map brings those folders with it.
3. Each round is taken in batches of `LFS_BATCH` packages: a batch's files
   are read from BRANCH without checking it out (`git cat-file`), those that
   are LFS pointers fetched in one `git lfs fetch` and read from the clone's
   LFS store, and then written, before the next batch is read. Nothing is
   checked out, so the person's branch, its files, and their changes stay as
   they are. `git fetch` and `git lfs fetch` reach a private repository through
   the session's credential helper, with the clone at start's environment
   (`clone.git_environment`), and one that fails is an error: reading a stale
   `origin/BRANCH` would bring an asset as it no longer is. A Git command that
   outlasts the time limit is ended with everything it started (`git-lfs`,
   `git-remote-https`), run in a session of its own whose process group is
   ended (`end_group`).
4. Every file is written into the project at the path it has on BRANCH, so
   references between them resolve as they do there. A file the project
   already has is left as it is unless `overwrite` asks otherwise, and listed.

**Look only** (`look`). A map's Blueprints reach most of a game, and a game's
sounds and animations are much of its bytes, none of which a picture of the
place or a character needs. With `look`, a package whose own asset is a
Blueprint (a widget or animation Blueprint among them), a sound, or an
animation sequence (`LOOK_LEAVES_OUT`) is not fetched and its references are
not followed. That has a limit: a prop or a character placed in the map as a
Blueprint is left out with every other Blueprint, so the picture can have
holes where they stand; the report's `left_out` names them, and fetching one
by name without `look` brings it. Deciding a package's class reads the
package, so leaving one out saves following its references, not its own
download. The class is the package's own asset's: the package's asset
registry data, since Unreal 5.1, holds each asset's name and then its class as
a full path string (`/Script/Engine.Blueprint`), and that pair is found by the
package's own name (`own_class`), so a skeleton whose data mentions an
animation is still a skeleton. A package whose class cannot be read is kept,
and the roots asked for are always fetched. What was left out is reported by
class, with the first names, for one to be fetched by name afterward. This
reading is tested on bytes laid out as Unreal writes them, not on a real
project's assets.

The walk stops once it has written `MOST_PACKAGES` packages or `MOST_BYTES`,
or at its time limit (`FETCH_SECONDS` unless given, which bounds every Git
command too), checked after every batch, and says so and what it had still to
fetch (`not_fetched_yet`), keeping what it wrote. Run again, it walks from the
start: the files it wrote are read from BRANCH again, from the clone's own Git
objects and LFS store (`git lfs fetch` downloads no object the store has), and
kept rather than counted toward the limits, so the second run goes further
than the first. Each round says on standard
error how far the walk is. What is referenced and on no branch's tree (an
engine or a plugin's content, `/Script/...`, `/Engine/...`, `/Niagara/...`) is
left to the editor, which has it or reports it missing.
"""

from __future__ import annotations

import os
import re
import signal
import subprocess
import sys
import time
from collections.abc import Callable
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath

from clone import git_environment

# The files one package is stored in
PACKAGE_SUFFIXES = (".uasset", ".umap", ".uexp", ".ubulk", ".uptnl")
# The files whose bytes hold a package's name table
HEADERS = (".uasset", ".umap")
# A package name as an asset's name table holds it: ASCII, or UTF-16 for a name outside it
NAME_ASCII = re.compile(rb"/Game/[A-Za-z0-9_\-/]+")
NAME_UTF16 = re.compile(rb"/\x00G\x00a\x00m\x00e\x00/\x00(?:[^\x00/\\.\"' ]\x00|/\x00)+")
LFS_POINTER = b"version https://git-lfs.github.com/spec/v1"
# How far a walk goes before it stops and says so
MOST_PACKAGES = 4000
MOST_BYTES = 20 * 1024**3
# How long a walk runs unless told: a map's visual closure of about a thousand files fits, and a stuck one is noticed
FETCH_SECONDS = 600.0
# How many packages one batch of a round reads and writes before the limits are checked again, and how many paths
# one `git lfs fetch` is given
LFS_BATCH = 200
# How long a Git command ended at the time limit, and what it started, have to end on SIGTERM before they are killed
END_SECONDS = 2.0
# Where a World Partition map keeps its actors and their objects, each under a folder at the map's own path
EXTERNAL_FOLDERS = ("__ExternalActors__", "__ExternalObjects__")
# The asset classes `look` leaves out, by the name its report gives them: how the game plays and sounds
LOOK_LEAVES_OUT = {
    "/Script/Engine.Blueprint": "Blueprint",
    "/Script/UMGEditor.WidgetBlueprint": "Widget Blueprint",
    "/Script/Engine.AnimBlueprint": "Animation Blueprint",
    "/Script/Engine.SoundWave": "Sound",
    "/Script/Engine.SoundCue": "Sound",
    "/Script/MetasoundEngine.MetaSoundSource": "Sound",
    "/Script/Engine.AnimSequence": "Animation sequence",
}
# A class as a package's asset registry data writes it: an FString (its length with the closing zero, then the text)
CLASS_STRING = re.compile(rb"(.{4})(/Script/[A-Za-z0-9_]+\.[A-Za-z0-9_]+)\x00", re.S)
# How many names of each list the report gives
REPORT_NAMES = 20


class FetchError(Exception):
    """Why nothing could be fetched: no repository, no such branch, a failed fetch, or no such asset on it."""


class OutOfTime(Exception):
    """A Git command reached the walk's time limit."""


@dataclass
class Fetched:
    """What a fetch wrote and found."""

    branch: str
    written: list[str] = field(default_factory=list)
    kept: list[str] = field(default_factory=list)
    missing: list[str] = field(default_factory=list)
    left_out: dict[str, list[str]] = field(default_factory=dict)
    remaining: list[str] = field(default_factory=list)
    packages: int = 0
    bytes: int = 0
    stopped: str = ""

    def report(self) -> dict:
        """The fetch as the tool prints it."""
        return {
            "branch": self.branch,
            "packages": self.packages,
            "files_written": len(self.written),
            "megabytes": round(self.bytes / 1e6, 1),
            "written": self.written[:60],
            "already_in_project": self.kept[:60],
            "not_on_branch": self.missing[:60],
            "left_out": {kind: {"count": len(names), "first": names[:REPORT_NAMES]} for kind, names in self.left_out.items()},
            "stopped": self.stopped,
            "not_fetched_yet": {"count": len(self.remaining), "first": self.remaining[:REPORT_NAMES]},
        }


def end_group(process: subprocess.Popen) -> None:
    """End a command started in a session of its own, with everything it started: SIGTERM to its group, then SIGKILL.

    The command is waited for up to `END_SECONDS` without being reaped
    (`WNOWAIT`), so its process group's number stays its own until the SIGKILL
    reaches what is left of the group; a reaped leader's number could be taken
    by another process in between. The group had the SIGTERM at once, so what
    still runs when the command has ended is killed.
    """
    os.killpg(process.pid, signal.SIGTERM)
    ends = time.monotonic() + END_SECONDS
    while time.monotonic() < ends and os.waitid(os.P_PID, process.pid, os.WEXITED | os.WNOWAIT | os.WNOHANG) is None:
        time.sleep(0.05)
    os.killpg(process.pid, signal.SIGKILL)
    process.wait()


def git(repository: Path, *arguments: str, deadline: float, data: bool = False, check: bool = True) -> subprocess.CompletedProcess:
    """Run git in the repository until `deadline` (`time.monotonic`), its output as bytes where `data` asks for them.

    Git runs in a session of its own, so at `deadline` it is ended with what it
    started (`end_group`): killing `git` alone would leave `git-lfs` and
    `git-remote-https` running.

    Raises:
        OutOfTime: it was still running at `deadline`.
        subprocess.CalledProcessError: it failed, where `check` asks.
    """
    with subprocess.Popen(
        ["git", "-C", str(repository), *arguments], stdout=subprocess.PIPE, stderr=subprocess.PIPE, stdin=subprocess.DEVNULL,
        text=not data, env=git_environment(), start_new_session=True,
    ) as process:
        try:
            output, errors = process.communicate(timeout=max(0.1, deadline - time.monotonic()))
        except subprocess.TimeoutExpired:
            end_group(process)
            raise OutOfTime(" ".join(arguments[:2])) from None
    done = subprocess.CompletedProcess(process.args, process.returncode, output, errors)
    if check:
        done.check_returncode()
    return done


def said(stderr: str | bytes) -> str:
    """The last line a failed Git command printed, which says why."""
    text = stderr.decode(errors="replace") if isinstance(stderr, bytes) else stderr
    lines = text.strip().splitlines()
    return lines[-1] if lines else "it gave no reason"


def package_of(asset: str) -> str:
    """A package name from an asset path as Unreal writes one: `/Game/A/B` from `/Game/A/B.B` or `/Game/A/B`."""
    path = asset.strip().rstrip("/")
    if not path.startswith("/Game/"):
        raise FetchError(f"{asset} is not under /Game: give the asset's path as the editor shows it, such as /Game/Characters/SK_Hero")
    tail = path.rsplit("/", 1)[-1]
    return path[: len(path) - len(tail)] + tail.split(".", 1)[0]


def references(header: bytes) -> set[str]:
    """The `/Game/...` package names an asset's header holds."""
    found = {match.decode("ascii").rstrip("/") for match in NAME_ASCII.findall(header)}
    for match in NAME_UTF16.findall(header):
        try:
            found.add(match.decode("utf-16-le").rstrip("/"))
        except UnicodeDecodeError:
            continue
    return {name for name in found if name.count("/") >= 2}


def fstring(text: bytes) -> bytes:
    """`text` as Unreal serializes an ASCII FString: its length with the closing zero, little-endian, then the text and the zero."""
    return (len(text) + 1).to_bytes(4, "little") + text + b"\0"


def own_class(header: bytes, package: str) -> str:
    """The class of the asset a package is named for (`/Script/Engine.Blueprint`), or "" where it cannot be read.

    The asset registry data writes each asset as its path, relative to the
    package (`SK_Hero`) or whole (`/Game/Chars/SK_Hero.SK_Hero`), followed at
    once by its class's path, both FStrings; a class string right after the
    package's own asset's name is that asset's class, whatever other classes
    the package names elsewhere.
    """
    name = package.rsplit("/", 1)[-1].encode()
    owners = (fstring(name), fstring(package.encode() + b"." + name))
    for match in CLASS_STRING.finditer(header):
        if int.from_bytes(match.group(1), "little") == len(match.group(2)) + 1 and header[: match.start()].endswith(owners):
            return match.group(2).decode()
    return ""


class Branch:
    """A branch of the game's repository, as files under the project's `Content/` folder, read until `deadline`."""

    def __init__(self, project: Path, branch: str, deadline: float) -> None:
        self.project = project.resolve()
        self.deadline = deadline
        top = self.git("rev-parse", "--show-toplevel", check=False, where=self.project)
        if top.returncode != 0:
            raise FetchError(f"{self.project} is not in a Git repository, so there is no branch to fetch from")
        self.repository = Path(top.stdout.strip())
        self.content = PurePosixPath(self.project.relative_to(self.repository).as_posix()) / "Content"
        self.branch = branch
        self.ref = self.resolve(branch)
        store = self.git("rev-parse", "--git-common-dir").stdout.strip()
        self.lfs = (self.repository / store / "lfs" / "objects").resolve()
        listed = self.git("ls-tree", "-r", "--name-only", "-z", self.ref, "--", str(self.content), data=True).stdout
        files = sorted(PurePosixPath(name.decode("utf-8")) for name in listed.split(b"\0") if name)
        self.packages: dict[PurePosixPath, list[PurePosixPath]] = {}
        self.folders: dict[PurePosixPath, list[PurePosixPath]] = {}
        for path in files:
            if path.suffix in PACKAGE_SUFFIXES:
                self.packages.setdefault(path.with_suffix(""), []).append(path)
            for folder in path.parents:
                if folder == self.content.parent:
                    break
                self.folders.setdefault(folder, []).append(path)

    def git(self, *arguments: str, data: bool = False, check: bool = True, where: Path | None = None) -> subprocess.CompletedProcess:
        """Git in the repository (or `where`), within the walk's time limit."""
        return git(where or self.repository, *arguments, deadline=self.deadline, data=data, check=check)

    def resolve(self, branch: str) -> str:
        """The commit of `branch`, fetched from `origin` first so it is the branch as the team has it now.

        A local branch that `origin` never had is read as it is; one `origin`
        has, or had, is read only once fetched.

        Raises:
            FetchError: no such branch, or it could not be fetched.
        """
        fetched = self.git("fetch", "--quiet", "origin", branch, check=False)
        known = {ref for ref in (f"origin/{branch}", branch) if self.git(
            "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}", check=False).returncode == 0}
        if fetched.returncode == 0 and f"origin/{branch}" in known:
            return f"origin/{branch}"
        if known == {branch}:
            return branch
        if known:
            raise FetchError(f"git could not fetch {branch} from origin, so its files there may be out of date: {said(fetched.stderr)}")
        raise FetchError(f"The repository has no branch {branch}; git branch -r lists the ones it has")

    def files_of(self, package: str) -> list[PurePosixPath]:
        """The files of a package, or of every package under a folder, on the branch."""
        relative = self.content / package[len("/Game/"):]
        return self.packages.get(relative) or self.folders.get(relative, [])

    def name_of(self, path: PurePosixPath) -> str:
        """The package a file of the branch belongs to, as `/Game/...`."""
        return f"/Game/{path.relative_to(self.content).with_suffix('').as_posix()}"

    def read(self, paths: list[PurePosixPath]) -> dict[PurePosixPath, bytes]:
        """The contents of files on the branch, LFS objects among them fetched first, in one fetch per batch.

        Raises:
            FetchError: Git LFS did not fetch them.
            OutOfTime: the time limit came first.
        """
        contents = {path: self.git("cat-file", "blob", f"{self.ref}:{path}", data=True).stdout for path in paths}
        pointers = [path for path, blob in contents.items() if blob.startswith(LFS_POINTER)]
        for start in range(0, len(pointers), LFS_BATCH):
            batch = pointers[start : start + LFS_BATCH]
            done = self.git("lfs", "fetch", "origin", self.ref, "--include", ",".join(str(p) for p in batch), data=True, check=False)
            if done.returncode != 0:
                raise FetchError(f"Git LFS could not fetch {len(batch)} files of {self.branch}: {said(done.stderr)}")
        for path in pointers:
            oid = re.search(rb"oid sha256:([0-9a-f]{64})", contents[path])
            stored = self.lfs / oid.group(1)[:2].decode() / oid.group(1)[2:4].decode() / oid.group(1).decode() if oid else None
            if stored is None or not stored.is_file():
                raise FetchError(f"Git LFS did not fetch {path} from {self.branch}; the branch's LFS objects may not be on the server")
            contents[path] = stored.read_bytes()
        return contents


def looked(source: Branch, queued: list[PurePosixPath], roots: set[str], result: Fetched) -> tuple[list[PurePosixPath], dict]:
    """What of a batch `look` fetches: every file but those of packages it leaves out, and the headers it read to decide.

    The left-out packages are recorded in `result.left_out` by class.
    """
    headers = source.read([path for path in queued if path.suffix in HEADERS and source.name_of(path) not in roots])
    leaving = set()
    for path, blob in headers.items():
        kind = LOOK_LEAVES_OUT.get(own_class(blob, source.name_of(path)))
        if kind:
            leaving.add(source.name_of(path))
            result.left_out.setdefault(kind, []).append(source.name_of(path))
    kept = [path for path in queued if source.name_of(path) not in leaving]
    return [path for path in kept if path not in headers], {path: headers[path] for path in kept if path in headers}


def fetch(
    project: Path, asset: str, branch: str, overwrite: bool = False, look: bool = False, seconds: float = FETCH_SECONDS,
    say: Callable[[str], None] | None = None,
) -> Fetched:
    """Write an asset of `branch`, and every package it needs, into the project at their paths there.

    `look` leaves out how the game plays (the module docblock), and the walk
    stops cleanly after `seconds`, or once it has written `MOST_PACKAGES`
    packages or `MOST_BYTES`, checked after each batch of a round. `say`
    takes a line per round, by default on standard error.

    Raises:
        FetchError: no repository, no such branch, a failed fetch, or no such asset on it.
    """
    say = say or (lambda line: print(f"fetch: {line}", file=sys.stderr, flush=True))
    try:
        source = Branch(project, branch, time.monotonic() + seconds)
    except OutOfTime as error:
        raise FetchError(f"git {error} did not finish within the {seconds:g} s limit") from None
    result = Fetched(branch=branch)
    first = package_of(asset)
    start = source.files_of(first)
    if not start:
        raise FetchError(f"{branch} has no {asset} (nothing at {source.content / first[len('/Game/'):]})")
    roots = {source.name_of(path) for path in start}
    seen_packages: set[str] = set(roots)

    def queue(found: set[str]) -> list[PurePosixPath]:
        """The files of the packages `found` names that the walk has not met yet; those on no branch are listed missing."""
        queued = []
        for package in sorted(found - seen_packages):
            seen_packages.add(package)
            own = [path for path in source.files_of(package) if path.with_suffix("").name == package.rsplit("/", 1)[-1]]
            if own:
                queued += own
            elif not (project.resolve() / "Content" / package[len("/Game/"):]).with_suffix(".uasset").exists():
                result.missing.append(package)
        return queued

    queued = start
    rounds = 0
    brought = 0
    while queued:
        rounds += 1
        files: dict[str, list[PurePosixPath]] = {}
        for path in queued:
            files.setdefault(source.name_of(path), []).append(path)
        names = sorted(files)
        say(f"round {rounds}: reading {len(names)} packages; {result.packages} packages and {round(result.bytes / 1e6, 1)} MB so far")
        found: set[str] = set()
        for index in range(0, len(names), LFS_BATCH):
            stopped, contents = "", {}
            if brought >= MOST_PACKAGES or result.bytes >= MOST_BYTES:
                stopped = f"stopped at {brought} packages and {round(result.bytes / 1e9, 1)} GB written, with more referenced"
            elif time.monotonic() >= source.deadline:
                stopped = f"stopped at the {seconds:g} s limit"
            else:
                batch = [path for name in names[index : index + LFS_BATCH] for path in files[name]]
                try:
                    rest, contents = looked(source, batch, roots, result) if look else (batch, {})
                    contents.update(source.read(rest))
                except OutOfTime:
                    stopped = f"stopped at the {seconds:g} s limit"
            if stopped:
                result.stopped = f"{stopped}; what it wrote is kept, and running it again goes on from there"
                left = {name for kind in result.left_out.values() for name in kind}
                later = names[index:] + sorted({source.name_of(path) for path in queue(found)})
                result.remaining = [name for name in later if name not in left]
                return result
            for path, blob in sorted(contents.items()):
                target = project.resolve() / "Content" / Path(*path.relative_to(source.content).parts)
                name = path.relative_to(source.content).as_posix()
                if target.exists() and not overwrite:
                    result.kept.append(name)
                else:
                    target.parent.mkdir(parents=True, exist_ok=True)
                    target.write_bytes(blob)
                    result.written.append(name)
                    result.bytes += len(blob)
                    if path.suffix in HEADERS:
                        brought += 1
                if path.suffix in HEADERS:
                    result.packages += 1
                    found |= references(blob)
                if path.suffix == ".umap":
                    at = path.relative_to(source.content).with_suffix("").as_posix()
                    found |= {source.name_of(file) for folder in EXTERNAL_FOLDERS for file in source.files_of(f"/Game/{folder}/{at}")}
        queued = queue(found)
    return result
