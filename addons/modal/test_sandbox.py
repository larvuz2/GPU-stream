# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""`sandbox.py`'s choices that need no Modal machine.

Which of Epic's editor downloads an Unreal image unpacks, and where the
workspace image finds the skills Moody takes from upstream and puts them:
the folder the control plane tells the agent their scripts are in.
"""

from __future__ import annotations

import importlib.util
import re
from pathlib import Path
from types import SimpleNamespace

import pytest

spec = importlib.util.spec_from_file_location("sandbox", Path(__file__).with_name("sandbox.py"))
sandbox = importlib.util.module_from_spec(spec)
spec.loader.exec_module(sandbox)


class Folder:
    """The Volume, as far as `unreal_editor_archive` lists its editor folder."""

    def __init__(self, names: list[str]) -> None:
        self.names = names

    def listdir(self, path: str) -> list[SimpleNamespace]:
        return [SimpleNamespace(path=f"{path}/{name}") for name in self.names]


def newest(monkeypatch: pytest.MonkeyPatch, *names: str) -> str | None:
    """The archive an Unreal image would be built from, with `names` in the Volume's editor folder."""
    monkeypatch.setattr(sandbox.modal.Volume, "from_name", lambda *_, **__: Folder(list(names)))
    return sandbox.unreal_editor_archive()


def test_a_release_outranks_every_preview_of_its_version(monkeypatch: pytest.MonkeyPatch) -> None:
    assert newest(monkeypatch, "Linux_Unreal_Engine_5.9.0_preview-2.zip", "Linux_Unreal_Engine_5.9.0.zip") == "Linux_Unreal_Engine_5.9.0.zip"
    assert newest(monkeypatch, "Linux_Unreal_Engine_5.9.0.zip", "Linux_Unreal_Engine_5.9.0-RC3.zip") == "Linux_Unreal_Engine_5.9.0.zip"


def test_previews_of_one_version_order_by_their_number(monkeypatch: pytest.MonkeyPatch) -> None:
    assert newest(monkeypatch, "Linux_Unreal_Engine_5.9.0_preview-2.zip", "Linux_Unreal_Engine_5.9.0_preview-1.zip") == (
        "Linux_Unreal_Engine_5.9.0_preview-2.zip"
    )


def test_a_later_version_outranks_an_earlier_release_and_its_previews(monkeypatch: pytest.MonkeyPatch) -> None:
    kept = ["Linux_Unreal_Engine_5.9.0_preview-2.zip", "Linux_Unreal_Engine_5.9.0.zip"]
    assert newest(monkeypatch, *kept, "Linux_Unreal_Engine_5.9.1.zip") == "Linux_Unreal_Engine_5.9.1.zip"
    assert newest(monkeypatch, *kept, "Linux_Unreal_Engine_5.10.0_preview-1.zip") == "Linux_Unreal_Engine_5.10.0_preview-1.zip"


def test_only_epics_downloads_count_and_an_empty_folder_has_none(monkeypatch: pytest.MonkeyPatch) -> None:
    assert newest(monkeypatch, "notes.txt", "Linux_Unreal_Engine_5.9.0.zip.part") is None


def test_the_workspace_image_puts_the_skills_from_upstream_where_the_agent_is_told_they_are() -> None:
    definitions = (Path(__file__).parents[2] / "moody" / "control" / "definitions.py").read_text()
    assert re.search(r'^WORKSPACE_SKILLS = "(.+)"$', definitions, re.MULTILINE).group(1) == sandbox.SKILLS_ROOT


def test_a_checkout_gives_the_workspace_image_the_vendored_skills_their_lock_and_the_tool_that_checks_them() -> None:
    tree, checker = sandbox.upstream_skills()
    repository = Path(__file__).resolve().parents[2]
    assert tree == repository / "moody" / "skills-upstream" and checker == repository / "moody" / "control" / "upstream_skills.py"
    assert (tree / "lock.json").is_file() and (tree / "anthropic" / "pptx" / "SKILL.md").is_file()


def test_the_control_planes_layout_gives_the_same_when_no_checkout_is_beside_it(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    launcher = tmp_path / "root" / "launcher"
    launcher.mkdir(parents=True)
    monkeypatch.setattr(sandbox, "HERE", launcher)
    with pytest.raises(FileNotFoundError, match="no moody/skills-upstream"):
        sandbox.upstream_skills()
    (tmp_path / "root" / "skills-upstream").mkdir()
    (tmp_path / "root" / "skills-upstream" / "lock.json").write_text("{}")
    (tmp_path / "root" / "upstream_skills.py").write_text("")
    assert sandbox.upstream_skills() == (tmp_path / "root" / "skills-upstream", tmp_path / "root" / "upstream_skills.py")
