# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""What needs a plan (`Sessions.has_plan`): cloud engines, the agent's workspace, and video; and what the agent is told of a step that waits on one, or on credits.

The accounts here are not exempt (`FakeStore.plan_free` off) and the
deployment sells plans (`selling`), so the gate is the one a new account
meets; a deployment that sells none asks for none. What the agent is told is read from the tool
results the scripted model is sent, and what the page is shown from the
project's log.
"""

from __future__ import annotations

import dataclasses
import json
from types import SimpleNamespace

from scripted_fal import VIDEO
from scripted_treg import PICTURE
from service import OUT_OF_CREDITS_CALL, PLAN_NEEDED, PLAN_NEEDED_CALL
from test_api import (
    ALICE, STRIPE_KEY, WEBHOOK_SECRET, Tab, auth, events, fal_catalog, message, new_project, reply, say, studio, tool_results, treg_catalog, turn_state, use,
    week_spent,
)

# The backends a test runs on, which pytest finds by name in this module
__all__ = ["fal_catalog", "studio", "treg_catalog"]

# What the page says to a person, which a tool result must never hand the agent to repeat
PAGE_MONEY_WORDS = ("out of credits", "choose a plan", "top up", "add credits", "open with a plan", "$", "subscribe")


def without_plan(studio: SimpleNamespace) -> dict:
    """The studio for an account a new sign-up is: no plan, not exempt; returns a project of it."""
    studio.store.plan_free = False
    selling(studio)
    return new_project(studio.client)


def selling(studio: SimpleNamespace, sells: bool = True) -> None:
    """Have the studio's deployment sell plans, as one with Stripe's keys does, or sell none."""
    keys = (STRIPE_KEY, WEBHOOK_SECRET) if sells else ("", "")
    studio.sessions.config = dataclasses.replace(studio.sessions.config, stripe_key=keys[0], stripe_webhook_secret=keys[1])


def limits_shown(studio: SimpleNamespace, project_id: str) -> list[str]:
    """The limits the page was shown in a project's log, in order."""
    return [e["data"]["limit"] for e in events(studio.client, project_id)["events"] if e["kind"] == "error" and "limit" in e["data"]]


def test_a_cloud_engine_and_a_video_refuse_without_a_plan_and_run_with_one(studio):
    client, model, launcher, fal = studio.client, studio.model, studio.launcher, studio.fal
    film = without_plan(studio)
    assert client.get("/v1/me", headers=auth("alice-token")).json()["has_plan"] is False
    for path, body in ((f"/v1/projects/{film['id']}/engines", {"app": "blender", "tier": "cpu"}), ("/v1/sessions", {"app": "blender", "tier": "cpu"})):
        refused = client.post(path, headers=auth("alice-token"), json=body)
        assert refused.status_code == 402 and refused.json()["detail"] == PLAN_NEEDED, "the status the page brings up its plans on"

    engine = use("engine_start", app="blender", tier="cpu")
    video = use("generate_video", prompt="A wide coast at dusk.", duration_seconds=6, resolution="720p")
    model.script(reply(engine, video), reply(say("Both wait on you; here is the shot list meanwhile.")))
    assert message(client, film["id"], "Open Blender and make the coast shot").status_code == 202
    results = tool_results(model.requests[1])
    assert results[engine["id"]]["content"] == PLAN_NEEDED_CALL and results[video["id"]]["content"] == PLAN_NEEDED_CALL
    assert launcher.started == [] and fal.calls == [], "nothing reached a machine or a video model"
    assert limits_shown(studio, film["id"]) == ["plan"], "the page is shown the plan once a turn, and the turn goes on"
    assert "Cloud machines, your workspace, and video: not open for this account yet" in turn_state(model.requests[0])

    studio.store.profiles[ALICE.id].update(plan="lite", plan_status="active")
    assert client.get("/v1/me", headers=auth("alice-token")).json()["has_plan"] is True
    model.script(reply(engine, video), reply(say("Blender is open and the shot is made.")))
    assert message(client, film["id"], "Now go").status_code == 202
    results = tool_results(model.requests[3])
    assert not results[engine["id"]].get("is_error") and not results[video["id"]].get("is_error")
    assert len(launcher.started) == 1 and len(fal.calls) == 1
    assert "Cloud machines, your workspace, and video: open" in turn_state(model.requests[2])


def test_an_exempt_account_opens_engines_without_a_plan(studio):
    film = without_plan(studio)
    studio.store.profiles[ALICE.id]["plan_free"] = True
    started = studio.client.post(f"/v1/projects/{film['id']}/engines", headers=auth("alice-token"), json={"app": "blender", "tier": "cpu"})
    assert started.status_code == 200, started.text


def test_a_deployment_that_sells_no_plan_opens_engines_to_an_account_without_one(studio):
    film = without_plan(studio)
    selling(studio, False)
    assert studio.client.get("/v1/me", headers=auth("alice-token")).json()["has_plan"] is True
    started = studio.client.post(f"/v1/projects/{film['id']}/engines", headers=auth("alice-token"), json={"app": "blender", "tier": "cpu"})
    assert started.status_code == 200, started.text


def test_a_video_model_through_fal_run_or_treg_call_refuses_without_a_plan(studio, fal_catalog, treg_catalog, monkeypatch):
    client, model = studio.client, studio.model
    film = without_plan(studio)
    monkeypatch.setattr(studio.agent, "treg_item", lambda tool: "videos")
    ran = use("fal_run", endpoint=VIDEO, input={"prompt": "a coast at dusk"})
    called = use("treg_call", tool=PICTURE, input={"input": {"prompt": "a coast"}})
    model.script(reply(ran, called), reply(say("That waits on you.")))
    assert message(client, film["id"], "Make the coast move").status_code == 202
    results = tool_results(model.requests[1])
    assert results[ran["id"]]["content"] == PLAN_NEEDED_CALL and results[called["id"]]["content"] == PLAN_NEEDED_CALL
    assert not [r for r in fal_catalog.requests if r.url.host == "queue.fal.run"] and treg_catalog.calls == [], "no video model was reached"


def test_a_browser_engine_runs_without_a_plan(studio):
    client, model = studio.client, studio.model
    film = without_plan(studio)
    Tab(studio, film["id"])
    started = use("engine_start", app="filmcraft", tier="browser")
    model.script(reply(started), reply(say("FilmCraft is open in your tab.")))
    assert message(client, film["id"], "Cut it with me").status_code == 202
    opened = json.loads(tool_results(model.requests[1])[started["id"]]["content"])
    assert opened["status"] == "running" and opened["tier"] == "browser"
    assert limits_shown(studio, film["id"]) == []


def test_the_no_plan_and_out_of_credits_results_carry_no_money_wording_for_the_agent(studio, monkeypatch):
    client, model, store = studio.client, studio.model, studio.store
    film = without_plan(studio)
    store.profiles[ALICE.id]["credits"] = 0.5
    # The turn starts on half a credit, and a spending call reads the balance afresh, which has run out by then
    monkeypatch.setattr(studio.sessions, "balance", lambda user_id: 0)
    engine = use("engine_start", app="blender", tier="cpu")
    picture = use("generate_image", prompt="A lighthouse at dusk")
    model.script(reply(engine, picture), reply(say("Those wait on you.")))
    assert message(client, film["id"], "Open Blender and draw the lighthouse").status_code == 202
    told = tool_results(model.requests[1])
    assert told[engine["id"]]["content"] == PLAN_NEEDED_CALL and told[picture["id"]]["content"] == OUT_OF_CREDITS_CALL

    store.profiles[ALICE.id].update(plan="lite", plan_status="active")
    week_spent(store, ALICE, "lite")
    model.script(reply(engine), reply(say("That waits on you.")))
    assert message(client, film["id"], "Open Blender").status_code == 202
    assert tool_results(model.requests[3])[engine["id"]]["content"] == OUT_OF_CREDITS_CALL, (
        "a machine the balance cannot pay a minute of, whatever the page is told")
    for text in (PLAN_NEEDED_CALL, OUT_OF_CREDITS_CALL):
        assert not any(word in text.lower() for word in PAGE_MONEY_WORDS), text
        assert "waiting on them" in text
    # A plan's refusal is said once and plainly, with what is done instead
    for said in ("Say so once, in one plain sentence", "what you will do instead", "need a plan"):
        assert said in PLAN_NEEDED_CALL, said
    assert limits_shown(studio, film["id"]) == ["plan", "credits", "credits"], "the page is shown each limit once a turn"
