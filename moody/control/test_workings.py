# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The admin page's view under the agent's hood (`workings.py`), through its routes, on the skills the deployment ships."""

from __future__ import annotations

import json
from types import SimpleNamespace
from typing import Any

import httpx
import pytest
from fastapi.testclient import TestClient

from agent import SPECS
from api import create_app
from controls import CORE_TOOLS, DIALS, RULES
from definitions import deployed_skills
from scripted_provider import ScriptedProvider, failing, reply
from service import Sessions
import merged
import toolbox
from test_api import ADMIN_PASSWORD, CATALOG, FakeLauncher, FakeStore, InlineJobs, admin_auth, admin_get, auth, config

FILM = {"text": "Make a cinematic film about a lighthouse keeper", "discipline": "media"}


@pytest.fixture
def admin() -> SimpleNamespace:
    """A deployment with the admin password, whose model is a script."""
    store, provider = FakeStore(), ScriptedProvider()
    settings = config(admin_password=ADMIN_PASSWORD, anthropic_key="sk-ant-test")
    sessions = Sessions(settings, CATALOG, store, FakeLauncher(), InlineJobs())
    with TestClient(create_app(sessions, settings, CATALOG, providers=lambda model, key: provider)) as client:
        yield SimpleNamespace(client=client, store=store, sessions=sessions, provider=provider)


def save(admin: SimpleNamespace, controls: Any, after: int | None = None, note: str = "") -> httpx.Response:
    return admin.client.put("/v1/admin/agent", headers=admin_auth(), json={"controls": controls, "after": after, "note": note})


def tried(admin: SimpleNamespace, route: str, controls: dict[str, Any] | None = None, **more: str) -> httpx.Response:
    return admin.client.post(f"/v1/admin/agent/{route}", headers=admin_auth(), json={**FILM, **more, "controls": controls or {}})


def test_the_page_lists_everything_the_agent_has_and_what_can_be_set(admin):
    view = admin_get(admin.client, "agent")
    assert [tool["name"] for tool in view["tools"]] == list(SPECS)
    assert {tool["name"] for tool in view["tools"] if tool["core"]} == CORE_TOOLS
    assert {skill["name"] for skill in view["skills"]} == {skill.name for skill in deployed_skills()}
    assert [dial["id"] for dial in view["dials"]] == [dial.key for dial in DIALS] and len(view["rules"]) == len(RULES)
    asks = {tool["name"] for tool in view["tools"] if tool["approval"]}
    assert asks == {"http_request", "github_pr", "github_merge", "social_post", "schedule", "ads"}
    assert not any(tool["askable"] for tool in view["tools"] if tool["approval"] or tool["reads"])
    assert any(agent["engine"] for agent in view["agents"]) and len(view["approaches"]) > 40
    assert (view["controls"], view["version"], view["ready"]) == ({}, None, True)
    offered = {skill["name"]: skill["disciplines"] for skill in view["skills"]}
    assert all(offered.values()) and "games" in offered["unreal"] and "music" not in offered["unreal"], "an engine's skill goes where its engine does"


def test_what_was_used_in_the_period_is_counted_by_tool_skill_and_subagent(admin):
    for kind, data in (
        ("tool_start", {"call_id": "1", "tool": "skill", "title": "Opening the cinematic skill"}),
        ("tool_start", {"call_id": "2", "tool": "generate_image", "title": "A lighthouse"}),
        ("tool_start", {"call_id": "3", "tool": "generate_image", "title": "Opening the video skill"}),
        ("agent", {"agent_id": "a", "name": "blender", "state": "working"}),
        ("agent", {"agent_id": "a", "name": "blender", "state": "done"}),
    ):
        admin.store.insert("project_events", {"project_id": "p", "turn_id": "t", "kind": kind, "data": data})
    view = admin_get(admin.client, "agent", days=30)
    uses = {part: {row["name"]: row["uses"] for row in view[part] if row["uses"]} for part in ("tools", "skills", "agents")}
    assert uses == {"tools": {"generate_image": 2}, "skills": {"cinematic": 1}, "agents": {"blender": 1}}
    assert view["used"] == {"days": 30, "turns": 1}
    assert admin.client.get("/v1/admin/agent?days=5", headers=admin_auth()).status_code == 400


def test_a_save_is_a_new_version_in_use_at_once_and_an_older_one_can_be_put_back(admin):
    first = save(admin, {"dials": {"also": 6}, "house_rules": "Be brief."}, note=" Fewer  words ")
    assert first.status_code == 200 and first.headers["cache-control"] == "no-store", first.text
    version = first.json()["version"]
    assert version["note"] == "Fewer words" and admin.sessions.controls().data["dials"] == {"also": 6}
    second = save(admin, {"rules": {"take_first": False}}, after=version["id"]).json()
    assert not admin.sessions.controls().holds("take_first") and "dials" not in admin.sessions.controls().data
    history = admin_get(admin.client, "agent/history")["versions"]
    assert [entry["id"] for entry in history] == [second["version"]["id"], version["id"]]
    assert save(admin, history[1]["controls"], after=second["version"]["id"]).json()["controls"]["dials"] == {"also": 6}


def test_a_save_over_a_version_the_page_has_not_seen_is_refused(admin):
    assert save(admin, {"dials": {"also": 6}}).status_code == 200
    late = save(admin, {"dials": {"also": 1}})
    assert late.status_code == 409 and admin.sessions.controls().data["dials"] == {"also": 6}


def test_a_wrong_value_is_refused_in_words_and_nothing_is_kept(admin):
    refused = save(admin, {"dials": {"fits": 99}})
    assert refused.status_code == 400 and refused.json()["error"] == "How sure a match has to be is a number from 1 to 20."
    assert save(admin, {"tools": {"social_post": {"ask": True}}}).status_code == 400, "one that asks already has nothing to add"
    assert tried(admin, "preview", {"skills": {"nope": {"on": False}}}).status_code == 400
    assert admin.store.tables["agent_controls"] == {}


def test_only_the_admin_password_reaches_the_agents_settings(admin):
    for headers in ({}, auth("alice-token"), admin_auth("wrong")):
        assert admin.client.get("/v1/admin/agent", headers=headers).status_code == 401
        assert admin.client.put("/v1/admin/agent", headers=headers, json={"controls": {}}).status_code == 401
        assert admin.client.get("/v1/admin/agent/history", headers=headers).status_code == 401
        for route in ("preview", "ask"):
            refused = admin.client.post(f"/v1/admin/agent/{route}", headers=headers, json={**FILM, "controls": {}})
            assert refused.status_code in (401, 429), "or locked out, after enough wrong passwords"
    assert admin.provider.requests == [] and admin.store.tables["agent_controls"] == {}


def test_before_the_migration_the_agent_is_as_shipped_and_a_save_asks_for_it(admin):
    admin.store.absent.add("agent_controls")
    view = admin_get(admin.client, "agent")
    assert view["ready"] is False and view["controls"] == {} and admin_get(admin.client, "agent/history") == {"versions": []}
    refused = save(admin, {"dials": {"also": 6}})
    assert refused.status_code == 503 and "migration" in refused.json()["error"]
    assert admin.sessions.controls().data == {}


def test_settings_of_what_a_later_deploy_no_longer_has_are_left_out_so_the_page_can_save_again(admin):
    admin.store.insert("agent_controls", {"controls": {"skills": {"gone": {"on": False}, "video": {"on": False}}}})
    view = admin_get(admin.client, "agent")
    assert view["controls"] == {"skills": {"video": {"on": False}}}
    assert save(admin, view["controls"], after=view["version"]["id"]).status_code == 200


def test_settings_that_cannot_be_read_for_a_moment_stay_as_they_were(admin, monkeypatch):
    save(admin, {"dials": {"also": 6}})
    assert admin.sessions.controls().data["dials"] == {"also": 6}
    admin.sessions.forget_controls()

    def down(*_: Any, **__: Any) -> None:
        raise httpx.ConnectError("no database")

    monkeypatch.setattr(admin.store, "rows", down)
    assert admin.sessions.controls().data["dials"] == {"also": 6}


def test_a_preview_says_what_code_decides_under_settings_not_saved(admin):
    shipped = tried(admin, "preview").json()
    assert "shader" in shipped["searched"] and "shader" not in shipped["carried"]
    plain = tried(admin, "preview", {"dials": {"tool_loading": "up_front"}}).json()
    assert plain["searched"] == [] and "generate_video" in plain["carried"]
    assert all(way["score"] == way["base"] for way in plain["ways"]) and plain["picked"] == plain["ways"][0]["id"]
    runner = plain["ways"][1]["id"]
    tuned = tried(admin, "preview", {
        "dials": {"tool_loading": "on_demand"}, "approaches": {runner: {"weight": 3}}, "skills": {"movie": {"priority": 95}},
        "tools": {"ads": {"on": False}}, "house_rules": "Never use the word epic.",
    }).json()
    assert tuned["picked"] == runner == tuned["ways"][0]["id"] and tuned["ways"][0]["score"] == pytest.approx(3 * tuned["ways"][0]["base"], abs=0.02)
    assert set(tuned["carried"]) == {merged.offered(name) for name in toolbox.start("media")} and "shader" not in tuned["carried"] and "shader" in tuned["searched"] and "ads" not in tuned["searched"]
    assert tuned["tokens"]["tools"] < plain["tokens"]["tools"] / 2
    assert 0 < tuned["asks"]["usd"] < plain["asks"]["usd"] / 2 and plain["asks"]["model"].startswith("Claude")
    assert tuned["skills"][0] == {"name": "movie", "priority": 95}
    assert tuned["prompt"].endswith("Never use the word epic.") and "epic" not in plain["prompt"]
    assert admin.store.tables["agent_controls"] == {} and admin.provider.requests == [], "nothing was saved or asked"


def test_a_tried_request_asks_the_model_once_and_runs_nothing_it_calls(admin):
    admin.provider.script(reply({"type": "text", "text": "Opening the craft first."}, {"type": "tool_use", "id": "1", "name": "Skill", "input": {"skill": "cinematic"}}))
    answer = tried(admin, "ask", {"dials": {"effort": "low"}, "rules": {}, "house_rules": "Be brief."})
    assert answer.status_code == 200, answer.text
    assert answer.json()["calls"] == [{"tool": "Skill", "arguments": {"skill": "cinematic"}}]
    assert answer.json()["words"] == "Opening the craft first." and answer.json()["cost_usd"] > 0
    (request,) = admin.provider.requests
    assert request.effort == "low" and request.system.endswith("Be brief.") and request.server_tools == frozenset()
    assert {"Skill", "Agent", "generate_video"} <= {tool.name for tool in request.tools}
    assert admin.store.tables["project_events"] == {} and admin.provider.closed == 1


def test_a_model_that_does_not_answer_a_tried_request_is_said_plainly(admin):
    admin.provider.script(failing("overloaded"))
    refused = tried(admin, "ask")
    assert refused.status_code == 502 and "Try again" in refused.json()["error"]
    assert tried(admin, "ask", text="  ").status_code == 400 and tried(admin, "preview", discipline="astrology").status_code == 400
    assert json.dumps(admin.provider.requests[0].messages).count("lighthouse") == 1
