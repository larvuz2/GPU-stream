# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The skills Moody's agent takes from Anthropic's skills repository: vendored unmodified, pinned, and checked.

`moody/skills-upstream/anthropic/` holds a byte-identical copy of the skill
folders Moody takes from https://github.com/anthropics/skills, with that
repository's `THIRD_PARTY_NOTICES.md`; `moody/skills-upstream/lock.json`
records the repository, the commit they were copied at, every skill upstream
had then, and for each skill taken its files with their SHA-256 and which are
executable, its license's hash, and one hash over all of it. What Moody says
about a skill lives beside it, never inside it (`overlays/<name>.md`, read by
`definitions.read_upstream_skills`).

Two modes, the standard library alone, so CI and a maintainer run it with any
Python 3:

```text
python moody/control/upstream_skills.py                 # sync to the default branch's head
python moody/control/upstream_skills.py --ref <commit>  # sync to a branch, tag, or commit
python moody/control/upstream_skills.py --source ../skills --ref HEAD   # from a local clone, offline
python moody/control/upstream_skills.py --add <name> | --remove <name>  # change what is taken
python moody/control/upstream_skills.py --check         # the vendored tree is what the lock says
```

A sync fetches the ref into a temporary clone, refuses a taken skill that is
gone upstream, holds a symbolic link or a path outside its folder, or whose
`LICENSE.txt` does not carry the Apache License 2.0's terms (`APACHE_TERMS`),
and refuses any change to a taken skill's license text at all unless
`--accept-license-changes` says a maintainer read it: the scheduled workflow
never passes it, so such a change stops the update loudly rather than riding
in with it. It then replaces each taken folder whole, rewrites the lock, and
prints a Markdown summary (`--summary FILE` also writes it): the commits, each
skill changed with its files added, removed, and changed, the skills upstream
added that are not taken, and a change to the third-party notices.

`--check` reads nothing but the tree: every file under the vendored directory
has to be one the lock lists, with its hash and its executable bit, and every
file the lock lists has to be there. The control plane's tests run it, so a
hand edit to an upstream file fails before it is committed.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import shutil
import subprocess
import sys
import tempfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
# Where the vendored skills, their overlays, and the lock are in the repository
ROOT = HERE.parent / "skills-upstream"
VENDORED = ROOT / "anthropic"
LOCK = ROOT / "lock.json"
REPOSITORY = "https://github.com/anthropics/skills"
# Where a skill's folder is in the upstream repository, and the notices file at its root
UPSTREAM_SKILLS = "skills"
NOTICES = "THIRD_PARTY_NOTICES.md"
LICENSE_FILE = "LICENSE.txt"
# The SHA-256 of the Apache License 2.0's terms: apache.org's LICENSE-2.0.txt from its first line through
# "END OF TERMS AND CONDITIONS", every run of whitespace made one space (`license_terms`). The appendix after it is
# the template a licensor fills in, which upstream's files fill in differently.
APACHE_TERMS = "59d8f0ba87ad9a2f1a431123c8d16646e5b89ba53653e818f16d136d77263c99"
TERMS_END = "END OF TERMS AND CONDITIONS"


class SyncError(Exception):
    """A sync or a check that cannot go on: the message says what is wrong and what a maintainer does about it."""


@dataclass
class Summary:
    """What a sync changed, as the pull request that carries it is titled and described."""

    before: str
    after: str
    # By skill: the files added, removed, and changed
    changed: dict[str, dict[str, list[str]]] = field(default_factory=dict)
    added_skills: list[str] = field(default_factory=list)
    removed_skills: list[str] = field(default_factory=list)
    new_upstream: list[str] = field(default_factory=list)
    gone_upstream: list[str] = field(default_factory=list)
    licenses_changed: list[str] = field(default_factory=list)
    notices_changed: bool = False

    @property
    def empty(self) -> bool:
        return not (self.changed or self.added_skills or self.removed_skills or self.new_upstream or self.notices_changed)

    def title(self) -> str:
        """The pull request's title: the commit it moves to, and which skills changed."""
        names = sorted({*self.changed, *self.added_skills, *self.removed_skills})
        what = ", ".join(names) if names else "no skill changed"
        return f"Moody: Anthropic skills to {self.after[:12]} ({what})"

    def markdown(self) -> str:
        """The summary as the pull request's description, which a reviewer reads before the diff."""
        if self.before and self.before != self.after:
            opening = (
                f"Anthropic's skills ({REPOSITORY}) from `{self.before[:12]}` to `{self.after[:12]}`: "
                f"{REPOSITORY}/compare/{self.before}...{self.after}"
            )
        else:
            opening = f"Anthropic's skills ({REPOSITORY}) at `{self.after}`."
        lines = [opening, ""]
        for name in sorted(self.changed):
            lines.append(f"### `{name}`")
            for kind in ("added", "removed", "changed"):
                for path in self.changed[name][kind]:
                    lines.append(f"- {kind}: `{path}`")
            lines.append("")
        if self.added_skills:
            lines += [f"Taken now: {', '.join(f'`{n}`' for n in self.added_skills)}", ""]
        if self.removed_skills:
            lines += [f"No longer taken: {', '.join(f'`{n}`' for n in self.removed_skills)}", ""]
        if self.licenses_changed:
            lines += [f"**License text changed** (accepted by the maintainer who ran this): {', '.join(self.licenses_changed)}", ""]
        if self.notices_changed:
            lines += [f"**`{NOTICES}` changed**: read it for new third-party components and their licenses.", ""]
        if self.new_upstream:
            lines += [f"New upstream skills, not taken: {', '.join(f'`{n}`' for n in self.new_upstream)}", ""]
        if self.empty:
            lines += ["Nothing Moody takes changed.", ""]
        lines += [
            "Every upstream file is copied unmodified; what Moody says about a skill is in "
            "`moody/skills-upstream/overlays/`. Review the text as instructions the agent will follow.",
        ]
        return "\n".join(lines) + "\n"


def license_terms(text: str) -> str:
    """The SHA-256 of a license's terms: its text through `TERMS_END`, whitespace collapsed; of all of it without one."""
    head, found, _ = text.partition(TERMS_END)
    terms = " ".join((head + found).split())
    return hashlib.sha256(terms.encode()).hexdigest()


def digest(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def listing(folder: Path) -> dict[str, Any]:
    """A folder as the lock records it: its files' hashes by path, which are executable, and one hash over both.

    Raises:
        SyncError: The folder holds a symbolic link or something that is neither a file nor a folder, which
            nothing upstream needs and a copy must not follow.
    """
    files: dict[str, str] = {}
    executable: list[str] = []
    for path in sorted(folder.rglob("*")):
        relative = path.relative_to(folder).as_posix()
        if path.is_symlink():
            raise SyncError(f"{folder.name}/{relative} is a symbolic link; a vendored skill holds files alone")
        if path.is_dir():
            continue
        if not path.is_file():
            raise SyncError(f"{folder.name}/{relative} is not a regular file")
        files[relative] = digest(path.read_bytes())
        if path.stat().st_mode & 0o111:
            executable.append(relative)
    canonical = "".join(f"{path}\0{files[path]}\0{int(path in executable)}\n" for path in files)
    return {"hash": digest(canonical.encode()), "files": files, "executable": executable}


def read_lock(path: Path = LOCK) -> dict[str, Any]:
    return json.loads(path.read_text()) if path.is_file() else {"repository": REPOSITORY, "commit": "", "skills": {}}


def write_lock(lock: dict[str, Any], path: Path = LOCK) -> None:
    path.write_text(json.dumps(lock, indent=2, sort_keys=False) + "\n")


def check(vendored: Path = VENDORED, lock_path: Path = LOCK) -> list[str]:
    """What differs between the vendored tree and the lock, one line each; nothing where they agree."""
    lock = read_lock(lock_path)
    problems = []
    taken = lock.get("skills", {})
    present = sorted(p.name for p in vendored.iterdir() if p.is_dir()) if vendored.is_dir() else []
    for name in sorted(set(present) - set(taken)):
        problems.append(f"{name}: a folder the lock does not list")
    for name, recorded in sorted(taken.items()):
        folder = vendored / name
        if not folder.is_dir():
            problems.append(f"{name}: in the lock, missing from {vendored}")
            continue
        try:
            found = listing(folder)
        except SyncError as error:
            problems.append(str(error))
            continue
        if found["hash"] == recorded["hash"]:
            continue
        for path in sorted(set(found["files"]) | set(recorded["files"])):
            if path not in recorded["files"]:
                problems.append(f"{name}/{path}: not in the lock")
            elif path not in found["files"]:
                problems.append(f"{name}/{path}: missing")
            elif found["files"][path] != recorded["files"][path]:
                problems.append(f"{name}/{path}: differs from upstream's")
            elif (path in found["executable"]) != (path in recorded["executable"]):
                problems.append(f"{name}/{path}: its executable bit differs from upstream's")
    notices = vendored / NOTICES
    if not notices.is_file() or digest(notices.read_bytes()) != lock.get("notices"):
        problems.append(f"{NOTICES}: differs from upstream's, or is missing")
    loose = [p.name for p in vendored.iterdir() if p.is_file() and p.name != NOTICES] if vendored.is_dir() else []
    problems += [f"{name}: a file the lock does not list" for name in sorted(loose)]
    return problems


def git(*arguments: str, cwd: Path | None = None) -> str:
    return subprocess.run(["git", *arguments], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


def fetch(source: str, ref: str | None, into: Path) -> str:
    """A checkout of `source` at `ref` (its default branch's head without one) in `into`, and the commit it is at."""
    git("init", "--quiet", str(into))
    git("remote", "add", "origin", source, cwd=into)
    git("fetch", "--quiet", "--depth", "1", "origin", ref or "HEAD", cwd=into)
    git("-c", "advice.detachedHead=false", "checkout", "--quiet", "FETCH_HEAD", cwd=into)
    return git("rev-parse", "HEAD", cwd=into)


def sync(
    source: str,
    ref: str | None,
    add: list[str],
    remove: list[str],
    accept_license_changes: bool,
    vendored: Path = VENDORED,
    lock_path: Path = LOCK,
) -> Summary:
    """Copy the taken skills from upstream at `ref`, rewrite the lock, and say what changed.

    Raises:
        SyncError: A taken skill is gone upstream or is not Apache-2.0, its license text changed without
            `accept_license_changes`, or a skill to add or remove is not one there is.
    """
    lock = read_lock(lock_path)
    before = lock.get("skills", {})
    taken = sorted((set(before) | set(add)) - set(remove))
    with tempfile.TemporaryDirectory(prefix="moody-skills-upstream-") as scratch:
        checkout = Path(scratch) / "upstream"
        commit = fetch(source, ref, checkout)
        skills = checkout / UPSTREAM_SKILLS
        upstream = sorted(p.name for p in skills.iterdir() if (p / "SKILL.md").is_file())
        summary = Summary(lock.get("commit", ""), commit)
        summary.gone_upstream = [name for name in taken if name not in upstream]
        if summary.gone_upstream:
            raise SyncError(
                f"taken skills gone upstream at {commit[:12]}: {', '.join(summary.gone_upstream)}; remove them "
                "with --remove, with their overlays, or pin an earlier --ref"
            )
        for name in add:
            if name in before:
                raise SyncError(f"{name} is already taken")
        for name in remove:
            if name not in before:
                raise SyncError(f"{name} is not taken")
        records: dict[str, Any] = {}
        for name in taken:
            folder = skills / name
            license_path = folder / LICENSE_FILE
            if not license_path.is_file():
                raise SyncError(f"{name} carries no {LICENSE_FILE} at {commit[:12]}; only an Apache-2.0 skill is taken")
            text = license_path.read_text(errors="replace")
            if license_terms(text) != APACHE_TERMS:
                raise SyncError(f"{name}'s {LICENSE_FILE} at {commit[:12]} is not the Apache License 2.0's terms")
            record = listing(folder)
            record["license"] = record["files"][LICENSE_FILE]
            if name in before and before[name].get("license") != record["license"]:
                if not accept_license_changes:
                    raise SyncError(
                        f"{name}'s {LICENSE_FILE} changed at {commit[:12]}. Read it, then run again with "
                        "--accept-license-changes"
                    )
                summary.licenses_changed.append(name)
            records[name] = record
            if name not in before:
                summary.added_skills.append(name)
            elif before[name]["hash"] != record["hash"]:
                old, new = before[name]["files"], record["files"]
                summary.changed[name] = {
                    "added": sorted(set(new) - set(old)),
                    "removed": sorted(set(old) - set(new)),
                    "changed": sorted(
                        path
                        for path in set(old) & set(new)
                        if old[path] != new[path]
                        or (path in before[name]["executable"]) != (path in record["executable"])
                    ),
                }
        summary.removed_skills = sorted(remove)
        known = set(lock.get("upstream_skills", upstream))
        summary.new_upstream = [name for name in upstream if name not in known and name not in taken]
        notices = (checkout / NOTICES).read_bytes()
        summary.notices_changed = bool(lock.get("notices")) and digest(notices) != lock.get("notices")

        vendored.mkdir(parents=True, exist_ok=True)
        for name in [*remove, *taken]:
            shutil.rmtree(vendored / name, ignore_errors=True)
        for name in taken:
            shutil.copytree(skills / name, vendored / name)
        (vendored / NOTICES).write_bytes(notices)
    write_lock(
        {
            "repository": REPOSITORY,
            "commit": commit,
            "license": "Apache-2.0",
            "notices": digest(notices),
            "upstream_skills": upstream,
            "skills": records,
        },
        lock_path,
    )
    return summary


def main(argv: list[str] | None = None) -> int:
    """Run a sync or a check from the command line; the exit status is 0 where it went through."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="verify the vendored tree against the lock, offline")
    parser.add_argument("--source", default=REPOSITORY, help="the repository to fetch: a URL or a local clone")
    parser.add_argument("--ref", help="a branch, tag, or commit; the default branch's head when left out")
    parser.add_argument("--add", action="append", default=[], help="take one more upstream skill")
    parser.add_argument("--remove", action="append", default=[], help="stop taking a skill")
    parser.add_argument("--accept-license-changes", action="store_true", help="a maintainer read the changed text")
    parser.add_argument("--summary", type=Path, help="also write the Markdown summary here, its title on line one")
    arguments = parser.parse_args(argv)
    if arguments.check:
        problems = check()
        for problem in problems:
            print(f"moody/skills-upstream: {problem}", file=sys.stderr)
        if problems:
            print("Vendored skills are copied by this tool alone: run it to sync, never edit them.", file=sys.stderr)
        return 1 if problems else 0
    try:
        summary = sync(arguments.source, arguments.ref, arguments.add, arguments.remove, arguments.accept_license_changes)
    except (SyncError, subprocess.CalledProcessError) as error:
        detail = error.stderr if isinstance(error, subprocess.CalledProcessError) else ""
        print(f"error: {error}\n{detail}".rstrip(), file=sys.stderr)
        return 1
    text = summary.markdown()
    print(summary.title())
    print()
    print(text)
    if arguments.summary:
        arguments.summary.write_text(f"{summary.title()}\n{text}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
