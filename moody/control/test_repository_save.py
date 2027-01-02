# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""`github_save` with `from`: a folder of the workspace as one commit, over a real folder and a recorded GitHub.

The listing runs as the workspace runs it, in a process of its own over files
on disk, and the commits go through the real client to `GitData`, which holds
blobs, trees, commits, and refs the way the Git Data API does and hashes them
as git does.
"""

from __future__ import annotations

import base64
import hashlib
import json
import os
import subprocess
from pathlib import Path
from typing import Any
from urllib.parse import unquote

import httpx
import pytest

import repository_listing
import repository_save
from github_client import GitHub

BRANCH = "moody/bold-adams-0123abcd"


def blob_sha(data: bytes) -> str:
    return hashlib.sha1(b"blob %d\0" % len(data) + data).hexdigest()


class GitData:
    """One repository: files by path per commit, served as blobs, one-level trees, commits, and refs."""

    def __init__(self, files: dict[str, bytes]) -> None:
        self.blobs: dict[str, bytes] = {}
        self.snapshots: dict[str, dict[str, tuple[str, str]]] = {}
        self.commits: dict[str, tuple[str, str | None]] = {}
        self.trees: dict[str, tuple[str, str]] = {}
        self.refs: dict[str, str] = {}
        self.calls: list[str] = []
        self.moves = 0
        self.refs["main"] = self.commit(self.snapshot({path: ("100644", self.blob(data)) for path, data in files.items()}), None)
        self.client = GitHub()
        self.client.http = httpx.Client(headers=self.client.http.headers, transport=httpx.MockTransport(self.answer))

    def blob(self, data: bytes) -> str:
        self.blobs[blob_sha(data)] = data
        return blob_sha(data)

    def snapshot(self, files: dict[str, tuple[str, str]]) -> str:
        sha = hashlib.sha1(json.dumps(sorted(files.items())).encode()).hexdigest()
        self.snapshots[sha] = files
        return sha

    def commit(self, tree: str, parent: str | None) -> str:
        sha = hashlib.sha1(f"{tree} {parent} {len(self.commits)}".encode()).hexdigest()
        self.commits[sha] = (tree, parent)
        return sha

    def files(self, ref: str) -> dict[str, bytes]:
        return {path: self.blobs[sha] for path, (_, sha) in self.snapshots[self.commits[self.refs[ref]][0]].items()}

    def mode(self, ref: str, path: str) -> str:
        return self.snapshots[self.commits[self.refs[ref]][0]][path][0]

    def level(self, snapshot: str, prefix: str, recursive: bool) -> list[dict[str, str]]:
        found: dict[str, dict[str, str]] = {}
        for path, (mode, sha) in self.snapshots[snapshot].items():
            if not path.startswith(prefix):
                continue
            parts = path[len(prefix):].split("/")
            for depth in range(len(parts) if recursive else 1):
                name = "/".join(parts[: depth + 1])
                if depth == len(parts) - 1:
                    found[name] = {"path": name, "type": "blob", "mode": mode, "sha": sha}
                else:
                    folder = hashlib.sha1(f"{snapshot} {prefix}{name}/".encode()).hexdigest()
                    self.trees[folder] = (snapshot, f"{prefix}{name}/")
                    found[name] = {"path": name, "type": "tree", "mode": "040000", "sha": folder}
        return list(found.values())

    def answer(self, request: httpx.Request) -> httpx.Response:
        path = unquote(request.url.path).removeprefix("/repos/o/r/git/")
        body = json.loads(request.content) if request.content else {}
        self.calls.append(f"{request.method} {path.split('/')[0]}")
        if request.method == "GET" and path.startswith("commits/"):
            return httpx.Response(200, json={"tree": {"sha": self.commits[path.split("/")[1]][0]}})
        if request.method == "GET" and path.startswith("trees/"):
            sha = path.split("/")[1]
            snapshot, prefix = self.trees.get(sha, (sha, ""))
            listed = self.level(snapshot, prefix, request.url.params.get("recursive") == "1")
            return httpx.Response(200, json={"tree": listed, "truncated": False})
        if request.method == "GET" and path.startswith("ref/heads/"):
            return httpx.Response(200, json={"object": {"sha": self.refs[path.removeprefix("ref/heads/")]}})
        if path == "blobs":
            return httpx.Response(201, json={"sha": self.blob(base64.b64decode(body["content"]))})
        if path == "trees":
            files = dict(self.snapshots[body["base_tree"]])
            for entry in body["tree"]:
                assert entry["sha"] in self.blobs, "a tree names only blobs the repository holds"
                files[entry["path"]] = (entry["mode"], entry["sha"])
            return httpx.Response(201, json={"sha": self.snapshot(files)})
        if path == "commits":
            sha = self.commit(body["tree"], body["parents"][0])
            return httpx.Response(201, json={"sha": sha, "html_url": f"https://github.com/o/r/commit/{sha}"})
        if path == "refs":
            branch = body["ref"].removeprefix("refs/heads/")
            assert branch != "main", "the default branch is never written"
            self.refs[branch] = body["sha"]
            return httpx.Response(201, json={})
        if request.method == "PATCH":
            branch = path.removeprefix("refs/heads/")
            assert branch != "main" and body["force"] is False, "the default branch is never written, and nothing is forced"
            if self.moves:
                self.moves -= 1
                files = dict(self.snapshots[self.commits[self.refs[branch]][0]])
                files[f"teammate-{self.moves}.txt"] = ("100644", self.blob(b"hers"))
                self.refs[branch] = self.commit(self.snapshot(files), self.refs[branch])
            if self.commits[body["sha"]][1] != self.refs[branch]:
                return httpx.Response(422, json={"message": "Update is not a fast forward"})
            self.refs[branch] = body["sha"]
            return httpx.Response(200, json={})
        return httpx.Response(404, json={"message": "Not Found"})


def listed(folder: Path, inside: str, where: str) -> tuple[list[repository_save.Local], bool, list[str]]:
    """The listing as the workspace makes it, by the shell command the agent runs there."""
    done = subprocess.run(["bash", "-c", repository_save.command(str(folder), inside)], capture_output=True, text=True, timeout=60)
    assert done.returncode == 0, done.stderr
    return repository_save.parsed(done.stdout, inside, where, lambda size: f"{size} B")


def save(github: GitData, folder: Path, inside: str, where: str, **given: Any) -> repository_save.Saved:
    files, single, _ = listed(folder, inside, where)
    made = BRANCH not in github.refs
    return repository_save.save(
        github.client, "t", "o/r", branch=BRANCH, made=made, head=github.refs["main" if made else BRANCH], files=files,
        where=where, single=single, message="Build", read=given.get("read", lambda file: (folder / file.source).read_bytes()),
        alive=lambda: None,
    )


def write(folder: Path, files: dict[str, bytes]) -> None:
    for path, data in files.items():
        (folder / path).parent.mkdir(parents=True, exist_ok=True)
        (folder / path).write_bytes(data)


SITE = {
    "scenes/pool/site/index.html": b"<!doctype html>",
    "scenes/pool/site/sim.wasm": b"\0asm\x01\0\0\0" + bytes(range(256)),
    "scenes/pool/site/assets/table.glb": os.urandom(4096),
}


def test_a_folder_with_binary_files_becomes_one_commit_of_their_exact_bytes_on_the_agents_branch(tmp_path):
    write(tmp_path, SITE)
    github = GitData({"README.md": b"hi", "web/old.js": b"old"})
    saved = save(github, tmp_path, "scenes/pool/site", "web")
    assert saved.changed == 3 and saved.unchanged == 0 and saved.gone == ["web/old.js"]
    expected = {path.replace("scenes/pool/site/", "web/"): data for path, data in SITE.items()}
    assert github.files(BRANCH) == {**expected, "README.md": b"hi", "web/old.js": b"old"}, "nothing is deleted"
    assert github.files("main") == {"README.md": b"hi", "web/old.js": b"old"}
    assert github.calls.count("POST commits") == 1 and github.calls.count("POST trees") == 1


def test_files_the_branch_already_holds_are_not_sent_again_and_nothing_new_makes_no_commit(tmp_path):
    write(tmp_path, SITE)
    github = GitData({"README.md": b"hi"})
    save(github, tmp_path, "scenes/pool/site", "")
    github.calls.clear()
    again = save(github, tmp_path, "scenes/pool/site", "")
    assert again.commit is None and again.unchanged == 3 and not [call for call in github.calls if call.startswith(("POST", "PATCH"))]
    write(tmp_path, {"scenes/pool/site/index.html": b"<!doctype html><p>2"})
    changed = save(github, tmp_path, "scenes/pool/site", "")
    assert (changed.changed, changed.unchanged) == (1, 2) and github.calls.count("POST blobs") == 1


def test_a_moved_head_is_built_over_once_more_and_a_second_move_commits_nothing(tmp_path):
    write(tmp_path, SITE)
    github = GitData({"README.md": b"hi"})
    save(github, tmp_path, "scenes/pool/site", "web")
    write(tmp_path, {"scenes/pool/site/index.html": b"2"})
    github.moves, sent = 1, github.calls.count("POST blobs")
    save(github, tmp_path, "scenes/pool/site", "web")
    assert github.files(BRANCH)["teammate-0.txt"] == b"hers" and github.files(BRANCH)["web/index.html"] == b"2"
    assert github.calls.count("POST blobs") == sent + 1, "a blob already sent is not sent again"
    write(tmp_path, {"scenes/pool/site/index.html": b"3"})
    github.moves = 2
    with pytest.raises(repository_save.Unsaved, match="moved twice"):
        save(github, tmp_path, "scenes/pool/site", "web")
    assert github.files(BRANCH)["web/index.html"] == b"2"


@pytest.mark.parametrize("repository, where, match", [
    ({"web": b"a file"}, "web", "web is a file"),
    ({"web/index.html/page": b"x"}, "web", "web/index.html is a folder"),
    ({"web/assets": b"a file"}, "web", "web/assets is a file"),
])
def test_a_save_that_would_drop_what_the_repository_holds_is_refused(tmp_path, repository, where, match):
    write(tmp_path, SITE)
    github = GitData(repository)
    with pytest.raises(repository_save.Unsaved, match=match):
        save(github, tmp_path, "scenes/pool/site", where)
    assert list(github.refs) == ["main"]


def test_a_link_out_of_the_folder_is_refused_and_one_inside_is_saved_as_what_it_points_at(tmp_path):
    folder = tmp_path / "project"
    write(folder, {"build/a.txt": b"a", "shared/b.txt": b"b", "build/.git/config": b"secret"})
    (folder / "build/b.txt").symlink_to(folder / "shared/b.txt")
    files, _, left = listed(folder, "build", "")
    assert [file.path for file in files] == ["a.txt", "b.txt"] and left == []
    (tmp_path / "outside.txt").write_bytes(b"not the project's")
    for link, target in (("build/leak.txt", tmp_path / "outside.txt"), ("build/up", tmp_path), ("away", tmp_path)):
        (folder / link).symlink_to(target)
        with pytest.raises(repository_save.Unsaved, match="lead out of the project's folder"):
            listed(folder, link if link == "away" else "build", "")
        (folder / link).unlink()
    (folder / "build/config").symlink_to(folder / "build/.git/config")
    assert [file.path for file in listed(folder, "build", "")[0]] == ["a.txt", "b.txt"], "nothing of .git, by a link either"


@pytest.mark.parametrize("name, data", [
    (".env", b"KEY=1"), ("config/prod.env", b"K=1"), ("server.key", b"k"), ("deploy/id_ed25519", b"k"),
    ("notes.txt", b"-----BEGIN OPENSSH PRIVATE KEY-----\n" + b"A" * 70),
])
def test_what_looks_like_a_secret_refuses_the_folder_by_name(tmp_path, name, data):
    write(tmp_path, {f"build/{name}": data, "build/index.html": b"x"})
    with pytest.raises(repository_save.Unsaved, match=f"secrets: build/{name}"):
        listed(tmp_path, "build", "")


def test_an_example_env_file_and_code_that_only_names_a_key_header_are_saved(tmp_path):
    write(tmp_path, {"build/.env.example": b"KEY=", "build/pem.js": b"'-----BEGIN PRIVATE KEY-----'"})
    assert len(listed(tmp_path, "build", "")[0]) == 2


def test_a_workflow_inside_a_folder_is_never_written(tmp_path):
    write(tmp_path, {"build/.github/workflows/run.yaml": b"on: push", "build/index.html": b"x"})
    with pytest.raises(repository_save.Unsaved, match=r"\.github/workflows/run\.yaml"):
        listed(tmp_path, "build", "")
    with pytest.raises(repository_save.Unsaved, match="workflows"):
        listed(tmp_path, "build/.github", ".github")


def test_past_the_limits_the_largest_files_are_named_and_nothing_is_read(tmp_path, monkeypatch):
    write(tmp_path, {"build/big.bin": b"x" * 100, "build/small.bin": b"y"})
    monkeypatch.setattr(repository_listing, "blob", lambda *_: pytest.fail("nothing is hashed past a limit"))
    for limit, value in (("MAX_FILES", 1), ("MAX_FILE_BYTES", 50), ("MAX_TOTAL_BYTES", 100)):
        with monkeypatch.context() as patched:
            patched.setattr(repository_listing, limit, value)
            found = repository_listing.listing(str(tmp_path), "build")
        assert found["over"]["files"] == 2 and found["over"]["largest"][0] == ["build/big.bin", 100], limit
    output = repository_listing.MARK + json.dumps(found)
    with pytest.raises(repository_save.Unsaved, match=r"build/big\.bin \(100 B\).*Git LFS"):
        repository_save.parsed(output, "build", "", lambda size: f"{size} B")


def test_a_file_that_changes_while_it_is_saved_commits_nothing(tmp_path):
    write(tmp_path, SITE)
    github = GitData({"README.md": b"hi"})
    with pytest.raises(repository_save.Unsaved, match="changed while it was being saved"):
        save(github, tmp_path, "scenes/pool/site", "web", read=lambda file: b"swapped")
    assert list(github.refs) == ["main"]
