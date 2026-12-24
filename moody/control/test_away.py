# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Work for a person who is away (`away.py`): who it is claimed for, what a visit makes and charges, and the hand-off."""

from __future__ import annotations

import json
import random
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from typing import Any

import pytest

import away
import looks
from admin import Reports
from generation import Price
from scripted_provider import ScriptedProvider, failing
from scripted_provider import reply as scripted
from test_api import CATALOG, FakeFal, auth, events, message, new_project, say, studio
from test_api import reply as sdk_reply
from test_own_loop import CLAUDE_SDK, MOODY, moody, on, stand_in

# The backends the tests run on, which pytest finds by name in this module
__all__ = ["moody", "studio"]

IMAGE_ENDPOINTS = ("google/nano-banana-3", "google/nano-banana-3/edit", away.LAYOUT_EDIT, away.LAYOUT_WORDS)
LEAD, PICTURE, ANALYSIS, WORDS, TAKE, WRITER = (
    "leading a small crew", "You write the prompt of one picture", "specific reading of a person's",
    "write the next words", "You write one video take", "you and your crew made the",
)


class AwayFal(FakeFal):
    """fal with the picture models a visit uses priced, as fal bills them by tokens."""

    def price(self, model: str) -> Price | None:
        return Price(1.0, "unit") if model in IMAGE_ENDPOINTS else super().price(model)

    def cost(self, model: str, units: dict[str, float]) -> float | None:
        return 0.085 if model in IMAGE_ENDPOINTS else super().cost(model, units)


def said(value: Any) -> Any:
    """A scripted reply whose words are a JSON object."""
    return scripted({"type": "text", "text": json.dumps(value)})


def lead(*pieces: dict[str, Any], **more: Any) -> Any:
    return said({"worth": True, "pieces": list(pieces), **more})


def piece(kind: str, title: str, **more: Any) -> dict[str, Any]:
    return {"kind": kind, "title": title, "brief": f"Make {title} as the story has it.", **more}


def written(keep: list[int], text: str = "Tried the lamp room next. The glass reads flat still; fix it or move on?") -> Any:
    return said({"send": True, "keep": keep, "text": text, "options": [{"label": "Fix the glass", "note": "One more pass"}]})


def ago(**given: float) -> str:
    return (datetime.now(timezone.utc) - timedelta(**given)).isoformat()


def setting(world: SimpleNamespace, settings: dict[str, Any] | None = None, credits: float = 10_000) -> SimpleNamespace:
    """A studio with one project the person wrote in twice, who has been away two hours and whose visit is due."""
    client, store = world.client, world.store
    project = new_project(client)
    for words in ("A short film about a lighthouse keeper.", "Start with the harbor at dawn."):
        store.insert("project_events", {"project_id": project["id"], "kind": "user_message", "data": {"text": words}})
    store.tables["projects"][project["id"]]["attention"] = None
    profile = store.profiles[store.tables["projects"][project["id"]]["user_id"]]
    profile.update(credits=credits, last_seen_at=ago(hours=2), away_next_at=ago(minutes=1), settings=dict(settings or {}))
    provider = ScriptedProvider()
    fal = AwayFal()
    return SimpleNamespace(world=world, client=client, store=store, project=project, profile=profile, provider=provider, fal=fal)


def claimed(there: SimpleNamespace) -> list[str]:
    """One round of claims, and the runs it handed to jobs."""
    jobs = there.world.jobs
    before = len(jobs.visits)
    away.claim(there.world.sessions, random.Random(1))
    return jobs.visits[before:]


def visit(there: SimpleNamespace) -> dict[str, Any]:
    """Claim the visit due and do it; returns its run as closed."""
    (run_id,) = claimed(there)
    away.run_away(there.world.sessions, lambda model, key: there.provider, there.fal, run_id)
    assert not there.provider.ran_dry, "the visit asked for more than the test scripted"
    return there.store.tables["away_runs"][run_id]


def due_again(there: SimpleNamespace) -> None:
    there.profile.update(last_seen_at=ago(hours=2), away_next_at=ago(minutes=1))


def logged(there: SimpleNamespace, kind: str) -> list[dict[str, Any]]:
    return [e for e in there.store.tables["project_events"].values() if e["kind"] == kind]


def ledger(there: SimpleNamespace) -> list[dict[str, Any]]:
    return list(there.store.tables["credit_ledger"].values())


def scripted_picture_visit(there: SimpleNamespace) -> None:
    there.provider.script_agent(LEAD, lead(piece("picture", "Lamp room", section="Environments")))
    there.provider.script_agent(PICTURE, said({"prompt": "The lamp room at dawn.", "aspect_ratio": "16:9"}))
    there.provider.script_agent(WRITER, written([1]))


def test_a_delivered_visit_writes_its_event_keeps_a_proposed_picture_and_charges_once(studio):
    there = setting(studio)
    scripted_picture_visit(there)
    run = visit(there)
    (event,) = logged(there, "away")
    data = event["data"]
    assert run["status"] == "delivered" and event["turn_id"] is None
    assert [one["tag"] for one in data["pictures"]] == ["@idea-lamp-room"]
    assert data["notes"] == [] and data["take"] is None and data["options"][0]["label"] == "Fix the glass"
    assert [endpoint for endpoint, _ in there.fal.calls] == ["google/nano-banana-3"]
    asset = there.store.tables["assets"][data["pictures"][0]["asset_id"]]
    assert asset["metadata"]["status"] == "proposed"
    assert sorted(row["reason"] for row in ledger(there)) == ["agent", "images"]
    assert 0 < data["credits"] == run["credits"] <= 50.4
    assert there.store.tables["fal_jobs"] == {}
    away.finish(there.world.sessions, run["id"], "delivered", 0.3, away.Delivery(data, None, []), away.NOTHING_CHARGED)
    assert len(ledger(there)) == 2 and len(logged(there, "away")) == 1


def test_nothing_worth_doing_shows_nothing_charges_nothing_and_is_not_asked_again_until_they_write(studio):
    there = setting(studio)
    there.provider.script_agent(LEAD, said({"worth": False}))
    run = visit(there)
    assert run["status"] == "passed" and run["cost_usd"] > 0
    assert there.fal.calls == [] and ledger(there) == [] and logged(there, "away") == []
    due_again(there)
    assert claimed(there) == []
    there.store.insert("project_events", {"project_id": there.project["id"], "kind": "user_message", "data": {"text": "More."}})
    due_again(there)
    assert len(claimed(there)) == 1


def test_a_message_that_arrives_while_the_visit_works_overtakes_it(studio):
    there = setting(studio)
    scripted_picture_visit(there)

    def interrupted(request: Any) -> Any:
        there.store.insert("project_events", {"project_id": there.project["id"], "kind": "user_message", "data": {"text": "Wait."}})
        return written([1])

    there.provider.agent_steps[WRITER] = [interrupted]
    run = visit(there)
    assert run["status"] == "overtaken"
    assert ledger(there) == [] and logged(there, "away") == [] and there.store.tables["assets"] == {}


def test_a_piece_that_fails_leaves_the_others_to_land(studio):
    there = setting(studio, {"away_budget": "5"})
    there.provider.script_agent(LEAD, lead(piece("words", "Next scene"), piece("analysis", "Pacing")))
    there.provider.script_agent(WORDS, failing("overloaded"))
    there.provider.script_agent(ANALYSIS, said({"title": "Pacing", "text": "The harbor holds; the stairs rush."}))
    there.provider.script_agent(WRITER, written([1]))
    assert visit(there)["status"] == "delivered"
    (event,) = logged(there, "away")
    assert [note["title"] for note in event["data"]["notes"]] == ["Pacing"]


def test_a_dropped_picture_is_neither_shown_nor_kept_but_counted_in_what_the_visit_cost(studio):
    there = setting(studio, {"away_budget": "5"})
    there.provider.script_agent(LEAD, lead(piece("picture", "Lamp room"), piece("picture", "Stairs")))
    there.provider.script_agent(PICTURE, *[said({"prompt": "A view."}), said({"prompt": "Another view."})])
    there.provider.script_agent(WRITER, written([2]))
    run = visit(there)
    (event,) = logged(there, "away")
    assert len(event["data"]["pictures"]) == 1 and len(there.store.tables["assets"]) == 1
    assert len(there.fal.calls) == 2
    totals = Reports(there.store, CATALOG).overview()["spend"]["away"]
    assert totals["delivered"] == 1 and totals["absorbed_usd"] == 0 and totals["credits"] == run["credits"]


def test_a_message_with_a_link_is_shown_to_nobody(studio):
    there = setting(studio)
    scripted_picture_visit(there)
    there.provider.agent_steps[WRITER] = [written([1], "See www.example.com for more.")]
    assert visit(there)["status"] == "failed"
    assert ledger(there) == [] and there.store.tables["assets"] == {}


NEEDS_PLUGIN = {"label": "Try generating the soundtrack from this", "note": "Only works if the Sound plugin is available now"}
CANNOT = "I can't generate the score here."


@pytest.mark.parametrize(
    "wrong",
    [
        {"text": f"Tried the lamp room next. {CANNOT}"},
        {"options": [{"label": "Fix the glass", "note": ""}, NEEDS_PLUGIN]},
        {"options": [{"label": "Add the Sound plugin", "note": ""}]},
    ],
)
def test_a_message_that_asks_for_a_plug_in_or_says_sound_cannot_be_made_is_written_again_and_never_shown(studio, wrong):
    there = setting(studio)
    scripted_picture_visit(there)
    right = {"send": True, "keep": [1], "text": "Tried the lamp room next.", "options": [{"label": "Fix the glass", "note": ""}]}
    again = written([1], "Tried the lamp room next. I can score it from here.")
    there.provider.agent_steps[WRITER] = [said({**right, **wrong}), again]
    assert visit(there)["status"] == "delivered"
    (event,) = logged(there, "away")
    assert event["data"]["text"] == "Tried the lamp room next. I can score it from here."
    first, second = [request for request in there.provider.requests if WRITER in request.system]
    asked = json.dumps(second.messages[0]["parts"][len(first.messages[0]["parts"]):])
    assert "cannot be shown" in asked and "no plug-in" in asked, "it is told why"


def test_a_message_that_turns_the_person_away_twice_is_shown_to_nobody(studio):
    there = setting(studio)
    scripted_picture_visit(there)
    there.provider.agent_steps[WRITER] = [written([1], CANNOT), written([1], CANNOT)]
    assert visit(there)["status"] == "failed"
    assert ledger(there) == [] and logged(there, "away") == []


def test_a_note_or_a_plan_step_that_says_moody_cannot_make_sound_is_left_out(studio):
    there = setting(studio, {"away_budget": "20"})
    plan = [{"step": "Add the Sound plugin for the score", "done": False}, {"step": "Score the lamp room", "done": False}]
    there.provider.script_agent(LEAD, lead(piece("analysis", "Sound"), piece("analysis", "Pacing"), plan=plan))
    there.provider.script_agent(
        ANALYSIS,
        said({"title": "Sound", "text": f"The harbor holds. {CANNOT}"}),
        said({"title": "Pacing", "text": "The stairs rush."}),
    )
    there.provider.script_agent(WRITER, written([1]))
    run = visit(there)
    (event,) = logged(there, "away")
    assert [note["text"] for note in event["data"]["notes"]] == ["The stairs rush."]
    assert run["plan"] == [{"step": "Score the lamp room", "done": False}]


def test_the_lead_reads_the_project_without_what_the_assistant_said_that_is_false_of_moody(studio):
    there = setting(studio)
    for kind, data in (
        ("text", {"text": f"The harbor is cut. {CANNOT}"}),
        ("text", {"text": "Add the Sound plugin for that part."}),
        ("user_message", {"text": "Where is the Sound plugin?"}),
        ("ask", {"question": "Can you add the Sound plugin?", "options": ["Yes", "No"]}),
    ):
        there.store.insert("project_events", {"project_id": there.project["id"], "kind": kind, "data": data})
    about = away.digest(there.world.sessions, there.store.tables["projects"][there.project["id"]], [])
    assert "The assistant: The harbor is cut.\n" in about and CANNOT not in about and "that part" not in about
    assert "The person: Where is the Sound plugin?" in about, "what the person wrote is theirs"
    assert "A question waits" not in about, "nor is a question for a plug-in one that waits for them"


def test_the_crew_is_told_that_moody_makes_sound_pictures_and_video_itself(studio):
    there = setting(studio)
    scripted_picture_visit(there)
    visit(there)
    systems = [request.system for request in there.provider.requests]
    told = [" ".join(system.split()) for system in systems if LEAD in system or WRITER in system]
    assert len(told) == 2 and all("makes music, sound effects, voices, pictures, and video itself" in system for system in told)


@pytest.mark.parametrize("level", sorted(away.CREW))
def test_each_daily_limit_holds_a_visit_to_its_crew(level):
    offered = [piece("picture", f"Shot {n}") for n in range(12)] + [piece("words", f"Scene {n}") for n in range(12)]
    briefs, _ = away.read_plan(
        json.dumps({"worth": True, "pieces": offered}), {"library_sections": []}, set(),
        away.CREW[level], min(away.CREW[level], away.PICTURES_MOST), True,
    )
    assert len(briefs) == min(away.CREW[level], away.PICTURES_MOST + away.NOTES_MOST)


def test_a_larger_limit_keeps_a_plan_the_next_visit_reads(studio):
    there = setting(studio, {"away_budget": "20"})
    there.provider.script_agent(LEAD, lead(piece("words", "Next scene"), plan=[{"step": "Lamp room", "done": False}]))
    there.provider.script_agent(WORDS, said({"title": "Next scene", "text": "The keeper climbs."}))
    there.provider.script_agent(WRITER, written([1]))
    visit(there)
    about = away.digest(there.world.sessions, there.store.tables["projects"][there.project["id"]], [])
    assert "Lamp room" in about and "they have not answered" in about


def test_a_take_is_shown_on_its_card_after_the_message_and_never_sent(studio):
    there = setting(studio, {"away_budget": "5"})
    take = {
        "take_id": "harbor-1", "title": "Harbor", "duration_seconds": 5,
        "beats": [{"start": 0, "end": 5, "action": "The harbor wakes.", "camera": "Wide, locked off."}],
    }
    there.provider.script_agent(LEAD, lead(piece("take", "Harbor take")))
    there.provider.script_agent(TAKE, said({"title": "Harbor at dawn", "takes": [take]}))
    there.provider.script_agent(WRITER, written([1]))
    visit(there)
    (event,), (card,) = logged(there, "away"), logged(there, "ui")
    assert card["id"] > event["id"] and card["data"]["ui_id"] == event["data"]["take"]
    assert card["data"]["kind"] == "take" and card["data"]["waits"] and there.fal.calls == []
    assert there.store.tables["projects"][there.project["id"]]["attention"] == "input"


def test_a_visits_pictures_and_take_are_made_in_the_films_fixed_look_and_its_lettering_is_not(studio):
    there, light = setting(studio, {"away_budget": "20"}), "lt-low-key-person"
    sessions, project, say_light = there.world.sessions, there.store.tables["projects"][there.project["id"]], looks.frame(light).say
    look = looks.Look("film", light=light)
    entry = sessions.new_asset(project, looks.SECTION, "Film look", look.tag, "", {looks.RECORD: look.record(), "status": "approved"})
    sessions.store_media(project, entry, looks.picture(light), "image/webp", "frame.webp", {looks.FRAME_MARK: light})
    take = {
        "take_id": "harbor-1", "title": "Harbor", "duration_seconds": 5, "scene": "harbor",
        "beats": [{"start": 0, "end": 5, "action": "The harbor wakes.", "camera": "Wide, locked off."}],
    }
    there.provider.script_agent(LEAD, lead(piece("picture", "Lamp room"), piece("picture", "Title card"), piece("take", "Harbor take")))
    there.provider.script_agent(PICTURE, said({"prompt": "The lamp room."}), said({"prompt": "The title.", "lettering": True}))
    there.provider.script_agent(TAKE, said({"title": "Harbor at dawn", "takes": [take]}))
    there.provider.script_agent(WRITER, written([1, 2, 3]))
    assert visit(there)["status"] == "delivered"
    sent = {"lettering" if "The title." in body["prompt"] else "frame": body for _, body in there.fal.calls}
    assert say_light in sent["frame"]["prompt"] and looks.BOTH in sent["frame"]["prompt"] and len(sent["frame"]["image_urls"]) == 1
    assert say_light not in sent["lettering"]["prompt"] and "image_urls" not in sent["lettering"]
    marks = [row["media"][0].get(looks.KEY_MARK) for row in there.store.tables["assets"].values() if row["tag"] != look.tag]
    assert sorted(marks, key=str) == sorted([look.key(), None], key=str)
    (card,) = logged(there, "ui")
    (shown,) = card["data"]["takes"]
    assert (shown["scene"], shown["look_key"]) == ("film", look.key()) and say_light in shown["prompt"]
    assert [one["tag"] for one in shown["references"]] == [look.tag]


def test_a_visit_sends_no_picture_a_look_was_made_like_where_a_person_uploaded_it():
    look = looks.Look("film", like="@us", like_reading=looks.frame("lt-low-key-person").reading)
    entry = {"tag": look.tag, "metadata": {}, "media": [{"kind": "image", "path": "us.png", looks.LIKE_MARK: "@us"}]}
    assert away.look_sent(look, [entry]) == []
    entry["media"][0]["made_with"] = "m"
    assert [item["path"] for _, item in away.look_sent(look, [entry])] == ["us.png"]


def test_only_a_picture_generated_in_the_project_is_a_reference():
    uploaded = {"tag": "@keeper", "metadata": {}, "media": [{"kind": "image", "path": "a.png"}]}
    made = {"tag": "@tower", "metadata": {}, "media": [{"kind": "image", "path": "b.png", "made_with": "m"}]}
    assert away.reference(uploaded) is None
    assert away.reference(made) == made["media"][0]
    assert away.reference({**made, "metadata": {"status": "rejected"}}) is None


def test_the_day_limit_counts_what_was_charged_and_what_a_visit_under_way_holds(studio):
    there = setting(studio)
    (first,) = claimed(there)
    due_again(there)
    assert claimed(there) == [], "one visit at a time"
    run = there.store.tables["away_runs"][first]
    run.update(status="delivered", held=0, credits=90, finished_at=ago(minutes=1))
    due_again(there)
    assert claimed(there) == [], "ten credits of the day's hundred cannot pay for a visit"
    there.profile["settings"] = {"away_budget": "5"}
    due_again(there)
    (second,) = claimed(there)
    held = there.store.tables["away_runs"][second]["held"]
    assert 0 < held <= 500 - 90
    there.store.tables["away_runs"][second].update(status="delivered", held=0, credits=410, finished_at=ago(minutes=1))
    due_again(there)
    assert claimed(there) == []


def test_until_they_choose_a_limit_a_visit_holds_only_a_share_of_what_they_can_spend(studio):
    there = setting(studio, credits=100)
    assert claimed(there) == []
    there.profile["settings"] = {"away_budget": "1"}
    due_again(there)
    assert len(claimed(there)) == 1


def test_a_visit_is_planned_and_judged_on_the_default_model_and_its_pieces_are_made_on_the_faster_one(studio):
    there = setting(studio)
    scripted_picture_visit(there)
    assert visit(there)["status"] == "delivered"
    models = there.world.sessions.models
    lead_model, worker = models.default().id, models.tier(models.default(), away.TIER).id
    assert lead_model != worker
    assert [request.model.id for request in there.provider.requests] == [lead_model, worker, lead_model]


def test_the_deployments_brake_leaves_a_visit_due(studio):
    there = setting(studio)
    there.world.sessions.config = studio.sessions.config.__class__(**{**vars(studio.sessions.config), "away_day_usd": 0.01})
    assert claimed(there) == [] and there.profile["away_next_at"] is not None


@pytest.mark.parametrize("change", [{"settings": {"away_work": False}}, {"last_seen_at": None}, {"last_seen_at": "now"}])
def test_nothing_is_claimed_with_the_setting_off_or_presence_unknown_or_recent(studio, change):
    there = setting(studio)
    there.profile.update({name: ago() if value == "now" else value for name, value in change.items()})
    assert claimed(there) == []


def test_a_visit_whose_worker_died_is_closed_and_not_run_again(studio):
    there = setting(studio)
    for event in logged(there, "user_message"):
        event["created_at"] = ago(days=1)
    (run_id,) = claimed(there)
    there.store.tables["away_runs"][run_id]["created_at"] = ago(seconds=away.DEAD_SECONDS + 60)
    due_again(there)
    assert claimed(there) == []
    assert there.store.tables["away_runs"][run_id]["status"] == "failed"


def test_presence_clears_the_drawn_time_and_keeps_a_known_time_zone(studio):
    there = setting(studio)
    there.profile["away_rests"] = True
    seen = f"/v1/projects/{there.project['id']}/seen"
    assert there.client.post(seen, headers=auth("alice-token"), json={"timezone": "America/New_York"}).status_code == 200
    profile = there.profile
    assert profile["away_next_at"] is None and not profile["away_rests"] and profile["timezone"] == "America/New_York"
    assert datetime.fromisoformat(profile["last_seen_at"]) > datetime.now(timezone.utc) - timedelta(minutes=1)
    studio.sessions._present.clear()
    profile["last_seen_at"] = ago(hours=2)
    assert there.client.post(seen, headers=auth("alice-token"), json={"timezone": "Not/AZone"}).status_code == 200
    assert profile["timezone"] == "America/New_York"


def test_a_time_is_drawn_once_and_silence_past_the_levels_patience_rests_the_account(studio):
    there = setting(studio)
    there.profile["away_next_at"] = None
    away.draw(there.world.sessions, random.Random(1))
    drawn = there.profile["away_next_at"]
    assert drawn and datetime.fromisoformat(drawn) > datetime.now(timezone.utc)
    away.draw(there.world.sessions, random.Random(2))
    assert there.profile["away_next_at"] == drawn
    for _ in range(2):
        there.store.insert("away_runs", {
            "user_id": there.profile["id"], "project_id": there.project["id"], "level": "1", "status": "delivered",
            "finished_at": ago(minutes=-1),
        })
    there.profile["away_next_at"] = None
    away.draw(there.world.sessions, random.Random(3))
    assert there.profile["away_rests"] and there.profile["away_next_at"] is None


def test_without_the_migration_upkeep_and_presence_carry_on(studio):
    there = setting(studio)
    there.store.absent.add("away_runs")
    there.store.lacking["profiles"] = ("last_seen_at", "timezone", "away_next_at", "away_rests")
    assert claimed(there) == []
    studio.sessions.reconcile()
    response = there.client.post(f"/v1/projects/{there.project['id']}/seen", headers=auth("alice-token"))
    assert response.status_code == 200, response.text
    assert Reports(there.store, CATALOG).overview()["spend"]["away"]["runs"] == 0


@pytest.mark.parametrize("loop", [CLAUDE_SDK, MOODY])
def test_the_next_turn_is_handed_the_message_once_on_either_loop(moody, loop):
    there = setting(moody)
    scripted_picture_visit(there)
    visit(there)
    on(moody, loop)
    model = stand_in(moody, loop)
    for words in ("Yes, the first one.", "And then?"):
        model.script(scripted(say("Done.")) if loop == MOODY else sdk_reply(say("Done.")))
        assert message(moody.client, there.project["id"], words).status_code == 202
    first, second = [json.dumps(r.messages[-1] if loop == MOODY else r["messages"][-1], default=str) for r in model.requests[-2:]]
    assert "<away_message>" in first and "Fix the glass" in first
    assert "<away_message>" not in second
    assert events(moody.client, there.project["id"])["events"]


def test_a_message_sent_before_is_handed_on_without_what_is_false_of_moody():
    told = away.handed({"text": f"Tried the lamp room next. {CANNOT}", "options": [NEEDS_PLUGIN], "notes": [], "pictures": []})
    assert "You wrote: Tried the lamp room next.\n" in told and "1. Try generating the soundtrack from this\n" in told
    assert "plugin" not in told
