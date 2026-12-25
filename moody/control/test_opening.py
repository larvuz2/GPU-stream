# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The effort a production's opening is thought at: lower while its ideas are being found, the agent's own everywhere else.

The turns run on both loops' stand-ins (`test_own_loop.py`), and what is read
is the effort each request asked for. On the Moody loop it changes between two
requests of one turn; on the SDK's it is the one the turn started with.
"""

from __future__ import annotations

from dataclasses import replace
from types import SimpleNamespace
from typing import Any

import pytest

from agent import loop_settings, opening_effort, own_settings
from models import CLAUDE_SDK
from test_api import ended, events, message, new_project, reply, say, use, with_config
from test_own_loop import AGENT_PROMPT, RESEARCH, moody, on

# The backend the tests run on, which pytest finds by name in this module
__all__ = ["moody"]

# A film nobody has agreed on yet, which `media_route` sends to development, and one agreed or asked for at once
IDEAS = {"intent": "film", "seconds": 45}
AGREED = {**IDEAS, "developed": True}
AT_ONCE = {**IDEAS, "direct": True}


def efforts(studio: SimpleNamespace, marker: str = AGENT_PROMPT) -> list[str]:
    """The effort of each request the Moody loop made for the agent, or for the prompt that holds `marker`."""
    return [request.effort for request in studio.provider.asked(marker)]


def test_the_agent_thinks_less_from_the_plan_that_says_a_film_is_still_being_found_until_it_is_agreed(moody):
    film = new_project(moody.client)["id"]
    moody.provider.script(
        reply(use("media_route", **IDEAS)), reply(use("library_list")), reply(use("media_route", **AGREED)), reply(say("Agreed.")),
    )
    message(moody.client, film, "A film about a lighthouse")
    assert efforts(moody) == ["high", "medium", "medium", "high"]


@pytest.mark.parametrize("ends", [AGREED, AT_ONCE], ids=["developed", "direct"])
def test_the_opening_goes_on_in_the_next_turns_and_ends_with_the_plan_that_leaves_it(moody, ends):
    film = new_project(moody.client)["id"]
    for step, said in ((use("media_route", **IDEAS), "A film"), (use("library_list"), "Warmer"), (use("media_route", **ends), "Go")):
        moody.provider.script(reply(step), reply(say("Done.")))
        message(moody.client, film, said)
    moody.provider.script(reply(say("Yes.")))
    message(moody.client, film, "Good?")
    assert efforts(moody) == ["high", "medium", "medium", "medium", "medium", "high", "high"]


def test_a_picture_planned_on_the_way_does_not_end_the_opening_and_a_take_shown_does(moody):
    film = new_project(moody.client)["id"]
    moody.provider.script(reply(use("media_route", **IDEAS)), reply(use("media_route", intent="image")), reply(say("Look.")))
    message(moody.client, film, "A film")
    assert efforts(moody) == ["high", "medium", "medium"]
    moody.store.insert("project_events", {"project_id": film, "turn_id": "t", "kind": "ui", "data": {"kind": "take", "ui_id": "u"}})
    moody.provider.script(reply(say("Yes.")))
    message(moody.client, film, "Good?")
    assert efforts(moody)[-1] == "high"


def test_a_step_on_a_machine_ends_the_opening_since_finding_ideas_takes_none(moody):
    film = new_project(moody.client)["id"]
    moody.provider.script(
        reply(use("media_route", **IDEAS)), reply(use("engine_start", app="blender")), reply(say("Started.")), reply(say("It stays open.")),
    )
    message(moody.client, film, "A film, and build me a game of it")
    assert efforts(moody)[:3] == ["high", "medium", "high"]
    moody.provider.script(reply(say("Yes.")), reply(say("Yes.")))
    message(moody.client, film, "Good?")
    assert efforts(moody)[-1] == "high", "the next turn reads the same from the log"


@pytest.mark.parametrize("plan", [{"intent": "clip", "seconds": 8}, {"intent": "image"}, {"intent": "explainer", "seconds": 30}])
def test_nothing_but_a_production_is_thought_about_less(moody, plan):
    project = new_project(moody.client)["id"]
    moody.provider.script(reply(use("media_route", **plan)), reply(use("library_list")), reply(say("Done.")))
    message(moody.client, project, "Make it")
    assert set(efforts(moody)) == {"high"}


def test_a_subagent_of_the_opening_keeps_the_agents_own_effort(moody):
    film = new_project(moody.client)["id"]
    moody.provider.script(
        reply(use("media_route", **IDEAS)),
        reply(use("Agent", subagent_type="research", description="Lighthouses", prompt="Find three real ones.")),
        reply(say("Found.")),
    )
    moody.provider.script_agent(RESEARCH, reply(say("Three lighthouses.")))
    message(moody.client, film, "A film about a lighthouse")
    assert efforts(moody) == ["high", "medium", "medium"] and efforts(moody, RESEARCH) == ["high"]


def test_on_the_sdks_loop_the_effort_follows_the_state_the_turn_starts_in_and_a_subagent_is_told_its_own(moody):
    on(moody, CLAUDE_SDK)
    film = new_project(moody.client)["id"]
    moody.model.script(reply(use("media_route", **IDEAS)), reply(say("Two cards.")), reply(say("Warmer.")))
    message(moody.client, film, "A film")
    message(moody.client, film, "Warmer")
    assert [options.effort for options in moody.model.options] == ["high", "medium"]
    assert {agent.effort for agent in moody.model.options[1].agents.values()} == {"high"}


def test_the_openings_effort_is_never_above_the_agents_own_and_is_one_the_loop_knows(moody):
    def configured(**changed: str) -> Any:
        with_config(moody, **changed)
        return moody.sessions.config

    assert opening_effort(configured()) == "medium"
    assert opening_effort(configured(agent_effort="low")) == "low"
    assert opening_effort(configured(agent_effort="max", opening_effort="xhigh")) == "xhigh"
    with pytest.raises(ValueError, match="MOODY_OPENING_EFFORT is 'enormous'"):
        opening_effort(configured(opening_effort="enormous"))
    film = new_project(moody.client)["id"]
    moody.provider.script(reply(say("Hello.")))
    message(moody.client, film, "Hi")
    assert events(moody.client, film)["events"][-2]["kind"] == "error", "a mistake of the deployment's fails the turn, as the agent's effort does"
    assert not ended(moody.client, film)


def test_a_model_that_names_its_efforts_is_asked_for_the_nearest_it_takes(moody):
    config = moody.sessions.config
    model = moody.sessions.models.get("claude-opus-5-6")
    limits = {"turn_limit": 10, "turn_budget_usd": 1.0}
    named = replace(model, discovered=True, efforts=("high", "low"))
    asked = loop_settings(config, limits, named, (1.0, False))
    assert (asked.effort, asked.opening_effort) == ("high", "low")
    own = own_settings(config, limits, model, None, (1.0, False))
    assert (own.effort, own.opening_effort) == ("high", "medium"), "the provider moves it to what its model takes"
