# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""`selkies-modal-download` (`download.py`): a pasted link, Drive's share links among them, becomes the file it points at."""

from __future__ import annotations

import io
import json
import urllib.parse
from pathlib import Path

import pytest

import download
from download import Answer, Refused

FILE_ID = "1AbCdEfGhIjKlMnOpQrStUvWxYz012345"
OTHER_ID = "1ZyXwVuTsRqPoNmLkJiHgFeDcBa987654"
FOLDER_ID = "1FoLdErIdFoRaTeStOnLy0123456789ab"
VIDEO = b"\x00\x00\x00\x18ftypmp42" + bytes(range(256)) * 64
INNER = "https://drive.google.com/drive/folders/1InNeRfOlDeRiD0123456789abcd"
DOCUMENT = "https://docs.google.com/spreadsheets/d/1ShEeTiDfOrAtEsToNlY0123456789/edit?usp=drive_web"
CONFIRM_PAGE = (
    "<html><body><p>Google Drive can't scan this file for viruses.</p>"
    '<form id="download-form" action="https://drive.usercontent.google.com/download" method="get">'
    '<input type="submit" value="Download anyway">'
    '<input type="hidden" name="id" value="{file_id}">'
    '<input type="hidden" name="export" value="download">'
    '<input type="hidden" name="confirm" value="t">'
    '<input type="hidden" name="uuid" value="0000-made-up">'
    "</form></body></html>"
)


class Cut(io.BytesIO):
    """A body whose connection is lost after its first bytes."""

    def read(self, size: int | None = -1) -> bytes:
        if self.tell():
            raise TimeoutError("timed out")
        self.seek(1)
        return b"x"


class FakeDrive:
    """Drive's download and folder addresses as far as the download reaches them, each GET recorded."""

    def __init__(self, large: bool = False, shared: bool = True, cut: str = "") -> None:
        self.large, self.shared, self.cut = large, shared, cut
        self.asked: list[str] = []

    def get(self, url: str) -> Answer:
        self.asked.append(url)
        parts = urllib.parse.urlsplit(url)
        query = dict(urllib.parse.parse_qsl(parts.query))
        if parts.path.endswith("embeddedfolderview"):
            links = "".join(
                f'<a href="https://drive.google.com/file/d/{found}/view?usp=drive_web">x</a>' for found in (FILE_ID, OTHER_ID)
            ) + f'<a href="{INNER}">inner</a><a href="{DOCUMENT}">sheet</a>'
            return self.page(links if self.shared else "")
        if not self.shared:
            return self.page('<form action="https://accounts.example.test/signin"><input type="hidden" name="continue" value="x"></form>')
        if query["id"] == self.cut:
            return Answer(url, {"content-disposition": 'attachment; filename="cut.mov"'}, Cut())
        if self.large and query.get("confirm") != "t":
            return self.page(CONFIRM_PAGE.replace("{file_id}", query["id"]))
        name = "take.mp4" if query["id"] == FILE_ID else "notes.txt"
        headers = {
            "content-type": "application/octet-stream",
            "content-disposition": f'attachment; filename="{name}"',
            "content-length": str(len(VIDEO)),
        }
        return Answer(url, headers, io.BytesIO(VIDEO))

    @staticmethod
    def page(html: str) -> Answer:
        return Answer("https://drive.usercontent.google.com/download", {"content-type": "text/html; charset=utf-8"}, io.BytesIO(html.encode()))


def kept_by(link: str, folder: Path, get: download.Get) -> list[dict[str, object]]:
    return list(download.download(link, folder, get))


@pytest.mark.parametrize(
    "link",
    [
        f"https://drive.google.com/file/d/{FILE_ID}/view?usp=sharing",
        f"https://drive.google.com/open?id={FILE_ID}",
        f"https://drive.google.com/uc?id={FILE_ID}&export=download",
    ],
)
def test_each_form_of_a_drive_file_link_downloads_the_file_under_its_own_name(tmp_path: Path, link: str) -> None:
    drive = FakeDrive()
    kept = kept_by(link, tmp_path, drive.get)
    assert kept == [{"path": str(tmp_path / "take.mp4"), "bytes": len(VIDEO), "type": "application/octet-stream"}]
    assert (tmp_path / "take.mp4").read_bytes() == VIDEO
    assert all(urllib.parse.urlsplit(url).hostname == "drive.usercontent.google.com" for url in drive.asked)


def test_the_resource_key_of_an_older_share_goes_with_the_download(tmp_path: Path) -> None:
    drive = FakeDrive()
    kept_by(f"https://drive.google.com/file/d/{FILE_ID}/view?usp=sharing&resourcekey=0-made-up", tmp_path, drive.get)
    assert dict(urllib.parse.parse_qsl(urllib.parse.urlsplit(drive.asked[0]).query))["resourcekey"] == "0-made-up"


def test_a_large_drive_file_is_downloaded_through_the_confirmation_drive_answers_with(tmp_path: Path) -> None:
    drive = FakeDrive(large=True)
    kept_by(f"https://drive.google.com/file/d/{FILE_ID}/view", tmp_path, drive.get)
    assert (tmp_path / "take.mp4").read_bytes() == VIDEO, "the confirmation page is never kept as the file"
    assert len(drive.asked) == 2


def test_a_drive_file_not_shared_by_link_is_refused_with_why_and_its_sign_in_is_never_asked(tmp_path: Path) -> None:
    drive = FakeDrive(shared=False)
    with pytest.raises(Refused, match="Anyone with the link"):
        kept_by(f"https://drive.google.com/file/d/{FILE_ID}/view", tmp_path, drive.get)
    assert list(tmp_path.iterdir()) == [] and len(drive.asked) == 1


def test_a_drive_folder_link_downloads_each_file_it_lists_and_names_what_is_not_a_file(tmp_path: Path) -> None:
    kept = kept_by(f"https://drive.google.com/drive/folders/{FOLDER_ID}?usp=sharing", tmp_path, FakeDrive(large=True).get)
    assert sorted(path.name for path in tmp_path.iterdir()) == ["notes.txt", "take.mp4"]
    assert kept[2:] == [{"not_downloaded": INNER, "what": "a folder"}, {"not_downloaded": DOCUMENT, "what": "a Google document"}]


def test_a_link_to_a_google_document_is_refused_saying_it_has_no_file(tmp_path: Path) -> None:
    drive = FakeDrive()
    with pytest.raises(Refused, match="has no file to download"):
        kept_by(DOCUMENT, tmp_path, drive.get)
    assert drive.asked == [] and list(tmp_path.iterdir()) == []


def test_a_download_never_replaces_a_file_and_the_same_file_is_not_downloaded_twice(tmp_path: Path) -> None:
    link = f"https://drive.google.com/file/d/{FILE_ID}/view"
    (first,) = kept_by(link, tmp_path, FakeDrive().get)
    (again,) = kept_by(link, tmp_path, FakeDrive().get)
    assert again == {**first, "already_there": True}
    (tmp_path / "take.mp4").write_bytes(b"another take of the same name")
    (beside,) = kept_by(link, tmp_path, FakeDrive().get)
    assert Path(str(beside["path"])).name == "take-2.mp4" and (tmp_path / "take-2.mp4").read_bytes() == VIDEO
    assert (tmp_path / "take.mp4").read_bytes() == b"another take of the same name"


def test_an_html_file_a_server_hands_over_is_kept_as_a_file(tmp_path: Path) -> None:
    def get(url: str) -> Answer:
        headers = {"content-type": "text/html", "content-disposition": 'attachment; filename="page.html"'}
        return Answer(url, headers, io.BytesIO(b"<form action='https://drive.google.com/x'></form>"))

    (kept,) = kept_by(f"https://drive.google.com/file/d/{FILE_ID}/view", tmp_path, get)
    assert Path(str(kept["path"])).name == "page.html"


@pytest.mark.parametrize("given", ["../../etc/passwd", "a\x00b/..\\c.mp4", "x" * 400 + ".mov", "..", ""])
def test_a_name_the_server_gives_never_reaches_outside_the_folder_nor_fails_to_be_written(tmp_path: Path, given: str) -> None:
    def get(url: str) -> Answer:
        return Answer(url, {"content-disposition": f'attachment; filename="{given}"'}, io.BytesIO(b"x"))

    (kept,) = kept_by("https://files.example.test/a", tmp_path / "in", get)
    assert Path(str(kept["path"])).parent == tmp_path / "in" and Path(str(kept["path"])).read_bytes() == b"x"


def test_a_download_cut_short_leaves_no_file_and_the_files_kept_before_it_are_printed(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(download, "web_get", FakeDrive(cut=OTHER_ID).get)
    assert download.main([f"https://drive.google.com/drive/folders/{FOLDER_ID}", "--to", str(tmp_path)]) == 1
    said = capsys.readouterr()
    assert json.loads(said.out)["path"] == str(tmp_path / "take.mp4")
    assert said.err.count("\n") == 1 and "the download stopped" in said.err
    assert [path.name for path in tmp_path.iterdir()] == ["take.mp4"]


def test_the_command_prints_a_line_of_json_per_file_and_says_why_on_failure(
    tmp_path: Path, capsys: pytest.CaptureFixture[str], monkeypatch: pytest.MonkeyPatch
) -> None:
    monkeypatch.setattr(download, "web_get", FakeDrive().get)
    assert download.main([f"https://drive.google.com/open?id={FILE_ID}", "--to", str(tmp_path)]) == 0
    assert json.loads(capsys.readouterr().out)["bytes"] == len(VIDEO)
    assert download.main(["ftp://files.example.test/a", "--to", str(tmp_path)]) == 1
    assert "not an http or https link" in capsys.readouterr().err
