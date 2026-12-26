# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""What the operator sets of the agent (`controls.py`): what a document may hold, and what each part of it changes."""

from __future__ import annotations

from typing import Any

import pytest

import approaches
import media_route
import tool_search
from agent import SPECS
from controls import CORE_TOOLS, DIALS, ON_DEMAND, RULES, SEARCHED, Controls, Known, checked
from definitions import agents_directory, deployed_skills, operators, read_agents
from test_api import CATALOG, config
from turn import ToolSpec

CONFIG = config()
SKILLS = deployed_skills()
AGENTS = [*read_agents(agents_directory()), *operators(agents_directory(), CATALOG, SKILLS)]
KNOWN = Known(
    tools=frozenset(SPECS),
    askable=frozenset({"generate_video", "engine_start"}),
    skills=frozenset(skill.name for skill in SKILLS),
    agents=frozenset(agent.name for agent in AGENTS),
    approaches=frozenset(entry["id"] for entry in approaches.offered()),
    disciplines=frozenset(CATALOG.disciplines) | {"all"},
)


def test_a_document_keeps_only_what_differs_from_the_deployment():
    document = {
        "dials": {"fits": 4.0, "also": 5, "effort": CONFIG.agent_effort},
        "rules": {"take_first": True, "sound_always": False},
        "tools": {"generate_video": {"on": True, "ask": True, "note": "  "}, "ask_user": {"loading": "always"}},
        "skills": {"cinematic": {"priority": 50}, "video": {"priority": 80, "when": " For\n any  video. "}},
        "agents": {"research": {"on": True}} if "research" in KNOWN.agents else {},
        "approaches": {"one-take-clip": {"weight": 1}, "long-takes-film": {"weight": 1.5}},
        "house_rules": "  Speak plainly.  ",
    }
    assert checked(document, KNOWN, CONFIG) == {
        "dials": {"also": 5}, "rules": {"sound_always": False}, "tools": {"generate_video": {"ask": True}},
        "skills": {"video": {"priority": 80, "when": "For any video."}}, "approaches": {"long-takes-film": {"weight": 1.5}},
        "house_rules": "Speak plainly.",
    }
    assert checked({}, KNOWN, CONFIG) == {}


@pytest.mark.parametrize("document", [
    [], {"plans": {}}, {"dials": {"fits": 0}}, {"dials": {"fits": True}}, {"dials": {"also": 2.5}}, {"dials": {"effort": "heroic"}},
    {"dials": {"warp": 1}}, {"dials": {"thinking": "yes"}}, {"dials": {"fits": float("nan")}}, {"rules": {"take_first": "off"}},
    {"rules": {"be_nice": False}}, {"tools": {"teleport": {"on": False}}}, {"tools": {"http_request": {"ask": False}, "x": {}}},
    {"tools": {"library_list": {"ask": True}}}, {"tools": {"generate_video": {"approval": "never"}}}, {"tools": {"generate_video": True}},
    {"tools": {"generate_video": {"loading": "later"}}}, {"tools": {"generate_video": {"note": "x" * 601}}},
    {"skills": {"cinematic": {"priority": 101}}}, {"skills": {"cinematic": {"disciplines": []}}},
    {"skills": {"cinematic": {"disciplines": ["astrology"]}}}, {"skills": {"cinematic": {"disciplines": [["all"]]}}},
    {"skills": {"cinematic": {"when": 4}}}, {"agents": {"blender": {"model": "huge"}}}, {"approaches": {"one-take-clip": {"weight": 4}}},
    {"house_rules": "x" * 6001}, {"house_rules": ["x"]},
])
def test_a_document_with_one_wrong_value_is_refused_when_saved_and_read_without_it_when_stored(document: Any):
    with pytest.raises(ValueError):
        checked(document, KNOWN, CONFIG)
    kept = Controls.read(document)
    assert kept.applied(CONFIG).agent_effort == CONFIG.agent_effort
    assert "warp" not in kept.data.get("dials", {}) and "plans" not in kept.data


def test_nothing_set_leaves_the_agent_as_the_deployment_has_it():
    shipped = Controls()
    assert shipped.applied(CONFIG) == CONFIG
    assert shipped.skills(SKILLS) == SKILLS and shipped.agents(AGENTS) == AGENTS
    assert shipped.guidance([skill.name for skill in SKILLS], CONFIG) == ""
    assert shipped.tuning(CONFIG) == approaches.AS_SHIPPED
    assert all(shipped.holds(rule.key) for rule in RULES) and shipped.on_demand(CONFIG), "a conversation starts light as shipped"
    with pytest.raises(KeyError):
        shipped.holds("take_frist")


def test_every_dial_takes_the_value_it_ships_with_and_both_its_ends():
    for dial in DIALS:
        assert dial.taken(dial.shipped(CONFIG)) == dial.shipped(CONFIG), dial.key
        for value in (dial.least, dial.most) if dial.kind == "number" else [value for value, _ in dial.choices] or [True, False]:
            assert dial.taken(value) == value, dial.key


def test_a_dial_that_is_a_field_of_the_configuration_changes_it_and_only_it():
    applied = Controls.read({"dials": {"turn_limit": 40, "thinking": False, "fits": 7}}).applied(CONFIG)
    assert (applied.turn_limit, applied.agent_thinking) == (40, False)
    assert applied.turn_budget_usd == CONFIG.turn_budget_usd and applied.agent_effort == CONFIG.agent_effort


def test_skills_are_offered_by_priority_without_those_off_and_with_the_operators_words_and_kinds():
    controls = Controls.read({"skills": {
        "video": {"on": False}, "movie": {"priority": 90}, "cinematic": {"priority": 10, "when": "Only for trailers."},
        "motion": {"disciplines": ["games"]},
    }})
    offered = controls.skills(SKILLS)
    names = [skill.name for skill in offered]
    assert names[0] == "movie" and names[-1] == "cinematic" and "video" not in names
    assert names[1:-1] == [skill.name for skill in SKILLS if skill.name not in ("video", "movie", "cinematic")]
    cinematic = offered[-1]
    assert cinematic.description == "Only for trailers." and cinematic.redescribed
    assert next(skill for skill in offered if skill.name == "motion").disciplines == {"games"}
    told = controls.guidance(names, CONFIG)
    assert "open the first of these that does: `movie`." in told and "only where no other skill fits: `cinematic`." in told
    assert "`movie`" not in controls.guidance(["cinematic"], CONFIG), "a skill the project is not offered is not preferred"


def test_a_weight_moves_a_way_up_or_out_and_a_way_off_is_never_offered():
    request = "a cinematic film of a lighthouse keeper with long takes"
    first, second = [entry["id"] for _, entry in approaches.ranked(request)[:2]]
    points = dict((entry["id"], score) for score, entry in approaches.ranked(request))
    up = Controls.read({"approaches": {second: {"weight": 3}}}).tuning(CONFIG)
    assert dict((entry["id"], score) for score, entry in approaches.ranked(request, up))[second] == pytest.approx(3 * points[second])
    out = Controls.read({"approaches": {first: {"weight": 0}}}).tuning(CONFIG)
    assert first not in [entry["id"] for _, entry in approaches.ranked(request, out)]
    assert approaches.answer(first, out)["approach"]["id"] == first, "asked for by name, a way weighed at nothing is still there"
    off = Controls.read({"approaches": {first: {"on": False}}}).tuning(CONFIG)
    assert "approach" not in approaches.answer(first, off) or approaches.answer(first, off)["approach"]["id"] != first
    assert first not in str(approaches.catalog(off))


def test_how_sure_a_match_has_to_be_is_the_operators_and_reaches_the_media_route():
    request = "a cinematic film of a lighthouse keeper with long takes"
    assert "approach" in approaches.answer(request)
    strict = Controls.read({"dials": {"fits": 20}, "approaches": {}}).tuning(CONFIG)
    assert "approach" not in approaches.answer("a quiet clip", strict)
    routed = media_route.resolve("catalog", approach=request)
    assert routed["approach"]["id"] == approaches.answer(request)["approach"]["id"]
    off = Controls.read({"approaches": {routed["approach"]["id"]: {"on": False}}}).tuning(CONFIG)
    assert media_route.resolve("catalog", approach=request, tuned=off) == approaches.answer(request, off) != routed


def test_a_tool_carries_the_operators_note_and_the_core_ones_stay_in_reach():
    controls = Controls.read({"dials": {"tool_loading": ON_DEMAND}, "tools": {
        "generate_video": {"note": "Use the fast model for drafts.", "loading": "always"}, "ask_user": {"loading": SEARCHED},
    }})
    assert controls.on_demand(CONFIG)
    assert controls.described("generate_video", "Makes a video.") == "Makes a video.\n\nFrom the studio: Use the fast model for drafts."
    assert {name for name in SPECS if controls.carried(name)} == (CORE_TOOLS - {"ask_user"}) | {"generate_video"}
    assert "`ToolSearch`" in controls.guidance([], CONFIG, ["fal_run"]) and "\n- fal_run: " in controls.guidance([], CONFIG, ["fal_run"])
    assert CORE_TOOLS <= set(SPECS), "every core tool is one there is"


def specs() -> list[ToolSpec]:
    """Every tool of the agent, as a turn is given it."""
    return [
        ToolSpec(name, spec["description"], spec["input_schema"], spec["activity"], spec["read_only"], spec["alongside"], spec["ends_turn"])
        for name, spec in SPECS.items()
    ]


@pytest.mark.parametrize(("query", "wanted"), [
    ("generate a video clip", "generate_video"), ("start blender engine", "engine_start"), ("post to social media", "social_post"),
    ("write music or a voice", "generate_audio"), ("open a github pull request", "github_pr"), ("run a shader", "shader_render"),
    ("run meta ads", "ads"), ("change the scene of a game world", "game_world"),
])
def test_a_search_for_what_is_to_be_done_brings_the_tool_that_does_it(query: str, wanted: str):
    assert wanted in [tool.name for tool in tool_search.find(query, specs())]


def test_a_search_by_name_brings_those_tools_and_one_that_says_nothing_brings_none():
    assert [tool.name for tool in tool_search.find("select:media_edit, nothing,generate_video,media_edit", specs())] == ["media_edit", "generate_video"]
    assert tool_search.find("the of a", specs()) == [] and tool_search.find("", specs()) == []
    assert len(tool_search.find("make a video", specs(), 2)) == 2


def test_every_subagent_can_be_switched_off_or_moved_to_another_tier():
    controls = Controls.read({"agents": {AGENTS[0].name: {"on": False}, AGENTS[1].name: {"model": "light"}}})
    left = controls.agents(AGENTS)
    assert AGENTS[0].name not in [agent.name for agent in left] and left[0].name == AGENTS[1].name and left[0].model == "light"
