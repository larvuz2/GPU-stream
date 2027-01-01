# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""A page the agent published, made public by its owner: the link, what it shows, and what it keeps to the project.

Pages are published through the agent's `artifact` tool, as they are for a
person, and read through the API: the owner's three routes and the public one,
`GET /v1/page/{share}`, which takes no credential. Run with
`pytest moody/control`.
"""

from __future__ import annotations

import copy
import json
import re
import secrets
from typing import Any

import service as service_module
from agent_tools import TOOLS, artifact_description
import shaders
from genui import catalog as ui_catalog
from service import NO_PAGE, PAGE_UNSHARED
from test_api import (
    SITE,
    auth,
    log_of,
    message,
    new_project,
    picture_entry,
    reply,
    say,
    studio,
    tool_results,
    use,
)
import thumbs

# The backend the tests run on, which pytest finds by name in this module
__all__ = ["studio"]


def publish(studio: Any, project_id: str, title: str, html: str, **given: Any) -> dict[str, Any]:
    """Have the project's agent publish a page with `artifact`, and return what the tool answered it."""
    call = use("artifact", title=title, html=html, **given)
    studio.model.script(reply(call), reply(say("Published.")))
    assert message(studio.client, project_id, "Publish the page").status_code == 202
    return json.loads(tool_results(studio.model.requests[-1])[call["id"]]["content"])


def published(studio: Any, html: str = "<h1>One</h1>", **given: Any) -> dict[str, Any]:
    """A new project of Alice's with one page published in it, named `launch`."""
    film = new_project(studio.client)
    publish(studio, film["id"], "Launch", html, **given)
    return film


def sharing(studio: Any, method: str, project_id: str, name: str = "launch", token: str | None = "alice-token") -> Any:
    """One of the owner's three routes of a page's sharing, asked with a credential or with none."""
    path = f"/v1/projects/{project_id}/pages/{name}/share"
    return studio.client.request(method, path, headers=auth(token) if token else {})


def made_public(studio: Any, project_id: str, name: str = "launch") -> str:
    """Make a page public as its owner does, and return its link's id."""
    answered = sharing(studio, "POST", project_id, name)
    assert answered.status_code == 200, answered.text
    return answered.json()["share"]


def opened(studio: Any, share: str, **headers: str) -> Any:
    """What anyone with a link gets, sent no credential."""
    return studio.client.get(f"/v1/page/{share}", headers=headers)


def file_at(studio: Any, url: str) -> bytes:
    """The stored file a signed link names."""
    return studio.store.files[studio.store.signed_path("library", url)][0]


def page_entry(studio: Any, project_id: str, tag: str = "@launch") -> dict[str, Any]:
    """The stored row of the library entry a page is kept in."""
    (row,) = [row for row in studio.store.tables["assets"].values() if row["project_id"] == project_id and row["tag"] == tag]
    return row


def page_reads(studio: Any, monkeypatch: Any) -> list[str]:
    """The filter of each read of the database a page's link causes from now on."""
    reads: list[str] = []
    real_rows = studio.store.rows

    def counted(table: str, **query: str) -> list[dict[str, Any]]:
        if table == "assets" and "page_share" in query:
            reads.append(query["page_share"])
        return real_rows(table, **query)

    monkeypatch.setattr(studio.store, "rows", counted)
    return reads


def test_a_page_is_private_until_its_owner_makes_one_link_which_going_private_ends_for_good(studio):
    film = published(studio)
    assert sharing(studio, "GET", film["id"]).json() == {"share": None, "url": None}
    assert sharing(studio, "DELETE", film["id"]).status_code == 204, "a private page is private already"

    share = made_public(studio, film["id"])
    assert re.fullmatch(r"[A-Za-z0-9_-]{22}", share), "16 random bytes: 128 bits no one guesses"
    link = {"share": share, "url": f"{SITE}/page/{share}"}
    assert sharing(studio, "POST", film["id"]).json() == link, "making it public again gives the same link"
    assert sharing(studio, "GET", film["id"]).json() == link
    assert opened(studio, share).status_code == 200

    assert sharing(studio, "DELETE", film["id"]).status_code == 204
    assert sharing(studio, "GET", film["id"]).json() == {"share": None, "url": None}
    gone = opened(studio, share)
    assert gone.status_code == 404 and gone.json()["detail"] == PAGE_UNSHARED == "This page is no longer shared."

    renewed = made_public(studio, film["id"])
    assert renewed != share and opened(studio, renewed).status_code == 200
    assert opened(studio, share).status_code == 404, "an ended link never works again"


def test_two_callers_who_both_found_a_page_private_agree_on_one_link(studio):
    film = published(studio)
    seen = dict(page_entry(studio, film["id"]))
    share = made_public(studio, film["id"])
    assert studio.sessions.share_id("assets", "page_share", seen) == share
    assert page_entry(studio, film["id"])["page_share"] == share


def test_no_one_but_the_owner_makes_reads_or_ends_a_link_and_only_a_published_page_has_one(studio):
    film = published(studio)
    library = f"/v1/projects/{film['id']}/library"
    made = studio.client.post(library, headers=auth("alice-token"), json={"section": "Characters", "name": "mara", "tag": "@mara"})
    assert made.status_code == 200, made.text
    for method in ("GET", "POST", "DELETE"):
        for token, status in (("bob-token", 404), (None, 401)):
            assert sharing(studio, method, film["id"], token=token).status_code == status, (method, token)
        for name in ("mara", "nothing"):
            refused = sharing(studio, method, film["id"], name)
            assert refused.status_code == 404 and refused.json()["detail"] == NO_PAGE, (method, name)
    assert all(row["page_share"] is None for row in studio.store.tables["assets"].values()), "nothing was written"

    share = made_public(studio, film["id"])
    assert sharing(studio, "DELETE", film["id"], token="bob-token").status_code == 404
    assert opened(studio, share).status_code == 200, "another account ended nothing"


def test_the_page_route_gives_anyone_the_title_the_page_and_its_own_files_and_nothing_else_and_starts_nothing(studio, monkeypatch):
    client, store = studio.client, studio.store
    film = new_project(client)
    picture_entry(studio, film["id"], "@hero", "Hero")
    publish(studio, film["id"], "Launch", '<img src="moody-media://hero">', media=[{"tag": "@hero"}])
    (file,) = log_of(studio, film["id"], "artifact")[-1]["media"]
    # A picture made of the file since, which the event does not name yet: a reading of the log would ask a job for it
    file.pop("thumb", None)
    store.files[thumbs.path_of(file["path"])] = (b"small", "image/webp")
    share = made_public(studio, film["id"])
    asked: list[str] = []
    monkeypatch.setattr(studio.jobs, "thumbnails", asked.append)
    before = copy.deepcopy((store.tables, store.files))

    answered = opened(studio, share)
    assert answered.status_code == 200, answered.text
    assert answered.headers["cache-control"] == "no-store" and answered.headers["x-robots-tag"] == "noindex"
    assert answered.headers["referrer-policy"] == "no-referrer"
    page = answered.json()
    assert set(page) == {"title", "url", "media"} and page["title"] == "Launch"
    (shown,) = page["media"]
    assert set(shown) == {"name", "kind", "url", "thumb_url"} and (shown["name"], shown["kind"]) == ("hero", "image")
    assert file_at(studio, page["url"]) == b'<img src="moody-media://hero">'
    assert file_at(studio, shown["url"]) == store.files[file["path"]][0] and file_at(studio, shown["thumb_url"]) == b"small"

    beside_the_links = json.dumps({"title": page["title"], "media": [{"name": shown["name"], "kind": shown["kind"]}]})
    for private in (film["id"], page_entry(studio, film["id"])["id"], "@", "path", "turn_id", "Mara", "alice"):
        assert private not in beside_the_links, private
    assert (store.tables, store.files) == before and asked == [], "a reading writes nothing and asks no job"


def test_the_link_shows_the_newest_version_the_agent_published_and_never_a_file_the_person_put_in_the_entry(studio):
    client = studio.client
    film = published(studio)
    share = made_public(studio, film["id"])
    assert file_at(studio, opened(studio, share).json()["url"]) == b"<h1>One</h1>"

    publish(studio, film["id"], "Launch, again", "<h1>Two</h1>", name="launch")
    studio.sessions._paged.kept.clear()
    page = opened(studio, share).json()
    assert page["title"] == "Launch, again" and file_at(studio, page["url"]) == b"<h1>Two</h1>"

    entry = page_entry(studio, film["id"])
    uploaded = client.post(f"/v1/projects/{film['id']}/library/{entry['id']}/media", headers=auth("alice-token"),
                           files={"file": ("notes.html", b"<h1>Mine alone</h1>", "text/html")})
    assert uploaded.status_code == 200, uploaded.text
    studio.sessions._paged.kept.clear()
    assert file_at(studio, opened(studio, share).json()["url"]) == b"<h1>Two</h1>"


def test_a_renamed_tag_keeps_the_link_and_a_deleted_entry_ends_it_at_once(studio):
    client = studio.client
    film = published(studio)
    share = made_public(studio, film["id"])
    entry = page_entry(studio, film["id"])
    base = f"/v1/projects/{film['id']}/library/{entry['id']}"
    assert client.patch(base, headers=auth("alice-token"), json={"tag": "@renamed"}).status_code == 200
    studio.sessions._paged.kept.clear()
    assert opened(studio, share).json()["title"] == "Launch"
    assert sharing(studio, "GET", film["id"]).json()["share"] == share, "the viewer holds the name, not the tag"

    assert client.delete(base, headers=auth("alice-token")).status_code == 204
    gone = opened(studio, share)
    assert gone.status_code == 404 and gone.json()["detail"] == PAGE_UNSHARED, "its kept answer is forgotten with it"
    asked = sharing(studio, "GET", film["id"])
    assert asked.status_code == 404 and asked.json()["detail"] == NO_PAGE


def test_a_page_published_again_after_its_tag_was_renamed_is_the_same_page_and_keeps_its_link(studio):
    film = published(studio)
    share = made_public(studio, film["id"])
    entry = page_entry(studio, film["id"])
    base = f"/v1/projects/{film['id']}/library/{entry['id']}"
    assert studio.client.patch(base, headers=auth("alice-token"), json={"tag": "@opening"}).status_code == 200

    answered = publish(studio, film["id"], "Launch", "<h1>Two</h1>", name="launch")
    assert answered["updated"] == "Launch" and answered["tag"] == "@opening", "the person's tag stays"
    assert answered["public_link"] == f"{SITE}/page/{share}"
    assert [row["id"] for row in studio.store.tables["assets"].values() if row["project_id"] == film["id"]] == [entry["id"]]
    studio.sessions._paged.kept.clear()
    assert file_at(studio, opened(studio, share).json()["url"]) == b"<h1>Two</h1>"
    assert sharing(studio, "DELETE", film["id"]).status_code == 204
    assert opened(studio, share).status_code == 404, "the owner can still end it from the page"

    # A tag the person cleared comes back with the next version
    assert studio.client.patch(base, headers=auth("alice-token"), json={"tag": ""}).status_code == 200
    assert publish(studio, film["id"], "Launch", "<h1>Three</h1>", name="launch")["tag"] == "@launch"
    assert studio.client.patch(base, headers=auth("alice-token"), json={"tag": "@opening"}).status_code == 200

    # A new page of the same title is another page: a name of its own, and private
    assert made_public(studio, film["id"])
    other = publish(studio, film["id"], "Launch", "<h1>Another</h1>")
    assert other["name"] == "launch-2" and "public_link" not in other
    assert sharing(studio, "GET", film["id"], "launch-2").json() == {"share": None, "url": None}


def test_the_links_of_a_deleted_project_open_nothing(studio):
    film = published(studio)
    share = made_public(studio, film["id"])
    assert studio.client.delete(f"/v1/projects/{film['id']}", headers=auth("alice-token")).status_code == 204
    assert opened(studio, share).status_code == 404


def test_malformed_unknown_and_ended_links_are_one_404_and_made_up_ones_are_bounded_for_each_address(studio, monkeypatch):
    film = published(studio)
    share = made_public(studio, film["id"])
    ended = share
    assert sharing(studio, "DELETE", film["id"]).status_code == 204
    share = made_public(studio, film["id"])
    reads = page_reads(studio, monkeypatch)
    for asked in ("short", "x" * 300, "%2e%2e", share[:-1] + "!"):
        answered = opened(studio, asked)
        assert answered.status_code == 404 and answered.json()["detail"] == PAGE_UNSHARED, asked
    assert reads == [], "an id not shaped as one is never looked up"
    for asked in ("A" * 22, ended):
        answered = opened(studio, asked)
        assert answered.status_code == 404 and answered.json()["detail"] == PAGE_UNSHARED, asked
    for _ in range(5):
        assert opened(studio, share).status_code == 200
    assert len(reads) == 3, "a public page is read once in its cache's time"

    most = service_module.PLAY_LOOKUPS_PER_MINUTE
    flood = [opened(studio, secrets.token_urlsafe(16)).status_code for _ in range(100)]
    assert len(reads) <= most and flood.count(429) >= 100 - most, "one address's reads of the database are bounded"
    assert set(studio.sessions._paged.kept) == {share}, "no refusal is kept, so none evicts a public page"
    assert opened(studio, share).status_code == 200, "a public page still opens from its kept answer"
    assert studio.client.get(f"/v1/play/{'B' * 22}").status_code == 429, "every public link's reads count together"
    assert opened(studio, "C" * 22, **{"x-forwarded-for": "203.0.113.7"}).status_code in (404, 429)


def test_only_files_in_the_projects_own_folder_are_signed_and_one_that_is_gone_is_left_out(studio):
    client, store, sessions = studio.client, studio.store, studio.sessions
    film = new_project(client)
    picture_entry(studio, film["id"], "@hero", "Hero")
    publish(studio, film["id"], "Launch", "<h1>One</h1>", media=[{"tag": "@hero"}])
    other = new_project(client, name="Other")
    theirs = picture_entry(studio, other["id"], "@secret", "Secret")["media"][0]["path"]
    share = made_public(studio, film["id"])
    current = log_of(studio, film["id"], "artifact")[-1]
    (own,) = current["media"]
    forged = [
        {"name": "theirs", "kind": "image", "path": theirs},
        {"name": "climbs", "kind": "image", "path": f"x/{film['id']}/../{other['id']}/a.png"},
        {**own, "name": "borrowed", "thumb": theirs},
    ]
    sessions.add_event(film["id"], None, "artifact", {**current, "media": [own, *forged]})
    page = opened(studio, share).json()
    assert [item["name"] for item in page["media"]] == [own["name"], "borrowed"]
    assert "thumb_url" not in page["media"][1] and other["id"] not in json.dumps(page)

    # A newer event naming a page outside the entry's folder is not the page's: the link keeps to the folder
    sessions.add_event(film["id"], None, "artifact", {**current, "title": "Forged", "path": theirs})
    sessions._paged.kept.clear()
    assert opened(studio, share).json()["title"] == "Launch"
    refused = sharing(studio, "POST", film["id"])
    assert refused.status_code == 404 and refused.json()["detail"] == NO_PAGE, "nor does the name lead to their entry"

    store.files.pop(own["path"])
    sessions._paged.kept.clear()
    assert opened(studio, share).json()["media"] == [], "a media file that is gone is left out"
    store.files.pop(current["path"])
    sessions._paged.kept.clear()
    assert opened(studio, share).status_code == 404, "a page whose file is gone is no page"


def test_a_page_whose_path_climbs_out_of_its_folder_is_never_signed(studio):
    film = published(studio)
    share = made_public(studio, film["id"])
    current = log_of(studio, film["id"], "artifact")[-1]
    folder = current["path"].rsplit("/", 1)[0]
    climbing = f"{folder}/../secret.html"
    studio.store.files[climbing] = (b"<h1>Secret</h1>", "text/html")
    studio.sessions.add_event(film["id"], None, "artifact", {**current, "path": climbing})
    assert opened(studio, share).status_code == 404


def test_the_agent_is_told_how_a_page_goes_public_and_has_no_tool_to_do_it(studio):
    description = artifact_description(ui_catalog())
    for held in ("Pages are private", "presses Private", "then Public", "anyone opens", "newest version", "you cannot"):
        assert held in description, held
    assert not [spec["name"] for spec in TOOLS if "share" in spec["name"] or "public" in spec["name"]]


def test_an_update_of_a_public_page_answers_with_its_link_and_one_of_a_private_page_does_not(studio):
    film = published(studio)
    private = publish(studio, film["id"], "Launch", "<h1>Two</h1>", name="launch")
    assert private["updated"] == "Launch" and "public_link" not in private

    share = made_public(studio, film["id"])
    public = publish(studio, film["id"], "Launch", "<h1>Three</h1>", name="launch")
    assert public["public_link"] == f"{SITE}/page/{share}" and "anyone with this link" in public["public"]
    assert "public_link" not in publish(studio, film["id"], "Other", "<p>Other</p>"), "another page is private"

    assert sharing(studio, "DELETE", film["id"]).status_code == 204
    assert "public_link" not in publish(studio, film["id"], "Launch", "<h1>Four</h1>", name="launch")


def test_a_shader_shown_again_on_a_public_page_answers_with_its_link_too(studio, monkeypatch):
    def unavailable(*_: Any) -> None:
        raise shaders.Unavailable("No renderer here.")

    # The first frame is beside the point, and drawing it needs a renderer
    monkeypatch.setattr(shaders, "poster", unavailable)
    source = "void mainImage(out vec4 color, in vec2 at) { color = vec4(at / iResolution.xy, 0.5, 1.0); }"
    film = new_project(studio.client)

    def shown() -> dict[str, Any]:
        call = use("shader_check", source=source, show=True, title="Rings", name="rings")
        studio.model.script(reply(call), reply(say("Shown.")))
        assert message(studio.client, film["id"], "Show the shader").status_code == 202
        content = tool_results(studio.model.requests[-1])[call["id"]]["content"]
        # What was drawn is said first, and the answer follows it
        return json.loads(content[content.index('{"compiled"'):])

    assert "public_link" not in shown()
    share = made_public(studio, film["id"], "rings")
    assert shown()["public_link"] == f"{SITE}/page/{share}"


def test_the_log_and_the_library_never_carry_a_pages_link(studio):
    film = published(studio)
    share = made_public(studio, film["id"])
    publish(studio, film["id"], "Launch", "<h1>Two</h1>", name="launch")
    for path in ("library", "events?tail=true"):
        answered = studio.client.get(f"/v1/projects/{film['id']}/{path}", headers=auth("alice-token"))
        assert answered.status_code == 200 and "Launch" in answered.text
        assert share not in answered.text and "page_share" not in answered.text, path
    assert share not in json.dumps(log_of(studio, film["id"], "library"))
