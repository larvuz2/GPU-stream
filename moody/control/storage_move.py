# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Copy one Modal Volume to another and prove that every file arrived, as an operator's Modal app of its own.

    modal volume create --version 2 selkies-workspace-v2
    MOODY_MOVE_TO=selkies-workspace-v2 modal run moody/control/storage_move.py --step copy

It is how the workspace Volume, a version 1 Volume with room for 500,000
files, is moved to a version 2 one, which has no such limit and which Modal
does not turn the first into. The Volume copied from is `MOODY_MOVE_FROM`
(`selkies-workspace` unless set) and is mounted read-only in every function
here, so nothing this does can change it. Three steps, each of which may run
any number of times and picks up where the last left off:

- `compare` lists both Volumes and says what differs, changing nothing.
- `copy` makes the second like the first: it copies what is missing or
  differs, removes what the first no longer has, then compares again. The
  first run copies everything while Moody works on, and a run while Moody is
  paused copies only what changed since.
- `verify` compares, then reads every file on both and compares their bytes.
  A copy that reads differently though its size and date agree is dated back
  to 1970, so the next `copy` does it again.

Each ends with status 1 while anything differs. `--only` keeps any of them to
one folder, for a rehearsal.

A file is the same when its size, its modification time to the nanosecond, its
mode, and its owner are (`Entry`); a copy is given its date last, so one cut
off halfway never passes for whole. A folder is the same when its mode and
owner are, its date being whenever something in it last changed. Links are
copied as links. The second Volume is `copy`'s to remove files from, so it must
be empty the first time, when it is marked with the name of the one it is a
copy of (`MARK`); any other is refused. That also refuses a run that got the
two the wrong way round, and one after the two have traded names.

The work is split into batches (`batches`) over `COPIERS` containers, each
copying many small files at once and a large one in pieces, since a Volume
gives one reader a fraction of what it gives many. A folder of the first
Volume that cannot be read stops `copy` before it changes anything, for
everything below it would pass for deleted.
"""

from __future__ import annotations

import contextlib
import os
import shutil
import stat
import sys
import time
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from typing import Any, Callable, Iterable, NamedTuple

import modal

from volume_walk import walk

SOURCE = os.environ.get("MOODY_MOVE_FROM", "selkies-workspace").strip()
TARGET = os.environ.get("MOODY_MOVE_TO", "").strip()
FROM_ROOT, TO_ROOT = "/from", "/to"
# The file at the top of a copy that says which Volume it is a copy of
MARK = ".storage-move"
FILE, FOLDER, LINK = "file", "folder", "link"
# The most files and bytes one batch holds; a file larger than that is a batch of its own
BATCH_FILES, BATCH_BYTES = 1000, 4 << 30
# How many containers work at once, how many files each copies at once, and how a large file is cut into pieces
COPIERS = 8
LANES = 48
LARGE = 256 << 20
PIECE, PIECE_LANES = 64 << 20, 16
BLOCK = 8 << 20
# How many paths of each kind of difference are printed
SHOWN = 20


class Entry(NamedTuple):
    """What makes two entries of one path the same: the kind, and what of it a copy keeps."""

    kind: str
    mode: int
    owner: tuple[int, int]
    size: int = 0
    dated: int = 0
    leads_to: str = ""


class Comparison(NamedTuple):
    """Two Volumes side by side: what each holds, and what has to happen for the second to be like the first.

    `same` is the files that look alike, with their sizes, for `verify` to
    read; `copy` is the files and links that are missing or differ, with
    theirs; `folders` is the folders to make or set right; and `remove` is
    what the first does not have, or has as another kind.
    """

    source: dict[str, int]
    target: dict[str, int]
    same: list[tuple[str, int]]
    copy: list[tuple[str, int]]
    folders: list[str]
    remove: list[str]
    unread: list[str]

    @property
    def alike(self) -> bool:
        """Whether nothing differs and nothing was left unread."""
        return not (self.copy or self.folders or self.remove or self.unread)


def entry(path: str, facts: os.stat_result) -> Entry:
    """An entry as it is compared, from its `lstat`.

    Raises:
        ValueError: It is neither a file, a folder, nor a link, which a Volume does not hold.
    """
    mode, owner = stat.S_IMODE(facts.st_mode), (facts.st_uid, facts.st_gid)
    if stat.S_ISREG(facts.st_mode):
        return Entry(FILE, mode, owner, facts.st_size, facts.st_mtime_ns)
    if stat.S_ISDIR(facts.st_mode):
        return Entry(FOLDER, mode, owner)
    if stat.S_ISLNK(facts.st_mode):
        # A link's own mode means nothing on Linux, and a Volume says root owns it whoever made it
        return Entry(LINK, 0, (0, 0), leads_to=os.readlink(path))
    raise ValueError(f"{path} is neither a file, a folder, nor a link")


def listed(root: str, only: str) -> tuple[dict[str, Entry], list[str]]:
    """Every entry of a Volume but the copy's mark, and what could not be read."""
    found, unread = walk(root, only)
    entries = {}
    for path, facts in found:
        if path == MARK:
            continue
        try:
            entries[path] = entry(os.path.join(root, path), facts)
        except FileNotFoundError:
            continue
    return entries, unread


def totals(entries: dict[str, Entry]) -> dict[str, int]:
    """How many of each kind a Volume holds, and the bytes of its files."""
    counts = Counter(one.kind for one in entries.values())
    return {"files": counts[FILE], "folders": counts[FOLDER], "links": counts[LINK], "bytes": sum(one.size for one in entries.values())}


def compare(source_root: str, target_root: str, only: str = "") -> Comparison:
    """List both sides at once and work out what differs."""
    with ThreadPoolExecutor(2) as both:
        (source, unread), (target, unread_copy) = both.map(lambda root: listed(root, only), (source_root, target_root))
    same, copy, folders = [], [], []
    for path, one in source.items():
        if target.get(path) == one:
            if one.kind == FILE:
                same.append((path, one.size))
        elif one.kind == FOLDER:
            folders.append(path)
        else:
            copy.append((path, one.size))
    remove = [path for path, one in target.items() if path not in source or source[path].kind != one.kind]
    # The folders above the one a run is kept to, which a walk below it does not meet
    above = [str(parent) for parent in Path(only, "x").parents if str(parent) != "."] if only else []
    missing = [path for path in above if not os.path.isdir(os.path.join(target_root, path))]
    return Comparison(
        totals(source), totals(target), sorted(same), sorted(copy), sorted([*folders, *missing]), sorted(remove), unread + unread_copy
    )


def batches(files: Iterable[tuple[str, int]]) -> list[list[tuple[str, int]]]:
    """Files in the order given, cut where a batch would pass its count or its bytes."""
    cut: list[list[tuple[str, int]]] = []
    held = 0
    for path, size in files:
        if not cut or len(cut[-1]) >= BATCH_FILES or held + size > BATCH_BYTES:
            cut.append([])
            held = 0
        cut[-1].append((path, size))
        held += size
    return cut


def pieces(size: int) -> list[tuple[int, int]]:
    """Where each piece of a file starts and how long it is; an empty file has one, of nothing."""
    return [(start, min(PIECE, size - start)) for start in range(0, max(size, 1), PIECE)]


def read_exactly(handle: int, length: int, start: int) -> bytes:
    """`length` bytes of an open file from `start`, however many reads it takes.

    Raises:
        OSError: The file ends before that.
    """
    parts = []
    while length:
        part = os.pread(handle, length, start)
        if not part:
            raise OSError("the file is shorter than it was")
        parts.append(part)
        start, length = start + len(part), length - len(part)
    return b"".join(parts)


def over_pieces(work: Callable[[int, int], bool], size: int) -> bool:
    """Whether `work` is true of every piece of a file, a large file's several at once."""
    if size <= LARGE:
        return all(work(start, length) for start, length in pieces(size))
    with ThreadPoolExecutor(PIECE_LANES) as lanes:
        return all(lanes.map(lambda piece: work(*piece), pieces(size)))


def copy_one(source: str, target: str) -> None:
    """Copy one file or link, its date last, in place of whatever file or link stands there.

    The date is the one the source had before its first byte was read, so a
    file written to meanwhile differs from its copy and is copied again.
    """
    facts = os.lstat(source)
    # Removed rather than written over, which a copy of a read-only file refuses to anyone but root
    with contextlib.suppress(FileNotFoundError):
        os.unlink(target)
    if stat.S_ISLNK(facts.st_mode):
        os.symlink(os.readlink(source), target)
        return
    into = os.open(target, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    try:
        out_of = os.open(source, os.O_RDONLY)
        try:

            def piece(start: int, length: int) -> bool:
                for at in range(start, start + length, BLOCK):
                    block = memoryview(read_exactly(out_of, min(BLOCK, start + length - at), at))
                    while block:
                        written = os.pwrite(into, block, at)
                        at, block = at + written, block[written:]
                return True

            over_pieces(piece, facts.st_size)
        finally:
            os.close(out_of)
        os.fchown(into, facts.st_uid, facts.st_gid)
        os.fchmod(into, stat.S_IMODE(facts.st_mode))
    finally:
        os.close(into)
    os.utime(target, ns=(facts.st_atime_ns, facts.st_mtime_ns))


def reads_alike(source: str, target: str) -> bool:
    """Whether two files hold the same bytes."""
    size = os.stat(source).st_size
    if os.stat(target).st_size != size:
        return False
    one, other = os.open(source, os.O_RDONLY), os.open(target, os.O_RDONLY)
    try:

        def piece(start: int, length: int) -> bool:
            return all(
                read_exactly(one, take, at) == read_exactly(other, take, at)
                for at in range(start, start + length, BLOCK)
                for take in (min(BLOCK, start + length - at),)
            )

        return over_pieces(piece, size)
    finally:
        os.close(one)
        os.close(other)


def each(work: Callable[[str], str | None], paths: Iterable[str]) -> list[tuple[str, str]]:
    """Do something to many paths at once; each that went wrong, with what was said of it.

    A path that is gone is not wrong: its source was deleted since it was
    listed, and the comparison that follows says what that leaves.
    """

    def one(path: str) -> tuple[str, str] | None:
        try:
            said = work(path)
        except FileNotFoundError:
            return None
        except OSError as failed:
            said = failed.strerror or str(failed)
        return (path, said) if said else None

    with ThreadPoolExecutor(LANES) as lanes:
        return [wrong for wrong in lanes.map(one, paths) if wrong]


def make_folders(source_root: str, target_root: str, paths: list[str]) -> list[tuple[str, str]]:
    """Make folders, or set right the ones that are there, each level once the one above it stands."""

    def make(path: str) -> None:
        facts, made = os.stat(os.path.join(source_root, path)), os.path.join(target_root, path)
        os.makedirs(made, exist_ok=True)
        os.chown(made, facts.st_uid, facts.st_gid)
        os.chmod(made, stat.S_IMODE(facts.st_mode))

    levels: dict[int, list[str]] = {}
    for path in paths:
        levels.setdefault(path.count("/"), []).append(path)
    return [wrong for depth in sorted(levels) for wrong in each(make, levels[depth])]


def remove_all(target_root: str, paths: list[str]) -> list[tuple[str, str]]:
    """Remove files, links, and whole folders from the copy; of a folder and what it holds, the folder alone is asked for."""
    asked = set(paths)
    tops = [path for path in paths if not any(str(parent) in asked for parent in Path(path).parents)]

    def remove(path: str) -> None:
        full = os.path.join(target_root, path)
        if os.path.isdir(full) and not os.path.islink(full):
            shutil.rmtree(full)
        else:
            os.unlink(full)

    return each(remove, tops)


def claim(target_root: str, source_name: str) -> str | None:
    """Mark an empty Volume as the copy of another, or say why this one may not be written to."""
    mark = Path(target_root, MARK)
    if mark.exists():
        said = mark.read_text().strip()
        return None if said == source_name else f"it is marked as a copy of {said}, not of {source_name}"
    if os.listdir(target_root):
        return "it holds files and is not marked as a copy, so it is not this command's to change"
    mark.write_text(source_name + "\n")
    return None


app = modal.App("moody-storage-move")
# The containers are told the two names, since each makes these Volumes again as it reads this file
image = (
    modal.Image.debian_slim(python_version="3.12")
    .env({"MOODY_MOVE_FROM": SOURCE, "MOODY_MOVE_TO": TARGET})
    .add_local_file(Path(__file__).resolve().parent / "volume_walk.py", "/root/volume_walk.py")
)
# Without a name for the copy the two are one, which `main` refuses before anything starts
first, second = modal.Volume.from_name(SOURCE), modal.Volume.from_name(TARGET or SOURCE)
both_read = {FROM_ROOT: first.with_mount_options(read_only=True), TO_ROOT: second.with_mount_options(read_only=True)}
one_written = {FROM_ROOT: first.with_mount_options(read_only=True), TO_ROOT: second}


@app.function(image=image, volumes=both_read, cpu=4, memory=4096, timeout=1800, single_use_containers=True)
def compared(only: str) -> tuple[Any, ...]:
    """`compare` of the two Volumes as they are now: a container of its own each time, so neither mount is an old one."""
    return tuple(compare(FROM_ROOT, TO_ROOT, only))


@app.function(image=image, volumes=one_written, cpu=4, memory=4096, timeout=3600, single_use_containers=True)
def prepared(source_name: str, folders: list[str], remove: list[str]) -> tuple[str | None, list[tuple[str, str]]]:
    """Claim the copy, clear what is not the source's, and make the folders; why it was refused, and what went wrong."""
    if refused := claim(TO_ROOT, source_name):
        return refused, []
    wrong = remove_all(TO_ROOT, remove) + make_folders(FROM_ROOT, TO_ROOT, folders)
    second.commit()
    return None, wrong


@app.function(image=image, volumes=one_written, cpu=8, memory=8192, timeout=3600, max_containers=COPIERS, retries=2)
def copied(batch: list[tuple[str, int]]) -> list[tuple[str, str]]:
    """Copy one batch; what went wrong. A try that is cut off is made again, each file from its first byte."""
    wrong = each(lambda path: copy_one(os.path.join(FROM_ROOT, path), os.path.join(TO_ROOT, path)), [path for path, _ in batch])
    second.commit()
    return wrong


@app.function(image=image, volumes=both_read, cpu=8, memory=8192, timeout=3600, max_containers=COPIERS, retries=2)
def verified(batch: list[tuple[str, int]]) -> list[tuple[str, str]]:
    """Read one batch on both Volumes; the files whose bytes differ, or that could not be read."""

    def check(path: str) -> str | None:
        try:
            alike = reads_alike(os.path.join(FROM_ROOT, path), os.path.join(TO_ROOT, path))
        except FileNotFoundError:
            return "it is gone from one of them"
        return None if alike else "its bytes differ"

    return each(check, [path for path, _ in batch])


@app.function(image=image, volumes={TO_ROOT: second}, timeout=600, single_use_containers=True)
def dated_back(paths: list[str]) -> None:
    """Date copies back to 1970, so the next `copy` finds them different and does them again."""
    each(lambda path: os.utime(os.path.join(TO_ROOT, path), (0, 0)), paths)
    second.commit()


def show(what: str, paths: list[Any]) -> None:
    """Print how many there are of one kind of difference, and the first of them."""
    if paths:
        print(f"{len(paths):,} {what}:")
        for path in paths[:SHOWN]:
            print("   ", *(path if isinstance(path, tuple) else (path,)))


def look(only: str) -> Comparison:
    """Compare the two and print what was found."""
    found = Comparison(*compared.remote(only))
    for name, held in ((SOURCE, found.source), (TARGET, found.target)):
        print(f"{name}: {held['files']:,} files, {held['folders']:,} folders, {held['links']:,} links, {held['bytes'] / 1e9:,.1f} GB")
    show("files to copy", [path for path, _ in found.copy])
    show("folders to make or set right", found.folders)
    show("to remove from the copy", found.remove)
    show("could not be read", found.unread)
    return found


def spread(work: Any, files: list[tuple[str, int]], doing: str) -> list[tuple[str, str]]:
    """Have the containers do every batch of some files, saying how far they are; what went wrong."""
    cut = batches(files)
    wrong: list[tuple[str, str]] = []
    began = said = time.monotonic()
    for done, failed in enumerate(work.map(cut, order_outputs=False), 1):
        wrong += failed
        if done == len(cut) or time.monotonic() - said > 10:
            said = time.monotonic()
            print(f"{doing}: {done} of {len(cut)} batches in {said - began:.0f} s", flush=True)
    return wrong


@app.local_entrypoint()
def main(step: str = "compare", only: str = "") -> None:
    """Run one step: `compare`, `copy`, or `verify`, kept to one folder where `only` names one."""
    only = os.path.normpath(only.strip("/")) if only.strip("/") else ""
    if step not in ("compare", "copy", "verify") or only.startswith(".."):
        sys.exit("--step is compare, copy, or verify, and --only is a folder of the Volume")
    if not TARGET or TARGET == SOURCE:
        sys.exit("Set MOODY_MOVE_TO to the Volume to copy to, another than the one copied from")
    found = look(only)
    wrong: list[tuple[str, str]] = []
    if step == "copy" and not found.alike:
        if found.unread:
            sys.exit("Nothing was changed: what lies below a folder that cannot be read would pass for deleted")
        refused, wrong = prepared.remote(SOURCE, found.folders, found.remove)
        if refused:
            sys.exit(f"Nothing was changed on {TARGET}: {refused}")
        wrong += spread(copied, found.copy, "copied")
        show("went wrong", wrong)
        found = look(only)
    if step == "verify":
        wrong = spread(verified, found.same, "verified")
        show("read differently", wrong)
        if wrong:
            dated_back.remote([path for path, _ in wrong])
    if wrong or not found.alike:
        sys.exit("The two differ. While Moody runs, files change under a copy: run copy again")
    print("Every file's bytes are the same on both" if step == "verify" else "Nothing differs")
