# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Instagram, TikTok, YouTube, and X socials through Upload-Post: connecting, syncing, disconnecting, and the agent posting.

Upload-Post is `FakeUploadPost`, reached through the real client
(`uploadpost.UploadPost`) over a transport that answers as Upload-Post's API
does, so what is checked is the requests the control plane builds: the
profile it names, the connect page's settings, and a post's form.
Its waits between reads of a post's status run on a clock the fake moves, so
no test waits.
"""

from __future__ import annotations

import json
from dataclasses import replace
from email.parser import BytesParser
from email.policy import default as email_policy
from types import SimpleNamespace
from typing import Any
from urllib.parse import parse_qs, urlsplit

import httpx
import pytest
from fastapi.testclient import TestClient

import socials
import uploadpost
from api import create_app
from service import Sessions
from service_socials import MAX_SOCIALS
from test_api import (
    CATALOG, SECRET, SITE, FakeLauncher, FakeStore, InlineJobs, answering, auth, config, events, message, new_project,
    reply, said, say, studio, tool_results, use,
)
from test_socials import keep_teaser, FakeDiscord, base, listed, paste

# The backend a test runs on, which pytest finds by name in this module
__all__ = ["studio"]

KEY = "upload-post-key"


class FakeUploadPost:
    """Upload-Post's API, as far as a social reaches it: profiles and their accounts, the connect page, posts, and status.

    `profiles` holds each profile's accounts by platform, as `GET` reports
    them; `room` is how many more profiles the plan makes. A post is kept with
    its form and files (`posts`) and answered with a request id, whose status
    reads are answered from `statuses` in turn (the last one again once they
    run out), or at once with `results` where `answer_at_once` is set.
    `refusing` answers the next request with that status and body instead,
    once. Every request is kept (`requests`), and the clock the waits run on
    (`now`) moves only by what the client sleeps.
    """

    def __init__(self) -> None:
        self.profiles: dict[str, dict[str, Any]] = {}
        self.room = 2
        self.made: list[str] = []
        self.pages: list[dict[str, Any]] = []
        self.posts: list[dict[str, Any]] = []
        self.statuses: list[dict[str, Any]] = [{"status": "completed", "results": []}]
        self.answer_at_once: dict[str, Any] | None = None
        self.disconnected: list[tuple[str, str]] = []
        self.deleted: list[str] = []
        self.requests: list[httpx.Request] = []
        self.refusing: tuple[int, Any] | None = None
        self.now = 1000.0
        self.slept: list[float] = []

    def sleep(self, seconds: float) -> None:
        self.slept.append(seconds)
        self.now += seconds

    def clock(self) -> float:
        return self.now

    def connect(self, username: str, network: str, handle: str = "", external_id: str = "", **more: Any) -> None:
        """An account the person signed in to on Upload-Post's page, on a profile."""
        self.profiles.setdefault(username, {})[network] = {
            "username": external_id or f"{network}-id", "handle": handle, "display_name": more.get("display_name", ""),
            "social_images": "https://cdn.example.test/avatar.jpg", "reauth_required": more.get("reauth_required", False),
        }

    def answer(self, request: httpx.Request) -> httpx.Response:
        self.requests.append(request)
        assert request.url.host == "api.upload-post.com", "only Upload-Post's own host is ever requested"
        assert request.headers["authorization"] == f"Apikey {KEY}", "the deployment's key goes with every request"
        if self.refusing is not None:
            (status, body), self.refusing = self.refusing, None
            return httpx.Response(status, text=body) if isinstance(body, str) else httpx.Response(status, json=body)
        path, method = request.url.path, request.method
        if path == "/api/uploadposts/users" and method == "POST":
            username = json.loads(request.content)["username"]
            if username in self.profiles:
                return httpx.Response(409, json={"success": False, "message": "Username already in use"})
            if self.room <= 0:
                return httpx.Response(403, json={"success": False, "error_code": "PROFILE_LIMIT_REACHED",
                                                 "message": "Profile limit reached for your plan."})
            self.room -= 1
            self.profiles[username] = {}
            self.made.append(username)
            return httpx.Response(201, json={"success": True, "profile": {"username": username}})
        if path == "/api/uploadposts/users" and method == "DELETE":
            username = json.loads(request.content)["username"]
            if self.profiles.pop(username, None) is None:
                return httpx.Response(404, json={"success": False, "message": "Profile not found"})
            self.deleted.append(username)
            return httpx.Response(200, json={"success": True})
        if path == "/api/uploadposts/users/generate-jwt":
            page = json.loads(request.content)
            assert page["username"] in self.profiles, "the page is asked for once the profile is made"
            assert "preserve_settings" not in page, "Upload-Post refuses preserve_settings beside the page's settings"
            self.pages.append(page)
            return httpx.Response(200, json={"success": True, "access_url": "https://app.upload-post.com/connect?token=jwt", "duration": "48h"})
        if path == "/api/uploadposts/users/social":
            gone = json.loads(request.content)
            self.profiles.get(gone["profile_username"], {}).pop(gone["social_platform"], None)
            self.disconnected.append((gone["profile_username"], gone["social_platform"]))
            return httpx.Response(200, json={"success": True})
        if path.startswith("/api/uploadposts/users/"):
            username = path.rsplit("/", 1)[-1]
            if username not in self.profiles:
                return httpx.Response(404, json={"success": False, "message": "Profile not found", "feedback": {"message": "AI agents: ..."}})
            accounts = {"tiktok": "", **self.profiles[username]}
            return httpx.Response(200, json={"success": True, "profile": {"username": username, "social_accounts": accounts}})
        if path in ("/api/upload", "/api/upload_photos", "/api/upload_text"):
            self.posts.append({"path": path, **self.read_form(request)})
            if self.answer_at_once is not None:
                return httpx.Response(200, json={"success": True, "results": self.answer_at_once})
            return httpx.Response(200, json={"success": True, "message": "Upload initiated successfully in background.",
                                             "request_id": "req-1", "total_platforms": 1})
        if path == "/api/uploadposts/status":
            assert request.url.params["request_id"] == "req-1"
            status = self.statuses.pop(0) if len(self.statuses) > 1 else self.statuses[0]
            return httpx.Response(200, json={"request_id": "req-1", **status})
        raise AssertionError(f"Upload-Post was asked for {method} {path}")

    @staticmethod
    def read_form(request: httpx.Request) -> dict[str, Any]:
        """A post's fields, and its files by field as (name, bytes), from its multipart form or its fields alone."""
        kind = request.headers["content-type"]
        if kind == "application/x-www-form-urlencoded":
            return {"fields": {name: value for name, (value,) in parse_qs(request.content.decode()).items()}, "files": []}
        parsed = BytesParser(policy=email_policy).parsebytes(f"Content-Type: {kind}\r\n\r\n".encode() + request.content)
        fields: dict[str, str] = {}
        files: list[tuple[str, str, bytes]] = []
        for part in parsed.iter_parts():
            name = part.get_param("name", header="content-disposition")
            if part.get_filename():
                files.append((name, part.get_filename(), part.get_payload(decode=True)))
            else:
                fields[name] = part.get_content()
        return {"fields": fields, "files": files}


@pytest.fixture
def upload(studio: SimpleNamespace) -> SimpleNamespace:
    """The studio, with Upload-Post's key and Discord, each answering as its fake does."""
    fake, discord = FakeUploadPost(), FakeDiscord()
    studio.sessions.config = replace(studio.sessions.config, upload_post_key=KEY)
    studio.sessions.upload_post = uploadpost.UploadPost(KEY, httpx.MockTransport(fake.answer), sleep=fake.sleep, clock=fake.clock)
    studio.sessions.discord = socials.Discord(httpx.MockTransport(discord.answer))
    studio.upload, studio.discord = fake, discord
    return studio


def connect(studio: SimpleNamespace, project_id: str, network: str, return_to: str = f"{SITE}/app/?p=1",
            token: str = "alice-token") -> httpx.Response:
    """Ask for Upload-Post's page that connects a network to a project, as the Socials panel's + does."""
    return studio.client.post(f"{base(project_id)}/{network}/connect", headers=auth(token), json={"return_to": return_to})


def sync(studio: SimpleNamespace, project_id: str, token: str = "alice-token") -> httpx.Response:
    return studio.client.post(f"{base(project_id)}/sync", headers=auth(token))


def connected(studio: SimpleNamespace, project_id: str, network: str, handle: str = "", **more: Any) -> dict[str, Any]:
    """Connect an account as the person would: the page, their sign-in there, and the sync on their return."""
    assert connect(studio, project_id, network).status_code == 200
    studio.upload.connect(uploadpost.profile_name(project_id), network, handle, **more)
    synced = sync(studio, project_id)
    assert synced.status_code == 200, synced.text
    return next(one for one in synced.json()["socials"] if one["network"] == network)


def test_health_offers_instagram_tiktok_youtube_and_x_only_where_the_deployment_has_an_upload_post_key():
    store = FakeStore()
    through = {network: ["upload-post"] for network in ("instagram", "tiktok", "youtube", "x")}
    for settings, ways in (
        (config(), {}),
        (config(upload_post_key=KEY), through),
        (config(secret_key=SECRET, upload_post_key=KEY), {"discord": ["webhook"], **through}),
        (config(supabase_url="", upload_post_key=KEY), {}),
    ):
        sessions = Sessions(settings, CATALOG, store, FakeLauncher(), InlineJobs())
        with TestClient(create_app(sessions, settings, CATALOG)) as client:
            assert client.get("/v1/health").json()["socials"] == ways


def test_connecting_makes_the_projects_profile_once_and_returns_upload_posts_page_for_that_network_alone(upload):
    film = new_project(upload.client, name="Mara")["id"]
    first = connect(upload, film, "instagram", f"{SITE}/app/?p=1")
    assert first.status_code == 200, first.text
    assert first.json() == {"url": "https://app.upload-post.com/connect?token=jwt"}
    profile = f"moody-{film}"
    assert upload.upload.made == [profile]
    (page,) = upload.upload.pages
    assert page["username"] == profile and page["platforms"] == ["instagram"] and page["show_calendar"] is False
    back = urlsplit(page["redirect_url"])
    assert page["redirect_url"].startswith(f"{SITE}/app/") and parse_qs(back.query) == {
        "p": ["1"], "social": ["returned"], "network": ["instagram"]
    }
    assert page["connect_title"] == "Connect Instagram to Moody" and page["redirect_button_text"] == "Back to Moody"

    assert connect(upload, film, "youtube").status_code == 200
    assert upload.upload.made == [profile], "the profile is made once; Upload-Post's 409 for it again is the project's own"
    assert upload.upload.pages[-1]["platforms"] == ["youtube"]
    assert listed(upload, film) == [], "nothing is kept until the profile is read on the person's return"


def test_connecting_is_refused_for_a_network_not_offered_a_page_off_the_site_or_a_project_not_the_persons(upload):
    film = new_project(upload.client)["id"]
    for refused, status in (
        (connect(upload, film, "myspace"), 400),
        (connect(upload, film, "instagram", "https://evil.example/"), 400),
        (connect(upload, film, "instagram", token="bob-token"), 404),
    ):
        assert refused.status_code == status, refused.text
    assert upload.upload.requests == [], "nothing is asked of Upload-Post for a refused connect"
    upload.sessions.config = replace(upload.sessions.config, upload_post_key="")
    off = connect(upload, film, "tiktok")
    assert off.status_code == 503 and "TikTok" in off.json()["detail"] and upload.upload.requests == []


def test_a_plan_out_of_profiles_is_said_plainly(upload):
    upload.upload.room = 0
    refused = connect(upload, new_project(upload.client)["id"], "tiktok")
    assert refused.status_code == 409 and "Upload-Post plan has no profile left" in refused.json()["detail"]


def test_upload_posts_refusals_are_plain_refusals_never_a_server_error(upload):
    film = new_project(upload.client)["id"]
    for refusal, status, words in (
        ((401, {"success": False, "message": "Invalid API key"}), 502, "UPLOAD_POST_API_KEY"),
        ((403, {"success": False, "message": "TikTok is not available on the free plan."}), 409, "TikTok is not available"),
        ((429, {"success": False, "message": "Too many requests"}), 429, "Try again"),
        ((502, "<html>Bad gateway</html>"), 502, "Upload-Post refused"),
    ):
        upload.upload.refusing = refusal
        refused = connect(upload, film, "tiktok")
        assert refused.status_code == status and words in refused.json()["detail"], refused.text
    upload.upload.profiles[f"moody-{film}"] = {}
    upload.upload.refusing = (200, "not json")
    refused = sync(upload, film)
    assert refused.status_code == 502 and "JSON" in refused.json()["detail"]


def test_sync_adds_updates_and_forgets_the_projects_accounts_and_never_its_discord_ones_or_another_projects(upload):
    client, fake = upload.client, upload.upload
    film, other = new_project(client)["id"], new_project(client)["id"]
    discord = paste(upload, film, upload.discord.add(), "#renders").json()["social"]
    elsewhere = connected(upload, other, "tiktok", "other.films")

    instagram = connected(upload, film, "instagram", "mara.films", display_name="Mara Films", external_id="1784")
    assert instagram == {
        "id": instagram["id"], "network": "instagram", "name": "Mara Films", "via": "upload-post", "server": None,
        "handle": "mara.films", "url": "https://www.instagram.com/mara.films/", "needs_reconnect": False,
        "connected_at": instagram["connected_at"], "last_posted_at": None,
    }
    youtube = connected(upload, film, "youtube", "@marafilms", external_id="UC1")
    assert (youtube["name"], youtube["handle"], youtube["url"]) == ("marafilms", "marafilms", "https://www.youtube.com/@marafilms")
    titled = connected(upload, film, "tiktok")
    assert (titled["name"], titled["handle"], titled["url"]) == ("TikTok", None, None), "without a handle, the network's name"

    profile = f"moody-{film}"
    fake.connect(profile, "instagram", "mara.studio", display_name="Mara Films", external_id="1784", reauth_required=True)
    del fake.profiles[profile]["tiktok"]
    fake.connect(profile, "youtube", "@another", external_id="UC2")
    renamed = client.patch(f"{base(film)}/{instagram['id']}", headers=auth("alice-token"), json={"name": "Studio feed"})
    assert renamed.status_code == 200
    now = {one["network"]: one for one in sync(upload, film).json()["socials"]}
    assert set(now) == {"discord", "instagram", "youtube"}, "an account no longer connected is forgotten"
    assert now["discord"] == discord
    assert now["instagram"]["id"] == instagram["id"] and now["instagram"]["name"] == "Studio feed", "the person's name stays"
    assert (now["instagram"]["handle"], now["instagram"]["needs_reconnect"]) == ("mara.studio", True)
    assert now["youtube"]["id"] != youtube["id"] and now["youtube"]["handle"] == "another", "another account is a new social"
    assert listed(upload, other) == [elsewhere], "another project's social is its own"

    requests = len(fake.requests)
    listed(upload, film)
    assert len(fake.requests) == requests, "listing reads the database alone"
    del fake.profiles[profile]
    assert [one["network"] for one in sync(upload, film).json()["socials"]] == ["discord"], "a profile gone is nothing connected"
    assert sync(upload, film, "bob-token").status_code == 404


def test_sync_keeps_a_project_within_its_socials_and_only_lists_where_upload_post_is_off(upload):
    film = new_project(upload.client)["id"]
    for index in range(MAX_SOCIALS - 1):
        paste(upload, film, upload.discord.add(channel=str(222222222222222222 + index)), f"#{index}")
    assert connect(upload, film, "instagram").status_code == 200
    profile = f"moody-{film}"
    upload.upload.connect(profile, "instagram", "one")
    upload.upload.connect(profile, "tiktok", "two")
    networks = [one["network"] for one in sync(upload, film).json()["socials"]]
    assert len(networks) == MAX_SOCIALS and networks.count("instagram") == 1 and "tiktok" not in networks
    refused = connect(upload, film, "youtube")
    assert refused.status_code == 409 and str(MAX_SOCIALS) in refused.json()["detail"]
    assert connect(upload, film, "instagram").status_code == 200, "a network connected already may be connected again"

    upload.sessions.config = replace(upload.sessions.config, upload_post_key="")
    requests = len(upload.upload.requests)
    assert len(sync(upload, film).json()["socials"]) == MAX_SOCIALS and len(upload.upload.requests) == requests


def test_disconnecting_disconnects_the_account_on_upload_post_and_forgets_it_and_there_is_no_public_test_post(upload):
    film = new_project(upload.client)["id"]
    tiktok = connected(upload, film, "tiktok", "mara")
    tested = upload.client.post(f"{base(film)}/{tiktok['id']}/test", headers=auth("alice-token"))
    assert tested.status_code == 400 and "public" in tested.json()["detail"] and upload.upload.posts == []
    assert upload.client.delete(f"{base(film)}/{tiktok['id']}", headers=auth("bob-token")).status_code == 404
    assert upload.client.delete(f"{base(film)}/{tiktok['id']}", headers=auth("alice-token")).status_code == 204
    assert upload.upload.disconnected == [(f"moody-{film}", "tiktok")] and listed(upload, film) == []

    youtube = connected(upload, film, "youtube", "@mara")
    upload.upload.refusing = (500, {"message": "down"})
    assert upload.client.delete(f"{base(film)}/{youtube['id']}", headers=auth("alice-token")).status_code == 204
    assert listed(upload, film) == [], "a disconnect Upload-Post does not take forgets the social all the same"


def test_deleting_a_project_deletes_its_upload_post_profile_and_no_other(upload):
    client = upload.client
    film, other = new_project(client)["id"], new_project(client)["id"]
    connected(upload, film, "instagram", "mara")
    connected(upload, other, "instagram", "other")
    assert client.delete(f"/v1/projects/{film}", headers=auth("alice-token")).status_code == 204
    assert upload.upload.deleted == [f"moody-{film}"] and f"moody-{other}" in upload.upload.profiles

    upload.upload.refusing = (500, {"message": "down"})
    assert client.delete(f"/v1/projects/{other}", headers=auth("alice-token")).status_code == 204, (
        "a profile Upload-Post does not delete keeps no project"
    )


def keep(studio: SimpleNamespace, project_id: str, tag: str, *files: tuple[str, bytes, str]) -> None:
    """A library entry under a tag whose media are the files, newest first."""
    library = f"/v1/projects/{project_id}/library"
    entry = studio.client.post(library, headers=auth("alice-token"), json={"section": "Props", "name": tag, "tag": tag}).json()["asset"]
    for name, data, kind in reversed(files):
        kept = studio.client.post(f"{library}/{entry['id']}/media", headers=auth("alice-token"), files={"file": (name, data, kind)})
        assert kept.status_code == 200, kept.text


def post(studio: SimpleNamespace, project_id: str, **arguments: Any) -> dict[str, Any]:
    """Have the agent call social_post once in a turn, and return its result."""
    call = use("social_post", **arguments)
    studio.model.script(reply(call), reply(say("Done.")))
    message(studio.client, project_id, "Post it")
    return tool_results(studio.model.requests[-1])[call["id"]]


def test_the_agent_posts_a_video_to_youtube_with_its_title_and_waits_for_the_link(upload):
    fake = upload.upload
    film = new_project(upload.client)
    keep(upload, film["id"], "teaser", ("teaser.mp4", b"FILM", "video/mp4"))
    youtube = connected(upload, film["id"], "youtube", "@mara")
    fake.statuses = [
        {"status": "queued", "results": []},
        {"status": "processing", "results": []},
        {"status": "completed", "results": [{"platform": "youtube", "success": True, "message": "Published",
                                             "url": "https://www.youtube.com/watch?v=abc"}]},
    ]

    untitled = post(upload, film["id"], social=youtube["id"], text="Behind the scenes", files=[{"tag": "@teaser"}])
    assert untitled["is_error"] and "needs a title" in untitled["content"] and fake.posts == []

    result = post(upload, film["id"], social=youtube["id"], text="Behind the scenes", title="Mara: the teaser",
                  privacy="unlisted", files=[{"tag": "@teaser"}])
    assert not result.get("is_error"), result
    (sent,) = fake.posts
    assert sent["path"] == "/api/upload" and sent["files"] == [("video", "teaser.mp4", b"FILM")]
    assert sent["fields"] == {"user": f"moody-{film['id']}", "platform[]": "youtube", "async_upload": "true",
                              "title": "Mara: the teaser", "description": "Behind the scenes", "privacyStatus": "unlisted"}
    said_back = json.loads(result["content"])
    assert said_back["url"] == "https://www.youtube.com/watch?v=abc" and "status" not in said_back
    assert fake.slept == [uploadpost.POLL_SECONDS] * 2, "the status is read every few seconds until it is done"
    started = [e["data"] for e in events(upload.client, film["id"])["events"] if e["kind"] == "tool_start"]
    assert started[-1]["title"] == "Posting to @mara on YouTube"


def test_the_agent_posts_images_to_instagram_and_reports_one_still_publishing_at_the_bound(upload):
    fake = upload.upload
    film = new_project(upload.client)
    keep(upload, film["id"], "stills", ("one.jpg", b"ONE", "image/jpeg"))
    keep(upload, film["id"], "more", ("two.png", b"TWO", "image/png"))
    instagram = connected(upload, film["id"], "instagram", "mara.films")
    fake.statuses = [{"status": "in_progress", "results": []}]

    result = post(upload, film["id"], social=instagram["id"], text="Stills from the set",
                  files=[{"tag": "@stills"}, {"tag": "@more"}])
    assert not result.get("is_error"), result
    (sent,) = fake.posts
    assert sent["path"] == "/api/upload_photos"
    assert sent["files"] == [("photos[]", "one.jpg", b"ONE"), ("photos[]", "two.png", b"TWO")]
    assert sent["fields"]["description"] == "Stills from the set" and "privacy_level" not in sent["fields"]
    said_back = json.loads(result["content"])
    assert said_back["status"] == "publishing" and said_back["request_id"] == "req-1" and said_back["url"] is None
    assert sum(fake.slept) <= uploadpost.WAIT_SECONDS, "the wait is bounded"


def test_a_post_answered_at_once_and_one_the_network_refuses_are_told_as_they_are(upload):
    fake = upload.upload
    film = new_project(upload.client)
    keep(upload, film["id"], "teaser", ("teaser.mp4", b"FILM", "video/mp4"))
    tiktok = connected(upload, film["id"], "tiktok", "mara")
    fake.answer_at_once = {"tiktok": {"success": True, "url": "https://www.tiktok.com/@mara/video/1"}}
    result = post(upload, film["id"], social=tiktok["id"], text="New cut", privacy="private", files=[{"tag": "@teaser"}])
    assert json.loads(result["content"])["url"] == "https://www.tiktok.com/@mara/video/1" and fake.slept == []
    assert fake.posts[-1]["fields"]["title"] == "New cut" and fake.posts[-1]["fields"]["privacy_level"] == "SELF_ONLY"

    fake.answer_at_once = {"tiktok": {"success": False, "error": "Your TikTok account does not allow this privacy level."}}
    refused = post(upload, film["id"], social=tiktok["id"], text="New cut", files=[{"tag": "@teaser"}])
    assert refused["is_error"] and "TikTok refused the post" in refused["content"]
    fake.answer_at_once = None
    fake.refusing = (403, {"success": False, "message": "TikTok is not available on your plan."})
    refused = post(upload, film["id"], social=tiktok["id"], text="New cut", files=[{"tag": "@teaser"}])
    assert refused["is_error"] and "plan does not allow it: TikTok is not available" in refused["content"]


def test_the_agent_is_refused_a_file_the_network_does_not_take_and_a_social_that_needs_reconnecting(upload):
    fake = upload.upload
    film = new_project(upload.client)
    keep(upload, film["id"], "notes", ("notes.txt", b"TEXT", "text/plain"))
    keep(upload, film["id"], "still", ("still.png", b"PNG", "image/png"))
    keep(upload, film["id"], "teaser", ("teaser.mp4", b"FILM", "video/mp4"))
    tiktok = connected(upload, film["id"], "tiktok", "mara")
    instagram = connected(upload, film["id"], "instagram", "mara", reauth_required=True)

    for arguments, words in (
        ({"social": tiktok["id"], "files": [{"tag": "@notes"}]}, "not notes.txt"),
        ({"social": tiktok["id"], "files": [{"tag": "@still"}]}, "not still.png"),
        ({"social": tiktok["id"], "files": [{"tag": "@teaser"}, {"tag": "@teaser"}]}, "one video"),
        ({"social": tiktok["id"], "files": [{"tag": "@teaser"}], "privacy": "unlisted"}, "no unlisted"),
        ({"social": tiktok["id"]}, "give its files"),
        ({"social": instagram["id"], "files": [{"tag": "@teaser"}]}, "reconnect it in the Socials panel"),
    ):
        result = post(upload, film["id"], text="Hi", **arguments)
        assert result["is_error"] and words in result["content"], (arguments, result)
    assert fake.posts == []


def test_the_agent_neither_lists_nor_posts_to_an_account_connected_in_another_project(upload):
    fake = upload.upload
    film, other = new_project(upload.client), new_project(upload.client)
    keep(upload, other["id"], "teaser", ("teaser.mp4", b"FILM", "video/mp4"))
    instagram = connected(upload, film["id"], "instagram", "mara")
    result = post(upload, other["id"], social=instagram["id"], text="Hi", files=[{"tag": "@teaser"}])
    assert result["is_error"] and "No social of this project" in result["content"] and fake.posts == []


def test_a_post_waits_for_the_person_who_is_told_where_it_goes_and_how_public_it_is(upload):
    film = new_project(upload.client, asks=True)
    tiktok = connected(upload, film["id"], "tiktok", "mara")
    keep_teaser(upload, film["id"])
    call = use("social_post", social=tiktok["id"], text="Hi", privacy="private", files=[{"tag": "@teaser"}])
    upload.model.script(reply(call), reply(say("Not posted.")))
    waiter = answering(upload, film["id"], "deny")
    message(upload.client, film["id"], "Post it privately")
    waiter.join()
    asked = next(e["data"] for e in events(upload.client, film["id"])["events"] if e["kind"] == "approval")
    assert asked["title"] == "Posting to @mara on TikTok" and asked["detail"] == "A private post with 1 file, in your name."
    assert upload.upload.posts == []


def test_the_projects_state_names_each_socials_network_and_one_that_needs_reconnecting(upload):
    film = new_project(upload.client)
    instagram = connected(upload, film["id"], "instagram", "mara", display_name="Mara", reauth_required=True)
    youtube = connected(upload, film["id"], "youtube", "@mara", display_name="Mara TV")
    upload.model.script(reply(say("Hello.")))
    message(upload.client, film["id"], "Hi")
    _, state = said(upload.model.requests[0])
    assert f"{instagram['id']} (Instagram: Mara, needs reconnecting)" in state and f"{youtube['id']} (YouTube: Mara TV)" in state


def test_connecting_x_asks_upload_post_for_a_page_that_connects_x_alone(upload):
    film = new_project(upload.client, name="Mara")["id"]
    assert connect(upload, film, "x").status_code == 200
    (page,) = upload.upload.pages
    assert page["platforms"] == ["x"] and page["connect_title"] == "Connect X to Moody"
    assert parse_qs(urlsplit(page["redirect_url"]).query)["network"] == ["x"]
    upload.sessions.config = replace(upload.sessions.config, upload_post_key="")
    off = connect(upload, film, "x")
    assert off.status_code == 503 and "X is not switched on" in off.json()["detail"]


def test_sync_adds_an_x_account_with_its_profile_link_and_disconnecting_it_disconnects_x_alone(upload):
    film = new_project(upload.client)["id"]
    instagram = connected(upload, film, "instagram", "mara.films")
    x = connected(upload, film, "x", "marafilms", display_name="Mara Films", external_id="1446")
    assert (x["network"], x["name"], x["handle"], x["url"], x["via"]) == (
        "x", "Mara Films", "marafilms", "https://x.com/marafilms", "upload-post"
    )
    assert connected(upload, film, "x", "marafilms", display_name="Mara Films", external_id="1446")["id"] == x["id"]
    tested = upload.client.post(f"{base(film)}/{x['id']}/test", headers=auth("alice-token"))
    assert tested.status_code == 400 and "public" in tested.json()["detail"] and upload.upload.posts == []
    assert upload.client.delete(f"{base(film)}/{x['id']}", headers=auth("alice-token")).status_code == 204
    assert upload.upload.disconnected == [(f"moody-{film}", "x")] and listed(upload, film) == [instagram]


def test_the_agent_posts_text_alone_to_x_through_the_text_endpoint(upload):
    fake = upload.upload
    film = new_project(upload.client)
    x = connected(upload, film["id"], "x", "marafilms")
    fake.answer_at_once = {"x": {"success": True, "url": "https://x.com/marafilms/status/1"}}
    result = post(upload, film["id"], social=x["id"], text="The teaser is out tonight.")
    assert not result.get("is_error"), result
    (sent,) = fake.posts
    assert sent["path"] == "/api/upload_text" and sent["files"] == []
    assert sent["fields"] == {"user": f"moody-{film['id']}", "platform[]": "x", "async_upload": "true",
                              "title": "The teaser is out tonight."}, "never x_long_text_as_post, which threads nothing"
    said_back = json.loads(result["content"])
    assert said_back["url"] == "https://x.com/marafilms/status/1" and said_back["files"] == []
    started = [e["data"] for e in events(upload.client, film["id"])["events"] if e["kind"] == "tool_start"]
    assert started[-1]["title"] == "Posting to @marafilms on X"


def test_the_agent_posts_up_to_four_images_to_x_as_photos_and_one_video_as_a_video(upload):
    fake = upload.upload
    film = new_project(upload.client)
    stills = [(f"still{index}.{kind}", f"S{index}".encode(), "image/png") for index, kind in enumerate(("jpg", "png", "gif", "webp"))]
    for name, data, kind in stills:
        keep(upload, film["id"], name.split(".")[0], (name, data, kind))
    keep(upload, film["id"], "teaser", ("teaser.mp4", b"FILM", "video/mp4"))
    x = connected(upload, film["id"], "x", "marafilms")
    fake.answer_at_once = {"x": {"success": True, "url": "https://x.com/marafilms/status/2"}}

    one = post(upload, film["id"], social=x["id"], text="A still", files=[{"tag": "@still0"}])
    four = post(upload, film["id"], social=x["id"], text="Stills", files=[{"tag": f"@still{index}"} for index in range(4)])
    video = post(upload, film["id"], social=x["id"], files=[{"tag": "@teaser"}])
    assert not any(result.get("is_error") for result in (one, four, video)), (one, four, video)
    first, second, third = fake.posts
    assert first["path"] == "/api/upload_photos" and first["files"] == [("photos[]", "still0.jpg", b"S0")]
    assert first["fields"]["title"] == "A still"
    assert second["path"] == "/api/upload_photos" and [name for _, name, _ in second["files"]] == [one[0] for one in stills]
    assert third["path"] == "/api/upload" and third["files"] == [("video", "teaser.mp4", b"FILM")]
    assert "title" not in third["fields"], "a video without text carries no words"


def test_an_x_post_is_refused_before_any_upload_for_too_many_images_a_mix_no_words_281_characters_a_title_or_privacy(upload):
    fake = upload.upload
    film = new_project(upload.client)
    for index in range(5):
        keep(upload, film["id"], f"still{index}", (f"still{index}.jpg", b"S", "image/jpeg"))
    keep(upload, film["id"], "teaser", ("teaser.mp4", b"FILM", "video/mp4"))
    x = connected(upload, film["id"], "x", "marafilms")
    for arguments, words in (
        ({"text": "Stills", "files": [{"tag": f"@still{index}"} for index in range(5)]}, "up to 4 images; this has 5"),
        ({"text": "Both", "files": [{"tag": "@still0"}, {"tag": "@teaser"}]}, "one video, or images alone"),
        ({"text": "  "}, "needs its words"),
        ({"text": "a" * 281}, "holds 280 characters; this has 281"),
        ({"text": "Hi", "title": "A title"}, "X has no title"),
        ({"text": "Hi", "privacy": "private"}, "X posts are public"),
        ({"text": "Hi", "privacy": "unlisted"}, "X posts are public"),
    ):
        result = post(upload, film["id"], social=x["id"], **arguments)
        assert result["is_error"] and words in result["content"], (arguments, result)
    assert fake.posts == []
    fake.answer_at_once = {"x": {"success": True, "url": "https://x.com/marafilms/status/3"}}
    assert not post(upload, film["id"], social=x["id"], text="a" * 280).get("is_error"), "280 characters is one post"
    assert fake.posts[0]["fields"]["title"] == "a" * 280


def test_x_refusing_past_its_daily_limit_or_without_confirming_the_post_is_said_plainly(upload):
    fake = upload.upload
    film = new_project(upload.client)
    x = connected(upload, film["id"], "x", "marafilms")
    fake.answer_at_once = {"x": {"success": False, "retryable": False, "error_code": "x_daily_budget_reached",
                                 "error": "Daily X budget of your plan reached."}}
    refused = post(upload, film["id"], social=x["id"], text="Hi")
    assert refused["is_error"] and "X's daily post limit is reached" in refused["content"]
    fake.answer_at_once = None
    fake.refusing = (429, {"success": False, "error_code": "x_daily_write_limit", "limit": 20, "retry_after": 3600})
    refused = post(upload, film["id"], social=x["id"], text="Hi")
    assert refused["is_error"] and "X's daily post limit is reached" in refused["content"]
    fake.statuses = [{"status": "failed", "results": [{"platform": "x", "success": False, "error_code": "x_unknown_outcome",
                                                       "error": "X did not confirm the post."}]}]
    unknown = post(upload, film["id"], social=x["id"], text="Hi")
    assert unknown["is_error"] and "may or may not have gone out" in unknown["content"]
    assert "Check the account on X before posting again" in unknown["content"]
    assert len(fake.posts) == 2, "a post X did not confirm is never sent again"


def test_a_text_alone_post_to_x_asks_the_person_without_counting_files(upload):
    film = new_project(upload.client, asks=True)
    x = connected(upload, film["id"], "x", "marafilms")
    call = use("social_post", social=x["id"], text="Out tonight")
    upload.model.script(reply(call), reply(say("Not posted.")))
    waiter = answering(upload, film["id"], "deny")
    message(upload.client, film["id"], "Post it on X")
    waiter.join()
    asked = next(e["data"] for e in events(upload.client, film["id"])["events"] if e["kind"] == "approval")
    assert asked["title"] == "Posting to @marafilms on X" and asked["detail"] == "A post everyone there sees, in your name."
    assert upload.upload.posts == []


def test_the_projects_state_says_x_takes_text_alone_only_where_an_x_account_is_connected(upload):
    film = new_project(upload.client)
    connected(upload, film["id"], "instagram", "mara")
    upload.model.script(reply(say("Hello.")), reply(say("Hello again.")))
    message(upload.client, film["id"], "Hi")
    assert "X takes text alone" not in said(upload.model.requests[0])[1]
    x = connected(upload, film["id"], "x", "marafilms", display_name="Mara")
    message(upload.client, film["id"], "Hi")
    _, state = said(upload.model.requests[-1])
    assert f"{x['id']} (X: Mara)" in state and "(X: Mara); X takes text alone\n" in state


def test_an_account_on_another_projects_profile_is_offered_to_sign_in_to_here_and_never_copied(upload):
    client = upload.client
    upload.upload.room = 3
    film, other, fresh = new_project(client)["id"], new_project(client)["id"], new_project(client)["id"]
    instagram = connected(upload, film, "instagram", "mara")
    connected(upload, other, "tiktok", "mara", reauth_required=True)
    renders = paste(upload, film, upload.discord.add(), "#renders").json()["social"]

    offers = client.get(f"{base(fresh)}/elsewhere", headers=auth("alice-token")).json()["socials"]
    assert [(one["network"], one["handle"], one["way"]) for one in offers] == [("discord", None, "copy"), ("instagram", "mara", "sign-in")], (
        "an account its network asks to sign in to again is not offered"
    )
    refused = client.post(f"{base(fresh)}/elsewhere", headers=auth("alice-token"), json={"ids": [renders["id"], instagram["id"]]})
    assert refused.status_code == 409 and "Connect it here with Instagram" in refused.json()["detail"]
    assert listed(upload, fresh) == [], "nothing is added unless all of it can be"

    connected(upload, fresh, "instagram", "someone-else", external_id="instagram-other")
    offers = client.get(f"{base(fresh)}/elsewhere", headers=auth("alice-token")).json()["socials"]
    assert [one["network"] for one in offers] == ["discord"], "a project's profile holds one account of a network"
