# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The work page's server (`work/work.py`), in process: which file it lists, and what it answers.

A look at the folder is taken by hand with the time it happens at, so nothing
here sleeps; the server is real, on a loopback port of its own.
"""

from __future__ import annotations

import http.client
import importlib.util
import json
import os
import re
import struct
import threading
from collections.abc import Iterator
from html.parser import HTMLParser
from pathlib import Path

import pytest

spec = importlib.util.spec_from_file_location("work", Path(__file__).with_name("work") / "work.py")
work = importlib.util.module_from_spec(spec)
spec.loader.exec_module(work)

PNG = b"\x89PNG\r\n\x1a\n" + b"picture" + b"\x00\x00\x00\x00IEND\xae\x42\x60\x82"


def box(kind: bytes, payload: bytes) -> bytes:
    return struct.pack(">I4s", 8 + len(payload), kind) + payload


MP4 = box(b"ftyp", b"isom") + box(b"mdat", bytes(range(256))) + box(b"moov", b"index")


def put(folder: Path, name: str, data: bytes, at: int) -> Path:
    """A file of `data`, modified at second `at`."""
    path = folder / name
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_bytes(data)
    os.utime(path, (at, at))
    return path


def listed(watch: work.Watch, now: float = 0.0) -> list[str]:
    """The paths listed after two looks, the fewest that can settle a file."""
    watch.look(now)
    return [item.path for item in watch.look(now + 2)]


def test_it_shows_the_newest_finished_picture_or_video(tmp_path: Path) -> None:
    put(tmp_path, "footage/old.png", PNG, 100)
    put(tmp_path, "renders/cut.mp4", MP4, 200)
    put(tmp_path, "notes.txt", b"newest, and no media", 300)
    watch = work.Watch(str(tmp_path))
    assert watch.look(0) == [], "one look cannot tell a finished file from one being written"
    assert [item.path for item in watch.look(2)] == ["renders/cut.mp4", "footage/old.png"]
    put(tmp_path, "sheet.png", PNG, 400)
    assert listed(watch, 4)[0] == "sheet.png"


def test_it_never_shows_a_file_still_being_written(tmp_path: Path) -> None:
    put(tmp_path, "before.png", PNG, 100)
    # As FFmpeg leaves an MP4 until it closes it: mdat with no length, and no moov
    put(tmp_path, "render.mp4", box(b"ftyp", b"isom") + struct.pack(">I4s", 0, b"mdat") + b"frames", 200)
    put(tmp_path, "frame.png", PNG[:-6], 300)
    watch = work.Watch(str(tmp_path))
    assert listed(watch, 0) == ["before.png"]
    assert listed(watch, 1000) == ["before.png"], "a broken file is not shown however long it lies"
    put(tmp_path, "render.mp4", MP4, 400)
    watch.look(1100)
    put(tmp_path, "render.mp4", MP4 + box(b"free", b"more"), 401)
    assert [item.path for item in watch.look(1102)] == ["before.png"], "whole, and still changing between looks"
    assert [item.path for item in watch.look(1104)] == ["render.mp4", "before.png"]


def test_a_render_written_over_the_one_on_screen_leaves_it_there_until_it_is_whole(tmp_path: Path) -> None:
    put(tmp_path, "footage.png", PNG, 100)
    put(tmp_path, "cut.mp4", MP4, 200)
    watch = work.Watch(str(tmp_path))
    assert listed(watch) == ["cut.mp4", "footage.png"]
    first = watch.listing[0]
    put(tmp_path, "cut.mp4", box(b"ftyp", b"isom"), 300)
    assert listed(watch, 10)[0] == "cut.mp4"
    assert watch.listing[0] == first, "the same version, so the page does not load it again"
    put(tmp_path, "cut.mp4", MP4, 400)
    assert listed(watch, 20)[0] == "cut.mp4"
    assert watch.listing[0].version != first.version


def test_a_webm_that_states_no_length_is_shown_once_it_has_lain_quiet(tmp_path: Path) -> None:
    header = b"\x1a\x45\xdf\xa3\x80" + b"\x18\x53\x80\x67" + b"\x01\xff\xff\xff\xff\xff\xff\xff"
    put(tmp_path, "take.webm", header + b"clusters", 100)
    watch = work.Watch(str(tmp_path))
    assert listed(watch, 0) == []
    assert listed(watch, work.QUIET_SECONDS) == ["take.webm"]


def test_it_skips_hidden_folders_regenerated_ones_and_links(tmp_path: Path) -> None:
    project = tmp_path / "project"
    outside = put(tmp_path, "outside.png", PNG, 900)
    put(project, "mine.png", PNG, 100)
    for name in (".v2/objects/a.png", ".hidden.png", "node_modules/b.png", "jobs/__pycache__/c.png"):
        put(project, name, PNG, 500)
    (project / "linked.png").symlink_to(outside)
    (project / "linked").symlink_to(tmp_path)
    assert listed(work.Watch(str(project))) == ["mine.png"]


@pytest.fixture
def served(tmp_path: Path) -> Iterator[tuple[work.Server, work.Watch, Path]]:
    """A server over a project of one video and one picture, both listed."""
    project = tmp_path / "project"
    put(project, "cut & take #2.mp4", MP4, 200)
    put(project, "still.png", PNG, 100)
    put(project, ".env", b"secret", 100)
    put(tmp_path, "outside.png", PNG, 100)
    watch = work.Watch(str(project))
    listed(watch)
    server = work.Server(watch, "Cut <Room>", "Your cut shows here as it is made", 0)
    threading.Thread(target=server.serve_forever, daemon=True).start()
    yield server, watch, project
    server.shutdown()
    server.server_close()


def ask(server: work.Server, target: str, method: str = "GET", **headers: str) -> tuple[int, dict[str, str], bytes]:
    connection = http.client.HTTPConnection("127.0.0.1", server.server_port, timeout=10)
    headers.setdefault("Host", f"127.0.0.1:{server.server_port}")
    connection.request(method, target, headers=headers)
    answer = connection.getresponse()
    body = answer.read()
    connection.close()
    return answer.status, {name.lower(): value for name, value in answer.getheaders()}, body


def urls(server: work.Server) -> dict[str, str]:
    return {item["name"]: item["url"] for item in json.loads(ask(server, "/latest")[2])["items"]}


def test_it_lists_names_alone_and_serves_what_it_lists(served: tuple) -> None:
    server, _, project = served
    items = json.loads(ask(server, "/latest")[2])["items"]
    assert [(item["name"], item["kind"]) for item in items] == [("cut & take #2.mp4", "video"), ("still.png", "picture")]
    assert str(project) not in json.dumps(items)
    status, headers, body = ask(server, items[0]["url"])
    assert (status, body, headers["content-type"]) == (200, MP4, "video/mp4")
    assert headers["x-content-type-options"] == "nosniff"


def test_it_serves_a_byte_range(served: tuple) -> None:
    server, _, _ = served
    url = urls(server)["cut & take #2.mp4"]
    size = len(MP4)
    for asked, start, end in (("bytes=10-19", 10, 19), ("bytes=20-", 20, size - 1), ("bytes=-8", size - 8, size - 1), ("bytes=0-99999", 0, size - 1)):
        status, headers, body = ask(server, url, Range=asked)
        assert (status, body) == (206, MP4[start : end + 1]), asked
        assert headers["content-range"] == f"bytes {start}-{end}/{size}"
        assert headers["content-length"] == str(end - start + 1)
    status, headers, body = ask(server, url, Range=f"bytes={size}-")
    assert (status, headers["content-range"], body) == (416, f"bytes */{size}", b"")
    assert ask(server, url, Range="bytes=0-1,4-5")[0] == 200, "several ranges are answered with the whole file"
    assert ask(server, url, "HEAD")[2] == b""


def test_it_answers_nothing_outside_the_project_folder(served: tuple) -> None:
    server, watch, project = served
    version = watch.listing[0].version
    outside = project.parent / "outside.png"
    status = os.stat(outside)
    for path in ("../outside.png", "%2e%2e/outside.png", "..%2Foutside.png", f"/{outside}", f"%2F{outside}", ".env", "still.png/../.env"):
        for query in (version, f"{status.st_mtime_ns}-{status.st_size}", ""):
            assert ask(server, f"/media/{path}?v={query}")[0] == 404, path
    for target in ("/../outside.png", "/outside.png", "/media/", "/work.py"):
        assert ask(server, target)[0] == 404, target


def test_it_serves_a_listed_file_only_while_it_is_that_file(served: tuple) -> None:
    server, _, project = served
    url = urls(server)["still.png"]
    assert ask(server, url)[0] == 200
    (project / "still.png").unlink()
    (project / "still.png").symlink_to(project.parent / "outside.png")
    assert ask(server, url)[0] == 404, "a link put where the listed file was leads nowhere"
    url = urls(server)["cut & take #2.mp4"]
    put(project, "cut & take #2.mp4", MP4[:20], 500)
    assert ask(server, url)[0] == 404, "written again, it is another version"


def test_it_answers_no_request_named_for_another_host(served: tuple) -> None:
    server, _, _ = served
    for target in ("/", "/latest", urls(server)["still.png"]):
        for host in ("evil.example", f"evil.example:{server.server_port}", "127.0.0.1", ""):
            assert ask(server, target, Host=host)[0] == 403, (target, host)
        assert ask(server, target, Host=f"localhost:{server.server_port}")[0] == 200


class Words(HTMLParser):
    """The text a page draws: what is outside its head, scripts, and styles."""

    def __init__(self) -> None:
        super().__init__()
        self.words: list[str] = []
        self.hidden = 0

    def handle_starttag(self, tag: str, attrs: list[tuple[str, str | None]]) -> None:
        self.hidden += tag in ("head", "script", "style")

    def handle_endtag(self, tag: str) -> None:
        self.hidden -= tag in ("head", "script", "style")

    def handle_data(self, data: str) -> None:
        if not self.hidden and data.strip():
            self.words.append(data.strip())


def test_the_waiting_state_says_nothing_but_the_engines_name_and_the_one_line(served: tuple) -> None:
    server, _, project = served
    page = ask(server, "/")[2].decode()
    words = Words()
    words.feed(page)
    assert words.words == ["Cut <Room>", "Your cut shows here as it is made"]
    assert "Cut &lt;Room&gt;" in page and str(project) not in page
    assert not re.search(r"\{\{\w+\}\}", page)


def test_a_folder_with_nothing_to_show_lists_nothing(tmp_path: Path) -> None:
    put(tmp_path, "brief.md", b"words", 100)
    put(tmp_path, "empty.mp4", b"", 100)
    assert listed(work.Watch(str(tmp_path))) == []
    assert listed(work.Watch(str(tmp_path / "missing"))) == []
