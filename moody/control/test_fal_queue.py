# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Exercise fal queue failures and durable replay through Moody's real queue client."""

from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from typing import Any

import httpx
import pytest

import fal_jobs
import fal_queue
from agent import PICKED_UP, WORKER_LOST
from generation import Fal
from history import UNFINISHED
from scripted_fal import MUSIC, TEXT_TO_3D, ScriptedFal
from test_api import (
    ALICE, FakeStore, ended, events, fal_catalog, message, new_project, reply, say, studio, tool_charges, tool_results, use,
)
from test_own_loop import moody, spoken, text_of

__all__ = ["fal_catalog", "moody", "studio"]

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


LOCKED = {"detail": "User is locked. Reason: Exhausted balance. Top up your balance at fal.ai/dashboard/billing."}


@pytest.mark.parametrize(("status", "body"), [
    (403, LOCKED), (403, {"detail": "User is locked. Reason: Admin lock."}), (402, {"detail": "Payment required"}),
])
def test_a_refusal_of_moodys_own_fal_account_is_billing_and_logged_for_the_operator(caplog, status, body):
    fal = Fal("elt", transport=httpx.MockTransport(lambda request: httpx.Response(status, json=body)))
    with pytest.raises(fal_queue.QueueError) as failed:
        fal.run(MODEL, {"prompt": "hello"}, lambda: True, 0)
    assert failed.value.recovery == {
        "category": "billing", "job_state": "rejected", "next_action": "restore_billing", "http_status": status,
    }
    assert "fal.ai/dashboard" not in str(failed.value) and not failed.value.can_fallback
    assert [record.levelname for record in caplog.records if record.name == "fal_queue"] == ["ERROR"]


def test_a_plain_denial_is_still_about_access_and_is_logged_for_the_operator(caplog):
    denied = httpx.MockTransport(lambda request: httpx.Response(403, json={"detail": "Not allowed to use this application"}))
    with pytest.raises(fal_queue.QueueError) as failed:
        Fal("elt", transport=denied).run(MODEL, {}, lambda: True, 0)
    assert failed.value.category == "authorization"
    assert [record.levelname for record in caplog.records if record.name == "fal_queue"] == ["ERROR"]


def test_the_chat_says_an_exhausted_fal_account_is_moodys_and_the_same_call_runs_once_it_is_paid(studio, fal_catalog):
    film, queue = new_project(studio.client), fal_catalog.queue
    fal_catalog.queue = lambda request: httpx.Response(403, json=LOCKED)
    lamp = {"prompt": "A lamp"}
    call = use("generate_image", **lamp)
    studio.model.script(reply(call), reply(say("Pictures are paused.")))
    before = studio.store.profiles[ALICE.id]["credits"]
    message(studio.client, film["id"], "A lamp")
    refused = ended(studio.client, film["id"])[-1]
    assert not refused["ok"] and refused["summary"] == fal_queue.ACCOUNT_REFUSED
    told = tool_results(studio.model.requests[-1])[call["id"]]["content"]
    assert fal_queue.ACCOUNT_REFUSED in told and "dashboard" not in told
    assert tool_charges(studio) == [] and before - studio.store.profiles[ALICE.id]["credits"] < 1, "only the agent's own turn"
    fal_catalog.queue = queue
    studio.model.script(reply(use("generate_image", **lamp)), reply(say("Made.")))
    message(studio.client, film["id"], "Try again")
    assert ended(studio.client, film["id"])[-1]["ok"] and len(fal_catalog.runs) == 1 and len(tool_charges(studio)) == 1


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


class SharedMember:
    """One fal job two workers claim: the first sent it as `r1`, and the second meets it under the first's live lease.

    `seen` is the provider's requests by method, and the clock is the
    test's own: the second worker's sleeps move it, and `at` calls what
    happens to the first worker at a second of it.
    """

    def __init__(self, monkeypatch: pytest.MonkeyPatch, state: str = "acknowledged") -> None:
        self.store = FakeStore()
        self.project = self.store.insert("projects", {"turn_id": "turn"})
        self.now, self.seen, self.at = 0.0, [], {}
        monkeypatch.setattr(fal_jobs, "time", SimpleNamespace(monotonic=lambda: self.now))
        self.fal = Fal("elt", transport=httpx.MockTransport(self.respond))
        self.fal.queue_sleep = self.sleep
        self.first = self.claim("first call")
        self.first.changed(state=state, **({"handle": HANDLE} if state == "acknowledged" else {}))
        self.second = self.claim("second call")

    def claim(self, reference: str) -> fal_jobs.Job:
        return fal_jobs.claim(self.store, self.project["id"], "turn", reference, "0" * 64, 1)[0]

    def respond(self, request: httpx.Request) -> httpx.Response:
        self.seen.append(request.method)
        return httpx.Response(200, json={"status": "COMPLETED"} if request.url.path.endswith("/status") else {"seed": 42})

    def sleep(self, seconds: float) -> None:
        self.now += seconds
        for second in [second for second in self.at if second <= self.now]:
            self.at.pop(second)()

    def lapse(self) -> None:
        """The first worker is gone: its lease runs out with nothing renewing it."""
        past = (datetime.now(timezone.utc) - timedelta(seconds=1)).isoformat()
        self.store.tables["fal_jobs"][self.first.row["id"]]["lease_until"] = past

    def run(self, seconds: float = 600, alive: Any = lambda: True) -> Any:
        return self.second.run(self.fal, MODEL, {}, alive, seconds)


def test_a_call_that_meets_another_workers_lease_waits_for_it_to_lapse_and_reads_the_same_request(monkeypatch):
    member = SharedMember(monkeypatch)
    member.at[70] = member.lapse
    assert member.run() == ({"seed": 42}, None)
    assert member.seen == ["GET", "GET"] and 70 <= member.now < 80, "one call waits it out, and nothing is submitted again"


def test_a_call_waiting_on_another_worker_reports_what_that_worker_delivered(monkeypatch):
    member = SharedMember(monkeypatch)

    def delivered() -> None:
        member.first.changed(state="result")
        member.first.finish(delivered=True)

    member.at[30] = delivered
    with pytest.raises(fal_queue.QueueError) as failed:
        member.run()
    assert failed.value.category == "already_delivered" and member.seen == []


def test_a_call_waiting_on_another_worker_ends_with_the_persons_stop_or_its_own_time(monkeypatch):
    member = SharedMember(monkeypatch)
    with pytest.raises(fal_queue.QueueError) as failed:
        member.run(seconds=40)
    assert failed.value.category == "already_running" and member.now == 40
    with pytest.raises(fal_queue.GenerationStopped) as stopped:
        member.run(alive=lambda: member.now < 50)
    assert stopped.value.cancel_accepted is False and member.seen == [], "only the request's owner may cancel it"


def test_a_submission_in_flight_is_waited_for_and_in_doubt_only_once_its_workers_lease_lapsed(monkeypatch):
    member = SharedMember(monkeypatch, state="sending")
    member.at[20] = member.lapse
    with pytest.raises(fal_queue.QueueError) as failed:
        member.run()
    assert failed.value.category == "submit_uncertain" and member.seen == [] and member.now >= 20


def test_a_turn_whose_worker_is_lost_while_a_generation_runs_is_picked_up_by_the_next_worker_with_the_same_request(moody, monkeypatch):
    client, provider, agent = moody.client, moody.provider, moody.agent
    provided = ScriptedFal()
    agent.generator = Fal("fal-test", transport=provided.transport)
    monkeypatch.setattr(fal_jobs, "CLAIM_SECONDS", 0.1)
    film = new_project(client)
    boat = {"endpoint": TEXT_TO_3D, "input": {"prompt": "A wooden boat"}}
    first, second = use("fal_run", **boat), use("fal_run", **boat)
    resume = agent.generator.resume

    def taken_away(*args: Any) -> Any:
        raise KeyboardInterrupt

    monkeypatch.setattr(agent.generator, "resume", taken_away)
    moody.jobs.agent = None
    provider.script(reply(first))
    message(client, film["id"], "Build the boat.")
    (started,) = moody.jobs.turns
    with pytest.raises(KeyboardInterrupt):
        agent.run(*started)
    left = events(client, film["id"])
    assert left["running"] and "turn_end" not in {event["kind"] for event in left["events"]}, "the turn is still the project's for the next worker"
    # What a worker killed before it could unwind leaves: a call with no end, and its lease live for a moment more
    written = moody.store.tables["project_events"]
    del written[next(key for key, row in written.items() if row["kind"] == "tool_end")]
    (job,) = moody.store.tables["fal_jobs"].values()
    job.update(owner="the lost worker", lease_until=(datetime.now(timezone.utc) + timedelta(seconds=1)).isoformat())

    monkeypatch.setattr(agent.generator, "resume", resume)
    provider.script(reply(second), reply(say("Your boat is ready.")))
    agent.run(*started)
    lost, made = ended(client, film["id"])
    assert (lost["call_id"], lost["ok"], lost["summary"]) == (first["id"], False, WORKER_LOST), "the page shows no call running that is not"
    assert made["ok"] and made["media"] and len(provided.runs) == 1, "the one request sent is the one read"
    assert PICKED_UP in spoken(provider.requests[1])[0] and text_of(answered_in(provider.requests[1], first["id"])) == UNFINISHED
    assert not events(client, film["id"])["running"]


def answered_in(request: Any, call_id: str) -> Any:
    """The result a request's conversation carries for a call, in whichever message answers it."""
    return next(part for kept in request.messages for part in kept["parts"] if part["type"] == "tool_result" and part["id"] == call_id)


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
