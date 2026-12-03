# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Tests of `projects.py`, the session's `selkies-modal-unreal-projects`, run as the session runs it.

Each test builds a workspace with a cloned-looking repository in a temporary
folder, commits it with Git, and reads what the command prints. Run with
`pytest addons/modal/unreal`.
"""

from __future__ import annotations

import importlib.util
import json
import os
import subprocess
import types
import sys
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parent / "projects.py"
POINTER = "version https://git-lfs.github.com/spec/v1\noid sha256:{}\nsize 2048\n".format("0" * 64)


def run(folder: Path, *flags: str) -> list[dict]:
    """What `selkies-modal-unreal-projects [FLAGS] FOLDER` prints, parsed."""
    done = subprocess.run([sys.executable, "-I", str(SCRIPT), *flags, str(folder)], capture_output=True, text=True, check=True)
    return json.loads(done.stdout)


def write(path: Path, content: str | dict) -> None:
    """Write a file, making its folders, with a dict as JSON."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(content, indent="\t") if isinstance(content, dict) else content)


def git(folder: Path, *arguments: str) -> None:
    """Run Git in `folder` as an author with a name, so commits work on any machine."""
    subprocess.run(
        ["git", "-c", "user.name=Test", "-c", "user.email=test@example.com", *arguments],
        cwd=folder,
        check=True,
        capture_output=True,
    )


@pytest.fixture
def workspace(tmp_path: Path) -> Path:
    """A workspace with one game repository cloned into `projects`, as the GitHub client clones it.

    The game is a C++ project saved with 5.4 that enables an engine plugin and
    a Fab plugin, disables one, and has two plugins of its own: one with source,
    one shipped as binaries only. Its assets are Git LFS files, one fetched and
    one still a pointer. Beside it are the folders the search must not enter.
    """
    repository = tmp_path / "projects" / "Capyverse"
    game = repository / "Game"
    write(repository / ".gitattributes", "*.uasset filter=lfs diff=lfs merge=lfs -text\n")
    write(
        game / "CapyverseOdyssey.uproject",
        "﻿"
        + json.dumps(
            {
                "FileVersion": 3,
                "EngineAssociation": "5.4",
                "Modules": [{"Name": "CapyverseOdyssey", "Type": "Runtime", "LoadingPhase": "Default"}],
                "Plugins": [
                    {"Name": "ModelingToolsEditorMode", "Enabled": True},
                    {"Name": "FabThing", "Enabled": True, "MarketplaceURL": "com.epicgames.launcher://ue/Fab/x"},
                    {"Name": "OpenXR", "Enabled": False},
                ],
            }
        ),
    )
    write(game / "Plugins" / "Rope" / "Rope.uplugin", {"FileVersion": 3})
    write(game / "Plugins" / "Rope" / "Source" / "Rope" / "Rope.Build.cs", "// module\n")
    write(game / "Plugins" / "Vendor" / "Prebuilt" / "Prebuilt.uplugin", {"FileVersion": 3})
    write(game / "Plugins" / "Vendor" / "Prebuilt" / "Binaries" / "Linux" / "lib.so", "binary")
    write(game / "Plugins" / "Off" / "Off.uplugin", {"FileVersion": 3, "EnabledByDefault": False})
    write(game / "Content" / "Hero.uasset", "x" * 4096)
    write(game / "Content" / "Rock.uasset", POINTER)
    write(game / "Source" / "CapyverseOdyssey" / "CapyverseOdyssey.Build.cs", "// module\n")
    git(repository, "init", "-q", "-b", "main")
    git(repository, "remote", "add", "origin", "https://someone:secret-token@github.com/studio/capyverse.git")
    git(repository, "add", "-A")
    git(repository, "commit", "-q", "-m", "game")
    # What a search must skip: regenerated folders and hidden ones, which hold stray project files
    write(game / "Intermediate" / "Stale" / "Stale.uproject", {"EngineAssociation": "5.0"})
    write(game / "Saved" / "Big.bin", "y" * 100_000)
    write(tmp_path / ".home" / "Hidden" / "Hidden.uproject", {"EngineAssociation": "5.0"})
    return tmp_path


def test_describes_the_project_the_walk_finds(workspace: Path) -> None:
    projects = run(workspace)
    assert [project["name"] for project in projects] == ["CapyverseOdyssey"]
    assert projects[0]["path"].endswith("projects/Capyverse/Game/CapyverseOdyssey.uproject")


def test_reports_the_engine_the_project_was_saved_with(workspace: Path) -> None:
    project = run(workspace)[0]
    assert project["engine_association"] == "5.4"
    assert project["engine_version"] == "5.4"
    assert [module["name"] for module in project["modules"]] == ["CapyverseOdyssey"]


def test_lists_enabled_plugins_with_where_their_source_is(workspace: Path) -> None:
    plugins = {plugin["name"]: plugin for plugin in run(workspace)[0]["plugins"]}
    assert set(plugins) == {"ModelingToolsEditorMode", "FabThing", "Rope", "Prebuilt"}
    assert plugins["Rope"]["in_repository"] and plugins["Rope"]["source_in_repository"]
    assert plugins["Prebuilt"]["in_repository"] and not plugins["Prebuilt"]["source_in_repository"]
    assert not plugins["ModelingToolsEditorMode"]["in_repository"]
    assert plugins["FabThing"]["marketplace"] and not plugins["ModelingToolsEditorMode"]["marketplace"]


def test_tells_fetched_lfs_files_from_pointers(workspace: Path) -> None:
    repository = run(workspace)[0]["repository"]
    assert repository["lfs"] == {"uses_lfs": True, "files": 2, "fetched": 1, "not_fetched": 1}
    assert repository["branch"] == "main"


def test_reads_a_workspace_mounted_elsewhere_by_the_path_it_was_given(workspace: Path) -> None:
    # A session's workspace is a link to the Volume's mount point, which Git names the repository by
    link = workspace.parent / f"{workspace.name}-mounted"
    link.symlink_to(workspace)
    project = run(link)[0]
    assert project["repository"]["root"].startswith(str(link))
    assert project["repository"]["lfs"]["files"] == 2


def test_keeps_credentials_out_of_the_remote(workspace: Path) -> None:
    remote = run(workspace)[0]["repository"]["remote"]
    assert remote == "https://github.com/studio/capyverse.git"


def test_counts_the_checkout_but_not_regenerated_folders(workspace: Path) -> None:
    project = run(workspace)[0]
    assert 4096 < project["size_bytes"] < 100_000


def test_lists_a_project_whose_descriptor_is_broken(tmp_path: Path) -> None:
    write(tmp_path / "Broken" / "Broken.uproject", "{ not json")
    project = run(tmp_path)[0]
    assert project["name"] == "Broken" and "error" in project
    assert project["engine_version"] is None and project["repository"] is None


def test_lfs_content_is_told_from_a_pointer_by_size_without_reading_the_asset(workspace: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    spec = importlib.util.spec_from_file_location("projects_under_test", SCRIPT)
    projects = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(projects)
    opened: list[str] = []

    def watched(path: object, *arguments: object, **keywords: object) -> object:
        opened.append(Path(str(path)).name)
        return open(path, *arguments, **keywords)

    monkeypatch.setattr(projects, "open", watched, raising=False)
    game = workspace / "projects" / "Capyverse" / "Game"
    lfs = projects.lfs_state(game.parent, game)
    assert lfs == {"uses_lfs": True, "files": 2, "fetched": 1, "not_fetched": 1}
    assert "Hero.uasset" not in opened and "Rock.uasset" in opened, "only a file small enough to be a pointer is read"


def test_quick_leaves_out_what_needs_every_file_and_keeps_what_the_descriptors_say(workspace: Path) -> None:
    project = run(workspace, "--quick")[0]
    assert project["size_bytes"] is None and project["size"] is None and project["repository"]["lfs"] is None
    assert project["engine_version"] == "5.4" and project["modules"][0]["name"] == "CapyverseOdyssey"
    assert project["repository"]["branch"] == "main" and any(plugin["name"] == "Rope" for plugin in project["plugins"])


def load(name: str, path: Path) -> types.ModuleType:
    """A fresh copy of one of the session's Python files, imported as `name`."""
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.fixture
def lister(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> types.ModuleType:
    """`projects.py` in this process, its lock beside the test's workspace and its files old enough to store at once.

    Its `calls` lists each Git command and each walk of a folder's files it
    makes, and `warmed` each folder it started the full lister for.
    """
    module = load("projects_in_process", SCRIPT)
    monkeypatch.setattr(module, "FRESH_SECONDS", 0)
    monkeypatch.setattr(module.project_index, "LOCKS", tmp_path / "locks")
    module.calls, module.warmed = [], []
    git, walk = module.git, module.walk_files
    monkeypatch.setattr(module, "git", lambda *arguments, **options: module.calls.append("git") or git(*arguments, **options))
    monkeypatch.setattr(module, "walk_files", lambda folder: module.calls.append("walk") or walk(folder))
    monkeypatch.setattr(module, "warm_ahead", module.warmed.append)
    return module


def stored_description(workspace: Path) -> dict | None:
    """What the index stored for the game's project."""
    index = json.loads((workspace / ".moody" / "projects.json").read_text())
    return next(entry for entry in index["projects"] if entry["app"] == "unreal").get("described")


def test_a_second_ask_runs_no_git_and_walks_no_files_when_nothing_changed(workspace: Path, lister: types.ModuleType) -> None:
    first = lister.projects(workspace)
    assert "git" in lister.calls and "walk" in lister.calls
    lister.calls.clear()
    assert lister.projects(workspace) == first
    assert lister.projects(workspace, quick=True)[0]["engine_version"] == "5.4"
    assert lister.calls == [], "the stored description is served"


def change(game: Path, what: str) -> None:
    """Change one thing the fingerprint reads, as Git or the developer would."""
    dot = game.parent / ".git"
    if what == "index":
        os.utime(dot / "index", ns=(2_000_000_000, 2_000_000_000))
    elif what == "HEAD":
        (dot / "HEAD").write_text("ref: refs/heads/feature\n")
    elif what == "uproject":
        descriptor = game / "CapyverseOdyssey.uproject"
        descriptor.write_text(descriptor.read_text(encoding="utf-8-sig").replace('"5.4"', '"5.5"'))
    else:
        write(game / "Plugins" / "Added" / "Added.uplugin", {"FileVersion": 3})


@pytest.mark.parametrize("what", ["index", "HEAD", "uproject", "Plugins"])
def test_a_change_the_fingerprint_reads_describes_the_project_anew(workspace: Path, lister: types.ModuleType, what: str) -> None:
    lister.projects(workspace)
    lister.calls.clear()
    change(workspace / "projects" / "Capyverse" / "Game", what)
    project = lister.projects(workspace)[0]
    assert "git" in lister.calls and "walk" in lister.calls
    if what == "uproject":
        assert project["engine_version"] == "5.5"
    if what == "Plugins":
        assert any(plugin["name"] == "Added" for plugin in project["plugins"])


def test_quick_prints_nulls_for_size_and_lfs_even_when_the_full_description_is_stored(workspace: Path, lister: types.ModuleType) -> None:
    assert lister.projects(workspace)[0]["repository"]["lfs"]["files"] == 2
    assert stored_description(workspace)["full"]
    project = lister.projects(workspace, quick=True)[0]
    assert project["size_bytes"] is None and project["size"] is None and project["repository"]["lfs"] is None


def test_a_project_outside_a_repository_has_its_size_measured_on_each_full_ask(tmp_path: Path, lister: types.ModuleType) -> None:
    template = tmp_path / "Templates" / "Third"
    write(template / "Third.uproject", {"EngineAssociation": "5.4"})
    write(template / "Content" / "Map.umap", "m" * 1000)
    first = lister.projects(tmp_path)[0]["size_bytes"]
    write(template / "Content" / "More.uasset", "a" * 5000)
    lister.calls.clear()
    project = lister.projects(tmp_path)[0]
    assert project["size_bytes"] == first + 5000 and project["repository"] is None
    assert lister.calls == ["walk"], "only the size is measured; what the descriptor says is served"
    assert not stored_description(tmp_path)["full"] and stored_description(tmp_path)["description"]["size_bytes"] is None


def test_a_fingerprint_of_files_changed_within_the_fresh_window_is_not_stored(
    workspace: Path, lister: types.ModuleType, monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(lister, "FRESH_SECONDS", 3600)
    lister.projects(workspace)
    assert stored_description(workspace) is None
    lister.calls.clear()
    lister.projects(workspace)
    assert "git" in lister.calls


def test_a_quick_ask_warms_ahead_only_where_the_full_description_is_not_stored(workspace: Path, lister: types.ModuleType) -> None:
    lister.projects(workspace, quick=True)
    assert lister.warmed == [workspace]
    lister.projects(workspace, warm=True)
    lister.calls.clear()
    lister.projects(workspace, quick=True)
    assert lister.warmed == [workspace] and lister.calls == [], "warmed once, then served"


@pytest.mark.parametrize("outcome", ["wrote files", "failed"])
def test_after_a_fetch_the_project_is_described_anew_whatever_index_another_machine_puts_back(
    workspace: Path, lister: types.ModuleType, monkeypatch: pytest.MonkeyPatch, outcome: str
) -> None:
    lister.projects(workspace)
    index = workspace / ".moody" / "projects.json"
    before = index.read_text()
    game = workspace / "projects" / "Capyverse" / "Game"

    def fake_fetch(*arguments: object) -> types.SimpleNamespace:
        if outcome == "failed":
            raise RuntimeError("the branch could not be read")
        return types.SimpleNamespace(written=["Chars/Hero.uasset"], report=lambda: {"files_written": 1})

    fetch = types.ModuleType("fetch")
    fetch.FETCH_SECONDS, fetch.FetchError, fetch.fetch = 60.0, RuntimeError, fake_fetch
    monkeypatch.setitem(sys.modules, "fetch", fetch)
    monkeypatch.setenv("SELKIES_MODAL_WORKSPACE", str(workspace))
    unreal_tool = load("unreal_tool_in_process", SCRIPT.with_name("unreal_tool.py"))
    monkeypatch.setattr(unreal_tool, "tool", lambda name, **arguments: {"project_dir": str(game)} if name == "project_dir" else {})
    if outcome == "failed":
        with pytest.raises(SystemExit):
            unreal_tool.fetched("/Game/Chars/Hero", "art", False, False, None)
    else:
        unreal_tool.fetched("/Game/Chars/Hero", "art", False, False, None)
    index.write_text(before)
    lister.calls.clear()
    lister.projects(workspace)
    assert "git" in lister.calls, "the description from before the fetch is not served"


def test_a_submodule_checked_out_later_describes_the_project_anew(workspace: Path, lister: types.ModuleType) -> None:
    repository = workspace / "projects" / "Capyverse"
    upstream = workspace / ".upstream" / "Rig"
    write(upstream / "Rig.uplugin", {"FileVersion": 3})
    git(upstream, "init", "-q", "-b", "main")
    git(upstream, "add", "-A")
    git(upstream, "commit", "-q", "-m", "rig")
    git(repository, "-c", "protocol.file.allow=always", "submodule", "add", "-q", str(upstream), "Game/Plugins/Rig")
    git(repository, "commit", "-q", "-m", "rig")
    git(repository, "submodule", "deinit", "-q", "-f", "Game/Plugins/Rig")
    git(repository, "submodule", "init", "-q")
    assert lister.projects(workspace)[0]["repository"]["submodules"] == [{"path": "Game/Plugins/Rig", "checked_out": False}]
    git(repository, "-c", "protocol.file.allow=always", "submodule", "update", "-q")
    project = lister.projects(workspace)[0]
    assert project["repository"]["submodules"] == [{"path": "Game/Plugins/Rig", "checked_out": True}]
    assert any(plugin["name"] == "Rig" for plugin in project["plugins"])


@pytest.mark.parametrize("command", ["ls-files", "--show-cdup"])
def test_a_description_git_did_not_answer_for_is_not_stored(
    workspace: Path, lister: types.ModuleType, monkeypatch: pytest.MonkeyPatch, command: str
) -> None:
    answer = subprocess.run

    def run(arguments: list[str], **options: object) -> subprocess.CompletedProcess:
        if command == "ls-files" and command in arguments:
            raise subprocess.TimeoutExpired(arguments, 120)
        if command in arguments:
            return subprocess.CompletedProcess(arguments, 128, b"", b"")
        return answer(arguments, **options)

    monkeypatch.setattr(subprocess, "run", run)
    lister.projects(workspace)
    assert stored_description(workspace) is None
    monkeypatch.setattr(subprocess, "run", answer)
    assert lister.projects(workspace)[0]["repository"]["lfs"]["files"] == 2


@pytest.mark.parametrize(
    "spoil",
    [
        lambda described: "x",
        lambda described: {**described, "description": "x"},
        lambda described: {**described, "description": {**described["description"], "path": "/etc/hostname"}},
        lambda described: {**described, "description": {"path": described["description"]["path"]}},
    ],
)
def test_what_the_index_stored_in_another_shape_or_for_another_path_is_not_served(workspace: Path, lister: types.ModuleType, spoil) -> None:
    first = lister.projects(workspace)
    index = workspace / ".moody" / "projects.json"
    held = json.loads(index.read_text())
    entry = next(entry for entry in held["projects"] if entry["app"] == "unreal")
    entry["described"] = spoil(entry["described"])
    index.write_text(json.dumps(held))
    assert lister.projects(workspace, quick=True)[0]["path"] == first[0]["path"]
    index.write_text(json.dumps(held))
    lister.calls.clear()
    assert lister.projects(workspace) == first and "git" in lister.calls
