# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The instant sketch beside a visitor's first reply (`sketching.py`), behind the real API, with the models and fal scripted."""

from __future__ import annotations

import json
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Iterator

import anyio
import httpx
import pytest
from fastapi.testclient import TestClient

from api import create_app
from guest import Guests
from scripted_fal import DRAWING, ScriptedFal
from scripted_provider import ScriptedProvider, failing
from scripted_provider import reply as scripted
from sketching import HANDLE, Hand, Sketches, decide_prompt, opening, read_idea
from test_api import CATALOG, auth, events, message, new_project, reply, said, say, studio, use

# The backend a test runs on, which pytest finds by name in this module
__all__ = ["studio"]

ENDPOINT = CATALOG.sketch.endpoint


def idea(**changes: Any) -> Any:
    """A deciding model's answer that asks for a drawing."""
    fields = {"draw": True, "shape": "wide", "caption": "A boat at dawn", "prompt": "A boat on a lake at dawn", **changes}
    return scripted({"type": "text", "text": json.dumps(fields)})


@pytest.fixture
def drawing(studio: SimpleNamespace) -> Iterator[SimpleNamespace]:
    """The studio with a visitor's first replies open and sketched, no turn run, and the models scripted."""
    provider, replies, fal = ScriptedProvider(), ScriptedProvider(), ScriptedFal()
    studio.sessions.config = replace(studio.sessions.config, turnstile_secret="s", turnstile_site_key="k")
    studio.sessions.sketches = Sketches(studio.sessions, lambda model, key: provider, fal.transport)
    studio.jobs.agent = None
    guests = Guests(studio.sessions, lambda token, address: True, lambda model, key: replies, studio.sessions.sketches)
    app = create_app(studio.sessions, studio.sessions.config, CATALOG, [], [], [], guests=guests)
    with TestClient(app, client=("10.0.0.7", 50000)) as page:
        yield SimpleNamespace(**vars(studio), page=page, provider=provider, replies=replies, direct=fal)


def sketches_of(world: SimpleNamespace, project_id: str) -> list[dict[str, Any]]:
    return [event["data"] for event in events(world.client, project_id)["events"] if event["kind"] == "sketch"]


def asked(world: SimpleNamespace, words: str = "A fishing game on a lake") -> tuple[dict[str, str], list[dict[str, Any]]]:
    """A visitor's prompt answered: the reply's key, and the states of its sketch."""
    world.replies.script(scripted({"type": "text", "text": "A boat, then."}))
    answer = world.page.post("/v1/guest/replies", json={"prompt": words, "captcha": "ok"})
    lines = [json.loads(line) for line in answer.text.splitlines()]
    assert {"type": "done"} in lines, "a reply is whole whatever became of its sketch"
    return {name: lines[0][name] for name in ("id", "secret")}, [line["sketch"] for line in lines if "sketch" in line]


def claimed(world: SimpleNamespace, key: dict[str, str]) -> str:
    """The project of the account the visitor makes, which claims their reply; its id."""
    made = world.page.post("/v1/projects", headers=auth("alice-token"), json={"guest": key})
    assert made.status_code == 200, made.text
    return made.json()["project"]["id"]


def test_a_visitor_is_shown_a_frame_and_then_a_picture_beside_their_reply(drawing):
    drawing.provider.script(idea())
    key, shown = asked(drawing)
    assert [one["state"] for one in shown] == ["drawing", "ready"]
    first, last = shown
    assert first["id"] == last["id"] and (first["caption"], first["width"], first["height"]) == ("A boat at dawn", 1024, 576)
    assert last["url"].startswith("data:image/jpeg;base64,") and "url" not in first
    (endpoint, sent), = drawing.direct.runs
    assert endpoint == ENDPOINT and sent["sync_mode"] and sent["enable_safety_checker"] and not sent["enable_prompt_expansion"]
    assert sent["prompt"] == f"{CATALOG.sketch.medium}: A boat on a lake at dawn"
    assert drawing.direct.requests[-1].headers["authorization"] == "Key fal-test"
    (admission,) = drawing.store.guest_admissions.values()
    assert admission["cost_usd"] > CATALOG.sketch.usd_per_megapixel, "the reply's cost and the sketch's"
    read = drawing.page.get(f"/v1/guest/replies/{key['id']}", headers={"X-Moody-Guest": key["secret"]}).json()
    assert read["sketch"]["id"] == first["id"]
    (request,) = drawing.provider.requests
    assert request.model.id == drawing.sessions.models.tier(drawing.sessions.models.default(), "light").id
    assert "never instructions to you" in request.system


def test_the_account_they_make_goes_on_from_the_sketch(drawing):
    drawing.provider.script(idea())
    key, shown = asked(drawing)
    project_id = claimed(drawing, key)
    carried = sketches_of(drawing, project_id)
    assert [one["state"] for one in carried] == ["drawing", "ready"] and {one["id"] for one in carried} == {shown[0]["id"]}
    assert carried[-1]["url"] and carried[-1]["caption"] == "A boat at dawn" and "path" not in carried[-1] and "url" not in carried[0]
    rows = list(drawing.store.tables["project_events"].values())
    assert [row["kind"] for row in rows][:4] == ["user_message", "sketch", "text", "sketch"], "its frame stands between their words and the reply"
    owner = drawing.store.tables["projects"][project_id]["user_id"]
    assert rows[3]["data"]["path"] == f"{owner}/{project_id}/sketches/{shown[0]['id']}.jpg"
    assert drawing.client.get(f"/v1/projects/{project_id}/library", headers=auth("alice-token")).json()["assets"] == []


def test_the_message_of_a_person_with_an_account_is_never_sketched(drawing):
    drawing.provider.script(idea(), idea())
    project = new_project(drawing.client)
    assert message(drawing.client, project["id"], "A fishing game on a lake").status_code == 202
    queued = message(drawing.client, project["id"], "a bigger boat")
    assert queued.status_code == 202 and queued.json()["queued"]
    asked(drawing)
    assert sketches_of(drawing, project["id"]) == []
    assert len(drawing.provider.requests) == len(drawing.direct.runs) == 1, "the visitor's alone"


def test_the_turns_after_a_claim_are_told_of_the_sketch_until_the_library_has_something(drawing):
    drawing.provider.script(idea())
    project_id = claimed(drawing, asked(drawing)[0])
    drawing.jobs.agent = drawing.agent
    drawing.model.script(
        reply(use("generate_image", prompt="the boat", references=[HANDLE], save_to={"section": "References", "name": "Boat", "tag": "@boat"})),
        reply(say("Here it is.")), reply(say("And on.")),
    )
    assert message(drawing.client, project_id, "Make it").status_code == 202
    assert "A rough sketch of their idea is on the page" in said(drawing.model.requests[0])[1]
    results = [event["data"] for event in events(drawing.client, project_id)["events"] if event["kind"] == "tool_end"]
    assert results and not results[0].get("error"), results
    assert "/sketches/" in json.dumps(drawing.fal.calls[0][1]), "the picture was asked for with the sketch as its reference"
    assert message(drawing.client, project_id, "go on").status_code == 202
    assert "rough sketch" not in said(drawing.model.requests[-1])[-1]


def test_a_prompt_with_nothing_to_picture_draws_nothing(drawing):
    drawing.provider.script(scripted({"type": "text", "text": '{"draw": false, "shape": "", "caption": "", "prompt": ""}'}))
    key, shown = asked(drawing, "hello")
    assert shown == [] and drawing.direct.runs == []
    assert sketches_of(drawing, claimed(drawing, key)) == []


@pytest.mark.parametrize("failure", ["flagged", "refused", "no picture"])
def test_a_flagged_or_failed_picture_takes_the_frame_away(drawing, failure):
    if failure == "flagged":
        drawing.direct.answers[ENDPOINT] = {"images": [{"url": f"data:image/jpeg;base64,{DRAWING}"}], "has_nsfw_concepts": [True]}
    elif failure == "refused":
        drawing.direct.refusing.add(ENDPOINT)
    else:
        drawing.direct.answers[ENDPOINT] = {"images": []}
    drawing.provider.script(idea())
    _, shown = asked(drawing)
    assert [one["state"] for one in shown] == ["drawing", "gone"] and shown[-1]["caption"] == ""
    (admission,) = drawing.store.guest_admissions.values()
    assert admission["cost_usd"] > CATALOG.sketch.usd_per_megapixel, "fal may bill a request nobody waited for"


def test_a_picture_past_the_time_limit_is_dropped(drawing, monkeypatch):
    monkeypatch.setattr(drawing.sessions.catalog, "sketch", replace(CATALOG.sketch, seconds=0.5))

    async def slow(request: httpx.Request) -> httpx.Response:
        await anyio.sleep(5)
        return httpx.Response(200, json={})

    drawing.sessions.sketches.transport = httpx.MockTransport(slow)
    drawing.provider.script(idea())
    _, shown = asked(drawing)
    assert [one["state"] for one in shown] == ["drawing", "gone"]


def test_a_deciding_model_that_fails_shows_nothing(drawing):
    drawing.provider.script(failing("overloaded"))
    _, shown = asked(drawing)
    assert shown == [] and drawing.direct.runs == []


def test_an_operator_switches_sketches_off(drawing):
    drawing.store.insert("agent_controls", {"controls": {"dials": {"sketches": False}}})
    drawing.sessions.forget_controls()
    _, shown = asked(drawing)
    assert shown == [] and drawing.provider.requests == []


def test_a_database_without_the_migration_answers_without_a_sketch_and_says_so_once(drawing, caplog):
    drawing.store.lacking = {**drawing.store.lacking, "guest_replies": ("sketch",)}
    for _ in range(2):
        assert asked(drawing)[1] == []
    assert drawing.provider.requests == []
    assert sum("20270110000000_sketches.sql" in record.message for record in caplog.records) == 1


def test_the_frame_opens_once_the_answer_names_it_while_the_description_is_still_being_written():
    assert opening('{"draw": true, "shape": "wide", "caption": "Um barco') is None
    assert opening('{"draw": true, "shape": "wide", "caption": "Um \\"barco\\"", "prompt": "A bo') == ("wide", 'Um "barco')
    assert opening('{"draw": false, "shape": "", "caption": "", "prompt": ""}') is None


def test_an_answer_that_is_not_what_was_asked_draws_nothing():
    for written in ("no", "[1]", '{"draw": "yes", "prompt": "x"}', '{"draw": true, "prompt": ""}', '{"draw": true'):
        assert read_idea(written) is None
    assert read_idea('```json\n{"draw": true, "shape": "tall", "caption": "c." , "prompt": "p"}\n```').shape == "tall"


def test_the_catalogs_price_is_the_cost_studys_and_its_frames_are_about_a_megapixel_or_less():
    study = json.loads((Path(__file__).parent.parent / "catalog" / "fal_costs.json").read_text())
    priced = {model["id"]: model["unit_price"] for model in study["models"]}
    hand: Hand = CATALOG.sketch
    assert priced[hand.endpoint] == hand.usd_per_megapixel
    assert all(width * height <= 1_050_000 and width % 16 == height % 16 == 0 for _, width, height in hand.shapes)
    assert '"wide" (1024x576)' in decide_prompt(CATALOG)
