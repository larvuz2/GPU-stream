# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Copying one Volume to another (`storage_move.py`): what a copy keeps, what a second run does, and what is refused.

Two folders stand in for the two mounted Volumes, and `run` does a `copy` step
as the command's containers do: it compares, claims, clears, makes the
folders, and copies the batches.
"""

from __future__ import annotations

import os
import stat
from pathlib import Path

import pytest

import storage_move as move
from volume_walk import walk

DATED = 1_700_000_000_123_456_789


@pytest.fixture
def sides(tmp_path: Path) -> tuple[Path, Path]:
    """A Volume with a project in it, and an empty one."""
    source, target = tmp_path / "from", tmp_path / "to"
    project = source / "users" / "ann" / "projects" / "game"
    (project / "empty").mkdir(parents=True)
    target.mkdir()
    (project / "map.umap").write_bytes(bytes(range(256)) * 40)
    (project / "nothing").touch()
    (project / "\u65e5\u672c one.txt").write_text("words")
    (project / "run.sh").write_text("#!/bin/sh\n")
    (project / "run.sh").chmod(0o755)
    (project / "locked").write_text("read only")
    (project / "locked").chmod(0o444)
    (project / "latest").symlink_to("map.umap")
    (project / "broken").symlink_to("no/such/file")
    for path, facts in walk(str(source))[0]:
        if stat.S_ISREG(facts.st_mode):
            os.utime(source / path, ns=(DATED, DATED))
    return source, target


def run(source: Path, target: Path, only: str = "") -> move.Comparison:
    """One `copy` step; the comparison after it."""
    found = move.compare(str(source), str(target), only)
    assert not found.unread
    assert move.claim(str(target), "moody") is None
    assert move.remove_all(str(target), found.remove) == []
    assert move.make_folders(str(source), str(target), found.folders) == []
    for batch in move.batches(found.copy):
        for path, _ in batch:
            move.copy_one(str(source / path), str(target / path))
    return move.compare(str(source), str(target), only)


def test_a_copy_keeps_every_file_link_folder_mode_and_date(sides):
    source, target = sides
    after = run(source, target)
    assert after.alike and after.source == after.target
    assert after.source == {"files": 5, "folders": 5, "links": 2, "bytes": 10240 + 5 + 10 + 9}
    game = target / "users" / "ann" / "projects" / "game"
    assert os.readlink(game / "broken") == "no/such/file"
    assert stat.S_IMODE((game / "run.sh").stat().st_mode) == 0o755
    assert (game / "map.umap").stat().st_mtime_ns == DATED
    assert all(move.reads_alike(str(source / path), str(target / path)) for path, _ in after.same)
    assert len(after.same) == 5


def test_a_second_run_copies_only_what_changed_and_clears_what_was_deleted(sides):
    source, target = sides
    run(source, target)
    game = source / "users" / "ann" / "projects" / "game"
    (game / "map.umap").write_bytes(b"saved again")
    (game / "new.txt").write_text("new")
    (game / "run.sh").unlink()
    (game / "latest").unlink()
    (game / "latest").symlink_to("new.txt")
    (game / "nothing").unlink()
    (game / "nothing").mkdir()
    (game / "nothing" / "inside").touch()
    (game / "empty").rmdir()
    (game / "empty").write_text("a file now")
    found = move.compare(str(source), str(target))
    at = "users/ann/projects/game/"
    assert [path.removeprefix(at) for path, _ in found.copy] == ["empty", "latest", "map.umap", "new.txt", "nothing/inside"]
    assert [path.removeprefix(at) for path in found.remove] == ["empty", "nothing", "run.sh"]
    assert found.folders == [at + "nothing"]
    assert run(source, target).alike


def test_a_mode_that_changed_is_a_difference(sides):
    source, target = sides
    run(source, target)
    (source / "users" / "ann").chmod(0o700)
    (source / "users" / "ann" / "projects" / "game" / "locked").chmod(0o600)
    found = move.compare(str(source), str(target))
    assert found.folders == ["users/ann"]
    assert [path for path, _ in found.copy] == ["users/ann/projects/game/locked"]
    assert run(source, target).alike


def test_a_copy_cut_off_before_its_end_is_copied_again(sides, monkeypatch):
    source, target = sides
    at = "users/ann/projects/game/map.umap"
    (target / at).parent.mkdir(parents=True)

    def cut(*_: object, **__: object) -> None:
        raise OSError("the container ended")

    with monkeypatch.context() as patched:
        patched.setattr(move.os, "utime", cut)
        with pytest.raises(OSError, match="container ended"):
            move.copy_one(str(source / at), str(target / at))
    assert (target / at).stat().st_size == (source / at).stat().st_size
    assert at in [path for path, _ in move.compare(str(source), str(target)).copy]


def test_a_file_written_to_while_it_is_copied_differs_from_its_copy(sides, monkeypatch):
    source, target = sides
    run(source, target)
    at = "users/ann/projects/game/map.umap"
    read = move.read_exactly

    def read_then_saved(handle: int, length: int, start: int) -> bytes:
        block = read(handle, length, start)
        os.utime(source / at, ns=(DATED + 5, DATED + 5))
        return block

    monkeypatch.setattr(move, "read_exactly", read_then_saved)
    move.copy_one(str(source / at), str(target / at))
    assert [path for path, _ in move.compare(str(source), str(target)).copy] == [at]


def test_a_large_file_is_copied_and_compared_in_pieces(tmp_path, monkeypatch):
    for name, size in (("LARGE", 1000), ("PIECE", 777), ("BLOCK", 100)):
        monkeypatch.setattr(move, name, size)
    source, target = tmp_path / "one", tmp_path / "two"
    source.write_bytes(os.urandom(100_003))
    assert sum(length for _, length in move.pieces(100_003)) == 100_003
    move.copy_one(str(source), str(target))
    assert target.read_bytes() == source.read_bytes()
    assert move.reads_alike(str(source), str(target))
    with open(target, "r+b") as changed:
        changed.seek(77_777)
        byte = changed.read(1)
        changed.seek(77_777)
        changed.write(bytes([byte[0] ^ 1]))
    assert not move.reads_alike(str(source), str(target))


def test_one_changed_byte_shows_though_size_and_date_agree(sides):
    source, target = sides
    run(source, target)
    at = "users/ann/projects/game/map.umap"
    (target / at).write_bytes(b"\1" + (source / at).read_bytes()[1:])
    os.utime(target / at, ns=(DATED, DATED))
    assert move.compare(str(source), str(target)).alike
    assert not move.reads_alike(str(source / at), str(target / at))


def test_a_run_kept_to_one_folder_leaves_the_rest_of_the_copy_alone(sides):
    source, target = sides
    (source / "users" / "ben").mkdir()
    (source / "users" / "ben" / "film.mp4").write_text("film")
    only = "users/ann/projects/game"
    assert run(source, target, only).alike
    assert not (target / "users" / "ben").exists()
    assert run(source, target).alike
    (source / "users" / "ben" / "film.mp4").unlink()
    assert run(source, target, only).alike
    assert (target / "users" / "ben" / "film.mp4").exists()


def test_only_an_empty_volume_or_this_ones_copy_is_written_to(tmp_path):
    empty, other = tmp_path / "empty", tmp_path / "other"
    empty.mkdir()
    other.mkdir()
    (other / "someone").write_text("else's")
    assert "not marked" in move.claim(str(other), "moody")
    assert [path.name for path in other.iterdir()] == ["someone"]
    assert move.claim(str(empty), "moody") is None
    assert move.claim(str(empty), "moody") is None
    assert "copy of moody" in move.claim(str(empty), "moody-v1")


def test_a_folder_that_cannot_be_read_is_told_apart_from_an_empty_one(sides, monkeypatch):
    source, target = sides
    run(source, target)
    scan = os.scandir

    def refused(path: str) -> object:
        if str(path).startswith(str(source)) and str(path).endswith("game"):
            raise PermissionError(13, "scripted")
        return scan(path)

    monkeypatch.setattr(os, "scandir", refused)
    found = move.compare(str(source), str(target))
    assert found.unread == ["users/ann/projects/game"]
    assert found.remove and not found.alike


def test_batches_are_cut_by_count_and_by_size():
    files = [(f"{n:05}", 1) for n in range(2500)] + [("big", move.BATCH_BYTES * 3), ("z", 5)]
    cut = move.batches(files)
    assert [len(batch) for batch in cut] == [1000, 1000, 500, 1, 1]
    assert [one for batch in cut for one in batch] == files


@pytest.mark.parametrize("named", ["", "selkies-workspace"])
def test_a_run_without_another_volume_to_copy_to_starts_nothing(monkeypatch, named):
    monkeypatch.setattr(move, "TARGET", named)
    monkeypatch.setattr(move, "look", lambda only: pytest.fail("a container was started"))
    with pytest.raises(SystemExit, match="MOODY_MOVE_TO"):
        move.main.info.raw_f("copy", "")


def test_nothing_is_copied_or_cleared_where_something_could_not_be_read(monkeypatch):
    found = move.Comparison({}, {}, [], [("a", 1)], [], ["b"], ["c"])
    monkeypatch.setattr(move, "TARGET", "another")
    monkeypatch.setattr(move, "look", lambda only: found)
    with pytest.raises(SystemExit, match="Nothing was changed"):
        move.main.info.raw_f("copy", "")
