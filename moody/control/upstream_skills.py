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
hand edit to an upstream file fails before it is committed. `--vendored` and
`--lock` point it at another copy: the agent's workspace image carries the
same tree at `/opt/moody-skills` and runs this check on it as it is built
(`addons/modal/skills/install.sh`), so the image cannot hold other files than
the ones committed here.

What the skills' recipes call (programs, Python and npm packages) is read from
their files (`dependencies`), and a sync that changes it says so in its
summary, with the skills' `requirements.txt` and `package.json` that changed,
since the workspace image installs those and has to be built again.
"""

from __future__ import annotations

import argparse
import ast
import hashlib
import json
import re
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
# The files of a skill that declare what it installs, whose change alone is worth a reviewer's look at the image
MANIFESTS = ("requirements.txt", "package.json")
# Words a shell line starts with that are the shell's own, never a program the image has to carry
SHELL_WORDS = frozenset(
    "if then else elif fi for in do done case esac while until function return exit export local set unset shift "
    "source . cd echo printf read test [ [[ ]] true false eval exec trap wait command type alias declare".split()
)
# Node's own modules, which a `require` or an `import` names without the image installing them
NODE_BUILTINS = frozenset(
    "assert buffer child_process crypto events fs http https module net os path process querystring readline "
    "stream string_decoder timers tls url util vm worker_threads zlib".split()
)
FENCE = re.compile(r"^```([\w+-]*)\s*\n(.*?)^```", re.MULTILINE | re.DOTALL)
INSTALLS = re.compile(r"\b(pip3?|npm|pnpm)[ \t]+(?:install|add|i)\b((?:[ \t]+[-@\w./:=<>\[\],]+)+)")
REQUIRE = re.compile(r"""\brequire\(\s*["']([^"'.][^"']*)["']\s*\)|\bfrom\s+["']([^"'.][^"']*)["']|^\s*import\s+["']([^"'.][^"']*)["']""", re.MULTILINE)
PYTHON_IMPORT = re.compile(r"^\s*(?:from\s+([A-Za-z_][\w]*)[\w.]*\s+import\b|import\s+([A-Za-z_][\w]*))", re.MULTILINE)
# An inline command in prose: a program's name, then an option or a path (`pandoc -t markdown file.docx`)
INLINE_COMMAND = re.compile(r"`([a-z][a-z0-9_-]*)((?:\s+[-\w./<>=+:%]+)*\s+(?:-[-\w]+|[\w./<>-]*\.[a-z]{2,4}|[\w.-]*/[\w./<>-]*)(?:\s+[-\w./<>=+:%\"]+)*)`")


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
    # By skill: the programs and packages its recipes call that it did not before, and those it no longer calls
    # (`dependencies`), and which of its manifests (`MANIFESTS`) changed
    dependencies: dict[str, dict[str, list[str]]] = field(default_factory=dict)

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
        if self.dependencies:
            lines += [
                "### Dependencies changed: the workspace image needs a look",
                "",
                "The agent's workspace image installs what these skills' recipes call (`addons/modal/skills`, "
                "`addons/modal/studio/python.in`). Install what was added, check what a changed manifest pins, "
                "then build the image (`addons/modal/README.md`, \"Skills taken from upstream\").",
                "",
            ]
            for name in sorted(self.dependencies):
                for kind in ("added", "removed", "manifests"):
                    for item in self.dependencies[name][kind]:
                        what = "manifest changed" if kind == "manifests" else kind
                        lines.append(f"- `{name}`: {what} `{item}`")
            lines.append("")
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


def shell_programs(script: str) -> set[str]:
    """The programs a shell script or a shell block runs: the first word of each command, the shell's own words left out.

    A here-document's body and a quoted string are text, not commands, and
    are skipped, a string that runs over several lines (`node -e "..."`)
    included; so are comments and variable assignments. `command -v NAME`
    names a program the script looks for.
    """
    programs: set[str] = set()
    ending = ""
    quoted = False
    for line in script.splitlines():
        if ending:
            ending = "" if line.strip() == ending else ending
            continue
        if quoted:
            if line.count('"') % 2 == 0:
                continue
            quoted, line = False, line.split('"', 1)[1]
        heredoc = re.search(r"<<-?\s*['\"]?(\w+)['\"]?", line)
        if heredoc:
            ending = heredoc.group(1)
        line = re.sub(r"'[^']*'", "_", line.replace('\\"', ""))
        line = re.sub(r'"[^"]*"', "_", line)
        if '"' in line:
            quoted, line = True, line.split('"', 1)[0]
        line = re.sub(r"(^|\s)#.*$", "", line)
        programs.update(re.findall(r"\bcommand\s+-v\s+([\w-]+)", line))
        for command in re.split(r"&&|\|\||[|;({]|\$\(|`", line):
            words = [w for w in command.split() if not re.fullmatch(r"\w+=\S*", w)]
            if words and re.fullmatch(r"[a-z][\w+-]*", words[0]) and words[0] not in SHELL_WORDS:
                programs.add(words[0])
    return programs


def python_dependencies(source: str, local: set[str]) -> set[str]:
    """The packages a Python file imports and the programs it runs, as `python:` and `program:` names.

    An import of the standard library or of a module the skill carries
    itself (`local`) is not a dependency; a program is the first item of a
    literal argument list handed to `subprocess` or the name given to
    `shutil.which`.
    """
    found: set[str] = set()
    try:
        tree = ast.parse(source)
    except SyntaxError:
        modules = {a or b for a, b in PYTHON_IMPORT.findall(source)}
        return {f"python:{m}" for m in modules if m not in sys.stdlib_module_names and m not in local}
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            modules = {alias.name.split(".")[0] for alias in node.names}
        elif isinstance(node, ast.ImportFrom) and not node.level and node.module:
            modules = {node.module.split(".")[0]}
        else:
            modules = set()
        found |= {f"python:{m}" for m in modules if m not in sys.stdlib_module_names and m not in local}
        if isinstance(node, ast.Call) and node.args:
            first = node.args[0]
            # `["soffice"] + args` names its program as the list alone does
            first = first.left if isinstance(first, ast.BinOp) else first
            name = getattr(node.func, "attr", getattr(node.func, "id", ""))
            if name in ("run", "Popen", "call", "check_call", "check_output") and isinstance(first, ast.List) and first.elts:
                program = first.elts[0]
                if isinstance(program, ast.Constant) and isinstance(program.value, str):
                    found.add(f"program:{program.value}")
            if name == "which" and isinstance(first, ast.Constant) and isinstance(first.value, str):
                found.add(f"program:{first.value}")
    return found


def node_packages(source: str) -> set[str]:
    """The npm packages JavaScript requires or imports by name, Node's own modules and relative paths left out."""
    packages = set()
    for groups in REQUIRE.findall(source):
        name = next(g for g in groups if g).removeprefix("node:")
        top = "/".join(name.split("/")[:2]) if name.startswith("@") else name.split("/")[0]
        if top not in NODE_BUILTINS and re.fullmatch(r"(@[\w.-]+/)?[\w.-]+", top):
            packages.add(f"npm:{top}")
    return packages


def installed_by_name(text: str) -> set[str]:
    """The packages a text tells the reader to install: `pip install NAME`, `npm install NAME`, `pnpm add NAME`."""
    packages = set()
    for tool, arguments in INSTALLS.findall(text):
        kind = "python" if tool.startswith("pip") else "npm"
        for word in arguments.split():
            if word.startswith("-") or word in (".", "<package>"):
                continue
            name = re.split(r"[<>=\[]", word)[0] if kind == "python" else re.sub(r"(?<=.)@.*$", "", word)
            if name:
                packages.add(f"{kind}:{name.lower() if kind == 'python' else name}")
    return packages


def dependencies(folder: Path) -> set[str]:
    """What a skill's recipes call that an image has to carry: programs, Python packages, and npm packages.

    Each is `kind:name` (`program:soffice`, `python:pdfplumber`,
    `npm:pptxgenjs`), read from what the skill holds: its scripts' imports and
    the programs they run, its `requirements.txt` and `package.json`, the code
    blocks of its Markdown (a shell block's commands, a Python block's
    imports, a JavaScript block's requires), a command written inline in its
    prose, and every `pip install` or `npm install` it tells the reader to
    run. Python names are modules as imported (`PIL`, `pptx`); mapping them to
    what installs them is the image's business. The reading is lexical, so it
    errs toward naming too much: a sync that adds a name makes a reviewer look,
    which is its purpose.
    """
    found: set[str] = set()
    for path in sorted(folder.rglob("*")):
        if not path.is_file():
            continue
        # What a file imports by name from beside itself or above it, as a script that puts its folder on the path does
        local = {
            entry.stem if entry.suffix == ".py" else entry.name
            for directory in (path.parent, *path.parent.parents)
            if directory.is_relative_to(folder)
            for entry in directory.iterdir()
            if entry.suffix == ".py" or entry.is_dir()
        }
        if path.name == "requirements.txt":
            for line in path.read_text(errors="replace").splitlines():
                name = re.split(r"[<>=\[;\s#]", line.strip())[0]
                if name:
                    found.add(f"python:{name.lower()}")
            continue
        if path.name == "package.json":
            manifest = json.loads(path.read_text())
            for section in ("dependencies", "devDependencies", "peerDependencies", "optionalDependencies"):
                found |= {f"npm:{name}" for name in manifest.get(section, {})}
            continue
        if path.suffix not in (".py", ".md", ".sh", ".js", ".mjs", ".cjs", ".ts", ".tsx", ".jsx", ".html"):
            continue
        text = path.read_text(errors="replace")
        found |= installed_by_name(text)
        if path.suffix == ".py":
            found |= python_dependencies(text, local)
        elif path.suffix == ".sh":
            found |= {f"program:{p}" for p in shell_programs(text)} | node_packages(text)
        elif path.suffix == ".md":
            for language, block in FENCE.findall(text):
                if language in ("bash", "sh", "shell", "console"):
                    found |= {f"program:{p}" for p in shell_programs(block)}
                elif language in ("python", "py"):
                    found |= python_dependencies(block, local)
                elif language in ("javascript", "js", "typescript", "ts", "jsx", "tsx"):
                    found |= node_packages(block)
            prose = FENCE.sub("", text)
            found |= {f"program:{name}" for name, _ in INLINE_COMMAND.findall(prose) if name not in SHELL_WORDS}
        else:
            found |= node_packages(text)
    return found


def changed_dependencies(old: Path, new: Path, old_files: dict[str, str], new_files: dict[str, str]) -> dict[str, list[str]]:
    """What a skill's recipes call that changed between two copies of its folder; empty where nothing did.

    `added` and `removed` are `dependencies` names; `manifests` are the
    paths of its `MANIFESTS` whose hash differs, since a version moved in
    one changes what an image installs without changing a name. A folder
    that did not exist before (a skill newly taken) adds everything.
    """
    before = dependencies(old) if old.is_dir() else set()
    after = dependencies(new)
    manifests = sorted(
        path
        for path in set(old_files) | set(new_files)
        if Path(path).name in MANIFESTS and old_files.get(path) != new_files.get(path)
    )
    if before == after and not manifests:
        return {}
    return {"added": sorted(after - before), "removed": sorted(before - after), "manifests": manifests}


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
            moved = changed_dependencies(vendored / name, folder, before.get(name, {}).get("files", {}), record["files"])
            if moved:
                summary.dependencies[name] = moved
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
    parser.add_argument("--vendored", type=Path, default=VENDORED, help="with --check: the copy to check")
    parser.add_argument("--lock", type=Path, default=LOCK, help="with --check: the lock it is checked against")
    arguments = parser.parse_args(argv)
    if arguments.check:
        problems = check(arguments.vendored, arguments.lock)
        for problem in problems:
            print(f"{arguments.vendored}: {problem}", file=sys.stderr)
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
