# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""`github_save` from the workspace: a file or a folder of a project's folder as one commit on the agent's branch.

The workspace lists what there is (`repository_listing.py`), so where a link
leads, what looks like a credential, and the limits are settled before a byte
leaves it. The commit is made with GitHub's Git Data API: a blob for each file
whose SHA the branch does not already hold, one tree over the branch's head,
one commit, and a ref update that is not forced. A head that moved in between
is read once more and the tree built over it; blobs already sent are not sent
again. One file is held at a time, and its bytes are checked against the SHA
the listing gave, so what is committed is what was looked at, whatever a
process on the workspace did to the path since.

A tree built over a base only adds and replaces, but an entry whose path runs
through a file, or names a folder, would drop what the repository has there, so
either is refused (`existing`), as is a tree too large to see whole. Nothing is
ever deleted: what the repository holds under the path that the folder no
longer does is named in the result.
"""

from __future__ import annotations

import hashlib
import json
import shlex
from pathlib import Path
from typing import Any, Callable, NamedTuple

import repository_listing
from github_client import GitHub, GitHubError

LISTING_SOURCE = Path(repository_listing.__file__).read_text()
# How many of the repository's files the folder no longer has are named
GONE_NAMES = 50
# How a tree entry names a plain file and an executable one
FILE_MODE = "100644"
EXECUTABLE_MODE = "100755"


class Unsaved(Exception):
    """Why nothing was committed, in the words the agent is told, with the HTTP status that fits."""

    def __init__(self, status: int, message: str) -> None:
        super().__init__(message)
        self.status = status
        self.message = message


class Local(NamedTuple):
    """One file to save: its path in the repository and on the workspace, its size, blob SHA-1, and executable bit."""

    path: str
    source: str
    size: int
    sha: str
    executable: bool


class Saved(NamedTuple):
    """What a save did: the commit (none where nothing differed), the files sent and unchanged, and what stays behind."""

    commit: dict[str, Any] | None
    changed: int
    unchanged: int
    gone: list[str]


def forbidden(path: str) -> bool:
    """Whether a repository path is one the agent never writes: a workflow, or anything of a `.git` folder.

    GitHub refuses the app both (it holds no `workflows` permission); saying so
    here names the file before anything is sent.
    """
    lowered = path.lower()
    return lowered == ".github/workflows" or lowered.startswith(".github/workflows/") or ".git" in lowered.split("/")


def command(folder: str, inside: str) -> str:
    """The shell command that lists `inside` of the project's `folder` on its workspace."""
    return f"python3 -c {shlex.quote(LISTING_SOURCE)} {shlex.quote(folder)} {shlex.quote(inside)}"


def parsed(output: str, inside: str, where: str, size: Callable[[int], str]) -> tuple[list[Local], bool, list[str]]:
    """The listing a workspace printed as the files to save under `where`, whether it is one file, and what it left out.

    Raises:
        Unsaved: Nothing at the path, a way out of the folder, a credential, past a limit, a folder with no file,
            no path for a single file, or a path the agent never writes.
        RuntimeError: The output holds no listing.
    """
    line = next((line for line in reversed(output.splitlines()) if line.startswith(repository_listing.MARK)), None)
    if line is None:
        raise RuntimeError(f"the workspace's listing answered {output[-500:]!r}")
    found = json.loads(line[len(repository_listing.MARK):])
    name = inside or "the project's folder"
    if found.get("missing"):
        raise Unsaved(404, f"There is no {name} in the project's folder on the workspace.")
    if "outside" in found:
        raise Unsaved(400, f"Nothing was saved: these lead out of the project's folder, or into .git: {', '.join(found['outside'])}.")
    if "secrets" in found:
        raise Unsaved(
            400,
            f"Nothing was saved: these look like secrets: {', '.join(found['secrets'])}. Move them out of what you save; "
            "a key belongs in the host's settings, never in a repository.",
        )
    if "over" in found:
        over = found["over"]
        largest = ", ".join(f"{path} ({size(bytes_)})" for path, bytes_ in over["largest"])
        raise Unsaved(
            413,
            f"Nothing was saved: {over['files']} files, {size(over['bytes'])}, is past what one save takes "
            f"({repository_listing.MAX_FILES} files, {size(repository_listing.MAX_FILE_BYTES)} a file, "
            f"{size(repository_listing.MAX_TOTAL_BYTES)} in all). The largest: {largest}. Save a smaller folder, or "
            "the person adds the large files with Git LFS or their own push.",
        )
    single = found["single"]
    if single and not where:
        raise Unsaved(400, "Name the file to save in path.")
    files = [
        Local(
            where if single else "/".join(part for part in (where, relative) if part),
            inside if single else "/".join(part for part in (inside, relative) if part),
            bytes_, sha, executable,
        )
        for relative, bytes_, sha, executable in found["files"]
    ]
    if not files:
        raise Unsaved(400, f"{name} holds no file to save.")
    refused = [file.path for file in files if forbidden(file.path)]
    if refused:
        raise Unsaved(403, f"Nothing was saved: the agent never writes workflows or .git: {', '.join(refused[:10])}.")
    return files, single, found["left"]


def existing(
    github: GitHub, token: str, repo: str, tree: str, files: list[Local], where: str, single: bool
) -> tuple[dict[str, dict[str, Any]], list[str]]:
    """The repository's entries at the paths a save touches, and the files under `where` the folder no longer has.

    The tree is walked to `where` one folder at a time and only that folder is
    listed whole, so a large repository costs what the saved folder holds.

    Raises:
        Unsaved: A file would take the place of a folder or a folder of a file, a submodule is in the way, or a
            listing is too large to check.
    """
    def blocked(path: str, what: str) -> Unsaved:
        return Unsaved(409, f"Nothing was saved: {path} is {what} in {repo}, and saving there would drop it. Name another path.")

    def entries(sha: str) -> dict[str, dict[str, Any]]:
        listing = github.tree(token, repo, sha, recursive=False)
        if listing.get("truncated"):
            raise Unsaved(409, f"{repo} has a folder too large to check against, so nothing was saved.")
        return {entry["path"]: entry for entry in listing["tree"]}

    parts = where.split("/") if where else []
    last = parts.pop() if single else None
    sha = tree
    for index, part in enumerate(parts):
        entry = entries(sha).get(part)
        if entry is None:
            return {}, []
        if entry["type"] != "tree":
            raise blocked("/".join(parts[: index + 1]), "a file")
        sha = entry["sha"]
    if last is not None:
        entry = entries(sha).get(last)
        if entry is not None and entry["type"] != "blob":
            raise blocked(where, "a folder" if entry["type"] == "tree" else "a submodule")
        return ({where: entry} if entry is not None else {}), []
    listed, whole = github.files(token, repo, sha)
    if not whole:
        raise Unsaved(409, f"{where or repo} holds too much to check against, so nothing was saved. Name a deeper path.")
    prefix = f"{where}/" if where else ""
    found = {f"{prefix}{entry['path']}": entry for entry in listed}
    for file in files:
        entry = found.get(file.path)
        if entry is not None and entry["type"] != "blob":
            raise blocked(file.path, "a folder" if entry["type"] == "tree" else "a submodule")
        parent = file.path.rpartition("/")[0]
        while len(parent) > len(where):
            if parent in found and found[parent]["type"] != "tree":
                raise blocked(parent, "a file")
            parent = parent.rpartition("/")[0]
    saved = {file.path for file in files}
    gone = sorted(path for path, entry in found.items() if entry["type"] == "blob" and path not in saved)
    return found, gone


def save(
    github: GitHub, token: str, repo: str, *, branch: str, made: bool, head: str, files: list[Local], where: str,
    single: bool, message: str, read: Callable[[Local], bytes], alive: Callable[[], None],
) -> Saved:
    """Commit `files` to `branch` over `head`, making the branch at the commit where `made`.

    `read` gives a file's bytes and `alive` raises once the turn is over, both
    asked before each blob. Nothing is committed where no file differs.

    Raises:
        Unsaved: As `existing` does; a file changed while it was saved; the branch moved twice.
        GitHubError: GitHub's refusal; nothing is committed.
    """
    held: set[str] = set()
    for attempt in (1, 2):
        tree = github.commit_tree(token, repo, head)
        found, gone = existing(github, token, repo, tree, files, where, single)
        held.update(entry["sha"] for entry in found.values())
        changed = [file for file in files if found.get(file.path, {}).get("sha") != file.sha]
        if not changed:
            return Saved(None, 0, len(files), gone)
        for file in changed:
            alive()
            if file.sha in held:
                continue
            data = read(file)
            if hashlib.sha1(b"blob %d\0" % len(data) + data, usedforsecurity=False).hexdigest() != file.sha:
                raise Unsaved(409, f"Nothing was saved: {file.source} changed while it was being saved. Save again once the build is done.")
            github.create_blob(token, repo, data)
            held.add(file.sha)
            del data
        tree_entries = []
        for file in changed:
            before = found.get(file.path, {}).get("mode")
            mode = before if before in (FILE_MODE, EXECUTABLE_MODE) else EXECUTABLE_MODE if file.executable else FILE_MODE
            tree_entries.append({"path": file.path, "mode": mode, "type": "blob", "sha": file.sha})
        alive()
        commit = github.create_commit(token, repo, message, github.create_tree(token, repo, tree, tree_entries), head)
        try:
            if made:
                github.create_branch(token, repo, branch, commit["sha"])
            else:
                github.move_branch(token, repo, branch, commit["sha"])
        except GitHubError as error:
            if error.status != 422 or attempt == 2:
                if error.status == 422:
                    raise Unsaved(409, f"{branch} moved twice while saving, so nothing was committed. Save again.") from None
                raise
            moved = github.head(token, repo, branch)
            if moved is None:
                raise
            head, made = moved, False
            continue
        return Saved(commit, len(changed), len(files) - len(changed), gone)
    raise AssertionError("unreachable")
