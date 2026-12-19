# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""A library entry's status: one vocabulary whoever writes it, the person's pick on a card, the panel, and the agent's tool."""

from __future__ import annotations

from typing import Any

import approval
from test_api import auth, ended, message, new_project, picture_entry, reply, say, studio, tool_results, use

__all__ = ["studio"]


def test_the_words_skills_wrote_before_are_read_as_the_status_they_meant():
    assert [approval.normal_status(word) for word in ("approved", " Selected ", "candidate", "rejected", "draft", None, 3)] == [
        "approved", "approved", "proposed", "rejected", None, None, None,
    ]
    assert approval.settled_metadata({"status": "selected", "approved": False, "light": "warm"}) == {
        "status": "approved", "approved": True, "light": "warm",
    }, "the older flag follows the status"
    assert approval.settled_metadata({"approved": True}) == {"approved": True, "status": "approved"}
    assert approval.settled_metadata({"approved": False}) == {"approved": False}, "approved: false alone decides nothing"
    assert approval.settled_metadata({"status": "draft"}) == {"status": "draft"}, "another skill's status is left alone"


def style_card(*options: str, extra: Any = None) -> dict[str, Any]:
    """A components card with one pick of library tags, and another pick of plain words."""
    pick = {"type": "pick", "id": "style", "options": [{"value": option, "label": option} for option in options]}
    plain = {"type": "pick", "id": "pace", "options": [{"value": "slow"}, {"value": "@style-a"}]}
    return {"ui_id": "ui-style", "title": "The look", "kind": "components", "spec": {"type": "stack", "children": [pick, plain, *([extra] if extra else [])]}}


def test_a_pick_between_library_entries_approves_the_one_chosen_and_rejects_the_rest():
    tags = {"@style-a", "@style-b", "@style-c"}
    card = style_card("@style-a", "@style-b", "@Style-C")
    assert approval.pick_statuses(card, {"style": "@style-c", "pace": "slow"}, tags) == {
        "@style-a": "rejected", "@style-b": "rejected", "@style-c": "approved",
    }, "a pick that offers anything but tags marks nothing"
    assert approval.pick_statuses(card, {"pace": "slow"}, tags) == {}, "a pick left empty marks nothing"
    assert approval.pick_statuses(style_card("@style-a", "@gone"), {"style": "@style-a"}, tags) == {}, "every option is an entry"
    assert approval.pick_statuses({**card, "kind": "html"}, {"style": "@style-a"}, tags) == {}


def test_a_card_locked_in_marks_its_picks_in_the_library_before_the_turn_reads_it(studio):
    client, store = studio.client, studio.store
    film = new_project(client)
    for tag in ("@style-a", "@style-b", "@style-c"):
        picture_entry(studio, film["id"], tag, f"Option {tag[-1].upper()}")
    store.insert("project_events", {"project_id": film["id"], "kind": "ui", "data": style_card("@style-a", "@style-b", "@style-c")})
    studio.model.script(reply(say("Making Edda in C.")))
    sent = client.post(f"/v1/projects/{film['id']}/messages", headers=auth("alice-token"),
                       json={"text": "", "ui": {"ui_id": "ui-style", "value": {"style": "@style-c"}}})
    assert sent.status_code == 202, sent.text
    shown = {asset["tag"]: asset["metadata"].get("status") for asset in client.get(
        f"/v1/projects/{film['id']}/library", headers=auth("alice-token")).json()["assets"]}
    assert shown == {"@style-a": "rejected", "@style-b": "rejected", "@style-c": "approved"}


def test_the_person_approves_an_entry_or_moves_it_to_the_proposals_from_the_library(studio):
    client = studio.client
    film = new_project(client)
    base = f"/v1/projects/{film['id']}/library"
    made = client.post(base, headers=auth("alice-token"), json={
        "section": "Cast", "name": "Mara", "tag": "@mara", "metadata": {"approved": False, "age": 34},
    }).json()["asset"]
    approved = client.patch(f"{base}/{made['id']}", headers=auth("alice-token"), json={"status": "approved"}).json()["asset"]
    assert approved["metadata"] == {"approved": True, "age": 34, "status": "approved"}
    moved = client.patch(f"{base}/{made['id']}", headers=auth("alice-token"), json={"status": "proposed"}).json()["asset"]
    assert moved["metadata"] == {"approved": False, "age": 34, "status": "proposed"}
    refused = client.patch(f"{base}/{made['id']}", headers=auth("alice-token"), json={"status": "maybe"})
    assert refused.status_code == 400 and "approved, proposed, rejected" in refused.text


def test_the_agent_marks_an_entry_with_its_tool_and_an_entry_given_a_picked_file_records_where_it_came_from(studio):
    film = new_project(studio.client)["id"]
    picture_entry(studio, film, "@style-c", "Option C")
    call = use("library_upsert", section="Archive", name="Style", tag="@style", media_from="@style-c", status="approved")
    candidate = use("library_upsert", section="Archive", name="Option A", tag="@style-a", metadata={"status": "candidate"})
    studio.model.script(reply(call, candidate), reply(say("Kept.")))
    message(studio.client, film, "Keep C")
    assert all(end["ok"] for end in ended(studio.client, film)), tool_results(studio.model.requests[-1])
    shown = {asset["tag"]: asset["metadata"] for asset in studio.client.get(
        f"/v1/projects/{film}/library", headers=auth("alice-token")).json()["assets"]}
    assert shown["@style"] == {"status": "approved", "picked_from": "@style-c"}
    assert shown["@style-a"] == {"status": "proposed"}
    wrong = use("library_upsert", section="Archive", name="Style", tag="@style", status="maybe")
    studio.model.script(reply(wrong), reply(say("Oops.")))
    message(studio.client, film, "Again")
    answer = tool_results(studio.model.requests[-1])[wrong["id"]]
    assert answer["is_error"] and "'approved', 'proposed', 'rejected'" in answer["content"], "the tool takes the three alone"
