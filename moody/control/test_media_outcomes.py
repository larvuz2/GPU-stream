# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Measured ranking, preservation of model pins, and a user vote through a real tool entry point."""

from __future__ import annotations

import json
from dataclasses import replace
from typing import Any
from uuid import uuid4

import pytest

import media_outcomes as outcomes
from generation import IMAGE_MODELS
from service import Refused
from test_api import FakeStore, ended, fal_catalog, looks, message, new_project, reply, say, studio, tool_charges, tool_results, use

__all__ = ["fal_catalog", "studio"]

DEFAULT = "maker/curated/v1"
OTHER = "maker/alternate/v2"
MODELS = (DEFAULT, OTHER)


def add(
    store: FakeStore, project: str, endpoint: str, *, decision: str | None = None, task: str = "video",
    references: tuple[str, ...] = ("image",), elapsed: float = 30, credits: float = 10, status: str = "validated",
) -> None:
    """Give the database a measured attempt resembling a completed tool call."""
    call = str(uuid4())
    outcomes.observe(
        store, project, str(uuid4()), call, outcomes.Attempt(task, endpoint, references), status=status,
        elapsed_seconds=elapsed, credits=credits, duration_seconds=4 if status == "validated" else None,
    )
    if decision:
        store.update(outcomes.TABLE, {"feedback": decision}, call_id=f"eq.{call}")


def test_project_and_task_boundaries_preserve_the_curated_default_and_explicit_pins():
    store = FakeStore()

    def rank(**kwargs: Any) -> outcomes.Recommendation:
        return outcomes.recommend(store, "project", "video", MODELS, reference_mix=["image"], **kwargs)

    assert rank().endpoint == DEFAULT
    for _ in range(outcomes.MIN_SAMPLES):
        add(store, "project", DEFAULT, decision="reject")
        add(store, "someone-else", OTHER, decision="approve")
        add(store, "project", OTHER, task="reframe", decision="approve")
        add(store, "project", OTHER, references=("video",), decision="approve")
        add(store, "project", OTHER)
    assert rank().endpoint == DEFAULT
    assert rank().evidence[1].rated == 0, "unrated completions never count as approval or rejection"
    for _ in range(outcomes.MIN_SAMPLES):
        add(store, "project", OTHER, decision="approve")
    assert (rank().endpoint, rank().reason) == (OTHER, "measured_quality")
    assert (rank(pinned=DEFAULT).endpoint, rank(pinned=DEFAULT).reason) == (DEFAULT, "explicit_pin")
    assert (rank(pinned="maker/retired").endpoint, rank(pinned="maker/retired").reason) == (None, "pin_unavailable")


def test_measured_speed_and_credits_per_approved_second_include_their_guardrails():
    store = FakeStore()
    for _ in range(outcomes.MIN_SAMPLES):
        add(store, "project", DEFAULT, decision="approve", elapsed=30, credits=10)
        add(store, "project", OTHER, decision="approve", elapsed=10, credits=3)

    def rank(preference: str) -> outcomes.Recommendation:
        return outcomes.recommend(store, "project", "video", MODELS, reference_mix=["image"], preference=preference)

    assert rank("speed").reason == "measured_speed"
    assert rank("price").reason == "measured_price"
    assert rank("price").evidence[1].credits_per_accepted_unit == 0.75
    add(store, "project", OTHER, decision="reject", elapsed=90, credits=5)
    assert rank("speed").endpoint == DEFAULT and rank("speed").evidence[1].p95_seconds == 90
    assert rank("price").evidence[1].credits_per_accepted_unit == 1
    for _ in range(3):
        add(store, "project", OTHER, status="failed", credits=5)
    assert rank("price").endpoint == DEFAULT
    assert rank("price").evidence[1].credits_per_accepted_unit == 1.75


def test_uncertain_requests_leave_no_vote_and_a_rejoined_job_can_only_count_once():
    store = FakeStore()
    route = outcomes.Attempt("video", DEFAULT, ("image",))
    job = {"id": str(uuid4())}
    generation = str(uuid4())
    common = {"store": store, "project_id": "project", "turn_id": str(uuid4()), "route": route, "elapsed_seconds": 1,
              "jobs": [job], "terminal_failure": False, "generation_id": generation}
    outcomes.finish_call(**common, call_id="waiting", ok=False, charge=None, media=[], duration_seconds=None)
    assert store.rows(outcomes.TABLE) == []
    outcomes.finish_call(**common, call_id="receipt", ok=False, charge={"credits": 3}, media=[], duration_seconds=None)
    (pending,) = store.rows(outcomes.TABLE)
    assert pending["status"] == "unverified" and pending["generation_id"] is None
    media = [{"kind": "video", "path": "private.mp4", "made_with": generation}]
    outcomes.finish_call(**common, call_id="delivered", ok=True, charge=None, media=media, duration_seconds=4.5)
    outcomes.finish_call(**common, call_id="retried", ok=True, charge=None, media=media, duration_seconds=4.5)
    (record,) = store.rows(outcomes.TABLE)
    assert (record["status"], record["generation_id"], record["duration_seconds"], record["credits"]) == (
        "validated", generation, 4.5, 3,
    )
    assert "private.mp4" not in str(record)


def test_a_late_settlement_fills_missing_credits_without_replacing_a_vote():
    store = FakeStore()
    job, generation = str(uuid4()), str(uuid4())
    route = outcomes.Attempt("video", DEFAULT, ())
    outcomes.observe(store, "project", "turn", "first", route, status="validated", elapsed_seconds=5,
                     generation_id=generation, duration_seconds=4, job_id=job)
    store.update(outcomes.TABLE, {"feedback": "approve", "feedback_event_id": 3})
    outcomes.observe(store, "project", "another-turn", "second", route, status="validated", elapsed_seconds=9,
                     credits=7, generation_id=generation, duration_seconds=4, job_id=job)
    (observation,) = store.rows(outcomes.TABLE)
    assert (observation["credits"], observation["elapsed_seconds"], observation["feedback_event_id"]) == (7, 5, 3)


def test_a_full_perk_counts_as_zero_and_a_partial_perk_counts_the_actual_debit():
    store = FakeStore()
    receipt = {"project_id": "project", "reference": "tool:turn:call", "user_id": "owner"}
    store.insert("perk_usage", {**receipt, "credits": 23})
    assert outcomes.settled_credits(store, "other-project", receipt["reference"]) is None
    assert outcomes.settled_credits(store, "project", receipt["reference"]) == 0
    store.insert("credit_ledger", {**receipt, "delta": -3.75})
    assert outcomes.settled_credits(store, "project", receipt["reference"]) == 3.75


@looks
def test_a_cross_turn_rejoin_reuses_provenance_and_the_original_settled_debit(studio, fal_catalog, monkeypatch, media):
    client, model, store, agent = studio.client, studio.model, studio.store, studio.agent
    fal_catalog.files = media
    project_id = new_project(client)["id"]
    keep = agent.keep
    finish_call = outcomes.finish_call

    def lost_worker(*args: Any, **kwargs: Any) -> None:
        raise OSError("Worker dropped after receiving and settling the result.")

    def attempt_to_save(words: str) -> None:
        model.script(reply(use("generate_image", prompt="An otter", save_to={"section": "Shots", "name": "Take", "tag": "@take"})),
                     reply(say("Take update.")))
        assert message(client, project_id, words).status_code == 202

    monkeypatch.setattr(agent, "keep", lost_worker)
    monkeypatch.setattr(outcomes, "finish_call", lost_worker)
    attempt_to_save("Make this take.")
    (original_generation,) = store.rows("generation_inputs")
    (debit,) = tool_charges(studio)
    assert store.rows(outcomes.TABLE) == []
    monkeypatch.setattr(agent, "keep", keep)
    monkeypatch.setattr(outcomes, "finish_call", finish_call)
    attempt_to_save("Recover this take.")
    (observation,) = store.rows(outcomes.TABLE)
    assert len(fal_catalog.runs) == 1 and tool_charges(studio) == [debit]
    assert store.rows("generation_inputs") == [original_generation]
    assert observation["job_id"] == original_generation["media_job_id"]
    assert observation["generation_id"] == original_generation["id"] and observation["status"] == "validated"
    assert observation["credits"] == -debit["delta"]
    result = ended(client, project_id)[-1]
    assert "credits" not in result and result["media"][0]["made_with"] == original_generation["id"]


def test_resolver_recommends_a_measured_choice_without_submitting_and_keeps_the_pin(studio):
    client, model, store = studio.client, studio.model, studio.store
    project_id = new_project(client)["id"]
    for _ in range(outcomes.MIN_SAMPLES):
        add(store, project_id, IMAGE_MODELS["nano-banana-2"][0], decision="reject", task="image", references=())
        add(store, project_id, IMAGE_MODELS["quick"][0], decision="approve", task="image", references=())

    def plan(**brief: Any) -> dict[str, Any]:
        call = use("media_route", intent="image", **brief)
        model.script(reply(call), reply(say("Here is the plan.")))
        message(client, project_id, "Plan an image.")
        return json.loads(tool_results(model.requests[-1])[call["id"]]["content"])

    assert "model" not in plan(), "the person's own model makes it"
    trace = next(e["media_route"] for e in ended(client, project_id) if "media_route" in e)
    assert trace["ranking"]["pilot"] is False
    assert trace["ranking"]["recommended"] == IMAGE_MODELS["quick"][0]
    studio.sessions.config = replace(studio.sessions.config, media_ranking_percent=100)
    measured = plan()
    assert (measured["model"], measured["selection"]) == ("quick", "measured_quality")
    assert plan(model="best")["model"] == "best"
    assert studio.fal.calls == []


@looks
def test_a_saved_generation_can_only_be_rated_by_a_matching_user_message(studio, media):
    client, model, store = studio.client, studio.model, studio.store
    studio.fal.files = media
    project = new_project(client)
    project_id = project["id"]
    model.script(
        reply(use("generate_image", prompt="My unpublished scene", save_to={"section": "Shots", "name": "Take", "tag": "@take"})),
        reply(say("Here is your take.")),
    )
    message(client, project_id, "Generate a take")
    (record,) = store.rows(outcomes.TABLE)
    assert (record["project_id"], record["status"], record["feedback"]) == (project_id, "validated", None)
    assert record["credits"] > 0 and record["elapsed_seconds"] > 0
    assert record["generation_id"] == ended(client, project_id)[0]["media"][0]["made_with"]
    assert "My unpublished scene" not in str(record) and "@take" not in str(record)

    def vote(text: str, decision: str) -> dict[str, Any]:
        model.script(reply(use("media_feedback", tag="@take", decision=decision)), reply(say("Done.")))
        message(client, project_id, text)
        return store.rows(outcomes.TABLE)[0]

    assert vote("Looks fine to me", "approve")["feedback"] is None
    assert vote("reject @take", "approve")["feedback"] is None
    assert message(client, project_id, "approve @take", token="bob-token").status_code == 404
    assert store.rows(outcomes.TABLE)[0]["feedback"] is None
    accepted = vote("approve @take", "approve")
    assert accepted["feedback"] == "approve"
    assert vote("reject @take take 1", "reject")["feedback"] == "reject"

    event = store.rows("project_events", id=f"eq.{accepted['feedback_event_id']}")[0]
    (asset,) = store.rows("assets", project_id=f"eq.{project_id}", tag="eq.@take")
    with pytest.raises(Refused, match="newer vote"):
        outcomes.feedback(store, project_id, event["turn_id"], "@take", 1, "approve", asset)


def test_measured_order_pilot_is_stable_and_can_be_rolled_back(studio):
    projects = [f"project-{n}" for n in range(100)]

    def cohort(percent):
        return {project for project in projects if outcomes.use_measured_order(project, percent)}

    assert set() == cohort(0) < cohort(10) < cohort(50) < cohort(100) == set(projects)
    assert cohort(10) == cohort(10)
    with pytest.raises(ValueError, match="MOODY_MEDIA_RANKING_PERCENT"):
        replace(studio.sessions.config, media_ranking_percent=101)
