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
   under the folder.
2. A package's references are the `/Game/...` package names in its name table,
   which Unreal writes as plain strings (or UTF-16 for a name outside ASCII),
   so they are read from the bytes without Unreal; a name that is no package of
   the branch (a class, a property) is simply not found there.
3. Each round's files are read from BRANCH without checking it out (`git
   cat-file`), and those that are LFS pointers are fetched in one `git lfs
   fetch` for the round and read from the clone's LFS store. Nothing is checked
   out, so the person's branch, its files, and their changes stay as they are.
4. Every file is written into the project at the path it has on BRANCH, so
   references between them resolve as they do there. A file the project
   already has is left as it is unless `overwrite` asks otherwise, and listed.

The walk stops at `MOST_PACKAGES` packages or `MOST_BYTES`, and says so, rather
than turn into the whole branch. What is referenced and on no branch's tree
(an engine or a plugin's content, `/Script/...`, `/Engine/...`, `/Niagara/...`)
is left to the editor, which has it or reports it missing.
"""

from __future__ import annotations

import re
import subprocess
from dataclasses import dataclass, field
from pathlib import Path, PurePosixPath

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
# How many paths one `git lfs fetch` is given
LFS_BATCH = 200


class FetchError(Exception):
    """Why nothing could be fetched: no repository, no such branch, or no such asset on it."""


@dataclass
class Fetched:
    """What a fetch wrote and found."""

    branch: str
    written: list[str] = field(default_factory=list)
    kept: list[str] = field(default_factory=list)
    missing: list[str] = field(default_factory=list)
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
            "stopped": self.stopped,
        }


def git(repository: Path, *arguments: str, data: bool = False, check: bool = True) -> subprocess.CompletedProcess:
    """Run git in the repository, its output as bytes where `data` asks for them, else as text."""
    return subprocess.run(
        ["git", "-C", str(repository), *arguments], capture_output=True, check=check, text=not data,
    )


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


class Branch:
    """A branch of the game's repository, as files under the project's `Content/` folder."""

    def __init__(self, project: Path, branch: str) -> None:
        self.project = project.resolve()
        top = git(self.project, "rev-parse", "--show-toplevel", check=False)
        if top.returncode != 0:
            raise FetchError(f"{self.project} is not in a Git repository, so there is no branch to fetch from")
        self.repository = Path(top.stdout.strip())
        self.content = PurePosixPath(self.project.relative_to(self.repository).as_posix()) / "Content"
        self.branch = branch
        self.ref = self.resolve(branch)
        store = git(self.repository, "rev-parse", "--git-common-dir").stdout.strip()
        self.lfs = (self.repository / store / "lfs" / "objects").resolve()
        listed = git(self.repository, "ls-tree", "-r", "--name-only", "-z", self.ref, "--", str(self.content), data=True).stdout
        self.files = {PurePosixPath(name.decode("utf-8")) for name in listed.split(b"\0") if name}

    def resolve(self, branch: str) -> str:
        """The commit of `branch`, fetched from `origin` first so it is the branch as the team has it now."""
        git(self.repository, "fetch", "--quiet", "origin", branch, check=False)
        for ref in (f"origin/{branch}", branch):
            if git(self.repository, "rev-parse", "--verify", "--quiet", f"{ref}^{{commit}}", check=False).returncode == 0:
                return ref
        raise FetchError(f"The repository has no branch {branch}; git branch -r lists the ones it has")

    def files_of(self, package: str) -> list[PurePosixPath]:
        """The files of a package, or of every package under a folder, on the branch."""
        relative = self.content / package[len("/Game/"):]
        own = [relative.with_name(relative.name + suffix) for suffix in PACKAGE_SUFFIXES]
        files = [path for path in own if path in self.files]
        if files:
            return files
        return sorted(path for path in self.files if relative in path.parents)

    def read(self, paths: list[PurePosixPath]) -> dict[PurePosixPath, bytes]:
        """The contents of files on the branch, LFS objects among them fetched first, in one fetch per batch."""
        contents = {path: git(self.repository, "cat-file", "blob", f"{self.ref}:{path}", data=True).stdout for path in paths}
        pointers = [path for path, blob in contents.items() if blob.startswith(LFS_POINTER)]
        for start in range(0, len(pointers), LFS_BATCH):
            batch = pointers[start : start + LFS_BATCH]
            git(self.repository, "lfs", "fetch", "origin", self.ref, "--include", ",".join(str(p) for p in batch), check=False)
        for path in pointers:
            oid = re.search(rb"oid sha256:([0-9a-f]{64})", contents[path])
            stored = self.lfs / oid.group(1)[:2].decode() / oid.group(1)[2:4].decode() / oid.group(1).decode() if oid else None
            if stored is None or not stored.is_file():
                raise FetchError(f"Git LFS did not fetch {path} from {self.branch}; the branch's LFS objects may not be on the server")
            contents[path] = stored.read_bytes()
        return contents


def fetch(project: Path, asset: str, branch: str, overwrite: bool = False) -> Fetched:
    """Write an asset of `branch`, and every package it needs, into the project at their paths there.

    Raises:
        FetchError: no repository, no such branch, or no such asset on it.
    """
    source = Branch(project, branch)
    result = Fetched(branch=branch)
    first = package_of(asset)
    start = source.files_of(first)
    if not start:
        raise FetchError(f"{branch} has no {asset} (nothing at {source.content / first[len('/Game/'):]})")
    seen_packages: set[str] = set()
    queued = start
    while queued:
        if result.packages >= MOST_PACKAGES or result.bytes >= MOST_BYTES:
            result.stopped = f"stopped at {result.packages} packages, {round(result.bytes / 1e9, 1)} GB, with more referenced"
            break
        contents = source.read(queued)
        found: set[str] = set()
        for path, blob in contents.items():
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
                result.packages += 1
                found |= references(blob)
        seen_packages |= {f"/Game/{path.relative_to(source.content).with_suffix('').as_posix()}" for path in contents}
        queued = []
        for package in sorted(found - seen_packages):
            seen_packages.add(package)
            files = source.files_of(package)
            own = [path for path in files if path.with_suffix("").name == package.rsplit("/", 1)[-1]]
            if own:
                queued += own
            elif not (project.resolve() / "Content" / package[len("/Game/"):]).with_suffix(".uasset").exists():
                result.missing.append(package)
    return result
