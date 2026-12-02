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


def registered(name: str, kind: str, *references: str, mentions: str = "") -> bytes:
    """Bytes shaped like a package that also carries its asset registry data: its own asset's name, then that asset's class."""
    tags = fetch.fstring(b"Skeleton") + fetch.fstring(mentions.encode()) if mentions else b""
    data = bytes(8) + (1).to_bytes(4, "little") + fetch.fstring(name.encode()) + fetch.fstring(kind.encode()) + tags
    return asset(*references, size=100) + data


@pytest.fixture()
def island(tmp_path: Path) -> Path:
    """A remote whose `art` branch has a World Partition map with its actors, a character, and what plays rather than shows."""
    remote, work = tmp_path / "remote.git", tmp_path / "work"
    subprocess.run(["git", "init", "--bare", "-q", "-b", "main", str(remote)], check=True)
    subprocess.run(["git", "init", "-q", "-b", "main", str(work)], check=True)
    for setting in (("user.email", "t@x.test"), ("user.name", "T")):
        git(work, "config", *setting)
    (work / "Game.uproject").write_text("{}")
    git(work, "add", "-A")
    git(work, "commit", "-q", "-m", "main")
    git(work, "checkout", "-q", "-b", "art")
    files = {
        "Maps/L_Isle.umap": registered("L_Isle", "/Script/Engine.World", "/Game/Props/BP_Door", "/Game/Chars/SK_Capy"),
        "__ExternalActors__/Maps/L_Isle/0/AB/K1X.uasset": asset("/Game/Props/SM_Rock"),
        "__ExternalObjects__/Maps/L_Isle/0/CD/Q7Z.uasset": asset(),
        "Props/SM_Rock.uasset": registered("SM_Rock", "/Script/Engine.StaticMesh"),
        "Props/BP_Door.uasset": registered("BP_Door", "/Script/Engine.Blueprint", "/Game/Props/SM_DoorOnly"),
        "Props/SM_DoorOnly.uasset": registered("SM_DoorOnly", "/Script/Engine.StaticMesh"),
        "Chars/SK_Capy.uasset": registered("SK_Capy", "/Script/Engine.SkeletalMesh", "/Game/Chars/SKEL_Capy", "/Game/Audio/S_Squeak", "/Game/Chars/T_Odd"),
        "Chars/SKEL_Capy.uasset": registered("SKEL_Capy", "/Script/Engine.Skeleton", "/Game/Anims/A_Run", mentions="/Script/Engine.AnimSequence"),
        "Chars/T_Odd.uasset": asset(),
        "Anims/A_Run.uasset": registered("A_Run", "/Script/Engine.AnimSequence"),
        "Audio/S_Squeak.uasset": registered("/Game/Audio/S_Squeak.S_Squeak", "/Script/Engine.SoundWave"),
        "Audio/S_Squeak.ubulk": b"squeak" * 100,
    }
    for name, blob in files.items():
        (work / "Content" / name).parent.mkdir(parents=True, exist_ok=True)
        (work / "Content" / name).write_bytes(blob)
    git(work, "add", "-A")
    git(work, "commit", "-q", "-m", "art")
    git(work, "remote", "add", "origin", str(remote))
    git(work, "push", "-q", "origin", "main", "art")
    clone = tmp_path / "project"
    subprocess.run(["git", "clone", "-q", "-b", "main", str(remote), str(clone)], check=True, capture_output=True)
    return clone


def test_a_map_looked_at_comes_with_its_actors_and_what_shows_and_leaves_out_what_plays(island: Path) -> None:
    done = fetch.fetch(island, "/Game/Maps/L_Isle", "art", look=True)
    assert sorted(done.written) == [
        "Chars/SKEL_Capy.uasset", "Chars/SK_Capy.uasset", "Chars/T_Odd.uasset", "Maps/L_Isle.umap", "Props/SM_Rock.uasset",
        "__ExternalActors__/Maps/L_Isle/0/AB/K1X.uasset", "__ExternalObjects__/Maps/L_Isle/0/CD/Q7Z.uasset",
    ], "the actors' folders come with the map; a skeleton that mentions an animation and a package of no readable class are kept"
    assert done.left_out == {
        "Blueprint": ["/Game/Props/BP_Door"], "Sound": ["/Game/Audio/S_Squeak"], "Animation sequence": ["/Game/Anims/A_Run"],
    }, "left out by its own class, and what it references not followed"
    assert done.report()["left_out"]["Sound"] == {"count": 1, "first": ["/Game/Audio/S_Squeak"]}
    whole = fetch.fetch(island, "/Game/Maps/L_Isle", "art", overwrite=True)
    assert "Props/SM_DoorOnly.uasset" in whole.written and whole.left_out == {}, "without --look everything referenced comes"


def test_the_root_asked_for_is_fetched_whatever_its_class(island: Path) -> None:
    done = fetch.fetch(island, "/Game/Props/BP_Door", "art", look=True)
    assert sorted(done.written) == ["Props/BP_Door.uasset", "Props/SM_DoorOnly.uasset"] and done.left_out == {}


def test_a_package_class_is_its_own_assets_and_unknown_where_it_cannot_be_read() -> None:
    skeleton = registered("SKEL_A", "/Script/Engine.Skeleton", mentions="/Script/Engine.AnimSequence")
    assert fetch.own_class(skeleton, "/Game/X/SKEL_A") == "/Script/Engine.Skeleton"
    assert fetch.own_class(registered("Other", "/Script/Engine.Blueprint"), "/Game/X/SKEL_A") == "", "another asset's class is not this one's"
    assert fetch.own_class(asset("/Game/X/Y"), "/Game/X/Y") == ""


def test_each_round_says_how_far_the_walk_is(team: Path, capsys: pytest.CaptureFixture[str]) -> None:
    fetch.fetch(team, "/Game/Chars/Hero/SK_Hero", "art")
    rounds = [line for line in capsys.readouterr().err.splitlines() if line.startswith("fetch: round ")]
    assert len(rounds) == 3 and "1 packages" in rounds[0] and "0 packages" not in rounds[-1], "the hero, its material, the texture"


def test_the_time_limit_stops_the_walk_cleanly_keeping_what_it_wrote(team: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    reading = fetch.Branch.read

    def first_round_only(self: fetch.Branch, paths: list) -> dict:
        contents = reading(self, paths)
        self.deadline = 0.0
        return contents

    monkeypatch.setattr(fetch.Branch, "read", first_round_only)
    done = fetch.fetch(team, "/Game/Chars/Hero/SK_Hero", "art", seconds=30)
    assert done.written == ["Chars/Hero/SK_Hero.uasset"] and (team / "Content" / "Chars" / "Hero" / "SK_Hero.uasset").exists()
    assert "limit" in done.stopped and done.remaining == ["/Game/Chars/Hero/M_Hero", "/Game/Shared/MF_Fade"]
    assert done.report()["not_fetched_yet"]["count"] == 2


def test_a_round_stops_at_the_limit_after_a_batch_and_a_second_run_goes_further_without_downloading_again(
    team: Path, tmp_path: Path, monkeypatch: pytest.MonkeyPatch,
) -> None:
    monkeypatch.setattr(fetch, "LFS_BATCH", 1)
    monkeypatch.setattr(fetch, "MOST_PACKAGES", 2)
    first = fetch.fetch(team, "/Game/Chars/Hero/SK_Hero", "art")
    assert first.written == ["Chars/Hero/SK_Hero.uasset", "Chars/Hero/M_Hero.uasset"], "the round stopped after its first batch"
    assert "2 packages" in first.stopped and first.remaining == ["/Game/Shared/MF_Fade", "/Game/Textures/T_Hero_D"]
    second = fetch.fetch(team, "/Game/Chars/Hero/SK_Hero", "art")
    assert second.written == ["Textures/T_Hero_D.uasset", "Textures/T_Hero_D.ubulk"] and second.stopped == "", "what is kept is not counted"
    git(team, "config", "lfs.url", f"file://{tmp_path}/gone.git")
    third = fetch.fetch(team, "/Game/Chars/Hero/SK_Hero", "art")
    assert third.written == [] and third.stopped == "", "what the clone's LFS store has is not downloaded again"


def test_a_package_look_left_out_is_not_also_said_to_be_not_fetched_yet(island: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    reading = fetch.Branch.read
    calls = {"count": 0}

    def out_of_time_after_the_second_rounds_headers(self: fetch.Branch, paths: list) -> dict:
        calls["count"] += 1
        if calls["count"] == 4:
            raise fetch.OutOfTime("cat-file blob")
        return reading(self, paths)

    monkeypatch.setattr(fetch.Branch, "read", out_of_time_after_the_second_rounds_headers)
    done = fetch.fetch(island, "/Game/Maps/L_Isle", "art", look=True)
    assert done.left_out == {"Blueprint": ["/Game/Props/BP_Door"]} and "limit" in done.stopped
    assert "/Game/Chars/SK_Capy" in done.remaining and "/Game/Props/BP_Door" not in done.remaining


def lives(pid: int) -> bool:
    """Whether a process runs, a zombie being one that has ended."""
    try:
        return Path(f"/proc/{pid}/stat").read_text().rsplit(")", 1)[1].split()[0] != "Z"
    except OSError:
        return False


def test_a_git_command_at_the_time_limit_is_ended_with_everything_it_started(team: Path, tmp_path: Path) -> None:
    child = tmp_path / "child"
    with pytest.raises(fetch.OutOfTime):
        fetch.git(team, "-c", f"alias.slow=!sleep 60 & echo $! > {child}; wait", "slow", deadline=fetch.time.monotonic() + 1)
    pid = int(child.read_text())
    gone = fetch.time.monotonic() + 2
    while lives(pid) and fetch.time.monotonic() < gone:
        fetch.time.sleep(0.05)
    assert not lives(pid), "no child of git runs on"


def test_a_fetch_that_fails_is_reported_rather_than_a_stale_branch_read(team: Path) -> None:
    git(team, "remote", "set-url", "origin", str(team.parent / "gone.git"))
    with pytest.raises(fetch.FetchError, match="could not fetch art from origin"):
        fetch.fetch(team, "/Game/Chars/Hero/SK_Hero", "art")


def test_a_name_that_is_no_package_is_a_lookup_that_finds_nothing(team: Path) -> None:
    source = fetch.Branch(team, "art", deadline=fetch.time.monotonic() + 30)
    assert source.files_of("/Game/Engine/Nothing") == []
    assert [path.name for path in source.files_of("/Game/Textures")] == ["T_Hero_D.uasset", "T_Hero_D.ubulk"]
