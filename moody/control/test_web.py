# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""An Unreal project on the web: its publish from the machine, its link, the turn-end sync, and the play site.

A publish runs the machine's command (`selkies-modal-unreal-tool web-publish`),
which the stand-in launcher answers with the JSON object the machine prints,
and the job that runs it runs inline (`InlineJobs`). The play site is run on a
temporary folder laid out as the workspace Volume is, with a lookup of its
own: no Modal and no database. Run with `pytest moody/control`.
"""

from __future__ import annotations

import html
import json
import os
import threading
import time
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import anyio
import pytest
from fastapi.testclient import TestClient

import agent as agent_module
from playsite import CHUNK, Reloading, create_site
from service import GAME_UNSHARED, START_TO_PUBLISH, Refused, unreal_copyright, unreal_trademark
from test_api import (
    PLAY,
    SITE,
    auth,
    message,
    new_project,
    reply,
    running_unreal,
    say,
    studio,
    tool_results,
    unreal_for_everyone,
    use,
)

# The backends a test runs on, which pytest finds by name in this module
__all__ = ["studio", "unreal_for_everyone"]

SHARE = "Ab3_-x9QzRt7LmN2pK8wYv"
OTHER = "Zz9_-x9QzRt7LmN2pK8wYv"
BUILD = "20261206-181500"
USER = "0f8fad5b-d9cb-469f-a165-70867728950e"
PROJECT = "7c9e6679-7425-40de-944b-e07fc1f90ae7"
# A file larger than one chunk, so it is streamed in pieces
LARGE = CHUNK * 2 + 123


def published(build: str = BUILD, changed: bool = True, seconds: float = 212.4, size: int = 310123456) -> tuple[int, str]:
    """What the machine's publish prints and exits with, its JSON object on the last line of its output."""
    answer = {"ok": True, "changed": changed, "build": build}
    if changed:
        answer.update(seconds=seconds, bytes=size, files=41)
    return 0, f"cooking...\npackaging...\n{json.dumps(answer)}\n"


def failed(error: str) -> tuple[int, str]:
    return 0, json.dumps({"ok": False, "error": error, "log": "/home/ubuntu/workspace/web/x/publish.log"}) + "\n"


def web(studio: Any, project_id: str, token: str = "alice-token") -> dict[str, Any]:
    answered = studio.client.get(f"/v1/projects/{project_id}/web", headers=auth(token))
    assert answered.status_code == 200, answered.text
    return answered.json()


def publish(studio: Any, project_id: str) -> Any:
    return studio.client.post(f"/v1/projects/{project_id}/web/publish", headers=auth("alice-token"))


def publishes(studio: Any) -> list[str]:
    return [command for _, command in studio.launcher.commands if "web-publish" in command]


# The publish


def test_only_an_unreal_project_is_published_and_only_while_its_machine_runs(studio, unreal_for_everyone):
    client = studio.client
    film = new_project(client)
    three = new_project(client, discipline="games", format="Three.js game")
    for other in (film, three):
        assert publish(studio, other["id"]).status_code == 409
        assert client.get(f"/v1/projects/{other['id']}/web", headers=auth("alice-token")).status_code == 409
    idle = new_project(client, name="Idle", discipline="games", format="Unreal Engine game")
    refused = publish(studio, idle["id"])
    assert refused.status_code == 409 and refused.json()["detail"] == START_TO_PUBLISH == "Start Unreal Engine to publish."
    answer = web(studio, idle["id"])
    assert (answer["share"], answer["url"], answer["build"]) == (None, None, None) and answer["now"] > 0
    assert publish(studio, idle["id"]).status_code == 409 and not publishes(studio), "nothing ran on any machine"
    game, _, _ = running_unreal(studio)
    assert client.post(f"/v1/projects/{game['id']}/web/publish", headers=auth("bob-token")).status_code == 404
    assert client.get(f"/v1/projects/{game['id']}/web", headers=auth("bob-token")).status_code == 404


def test_a_publish_that_succeeds_goes_live_with_its_build_and_makes_the_link_once(studio, unreal_for_everyone):
    game, _, sandbox = running_unreal(studio)
    studio.launcher.answers.append(("web-publish", published()))
    started = publish(studio, game["id"])
    assert started.status_code == 202, started.text
    assert publishes(studio) == [f"selkies-modal-unreal-tool web-publish --project-id {game['id']}"]
    assert studio.launcher.commands[-1][0] == sandbox
    answer = web(studio, game["id"])
    build = answer["build"]
    assert build["state"] == "live" and build["id"] == BUILD and build["seconds"] == 212.4 and build["bytes"] == 310123456
    assert build["at"] >= build["started"] and "error" not in build
    share = answer["share"]
    assert len(share) == 22 and answer["url"] == f"{SITE}/play/{share}"

    studio.launcher.answers.insert(0, ("web-publish", published("20261206-190000")))
    publish(studio, game["id"])
    again = web(studio, game["id"])
    assert again["build"]["id"] == "20261206-190000" and again["share"] == share, "the link follows the project's newest build"


def test_a_link_shared_before_the_first_publish_is_the_one_the_publish_keeps(studio, unreal_for_everyone):
    game, _, _ = running_unreal(studio)
    shared = studio.client.post(f"/v1/projects/{game['id']}/game/share", headers=auth("alice-token")).json()
    studio.launcher.answers.append(("web-publish", published()))
    publish(studio, game["id"])
    assert web(studio, game["id"])["share"] == shared["share"]


def test_a_failed_publish_keeps_the_build_the_link_plays_and_says_why(studio, unreal_for_everyone):
    game, _, _ = running_unreal(studio)
    studio.launcher.answers.append(("web-publish", published()))
    publish(studio, game["id"])
    share = web(studio, game["id"])["share"]
    studio.launcher.answers.insert(0, ("web-publish", failed("The game did not build: fix the Blueprint errors and try again.")))
    publish(studio, game["id"])
    build = web(studio, game["id"])["build"]
    assert build["state"] == "failed" and build["error"] == "The game did not build: fix the Blueprint errors and try again."
    assert build["id"] == BUILD, "the link still plays the last good build"
    assert studio.client.get(f"/v1/play/{share}").json()["web"] == f"{PLAY}/{share}/"


def test_a_publish_the_machine_never_answers_fails_in_a_sentence_and_makes_no_link(studio, unreal_for_everyone):
    game, _, _ = running_unreal(studio)
    studio.launcher.answers.append(("web-publish", (127, "bash: selkies-modal-unreal-tool: command not found\n")))
    publish(studio, game["id"])
    answer = web(studio, game["id"])
    assert answer["build"]["state"] == "failed" and answer["build"]["id"] is None
    assert answer["build"]["error"] == "Publishing did not finish on the machine. Try again."
    assert answer["share"] is None, "no link before a build is live"


def test_a_second_publish_while_one_is_under_way_starts_nothing_until_the_first_is_stale(studio, unreal_for_everyone, monkeypatch):
    game, _, _ = running_unreal(studio)
    spawned: list[tuple[str, bool, str | None]] = []
    monkeypatch.setattr(studio.jobs, "publish", lambda *called: spawned.append(called))
    first = publish(studio, game["id"]).json()
    second = publish(studio, game["id"]).json()
    assert first["build"]["state"] == second["build"]["state"] == "building"
    assert second["build"]["started"] == first["build"]["started"] and len(spawned) == 1, "one publish starts"
    assert spawned == [(game["id"], False, first["build"]["started"])]

    long_ago = (datetime.now(timezone.utc) - timedelta(hours=1)).strftime("%Y-%m-%dT%H:%M:%SZ")
    studio.store.tables["projects"][game["id"]]["web_build"]["started"] = long_ago
    taken = publish(studio, game["id"]).json()
    assert len(spawned) == 2 and taken["build"]["started"] > long_ago, "a publish that lost its worker is taken over"
    stale_job = studio.sessions.publish_web(game["id"], False, long_ago)
    assert stale_job["build"]["started"] == taken["build"]["started"] and not publishes(studio), "a replaced publish runs nothing"


def test_a_publish_whose_machine_stopped_before_its_job_ran_ends_failed(studio, unreal_for_everyone, monkeypatch):
    game, engine, _ = running_unreal(studio)
    spawned: list[tuple[str, bool, str | None]] = []
    monkeypatch.setattr(studio.jobs, "publish", lambda *called: spawned.append(called))
    publish(studio, game["id"])
    studio.store.sessions[engine["id"]]["status"] = "ended"
    with pytest.raises(Refused):
        studio.sessions.publish_web(*spawned[0])
    build = web(studio, game["id"])["build"]
    assert build["state"] == "failed" and build["error"] == START_TO_PUBLISH


def test_a_publish_that_finds_the_project_unchanged_leaves_it_live_on_its_build(studio, unreal_for_everyone):
    game, _, _ = running_unreal(studio)
    studio.launcher.answers.append(("web-publish", published()))
    publish(studio, game["id"])
    studio.store.tables["projects"][game["id"]]["web_build"]["started"] = "2026-12-06T18:15:00Z"
    live = web(studio, game["id"])["build"]
    studio.launcher.answers.insert(0, ("web-publish", published(changed=False)))
    studio.sessions.publish_web(game["id"], if_changed=True)
    assert publishes(studio)[-1].endswith("--if-changed")
    after = web(studio, game["id"])["build"]
    assert after["started"] > live["started"], "the record keeps the started of the publish that found it unchanged"
    assert {**after, "started": live["started"]} == live, "nothing was built, so nothing else of the record moves"


def test_a_publish_that_goes_live_keeps_the_build_it_replaced_as_previous(studio, unreal_for_everyone):
    game, _, _ = running_unreal(studio)
    studio.launcher.answers.append(("web-publish", published()))
    publish(studio, game["id"])
    assert web(studio, game["id"])["build"]["previous"] is None, "the first build replaces none"
    studio.launcher.answers.insert(0, ("web-publish", published("20261206-190000")))
    publish(studio, game["id"])
    assert web(studio, game["id"])["build"]["previous"] == BUILD
    studio.launcher.answers.insert(0, ("web-publish", failed("It did not build.")))
    publish(studio, game["id"])
    build = web(studio, game["id"])["build"]
    assert (build["id"], build["previous"]) == ("20261206-190000", BUILD), "a failure moves neither build"
    share = web(studio, game["id"])["share"]
    owner = studio.store.tables["projects"][game["id"]]["user_id"]
    folder = f"users/{owner}/web/{game['id']}"
    assert studio.sessions.shared_web(share) == (f"{folder}/20261206-190000", f"{folder}/{BUILD}")
    assert studio.sessions.shared_name(share) == game["name"], "the site credits Epic's engine under the game's own name"


def test_each_publish_names_the_builds_the_link_serves_so_the_machine_never_deletes_them(studio, unreal_for_everyone):
    game, _, _ = running_unreal(studio)
    studio.launcher.answers.append(("web-publish", published()))
    publish(studio, game["id"])
    assert "--keep" not in publishes(studio)[-1], "a first publish serves no build yet"
    studio.launcher.answers.insert(0, ("web-publish", published("20261206-190000")))
    publish(studio, game["id"])
    assert publishes(studio)[-1].endswith(f"--keep {BUILD}")
    studio.launcher.answers.insert(0, ("web-publish", failed("It did not build.")))
    publish(studio, game["id"])
    studio.launcher.answers.insert(0, ("web-publish", published("20261206-200000")))
    publish(studio, game["id"])
    assert publishes(studio)[-1].endswith(f"--keep 20261206-190000 --keep {BUILD}"), "a failure leaves both served builds kept"
    studio.store.tables["projects"][game["id"]]["web_build"] = {
        **studio.store.tables["projects"][game["id"]]["web_build"], "previous": "; rm -rf /",
    }
    studio.launcher.answers.insert(0, ("web-publish", published("20261206-210000")))
    publish(studio, game["id"])
    assert publishes(studio)[-1].endswith("--keep 20261206-200000"), "only a build id's shape reaches the command line"


def test_a_sync_never_shares_again_a_project_whose_owner_stopped_sharing_it(studio, unreal_for_everyone, monkeypatch):
    game, _, _ = running_unreal(studio)
    studio.launcher.answers.append(("web-publish", published()))
    publish(studio, game["id"])
    assert studio.client.delete(f"/v1/projects/{game['id']}/game/share", headers=auth("alice-token")).status_code == 204
    spawned: list[tuple[str, bool, str | None]] = []
    monkeypatch.setattr(studio.jobs, "publish", lambda *called: spawned.append(called))
    assert studio.sessions.sync_web(game["id"]) is False and spawned == []
    studio.launcher.answers.insert(0, ("web-publish", published("20261206-190000")))
    studio.sessions.publish_web(game["id"], if_changed=True)
    assert web(studio, game["id"])["share"] is None, "a sync that builds anew still makes no link"


# The links


def test_the_play_route_answers_an_unreal_link_with_its_web_build_once_live_and_forgets_a_stopped_one_at_once(studio, unreal_for_everyone):
    client = studio.client
    game, _, _ = running_unreal(studio)
    share = client.post(f"/v1/projects/{game['id']}/game/share", headers=auth("alice-token")).json()["share"]
    played = client.get(f"/v1/play/{share}").json()
    assert set(played) == {"name", "game", "web", "unreal", "now"} and played["unreal"] is True and played["game"] is None and played["web"] is None
    assert studio.sessions.shared_web(share) is None, "no build is live yet"
    studio.sessions._played.forget(share)
    studio.launcher.answers.append(("web-publish", published()))
    publish(studio, game["id"])
    studio.sessions._played.forget(share)
    assert client.get(f"/v1/play/{share}").json()["web"] == f"{PLAY}/{share}/"
    owner = studio.store.tables["projects"][game["id"]]["user_id"]
    assert studio.sessions.shared_web(share) == (f"users/{owner}/web/{game['id']}/{BUILD}", None)

    assert client.delete(f"/v1/projects/{game['id']}/game/share", headers=auth("alice-token")).status_code == 204
    gone = client.get(f"/v1/play/{share}")
    assert gone.status_code == 404 and gone.json()["detail"] == GAME_UNSHARED
    studio.sessions._served.kept.clear()
    assert studio.sessions.shared_web(share) is None, "once its kept answer expires, the site no longer serves the link"


def test_the_site_lookup_serves_no_other_kind_of_project_and_never_looks_up_a_malformed_id(studio, monkeypatch):
    client, store = studio.client, studio.store
    three = new_project(client, discipline="games", format="Three.js game")
    share = client.post(f"/v1/projects/{three['id']}/game/share", headers=auth("alice-token")).json()["share"]
    store.tables["projects"][three["id"]]["web_build"] = {"state": "live", "id": BUILD}
    assert studio.sessions.shared_web(share) is None, "a Three.js game is played by the play route, not served"
    reads: list[dict[str, str]] = []
    real_rows = store.rows
    monkeypatch.setattr(store, "rows", lambda table, **query: reads.append(query) or real_rows(table, **query))
    for asked in ("short", "../../etc/passwd", SHARE + "x"):
        assert studio.sessions.shared_web(asked) is None
    assert reads == []


# The turn's end


def test_a_turn_of_a_published_unreal_project_ends_by_starting_its_sync_and_a_failed_start_does_not_fail_it(studio, unreal_for_everyone, monkeypatch):
    game, engine, _ = running_unreal(studio)
    spawned: list[tuple[str, bool, str | None]] = []
    monkeypatch.setattr(studio.jobs, "publish", lambda *called: spawned.append(called))
    studio.model.script(reply(say("Hello.")))
    message(studio.client, game["id"], "Hi")
    assert spawned == [], "a project never published is not published by a turn"

    studio.store.tables["projects"][game["id"]].update(
        web_build={"state": "live", "id": BUILD, "started": "2026-12-06T18:15:00Z"}, game_share=SHARE)
    studio.model.script(reply(say("Changed.")))
    message(studio.client, game["id"], "Make the sky red")
    assert spawned == [(game["id"], True, None)]

    def broken(*called: Any) -> None:
        raise RuntimeError("Modal is unreachable")

    monkeypatch.setattr(studio.jobs, "publish", broken)
    studio.model.script(reply(say("Again.")))
    message(studio.client, game["id"], "And the sea")
    kinds = [row["kind"] for row in studio.store.tables["project_events"].values() if row["project_id"] == game["id"]]
    assert "error" not in kinds and studio.store.tables["projects"][game["id"]]["turn_id"] is None, "the turn ended as it would"

    monkeypatch.setattr(studio.jobs, "publish", lambda *called: spawned.append(called))
    studio.store.sessions[engine["id"]]["status"] = "ended"
    studio.model.script(reply(say("Stopped.")))
    message(studio.client, game["id"], "Bye")
    assert len(spawned) == 1, "with no machine running there is nothing to build on"


# The agent's tool


def test_unreal_publish_answers_with_the_link_the_time_and_the_size_or_the_reason_it_failed(studio, unreal_for_everyone, monkeypatch):
    monkeypatch.setattr(agent_module, "PUBLISH_POLL_SECONDS", 0.01)
    film = new_project(studio.client)
    game, _, _ = running_unreal(studio)
    studio.launcher.answers.append(("web-publish", published()))
    calls = [use("unreal_publish")]
    studio.model.script(reply(*calls), reply(say("Here is the link.")))
    message(studio.client, game["id"], "Give me a link to play it")
    result = tool_results(studio.model.requests[-1])[calls[0]["id"]]
    told = json.loads(result["content"])
    share = web(studio, game["id"])["share"]
    assert told == {"url": f"{SITE}/play/{share}", "build": BUILD, "took": "3 min 32 s", "size": "295.8 MB"}

    studio.launcher.answers.insert(0, ("web-publish", failed("The project has no default map: set one and try again.")))
    calls = [use("unreal_publish")]
    studio.model.script(reply(*calls), reply(say("It failed.")))
    message(studio.client, game["id"], "Update it")
    result = tool_results(studio.model.requests[-1])[calls[0]["id"]]
    assert result.get("is_error") and "The project has no default map: set one and try again." in result["content"]

    calls = [use("unreal_publish")]
    studio.model.script(reply(*calls), reply(say("Not Unreal.")))
    message(studio.client, film["id"], "Publish it")
    result = tool_results(studio.model.requests[-1])[calls[0]["id"]]
    assert result.get("is_error") and "Unreal project" in result["content"]


# The play site


def run(app: Any, path: str) -> list[dict[str, Any]]:
    """What the site sends for a GET of a path exactly as written, with no client between to normalize it."""
    sent: list[dict[str, Any]] = []
    scope = {"type": "http", "method": "GET", "path": path, "query_string": b"", "headers": [], "client": ("203.0.113.9", 4000)}

    async def receive() -> dict[str, Any]:
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(message: dict[str, Any]) -> None:
        sent.append(message)

    anyio.run(app, scope, receive, send)
    return sent


def asked(app: Any, path: str) -> tuple[int, dict[bytes, bytes], bytes]:
    """The status, headers, and body the site answers a GET of a path exactly as written with."""
    sent = run(app, path)
    start = next(message for message in sent if message["type"] == "http.response.start")
    body = b"".join(message.get("body", b"") for message in sent if message["type"] == "http.response.body")
    return start["status"], dict(start["headers"]), body


@pytest.fixture
def volume(tmp_path: Path) -> dict[str, Any]:
    """A workspace Volume with one live build and the site over it: what each file holds, and the lookups made."""
    root = tmp_path / "volume"
    user = root / "users" / USER
    build = user / "web" / PROJECT / BUILD
    (build / "sub").mkdir(parents=True)
    files = {
        "index.html": b"<!doctype html><script src=game.js></script>",
        "game.js": b"console.log('ready');",
        "sw.js": b"self.addEventListener('fetch', () => {});",
        "game.wasm": b"\0asm" + bytes(range(256)) * 40,
        "data.json": b'{"a": 1}',
        "app.webmanifest": b"{}",
        "Game.pak": os.urandom(LARGE),
        "Game.ucas": b"ucas",
        "icon.png": b"\x89PNG",
        "style.css": b"body{}",
        "sub/notes.txt": b"notes",
        ".secret": b"a dotfile",
    }
    for name, data in files.items():
        (build / name).write_bytes(data)
    (build / "game.wasm.br").write_bytes(b"brotli bytes of the wasm")
    (user / "private.txt").write_bytes(b"outside the build")
    (build / "out.js").symlink_to(user / "private.txt")
    # Another owner's build, which a link of this owner's must never reach
    theirs = root / "users" / "1b9d6bcd-bbfd-4b2d-9b5d-ab8dfbbd4bed" / "web" / PROJECT / BUILD
    theirs.mkdir(parents=True)
    (theirs / "index.html").write_bytes(b"theirs")
    (user / "web" / "planted").symlink_to(theirs)
    folders = {SHARE: f"users/{USER}/web/{PROJECT}/{BUILD}", OTHER: f"users/{USER}/web/planted"}
    looked: list[tuple[str, str]] = []

    def lookup(share: str, client: str) -> str | None:
        looked.append((share, client))
        if share == "Zz9_-x9QzRt7LmN2pK8wY0":
            raise Refused(429, "Too many requests. Try again in a minute.")
        return folders.get(share)

    site = create_site(root, lookup)
    return {"client": TestClient(site), "app": site, "files": files, "looked": looked, "build": build, "root": root}


def test_the_site_isolates_html_and_scripts_and_lets_every_file_be_embedded_cross_origin(volume):
    client = volume["client"]
    for path, isolated in (("/", True), ("/sw.js", True), ("/game.js", True), ("/game.wasm", False), ("/Game.pak", False)):
        answered = client.get(f"/{SHARE}{path}")
        assert answered.status_code == 200, path
        assert answered.headers["cross-origin-resource-policy"] == "cross-origin", path
        assert answered.headers["x-robots-tag"] == "noindex" and answered.headers["referrer-policy"] == "no-referrer"
        assert ("cross-origin-opener-policy" in answered.headers) is isolated, path
        if isolated:
            assert answered.headers["cross-origin-opener-policy"] == "same-origin"
            assert answered.headers["cross-origin-embedder-policy"] == "require-corp"
    assert client.get(f"/{SHARE}/").content == volume["files"]["index.html"]


def test_a_games_page_carries_epics_credits_under_its_name_in_its_body_and_no_other_file_changes(volume):
    page = b"<!doctype html><html><body><canvas id=canvas></canvas><script src=game.js></script></body></html>"
    (volume["build"] / "index.html").write_bytes(page)
    (volume["build"] / "index.html.br").write_bytes(b"brotli bytes of the page")
    folder = f"users/{USER}/web/{PROJECT}/{BUILD}"
    client = TestClient(create_site(volume["root"], lambda share, _: folder if share == SHARE else None, lambda share, _: "Ember & Ridge"))
    answered = client.get(f"/{SHARE}/", headers={"Accept-Encoding": "br"})
    text = answered.text
    year = time.gmtime().tm_year
    assert html.escape(unreal_trademark("Ember & Ridge")) in text and html.escape(unreal_copyright(year)) in text
    assert text.index("Ember &amp; Ridge uses Unreal") < text.rindex("</body>"), "the credits are inside the page's body"
    assert text.startswith(page[: page.rindex(b"</body>")].decode()), "Epic's page comes first, as it was built"
    assert "content-encoding" not in answered.headers, "the page the credits are in is never its sibling"
    assert answered.headers["cross-origin-embedder-policy"] == "require-corp"
    assert client.get(f"/{SHARE}/index.html").text == text
    assert client.get(f"/{SHARE}/", headers={"If-None-Match": answered.headers["etag"]}).status_code == 304
    assert client.head(f"/{SHARE}/").headers["content-length"] == str(len(answered.content))
    assert client.get(f"/{SHARE}/game.js").content == volume["files"]["game.js"], "every other file is served as it is"


def test_the_site_names_each_kind_of_file_by_its_content_type(volume):
    client = volume["client"]
    expected = {
        "index.html": "text/html; charset=utf-8", "game.js": "text/javascript", "game.wasm": "application/wasm",
        "data.json": "application/json", "app.webmanifest": "application/manifest+json", "Game.pak": "application/octet-stream",
        "Game.ucas": "application/octet-stream", "game.wasm.br": "application/octet-stream", "icon.png": "image/png",
        "style.css": "text/css", "sub/notes.txt": "text/plain; charset=utf-8",
    }
    for name, kind in expected.items():
        assert client.get(f"/{SHARE}/{name}").headers["content-type"] == kind, name


def test_the_site_revalidates_by_entity_tag_and_answers_a_matching_one_not_modified(volume):
    client = volume["client"]
    first = client.get(f"/{SHARE}/data.json")
    tag = first.headers["etag"]
    assert first.headers["cache-control"] == "no-cache" and first.headers["accept-ranges"] == "bytes"
    same = client.get(f"/{SHARE}/data.json", headers={"If-None-Match": tag})
    assert same.status_code == 304 and same.content == b"" and same.headers["etag"] == tag
    assert same.headers["cross-origin-resource-policy"] == "cross-origin"
    (volume["build"] / "data.json").write_bytes(b'{"a": 2, "b": 3}')
    changed = client.get(f"/{SHARE}/data.json", headers={"If-None-Match": tag})
    assert changed.status_code == 200 and changed.headers["etag"] != tag


def test_the_site_answers_a_range_with_its_raw_bytes_and_one_past_the_file_unsatisfiable(volume):
    client, wasm = volume["client"], volume["files"]["game.wasm"]
    ranged = client.get(f"/{SHARE}/game.wasm", headers={"Range": "bytes=10-19", "Accept-Encoding": "br"})
    assert ranged.status_code == 206 and ranged.content == wasm[10:20]
    assert ranged.headers["content-range"] == f"bytes 10-19/{len(wasm)}" and "content-encoding" not in ranged.headers
    tail = client.get(f"/{SHARE}/game.wasm", headers={"Range": "bytes=-5"})
    assert tail.status_code == 206 and tail.content == wasm[-5:]
    rest = client.get(f"/{SHARE}/game.wasm", headers={"Range": f"bytes={len(wasm) - 3}-"})
    assert rest.content == wasm[-3:]
    past = client.get(f"/{SHARE}/game.wasm", headers={"Range": f"bytes={len(wasm)}-"})
    assert past.status_code == 416 and past.headers["content-range"] == f"bytes */{len(wasm)}"
    several = client.get(f"/{SHARE}/game.wasm", headers={"Range": "bytes=0-1,5-6"})
    assert several.status_code == 200 and several.content == wasm, "several ranges are ignored for the whole file"


def test_the_site_answers_a_whole_file_with_its_brotli_sibling_only_where_the_client_takes_it(volume):
    client, wasm = volume["client"], volume["files"]["game.wasm"]
    compressed = client.get(f"/{SHARE}/game.wasm", headers={"Accept-Encoding": "gzip, deflate, br"})
    assert compressed.headers["content-encoding"] == "br" and compressed.headers["vary"] == "Accept-Encoding"
    assert compressed.headers["content-type"] == "application/wasm"
    # The test client would decode a Brotli body; the bytes on the wire are the sibling's, as its length says
    assert compressed.headers["content-length"] == str(len(b"brotli bytes of the wasm"))
    for refused in ("gzip", "br;q=0", ""):
        raw = client.get(f"/{SHARE}/game.wasm", headers={"Accept-Encoding": refused})
        assert raw.content == wasm and "content-encoding" not in raw.headers and raw.headers["vary"] == "Accept-Encoding", refused
    assert "vary" not in client.get(f"/{SHARE}/data.json", headers={"Accept-Encoding": "br"}).headers


def test_the_site_answers_head_with_the_headers_of_get_and_no_body(volume):
    client = volume["client"]
    head = client.head(f"/{SHARE}/Game.pak")
    assert head.status_code == 200 and head.content == b"" and head.headers["content-length"] == str(LARGE)
    assert client.post(f"/{SHARE}/Game.pak").status_code == 405


def test_the_site_refuses_traversal_dotfiles_directories_and_links_out_of_the_build(volume):
    for path in (
        f"/{SHARE}/.secret", f"/{SHARE}/../private.txt", f"/{SHARE}/sub/../../private.txt", f"/{SHARE}/./index.html",
        f"/{SHARE}/out.js", f"/{SHARE}/sub", f"/{SHARE}/sub/", f"/{SHARE}//game.js", f"/{SHARE}/missing.js",
        f"/{SHARE}/sub\\..\\..\\private.txt", f"/{OTHER}/", f"/{OTHER}/index.html",
    ):
        status, _, body = asked(volume["app"], path)
        assert status == 404 and b"outside" not in body and b"theirs" not in body, path
    assert asked(volume["app"], f"/{SHARE}/sub/notes.txt")[0] == 200, "a file in a folder of the build is served"


def test_the_site_redirects_a_links_own_address_into_its_folder_and_refuses_what_it_does_not_know(volume):
    client, looked = volume["client"], volume["looked"]
    moved = client.get(f"/{SHARE}", follow_redirects=False)
    assert moved.status_code == 301 and moved.headers["location"] == f"/{SHARE}/"
    unknown = "Unknown_-x9QzRt7LmN2pK8"
    assert client.get(f"/{unknown}/").status_code == 404 and client.get(f"/{unknown}", follow_redirects=False).status_code == 404
    before = len(looked)
    for malformed in ("/", "/short/index.html", f"/{SHARE}x/index.html", "/../etc/passwd"):
        assert client.get(malformed).status_code == 404, malformed
    assert len(looked) == before, "an id not shaped as one is never looked up"
    assert client.get("/Zz9_-x9QzRt7LmN2pK8wY0/").status_code == 429


def test_the_site_streams_a_large_file_in_chunks_rather_than_whole(volume):
    sent = run(volume["app"], f"/{SHARE}/Game.pak")
    bodies = [message for message in sent if message["type"] == "http.response.body"]
    assert len(bodies) > 2 and all(len(message["body"]) <= CHUNK for message in bodies)
    assert b"".join(message["body"] for message in bodies) == volume["files"]["Game.pak"]
    assert volume["looked"] == [(SHARE, "203.0.113.9")], "the lookup is counted against the client's address"


def test_the_lookup_reloads_the_volume_at_most_once_in_its_interval_while_a_build_is_missing(tmp_path):
    (tmp_path / "here").mkdir()
    reloads: list[float] = []
    now = [100.0]

    def reload() -> None:
        reloads.append(now[0])
        if len(reloads) == 2:
            raise RuntimeError("there are open files preventing the operation")

    folders = {"a": ("here", None), "b": ("later", None)}
    lookup = Reloading(tmp_path, lambda share, client: folders.get(share), reload, every=5, clock=lambda: now[0])
    assert lookup("a", "") == "here" and lookup("x", "") is None and reloads == [], "a build that is there needs no reload"
    assert lookup("b", "") == "later" and lookup("b", "") == "later" and reloads == [100.0]
    now[0] = 106.0
    assert lookup("b", "") == "later", "a reload that fails is logged, and the lookup still answers"
    now[0] = 112.0
    lookup("b", "")
    assert reloads == [100.0, 106.0, 112.0]


def test_the_lookup_serves_the_build_before_until_the_new_one_shows_and_then_the_new_one(tmp_path):
    (tmp_path / "old").mkdir()
    reloads: list[str] = []

    def reload() -> None:
        reloads.append("tried")
        if len(reloads) == 1:
            raise RuntimeError("there are open files preventing the operation")
        (tmp_path / "new").mkdir()

    now = [0.0]
    lookup = Reloading(tmp_path, lambda share, client: ("new", "old"), reload, every=5, clock=lambda: now[0])
    assert lookup("a", "") == "old", "a reload refused leaves the link on the build before, never down"
    assert lookup("a", "") == "old" and reloads == ["tried"]
    now[0] = 6.0
    assert lookup("a", "") == "new", "the reload that shows the new build serves it at once"
    assert Reloading(tmp_path, lambda share, client: ("gone", None), lambda: None)("a", "") == "gone", (
        "with no build before, the new one is named, and the site answers 404 until it shows")


def test_the_site_holds_no_file_open_between_the_chunks_of_a_download(volume):
    held: list[int] = []
    pak = os.path.realpath(volume["build"] / "Game.pak")
    scope = {"type": "http", "method": "GET", "path": f"/{SHARE}/Game.pak", "query_string": b"", "headers": [], "client": ("203.0.113.9", 1)}

    async def receive() -> dict[str, Any]:
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(message: dict[str, Any]) -> None:
        if message["type"] == "http.response.body":
            held.append(sum(os.path.realpath(f"/proc/self/fd/{fd}") == pak for fd in os.listdir("/proc/self/fd") if fd.isdigit()))

    anyio.run(volume["app"], scope, receive, send)
    assert len(held) > 2 and held == [0] * len(held), "a reload is never kept waiting on a slow reader"


def test_the_site_ends_short_a_file_that_goes_away_mid_download(volume):
    sent: list[dict[str, Any]] = []
    scope = {"type": "http", "method": "GET", "path": f"/{SHARE}/Game.pak", "query_string": b"", "headers": [], "client": ("203.0.113.9", 1)}

    async def receive() -> dict[str, Any]:
        return {"type": "http.request", "body": b"", "more_body": False}

    async def send(message: dict[str, Any]) -> None:
        sent.append(message)
        if message["type"] == "http.response.body" and len(sent) == 2:
            (volume["build"] / "Game.pak").unlink()

    anyio.run(volume["app"], scope, receive, send)
    bodies = [message["body"] for message in sent if message["type"] == "http.response.body"]
    assert len(b"".join(bodies)) == CHUNK < LARGE and not sent[-1].get("more_body")


def test_the_site_refuses_a_fifo_without_waiting_on_it(volume):
    os.mkfifo(volume["build"] / "pipe.js")
    answered: list[int] = []
    worker = threading.Thread(target=lambda: answered.append(asked(volume["app"], f"/{SHARE}/pipe.js")[0]), daemon=True)
    worker.start()
    worker.join(5)
    assert answered == [404], "no worker thread waits for a writer that never comes"


def test_the_site_never_widens_a_service_workers_scope(volume):
    for path in ("/", "/sw.js", "/game.js"):
        assert "service-worker-allowed" not in volume["client"].get(f"/{SHARE}{path}", headers={"Service-Worker": "script"}).headers


def test_concurrent_requests_past_a_links_expiry_cost_one_read_and_none_is_refused(monkeypatch):
    import service

    lookups = service.Tally(1, 60, "Too many requests. Try again in a minute.")
    links = service.SharedLinks(lookups)
    reads: list[str] = []
    gate = threading.Event()

    def slow(share: str) -> str:
        reads.append(share)
        gate.wait(5)
        return "fresh"

    links.kept[SHARE] = (time.monotonic() - 1, "kept")
    answers: list[Any] = []

    def ask() -> None:
        try:
            answers.append(links.answer(SHARE, "203.0.113.9", slow))
        except Refused as refused:
            answers.append(refused.status)

    first = threading.Thread(target=ask)
    first.start()
    while not reads:
        time.sleep(0.001)
    others = [threading.Thread(target=ask) for _ in range(8)]
    for thread in others:
        thread.start()
    for thread in others:
        thread.join()
    gate.set()
    first.join()
    assert reads == [SHARE], "one read of the database for the link"
    assert answers.count("kept") == 8 and answers.count("fresh") == 1 and 429 not in answers
    assert links.answer(SHARE, "203.0.113.9", slow) == "fresh" and reads == [SHARE], "the fresh answer is kept"


def test_unreal_publish_that_joins_a_sync_finding_nothing_changed_answers_with_the_live_link(studio, unreal_for_everyone, monkeypatch):
    monkeypatch.setattr(agent_module, "PUBLISH_POLL_SECONDS", 0.01)
    game, _, _ = running_unreal(studio)
    studio.launcher.answers.append(("web-publish", published()))
    publish(studio, game["id"])
    share = web(studio, game["id"])["share"]
    studio.launcher.answers.insert(0, ("web-publish", published(changed=False)))
    # The sync's publish answers only once the tool has joined it, whatever the machine's load
    joined = studio.launcher.holds["web-publish"] = threading.Event()
    requested = studio.sessions.request_publish

    def join(*arguments: Any) -> dict[str, Any]:
        answer = requested(*arguments)
        joined.set()
        return answer

    monkeypatch.setattr(studio.sessions, "request_publish", join)
    sync = threading.Thread(target=studio.sessions.publish_web, args=(game["id"], True))
    sync.start()
    while web(studio, game["id"])["build"]["state"] != "building":
        time.sleep(0.005)
    calls = [use("unreal_publish")]
    studio.model.script(reply(*calls), reply(say("Here is the link.")))
    message(studio.client, game["id"], "Give me the link")
    sync.join()
    result = tool_results(studio.model.requests[-1])[calls[0]["id"]]
    told = json.loads(result["content"])
    assert not result.get("is_error") and "publishing" not in told, result["content"]
    assert told["url"] == f"{SITE}/play/{share}" and told["build"] == BUILD
    assert len(publishes(studio)) == 3, "the tool joined the sync rather than start a publish of its own; the turn's end synced once"


def test_a_publish_goes_live_only_once_its_build_shows_on_the_volume(studio, unreal_for_everyone, monkeypatch):
    import service

    monkeypatch.setattr(service, "BUILD_LOOK_SECONDS", 0.001)
    game, _, _ = running_unreal(studio)
    looks: list[tuple[str, str]] = []

    def sees(folder: str) -> bool:
        looks.append((folder, studio.store.tables["projects"][game["id"]]["web_build"]["state"]))
        return len(looks) >= 3

    studio.sessions.sees_build = sees
    studio.launcher.answers.append(("web-publish", published()))
    publish(studio, game["id"])
    owner = studio.store.tables["projects"][game["id"]]["user_id"]
    assert looks == [(f"users/{owner}/web/{game['id']}/{BUILD}", "building")] * 3, "still building while the build is not seen"
    assert web(studio, game["id"])["build"]["state"] == "live"


def test_a_publish_whose_build_never_shows_on_the_volume_fails_and_keeps_the_last_good_build(studio, unreal_for_everyone, monkeypatch):
    import service

    monkeypatch.setattr(service, "BUILD_LOOK_SECONDS", 0.001)
    monkeypatch.setattr(service, "BUILD_ARRIVAL_SECONDS", 0.05)
    game, _, _ = running_unreal(studio)
    studio.launcher.answers.append(("web-publish", published()))
    publish(studio, game["id"])
    studio.sessions.sees_build = lambda folder: False
    studio.launcher.answers.insert(0, ("web-publish", published("20261206-190000")))
    publish(studio, game["id"])
    build = web(studio, game["id"])["build"]
    assert build["state"] == "failed" and build["error"] == "The published game did not reach the site. Try again."
    assert build["id"] == BUILD


def test_an_unchanged_sync_goes_live_without_waiting_on_the_volume(studio, unreal_for_everyone):
    game, _, _ = running_unreal(studio)
    studio.launcher.answers.append(("web-publish", published()))
    publish(studio, game["id"])
    looks: list[str] = []
    studio.sessions.sees_build = lambda folder: looks.append(folder) or False
    studio.launcher.answers.insert(0, ("web-publish", published(changed=False)))
    studio.sessions.publish_web(game["id"], if_changed=True)
    assert looks == [] and web(studio, game["id"])["build"]["state"] == "live"
