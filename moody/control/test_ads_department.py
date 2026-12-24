# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""A project's ads department: its plan, its log of changes, and its figures, through the routes and the agent's `ads` tool.

The platforms are the stand-ins of `test_ads_tool.py`; the plan, the log, and
the readings are the service's own, over the tests' database.
"""

from __future__ import annotations

import json
from datetime import datetime, timedelta, timezone
from types import SimpleNamespace
from typing import Any

import pytest

import agent as agent_module
from ads_plan import period_of
from definitions import AgentSpec, agents_directory, read_agents, read_skills, skills_directory
from loop import PREFIX
from service import Refused
from test_ads_tool import META, FakeAds, approvals, run
from test_ads_tool import ads as platforms
from test_api import answering, auth, events, message, new_project, reply, said, say, studio, tool_results, use, with_config
from test_own_loop import moody

# The fixtures these tests run on, which pytest finds by name in this module
__all__ = ["moody", "platforms", "studio"]

PLAN = {"objective": "Sell the spring line", "budget": 1500, "currency": "USD", "period": "month", "kpis": ["cost_per_result", "spend"], "notes": "No discounts"}
WHY = "This ad set costs twice what the others do for each sale."
CHANGE = {"action": "call", "platform": "meta", "tool": "update_adset", "arguments": {"account_id": "act_1234", "status": "PAUSED"}, "reason": WHY}
READ = {"action": "call", "platform": "meta", "tool": "get_insights", "arguments": {"account_id": "act_1234"}}
MONTH = tuple(day.isoformat() for day in period_of("month", datetime.now(timezone.utc).date()))
TODAY = datetime.now(timezone.utc).date().isoformat()


@pytest.fixture
def ads(platforms: SimpleNamespace) -> SimpleNamespace:
    """The studio with the stand-in platforms, the repository's own ads specialist, and the skill it reads."""
    # The app and the agent hold the same lists, so both have what is added to them
    platforms.agent.agents.append(next(one for one in read_agents(agents_directory()) if one.name == "ads"))
    platforms.agent.skills.append(next(one for one in read_skills(skills_directory()) if one.name == "ads"))
    return platforms


def get(studio: SimpleNamespace, project_id: str, path: str, token: str = "alice-token") -> Any:
    return studio.client.get(f"/v1/projects/{project_id}/ads/{path}", headers=auth(token))


def put(studio: SimpleNamespace, project_id: str, body: dict[str, Any], token: str = "alice-token") -> Any:
    return studio.client.put(f"/v1/projects/{project_id}/ads/plan", json=body, headers=auth(token))


def connect(studio: SimpleNamespace, project: dict[str, Any], **account: Any) -> dict[str, Any]:
    """An ad account's row in the tests' database, as the service lists it."""
    owner = studio.store.tables["projects"][project["id"]]["user_id"]
    return studio.store.insert("ad_accounts", {"user_id": owner, "project_id": project["id"], "platform": "meta", "external_id": "act_1234",
                                               "name": "Mara Films", "currency": "USD", **account})


def read(studio: SimpleNamespace, project: dict[str, Any], since: str, until: str, **figures: Any) -> None:
    campaign = {"campaign": "c1", "name": "Spring", "status": "active", "spend": 412.5, "impressions": 15000, "clicks": 315, "results": 25,
                "result_value": 1650, "result_name": "purchases", **figures}
    studio.store.insert("ads_snapshots", {"project_id": project["id"], "read_at": "2027-01-04T09:30:00.250000+00:00", "platform": "meta",
                                          "account": "act_1234", "currency": "USD", "since": since, "until": until, "campaigns": [campaign]})


def hand_over(studio: SimpleNamespace, project_id: str, name: str, *steps: dict[str, Any], decision: str | None = None) -> list[dict[str, Any]]:
    """Have the agent hand a job to a subagent that calls each step's tool in turn; returns the results it was given."""
    studio.model.script(reply(use("Agent", subagent_type=name, description="The ads", prompt="Look after the ads.")), reply(say("Done.")))
    studio.model.script_agent(name, *(reply(step) for step in steps), reply(say("REPORT: done.")))
    waiter = answering(studio, project_id, decision) if decision else None
    message(studio.client, project_id, "Look after my ads")
    if waiter:
        waiter.join()
    found: dict[str, Any] = {}
    for request in studio.model.requests:
        if isinstance(request["messages"][-1]["content"], str):
            continue
        found.update(tool_results(request))
    return [found[step["id"]] for step in steps]


# The routes


def test_a_plan_is_set_whole_and_read_back_and_a_bad_field_is_a_400_that_names_it(ads):
    film = new_project(ads.client)
    assert get(ads, film["id"], "plan").json() == {"plan": None}
    set_ = put(ads, film["id"], PLAN)
    assert set_.status_code == 200
    plan = set_.json()["plan"]
    assert {key: plan[key] for key in PLAN} == PLAN and set(plan) == {*PLAN, "created_at", "updated_at"}
    assert plan["created_at"].endswith("Z") and get(ads, film["id"], "plan").json() == {"plan": plan}
    again = put(ads, film["id"], {key: value for key, value in PLAN.items() if key != "notes"}).json()["plan"]
    assert again["notes"] == "" and again["created_at"] == plan["created_at"] and len(ads.store.tables["ads_plans"]) == 1
    for body, said_ in (({**PLAN, "budget": "lots"}, "budget: "), ({**PLAN, "kpis": "spend"}, "kpis: "), ({}, "objective: ")):
        refused = put(ads, film["id"], body)
        assert refused.status_code == 400 and refused.json()["detail"].startswith(said_), refused.text
    assert put(ads, film["id"], {}).json()["detail"] == "objective: say what your ads are for."
    named = put(ads, film["id"], {**PLAN, "kpis": []}).json()["detail"]
    assert "Cost per result" in named and "cost_per_result" not in named, "the person is told the names the page has"


def test_the_overview_and_the_log_have_the_shapes_the_page_is_written_against(ads):
    film = new_project(ads.client)
    empty = get(ads, film["id"], "overview").json()
    assert empty == {"plan": None, "read_at": None, "reading": None, "period": None, "totals": None, "previous": None, "campaigns": [],
                     "counts": {"active": 0, "paused": 0, "ended": 0}, "decisions": [], "more_decisions": False, "mixed_currencies": False,
                     "unread_accounts": []}
    connect(ads, film)
    put(ads, film["id"], PLAN)
    unread = get(ads, film["id"], "overview").json()
    assert (unread["period"]["spent"], unread["period"]["share"], unread["reading"]) == (None, None, None), "not known is not 0"
    read(ads, film, MONTH[0], TODAY)
    run(ads, film["id"], "once", **CHANGE)
    page = get(ads, film["id"], "overview").json()
    assert page["read_at"] == "2027-01-04T09:30:00.250000Z"
    assert page["period"] == {"since": MONTH[0], "until": MONTH[1], "budget": 1500, "currency": "USD", "spent": 412.5, "share": 0.275}
    assert page["totals"] == {"spend": 412.5, "results": 25, "cost_per_result": 16.5, "roas": 4, "clicks": 315, "ctr": 0.021,
                              "cpc": 1.3095, "impressions": 15000, "cpm": 27.5}
    assert page["reading"] == {"since": MONTH[0], "until": TODAY} and page["more_decisions"] is False
    assert page["previous"] is None and page["counts"] == {"active": 1, "paused": 0, "ended": 0}
    assert page["campaigns"] == [{"platform": "meta", "account": "act_1234", "campaign": "c1", "name": "Spring", "status": "active", "spend": 412.5,
                                  "results": 25, "cost_per_result": 16.5, "clicks": 315, "ctr": 0.021, "impressions": 15000,
                                  "result_name": "purchases", "currency": "USD"}]
    log = get(ads, film["id"], "decisions").json()
    assert log == {"decisions": page["decisions"], "more": False} and len(page["decisions"]) == 1
    assert set(page["decisions"][0]) == {"id", "at", "platform", "account", "tool", "summary", "change", "detail", "decided_by", "outcome", "error", "agent"}


def test_an_account_not_read_is_named_beside_the_spend_of_those_that_were(ads):
    film = new_project(ads.client)
    connect(ads, film)
    search = connect(ads, film, platform="google", external_id="123-456-7890", name="Mara Search")
    put(ads, film["id"], PLAN)
    both = {"platform": "meta", "account": "act_1234", "name": "Mara Films"}, {"platform": "google", "account": "123-456-7890", "name": "Mara Search"}
    assert get(ads, film["id"], "overview").json()["unread_accounts"] == list(both)
    read(ads, film, MONTH[0], TODAY)
    page = get(ads, film["id"], "overview").json()
    assert page["period"]["spent"] == 412.5 and page["unread_accounts"] == [both[1]]
    known = json.loads(run(ads, film["id"], action="plan")["content"])
    assert known["unread_accounts"] == [both[1]], "the agent is told what is left to read"
    ads.client.delete(f"/v1/projects/{film['id']}/ads/{search['id']}", headers=auth("alice-token")).raise_for_status()
    assert get(ads, film["id"], "overview").json()["unread_accounts"] == [], "an account the person forgot is not missing"


def test_the_log_is_read_a_page_at_a_time_newest_first(ads):
    film = new_project(ads.client)
    start = datetime(2027, 1, 1, tzinfo=timezone.utc)
    for at in range(7):
        ads.sessions.note_ads_decision(film["id"], platform="meta", account="act_1234", tool="t", summary=f"Reason {at}", change="", detail="", outcome="done", error="", agent="")
        list(ads.store.tables["ads_decisions"].values())[-1]["at"] = (start + timedelta(seconds=at, microseconds=5)).isoformat()
    first = get(ads, film["id"], "decisions?limit=4").json()
    assert [one["summary"] for one in first["decisions"]] == ["Reason 6", "Reason 5", "Reason 4", "Reason 3"] and first["more"] is True
    rest = get(ads, film["id"], f"decisions?limit=4&before={first['decisions'][-1]['id']}").json()
    assert [one["summary"] for one in rest["decisions"]] == ["Reason 2", "Reason 1", "Reason 0"] and rest["more"] is False
    page = get(ads, film["id"], "overview").json()
    assert len(page["decisions"]) == 5 and page["more_decisions"] is True
    for query, named in (("before=yesterday", "before: "), (f"before={film['id']}", "before: "), ("limit=0", "limit: "), ("limit=51", "limit: ")):
        refused = get(ads, film["id"], f"decisions?{query}")
        assert refused.status_code == 400 and refused.json()["detail"].startswith(named)


def test_decisions_made_at_one_time_are_each_shown_once_across_pages(ads):
    film, other = new_project(ads.client), new_project(ads.client)
    for project in (film, other):
        for at in range(5):
            ads.sessions.note_ads_decision(project["id"], platform="meta", account="", tool="t", summary=f"Reason {at}", change="", detail="", outcome="done", error="", agent="")
    for row in ads.store.tables["ads_decisions"].values():
        row["at"] = "2027-01-01T00:00:00+00:00" if row["summary"] != "Reason 0" else "2026-12-31T00:00:00+00:00"
    seen, page, before = [], {"more": True}, ""
    while page["more"]:
        page = get(ads, film["id"], f"decisions?limit=2{before}").json()
        seen += [one["summary"] for one in page["decisions"]]
        before = f"&before={page['decisions'][-1]['id']}"
    assert sorted(seen) == [f"Reason {at}" for at in range(5)] and seen[-1] == "Reason 0"
    foreign = next(row["id"] for row in ads.store.tables["ads_decisions"].values() if row["project_id"] == other["id"])
    assert get(ads, film["id"], f"decisions?before={foreign}").status_code == 400


def test_another_persons_project_has_no_ads_to_see_or_plan(ads):
    film = new_project(ads.client)
    for path in ("plan", "overview", "decisions"):
        assert get(ads, film["id"], path, "bob-token").status_code == 404
    assert put(ads, film["id"], PLAN, "bob-token").status_code == 404 and not ads.store.tables["ads_plans"]


def test_a_person_ads_are_closed_to_reads_what_there_is_and_writes_nothing(ads):
    film = new_project(ads.client)
    put(ads, film["id"], PLAN)
    with_config(ads, pipeboard_key="", ads_for="everyone")
    refused = put(ads, film["id"], {**PLAN, "budget": 2})
    assert refused.status_code == 503 and "not switched on" in refused.json()["detail"]
    assert get(ads, film["id"], "plan").json()["plan"]["budget"] == 1500
    assert get(ads, film["id"], "overview").status_code == get(ads, film["id"], "decisions").status_code == 200
    ads.model.script(reply(say("Hello.")))
    message(ads.client, film["id"], "Hi")
    assert "research" in ads.model.options[-1].agents, "every other subagent stays"
    assert f"{PREFIX}ads" not in ads.model.clients[-1].tools and "Ads plan" not in said(ads.model.requests[-1])[1]
    assert "ads" not in (ads.model.options[-1].agents or {}), "nor is the specialist, whose job is that tool"
    roster = ads.client.get(f"/v1/projects/{film['id']}/environment", headers=auth("alice-token")).json()["agents"]
    assert "ads" not in [one["name"] for one in roster]
    with pytest.raises(Refused):
        ads.sessions.keep_ads_reading(SimpleNamespace(id=ads.store.tables["projects"][film["id"]]["user_id"], email=""), film["id"], {})


def test_forgetting_an_ad_account_takes_its_figures_and_leaves_the_log(ads):
    film = new_project(ads.client)
    row = connect(ads, film)
    read(ads, film, MONTH[0], TODAY)
    ads.sessions.note_ads_decision(film["id"], platform="meta", account="act_1234", tool="t", summary="Why", change="", detail="", outcome="done", error="", agent="")
    ads.client.delete(f"/v1/projects/{film['id']}/ads/{row['id']}", headers=auth("alice-token")).raise_for_status()
    page = get(ads, film["id"], "overview").json()
    assert not ads.store.tables["ads_snapshots"] and page["campaigns"] == [] and len(page["decisions"]) == 1


# The log of changes


def decided(studio: SimpleNamespace, project_id: str) -> list[dict[str, Any]]:
    return get(studio, project_id, "decisions").json()["decisions"]


def test_a_change_without_a_reason_is_refused_before_the_person_is_asked(ads):
    film = new_project(ads.client, asks=True)
    told = run(ads, film["id"], **{**CHANGE, "reason": " "})
    assert told["is_error"] and "give `reason`" in told["content"]
    assert approvals(ads, film["id"]) == [] and ads.ads.calls == [] and decided(ads, film["id"]) == []
    run(ads, film["id"], **READ)
    assert len(ads.ads.calls) == 1, "a read needs none"


def test_each_change_tried_is_logged_once_with_its_reason_and_what_became_of_it(ads):
    film = new_project(ads.client, asks=True)
    run(ads, film["id"], "once", **CHANGE)
    run(ads, film["id"], "deny", **CHANGE)
    ads.sessions.ads_call = lambda *_: {"text": "Invalid parameter: status", "is_error": True}
    run(ads, film["id"], "once", **CHANGE)

    def down(*_: Any) -> dict[str, Any]:
        raise Refused(502, "Pipeboard did not answer.")

    ads.sessions.ads_call = down
    assert run(ads, film["id"], "once", **CHANGE)["is_error"]
    with_config(ads, approval_seconds=0.05)
    run(ads, film["id"], **CHANGE)
    log = decided(ads, film["id"])
    assert [(one["outcome"], one["error"]) for one in log] == [
        ("expired", ""), ("failed", "Pipeboard did not answer."), ("failed", "Invalid parameter: status"), ("declined", ""), ("done", ""),
    ]
    assert {(one["summary"], one["platform"], one["account"], one["tool"], one["decided_by"], one["agent"]) for one in log} == {
        (WHY, "meta", "act_1234", "update_adset", "person", ""),
    }
    assert all(f"Reason: {WHY}" in asked["detail"] for asked in approvals(ads, film["id"]))
    assert log[0]["detail"] == approvals(ads, film["id"])[0]["detail"], "what the person was shown"
    assert {one["change"] for one in log} == {"update_adset on Mara Films. account_id: act_1234; status: PAUSED"}


def test_a_log_that_cannot_be_written_never_hides_that_the_change_was_made(ads):
    film = new_project(ads.client, asks=True)
    ads.sessions.note_ads_decision = lambda *_, **__: (_ for _ in ()).throw(RuntimeError("the database is away"))
    told = run(ads, film["id"], "once", **CHANGE)
    assert not told.get("is_error") and json.loads(told["content"])["answer"] == "ok"


# The specialist


def test_the_specialist_changes_an_ad_with_the_persons_approval_and_is_named_in_the_log(ads):
    film = new_project(ads.client, asks=True)
    (told,) = hand_over(ads, film["id"], "ads", use("ads", **CHANGE), decision="once")
    assert not told.get("is_error") and ads.ads.calls == [("meta", "update_adset", CHANGE["arguments"])]
    (asked,) = approvals(ads, film["id"])
    card = next(e["data"] for e in events(ads.client, film["id"])["events"] if e["kind"] == "agent")
    assert asked["agent_id"] == card["agent_id"] and card["title"] == "Ads specialist" and asked["always"] is False
    assert [(one["agent"], one["outcome"], one["decided_by"]) for one in decided(ads, film["id"])] == [("ads", "done", "person")]
    (told,) = hand_over(ads, film["id"], "ads", use("ads", **CHANGE), decision="deny")
    assert told["is_error"] and "declined" in told["content"] and decided(ads, film["id"])[0]["agent"] == "ads"


def test_the_specialist_reads_the_plan_and_cannot_set_it(ads):
    film = new_project(ads.client, asks=True)
    put(ads, film["id"], PLAN)
    plan, refused = hand_over(ads, film["id"], "ads", use("ads", action="plan"), use("ads", action="plan", plan={"budget": 9000}))
    assert json.loads(plan["content"])["plan"]["budget"] == 1500 and "campaigns" not in json.loads(plan["content"])
    assert refused["is_error"] and "settles the plan with the person" in refused["content"] and approvals(ads, film["id"]) == []


def test_every_other_subagent_is_neither_offered_the_tool_nor_answered_by_it(ads):
    film = new_project(ads.client, asks=True)
    ads.model.script(reply(say("Hello.")))
    message(ads.client, film["id"], "Hi")
    offered = ads.model.options[-1].agents
    assert [name for name, one in offered.items() if f"{PREFIX}ads" in (one.tools or [])] == ["ads"]
    for step in (use("ads", **READ), use("ads", **CHANGE), use("ads", action="plan")):
        (told,) = hand_over(ads, film["id"], "research", step)
        assert told["is_error"] and "No such tool" in told["content"], told
    assert ads.ads.calls == [] and approvals(ads, film["id"]) == []


def test_a_call_a_loop_lets_through_from_another_subagent_is_refused_where_it_is_asked_and_where_it_runs(ads):
    film = new_project(ads.client, asks=True)
    turn = agent_module.Turn(ads.sessions, ads.store.rows("projects", id=f"eq.{film['id']}")[0], "turn-held", 3600)
    turn.ads_open, turn.beat = True, lambda: True
    for agent_id, name in (("a-1", "research"), ("a-2", "ads")):
        turn.event("agent", {"agent_id": agent_id, "name": name, "state": "working"})
    for agent_id in ("a-1", "a-unknown"):
        allowed, told = ads.agent.approved(turn, "ads", {"action": "accounts"}, agent_id)
        assert not allowed and told == "Only the agent itself can use ads. Put what you need from the person in your report."
        assert "Only the agent itself can use ads" in ads.agent.run_tool(turn, "ads", {"action": "accounts"}, f"call-{agent_id}", agent_id).content
    assert ads.agent.approved(turn, "ads", {"action": "accounts"}, "a-2") == (True, "")
    assert ads.agent.run_tool(turn, "ads", {"action": "accounts"}, "call-2", "a-2").ok


def test_the_specialist_has_the_tool_on_moodys_own_loop_too(moody):
    fake = FakeAds()
    with_config(moody, pipeboard_key="pipeboard-partner-key", ads_for="everyone")
    for name in ("ad_accounts", "ads_forgotten", "ads_tools", "ads_schema", "ads_read_only", "ads_call"):
        setattr(moody.sessions, name, getattr(fake, name))
    moody.agent.agents.append(next(one for one in read_agents(agents_directory()) if one.name == "ads"))
    moody.agent.skills.append(next(one for one in read_skills(skills_directory()) if one.name == "ads"))
    film = new_project(moody.client, asks=True)
    moody.provider.script(reply(use("Agent", subagent_type="ads", description="The ads", prompt="Pause it.")), reply(say("Done.")))
    moody.provider.script_agent("You are the ads specialist", reply(use("ads", **CHANGE)), reply(say("REPORT: paused.")))
    waiter = answering(moody, film["id"], "once")
    message(moody.client, film["id"], "Look after my ads")
    waiter.join()
    assert fake.calls == [("meta", "update_adset", CHANGE["arguments"])]
    assert [(one["agent"], one["outcome"]) for one in decided(moody, film["id"])] == [("ads", "done")]


def test_only_a_definition_that_writes_the_tools_name_has_it(studio):
    def named(*tools: str) -> tuple[str, ...]:
        spec = AgentSpec("helper", "Helper", "Helps.", frozenset({"all"}), tools, (), "inherit", "Help.")
        made = agent_module.Agent(studio.sessions, studio.model, None, studio.agent.skills, [spec])
        return next(one for one in made.subagents({"discipline": "film"}, []) if one.name == "helper").tools

    assert set(named("ads", "library_list")) == {"ads", "library_list"}
    assert "ads" not in named("*") and "ads" not in named("a*") and "library_list" in named("*")


# The plan and the figures, from the agent


def test_the_agent_sets_the_plan_only_with_the_persons_word_and_changes_one_field_of_it(ads):
    film = new_project(ads.client)
    told = run(ads, film["id"], "deny", action="plan", plan=PLAN)
    assert told["is_error"] and get(ads, film["id"], "plan").json() == {"plan": None}
    run(ads, film["id"], "once", action="plan", plan=PLAN)
    run(ads, film["id"], "once", action="plan", plan={"budget": 2000})
    kept = get(ads, film["id"], "plan").json()["plan"]
    assert kept["budget"] == 2000 and kept["objective"] == PLAN["objective"] and kept["notes"] == "No discounts"
    asked = approvals(ads, film["id"])
    assert [one["title"] for one in asked] == ["Setting the ads plan"] * 3 and {one["always"] for one in asked} == {False}
    assert "Budget: 2,000 USD each month." in asked[-1]["detail"] and "Judged by: cost per result, then spend." in asked[-1]["detail"]
    told = run(ads, film["id"], action="plan", plan={"budget": -1})
    assert told["is_error"] and "budget: " in told["content"] and len(approvals(ads, film["id"])) == 3
    told = run(ads, film["id"], action="plan", plan={"kpis": []})
    assert "cost_per_result" in told["content"], "the agent is told the words its call takes"
    assert decided(ads, film["id"]) == [], "a plan is no change on a platform"
    state = said(ads.model.requests[-1])[1]
    assert "Ads plan: Sell the spring line | 2,000 USD each month | judged by cost per result | figures never read" in state


def test_the_state_says_an_account_has_no_plan_yet(ads):
    film = new_project(ads.client)
    ads.model.script(reply(say("Hello.")))
    message(ads.client, film["id"], "Hi")
    assert "Ads plan: none yet" in said(ads.model.requests[-1])[1]


def recording(**changes: Any) -> dict[str, Any]:
    campaign = {"campaign": "c1", "name": "Spring", "status": "active", "result_name": "purchases", "spend": {"digits": "412.50", "unit": 1},
                "results": {"digits": "38", "unit": 1}, **changes.pop("campaign", {})}
    return use("ads", action="record", platform="meta", reading={"account": "act_1234", "reads": ["r1"], "since": MONTH[0], "until": TODAY,
                                                                "campaigns": [campaign], **changes})


def test_figures_are_kept_only_as_the_platform_answered_them_in_the_same_turn(ads):
    film = new_project(ads.client)
    connect(ads, film, currency="EUR")
    ads.ads.answer = json.dumps({"data": [{"campaign_id": "c1", "spend": "412.50", "clicks": "1380", "purchases": 38}]})
    first, absent, inside, kept = hand_over(
        ads, film["id"], "ads", use("ads", **READ), recording(campaign={"results": {"digits": "39", "unit": 1}}),
        recording(campaign={"clicks": {"digits": "138", "unit": 1}}), recording(),
    )
    assert json.loads(first["content"])["read"] == "r1"
    assert absent["is_error"] and "results of c1: 39 is not a number in the answer of r1" in absent["content"]
    assert inside["is_error"] and "clicks of c1: 138 is not a number" in inside["content"]
    answered = json.loads(kept["content"])
    assert answered["kept"] == 1 and answered["totals"]["cost_per_result"] == 10.8553 and answered["currency"] == META["currency"]
    (row,) = ads.store.tables["ads_snapshots"].values()
    assert row["campaigns"][0]["spend"] == 412.5 and get(ads, film["id"], "overview").json()["totals"]["results"] == 38
    call = recording()
    ads.model.script(reply(call), reply(say("Done.")))
    message(ads.client, film["id"], "Keep them again")
    told = tool_results(ads.model.requests[-1])[call["id"]]
    assert told["is_error"] and "r1 is no read of this platform kept from this turn" in told["content"], "an answer is of its own turn"
    assert len(ads.store.tables["ads_snapshots"]) == 1 and approvals(ads, film["id"]) == []


def test_an_account_with_no_campaigns_is_kept_as_read_with_nothing_spent(ads):
    film = new_project(ads.client)
    connect(ads, film, currency=META["currency"])
    put(ads, film["id"], {**PLAN, "currency": META["currency"]})
    ads.ads.answer = json.dumps({"data": []})
    _, kept = hand_over(ads, film["id"], "ads", use("ads", **READ), recording(campaigns=[]))
    assert not kept.get("is_error"), kept["content"]
    answered = json.loads(kept["content"])
    nothing = {"spend": 0, "results": 0, "clicks": 0, "impressions": 0, "cost_per_result": None, "roas": None, "ctr": None, "cpc": None, "cpm": None}
    assert answered["kept"] == 0 and answered["totals"] == nothing
    page = get(ads, film["id"], "overview").json()
    assert page["reading"] == {"since": MONTH[0], "until": TODAY} and page["unread_accounts"] == [] and page["campaigns"] == []
    assert page["totals"] == nothing and (page["period"]["spent"], page["period"]["share"]) == (0, 0)
    assert page["counts"] == {"active": 0, "paused": 0, "ended": 0}


def test_figures_of_an_account_the_project_does_not_have_are_refused(ads):
    film = new_project(ads.client)
    _, told = hand_over(ads, film["id"], "ads", use("ads", **READ), recording(account="act_77"))
    assert told["is_error"] and "name one of the project's ad accounts" in told["content"] and not ads.store.tables["ads_snapshots"]
