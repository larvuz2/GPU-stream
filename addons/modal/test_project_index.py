# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Tests of `project_index.py`, the session's `selkies-modal-projects`, run as the session runs it.

Each test builds a workspace in a temporary folder and reads what the command
prints and the file it keeps. Run with `pytest addons/modal`.
"""

from __future__ import annotations

import importlib.util
import json
import os
import subprocess
from pathlib import Path

import pytest

SCRIPT = Path(__file__).resolve().parent / "project_index.py"
spec = importlib.util.spec_from_file_location("project_index_under_test", SCRIPT)
project_index = importlib.util.module_from_spec(spec)
spec.loader.exec_module(project_index)


def run(folder: Path, *flags: str) -> list[dict]:
    """What `selkies-modal-projects [FLAGS] FOLDER` prints, parsed; run by its path, so it has to be executable."""
    done = subprocess.run([str(SCRIPT), *flags, str(folder)], capture_output=True, text=True, check=True)
    return json.loads(done.stdout)


def write(path: Path, content: str = "x") -> Path:
    """Write a file, making its folders."""
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(content)
    return path


def stored(folder: Path) -> dict:
    """The index file the command keeps in `folder`."""
    return json.loads((folder / ".moody" / "projects.json").read_text())


@pytest.fixture
def workspace(tmp_path: Path) -> Path:
    """A workspace holding several apps' files, an Unreal project with stray project files inside it, and the folders a walk skips."""
    write(tmp_path / "projects" / "a" / "shot.blend")
    write(tmp_path / "projects" / "a" / "shot.blend1")
    write(tmp_path / "projects" / "a" / "comp" / "Main.NK", "set cut_paste_input [stack 0]\n")
    write(tmp_path / "projects" / "b" / "cut.fcproj")
    write(tmp_path / "projects" / "b" / "poster.PSD")
    write(tmp_path / "projects" / "b" / "plan.dxf")
    write(tmp_path / "projects" / "game" / "Game.uproject", "{}")
    write(tmp_path / "projects" / "game" / "Content" / "Inner" / "Inner.uproject", "{}")
    write(tmp_path / "projects" / "game" / "Content" / "ref.blend")
    write(tmp_path / "projects" / "game" / "Intermediate" / "Stale.uproject", "{}")
    write(tmp_path / ".home" / "hidden.blend")
    write(tmp_path / "node_modules" / "pkg" / "x.psd")
    return tmp_path


def test_one_walk_finds_every_apps_files_and_nothing_under_an_unreal_project_or_a_skipped_folder(workspace: Path) -> None:
    found = run(workspace)
    assert sorted(found, key=lambda entry: Path(entry["path"])) == found
    assert {(entry["app"], Path(entry["path"]).relative_to(workspace).as_posix()) for entry in found} == {
        ("blender", "projects/a/shot.blend"),
        ("nuke", "projects/a/comp/Main.NK"),
        ("cadcraft", "projects/b/plan.dxf"),
        ("photocraft", "projects/b/poster.PSD"),
        ("filmcraft", "projects/b/cut.fcproj"),
        ("unreal", "projects/game/Game.uproject"),
    }
    nuke = next(entry for entry in found if entry["app"] == "nuke")
    assert nuke["name"] == "Main" and nuke["folder"] == str(workspace / "projects" / "a" / "comp")
    assert nuke["size_bytes"] == len("set cut_paste_input [stack 0]\n") and isinstance(nuke["modified"], int)
    assert [entry["app"] for entry in run(workspace, "--app", "photocraft")] == ["photocraft"]


def test_the_file_is_written_and_not_rewritten_when_nothing_changed(workspace: Path) -> None:
    run(workspace)
    index = workspace / ".moody" / "projects.json"
    assert stored(workspace)["version"] == 1 and len(stored(workspace)["projects"]) == 6
    os.utime(index, ns=(1_000_000_000, 1_000_000_000))
    run(workspace)
    assert index.stat().st_mtime_ns == 1_000_000_000, "an unchanged list is not written again"
    write(workspace / "projects" / "c" / "mix.scraft")
    run(workspace)
    assert any(entry["app"] == "soundcraft" for entry in stored(workspace)["projects"])


def test_a_path_that_is_gone_is_dropped_and_one_only_the_file_names_is_never_listed(workspace: Path) -> None:
    run(workspace)
    (workspace / "projects" / "a" / "shot.blend").unlink()
    index = stored(workspace)
    index["projects"].append({"app": "blender", "path": str(workspace / "elsewhere" / "planted.blend"), "name": "planted"})
    (workspace / ".moody" / "projects.json").write_text(json.dumps(index))
    paths = {entry["path"] for entry in run(workspace)}
    assert not any(path.endswith(("shot.blend", "planted.blend")) for path in paths)
    assert not any(entry["path"].endswith(("shot.blend", "planted.blend")) for entry in stored(workspace)["projects"])


def test_an_unreadable_file_reads_as_empty_and_is_replaced(workspace: Path) -> None:
    write(workspace / ".moody" / "projects.json", "{ not json")
    assert len(run(workspace)) == 6
    assert len(stored(workspace)["projects"]) == 6


def test_what_a_describer_stored_is_kept_for_a_path_still_found_and_never_printed(workspace: Path) -> None:
    run(workspace)
    index = stored(workspace)
    for entry in index["projects"]:
        entry["described"] = {"by": entry["name"]}
    (workspace / ".moody" / "projects.json").write_text(json.dumps(index))
    write(workspace / "projects" / "c" / "drawing.dwg")
    assert all("described" not in entry for entry in run(workspace))
    kept = {entry["name"]: entry.get("described") for entry in stored(workspace)["projects"]}
    assert kept["Game"] == {"by": "Game"} and kept["drawing"] is None


def test_an_ask_while_another_holds_the_lock_answers_without_storing(workspace: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setattr(project_index, "LOCKS", workspace.parent / f"{workspace.name}-locks")
    with project_index.locked(workspace, wait=True) as held:
        assert held
        with project_index.locked(workspace, wait=False) as second:
            assert not second, "a second writer does not get the lock while it is held"
        assert project_index.main([str(workspace)]) == 0
    assert not (workspace / ".moody" / "projects.json").exists()
