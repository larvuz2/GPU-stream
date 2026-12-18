# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""`library_upsert`'s `media_from`, through the agent: an entry takes another entry's newest file, with no machine.

A picked option (`@style-c`) becomes the canonical entry (`@style`) this
way; the file is copied inside Storage, and nothing is started, generated, or
charged.
"""

from __future__ import annotations

import json
from typing import Any

import pytest

from test_api import ALICE, auth, ended, events, message, new_project, picture_entry, reply, say, studio, tool_results, use

__all__ = ["studio"]


def upserted(studio: Any, project_id: str, **arguments: Any) -> tuple[dict[str, Any], dict[str, Any]]:
    """Run one `library_upsert` in a turn and give back its result as the model reads it and its `tool_end`."""
    call = use("library_upsert", **arguments)
    studio.model.script(reply(call), reply(say("Kept.")))
    message(studio.client, project_id, "Keep that one")
    result = tool_results(studio.model.requests[-1])[call["id"]]
    return result, ended(studio.client, project_id)[-1]


def library(studio: Any, project_id: str) -> dict[str, dict[str, Any]]:
    """The project's library as the person's page reads it, by tag."""
    shown = studio.client.get(f"/v1/projects/{project_id}/library", headers=auth("alice-token")).json()["assets"]
    return {asset["tag"]: asset for asset in shown}


def test_an_entry_takes_the_newest_file_of_another_and_reads_it_back_through_the_library_with_the_source_unchanged(studio):
    film = new_project(studio.client)["id"]
    picture_entry(studio, film, "@style-c", "Option C")
    picked = picture_entry(studio, film, "@style-c", "Option C")
    before = studio.store.tables["assets"][picked["id"]]["media"]
    credits = studio.store.profiles[ALICE.id]["credits"]
    upserted(studio, film, section="Archive", name="Plain", tag="@plain")
    plain_turn = credits - studio.store.profiles[ALICE.id]["credits"]
    credits = studio.store.profiles[ALICE.id]["credits"]

    result, end = upserted(studio, film, section="Archive", name="Style", tag="@style", description="Hand-drawn ink and wash",
                           media_from="@style-c")
    assert end["ok"], result
    answer = json.loads(result["content"])
    assert answer["created"] and answer["media_from"]["tag"] == "@style-c"

    shown = library(studio, film)
    style, source = shown["@style"]["media"], shown["@style-c"]["media"]
    assert len(style) == 1 and style[0]["name"] == source[0]["name"] and style[0]["kind"] == "image"
    assert style[0]["url"] != source[0]["url"], "a file of its own, which deleting the option leaves in place"
    copied = studio.store.tables["assets"][answer["id"]]["media"][0]
    assert studio.store.files[copied["path"]] == studio.store.files[before[0]["path"]]
    assert copied["path"].split("/")[2] == answer["id"], "kept in the entry's own folder"
    assert studio.store.tables["assets"][picked["id"]]["media"] == before, "the option is as it was"

    assert any(e["kind"] == "library" and e["data"]["asset"]["tag"] == "@style" for e in events(studio.client, film)["events"])
    assert not studio.launcher.started and not studio.fal.calls, "no machine and no generation"
    assert credits - studio.store.profiles[ALICE.id]["credits"] == pytest.approx(plain_turn) and not end.get("credits"), (
        "nothing is charged past the turn's own, as for an upsert with no file")


def test_a_copied_file_keeps_its_picture_and_its_record_of_what_made_it(studio):
    film = new_project(studio.client)["id"]
    picked = picture_entry(studio, film, "@style-b", "Option B")
    item = picked["media"][0]
    studio.store.upload("library", f"{item['path']}.thumb.webp", b"picture", "image/webp")
    studio.store.tables["assets"][picked["id"]]["media"] = [{**item, "thumb": f"{item['path']}.thumb.webp", "made_with": "record-1"}]

    result, _ = upserted(studio, film, section="Archive", name="Style", tag="@style", media_from="@style-b")
    copied = studio.store.tables["assets"][json.loads(result["content"])["id"]]["media"][0]
    assert copied["made_with"] == "record-1"
    assert copied["thumb"] != f"{item['path']}.thumb.webp" and studio.store.files[copied["thumb"]][0] == b"picture"


def test_media_from_is_refused_for_its_own_tag_a_tag_no_entry_has_one_of_another_project_and_an_entry_with_no_file(studio):
    film, other = new_project(studio.client)["id"], new_project(studio.client)["id"]
    picture_entry(studio, other, "@style-c", "Another film's option")
    picture_entry(studio, film, "@style", "Style")
    studio.model.script(reply(use("library_upsert", section="Ideas", name="Empty", tag="@empty")), reply(say("Made.")))
    message(studio.client, film, "An empty entry")
    entries = len(studio.store.tables["assets"])

    for arguments, said in (
        (dict(tag="@Style", media_from="@style"), "this entry's own tag"),
        (dict(tag="@style", media_from="@missing"), "No library entry is tagged @missing"),
        (dict(tag="@style", media_from="@style-c"), "No library entry is tagged @style-c"),
        (dict(tag="@style", media_from="@empty"), "@empty has no picture or file to take yet"),
    ):
        result, end = upserted(studio, film, section="Archive", name="Style", description="Changed", **arguments)
        assert not end["ok"] and said in result["content"], result
    assert len(studio.store.tables["assets"]) == entries
    style = next(row for row in studio.store.tables["assets"].values() if row["project_id"] == film and row["tag"] == "@style")
    assert style["description"] != "Changed" and len(style["media"]) == 1, "a refused call writes nothing"
