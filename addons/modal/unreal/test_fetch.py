# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""`fetch.py`: an asset of another branch comes in with what it references, its LFS objects fetched, nothing else."""

from __future__ import annotations

import importlib.util
import shutil
import subprocess
import sys
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location("fetch", Path(__file__).with_name("fetch.py"))
fetch = importlib.util.module_from_spec(spec)
sys.modules["fetch"] = fetch
spec.loader.exec_module(fetch)

pytestmark = pytest.mark.skipif(shutil.which("git-lfs") is None, reason="needs git-lfs")


def git(where: Path, *arguments: str) -> str:
    return subprocess.run(["git", "-C", str(where), *arguments], check=True, capture_output=True, text=True).stdout


def asset(*references: str, size: int = 2000) -> bytes:
    """Bytes shaped like a package: a name table holding the references, then padding."""
    names = b"\0".join(name.encode() for name in references)
    return b"\xc1\x83\x2a\x9e" + names + b"\0/Script/Engine\0" + bytes(size)


@pytest.fixture()
def team(tmp_path: Path) -> Path:
    """A remote whose `art` branch has a hero, its material, and what the material uses, in LFS; main has a shared function of its own."""
    remote, work = tmp_path / "remote.git", tmp_path / "work"
    subprocess.run(["git", "init", "--bare", "-q", "-b", "main", str(remote)], check=True)
    subprocess.run(["git", "init", "-q", "-b", "main", str(work)], check=True)
    for setting in (("user.email", "t@x.test"), ("user.name", "T"), ("lfs.url", f"file://{remote}")):
        git(work, "config", *setting)
    git(work, "lfs", "install", "--local")
    (work / ".gitattributes").write_text("*.uasset filter=lfs diff=lfs merge=lfs -text\n*.ubulk filter=lfs diff=lfs merge=lfs -text\n")
    (work / "Game.uproject").write_text("{}")
    (work / "Content" / "Shared").mkdir(parents=True)
    (work / "Content" / "Shared" / "MF_Fade.uasset").write_bytes(asset(size=10))
    git(work, "add", "-A")
    git(work, "commit", "-q", "-m", "main")
    git(work, "checkout", "-q", "-b", "art")
    chars = work / "Content" / "Chars" / "Hero"
    chars.mkdir(parents=True)
    (chars / "SK_Hero.uasset").write_bytes(asset("/Game/Chars/Hero/M_Hero", "/Game/Shared/MF_Fade", "/Game/Gone/T_Old"))
    (chars / "M_Hero.uasset").write_bytes(asset("/Game/Textures/T_Hero_D.T_Hero_D"))
    (work / "Content" / "Textures").mkdir()
    (work / "Content" / "Textures" / "T_Hero_D.uasset").write_bytes(asset())
    (work / "Content" / "Textures" / "T_Hero_D.ubulk").write_bytes(b"pixels" * 5000)
    (work / "Content" / "Other").mkdir()
    (work / "Content" / "Other" / "Unrelated.uasset").write_bytes(asset())
    (work / "Content" / "Shared" / "MF_Fade.uasset").write_bytes(asset(size=20))
    git(work, "add", "-A")
    git(work, "commit", "-q", "-m", "art")
    git(work, "remote", "add", "origin", str(remote))
    git(work, "push", "-q", "origin", "main", "art")
    clone = tmp_path / "project"
    subprocess.run(["git", "clone", "-q", "-b", "main", str(remote), str(clone)], check=True, capture_output=True)
    git(clone, "config", "lfs.url", f"file://{remote}")
    return clone


def test_an_asset_comes_in_with_what_it_references_and_nothing_else(team: Path, tmp_path: Path) -> None:
    before = git(team, "status", "--porcelain")
    done = fetch.fetch(team, "/Game/Chars/Hero/SK_Hero.SK_Hero", "art")
    assert sorted(done.written) == [
        "Chars/Hero/M_Hero.uasset", "Chars/Hero/SK_Hero.uasset", "Textures/T_Hero_D.uasset", "Textures/T_Hero_D.ubulk",
    ], "the hero, its material, the material's texture with its bulk data"
    assert done.kept == ["Shared/MF_Fade.uasset"], "the project's own copy is not overwritten"
    assert done.missing == ["/Game/Gone/T_Old"]
    texture = (team / "Content" / "Textures" / "T_Hero_D.ubulk").read_bytes()
    assert texture == b"pixels" * 5000, "the LFS object itself, not its pointer"
    assert not (team / "Content" / "Other").exists()
    assert git(team, "rev-parse", "--abbrev-ref", "HEAD").strip() == "main" and before == "", "the person's branch is as it was"
    assert done.packages == 4 and done.report()["files_written"] == 4


def test_a_folder_comes_in_whole_and_overwrite_replaces_the_projects_copy(team: Path) -> None:
    done = fetch.fetch(team, "/Game/Shared", "art", overwrite=True)
    assert done.written == ["Shared/MF_Fade.uasset"] and done.kept == []
    assert len((team / "Content" / "Shared" / "MF_Fade.uasset").read_bytes()) == len(asset(size=20))


def test_what_is_not_there_is_refused_with_why(team: Path, tmp_path: Path) -> None:
    with pytest.raises(fetch.FetchError, match="no branch nope"):
        fetch.fetch(team, "/Game/Chars/Hero/SK_Hero", "nope")
    with pytest.raises(fetch.FetchError, match="art has no /Game/Chars/Nobody"):
        fetch.fetch(team, "/Game/Chars/Nobody", "art")
    with pytest.raises(fetch.FetchError, match="not under /Game"):
        fetch.fetch(team, "/Engine/BasicShapes/Plane", "art")
    plain = tmp_path / "plain"
    plain.mkdir()
    with pytest.raises(fetch.FetchError, match="not in a Git repository"):
        fetch.fetch(plain, "/Game/X", "art")


def test_references_are_read_from_ascii_and_utf16_names() -> None:
    header = b"\0/Game/A/B.B_C\0/Script/Engine\0" + "/Game/Ä/C".encode("utf-16-le") + b"\0\0/Game\0"
    assert fetch.references(header) == {"/Game/A/B", "/Game/Ä/C"}
