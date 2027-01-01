# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""What opens cloud engines and video (`Sessions.paid_for`: a plan, or credits bought or granted), that the agent's workspace needs only credits, and what the agent is told of a step that waits on either.

The accounts here are not exempt (`FakeStore.plan_free` off) and the
deployment sells plans (`selling`), so the gate is the one a new account
meets; a deployment that sells none asks for none. A new account's
credits are the free sign-up ones, which the ledger keeps under `signup`. What the agent is told is read from the tool
results the scripted model is sent, and what the page is shown from the
project's log.
"""

from __future__ import annotations

import dataclasses
import json
from types import SimpleNamespace

from scripted_fal import VIDEO
from scripted_treg import PICTURE
from datetime import timedelta

from service import OUT_OF_CREDITS_CALL, PLAN_NEEDED_CALL
from service_payments import PLAN_NEEDED
from test_api import (
    ALICE, CATALOG, STRIPE_KEY, WEBHOOK_SECRET, Tab, auth, ended, events, fal_catalog, message, moment, new_project, reply, say, studio, tool_results,
    treg_catalog, turn_state, use, week_spent, workspace_rows,
)
from turn import CREDITS_NEEDED, PLAN_STOPPED

# The backends a test runs on, which pytest finds by name in this module
__all__ = ["fal_catalog", "studio", "treg_catalog"]

# What the page says to a person, which a tool result must never hand the agent to repeat
PAGE_MONEY_WORDS = ("out of credits", "choose a plan", "top up", "add credits", "open with a plan", "$", "subscribe")


def without_plan(studio: SimpleNamespace) -> dict:
    """The studio for an account a new sign-up is: no plan, not exempt; returns a project of it."""
    studio.store.plan_free = False
    selling(studio)
    return new_project(studio.client)


def clip_made(studio: SimpleNamespace) -> None:
    """Record the account's free video as made, so every video after it needs a plan."""
    studio.store.insert("free_clips", {"user_id": ALICE.id, "slot": 1, "claimed_at": moment().isoformat(), "made_at": moment().isoformat()})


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
    clip_made(studio)
    for path, body in ((f"/v1/projects/{film['id']}/engines", {"app": "blender", "tier": "cpu"}), ("/v1/sessions", {"app": "blender", "tier": "cpu"})):
        refused = client.post(path, headers=auth("alice-token"), json=body)
        assert refused.status_code == 402 and refused.json()["detail"] == PLAN_NEEDED, "the status the page brings up its plans on"

    engine = use("engine_start", app="blender", tier="cpu")
    video = use("generate_video", prompt="A wide coast at dusk.", duration_seconds=6, resolution="720p", model="standard")
    model.script(reply(engine, video), reply(say("Both wait on you; here is the shot list meanwhile.")))
    assert message(client, film["id"], "Open Blender and make the coast shot").status_code == 202
    results = tool_results(model.requests[1])
    assert results[engine["id"]]["content"] == PLAN_NEEDED_CALL and results[video["id"]]["content"] == PLAN_NEEDED_CALL
    assert launcher.started == [] and fal.calls == [], "nothing reached a machine or a video model"
    assert limits_shown(studio, film["id"]) == ["plan"], "the page is shown the plan once a turn, and the turn goes on"
    assert "their video is one glimpse of at most 5 seconds, and it is already made" in turn_state(model.requests[0])
    assert "Your workspace: open" in turn_state(model.requests[0])

    studio.store.profiles[ALICE.id].update(plan="lite", plan_status="active")
    assert client.get("/v1/me", headers=auth("alice-token")).json()["has_plan"] is True
    model.script(reply(engine, video), reply(say("Blender is open and the shot is made.")))
    assert message(client, film["id"], "Now go").status_code == 202
    results = tool_results(model.requests[3])
    assert not results[engine["id"]].get("is_error") and not results[video["id"]].get("is_error")
    assert len(launcher.started) == 1 and len(fal.calls) == 1
    assert "Cloud machines and video: open" in turn_state(model.requests[2])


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
        assert "shows why" in text and "no confirmation or answer" in text and "waiting on them" not in text, "the agent never says it waits for one"
    # A plan's refusal is said once and plainly, with what is done instead
    for said in ("Say so once, in one plain sentence", "what you will do instead", "need a plan"):
        assert said in PLAN_NEEDED_CALL, said
    assert limits_shown(studio, film["id"]) == ["plan", "credits", "credits"], "the page is shown each limit once a turn"


def grant(studio: SimpleNamespace, credits: float, reason: str = "grant", reference: str = "grant:one") -> None:
    """Add credits to Alice's account as an operator's grant or a pack's purchase does (`moody_add_credits`)."""
    studio.store.rpc("moody_add_credits", p_user=ALICE.id, p_delta=credits, p_reason=reason, p_reference=reference)


def signed_up(studio: SimpleNamespace) -> None:
    """Record Alice's balance as her free sign-up credits, under the ledger's reason the database grants them with."""
    studio.store.insert("credit_ledger", {"user_id": ALICE.id, "delta": CATALOG.signup_credits, "reason": "signup"})


def test_an_account_without_a_plan_runs_its_workspace_on_granted_credits_charged_by_the_minute_and_stops_when_they_run_out(studio):
    client, model, launcher, store, sessions = studio.client, studio.model, studio.launcher, studio.store, studio.sessions
    film = without_plan(studio)
    store.profiles[ALICE.id]["credits"] = 0
    grant(studio, 50)
    build = use("workspace", command="python3 make_pdf.py", description="Making the PDF")
    model.script(reply(build), reply(say("The PDF is in the library.")))
    assert message(client, film["id"], "Make me a PDF of the storyboard").status_code == 202
    assert not tool_results(model.requests[1])[build["id"]].get("is_error"), "the workspace opens without a plan"
    (machine,) = workspace_rows(store)
    assert launcher.started and limits_shown(studio, film["id"]) == []

    assert sessions.hour_credits(CATALOG.workspace["tier"]) == 44, "the Starter tier's $0.38 an hour plus the machines' 15%"
    assert machine["credits_per_minute"] == sessions.minute_credits(CATALOG.workspace["tier"]) == 0.7333
    before = store.profiles[ALICE.id]["credits"]
    machine["charged_until"] = (moment() - timedelta(minutes=3, seconds=5)).isoformat()
    assert sessions.reconcile()["out_of_credits"] == 0
    (row,) = [row for row in store.tables["credit_ledger"].values() if row["reason"] == "compute"]
    assert (row["delta"], row["allowance"]) == (-round(3 * 0.7333, 3), 0), "three whole minutes, from the extra credits"
    assert store.profiles[ALICE.id]["credits"] == round(before - 3 * 0.7333, 3)

    store.profiles[ALICE.id]["credits"] = 0
    assert sessions.reconcile()["out_of_credits"] == 1 and machine["sandbox_id"] in launcher.stopped
    refused = message(client, film["id"], "Go on")
    assert refused.status_code == 402 and refused.json()["detail"] == "You are out of credits. Choose a plan to keep going."
    assert limits_shown(studio, film["id"]) == [], "the person meets the credits' stop, never the plan's"
    assert len(launcher.started) == 1


def test_sign_up_credits_alone_open_the_workspace_but_not_a_cloud_engine_or_a_video_which_say_what_opens_them(studio):
    client, model, launcher, fal = studio.client, studio.model, studio.launcher, studio.fal
    film = without_plan(studio)
    signed_up(studio)
    clip_made(studio)
    me = client.get("/v1/me", headers=auth("alice-token")).json()
    assert (me["has_plan"], me["engines_open"]) == (False, False)
    work = use("workspace", command="python3 make_pdf.py", description="Making the PDF")
    engine = use("engine_start", app="blender", tier="cpu")
    video = use("generate_video", prompt="A wide coast at dusk.", duration_seconds=6, resolution="720p", model="standard")
    model.script(reply(work, engine, video), reply(say("The PDF is ready; the engine and the video wait on you.")))
    assert message(client, film["id"], "Make the PDF, open Blender, and make the shot").status_code == 202
    results = tool_results(model.requests[1])
    assert not results[work["id"]].get("is_error"), "the workspace runs on the sign-up credits"
    assert results[engine["id"]]["content"] == PLAN_NEEDED_CALL and results[video["id"]]["content"] == PLAN_NEEDED_CALL
    assert [session["app"] for session, _, _ in launcher.started] == ["workspace"] and fal.calls == []
    (shown,) = [e["data"] for e in events(client, film["id"])["events"] if e["kind"] == "error"]
    assert shown == PLAN_STOPPED and "kept" in shown["message"] and "plan" in shown["message"]
    refused = client.post(f"/v1/projects/{film['id']}/engines", headers=auth("alice-token"), json={"app": "blender", "tier": "cpu"})
    assert refused.status_code == 402 and refused.json()["detail"] == PLAN_NEEDED
    assert "PDF" in PLAN_NEEDED_CALL and "workspace is open" in PLAN_NEEDED_CALL, "the agent is told its own files do not wait"


def test_credits_bought_or_granted_open_cloud_engines_and_video_without_a_plan(studio):
    client, model, launcher, fal = studio.client, studio.model, studio.launcher, studio.fal
    film = without_plan(studio)
    signed_up(studio)
    grant(studio, 1000, reason="purchase", reference="cs_one")
    assert client.get("/v1/me", headers=auth("alice-token")).json()["engines_open"] is True
    started = client.post(f"/v1/projects/{film['id']}/engines", headers=auth("alice-token"), json={"app": "blender", "tier": "cpu"})
    assert started.status_code == 200, started.text
    video = use("generate_video", prompt="A wide coast at dusk.", duration_seconds=6, resolution="720p", model="standard")
    model.script(reply(video), reply(say("The shot is made.")))
    assert message(client, film["id"], "Make the coast shot").status_code == 202
    assert not tool_results(model.requests[1])[video["id"]].get("is_error") and len(fal.calls) == 1
    assert "Cloud machines and video: open" in turn_state(model.requests[0])

    grant(studio, -1000, reason="purchase", reference="cs_two")
    grant(studio, 200, reference="grant:two")
    assert studio.sessions.paid_for(studio.store.profiles[ALICE.id]), "an operator's grant opens them as a pack does"
    grant(studio, -200, reference="grant:back")
    assert not studio.sessions.paid_for(studio.store.profiles[ALICE.id]), "a grant taken back leaves nothing paid for"
    assert len(launcher.started) == 1


def test_an_account_with_a_plan_opens_engines_video_and_its_workspace_as_before(studio):
    client, model, launcher, fal = studio.client, studio.model, studio.launcher, studio.fal
    film = without_plan(studio)
    studio.store.profiles[ALICE.id].update(plan="lite", plan_status="active")
    me = client.get("/v1/me", headers=auth("alice-token")).json()
    assert (me["has_plan"], me["engines_open"]) == (True, True)
    work = use("workspace", command="ls", description="Listing the files")
    engine = use("engine_start", app="blender", tier="cpu")
    video = use("generate_video", prompt="A wide coast at dusk.", duration_seconds=6, resolution="720p", model="standard")
    model.script(reply(work, engine, video), reply(say("All three ran.")))
    assert message(client, film["id"], "Go").status_code == 202
    results = tool_results(model.requests[1])
    assert not any(results[call["id"]].get("is_error") for call in (work, engine, video))
    assert sorted(session["app"] for session, _, _ in launcher.started) == ["blender", "workspace"] and len(fal.calls) == 1


def test_an_account_at_a_balance_of_nothing_meets_the_out_of_credits_stop_for_its_workspace(studio):
    client, model, launcher, store = studio.client, studio.model, studio.launcher, studio.store
    film = without_plan(studio)
    grant(studio, 10)
    # Half a credit starts the turn but pays no minute of the workspace, which is 0.7333 a minute
    store.profiles[ALICE.id]["credits"] = 0.5
    work = use("workspace", command="python3 make_pdf.py", description="Making the PDF")
    model.script(reply(work), reply(say("That waits on you.")))
    assert message(client, film["id"], "Make me a PDF").status_code == 202
    (end,) = ended(client, film["id"])
    assert not end["ok"] and end["summary"] == OUT_OF_CREDITS_CALL
    shown = [e["data"] for e in events(client, film["id"])["events"] if e["kind"] == "error"]
    assert shown == [CREDITS_NEEDED], "the credits' stop, never the plan's"
    assert workspace_rows(store) == [] and launcher.started == []

    store.profiles[ALICE.id]["credits"] = 0
    refused = message(client, film["id"], "Try again")
    assert refused.status_code == 402 and refused.json()["detail"] == "You are out of credits. Choose a plan to keep going."
