# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The skills Moody takes from other repositories: vendored unmodified, offered through overlays.

What is held here: the vendored tree is the lock's to the byte, and the sync
that writes both reproduces them, one source at a time, from a repository
holding that source's files and refuses what it must (`upstream_skills.py`);
every taken skill loads with
its overlay's text before upstream's, for the disciplines its overlay names,
within the description budget, under a name no Moody skill or app has
(`definitions.read_upstream_skills`, `deployed_skills`); and both loops hand
the agent the overlaid text, the SDK's from a turn copy that leaves out what
only the skill's scripts use. Every program and package a taken skill's
recipes call is one the workspace image installs, or one its overlay says is
not there (`addons/modal/skills`, the studio's `python.lock`), so a sync that
adds one fails here with its name as well as in its summary. Where an overlay
states what upstream's tools do (a flag, a default, the name of a file they
write), the statement is held to the vendored tool, so a sync that moves one
fails until the overlay says the new thing. A sync's repository is a local one
made from the vendored files, so nothing here reaches the network.
"""

from __future__ import annotations

import json
import re
import shutil
import subprocess
from pathlib import Path
from types import SimpleNamespace

import pytest

import definitions
import upstream_skills
from definitions import (
    SKILL_DIR_TOKEN,
    UPSTREAM_LOCK,
    UPSTREAM_OVERLAYS,
    agents_directory,
    agents_for,
    deployed_skills,
    front_matter,
    opening_card,
    operators,
    read_skills,
    read_upstream_skills,
    skill_document,
    skills_directory,
    skills_for,
    upstream_directory,
    upstream_skill_directory,
    workspace_skill_directory,
)
from loop import SCRIPT_FILES, Workspace
from models import CLAUDE_SDK, MOODY
from test_api import CATALOG, message, new_project, reply, say, tool_results, use
from test_own_loop import answered, moody, on, text_of
from upstream_skills import SOURCES, SyncError, check, dependencies, installed_by_name, license_terms, listing, sync

# The backend a turn test runs on, which pytest finds by name in this module
__all__ = ["moody"]

# The sources, and the skills taken from each
ANTHROPIC, SHADER_EDITS = SOURCES["anthropic"], SOURCES["basakozsoy"]
FROM = {
    ANTHROPIC.name: [
        "algorithmic-art", "canvas-design", "docx", "frontend-design", "internal-comms", "pdf", "pptx",
        "slack-gif-creator", "theme-factory", "web-artifacts-builder", "xlsx",
    ],
    SHADER_EDITS.name: ["shader-video-editing"],
}
TAKEN = sorted(name for names in FROM.values() for name in names)
# Whose skill an overlay says the text under it is
AUTHORS = {ANTHROPIC.name: "Anthropic's", SHADER_EDITS.name: "Başak Özsoy's"}
# The disciplines a skill is offered to where its overlay names fewer than every one
NARROW = {
    "web-artifacts-builder": {"technology", "experiences"},
    "shader-video-editing": {"media", "animation", "art"},
}
# What the agent sees of every skill each turn: one overlay's description at most, and all of them together in one
# project at most
DESCRIPTION_CHARACTERS = 320
UPSTREAM_LISTING_CHARACTERS = 3200

MODAL = Path(__file__).resolve().parents[2] / "addons" / "modal"
# The workspace image's install lists: its system packages, its Node.js packages, and the studio's Python
SKILLS_INSTALL = MODAL / "skills" / "install.sh"
SKILLS_NODE_LOCK = MODAL / "skills" / "package-lock.json"
STUDIO_PYTHON_LOCK = MODAL / "studio" / "python.lock"
# The system package each program a recipe runs comes from, where the skills' layer installs it
PROGRAM_PACKAGES = {
    "soffice": "libreoffice-impress-nogui", "pdftoppm": "poppler-utils", "pdftotext": "poppler-utils",
    "pdfimages": "poppler-utils", "qpdf": "qpdf", "magick": "imagemagick", "tesseract": "tesseract-ocr",
}
# Programs every image has without the skills' layer: the base image's, FFmpeg's among them, Node.js from
# HyperFrames' step, the studio's Python and its `pip`, and markitdown, a package of that Python's
OTHERWISE_INSTALLED = {
    "bash", "cat", "cut", "dirname", "du", "grep", "ls", "rm", "tar", "timeout", "zip", "ffmpeg", "ffprobe",
    "node", "npm", "python", "python3", "pip", "markitdown",
}
# Programs of the skills' Node.js packages that their layer links onto PATH
NODE_PROGRAMS = {"pnpm"}
# Python modules whose distribution is named otherwise
DISTRIBUTIONS = {"PIL": "pillow", "pptx": "python-pptx"}
# Named by a recipe but left out of the image on purpose, each said so in its skill's overlay
NOT_INSTALLED = {
    "program:pandoc": "docx", "program:pdftk": "pdf", "npm:pdfjs-dist": "pdf",
    "program:glslangValidator": "shader-video-editing",
}
# Named by a recipe that never needs it in the workspace: soffice.py compiles its socket shim only where a sandbox
# blocks Unix sockets, which a workspace does not, and recalc.py tries macOS's name for `timeout` before `timeout`
NOT_NEEDED = {"program:gcc", "program:gtimeout"}
# What create-vite's react-ts template, which web-artifacts-builder's init script runs, puts in a project
TEMPLATE_PACKAGES = {"npm:@vitejs/plugin-react"}


def unprovided(folder: Path) -> list[str]:
    """The programs and packages a skill's recipes call that the workspace image does not provide, sorted.

    Provided means: a program from `PROGRAM_PACKAGES` whose system package
    the skills' layer installs, one in `OTHERWISE_INSTALLED`, or one of
    `NODE_PROGRAMS` whose package the Node.js lock holds and the layer links; a Python
    module whose distribution the studio's lock pins; an npm package the
    skills' Node.js lock puts in its top-level `node_modules`, so `require`
    finds it on `NODE_PATH`, or one the skill's own scripts install into the
    project they make; or a name `NOT_INSTALLED` or `NOT_NEEDED` accounts for.
    """
    install = SKILLS_INSTALL.read_text()
    command = install[install.index("apt-get install") : install.index("apt-get clean")]
    packages = {word for word in command.split()[2:] if not word.startswith("-") and word != "\\"}
    python = {line.split("==")[0].lower() for line in STUDIO_PYTHON_LOCK.read_text().splitlines() if "==" in line and not line.startswith(" ")}
    node = {key.removeprefix("node_modules/") for key in json.loads(SKILLS_NODE_LOCK.read_text())["packages"] if key.count("node_modules/") == 1}
    fetched = set().union(*(installed_by_name(path.read_text()) for path in folder.rglob("*.sh"))) | TEMPLATE_PACKAGES
    missing = []
    for dependency in sorted(dependencies(folder)):
        kind, name = dependency.split(":", 1)
        if dependency in NOT_INSTALLED or dependency in NOT_NEEDED or dependency in fetched:
            continue
        if kind == "program" and (PROGRAM_PACKAGES.get(name) in packages or name in OTHERWISE_INSTALLED):
            continue
        if kind == "program" and name in NODE_PROGRAMS and name in node and f"/usr/local/bin/{name}" in install:
            continue
        if kind == "python" and DISTRIBUTIONS.get(name, name).lower().replace("_", "-") in python:
            continue
        if kind == "npm" and name in node:
            continue
        missing.append(dependency)
    return missing


@pytest.fixture
def copy(tmp_path: Path) -> SimpleNamespace:
    """The vendored tree and its lock, copied where a test may change them."""
    root = tmp_path / "skills-upstream"
    shutil.copytree(upstream_directory(), root)
    return SimpleNamespace(root=root, vendored=root / ANTHROPIC.name, lock=root / UPSTREAM_LOCK)


def vendored(name: str) -> Path:
    """Where the repository vendors a taken skill: under its source's folder, as the lock says."""
    lock = json.loads((upstream_directory() / UPSTREAM_LOCK).read_text())
    return upstream_skill_directory(upstream_directory(), lock, name)


def upstream_repository(folder: Path) -> Path:
    """A git repository laid out as Anthropic's at the locked commit's files: what a sync fetches, offline.

    It holds every skill vendored from there under `skills/`, the notices
    at its root, and two skills Moody does not take, one with no license.
    """
    repository = folder / "upstream"
    (repository / "skills").mkdir(parents=True)
    for skill in FROM[ANTHROPIC.name]:
        shutil.copytree(vendored(skill), repository / "skills" / skill)
    shutil.copy(upstream_directory() / ANTHROPIC.name / ANTHROPIC.notices, repository / ANTHROPIC.notices)
    for extra in ("mcp-builder", "doc-coauthoring"):
        (repository / "skills" / extra).mkdir()
        (repository / "skills" / extra / "SKILL.md").write_text(f"---\nname: {extra}\n---\n")
    shutil.copy(repository / "skills" / "pdf" / "LICENSE.txt", repository / "skills" / "mcp-builder" / "LICENSE.txt")
    commit(repository, "upstream")
    return repository


def shader_repository(folder: Path) -> Path:
    """A git repository laid out as Shader Edit Skills' at the locked commit's files, offline.

    Its one skill is under `skills/` with the footage the source leaves out
    beside its `.json`, and its license is at the repository's root alone,
    as upstream keeps it.
    """
    repository = folder / "shader-edits"
    skill = repository / "skills" / "shader-video-editing"
    shutil.copytree(vendored("shader-video-editing"), skill)
    (skill / SHADER_EDITS.license_file).rename(repository / SHADER_EDITS.repository_license)
    (skill / "assets" / "studio" / "originals" / "aurora.mp4").write_bytes(b"footage, megabytes of it upstream")
    commit(repository, "upstream")
    return repository


def image_copy(copy: SimpleNamespace, folder: Path) -> Path:
    """A copy laid out as the workspace image holds one: every taken skill by name in one folder, the notices beside them."""
    flat = folder / "image"
    flat.mkdir()
    for source, names in FROM.items():
        for name in names:
            shutil.copytree(copy.root / source / name, flat / name)
    shutil.copy(copy.vendored / ANTHROPIC.notices, flat / ANTHROPIC.notices)
    return flat


def commit(repository: Path, words: str) -> str:
    """Commit everything in a repository, as someone, and return the commit."""
    if not (repository / ".git").is_dir():
        subprocess.run(["git", "init", "--quiet", str(repository)], check=True)

    def run(*arguments: str) -> str:
        return subprocess.run(
            ["git", "-c", "user.name=Upstream", "-c", "user.email=upstream@example.com", *arguments],
            cwd=repository, check=True, capture_output=True, text=True,
        ).stdout.strip()

    run("add", "-A")
    run("commit", "--quiet", "-m", words)
    return run("rev-parse", "HEAD")


def test_the_vendored_skills_are_byte_for_byte_what_the_lock_records():
    assert check() == [], "a vendored file differs from upstream's: run upstream_skills.py, never edit one"
    lock = json.loads((upstream_directory() / UPSTREAM_LOCK).read_text())
    assert sorted(lock["sources"]) == sorted(FROM) and sorted(lock["skills"]) == TAKEN
    for source in (ANTHROPIC, SHADER_EDITS):
        pinned = lock["sources"][source.name]
        assert pinned["repository"] == source.repository and pinned["license"] == source.license and len(pinned["commit"]) == 40
        assert sorted(name for name, recorded in lock["skills"].items() if recorded["source"] == source.name) == FROM[source.name]
    for name, recorded in lock["skills"].items():
        source = SOURCES[recorded["source"]]
        assert recorded["license"] == recorded["files"][source.license_file], name
        license_text = (vendored(name) / source.license_file).read_text()
        assert license_terms(license_text, source) == source.terms, f"{name} is taken under {source.license}'s terms"
    assert not list(vendored("shader-video-editing").rglob("*.mp4")), "the example footage is left upstream"


def test_a_hand_edit_to_a_vendored_file_fails_the_check(copy, tmp_path):
    assert check(copy.root, copy.lock) == []
    flat = image_copy(copy, tmp_path)
    image = ["--check", "--vendored", str(flat), "--lock", str(copy.lock)]
    assert upstream_skills.main(image) == 0, "the image's copy, every skill by name in one folder, is the lock's too"
    (copy.vendored / "pptx" / "SKILL.md").write_text("Edited here.")
    (copy.vendored / "pdf" / "scripts" / "extra.py").write_text("print('mine')")
    (copy.vendored / "docx" / "scripts" / "comment.py").unlink()
    (copy.vendored / "xlsx" / "scripts" / "recalc.py").chmod(0o644)
    (copy.vendored / "theme-factory" / "escape").symlink_to("/etc")
    (copy.vendored / "mine").mkdir()
    (copy.root / SHADER_EDITS.name / "shader-video-editing" / "assets" / "studio" / "tools" / "render.py").write_text("print('mine')")
    (copy.root / SHADER_EDITS.name / "NOTES.md").write_text("Mine.")
    assert check(copy.root, copy.lock) == [
        "mine: a folder the lock does not list",
        "docx/scripts/comment.py: missing",
        "pdf/scripts/extra.py: not in the lock",
        "pptx/SKILL.md: differs from upstream's",
        "theme-factory/escape is a symbolic link; a vendored skill holds files alone",
        "xlsx/scripts/recalc.py: its executable bit differs from upstream's",
        "shader-video-editing/assets/studio/tools/render.py: differs from upstream's",
        "NOTES.md: a file the lock does not list",
    ]
    (flat / "pdf" / "SKILL.md").write_text("Edited in the image.")
    assert upstream_skills.main(image) == 1, "the image's build runs this check on its own copy and fails"
    assert upstream_skills.main(["--check"]) == 0, "the repository's own tree is untouched"


def test_the_sync_reproduces_the_vendored_tree_and_the_lock_from_upstreams_files(copy, tmp_path):
    repository = upstream_repository(tmp_path)
    before = json.loads(copy.lock.read_text())
    shutil.rmtree(copy.vendored)
    summary = sync(ANTHROPIC, str(repository), None, [], [], False, copy.root, copy.lock)
    after = json.loads(copy.lock.read_text())
    assert after["skills"] == before["skills"], "every file, hash, and executable bit as the lock had them"
    pinned = after["sources"][ANTHROPIC.name]
    assert pinned["notices"] == before["sources"][ANTHROPIC.name]["notices"] and check(copy.root, copy.lock) == []
    assert pinned["upstream_skills"] == sorted([*FROM[ANTHROPIC.name], "doc-coauthoring", "mcp-builder"])
    assert after["sources"][SHADER_EDITS.name] == before["sources"][SHADER_EDITS.name], "another source's pin is not this sync's"
    assert summary.changed == {} and summary.new_upstream == [], "both were upstream at the locked commit already"
    assert "Nothing Moody takes changed." in summary.markdown()


def test_the_sync_reports_each_changed_file_and_refuses_a_license_it_cannot_take(copy, tmp_path):
    repository = upstream_repository(tmp_path)
    sync(ANTHROPIC, str(repository), None, [], [], False, copy.root, copy.lock)
    (repository / "skills" / "pdf" / "FORMS.md").write_text("Forms, rewritten.")
    (repository / "skills" / "pdf" / "scripts" / "new_tool.py").write_text("print('new')")
    (repository / "skills" / "academy-guide").mkdir()
    (repository / "skills" / "academy-guide" / "SKILL.md").write_text("---\nname: academy-guide\n---\n")
    moved = commit(repository, "a change upstream")
    summary = sync(ANTHROPIC, str(repository), moved, [], [], False, copy.root, copy.lock)
    assert summary.changed == {"pdf": {"added": ["scripts/new_tool.py"], "removed": [], "changed": ["FORMS.md"]}}
    assert "New upstream skills, not taken: `academy-guide`" in summary.markdown()
    assert summary.new_upstream == ["academy-guide"] and summary.title().startswith(f"Moody: Anthropic skills to {moved[:12]} (pdf)")
    assert (copy.vendored / "pdf" / "FORMS.md").read_text() == "Forms, rewritten." and check(copy.root, copy.lock) == []

    with pytest.raises(SyncError, match="doc-coauthoring carries no LICENSE.txt"):
        sync(ANTHROPIC, str(repository), None, ["doc-coauthoring"], [], False, copy.root, copy.lock)
    (repository / "skills" / "pptx" / "LICENSE.txt").write_text("All rights reserved.")
    commit(repository, "a license that is not Apache-2.0")
    with pytest.raises(SyncError, match="pptx's LICENSE.txt at .* is not Apache-2.0's terms"):
        sync(ANTHROPIC, str(repository), None, [], [], True, copy.root, copy.lock)
    apache = (repository / "skills" / "pdf" / "LICENSE.txt").read_text()
    (repository / "skills" / "pptx" / "LICENSE.txt").write_text(apache.replace("[yyyy] [name of copyright owner]", "2027 Someone"))
    commit(repository, "the same terms, another copyright line")
    with pytest.raises(SyncError, match="pptx's LICENSE.txt changed"):
        sync(ANTHROPIC, str(repository), None, [], [], False, copy.root, copy.lock)
    assert check(copy.root, copy.lock) == [], "a refused sync writes nothing"
    accepted = sync(ANTHROPIC, str(repository), None, [], [], True, copy.root, copy.lock)
    assert accepted.licenses_changed == ["pptx"] and "**License text changed**" in accepted.markdown()

    shutil.rmtree(repository / "skills" / "theme-factory")
    commit(repository, "a taken skill removed upstream")
    with pytest.raises(SyncError, match="taken skills gone upstream at .*: theme-factory"):
        sync(ANTHROPIC, str(repository), None, [], [], False, copy.root, copy.lock)
    sync(ANTHROPIC, str(repository), None, [], ["theme-factory"], False, copy.root, copy.lock)
    assert not (copy.vendored / "theme-factory").exists() and "theme-factory" not in json.loads(copy.lock.read_text())["skills"]


def test_a_source_licensed_once_at_its_root_is_taken_with_that_license_and_without_what_it_leaves_out(copy, tmp_path):
    repository = shader_repository(tmp_path)
    before = json.loads(copy.lock.read_text())
    shutil.rmtree(copy.root / SHADER_EDITS.name)
    summary = sync(SHADER_EDITS, str(repository), None, [], [], False, copy.root, copy.lock)
    after = json.loads(copy.lock.read_text())
    assert after["skills"] == before["skills"] and check(copy.root, copy.lock) == []
    assert after["sources"][ANTHROPIC.name] == before["sources"][ANTHROPIC.name], "another source's pin is not this sync's"
    taken = copy.root / SHADER_EDITS.name / "shader-video-editing"
    assert (taken / "LICENSE").read_bytes() == (repository / "LICENSE").read_bytes(), "the license goes wherever the folder does"
    assert not list(taken.rglob("*.mp4")) and (taken / "assets" / "studio" / "originals" / "aurora.json").is_file()
    assert summary.changed == {} and "Not copied: `assets/studio/originals/*.mp4`." in summary.markdown()

    studio = repository / "skills" / "shader-video-editing" / "assets" / "studio"
    (studio / "shaders" / "aurora.glsl").write_text("// rewritten upstream")
    (studio / "originals" / "tide.mp4").write_bytes(b"more footage")
    moved = commit(repository, "an operator changed upstream")
    summary = sync(SHADER_EDITS, str(repository), moved, [], [], False, copy.root, copy.lock)
    assert summary.changed == {"shader-video-editing": {"added": [], "removed": [], "changed": ["assets/studio/shaders/aurora.glsl"]}}
    assert summary.title() == f"Moody: Shader Edit Skills to {moved[:12]} (shader-video-editing)"
    assert f"/compare/{after['sources'][SHADER_EDITS.name]['commit']}...{moved}" in summary.markdown()
    assert check(copy.root, copy.lock) == [] and not list(taken.rglob("*.mp4"))

    with pytest.raises(SyncError, match="pdf is already taken, from anthropic"):
        sync(SHADER_EDITS, str(repository), None, ["pdf"], [], False, copy.root, copy.lock)
    with pytest.raises(SyncError, match="shader-video-editing is not taken from anthropic"):
        sync(ANTHROPIC, str(upstream_repository(tmp_path)), None, [], ["shader-video-editing"], False, copy.root, copy.lock)
    mit = (repository / "LICENSE").read_text()
    (repository / "LICENSE").write_text(mit.replace("Permission is hereby granted, free of charge", "Permission is granted for a fee"))
    commit(repository, "a license that is not MIT")
    with pytest.raises(SyncError, match="shader-video-editing's LICENSE at .* is not MIT's terms"):
        sync(SHADER_EDITS, str(repository), None, [], [], True, copy.root, copy.lock)
    (repository / "LICENSE").write_text(mit.replace(mit.splitlines()[2], "Copyright (c) 2027 Someone Else"))
    commit(repository, "the same terms, another copyright line")
    with pytest.raises(SyncError, match="shader-video-editing's LICENSE changed"):
        sync(SHADER_EDITS, str(repository), None, [], [], False, copy.root, copy.lock)
    (repository / "LICENSE").unlink()
    commit(repository, "no license at all")
    with pytest.raises(SyncError, match="shader-video-editing carries no LICENSE at .*; only a skill under MIT is taken"):
        sync(SHADER_EDITS, str(repository), None, [], [], True, copy.root, copy.lock)
    assert check(copy.root, copy.lock) == [], "a refused sync writes nothing"


def test_the_sync_says_which_programs_and_packages_a_skills_recipes_call_now(copy, tmp_path):
    repository = upstream_repository(tmp_path)
    sync(ANTHROPIC, str(repository), None, [], [], False, copy.root, copy.lock)
    (repository / "skills" / "pdf" / "scripts" / "tables.py").write_text("import camelot\n")
    (repository / "skills" / "xlsx" / "requirements.txt").write_text("openpyxl>=3.1\n")
    (repository / "skills" / "docx" / "SKILL.md").write_text(
        (repository / "skills" / "docx" / "SKILL.md").read_text().replace("pandoc", "markitdown"))
    summary = sync(ANTHROPIC, str(repository), commit(repository, "new dependencies upstream"), [], [], False, copy.root, copy.lock)
    assert summary.dependencies == {
        "docx": {"added": ["program:markitdown"], "removed": ["program:pandoc"], "manifests": []},
        "pdf": {"added": ["python:camelot"], "removed": [], "manifests": []},
        "xlsx": {"added": [], "removed": [], "manifests": ["requirements.txt"]},
    }
    text = summary.markdown()
    assert "### Dependencies changed: the workspace image needs a look" in text
    for line in ("- `pdf`: added `python:camelot`", "- `docx`: removed `program:pandoc`", "- `xlsx`: manifest changed `requirements.txt`"):
        assert line in text
    unchanged = sync(ANTHROPIC, str(repository), None, [], [], False, copy.root, copy.lock)
    assert unchanged.dependencies == {} and "Dependencies changed" not in unchanged.markdown()


def test_every_taken_skill_loads_with_its_overlay_before_upstreams_text_unchanged():
    taken = {skill.name: skill for skill in read_upstream_skills(upstream_directory())}
    assert sorted(taken) == TAKEN
    for name, skill in taken.items():
        source = next(source for source, names in FROM.items() if name in names)
        _, upstream_body = front_matter((vendored(name) / "SKILL.md").read_text())
        assert skill.body.startswith(f"## In Moody\n\nBelow is {AUTHORS[source]} `{name}` skill"), name
        assert skill.body.endswith(upstream_body.strip()), (name, "upstream's text follows, as its authors wrote it")
        preface = skill.body[: -len(upstream_body.strip())]
        assert SKILL_DIR_TOKEN not in skill.body and "<!--" not in preface, name
        assert skill.upstream == SOURCES[source].repository and skill.directory == vendored(name)
        assert skill.description and skill.disciplines, name
    assert workspace_skill_directory("canvas-design") + "/canvas-fonts/" in taken["canvas-design"].body
    for name in ("pptx", "docx", "xlsx", "pdf", "web-artifacts-builder", "slack-gif-creator", "shader-video-editing"):
        assert workspace_skill_directory(name) in taken[name].body, f"{name} says where its scripts run"
    for name in TAKEN:
        assert "`artifact`" in taken[name].body or name not in ("frontend-design", "web-artifacts-builder", "algorithmic-art")
    document = skill_document(taken["pptx"])
    fields, body = front_matter(document)
    assert fields["name"] == "pptx" and json.loads(document.splitlines()[2][len("description: "):]) == taken["pptx"].description
    assert body.strip() == taken["pptx"].body


def test_what_the_shader_video_overlay_says_of_upstreams_tools_is_what_the_vendored_ones_do():
    """A sync that moves a flag, a default, or a file's name the overlay states fails here, so the overlay moves with it."""
    studio = vendored("shader-video-editing") / "assets" / "studio"
    overlay = " ".join((upstream_directory() / UPSTREAM_OVERLAYS / "shader-video-editing.md").read_text().split())
    render, verify, inspect = ((studio / "tools" / name).read_text() for name in ("render.py", "verify.py", "inspect_clip.py"))

    def argument(tool: str, flag: str) -> str:
        """The `add_argument` call that defines a flag of a tool."""
        return next(call for call in re.findall(r"add_argument\((.*?)\)(?:;|\n)", tool) if f'"{flag}"' in call)

    for flag in ("--frames", "--still", "--view", "--define", "--fps", "-o"):
        assert f"`{flag}" in overlay or f" {flag} " in overlay, flag
        assert argument(render, flag), f"render.py still takes {flag}"
    assert "default=24.0" in argument(render, "--fps") and "`render.py` assumes 24 frames a second" in overlay
    views = re.search(r"^VIEWS = (.+)$", render, re.MULTILINE).group(1)
    assert all(f'"{view}"' in views for view in ("matte", "wipe")) and "--view matte" in overlay and "`--view wipe`" in overlay
    assert '"originals"' in render and '"renders"' in render, "the clip an operator finds by its name, and where its render goes"
    assert "mkdir -p shader-studio/renders" in overlay, "render.py makes that folder only where no -o names the output"
    assert '{a.out}_{i:03d}.png' in render and "`<out>_<frame>.png`" in overlay
    assert "default=80" in argument(verify, "--frame") and "without `--frame` it reads frame 80" in overlay
    assert argument(inspect, "-o") and all(f'"{name}"' in inspect and f"`{name}`" in overlay for name in ("sheet.jpg", "grid.jpg"))
    prompts = [json.loads(path.read_text())["prompt"] for path in sorted((studio / "originals").glob("*.json"))]
    still = [prompt for prompt in prompts if prompt.startswith("Locked-off static tripod")]
    assert (len(still), len(prompts)) == (5, 6) and 'five of the six examples\' prompts open "Locked-off static tripod"' in overlay
    assert "CHROME=/opt/hyperframes/chrome/chrome" in overlay and 'os.environ.get("CHROME")' in render


def test_the_workspace_image_provides_every_program_and_package_a_taken_skills_recipes_call():
    for name in TAKEN:
        assert unprovided(vendored(name)) == [], (
            f"{name}'s recipes call these and the workspace image installs none of them: add each to "
            "addons/modal/skills (install.sh's packages, package.json) or studio/python.in, or say in its overlay that it is not there"
        )
    for dependency, name in NOT_INSTALLED.items():
        assert dependency in dependencies(vendored(name)), (dependency, "is still named")
        overlay = (upstream_directory() / UPSTREAM_OVERLAYS / f"{name}.md").read_text()
        assert dependency.split(":", 1)[1] in overlay, f"{name}'s overlay says {dependency} is not installed"


def test_a_program_or_package_a_sync_brings_that_the_image_lacks_fails_with_its_name(copy):
    pdf = copy.vendored / "pdf"
    assert unprovided(pdf) == []
    (pdf / "scripts" / "tables.py").write_text("import camelot\nimport subprocess\nsubprocess.run(['ghostscript', '-v'])\n")
    (pdf / "TABLES.md").write_text("Install it first:\n\n```bash\npip install tabula-py\nnpm install pdfmake\n```\n")
    assert unprovided(pdf) == ["npm:pdfmake", "program:ghostscript", "python:camelot", "python:tabula-py"]


def test_an_overlay_stands_for_exactly_the_skills_taken(copy):
    (copy.root / UPSTREAM_OVERLAYS / "pdf.md").unlink()
    with pytest.raises(ValueError, match="every skill taken from upstream has one overlay"):
        read_upstream_skills(copy.root)
    (copy.root / UPSTREAM_OVERLAYS / "pdf.md").write_text("---\ndisciplines: all\n---\nIn Moody.")
    with pytest.raises(ValueError, match="the overlay of pdf gives no description"):
        read_upstream_skills(copy.root)
    (copy.root / UPSTREAM_OVERLAYS / "pdf.md").write_text("---\ndescription: PDFs.\ndisciplines: all\n---\nIn Moody.")
    (copy.root / UPSTREAM_OVERLAYS / "skill-creator.md").write_text("---\ndescription: Skills.\n---\n")
    with pytest.raises(ValueError, match="overlaid .*skill-creator"):
        read_upstream_skills(copy.root)


def test_a_moody_skill_and_a_skill_taken_from_upstream_cannot_share_a_name(copy, tmp_path, monkeypatch):
    own = tmp_path / "skills"
    shutil.copytree(skills_directory(), own)
    monkeypatch.setattr(definitions, "skills_directory", lambda: own)
    monkeypatch.setattr(definitions, "upstream_directory", lambda: copy.root)
    assert [skill.name for skill in deployed_skills()] == sorted([*(s.name for s in read_skills(own)), *TAKEN])
    (own / "pdf").mkdir()
    (own / "pdf" / "SKILL.md").write_text("---\nname: pdf\ndescription: Moody's own PDFs.\n---\nPDFs.")
    with pytest.raises(ValueError, match="share a name: pdf"):
        deployed_skills()


def test_the_taken_skills_are_offered_by_their_overlays_disciplines_within_the_description_budget():
    skills = deployed_skills()
    own = read_skills(skills_directory())
    for discipline in CATALOG.disciplines:
        offered = skills_for(skills, CATALOG, discipline)
        taken = [skill for skill in offered if skill.upstream]
        expected = [name for name in TAKEN if discipline in NARROW.get(name, {discipline})]
        assert [skill.name for skill in taken] == expected, discipline
        assert [skill.name for skill in offered if not skill.upstream] == [s.name for s in skills_for(own, CATALOG, discipline)], (
            discipline, "Moody's own skills are offered as before")
        listed = sum(len(" ".join(skill.description.split())) for skill in taken)
        assert listed <= UPSTREAM_LISTING_CHARACTERS, (discipline, listed)
    for skill in skills:
        if skill.upstream:
            assert len(" ".join(skill.description.split())) <= DESCRIPTION_CHARACTERS, skill.name
            for forcing in ("before your first reply", "at the start of every project"):
                assert forcing not in skill.description, (skill.name, forcing)


def test_no_taken_skill_is_named_after_an_app_so_operators_and_opening_cards_are_as_before():
    skills, own = deployed_skills(), read_skills(skills_directory())
    assert not {skill.name for skill in skills if skill.upstream} & set(CATALOG.apps), "an app's skill is its operator's"
    assert operators(agents_directory(), CATALOG, skills) == operators(agents_directory(), CATALOG, own)
    for name, discipline in CATALOG.disciplines.items():
        offered, before = skills_for(skills, CATALOG, name), skills_for(own, CATALOG, name)
        derived = operators(agents_directory(), CATALOG, own)
        assert agents_for([], derived, offered, CATALOG, name) == agents_for([], derived, before, CATALOG, name), name
        opening = discipline.get("opening_skill")
        if opening:
            skill = next(skill for skill in offered if skill.name == opening)
            assert not skill.upstream and all(opening_card(skill, kind) for kind in discipline["formats"]), name


def test_a_turn_copies_a_taken_skill_with_its_overlay_and_without_the_files_only_its_scripts_use(tmp_path):
    canvas = next(skill for skill in deployed_skills() if skill.name == "canvas-design")
    with Workspace(str(tmp_path), "project") as workspace:
        workspace.offer([canvas])
        copied = workspace.skills / "canvas-design"
        assert (copied / "SKILL.md").read_text() == skill_document(canvas)
        assert (copied / "LICENSE.txt").read_bytes() == (canvas.directory / "LICENSE.txt").read_bytes()
        assert not list(copied.rglob("*.ttf")) and list(canvas.directory.rglob("*.ttf")), "the fonts stay in the workspace's"
        sizes = {path: path.stat().st_size for path in copied.rglob("*") if path.is_file()}
        assert sum(sizes.values()) < 200_000 < sum(p.stat().st_size for p in canvas.directory.rglob("*") if p.is_file())
    pptx = next(skill for skill in deployed_skills() if skill.name == "pptx")
    every = [path.relative_to(pptx.directory) for path in pptx.directory.rglob("*") if path.is_file()]
    kept = [path for path in every if not any(path.match(pattern) for pattern in SCRIPT_FILES)]
    assert any(path.suffix == ".xsd" for path in every) and all(path.suffix != ".xsd" for path in kept)
    assert Path("scripts/office/validate.py") in kept, "the scripts the text names are still there to read"
    assert listing(pptx.directory)["hash"] == json.loads((upstream_directory() / UPSTREAM_LOCK).read_text())["skills"]["pptx"]["hash"]


@pytest.mark.parametrize("loop", [CLAUDE_SDK, MOODY])
def test_both_loops_list_a_taken_skill_by_its_overlay_and_open_it_with_the_overlay_first(moody, loop):
    canvas = next(skill for skill in deployed_skills() if skill.name == "canvas-design")
    moody.agent.skills.append(canvas)
    on(moody, loop)
    design = new_project(moody.client, name="Poster", discipline="design", format="Poster")
    opening = use("skill", skill="canvas-design")
    stand_in = moody.model if loop == CLAUDE_SDK else moody.provider
    stand_in.script(reply(opening), reply(say("Done.")))
    message(moody.client, design["id"], "Make an art poster")
    if loop == CLAUDE_SDK:
        assert "canvas-design" in stand_in.options[-1].skills
        opened = tool_results(stand_in.requests[-1])[opening["id"]]["content"]
    else:
        listing_tool = next(tool for tool in stand_in.requests[0].tools if tool.name == "Skill")
        assert f"- canvas-design: {' '.join(canvas.description.split())}" in listing_tool.description
        opened = text_of(answered(stand_in.requests[-1])[opening["id"]])
    preface = opened.index("## In Moody")
    assert preface < opened.index("These are instructions for creating design philosophies")
    assert workspace_skill_directory("canvas-design") in opened and SKILL_DIR_TOKEN not in opened
