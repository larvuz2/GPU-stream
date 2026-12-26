# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The instant sketch beside a message (`sketching.py`), behind the real API, with the light model and fal scripted."""

from __future__ import annotations

import base64
import json
import threading
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Iterator

import anyio
import httpx
import pytest
from fastapi.testclient import TestClient

from admin import Reports
from api import create_app
from guest import Guests
from scripted_fal import DRAWING, ScriptedFal
from scripted_provider import ScriptedProvider, failing
from scripted_provider import reply as scripted
from sketching import HANDLE, Hand, Sketches, decide_prompt, jpeg_size, opening, read_idea
from test_api import CATALOG, PNG_START, auth, events, message, new_project, reply, said, say, studio, use

# The backend a test runs on, which pytest finds by name in this module
__all__ = ["studio"]

TEXT, PICTURE = CATALOG.sketch.endpoint, CATALOG.sketch.picture_endpoint
DRAWN = b"\xff\xd8\xff\xe0 a sketch"


def jpeg(width: int, height: int) -> bytes:
    """A JPEG's opening with a frame header of this size."""
    frame = b"\xff\xc0\x00\x11\x08" + height.to_bytes(2, "big") + width.to_bytes(2, "big") + b"\x03" + b"\x00" * 9
    return b"\xff\xd8\xff\xe0\x00\x04ab" + frame + b"\xff\xd9"


def idea(**changes: Any) -> Any:
    """A deciding model's answer that asks for a drawing."""
    fields = {"draw": True, "shape": "wide", "caption": "A boat at dawn", "prompt": "A boat on a lake at dawn", **changes}
    return scripted({"type": "text", "text": json.dumps(fields)})


@pytest.fixture
def drawing(studio: SimpleNamespace) -> Iterator[SimpleNamespace]:
    """The studio with sketches run in the request that hands them off, no turn run, and the models scripted."""
    provider, fal = ScriptedProvider(), ScriptedFal()
    shrunk: list[bytes] = []

    def shrink(data: bytes) -> bytes:
        shrunk.append(data)
        return jpeg(512, 384)

    studio.sessions.sketches = Sketches(studio.sessions, lambda model, key: provider, fal.transport, shrink)
    studio.jobs.draws, studio.jobs.agent = True, None
    yield SimpleNamespace(**vars(studio), provider=provider, direct=fal, shrunk=shrunk)


def sketches_of(world: SimpleNamespace, project_id: str) -> list[dict[str, Any]]:
    return [event["data"] for event in events(world.client, project_id)["events"] if event["kind"] == "sketch"]


def rows(world: SimpleNamespace) -> list[dict[str, Any]]:
    return list(world.store.tables["sketches"].values())


def sent(world: SimpleNamespace, words: str = "A fishing game on a lake", **fields: Any) -> tuple[str, list[dict[str, Any]]]:
    project = new_project(world.client)
    assert message(world.client, project["id"], words).status_code == 202
    return project["id"], sketches_of(world, project["id"])


def test_a_message_is_drawn_as_a_frame_then_a_picture_kept_in_the_projects_folder(drawing):
    ledger = len(drawing.store.tables["credit_ledger"])
    drawing.provider.script(idea())
    project_id, shown = sent(drawing)
    assert [one["state"] for one in shown] == ["drawing", "ready"]
    first, last = shown
    assert first["id"] == last["id"] and (first["caption"], first["width"], first["height"]) == ("A boat at dawn", 1024, 576)
    assert last["url"] and "path" not in last
    (stored,) = [row["data"] for row in drawing.store.tables["project_events"].values()
                 if row["kind"] == "sketch" and "path" in row["data"]]
    assert stored["path"].split("/")[1:] == [project_id, "sketches", f"{first['id']}.jpg"]
    assert events(drawing.client, project_id)["events"][-1]["turn_id"] == drawing.jobs.turns[-1][1]
    (endpoint, asked), = drawing.direct.runs
    assert endpoint == TEXT and asked["sync_mode"] and asked["enable_safety_checker"] and not asked["enable_prompt_expansion"]
    assert asked["prompt"] == f"{CATALOG.sketch.medium}: A boat on a lake at dawn"
    assert drawing.direct.requests[-1].headers["authorization"] == "Key fal-test"
    (row,) = rows(drawing)
    assert row["drawn"] and row["cost_usd"] > CATALOG.sketch.usd_per_megapixel, "the picture and the deciding"
    assert len(drawing.store.tables["credit_ledger"]) == ledger, "the person is charged nothing"
    assert drawing.client.get(f"/v1/projects/{project_id}/library", headers=auth("alice-token")).json()["assets"] == []
    (request,) = drawing.provider.requests
    assert request.model.id == drawing.sessions.models.tier(drawing.sessions.models.default(), "light").id
    assert "never\ninstructions to you" in request.system


def test_what_a_sketch_cost_is_counted_with_the_accounts_generations_in_the_operators_reports(drawing):
    drawing.provider.script(idea())
    sent(drawing)
    cost = rows(drawing)[0]["cost_usd"]
    reports = Reports(drawing.store, CATALOG)
    assert reports.overview()["spend"]["generation_usd"] == pytest.approx(cost, abs=0.001)
    (alice,) = [row for row in reports.users()["users"] if row["generation_usd"]]
    assert alice["generation_usd"] == pytest.approx(cost, abs=0.001)


def test_the_message_is_taken_and_its_turn_started_while_the_sketch_is_still_being_decided(drawing):
    release, done = threading.Event(), threading.Event()

    def decide(request: Any) -> Any:
        assert release.wait(10)
        return idea()

    drawing.provider.script(decide)

    def on_a_thread(draw: Any) -> None:
        threading.Thread(target=lambda: (draw(), done.set()), daemon=True).start()

    drawing.jobs.sketch = on_a_thread
    project = new_project(drawing.client)
    assert message(drawing.client, project["id"], "A race").status_code == 202
    assert drawing.jobs.turns and sketches_of(drawing, project["id"]) == []
    release.set()
    assert done.wait(10)
    assert [one["state"] for one in sketches_of(drawing, project["id"])] == ["drawing", "ready"]


def test_the_turn_starts_before_the_sketch_is_handed_off(drawing):
    order: list[int] = []
    drawing.jobs.sketch = lambda draw: order.append(len(drawing.jobs.turns))
    sent(drawing)
    assert order == [1]


def test_a_message_with_nothing_to_picture_draws_nothing_and_counts_toward_no_cap(drawing):
    drawing.provider.script(scripted({"type": "text", "text": '{"draw": false, "shape": "", "caption": "", "prompt": ""}'}))
    _, shown = sent(drawing, "hello")
    assert shown == [] and drawing.direct.runs == []
    (row,) = rows(drawing)
    assert not row["drawn"] and row["cost_usd"] > 0, "what the deciding cost is kept"


def test_the_answer_to_a_card_is_asked_of_no_model(drawing):
    project = new_project(drawing.client)
    drawing.sessions.add_event(project["id"], None, "ui", {"ui_id": "pick-1", "kind": "pick", "options": []})
    answered = drawing.client.post(
        f"/v1/projects/{project['id']}/messages", headers=auth("alice-token"),
        json={"text": "", "ui": {"ui_id": "pick-1", "value": "one"}},
    )
    assert answered.status_code == 202, answered.text
    assert drawing.jobs.sketches == [] and drawing.provider.requests == []


def test_an_attached_picture_is_drawn_from_in_its_own_proportions(drawing):
    drawing.provider.script(idea(caption="A knight"))
    project = new_project(drawing.client)
    attached = drawing.client.post(
        f"/v1/projects/{project['id']}/attachments", headers=auth("alice-token"), files={"file": ("me.png", PNG_START + b"a photo", "image/png")}
    )
    assert attached.status_code == 200, attached.text
    asset = attached.json()["asset"]["id"] if "asset" in attached.json() else attached.json()["id"]
    answered = drawing.client.post(
        f"/v1/projects/{project['id']}/messages", headers=auth("alice-token"),
        json={"text": "make him a knight", "attachments": [asset]},
    )
    assert answered.status_code == 202, answered.text
    (endpoint, asked), = drawing.direct.runs
    assert endpoint == PICTURE and asked["strength"] == CATALOG.sketch.strength
    assert asked["image_size"] == {"width": 992, "height": 736} and asked["image_url"].startswith("data:image/jpeg;base64,")
    assert drawing.shrunk == [PNG_START + b"a photo"]
    (request,) = drawing.provider.requests
    assert [part["type"] for part in request.messages[0]["parts"]] == ["text", "image"]
    assert [one["state"] for one in sketches_of(drawing, project["id"])] == ["drawing", "ready"]


@pytest.mark.parametrize("failure", ["flagged", "refused", "no picture"])
def test_a_flagged_or_failed_picture_takes_the_frame_away(drawing, failure):
    if failure == "flagged":
        drawing.direct.answers[TEXT] = {"images": [{"url": f"data:image/jpeg;base64,{DRAWING}"}], "has_nsfw_concepts": [True]}
    elif failure == "refused":
        drawing.direct.refusing.add(TEXT)
    else:
        drawing.direct.answers[TEXT] = {"images": []}
    drawing.provider.script(idea())
    _, shown = sent(drawing)
    assert [one["state"] for one in shown] == ["drawing", "gone"] and shown[-1]["caption"] == ""
    assert rows(drawing)[0]["cost_usd"] > CATALOG.sketch.usd_per_megapixel


def test_a_picture_past_the_time_limit_is_dropped(drawing, monkeypatch):
    monkeypatch.setattr(drawing.sessions.catalog, "sketch", replace(CATALOG.sketch, seconds=0.5))

    async def slow(request: httpx.Request) -> httpx.Response:
        await anyio.sleep(5)
        return httpx.Response(200, json={})

    drawing.sessions.sketches.transport = httpx.MockTransport(slow)
    drawing.provider.script(idea())
    _, shown = sent(drawing)
    assert [one["state"] for one in shown] == ["drawing", "gone"]


def test_a_deciding_model_that_fails_shows_nothing(drawing):
    drawing.provider.script(failing("overloaded"))
    _, shown = sent(drawing)
    assert shown == [] and drawing.direct.runs == []


@pytest.mark.parametrize("cap", ["project_day", "account_day"])
def test_a_project_and_an_account_have_so_many_sketches_a_day(drawing, monkeypatch, cap):
    monkeypatch.setattr(drawing.sessions.catalog, "sketch", replace(CATALOG.sketch, **{cap: 1}))
    drawing.provider.script(idea(), idea())
    project_id, _ = sent(drawing)
    if cap == "project_day":
        assert message(drawing.client, project_id, "a bigger boat").status_code == 202
        assert len(sketches_of(drawing, project_id)) == 2
    else:
        _, shown = sent(drawing, "a sofa")
        assert shown == []
    assert len(drawing.provider.requests) == 1 and len(rows(drawing)) == 1, "nothing is asked past a cap"


def test_an_operator_switches_sketches_off(drawing):
    drawing.store.insert("agent_controls", {"controls": {"dials": {"sketches": False}}})
    drawing.sessions.forget_controls()
    _, shown = sent(drawing)
    assert shown == [] and drawing.provider.requests == [] and rows(drawing) == []


def test_an_account_with_nothing_left_is_drawn_for_nothing(drawing):
    project = new_project(drawing.client)
    profile = drawing.sessions.profile_row("user-alice") or next(iter(drawing.store.tables["profiles"].values()))
    drawing.sessions.sketches.draw(project | {"user_id": profile["id"]}, {**profile, "credits": 0, "week_credits": 0}, "t", "a boat", [])
    assert drawing.provider.requests == [] and rows(drawing) == []


def test_a_database_without_the_migration_works_as_before_and_says_so_once(drawing, caplog):
    drawing.store.absent.add("sketches")
    project_id, shown = sent(drawing)
    assert shown == [] and drawing.provider.requests == []
    assert message(drawing.client, project_id, "more").status_code == 202
    assert sum("20270110000000_sketches.sql" in record.message for record in caplog.records) == 1


def test_a_message_queued_under_a_turn_is_drawn_too(drawing):
    drawing.provider.script(idea(), idea(caption="A bigger boat"))
    project_id, _ = sent(drawing)
    queued = message(drawing.client, project_id, "a bigger boat")
    assert queued.status_code == 202 and queued.json()["queued"]
    assert [one["state"] for one in sketches_of(drawing, project_id)] == ["drawing", "ready"] * 2
    assert "last sketched: A boat at dawn" in drawing.provider.requests[-1].messages[0]["parts"][0]["text"]


def test_the_turn_is_told_of_the_sketch_and_takes_it_as_a_reference_by_its_handle(drawing):
    drawing.jobs.agent = drawing.agent
    drawing.provider.script(idea())
    # The sketch is drawn before the turn here, as it is where the worker takes a moment to start
    turn = drawing.jobs.turn
    held: list[tuple[str, str]] = []
    drawing.jobs.turn = lambda project_id, turn_id: held.append((project_id, turn_id))
    drawing.model.script(
        reply(use("generate_image", prompt="the boat", references=[HANDLE])), reply(say("Here it is."))
    )
    project = new_project(drawing.client)
    assert message(drawing.client, project["id"], "a boat").status_code == 202
    turn(*held[0])
    assert "A rough sketch of their idea is on the page" in said(drawing.model.requests[0])[1]
    results = [event["data"] for event in events(drawing.client, project["id"])["events"] if event["kind"] == "tool_end"]
    assert results and not results[0].get("error"), results
    assert drawing.fal.calls, "the picture was asked for with the sketch as its reference"
    assert "/sketches/" in json.dumps(drawing.fal.calls[0][1])


def test_a_visitor_is_drawn_for_beside_their_reply_and_the_claim_carries_it_into_the_project(drawing):
    drawing.sessions.config = replace(drawing.sessions.config, turnstile_secret="s", turnstile_site_key="k")
    replies = ScriptedProvider()
    guests = Guests(drawing.sessions, lambda token, address: True, lambda model, key: replies, drawing.sessions.sketches)
    app = create_app(drawing.sessions, drawing.sessions.config, CATALOG, [], [], [], guests=guests)
    replies.script(scripted({"type": "text", "text": "A lighthouse, then."}))
    drawing.provider.script(idea())
    with TestClient(app, client=("10.0.0.7", 50000)) as client:
        answer = client.post("/v1/guest/replies", json={"prompt": "a lighthouse film", "captcha": "ok"})
        lines = [json.loads(line) for line in answer.text.splitlines()]
        start = lines[0]
        shown = [line["sketch"] for line in lines if "sketch" in line]
        assert [one["state"] for one in shown] == ["drawing", "ready"] and {"type": "done"} in lines
        assert shown[-1]["url"].startswith("data:image/jpeg;base64,")
        (admission,) = drawing.store.guest_admissions.values()
        assert admission["cost_usd"] > CATALOG.sketch.usd_per_megapixel, "the reply's cost and the sketch's"
        read = client.get(f"/v1/guest/replies/{start['id']}", headers={"X-Moody-Guest": start["secret"]}).json()
        assert read["sketch"]["id"] == shown[0]["id"]
        made = client.post(
            "/v1/projects", headers=auth("alice-token"), json={"guest": {"id": start["id"], "secret": start["secret"]}}
        )
        assert made.status_code == 200, made.text
        carried = sketches_of(drawing, made.json()["project"]["id"])
    assert [one["state"] for one in carried] == ["drawing", "ready"] and {one["id"] for one in carried} == {shown[0]["id"]}
    assert carried[-1]["url"] and carried[-1]["caption"] == "A boat at dawn" and "url" not in carried[0]
    kinds = [row["kind"] for row in drawing.store.tables["project_events"].values()]
    assert kinds[:4] == ["user_message", "sketch", "text", "sketch"], "its frame stands between their words and the reply"
    uploaded = [data for data in drawing.store.tables["project_events"].values() if data["kind"] == "sketch"][-1]
    assert uploaded["data"]["path"].endswith(".jpg") and base64.b64decode(DRAWING) == DRAWN


def test_a_visitor_of_a_database_without_the_migration_is_answered_without_a_sketch(drawing):
    drawing.sessions.config = replace(drawing.sessions.config, turnstile_secret="s", turnstile_site_key="k")
    drawing.store.absent.add("sketches")
    replies = ScriptedProvider()
    guests = Guests(drawing.sessions, lambda token, address: True, lambda model, key: replies, drawing.sessions.sketches)
    replies.script(scripted({"type": "text", "text": "Yes."}))
    admitted = guests.admit("a boat", "", "", "ok", "203.0.113.9")
    lines = [json.loads(line) for line in guests.stream(admitted)]
    assert [line.get("type") for line in lines] == ["start", "text", "done"] and drawing.provider.requests == []


def test_the_frame_opens_once_the_answer_names_it_while_the_description_is_still_being_written():
    assert opening('{"draw": true, "shape": "wide", "caption": "Um barco') is None
    assert opening('{"draw": true, "shape": "wide", "caption": "Um \\"barco\\"", "prompt": "A bo') == ("wide", 'Um "barco')
    assert opening('{"draw": false, "shape": "", "caption": "", "prompt": ""}') is None


def test_an_answer_that_is_not_what_was_asked_draws_nothing():
    for written in ("no", "[1]", '{"draw": "yes", "prompt": "x"}', '{"draw": true, "prompt": ""}', '{"draw": true'):
        assert read_idea(written) is None
    assert read_idea('```json\n{"draw": true, "shape": "tall", "caption": "c." , "prompt": "p"}\n```').shape == "tall"


def test_a_jpegs_size_is_read_from_its_frame_header():
    assert jpeg_size(jpeg(640, 360)) == (640, 360)
    assert jpeg_size(b"\xff\xd8\xff\xd9") is None and jpeg_size(b"nothing") is None


def test_the_catalogs_price_is_the_cost_studys_and_its_frames_are_about_a_megapixel_or_less():
    study = json.loads((Path(__file__).parent.parent / "catalog" / "fal_costs.json").read_text())
    priced = {model["id"]: model["unit_price"] for model in study["models"]}
    hand: Hand = CATALOG.sketch
    assert priced[hand.endpoint] == priced[hand.picture_endpoint] == hand.usd_per_megapixel
    assert all(width * height <= 1_050_000 and width % 16 == height % 16 == 0 for _, width, height in hand.shapes)
    assert '"wide" (1024x576)' in decide_prompt(CATALOG)
