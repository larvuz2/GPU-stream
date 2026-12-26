# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The small picture of each stored file: made of real bytes, kept beside the file, and signed with it.

The pictures are made by this machine's ffmpeg and poppler from files ffmpeg
makes here (and a PDF written by hand), and the wiring runs on the fakes of
`test_api.py`: the person's upload, a generation, a preview, and the files
stored before pictures were made, which a reading of the library has made.
"""

from __future__ import annotations

import shutil
import struct
import subprocess
import time
import uuid
import zlib
from datetime import datetime
from pathlib import Path
from typing import Any

import httpx
import pytest

import service
import thumbs
from test_api import ALICE, auth, events, jpeg_size, looks, message, new_project, reply, say, studio, use

# The backend a test runs on, which pytest finds by name in this module
__all__ = ["studio"]

needs_poppler = pytest.mark.skipif(shutil.which("pdftoppm") is None, reason="poppler, which draws a PDF's page, is not installed here")


def made(tmp_path: Path, suffix: str, *arguments: str) -> bytes:
    """A file ffmpeg makes from its arguments, written with `suffix`."""
    out = tmp_path / f"{uuid.uuid4().hex[:8]}{suffix}"
    subprocess.run(["ffmpeg", "-nostdin", "-loglevel", "error", "-y", *arguments, str(out)], check=True)
    return out.read_bytes()


def brightness(tmp_path: Path, picture: bytes) -> int:
    """The mean brightness, 0 to 255, of a picture or a video's first frame: the one gray pixel ffmpeg scales it down to."""
    source = tmp_path / uuid.uuid4().hex[:8]
    source.write_bytes(picture)
    ran = subprocess.run(
        ["ffmpeg", "-nostdin", "-loglevel", "error", "-i", str(source), "-frames:v", "1",
         "-vf", "scale=1:1,format=gray", "-f", "rawvideo", "pipe:"],
        capture_output=True, check=True,
    )
    return ran.stdout[0]


def pdf(width: int, height: int) -> bytes:
    """A one-page PDF of that size in points, a dark page with a light band, written out object by object."""
    content = f"0.1 0.2 0.5 rg 0 0 {width} {height} re f 1 1 1 rg 20 {height // 2} {width - 40} 40 re f".encode()
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        f"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 {width} {height}] /Contents 4 0 R >>".encode(),
        f"<< /Length {len(content)} >>\nstream\n".encode() + content + b"\nendstream",
    ]
    out = bytearray(b"%PDF-1.4\n")
    offsets = []
    for number, body in enumerate(objects, start=1):
        offsets.append(len(out))
        out += f"{number} 0 obj\n".encode() + body + b"\nendobj\n"
    table = len(out)
    out += f"xref\n0 {len(objects) + 1}\n0000000000 65535 f \n".encode()
    out += b"".join(f"{offset:010d} 00000 n \n".encode() for offset in offsets)
    out += f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\nstartxref\n{table}\n%%EOF\n".encode()
    return bytes(out)


@looks
def test_a_picture_of_megabytes_becomes_a_small_jpeg_of_the_same_shape(tmp_path):
    large = made(tmp_path, ".png", "-f", "lavfi", "-i", "testsrc2=size=1792x1344,noise=c0s=50:c1s=50:c2s=50:c0f=t", "-frames:v", "1")
    assert len(large) > 4 * 1024 * 1024, "as heavy as the generated pictures a library holds"
    small = thumbs.make(large, "image")
    width, height = jpeg_size(small)
    assert max(width, height) <= thumbs.THUMB_PIXELS and width * 1344 == height * 1792
    assert len(small) < 100 * 1024 < len(large) // 40
    tiny = made(tmp_path, ".png", "-f", "lavfi", "-i", "testsrc2=size=200x120", "-frames:v", "1")
    assert jpeg_size(thumbs.make(tiny, "image")) == (200, 120), "a picture smaller than a thumbnail is never blown up"


@looks
def test_a_video_that_fades_in_is_drawn_by_an_opening_frame_that_is_not_black(tmp_path):
    film = made(tmp_path, ".mp4", "-f", "lavfi", "-i", "testsrc2=size=1280x720:rate=24:duration=4", "-vf", "fade=in:st=0:d=1.5",
                "-pix_fmt", "yuv420p")
    picture = thumbs.make(film, "video")
    assert max(jpeg_size(picture)) <= thumbs.THUMB_PIXELS and len(picture) < 100 * 1024
    assert brightness(tmp_path, film) < thumbs.BLACK_LEVEL < brightness(tmp_path, picture), "the first frame is black and the picture is not"
    dark = made(tmp_path, ".mp4", "-f", "lavfi", "-i", "color=black:size=320x240:rate=10:duration=2", "-pix_fmt", "yuv420p")
    with pytest.raises(thumbs.NoThumb, match="black"):
        thumbs.make(dark, "video")


@looks
def test_a_video_that_opens_on_seconds_of_black_or_fades_in_slowly_is_drawn_by_a_lit_frame(tmp_path):
    late = made(tmp_path, ".mp4", "-f", "lavfi", "-i", "color=black:size=360x640:rate=24:duration=5", "-f", "lavfi",
                "-i", "testsrc2=size=360x640:rate=24:duration=3", "-filter_complex", "[0][1]concat=n=2:v=1", "-pix_fmt", "yuv420p")
    slow = made(tmp_path, ".mp4", "-f", "lavfi", "-i", "testsrc2=size=640x360:rate=24:duration=12", "-vf", "fade=in:st=0:d=8",
                "-pix_fmt", "yuv420p")
    lit = brightness(tmp_path, made(tmp_path, ".png", "-f", "lavfi", "-i", "testsrc2=size=640x360", "-frames:v", "1"))
    assert brightness(tmp_path, late) < thumbs.BLACK_LEVEL and brightness(tmp_path, slow) < thumbs.BLACK_LEVEL
    assert brightness(tmp_path, thumbs.make(late, "video")) > lit * 0.8, "the first lit frame, past the black lead-in"
    assert brightness(tmp_path, thumbs.make(slow, "video")) > lit * 0.4, "far enough into a slow fade to read as a picture"


def test_the_opening_frame_passes_over_a_fade_and_a_dim_frame_but_not_a_dark_film():
    assert thumbs.opening_frame([16.0, 40.0, 100.0, 120.0]) == 2
    assert thumbs.opening_frame([30.0, 31.0, 29.0]) == 0, "a dark scene is not a fade"
    assert thumbs.opening_frame([16.0, 16.0]) is None and thumbs.opening_frame([]) is None, "black throughout has no frame"
    ahead = thumbs.FADE_SECONDS * thumbs.OPENING_RATE
    held = [30.0] * (ahead + 1) + [150.0] * 4
    assert thumbs.opening_frame(held) == 0, "a dark first shot that holds is not passed over for a bright one later"
    rising = [float(level) for level in range(0, 160, 8)]
    chosen = thumbs.opening_frame(rising)
    assert chosen is not None and rising[chosen] >= max(rising[chosen : chosen + ahead + 1]) / 2 > thumbs.BLACK_LEVEL


@needs_poppler
def test_a_pdf_is_drawn_by_its_first_page():
    picture = thumbs.make(pdf(300, 400), "pdf")
    width, height = jpeg_size(picture)
    assert height == thumbs.THUMB_PIXELS and width < height, "the page's own shape, at the thumbnail's size"
    assert len(picture) < 100 * 1024


def bomb(width: int, height: int) -> bytes:
    """A PNG of that many black pixels, one bit each, which compresses to a few hundred kilobytes: a decompression bomb."""
    def chunk(kind: bytes, body: bytes) -> bytes:
        return struct.pack(">I", len(body)) + kind + body + struct.pack(">I", zlib.crc32(kind + body))

    packer, row, packed = zlib.compressobj(9), b"\0" * (1 + (width + 7) // 8), bytearray()
    for _ in range(height):
        packed += packer.compress(row)
    packed += packer.flush()
    header = struct.pack(">IIBBBBB", width, height, 1, 0, 0, 0, 0)
    return b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", header) + chunk(b"IDAT", bytes(packed)) + chunk(b"IEND", b"")


@looks
def test_a_picture_that_declares_too_many_pixels_is_refused_before_it_is_decoded():
    large = bomb(30000, 30000)
    assert len(large) < 1024 * 1024 and 30000 * 30000 > thumbs.MAX_PIXELS
    started = time.monotonic()
    with pytest.raises(thumbs.NoThumb):
        thumbs.make(large, "image")
    took = time.monotonic() - started
    assert took < thumbs.THUMB_SECONDS / 3, f"refused at once, not decoded until the time limit: {took:.2f} s"
    assert max(jpeg_size(thumbs.make(bomb(4000, 3000), "image"))) == thumbs.THUMB_PIXELS, "a large picture under the cap is drawn"


@looks
def test_what_is_not_what_it_says_has_no_picture_and_nothing_is_read_past_the_limit(monkeypatch):
    for source in ("image", "video", "pdf"):
        with pytest.raises(thumbs.NoThumb):
            thumbs.make(b"not a file of any kind", source)
    monkeypatch.setattr(thumbs, "THUMB_SOURCE_BYTES", 8)
    with pytest.raises(thumbs.NoThumb, match="over"):
        thumbs.make(b"0123456789", "image")


@looks
def test_an_upload_is_signed_with_its_picture_and_one_that_has_none_still_lands(studio, media):
    client, store = studio.client, studio.store
    film = new_project(client)
    base = f"/v1/projects/{film['id']}/library"
    mara = client.post(base, headers=auth("alice-token"), json={"section": "Characters", "name": "Mara", "tag": "mara"}).json()["asset"]
    upload = client.post(f"{base}/{mara['id']}/media", headers=auth("alice-token"), files={"file": ("front.png", media[".png"], "image/png")})
    assert upload.status_code == 200, upload.text
    (front,) = upload.json()["asset"]["media"]
    assert front["thumb_url"] != front["url"] and upload.json()["asset"]["thumbnail_url"] == front["thumb_url"]
    (path,) = [path for path in store.files if not path.endswith(thumbs.SUFFIX)]
    picture, content_type = store.files[thumbs.path_of(path)]
    assert content_type == "image/jpeg" and max(jpeg_size(picture)) <= thumbs.THUMB_PIXELS
    assert front["thumb_url"].startswith(f"https://storage.example.test/{ALICE.id}/{film['id']}/{mara['id']}/")

    broken = client.post(f"{base}/{mara['id']}/media", headers=auth("alice-token"), files={"file": ("back.png", b"\x89PNG", "image/png")})
    assert broken.status_code == 200, "a file whose picture cannot be made is kept without one"
    newest, older = broken.json()["asset"]["media"]
    assert "thumb_url" not in newest and older["thumb_url"] and broken.json()["asset"]["thumbnail_url"] == older["thumb_url"]
    sound = client.post(f"{base}/{mara['id']}/media", headers=auth("alice-token"), files={"file": ("voice.wav", media[".wav"], "audio/wav")})
    assert "thumb_url" not in sound.json()["asset"]["media"][0]

    assert client.delete(f"{base}/{mara['id']}", headers=auth("alice-token")).status_code == 204
    assert store.files == {}, "an entry goes with its files' pictures"


def stored_before(store: Any, project: dict[str, Any], files: list[tuple[str, str, str, bytes]]) -> dict[str, Any]:
    """An entry as one stored before pictures were made holds it: its files, newest first, with no `thumb`."""
    row = store.insert("assets", {"project_id": project["id"], "section": "Characters", "name": "Old", "tag": None,
                                  "description": "", "metadata": {}})
    media = []
    for name, kind, content_type, data in files:
        path = f"{ALICE.id}/{project['id']}/{row['id']}/{uuid.uuid4().hex[:12]}-{name}"
        store.files[path] = (data, content_type)
        media.append({"kind": kind, "path": path, "name": name, "content_type": content_type, "size": len(data)})
    store.tables["assets"][row["id"]]["media"] = media
    return row


@looks
def test_files_stored_before_all_get_their_pictures_from_one_reading_a_batch_a_job_and_once(studio, media, monkeypatch):
    client, store = studio.client, studio.store
    film = new_project(client)
    stored_before(store, film, [
        ("clip.mp4", "video", "video/mp4", media[".mp4"]),
        ("broken.png", "image", "image/png", b"\x89PNG"),
        ("voice.wav", "audio", "audio/wav", media[".wav"]),
        ("front.png", "image", "image/png", media[".png"]),
    ])
    tries: list[str] = []
    jobs: list[str] = []
    waiting: list[str] = []
    making, asking = thumbs.make, studio.jobs.thumbnails
    monkeypatch.setattr(thumbs, "make", lambda data, source: tries.append(source) or making(data, source))
    # A job runs after the request that asked for it, as Modal runs one
    monkeypatch.setattr(studio.jobs, "thumbnails", lambda project_id: jobs.append(project_id) or waiting.append(project_id))
    monkeypatch.setattr(service, "THUMBS_PER_JOB", 2)

    def read() -> dict[str, Any]:
        (asset,) = client.get(f"/v1/projects/{film['id']}/library", headers=auth("alice-token")).json()["assets"]
        while waiting:
            asking(waiting.pop(0))
        return asset

    first = read()
    assert not any("thumb_url" in item for item in first["media"]), "the reading does not wait for the pictures"
    assert first["thumbnail_url"] == first["media"][1]["url"], "the first image itself stands in meanwhile"
    assert tries == ["video", "image", "image"] and len(jobs) == 2, "a full batch asks for the next, a job at a time"
    second = read()
    assert [("thumb_url" in item) for item in second["media"]] == [True, False, False, True]
    assert second["thumbnail_url"] == second["media"][0]["thumb_url"], "the entry is drawn by its newest file's picture"
    assert read() == second and len(tries) == 3 and len(jobs) == 2, "a file that has no picture is not tried again"


@looks
def test_a_failure_of_the_machine_or_of_storage_is_tried_again_and_a_file_that_is_gone_is_not(studio, media, monkeypatch):
    client, store, sessions = studio.client, studio.store, studio.sessions
    film = new_project(client)
    base = f"/v1/projects/{film['id']}/library"
    mara = client.post(base, headers=auth("alice-token"), json={"section": "Characters", "name": "Mara", "tag": "mara"}).json()["asset"]
    making = thumbs.make

    def unavailable(data: bytes, source: str) -> bytes:
        raise thumbs.Unavailable("this machine has no ffmpeg")

    monkeypatch.setattr(thumbs, "make", unavailable)
    monkeypatch.setattr(studio.jobs, "thumbnails", lambda project_id: None)
    upload = client.post(f"{base}/{mara['id']}/media", headers=auth("alice-token"), files={"file": ("front.png", media[".png"], "image/png")})
    assert upload.status_code == 200 and "thumb_url" not in upload.json()["asset"]["media"][0]
    (stored,) = store.rows("assets", id=f"eq.{mara['id']}")[0]["media"]
    assert "thumb" not in stored, "nothing is remembered of a file the machine could not read"

    assert sessions.make_thumbnails(film["id"]) == 0
    (stored,) = store.rows("assets", id=f"eq.{mara['id']}")[0]["media"]
    assert "thumb" not in stored, "a job that could not read it releases its claim"

    monkeypatch.setattr(thumbs, "make", making)
    downloading = store.download

    def failing(bucket: str, path: str, limit: int) -> bytes:
        raise httpx.HTTPStatusError("busy", request=httpx.Request("GET", path), response=httpx.Response(503))

    monkeypatch.setattr(store, "download", failing)
    assert sessions.make_thumbnails(film["id"]) == 0
    assert "thumb" not in store.rows("assets", id=f"eq.{mara['id']}")[0]["media"][0], "a 5xx is Storage's, not the file's"
    monkeypatch.setattr(store, "download", downloading)
    assert sessions.make_thumbnails(film["id"]) == 1
    assert store.rows("assets", id=f"eq.{mara['id']}")[0]["media"][0]["thumb"] == thumbs.path_of(stored["path"])

    gone = stored_before(store, film, [("lost.png", "image", "image/png", media[".png"])])
    del store.files[store.rows("assets", id=f"eq.{gone['id']}")[0]["media"][0]["path"]]
    assert sessions.make_thumbnails(film["id"]) == 0
    assert store.rows("assets", id=f"eq.{gone['id']}")[0]["media"][0]["thumb"] is None, "a file Storage says is gone is not asked for again"


@looks
def test_deleting_an_entry_removes_its_files_pictures_even_where_a_raced_write_lost_the_mark(studio, media):
    client, store = studio.client, studio.store
    film = new_project(client)
    base = f"/v1/projects/{film['id']}/library"
    mara = client.post(base, headers=auth("alice-token"), json={"section": "Characters", "name": "Mara", "tag": "mara"}).json()["asset"]
    client.post(f"{base}/{mara['id']}/media", headers=auth("alice-token"), files={"file": ("front.png", media[".png"], "image/png")})
    row = store.tables["assets"][mara["id"]]
    (path,) = [item["path"] for item in row["media"]]
    assert thumbs.path_of(path) in store.files
    row["media"] = [{key: value for key, value in item.items() if key != "thumb"} for item in row["media"]]
    assert client.delete(f"{base}/{mara['id']}", headers=auth("alice-token")).status_code == 204
    assert store.files == {}


@looks
def test_two_jobs_at_once_never_make_one_files_picture(studio, media):
    store, sessions = studio.store, studio.sessions
    film = new_project(studio.client)
    row = stored_before(store, film, [("front.png", "image", "image/png", media[".png"])])
    read = store.rows("assets", id=f"eq.{row['id']}")[0]
    (path,) = [item["path"] for item in read["media"]]
    assert sessions.mark_thumbnails(read, {path: None}), "the first job claims the file"
    claimed = store.rows("assets", id=f"eq.{row['id']}")[0]["updated_at"]
    assert datetime.fromisoformat(claimed) > datetime.fromisoformat(read["updated_at"]), "a claim moves the entry on"
    assert not sessions.mark_thumbnails(read, {path: None}), "a second, which read the entry as it was, does not"
    assert sessions.make_thumbnails(film["id"]) == 0 and thumbs.path_of(path) not in store.files


@looks
def test_generations_and_previews_carry_their_pictures_into_the_log(studio, media):
    client, fal, model, store, sessions = studio.client, studio.fal, studio.model, studio.store, studio.sessions
    fal.files = media
    film = new_project(client)
    kept = use("generate_image", prompt="Mara", count=1, save_to={"section": "Characters", "name": "Mara", "tag": "@mara"})
    loose = use("generate_video", prompt="Waves", duration_seconds=6, model="standard")
    model.script(reply(kept), reply(loose), reply(say("Done.")))
    message(client, film["id"], "Make Mara and the sea")
    log = events(client, film["id"])["events"]
    results = [e["data"]["media"] for e in log if e["kind"] == "tool_end" and e["data"].get("media")]
    assert [[sorted(item) for item in media] for media in results] == [[["kind", "made_with", "name", "thumb_url", "url"]]] * 2
    (entry,) = [e["data"]["asset"] for e in log if e["kind"] == "library" and e["data"]["asset"]["media"]]
    assert entry["thumbnail_url"] == entry["media"][0]["thumb_url"] == results[0][0]["thumb_url"]

    # A preview's files are kept by their paths and their pictures' paths, and shown by signed links alone
    item = sessions.thumbnailed({"kind": "image", "name": "frame.png", "path": f"{ALICE.id}/{film['id']}/previews/frame.png"}, media[".png"])
    store.files[item["path"]] = (media[".png"], "image/png")
    sessions.add_event(film["id"], None, "preview", {"engine_id": "engine", "caption": "A frame", "items": [item], "compare": False})
    (shown,) = [e["data"]["items"] for e in events(client, film["id"])["events"] if e["kind"] == "preview"]
    assert sorted(shown[0]) == ["kind", "name", "thumb_url", "url"] and shown[0]["thumb_url"].endswith(f"{thumbs.SUFFIX}?token=signed")


@looks
def test_files_of_the_log_without_pictures_get_them_from_a_reading_and_keep_the_verdict(studio, media, monkeypatch):
    client, store, sessions = studio.client, studio.store, studio.sessions
    film = new_project(client)
    folder = f"{ALICE.id}/{film['id']}/previews"
    clip, broken = f"{folder}/clip.mp4", f"{folder}/broken.mp4"
    store.files[clip] = (media[".mp4"], "video/mp4")
    store.files[broken] = (b"not a film", "video/mp4")
    # As an event written before pictures were made holds its files, or one whose picture the machine could not make
    sessions.add_event(film["id"], None, "preview", {"engine_id": "engine", "caption": "Cut", "compare": False, "items": [
        {"kind": "video", "name": "clip.mp4", "path": clip}, {"kind": "video", "name": "broken.mp4", "path": broken}]})
    sessions.add_event(film["id"], None, "tool_end", {"tool": "generate_video", "media": [{"kind": "video", "path": clip}]})
    tries: list[str] = []
    making = thumbs.make
    monkeypatch.setattr(thumbs, "make", lambda data, source: tries.append(source) or making(data, source))

    events(client, film["id"])
    assert thumbs.path_of(clip) in store.files and tries == ["video", "video"], "each file once, the same file on two events once"
    log = events(client, film["id"])["events"]
    (items,) = [e["data"]["items"] for e in log if e["kind"] == "preview"]
    (generated,) = [e["data"]["media"] for e in log if e["kind"] == "tool_end"]
    assert items[0]["thumb_url"] == generated[0]["thumb_url"] and "thumb_url" not in items[1]
    assert len(tries) == 2, "a file whose picture cannot be made is not read for one again"
    kept = [row["data"] for row in store.tables["project_events"].values() if row["kind"] in ("preview", "tool_end")]
    assert [[item["thumb"] for item in data.get("items", data.get("media"))] for data in kept] == [
        [thumbs.path_of(clip), None], [thumbs.path_of(clip)]]


@looks
def test_a_card_that_named_an_entry_before_its_picture_shows_the_picture_made_since(studio, media, monkeypatch):
    client, store, sessions = studio.client, studio.store, studio.sessions
    film = new_project(client)
    monkeypatch.setattr(studio.jobs, "thumbnails", lambda project_id: None)
    row = stored_before(store, film, [("clip.mp4", "video", "video/mp4", media[".mp4"])])
    (item,) = store.rows("assets", id=f"eq.{row['id']}")[0]["media"]
    sessions.add_event(film["id"], None, "ui", {"ui_id": "c1", "title": "Pick", "kind": "components", "submit": None,
                                                "waits": False, "media": [{"name": "clip", "kind": "video", "path": item["path"]}]})
    (card,) = [e["data"]["media"] for e in events(client, film["id"])["events"] if e["kind"] == "ui"]
    assert "thumb_url" not in card[0], "no picture yet"
    assert sessions.make_thumbnails(film["id"]) == 1, "the entry's picture is made once, and the card's file is only recorded"
    (card,) = [e["data"]["media"] for e in events(client, film["id"])["events"] if e["kind"] == "ui"]
    assert card[0]["thumb_url"].endswith(f"{thumbs.SUFFIX}?token=signed")


@looks
def test_the_picture_of_a_file_an_address_names_is_signed_for_its_project_alone(studio, media):
    client, store, sessions = studio.client, studio.store, studio.sessions
    film, other = new_project(client), new_project(client)
    clip = f"{ALICE.id}/{film['id']}/generations/clip.mp4"
    store.files[clip] = (media[".mp4"], "video/mp4")
    link = store.sign("library", [clip], 60)[clip]
    route = f"/v1/projects/{film['id']}/links/picture"
    assert client.post(route, headers=auth("alice-token"), json={"url": link}).json() == {"url": None}
    sessions.stored_thumbnail({"kind": "video", "path": clip}, media[".mp4"])
    assert client.post(route, headers=auth("alice-token"), json={"url": link}).json()["url"].endswith(f"{thumbs.SUFFIX}?token=signed")
    elsewhere = client.post(f"/v1/projects/{other['id']}/links/picture", headers=auth("alice-token"), json={"url": link})
    assert elsewhere.status_code == 404, "a link to another project's file is no link of this one's"
    assert client.post(route, headers=auth("bob-token"), json={"url": link}).status_code == 404
