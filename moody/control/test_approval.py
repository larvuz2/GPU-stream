# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""A library entry's status: one vocabulary whoever writes it, the person's pick on a card, the panel, and the agent's tool."""

from __future__ import annotations

import copy
from types import SimpleNamespace
from typing import Any

import pytest

import approval
from agent import REDRAW
from test_api import auth, ended, events, message, new_project, picture_entry, reply, said, say, studio, tool_results, use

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


def library(studio: SimpleNamespace, project_id: str) -> dict[str, dict[str, Any]]:
    """The project's library as its page reads it, by tag."""
    answer = studio.client.get(f"/v1/projects/{project_id}/library", headers=auth("alice-token"))
    return {asset["tag"]: asset for asset in answer.json()["assets"]}


# The card a film's story, key picture, and faces are locked in on, as the cinematic skill's development.md has it
FILM_CARD = {
    "title": "The Keeper's Dog",
    "components": {"type": "stack", "children": [
        {"type": "image", "src": "key", "caption": "Edda lifts the dog into the lamplight."},
        {"type": "stack", "label": "The story: 90 seconds, vertical", "children": [
            {"type": "text", "text": "1. The storm, and Edda alone with the lamp."},
            {"type": "text", "text": "2. The dog on the rocks; she carries it up."},
            {"type": "text", "text": "3. The boat leaves without it."}]},
        {"type": "gallery", "columns": 2, "items": [
            {"src": "edda", "caption": "Edda, 61. Keeps the light, and says little."},
            {"src": "dog", "caption": "The dog. Wary, then hers."}]},
        {"type": "field", "id": "change", "label": "Anything to change?", "lines": 2}]},
    "submit": "Lock it in",
    "waits": True,
    "approves": ["@style", "Edda", "@dog"],
    "media": [{"name": "key", "tag": "@style"}, {"name": "edda", "tag": "@edda"}, {"name": "dog", "tag": "@dog"}],
}


def test_a_film_card_locked_in_approves_the_picture_and_every_face_on_it_unless_the_person_asked_for_a_change(studio):
    client = studio.client
    for change, status in (("", "approved"), ("  ", "approved"), ("Make the dog older", None)):
        film = new_project(client)["id"]
        for tag, name in (("@style", "Style"), ("@edda", "Edda"), ("@dog", "The dog"), ("@boat", "The boat")):
            picture_entry(studio, film, tag, name)
        studio.model.script(reply(use("show_ui", **FILM_CARD)), reply(say("Making the sheets.")))
        message(client, film, "A film about a lighthouse")
        (card,) = [e["data"] for e in events(client, film)["events"] if e["kind"] == "ui"]
        assert card["approves"] == ["@style", "@edda", "@dog"], "as the library has them"
        assert "decide_seconds" not in card, "an approval is the person's to give, however long they take"
        sent = client.post(f"/v1/projects/{film}/messages", headers=auth("alice-token"),
                           json={"text": "", "ui": {"ui_id": card["ui_id"], "value": {"change": change}}})
        assert sent.status_code == 202, sent.text
        shown = {tag: asset["metadata"].get("status") for tag, asset in library(studio, film).items()}
        assert shown == {"@style": status, "@edda": status, "@dog": status, "@boat": None}
        told = said(studio.model.requests[-1])[0]
        assert ("this approved @style, @edda, @dog]" in told) is (status is not None), told


@pytest.mark.parametrize(("look", "same"), [
    ({"style": {"id": "mf-hyperreal", "name": "Hyper-realistic"}}, True),
    ({"style": {"id": "mf-3d", "name": "3D animated"}}, False),
    ({"own": {"line": "like an old home video"}}, False),
])
def test_a_film_card_approves_its_pictures_only_with_the_look_they_were_drawn_in(studio, look, same):
    client = studio.client
    film = new_project(client)["id"]
    for tag, name in (("@style", "Style"), ("@edda", "Edda"), ("@dog", "The dog")):
        picture_entry(studio, film, tag, name)
    asked = copy.deepcopy(FILM_CARD)
    asked["components"]["children"].append({"type": "look_picker", "id": "look", "styles": ["mf-hyperreal", "mf-3d"]})
    studio.model.script(reply(use("show_ui", **asked)), reply(say("On it.")))
    message(client, film, "A film about a lighthouse")
    (card,) = [e["data"] for e in events(client, film)["events"] if e["kind"] == "ui"]
    sent = client.post(f"/v1/projects/{film}/messages", headers=auth("alice-token"),
                       json={"text": "", "ui": {"ui_id": card["ui_id"], "value": {"look": look}}})
    assert sent.status_code == 202, sent.text
    entries = library(studio, film)
    shown = {entries[tag]["metadata"].get("status") for tag in ("@style", "@edda", "@dog")}
    assert shown == ({"approved"} if same else {None}), entries
    told = said(studio.model.requests[-1])[0]
    assert ("this approved @style, @edda, @dog]" in told) is same, told
    assert (REDRAW in told) is not same, told


def test_what_a_card_approves_is_read_with_its_picks_and_with_the_words_its_fields_opened_with():
    tags = {"@style-a", "@style-b", "@nell"}
    line = {"type": "row", "children": [{"type": "field", "id": "line", "value": "Not tonight."}]}
    card = {**style_card("@style-a", "@style-b", extra=line), "approves": ["@nell", "@style-a", "@gone"]}
    assert approval.locked_statuses(card, {"style": "@style-b", "line": "Not tonight."}, tags) == {
        "@nell": "approved", "@style-a": "rejected", "@style-b": "approved",
    }, "a field left as it opened asks for nothing, and a pick says more of its options than the card's list"
    assert approval.locked_statuses(card, {"style": "@style-b", "line": "Not ever."}, tags) == {
        "@style-a": "rejected", "@style-b": "approved",
    }, "words asking for a change approve nothing the card lists, and the pick still stands"
    assert approval.locked_statuses(card, "as it is", tags) == {}
    assert approval.locked_statuses({**card, "approves": None}, {"line": "Not ever."}, tags) == {}


def test_a_card_approves_only_what_the_library_has_and_the_person_can_lock_in(studio):
    client = studio.client
    film = new_project(client)["id"]
    picture_entry(studio, film, "@style", "Style")
    note = {"type": "field", "id": "change", "label": "Anything to change?"}
    gone = use("show_ui", title="The film", components=note, submit="Lock it in", approves=["@style", "@nell"])
    unlocked = use("show_ui", title="The film", components={"type": "text", "text": "The film."}, approves=["@style"])
    page = use("show_ui", title="The film", html="<script>moody.setState(1)</script>", submit="Lock it in", approves=["@style"])
    studio.model.script(reply(gone, unlocked, page), reply(say("Let me fix that.")))
    message(client, film, "Show me")
    told = {call: result["content"] for call, result in tool_results(studio.model.requests[-1]).items()}
    assert "@nell" in told[gone["id"]]
    assert "approves" in told[unlocked["id"]] and "approves" in told[page["id"]]
    assert not [e for e in events(client, film)["events"] if e["kind"] == "ui"]


def test_a_generation_writes_its_entry_whole_with_its_status_and_what_is_known_of_it(studio):
    client = studio.client
    film = new_project(client)["id"]
    sheet = {"section": "Cast", "name": "Mara, character sheet", "tag": "@mara-sheet", "description": "Mara from every side",
             "status": "approved", "metadata": {"character": "@mara", "view": "sheet"}}
    made = use("generate_image", prompt="Mara's sheet", save_to=sheet)
    studio.model.script(reply(made), reply(say("Her sheet.")))
    message(client, film, "Draw her sheet")
    assert all(end["ok"] for end in ended(client, film)), tool_results(studio.model.requests[-1])
    entry = library(studio, film)["@mara-sheet"]
    assert entry["metadata"] == {"character": "@mara", "view": "sheet", "status": "approved"} and len(entry["media"]) == 1
    (written,) = [e["data"]["asset"] for e in events(client, film)["events"] if e["kind"] == "library"]
    assert written["metadata"] == entry["metadata"], "the page has it with the picture"

    again = use("generate_image", prompt="Without the patch", references=["@mara-sheet"], save_to={"tag": "@mara-sheet"})
    option = use("generate_image", prompt="Another cut of the coat", save_to={
        "tag": "@mara-sheet", "description": "Mara in the long coat", "status": "proposed", "metadata": {"view": "costume"}})
    studio.model.script(reply(again), reply(option), reply(say("Two more.")))
    message(client, film, "Take the patch off, then try a long coat")
    entry = library(studio, film)["@mara-sheet"]
    assert entry["metadata"] == {"character": "@mara", "view": "costume", "status": "proposed"} and len(entry["media"]) == 3
    assert (entry["name"], entry["description"]) == ("Mara, character sheet", "Mara in the long coat")

    wrong = use("generate_image", prompt="x", save_to={"tag": "@mara-sheet", "status": "maybe"})
    studio.model.script(reply(wrong), reply(say("Oops.")))
    message(client, film, "Again")
    answer = tool_results(studio.model.requests[-1])[wrong["id"]]
    assert answer["is_error"] and "'approved', 'proposed', 'rejected'" in answer["content"]
    assert len(library(studio, film)["@mara-sheet"]["media"]) == 3


def test_every_tool_that_keeps_a_file_takes_its_entrys_status_in_the_same_words():
    from agent import SPECS

    keepers = {name: spec["input_schema"]["properties"]["save_to"] for name, spec in SPECS.items() if "save_to" in spec["input_schema"]["properties"]}
    assert {"generate_image", "generate_video", "generate_audio", "media_edit", "fal_run", "video_frame"} <= keepers.keys()
    upsert = SPECS["library_upsert"]["input_schema"]["properties"]
    for name, save_to in keepers.items():
        assert save_to["properties"]["status"]["enum"] == upsert["status"]["enum"], name
