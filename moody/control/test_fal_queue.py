# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Exercise fal queue failures and durable replay through Moody's real queue client."""

from types import SimpleNamespace

import httpx
import pytest

import fal_jobs
import fal_queue
from generation import Fal
from scripted_fal import MUSIC, TEXT_TO_3D
from test_api import ALICE, FakeStore, ended, fal_catalog, message, new_project, reply, say, studio, tool_charges, tool_results, use

__all__ = ["fal_catalog", "studio"]

MODEL = "fal-ai/an-app"
BASE = f"https://queue.fal.run/{MODEL}/requests/r1"
HANDLE = {"request_id": "r1", "status_url": f"{BASE}/status?secret=private", "response_url": BASE, "cancel_url": f"{BASE}/cancel"}


@pytest.mark.parametrize(("status", "category", "action"), [
    (401, "authorization", "restore_access"), (429, "rate_limited", "resume_existing"),
])
def test_status_errors_report_the_recovery_action_without_canceling(status, category, action):
    seen = []

    def respond(request):
        seen.append(request.method)
        if request.method == "POST":
            return httpx.Response(200, json=HANDLE)
        return httpx.Response(status, json={"detail": HANDLE["status_url"]})

    fal = Fal("elt", transport=httpx.MockTransport(respond))
    with pytest.raises(fal_queue.QueueError) as failed:
        fal.run(MODEL, {"prompt": "hello"}, lambda: True, 0)
    assert failed.value.recovery == {"category": category, "job_state": "acknowledged", "next_action": action, "http_status": status}
    assert seen == ["POST", "GET"] and "secret" not in str(failed.value)


def test_a_transient_status_and_result_read_respect_retry_after_on_the_same_job(monkeypatch):
    seen, now = [], [0.0]
    monkeypatch.setattr(fal_queue, "time", SimpleNamespace(monotonic=lambda: now[0]))

    def respond(request):
        seen.append((request.method, request.url.path, now[0]))
        if request.method == "POST":
            return httpx.Response(200, json=HANDLE)
        if len(seen) == 2:
            return httpx.Response(429, headers={"retry-after": "9"}, json={"detail": "Busy"})
        if request.url.path.endswith("/status"):
            return httpx.Response(200, json={"status": "COMPLETED"})
        if len(seen) == 4:
            raise httpx.ReadError("Connection closed")
        return httpx.Response(200, json={"seed": 42}, headers={"x-fal-billable-units": "1.25"})

    fal = Fal("elt", transport=httpx.MockTransport(respond))
    fal.queue_sleep = lambda seconds: now.__setitem__(0, now[0] + seconds)
    assert fal.run(MODEL, {}, lambda: True, 20) == ({"seed": 42}, 1.25)
    assert [(method, at) for method, _, at in seen] == [("POST", 0), ("GET", 0), ("GET", 9), ("GET", 9), ("GET", 12)]


def test_only_an_explicit_stop_requests_cancellation_and_a_failed_put_is_unconfirmed():
    seen = []

    def respond(request):
        seen.append(request.method)
        if request.method == "POST":
            return httpx.Response(200, json=HANDLE)
        if request.method == "PUT":
            return httpx.Response(503)
        return httpx.Response(200, json={"status": "IN_QUEUE"})

    fal = Fal("elt", transport=httpx.MockTransport(respond))
    handle = fal.submit(MODEL, {})
    with pytest.raises(fal_queue.QueueError) as expired:
        fal.resume(handle, lambda: True, 0)
    assert expired.value.category == "wait_expired" and seen == ["POST", "GET"]
    with pytest.raises(fal_queue.GenerationStopped) as stopped:
        fal.resume(handle, lambda: False, 0)
    assert stopped.value.cancel_accepted is False and seen == ["POST", "GET", "PUT"]


def test_a_paid_result_with_a_failed_save_is_replayed_and_charged_once(studio, fal_catalog, monkeypatch):
    film = new_project(studio.client)
    keep = studio.agent.keep

    def interrupted(*args, **kwargs):
        raise OSError("The library write was interrupted.")

    monkeypatch.setattr(studio.agent, "keep", interrupted)
    boat = {"endpoint": TEXT_TO_3D, "input": {"prompt": "A wooden boat"}}
    studio.model.script(reply(use("fal_run", **boat)), reply(say("Save interrupted.")))
    message(studio.client, film["id"], "Build the boat.")
    original, = tool_charges(studio)
    job, = studio.store.tables["fal_jobs"].values()
    assert job["state"] == "result" and job["handle"]["request_id"]
    monkeypatch.setattr(studio.agent, "keep", keep)
    studio.agent.generator = Fal("fresh-worker-key", transport=fal_catalog.transport)
    studio.model.script(reply(use("fal_run", **boat)), reply(say("Saved.")))
    message(studio.client, film["id"], "Recover the boat.")
    assert len(fal_catalog.runs) == 1 and tool_charges(studio) == [original]
    done = ended(studio.client, film["id"])[-1]
    assert done["ok"] and done["media"] and "credits" not in done
    assert next(iter(studio.store.tables["fal_jobs"].values()))["state"] == "delivered"


def test_an_unacknowledged_submit_is_never_reissued_after_a_disconnect(studio, fal_catalog):
    film = new_project(studio.client)
    queue = fal_catalog.queue

    def drop_acknowledgement(request):
        response = queue(request)
        if request.method == "POST":
            raise httpx.ReadError("The provider accepted the POST but its reply was lost.")
        return response

    fal_catalog.queue = drop_acknowledgement
    boat = {"endpoint": TEXT_TO_3D, "input": {"prompt": "A wooden boat"}}
    for instruction in ("Build the boat.", "Recover the boat."):
        call = use("fal_run", **boat)
        studio.model.script(reply(call), reply(say("Awaiting reconciliation.")))
        message(studio.client, film["id"], instruction)
        error = ended(studio.client, film["id"])[-1]
        assert not error["ok"] and error["recovery"]["next_action"] == "reconcile_with_provider"
        assert '"next_action": "reconcile_with_provider"' in tool_results(studio.model.requests[-1])[call["id"]]["content"]
    assert len(fal_catalog.runs) == 1 and tool_charges(studio) == []


def test_an_interrupted_batch_rejoins_only_the_outstanding_member(studio, fal_catalog):
    film = new_project(studio.client)
    queue = fal_catalog.queue
    blocked = [True]

    def deny_one_status(request):
        if blocked[0] and request.url.path.endswith("000000000001/status"):
            return httpx.Response(401)
        return queue(request)

    fal_catalog.queue = deny_one_status
    score = {"model": MUSIC, "kind": "music", "prompt": "A quiet duet", "count": 2}
    studio.model.script(reply(use("generate_audio", **score)), reply(say("One take finished.")))
    message(studio.client, film["id"], "Make two takes.")
    first, = tool_charges(studio)
    assert len(ended(studio.client, film["id"])[-1]["media"]) == 1
    assert sorted(row["state"] for row in studio.store.tables["fal_jobs"].values()) == ["acknowledged", "delivered"]
    blocked[0] = False
    studio.model.script(reply(use("generate_audio", **score)), reply(say("Both takes are available.")))
    message(studio.client, film["id"], "Recover the outstanding take.")
    old, second = tool_charges(studio)
    assert len(fal_catalog.runs) == 2 and old == first
    assert old["reference"].rsplit(":", 1)[0] == second["reference"].rsplit(":", 1)[0]
    assert len(ended(studio.client, film["id"])[-1]["media"]) == 1


def test_a_concurrent_claim_and_a_later_replay_alias_share_the_original_member():
    store = FakeStore()
    project = store.insert("projects", {"turn_id": "turn"})

    def claim(reference):
        return fal_jobs.claim(store, project["id"], "turn", reference, "0" * 64, 1)[0]

    first = claim("original")
    duplicate = claim("retry")
    assert first.owned and not duplicate.owned
    assert duplicate.error().category == "already_running"
    first.changed(state="sending")
    assert claim("retry").error().category == "submit_uncertain"
    first.changed(state="result", handle=HANDLE)
    first.finish(delivered=True)
    assert claim("retry").error().category == "already_delivered"
    assert claim("deliberate new take").owned


def test_a_replayed_full_perk_settlement_cannot_debit_again_after_the_perk_ends(studio):
    new_project(studio.client)
    reference = "tool:turn:call"
    studio.store.insert("perk_usage", {"reference": reference, "user_id": ALICE.id})
    before = studio.store.profiles[ALICE.id]["credits"]
    charged, _, _ = studio.sessions.charge_generation(
        ALICE.id, "images", 0.1, endpoint=None, units={}, reference=reference, durable=True,
    )
    assert charged is None and studio.store.profiles[ALICE.id]["credits"] == before
    assert not tool_charges(studio)
