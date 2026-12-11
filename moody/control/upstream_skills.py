# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The skills Moody's agent takes from other repositories: vendored unmodified, pinned, and checked.

Each repository is a `Source` (`SOURCES`): Anthropic's skills
(https://github.com/anthropics/skills, Apache-2.0, a license in every skill's
folder) and Shader Edit Skills
(https://github.com/basakozsoy/video-edit-shaders, MIT, one license at the
repository's root). `moody/skills-upstream/<source>/<skill>/` holds a
byte-identical copy of each skill folder taken, less the paths the source
leaves out (`Source.left_out`: example footage of megabytes that no recipe of
Moody's reads), with the repository's license copied into the folder where the
license is the repository's, and a source's notices file beside its skills.
`moody/skills-upstream/lock.json` records, for each source, the repository,
the commit its skills were copied at, and every skill upstream had then; and
for each skill taken, its source, its files with their SHA-256 and which are
executable, its license's hash, and one hash over all of it. A skill's name is
its folder's and is one of a kind across the sources, since the agent's
workspace holds every taken skill in one folder by name. What Moody says about
a skill lives beside it, never inside it (`overlays/<name>.md`, read by
`definitions.read_upstream_skills`).

Two modes, the standard library alone, so CI and a maintainer run it with any
Python 3:

```text
python moody/control/upstream_skills.py                    # sync Anthropic's skills to the default branch's head
python moody/control/upstream_skills.py --from basakozsoy  # sync another source's
python moody/control/upstream_skills.py --ref <commit>     # sync to a branch, tag, or commit
python moody/control/upstream_skills.py --source ../skills --ref HEAD   # from a local clone, offline
python moody/control/upstream_skills.py --add <name> | --remove <name>  # change what is taken
python moody/control/upstream_skills.py --check            # the vendored tree is what the lock says
```

A sync fetches the ref of one source into a temporary clone, refuses a taken
skill that is gone upstream, holds a symbolic link or a path outside its
folder, or whose license does not carry the terms the source is taken under
(`Source.terms`), and refuses any change to a taken skill's license text at
all unless `--accept-license-changes` says a maintainer read it: the scheduled
workflow never passes it, so such a change stops the update loudly rather
than riding in with it. It then replaces each taken folder whole, rewrites
that source's part of the lock, and prints a Markdown summary (`--summary
FILE` also writes it): the commits, each skill changed with its files added,
removed, and changed, the skills upstream added that are not taken, and a
change to the notices.

`--check` reads nothing but the tree: every file under a source's folder has
to be one the lock lists, with its hash and its executable bit, and every
file the lock lists has to be there. The control plane's tests run it, so a
hand edit to an upstream file fails before it is committed. `--vendored` and
`--lock` point it at another copy, laid out as the agent's workspace image
holds one: every taken skill in one folder by name, at `/opt/moody-skills`.
The image's build runs this check on that copy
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
LOCK = ROOT / "lock.json"
# The SHA-256 of the Apache License 2.0's terms: apache.org's LICENSE-2.0.txt from its first line through
# "END OF TERMS AND CONDITIONS", every run of whitespace made one space (`license_terms`). The appendix after it is
# the template a licensor fills in, which upstream's files fill in differently.
APACHE_TERMS = "59d8f0ba87ad9a2f1a431123c8d16646e5b89ba53653e818f16d136d77263c99"
# The SHA-256 of the MIT License's terms the same way: from "Permission is hereby granted" through its last line.
# The lines before it are each licensor's copyright.
MIT_TERMS = "fe2a9817987f862eaced948f0468c7f51d2fedfc48c5c505b246a49a3870e9a5"


@dataclass(frozen=True)
class Source:
    """One repository Moody takes skills from, and the terms it takes them on.

    `name` is the folder of `ROOT` its skills are vendored under and its key
    in the lock; `title` and `whose` are how a pull request's title and
    description name it. A skill is taken only while its license carries
    `terms`: the SHA-256 of the text from `terms_from` through
    `terms_through` (`license_terms`), each empty for the file's first or
    last line. The license is `license_file` in the skill's folder. Where a
    repository states it once at its root (`repository_license`), a sync
    copies that file into each taken folder that carries none, so a skill's
    copy has its license with it wherever the folder goes: the turn's
    working directory, the workspace image. `notices` is a file at the
    repository's root vendored beside the skills. `left_out` are paths of a
    skill's folder, as globs, that are not copied.
    """

    name: str
    title: str
    whose: str
    repository: str
    license: str
    terms: str
    terms_from: str = ""
    terms_through: str = ""
    license_file: str = "LICENSE.txt"
    repository_license: str = ""
    notices: str = ""
    # Where a skill's folder is in the repository
    skills: str = "skills"
    left_out: tuple[str, ...] = ()


SOURCES = {
    source.name: source
    for source in (
        Source(
            name="anthropic",
            title="Anthropic skills",
            whose="Anthropic's skills",
            repository="https://github.com/anthropics/skills",
            license="Apache-2.0",
            terms=APACHE_TERMS,
            terms_through="END OF TERMS AND CONDITIONS",
            notices="THIRD_PARTY_NOTICES.md",
        ),
        Source(
            name="basakozsoy",
            title="Shader Edit Skills",
            whose="Başak Özsoy's Shader Edit Skills",
            repository="https://github.com/basakozsoy/video-edit-shaders",
            license="MIT",
            terms=MIT_TERMS,
            terms_from="Permission is hereby granted",
            license_file="LICENSE",
            repository_license="LICENSE",
            # The example operators' source clips, 35 MB: a project edits a clip of its own, and each example
            # clip's `.json`, which is taken, holds the prompt that made it
            left_out=("assets/studio/originals/*.mp4",),
        ),
    )
}
# The source a sync is of where the command line names none
DEFAULT_SOURCE = "anthropic"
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
    """What a sync of one source changed, as the pull request that carries it is titled and described."""

    source: Source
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
        return f"Moody: {self.source.title} to {self.after[:12]} ({what})"

    def markdown(self) -> str:
        """The summary as the pull request's description, which a reviewer reads before the diff."""
        if self.before and self.before != self.after:
            opening = (
                f"{self.source.whose} ({self.source.repository}) from `{self.before[:12]}` to `{self.after[:12]}`: "
                f"{self.source.repository}/compare/{self.before}...{self.after}"
            )
        else:
            opening = f"{self.source.whose} ({self.source.repository}) at `{self.after}`."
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
            lines += [f"**`{self.source.notices}` changed**: read it for new third-party components and their licenses.", ""]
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
        if self.source.left_out:
            lines += ["", f"Not copied: {', '.join(f'`{pattern}`' for pattern in self.source.left_out)}."]
        return "\n".join(lines) + "\n"


def license_terms(text: str, source: Source) -> str:
    """The SHA-256 of a license's terms as a source's licenses state them, whitespace collapsed.

    The terms run from `Source.terms_from` through `Source.terms_through`.
    What is outside them is each licensor's own (the copyright lines before
    MIT's permission, the appendix after the Apache License's terms) and
    differs from file to file under one license. A text without the opening
    words is hashed whole, which is no license's terms.
    """
    text = text[max(text.find(source.terms_from), 0) :]
    if source.terms_through:
        head, found, _ = text.partition(source.terms_through)
        text = head + found
    return digest(" ".join(text.split()).encode())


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
    return json.loads(path.read_text()) if path.is_file() else {"sources": {}, "skills": {}}


def write_lock(lock: dict[str, Any], path: Path = LOCK) -> None:
    path.write_text(json.dumps(lock, indent=2, sort_keys=False) + "\n")


def check(root: Path = ROOT, lock_path: Path = LOCK, flat: bool = False) -> list[str]:
    """What differs between a vendored tree and the lock, one line each; nothing where they agree.

    `root` is laid out as the repository keeps it, a folder of skills per
    source (`root/<source>/<skill>`), or `flat`, as the workspace image
    holds it: every taken skill by name in `root` itself, each source's
    notices beside them.
    """
    lock = read_lock(lock_path)
    taken = lock.get("skills", {})
    problems = []
    unknown = sorted(set(lock.get("sources", {})) - set(SOURCES))
    problems += [f"{name}: a source in the lock that this tool does not know" for name in unknown]
    sources = [SOURCES[name] for name in sorted(lock.get("sources", {})) if name in SOURCES]
    # Each folder that holds skills, with the sources whose skills it holds
    places = {root: sources} if flat else {root / source.name: [source] for source in sources}
    for folder, held in places.items():
        names = {source.name for source in held}
        expected = {name: record for name, record in taken.items() if record["source"] in names}
        present = sorted(p.name for p in folder.iterdir() if p.is_dir()) if folder.is_dir() else []
        for name in sorted(set(present) - set(expected)):
            problems.append(f"{name}: a folder the lock does not list")
        for name, recorded in sorted(expected.items()):
            skill = folder / name
            if not skill.is_dir():
                problems.append(f"{name}: in the lock, missing from {folder}")
                continue
            try:
                found = listing(skill)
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
        noticed = {source.notices: lock["sources"][source.name].get("notices") for source in held if source.notices}
        for name, recorded in sorted(noticed.items()):
            notices = folder / name
            if not notices.is_file() or digest(notices.read_bytes()) != recorded:
                problems.append(f"{name}: differs from upstream's, or is missing")
        loose = [p.name for p in folder.iterdir() if p.is_file() and p.name not in noticed] if folder.is_dir() else []
        problems += [f"{name}: a file the lock does not list" for name in sorted(loose)]
    return problems


def git(*arguments: str, cwd: Path | None = None) -> str:
    return subprocess.run(["git", *arguments], cwd=cwd, check=True, capture_output=True, text=True).stdout.strip()


def fetch(origin: str, ref: str | None, into: Path) -> str:
    """A checkout of `origin` at `ref` (its default branch's head without one) in `into`, and the commit it is at."""
    git("init", "--quiet", str(into))
    git("remote", "add", "origin", origin, cwd=into)
    git("fetch", "--quiet", "--depth", "1", "origin", ref or "HEAD", cwd=into)
    git("-c", "advice.detachedHead=false", "checkout", "--quiet", "FETCH_HEAD", cwd=into)
    return git("rev-parse", "HEAD", cwd=into)


def copied(folder: Path, into: Path, source: Source) -> None:
    """Copy a skill's folder as it is taken: every file but the source's `left_out`, a symbolic link as the link it is.

    A link is copied as a link so that `listing` refuses it by name, never
    followed to whatever it points at.
    """

    def left_out(directory: str, names: list[str]) -> list[str]:
        inside = Path(directory).relative_to(folder)
        return [name for name in names if any((inside / name).match(pattern) for pattern in source.left_out)]

    shutil.copytree(folder, into, symlinks=True, ignore=left_out)


def sync(
    source: Source,
    origin: str | None,
    ref: str | None,
    add: list[str],
    remove: list[str],
    accept_license_changes: bool,
    root: Path = ROOT,
    lock_path: Path = LOCK,
) -> Summary:
    """Copy the skills taken from one source at `ref`, rewrite its part of the lock, and say what changed.

    `origin` is where the source is fetched from where that is not its
    repository: a local clone. Each taken folder is copied to a scratch
    directory first (`copied`), given the repository's license where the
    source states it at its root, and listed there, so what the lock records
    is the copy and a sync that refuses has written nothing.

    Raises:
        SyncError: A taken skill is gone upstream or its license does not carry the source's terms, its license
            text changed without `accept_license_changes`, or a skill to add or remove is not one there is, or
            is one another source gives.
    """
    lock = read_lock(lock_path)
    every = lock.get("skills", {})
    before = {name: record for name, record in every.items() if record["source"] == source.name}
    pinned = lock.get("sources", {}).get(source.name, {})
    for name in add:
        if name in every:
            raise SyncError(f"{name} is already taken, from {every[name]['source']}")
    for name in remove:
        if name not in before:
            raise SyncError(f"{name} is not taken from {source.name}")
    taken = sorted((set(before) | set(add)) - set(remove))
    vendored = root / source.name
    with tempfile.TemporaryDirectory(prefix="moody-skills-upstream-") as scratch:
        checkout = Path(scratch) / "upstream"
        commit = fetch(origin or source.repository, ref, checkout)
        skills = checkout / source.skills
        upstream = sorted(p.name for p in skills.iterdir() if (p / "SKILL.md").is_file())
        summary = Summary(source, pinned.get("commit", ""), commit)
        summary.gone_upstream = [name for name in taken if name not in upstream]
        if summary.gone_upstream:
            raise SyncError(
                f"taken skills gone upstream at {commit[:12]}: {', '.join(summary.gone_upstream)}; remove them "
                "with --remove, with their overlays, or pin an earlier --ref"
            )
        records: dict[str, Any] = {}
        for name in taken:
            folder = Path(scratch) / "taken" / name
            copied(skills / name, folder, source)
            license_path = folder / source.license_file
            if not license_path.exists() and source.repository_license and (checkout / source.repository_license).is_file():
                shutil.copyfile(checkout / source.repository_license, license_path)
            if not license_path.is_file():
                raise SyncError(
                    f"{name} carries no {source.license_file} at {commit[:12]}; only a skill under {source.license} is taken"
                )
            if license_terms(license_path.read_text(errors="replace"), source) != source.terms:
                raise SyncError(f"{name}'s {source.license_file} at {commit[:12]} is not {source.license}'s terms")
            record = {"source": source.name, **listing(folder)}
            record["license"] = record["files"][source.license_file]
            if name in before and before[name].get("license") != record["license"]:
                if not accept_license_changes:
                    raise SyncError(
                        f"{name}'s {source.license_file} changed at {commit[:12]}. Read it, then run again with "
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
        known = set(pinned.get("upstream_skills", upstream))
        summary.new_upstream = [name for name in upstream if name not in known and name not in taken]
        pin: dict[str, Any] = {"repository": source.repository, "commit": commit, "license": source.license}
        if source.notices:
            notices = (checkout / source.notices).read_bytes()
            pin["notices"] = digest(notices)
            summary.notices_changed = bool(pinned.get("notices")) and pin["notices"] != pinned.get("notices")
        pin["upstream_skills"] = upstream

        vendored.mkdir(parents=True, exist_ok=True)
        for name in [*remove, *taken]:
            shutil.rmtree(vendored / name, ignore_errors=True)
        for name in taken:
            shutil.copytree(Path(scratch) / "taken" / name, vendored / name)
        if source.notices:
            (vendored / source.notices).write_bytes(notices)
    others = {name: record for name, record in every.items() if record["source"] != source.name}
    write_lock(
        {
            "sources": dict(sorted({**lock.get("sources", {}), source.name: pin}.items())),
            "skills": dict(sorted({**others, **records}.items())),
        },
        lock_path,
    )
    return summary


def main(argv: list[str] | None = None) -> int:
    """Run a sync or a check from the command line; the exit status is 0 where it went through."""
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("--check", action="store_true", help="verify the vendored tree against the lock, offline")
    parser.add_argument("--from", dest="name", choices=sorted(SOURCES), default=DEFAULT_SOURCE, help="the source to sync")
    parser.add_argument("--source", help="where to fetch it from in place of its repository: a URL or a local clone")
    parser.add_argument("--ref", help="a branch, tag, or commit; the default branch's head when left out")
    parser.add_argument("--add", action="append", default=[], help="take one more upstream skill")
    parser.add_argument("--remove", action="append", default=[], help="stop taking a skill")
    parser.add_argument("--accept-license-changes", action="store_true", help="a maintainer read the changed text")
    parser.add_argument("--summary", type=Path, help="also write the Markdown summary here, its title on line one")
    parser.add_argument("--vendored", type=Path, help="with --check: a copy that holds every taken skill by name")
    parser.add_argument("--lock", type=Path, default=LOCK, help="with --check: the lock it is checked against")
    arguments = parser.parse_args(argv)
    if arguments.check:
        tree = arguments.vendored or ROOT
        problems = check(tree, arguments.lock, flat=arguments.vendored is not None)
        for problem in problems:
            print(f"{tree}: {problem}", file=sys.stderr)
        if problems:
            print("Vendored skills are copied by this tool alone: run it to sync, never edit them.", file=sys.stderr)
        return 1 if problems else 0
    source = SOURCES[arguments.name]
    try:
        summary = sync(source, arguments.source, arguments.ref, arguments.add, arguments.remove, arguments.accept_license_changes)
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
