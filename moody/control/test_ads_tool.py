# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""The agent's `ads` tool: offered only with Pipeboard's key to a person ads are for, reads unasked, and asks before every change.

The ad platforms are stood in for on the sessions object (`FakeAds`), as the
service's own Pipeboard calls are tested in their own module, so what is held
here is the agent's side: what it is offered, what its state says, which calls
wait for the person, what their card says, and that no "always" stands for a
change.
"""

from __future__ import annotations

import json
import re
from types import SimpleNamespace
from typing import Any

import pytest

from ads_plan import CHANGE_MOST
from agent import SPECS
from agent_ads import ads_money, change_said, money_said
from agent_tools import TOOL_NAMES
from definitions import read_skills, skills_directory, skills_for
from loop import PREFIX
from service import Refused
from test_api import ALICE, CATALOG, answering, events, message, new_project, reply, said, say, studio, tool_results, use, with_config

# The backend a test runs on, which pytest finds by name in this module
__all__ = ["studio"]

KEY = "pipeboard-partner-key"
META = {
    "id": "ad-1", "platform": "meta", "external_id": "act_1234", "name": "Mara Films", "currency": "EUR", "via": "pipeboard",
    "needs_reconnect": False, "connected_at": "2026-12-01T00:00:00+00:00",
}
GOOGLE = {**META, "id": "ad-2", "platform": "google", "external_id": "123-456-7890", "name": "Mara Search", "currency": "USD"}


class FakeAds:
    """The project's ad platforms as `Sessions` reaches them through Pipeboard: accounts, tools, schemas, and calls."""

    def __init__(self) -> None:
        self.accounts: list[dict[str, Any]] = [META, GOOGLE]
        self.forgotten: list[str] = []
        self.tools = [
            {"name": "get_insights", "description": "Performance of an account.\nMore lines.", "read_only": True},
            {"name": "update_adset", "description": "Change an ad set.", "read_only": False},
        ]
        self.calls: list[tuple[str, str, dict[str, Any]]] = []
        self.answer = "ok"
        self.asked_for: list[Any] = []

    def ad_accounts(self, user: Any, project_id: str) -> list[dict[str, Any]]:
        self.asked_for.append(project_id)
        return list(self.accounts)

    def ads_forgotten(self, user: Any, project_id: str, platform: str) -> list[str]:
        return self.forgotten

    def ads_tools(self, user: Any, project_id: str, platform: str) -> list[dict[str, Any]]:
        return self.tools

    def ads_schema(self, user: Any, project_id: str, platform: str, tool: str) -> dict[str, Any]:
        found = next((one for one in self.tools if one["name"] == tool), None)
        if found is None:
            raise Refused(404, f"No tool {tool}.")
        return {**found, "input_schema": {"type": "object"}}

    def ads_read_only(self, user: Any, project_id: str, platform: str, tool: str) -> bool:
        return bool(self.ads_schema(user, project_id, platform, tool)["read_only"])

    def ads_call(self, user: Any, project_id: str, platform: str, tool: str, arguments: dict[str, Any]) -> dict[str, Any]:
        self.calls.append((platform, tool, arguments))
        return {"text": self.answer, "is_error": False}


@pytest.fixture
def ads(studio: SimpleNamespace) -> SimpleNamespace:
    """The studio, with Pipeboard's key and the stand-in platforms on its sessions."""
    fake = FakeAds()
    with_config(studio, pipeboard_key=KEY, ads_for="everyone")
    for name in ("ad_accounts", "ads_forgotten", "ads_tools", "ads_schema", "ads_read_only", "ads_call"):
        setattr(studio.sessions, name, getattr(fake, name))
    studio.ads = fake
    return studio


def run(studio: SimpleNamespace, project_id: str, decision: str | None = None, **arguments: Any) -> dict[str, Any]:
    """Have the agent call `ads` once in a turn, answering its approval where one is given; returns the result."""
    call = use("ads", **arguments)
    studio.model.script(reply(call), reply(say("Done.")))
    waiter = answering(studio, project_id, decision) if decision else None
    message(studio.client, project_id, "Look after my ads")
    if waiter:
        waiter.join()
    return tool_results(studio.model.requests[-1])[call["id"]]


def approvals(studio: SimpleNamespace, project_id: str) -> list[dict[str, Any]]:
    return [e["data"] for e in events(studio.client, project_id)["events"] if e["kind"] == "approval"]


def test_the_tool_is_offered_only_where_the_deployment_has_pipeboards_key(studio):
    film = new_project(studio.client, asks=True)
    studio.model.script(reply(say("Hello.")))
    message(studio.client, film["id"], "Hi")
    assert f"{PREFIX}ads" not in studio.model.clients[-1].tools
    with_config(studio, pipeboard_key=KEY, ads_for="everyone")
    studio.sessions.ad_accounts = lambda user, project_id: []
    studio.model.script(reply(say("Hello.")))
    message(studio.client, film["id"], "Hi")
    assert f"{PREFIX}ads" in studio.model.clients[-1].tools
    assert f"{PREFIX}ads" not in studio.model.options[-1].allowed_tools, "a change is never run unasked"


def test_the_state_lists_the_projects_ad_accounts_and_says_nothing_where_there_are_none(ads):
    film = new_project(ads.client)
    ads.ads.accounts = [META, {**GOOGLE, "needs_reconnect": True}]
    ads.model.script(reply(say("Hello.")))
    message(ads.client, film["id"], "Hi")
    state = said(ads.model.requests[-1])[1]
    assert "Meta Ads: Mara Films (act_1234, EUR)" in state and "Google Ads: Mara Search (123-456-7890, USD, needs reconnecting)" in state
    assert ads.ads.asked_for[-1] == film["id"], "the turn's own project, never one the model names"
    ads.ads.accounts = []
    ads.model.script(reply(say("Hello.")))
    message(ads.client, film["id"], "Hi")
    assert "Ad accounts" not in said(ads.model.requests[-1])[1]


def test_a_call_that_names_a_disconnected_account_is_refused_before_it_runs_or_asks(ads):
    film = new_project(ads.client, asks=True)
    ads.ads.forgotten = ["act_99"]
    for tool in ("get_insights", "update_adset"):
        refused = run(ads, film["id"], action="call", platform="meta", tool=tool, arguments={"query": {"account_id": "99"}})
        assert "disconnected that Meta Ads account" in str(refused["content"])
    assert ads.ads.calls == [] and approvals(ads, film["id"]) == []
    run(ads, film["id"], action="call", platform="meta", tool="get_insights", arguments={"account_id": "act_1234"})
    assert len(ads.ads.calls) == 1


def test_listing_reading_and_a_read_only_call_run_without_asking(ads):
    film = new_project(ads.client, asks=True)
    listed = json.loads(run(ads, film["id"], action="accounts")["content"])
    assert [one["external_id"] for one in listed["accounts"]] == ["act_1234", "123-456-7890"]
    tools = json.loads(run(ads, film["id"], action="tools", platform="meta")["content"])["tools"]
    assert tools[0] == {"name": "get_insights", "about": "Performance of an account.", "read_only": True}
    described = json.loads(run(ads, film["id"], action="describe", platform="meta", tool="update_adset")["content"])
    assert described["schema"]["input_schema"] == {"type": "object"}
    ads.ads.answer = "spend 12.00"
    read = json.loads(run(ads, film["id"], action="call", platform="meta", tool="get_insights", arguments={"date_preset": "last_7d"})["content"])
    assert read["answer"] == "spend 12.00" and ads.ads.calls == [("meta", "get_insights", {"date_preset": "last_7d"})]
    assert approvals(ads, film["id"]) == []


def test_a_change_waits_for_the_person_whose_card_names_the_account_the_money_and_offers_no_always(ads):
    film = new_project(ads.client, asks=True)
    change = {"account_id": "act_1234", "adset_id": "9", "daily_budget": 5000, "bid": {"cpc_bid_micros": "1500000"}}
    told = run(ads, film["id"], "deny", action="call", platform="meta", tool="update_adset", arguments=change, reason="It costs more than the rest.")
    assert told["is_error"] and "declined" in told["content"] and ads.ads.calls == []
    (asked,) = approvals(ads, film["id"])
    assert asked["tool"] == "ads" and asked["title"] == "Meta Ads: update_adset" and asked["always"] is False
    detail = asked["detail"]
    assert "Changes Meta Ads, on the account Mara Films (act_1234, EUR), with update_adset." in detail
    assert "daily_budget 5000 (EUR, in the unit the tool takes)" in detail and "bid.cpc_bid_micros 1500000 (1.50 EUR)" in detail
    assert '"adset_id": "9"' in detail and "billed by Meta to your own ad account" in detail


def test_an_always_never_stands_for_a_change_so_each_one_asks_again(ads):
    film = new_project(ads.client)
    assert film["permissions"]["ads"] == "always", "the project's permissions say always for every tool that asks"
    change = {"customer_id": "1234567890", "status": "PAUSED"}
    run(ads, film["id"], "always", action="call", platform="google", tool="update_adset", arguments=change, reason="It costs more than the rest.")
    assert ads.ads.calls == [("google", "update_adset", change)], "the call answered with always runs, once"
    run(ads, film["id"], "once", action="call", platform="google", tool="update_adset", arguments=change, reason="It costs more than the rest.")
    asked = approvals(ads, film["id"])
    assert len(asked) == 2 and "Mara Search (123-456-7890, USD)" in asked[0]["detail"]
    assert f"{PREFIX}ads" not in ads.model.options[-1].allowed_tools
    assert "no longer wants to be asked before: " in said(ads.model.requests[-1])[1]
    assert "ads" not in said(ads.model.requests[-1])[1].split("no longer wants to be asked before: ", 1)[1].split("\n", 1)[0].split(", ")


def test_a_project_without_an_account_or_with_one_to_reconnect_is_told_only_the_person_connects_it(ads):
    film = new_project(ads.client, asks=True)
    ads.ads.accounts = [GOOGLE]
    told = run(ads, film["id"], action="tools", platform="meta")
    assert told["is_error"] and "No Meta Ads account is connected" in told["content"] and "Ads group of the Socials panel" in told["content"]
    ads.ads.accounts = [{**META, "needs_reconnect": True}]
    told = run(ads, film["id"], action="call", platform="meta", tool="update_adset", arguments={})
    assert told["is_error"] and "needs reconnecting" in told["content"] and ads.ads.calls == []
    assert approvals(ads, film["id"]) == [], "a call that cannot run asks nothing"
    ads.ads.accounts = []
    listed = json.loads(run(ads, film["id"], action="accounts")["content"])
    assert listed["accounts"] == [] and "Ads group of the Socials panel" in listed["connect"]


def test_a_long_answer_is_cut_and_says_how_to_ask_for_less(ads):
    film = new_project(ads.client, asks=True)
    ads.ads.answer = "x" * 50_000
    told = run(ads, film["id"], action="call", platform="meta", tool="get_insights", arguments={})
    answer = json.loads(told["content"])["answer"]
    assert len(told["content"]) <= 20_000 and answer.endswith("one page at a time)") and "shorter date range" in answer


def test_the_definition_asks_is_had_by_name_alone_and_teaches_the_loop():
    spec = SPECS["ads"]
    assert (spec["approval"], spec["by_name"], spec["main_only"], spec["always"], spec["read_only"]) == ("ask", True, False, False, False)
    told = " ".join(spec["description"].split())
    for words in ("`accounts` lists them", "`describe` gives one tool's inputs", "Create anything new paused",
                  "Never set or raise a budget or bid to a figure the person did not give you", "never by Moody",
                  "Only the person connects an account, in the Ads group of the Socials panel"):
        assert words in told, words


def test_money_is_found_at_any_depth_by_its_name_and_micros_are_said_in_whole_units():
    found = ads_money({"daily_budget": "20.5", "name": "Spring", "bid_strategy": "LOWEST_COST", "adsets": [{"bid_amount": 3}],
                       "paused": True, "spend_cap": False})
    assert found == [("daily_budget", "20.5"), ("adsets[0].bid_amount", 3)], "as the arguments give them"
    assert money_said("amount_micros", 2_500_000, "USD") == "amount_micros 2500000 (2.50 USD)"
    assert money_said("daily_budget", 5000, "") == "daily_budget 5000 (the account's currency, in the unit the tool takes)"


def test_a_changes_plain_line_names_the_account_and_each_argument_with_its_money_and_sums_up_what_is_nested():
    given = {"adset_id": "9", "daily_budget": 5000, "enabled": False, "bid": {"cpc_bid_micros": "1500000"}, "words": ["a", "b"], "name": "Spring\n sale"}
    assert change_said("update_adset", META, given) == (
        "update_adset on Mara Films. adset_id: 9; daily_budget: 5000 (EUR, in the unit the tool takes); enabled: false; "
        "bid: 1 field (bid.cpc_bid_micros 1500000 (1.50 EUR)); words: 2 items; name: Spring sale"
    )
    assert change_said("pause_all", {**META, "name": ""}, {}) == "pause_all on act_1234"
    assert change_said("pause_all", None, {"a": 1}) == "pause_all on an account the arguments name. a: 1"
    long = change_said("create_ad", META, {f"field_{at}": "x" * 200 for at in range(20)})
    assert len(long) <= CHANGE_MOST and long.endswith("…") and f"field_0: {'x' * 79}…; field_1: " in long


def test_the_ads_skill_is_read_in_every_project_and_names_only_tools_the_agent_has():
    skills = read_skills(skills_directory())
    skill = next(one for one in skills if one.name == "ads")
    for discipline in CATALOG.disciplines:
        assert "ads" in [one.name for one in skills_for(skills, CATALOG, discipline)], discipline
    named = set(re.findall(r"`([a-z]+(?:_[a-z]+)+|ads|preview)`", skill.body))
    assert {"ads", "ask_user", "preview", "social_post"} <= named <= set(TOOL_NAMES), named - set(TOOL_NAMES)
    body = " ".join(skill.body.split())
    for rule in ("Never set or raise a budget, a bid, or a spend cap to a figure the person did not give you",
                 "**Create paused.**", "billed by Meta or Google to the person's own ad account", "Only the person can connect"):
        assert rule in body, rule


def test_the_agent_of_an_account_off_the_team_has_no_ads_tool_where_ads_are_kept_to_the_team(studio):
    with_config(studio, pipeboard_key=KEY, ads_for="team")
    film = new_project(studio.client, asks=True)
    studio.model.script(reply(say("Hello.")))
    message(studio.client, film["id"], "Hi")
    assert f"{PREFIX}ads" not in studio.model.clients[-1].tools


def test_only_the_teams_agent_has_the_tool_and_leaving_the_team_takes_it_and_the_state_line(ads):
    with_config(ads, ads_for="team", team_emails=frozenset({ALICE.email}))
    film = new_project(ads.client, asks=True)
    for on_team in (True, False):
        ads.model.script(reply(say("Hello.")))
        message(ads.client, film["id"], "Hi")
        assert (f"{PREFIX}ads" in ads.model.clients[-1].tools) is on_team
        assert ("Ad accounts" in said(ads.model.requests[-1])[1]) is on_team
        with_config(ads, team_emails=frozenset())
