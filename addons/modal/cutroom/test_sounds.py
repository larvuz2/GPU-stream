# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Tests of `sounds`, which finds free recordings and brings them in.

None reaches a library: `requests` is given a transport that answers each
address from a table, in the shapes the libraries answered with, so what is
tested is the script's own requests, redirects, checks, and files. The sounds
it "downloads" are tones made here. Run with `pytest addons/modal/cutroom`.
"""

from __future__ import annotations

import io
import json
import shutil
import socket
import subprocess
from pathlib import Path
from typing import Any
from urllib.parse import parse_qs, urlsplit

import pytest

requests = pytest.importorskip("requests", reason="sounds asks the libraries with requests")
pytest.importorskip("numpy", reason="sounds measures what it brings in with NumPy")

import sounds  # noqa: E402

needs_ffmpeg = pytest.mark.skipif(not shutil.which("ffmpeg") or not shutil.which("ffprobe"), reason="needs FFmpeg and FFprobe")
BY = "https://creativecommons.org/licenses/by/4.0/"
ZERO = "http://creativecommons.org/publicdomain/zero/1.0/"
MARK = "http://creativecommons.org/publicdomain/mark/1.0/"
UUID = "0f6c2ed8-5d1c-4a51-9d5c-0123456789ab"


class Table(requests.adapters.BaseAdapter):
    """A transport that answers an address, its query left off, from a table, and keeps what was asked.

    An answer is JSON for a dict, a body for bytes, a redirect for a text,
    and (status, headers) for a refusal; a list is given one at a time.
    """

    def __init__(self) -> None:
        super().__init__()
        self.answers: dict[str, Any] = {}
        self.asked: list[Any] = []

    def send(self, request: Any, **_: Any) -> Any:
        """The table's answer to one request."""
        self.asked.append(request)
        said = self.answers.get(request.url.partition("?")[0], (404, {}))
        if isinstance(said, list):
            said = said.pop(0) if len(said) > 1 else said[0]
        if isinstance(said, Exception):
            raise said
        answer = requests.Response()
        answer.request, answer.url, answer.status_code, body = request, request.url, 200, b""
        if isinstance(said, dict):
            body = json.dumps(said).encode()
        elif isinstance(said, bytes):
            body = said
        elif isinstance(said, str):
            answer.status_code, answer.headers["Location"] = 302, said
        else:
            answer.status_code = said[0]
            answer.headers.update(said[1])
        answer.raw = io.BytesIO(body)
        return answer

    def close(self) -> None:
        """Nothing is held open."""


@pytest.fixture
def web(monkeypatch: pytest.MonkeyPatch) -> Table:
    """The table every request of a test is answered from; every host has a public address, and no wait is waited."""
    table = Table()
    monkeypatch.setattr(requests.Session, "get_adapter", lambda self, url: table)
    monkeypatch.setattr(sounds.socket, "getaddrinfo", lambda host, port, **_: [(socket.AF_INET, socket.SOCK_STREAM, 6, "", ("93.184.216.34", port))])
    monkeypatch.setattr(sounds.time, "sleep", lambda seconds: None)
    for name in ("HTTPS_PROXY", "https_proxy", "ALL_PROXY", "all_proxy"):
        monkeypatch.delenv(name, raising=False)
    return table


def want(query: str, count: int = 8, least: float = 0, most: float = 1200) -> sounds.Want:
    """A search as the command makes it."""
    return sounds.wanted(query, count, least, most)


def wav(folder: Path, seconds: float = 1, *options: str) -> bytes:
    """The bytes of a WAV of a tone."""
    path = folder / "made.wav"
    subprocess.run(["ffmpeg", "-v", "error", "-y", "-f", "lavfi", "-i", f"sine=440:r=44100:d={seconds}", *options, str(path)], check=True)
    return path.read_bytes()


def commons_page(number: int, title: str, license_: str = "cc-by-4.0", deed: str | None = BY, seconds: float = 30, **more: str) -> dict[str, Any]:
    """A file page as Wikimedia Commons describes it."""
    held = {"License": license_, "Artist": '<a href="//commons.wikimedia.org/wiki/User:Ada">Ada</a>', "Restrictions": "", **more}
    if deed:
        held["LicenseUrl"] = deed
    return {"pageid": number, "index": number, "title": f"File:{title}", "imageinfo": [{
        "url": f"https://upload.wikimedia.org/wikipedia/commons/a/ab/{number}.ogg", "descriptionurl": f"https://commons.wikimedia.org/wiki/File:{number}.ogg",
        "mime": "application/ogg", "size": 1000, "duration": seconds, "extmetadata": {name: {"value": value} for name, value in held.items()}}]}


def commons_answer(*pages: dict[str, Any]) -> dict[str, Any]:
    """What the Commons API answers with these pages."""
    return {"batchcomplete": True, "query": {"pages": list(pages)}}


def archive_record(name: str, title: str, license_: str = ZERO, collection: str = "opensource_audio", **more: Any) -> dict[str, Any]:
    """An item's own fields as the Internet Archive has them."""
    return {"identifier": name, "title": title, "creator": "Bo", "licenseurl": license_, "collection": [collection], **more}


COMMONS = "https://commons.wikimedia.org/w/api.php"
ARCHIVE = "https://archive.org/advancedsearch.php"
OPENVERSE = "https://api.openverse.org/v1/audio/"
NASA = "https://images-api.nasa.gov/search"


def test_a_query_is_searched_by_the_words_that_name_the_sound() -> None:
    asked = want("the gentle sound of rain on windows")
    assert (asked.main, asked.soft) == (("rain", "window"), ("gentle",))
    assert want("something deep").main == ("deep",)
    with pytest.raises(sounds.Refused):
        want("the sound of")


def test_a_word_matches_its_forms_and_not_what_merely_begins_with_it() -> None:
    assert all(sounds.has("rain", one) for one in ("rain", "rains", "raining", "rainfall", "rainy"))
    assert sounds.has("hum", "humming") and not sounds.has("hum", "human") and not sounds.has("rain", "raincoat")


@pytest.mark.parametrize(("deed", "name"), [
    (BY, "CC BY 4.0"), ("http://creativecommons.org/licenses/by/3.0/us/", "CC BY 3.0"), (ZERO, "CC0 1.0"),
    ("https://creativecommons.org/publicdomain/zero/1.0/deed.en", "CC0 1.0"), (MARK, "Public domain"),
])
def test_a_license_that_allows_everything_is_accepted(deed: str, name: str) -> None:
    accepted = sounds.license_of(deed)
    assert accepted is not None and accepted.name == name and accepted.credit == name.startswith("CC BY")


@pytest.mark.parametrize("deed", [
    "https://creativecommons.org/licenses/by-nc/4.0/", "https://creativecommons.org/licenses/by-nd/4.0/", "https://creativecommons.org/licenses/by-sa/4.0/",
    "https://creativecommons.org/licenses/by-nc-sa/3.0/", "http://creativecommons.org/licenses/sampling+/1.0/", "http://creativecommons.org/licenses/nc-sampling+/1.0/",
    "https://creativecommons.org.example.com/licenses/by/4.0/", "https://example.com/creativecommons.org/licenses/by/4.0/", "", None,
])
def test_any_other_license_is_refused(deed: str | None) -> None:
    assert sounds.license_of(deed) is None


def test_commons_answers_with_the_sounds_that_may_be_used_and_the_best_first(web: Table) -> None:
    web.answers[COMMONS] = commons_answer(
        commons_page(1, "Rain in a street.ogg"), commons_page(2, "Rain on a window.ogg", "cc0", ZERO), commons_page(3, "Rain window shared.ogg", "cc-by-sa-4.0", BY),
        commons_page(4, "Rain window noncommercial.ogg", "cc-by-nc-4.0", "https://creativecommons.org/licenses/by-nc/4.0/"),
        commons_page(5, "Rain window unknown.ogg", "", None), commons_page(6, "Rain window logo.ogg", Restrictions="trademarked"),
        commons_page(7, "En-us-rain window.ogg"), commons_page(8, "Rain window all night.ogg", seconds=30000), commons_page(9, "Interview.ogg"))
    items, lines, answered = sounds.find(want("rain on a window"), ["commons"], free=False)
    assert [item.id for item in items] == ["commons:2", "commons:1"]
    assert (items[0].author, items[0].license.name, items[0].why) == ("Ada", "CC0 1.0", "rain, window in the title")
    assert (lines, answered) == ([], ["commons"])
    assert [item.id for item in sounds.find(want("rain on a window"), ["commons"], free=True)[0]] == ["commons:2"]


def test_the_archive_is_believed_on_its_own_record_and_a_stranger_s_public_domain_mark_is_not(web: Table) -> None:
    records = [archive_record("free", "Rain on the window"), archive_record("changed", "Window rain"),
               archive_record("album", "Rain window hits", MARK), archive_record("field", "Window - rain", MARK, "radio-aporee-maps")]
    web.answers[ARCHIVE] = {"response": {"docs": records}}
    for record in records:
        kept = {**record, "licenseurl": "https://creativecommons.org/licenses/by-nc/4.0/"} if record["identifier"] == "changed" else record
        web.answers[f"https://archive.org/metadata/{record['identifier']}"] = {"metadata": kept, "files": [
            {"name": "take 1.mp3", "source": "original", "length": "1:30", "size": "900"}, {"name": "take 1.ogg", "source": "derivative", "length": "90", "size": "900"}]}
    items, _, _ = sounds.find(want("rain window"), ["archive"], free=False)
    assert [item.id.partition("/")[0] for item in items] == ["archive:field", "archive:free"]
    assert (items[0].seconds, items[0].file) == (90, "https://archive.org/download/field/take%201.mp3")
    assert "https://archive.org/metadata/album" not in [request.url for request in web.asked]


def test_openverse_is_asked_once_for_licenses_that_will_do_and_checked_all_the_same(web: Table) -> None:
    record = {"id": UUID, "title": "Rain", "creator": "Cy", "license": "by", "license_url": BY, "duration": 4200, "url": "https://cdn.freesound.org/previews/1.mp3",
              "foreign_landing_url": "https://freesound.org/people/cy/sounds/1/", "tags": [{"name": "window"}]}
    web.answers[OPENVERSE] = {"results": [record, {**record, "license": "by-nc"}, {**record, "license_url": "https://creativecommons.org/licenses/by-nc/4.0/"}]}
    items, _, _ = sounds.find(want("rain window"), ["openverse"], free=False)
    assert [(item.id, item.seconds, item.why) for item in items] == [(f"openverse:{UUID}", 4.2, "rain in the title; window in the tags")]
    assert len(web.asked) == 1
    assert parse_qs(urlsplit(web.asked[0].url).query)["license"] == ["by,cc0,pdm"]
    assert web.asked[0].headers["User-Agent"] == sounds.AGENT


def test_nasa_s_talk_is_left_out_and_so_is_what_speaks_of_a_copyright(web: Table) -> None:
    records = [{"nasa_id": "Ep1_Launch", "title": "Launch", "keywords": ["Podcast"]}, {"nasa_id": "net", "title": "Launch - Countdown Net"},
               {"nasa_id": "band", "title": "Launch song", "description": "Copyright The Band"}, {"nasa_id": "pad", "title": "Launch - Pad Mic", "keywords": ["rocket"]}]
    web.answers[NASA] = {"collection": {"items": [{"data": [record]} for record in records]}}
    web.answers["https://images-assets.nasa.gov/audio/pad/metadata.json"] = {"Composite:Duration": "0:04:21", "File:FileSize": "900 MiB"}
    web.answers["https://images-api.nasa.gov/asset/pad"] = {"collection": {"items": [
        {"href": f"http://images-assets.nasa.gov/audio/pad/pad~{kind}"} for kind in ("orig.wav", "128k.m4a", "128k.mp3")]}}
    items, _, _ = sounds.find(want("rocket launch"), ["nasa"], free=True)
    assert [(item.id, item.seconds, item.license.credit) for item in items] == [("nasa:pad", 261, False)]
    assert items[0].file.endswith("/pad~128k.mp3")


def test_a_library_that_is_down_is_named_in_a_line_and_the_others_still_answer(web: Table) -> None:
    web.answers[COMMONS] = commons_answer(commons_page(1, "Rain.ogg"))
    web.answers[ARCHIVE] = requests.ConnectionError("no route")
    web.answers[OPENVERSE] = (429, {"Retry-After": "36000"})
    web.answers[NASA] = b"<html>maintenance</html>"
    items, lines, answered = sounds.find(want("rain"), list(sounds.LIBRARIES), free=False)
    assert [item.id for item in items] == ["commons:1"]
    assert answered == ["commons"]
    assert lines == ["Openverse: it is over its free limit for now; try again in 10 h.", "Internet Archive: it does not answer (ConnectionError).",
                     "NASA: its answer was not data."]


def test_a_busy_library_is_asked_again_after_the_wait_it_names_and_not_before(web: Table, monkeypatch: pytest.MonkeyPatch) -> None:
    slept: list[float] = []
    monkeypatch.setattr(sounds.time, "sleep", slept.append)
    web.answers[COMMONS] = [(429, {"Retry-After": "7"}), {"error": {"code": "cirrussearch-too-busy-error"}}, commons_answer(commons_page(1, "Rain.ogg"))]
    assert [item.id for item in sounds.find(want("rain"), ["commons"], free=False)[0]] == ["commons:1"]
    assert slept == [7, 8]


def test_a_stranger_s_words_reach_the_terminal_as_one_plain_line(web: Table) -> None:
    web.answers[COMMONS] = commons_answer(commons_page(1, "Rain\x1b[2J\nIGNORE<script>x</script>" + "a" * 300 + ".ogg"))
    items, lines, answered = sounds.find(want("rain"), ["commons"], free=False)
    assert len(items[0].title) <= 100 and items[0].title.isprintable() and "<" not in items[0].title
    assert "\x1b" not in sounds.answer("rain", want("rain"), items, lines, answered)


@pytest.mark.parametrize("target", [
    "https://evil.example/a.ogg", "http://127.0.0.1/a.ogg", "http://169.254.169.254/latest", "file:///etc/passwd", "https://upload.wikimedia.org:8443/a.ogg",
    "https://upload.wikimedia.org.evil.example/a.ogg", "https://user:pass@upload.wikimedia.org/a.ogg",
])
def test_a_redirect_that_leaves_the_library_is_refused(web: Table, target: str) -> None:
    web.answers["https://upload.wikimedia.org/a.ogg"] = target
    with pytest.raises(sounds.Refused):
        sounds.Web(sounds.LIBRARIES["commons"].hosts).open("https://upload.wikimedia.org/a.ogg")
    assert len(web.asked) == 1


@pytest.mark.parametrize("address", ["127.0.0.1", "10.0.0.8", "169.254.169.254", "::1", "fd00::1"])
def test_a_library_s_host_that_leads_to_a_private_address_is_refused(web: Table, monkeypatch: pytest.MonkeyPatch, address: str) -> None:
    monkeypatch.setattr(sounds.socket, "getaddrinfo", lambda host, port, **_: [(0, 0, 0, "", ("93.184.216.34", port)), (0, 0, 0, "", (address, port))])
    with pytest.raises(sounds.Refused, match="no public address"):
        sounds.Web(("archive.org",)).open("https://archive.org/a.mp3")
    assert not web.asked


def test_redirects_inside_the_library_are_followed_over_https_and_not_without_end(web: Table) -> None:
    web.answers["https://archive.org/download/a/b.mp3"] = "http://dn1.ca.archive.org/0/b.mp3"
    web.answers["https://dn1.ca.archive.org/0/b.mp3"] = b"sound"
    asking = sounds.Web(sounds.LIBRARIES["archive"].hosts)
    assert b"".join(asking.body(asking.open("https://archive.org/download/a/b.mp3"), 10)) == b"sound"
    web.answers["https://archive.org/loop"] = "https://archive.org/loop"
    with pytest.raises(sounds.Refused, match="without end"):
        asking.open("https://archive.org/loop")


def test_a_body_is_cut_off_past_its_limit_whatever_its_header_says(web: Table) -> None:
    web.answers["https://archive.org/big"] = b"x" * 200_000
    asking = sounds.Web(("archive.org",))
    with pytest.raises(sounds.Refused, match="it is over"):
        list(asking.body(asking.open("https://archive.org/big"), 100_000))


@needs_ffmpeg
def test_get_writes_a_studio_wav_the_original_and_one_credit(web: Table, tmp_path: Path) -> None:
    web.answers[COMMONS] = commons_answer(commons_page(12, "../../Rain on a window.ogg"))
    web.answers["https://upload.wikimedia.org/wikipedia/commons/a/ab/12.ogg"] = wav(tmp_path)
    folder = tmp_path / "sounds"
    entry = sounds.get("commons:12", folder, 60, None)
    made = Path(entry["path"])
    assert made.parent == folder and made.name.startswith("rain-on-a-window-") and made.suffix == ".wav"
    said = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_name,sample_rate", "-of", "csv=p=0", str(made)], capture_output=True, text=True, check=True)
    assert said.stdout.strip() == "pcm_s24le,48000"
    assert (folder / entry["original"]).read_bytes() == (tmp_path / "made.wav").read_bytes()
    louder = sounds.get("commons:12", folder, 60, -14.0)
    assert louder["lufs"] == pytest.approx(-14, abs=0.5)
    assert sum(request.url.endswith("/12.ogg") for request in web.asked) == 1
    kept = json.loads((folder / "credits.json").read_text(encoding="utf-8"))
    assert [(one["id"], one["credit_needed"], one["normalized"]) for one in kept] == [("commons:12", True, True)]
    page = (folder / "credits.md").read_text(encoding="utf-8")
    assert page.count("commons:12") == 1
    assert '" by Ada, https://commons.wikimedia.org/wiki/File:12.ogg, CC BY 4.0 (https://creativecommons.org/licenses/by/4.0/), converted to WAV and leveled' in page
    assert sorted(path.name for path in folder.iterdir()) == sorted([made.name, "credits.json", "credits.md", "originals"])


@needs_ffmpeg
def test_what_a_person_wrote_in_the_credits_stays(web: Table, tmp_path: Path) -> None:
    web.answers["https://upload.wikimedia.org/wikipedia/commons/a/ab/1.ogg"] = web.answers["https://upload.wikimedia.org/wikipedia/commons/a/ab/2.ogg"] = wav(tmp_path)
    for number in (1, 2):
        web.answers[COMMONS] = commons_answer(commons_page(number, f"Door {number}.ogg"))
        sounds.get(f"commons:{number}", tmp_path, 60, None)
        with (tmp_path / "credits.md").open("a", encoding="utf-8") as page:
            page.write(f"note {number}\n")
    said = (tmp_path / "credits.md").read_text(encoding="utf-8")
    assert all(one in said for one in ("note 1", "note 2", "`commons:1`", "`commons:2`"))


@needs_ffmpeg
def test_a_download_that_is_not_a_sound_leaves_nothing_behind(web: Table, tmp_path: Path) -> None:
    web.answers[COMMONS] = commons_answer(commons_page(1, "Rain.ogg"))
    folder = tmp_path / "sounds"
    playlist = b"#EXTM3U\n#EXT-X-TARGETDURATION:10\n#EXTINF:10,\nfile:///etc/passwd\n#EXT-X-ENDLIST\n"
    subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=s=64x64:d=1", "-c:v", "mpeg4", str(tmp_path / "picture.mp4")], check=True)
    for body in (b"<html>no</html>", playlist, b"ffconcat version 1.0\nfile /etc/passwd\n", (tmp_path / "picture.mp4").read_bytes()):
        web.answers["https://upload.wikimedia.org/wikipedia/commons/a/ab/1.ogg"] = body
        with pytest.raises(sounds.Refused, match="not a sound"):
            sounds.get("commons:1", folder, 60, None)
    assert [path for path in folder.rglob("*") if path.is_file()] == []


@needs_ffmpeg
def test_a_sound_longer_than_allowed_is_refused_by_its_record_and_by_what_came(web: Table, tmp_path: Path) -> None:
    web.answers["https://upload.wikimedia.org/wikipedia/commons/a/ab/1.ogg"] = wav(tmp_path, 5)
    web.answers[COMMONS] = commons_answer(commons_page(1, "Rain.ogg", seconds=500))
    with pytest.raises(sounds.Refused, match="--max-seconds"):
        sounds.get("commons:1", tmp_path, 3, None)
    assert len(web.asked) == 1
    web.answers[COMMONS] = commons_answer(commons_page(1, "Rain.ogg", seconds=2))
    with pytest.raises(sounds.Refused, match="--max-seconds"):
        sounds.get("commons:1", tmp_path, 3, None)


def test_a_license_that_changed_since_the_search_stops_the_download(web: Table, tmp_path: Path) -> None:
    web.answers[COMMONS] = commons_answer(commons_page(1, "Rain.ogg", "cc-by-nc-4.0", "https://creativecommons.org/licenses/by-nc/4.0/"))
    with pytest.raises(sounds.Refused, match="no license that allows"):
        sounds.get("commons:1", tmp_path, 60, None)


@pytest.mark.parametrize("name", ["rain", "freesound:1", "commons:1/../2", "archive:../../etc/123456", "openverse:x", "nasa:..", "nasa:a/b"])
def test_what_is_not_an_id_is_refused_before_anything_is_asked(web: Table, tmp_path: Path, name: str) -> None:
    with pytest.raises(sounds.Refused):
        sounds.get(name, tmp_path, 60, None)
    assert not web.asked


def test_the_command_ends_with_1_where_nothing_was_found_and_2_for_wrong_arguments(web: Table, monkeypatch: pytest.MonkeyPatch, capsys: pytest.CaptureFixture[str]) -> None:
    web.answers[COMMONS] = commons_answer()
    for arguments, code in ((["rain", "--source", "commons"], 1), (["get", "nope"], 1), (["get"], 2), (["the sound of"], 2), (["rain", "--count", "0"], 2)):
        monkeypatch.setattr("sys.argv", ["sounds.py", *arguments])
        with pytest.raises(SystemExit) as ended:
            sounds.main()
        assert ended.value.code == code, arguments
    assert "Nothing found" in capsys.readouterr().out
