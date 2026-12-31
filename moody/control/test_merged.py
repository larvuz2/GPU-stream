# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.

"""The merged tools (`merged.py`): each action is its operation, and no gate or role moves."""

from __future__ import annotations

import threading
from contextlib import nullcontext
from types import SimpleNamespace
from typing import Any

import pytest

import merged
from agent import OFFERED_NAMES, SPECS, Agent, offered_tools
from loop import CLAUDE_SDK
from test_api import answering, events, message, new_project, reply, say, studio, use  # noqa: F401
from test_own_loop import MOODY, moody, played  # noqa: F401

SCHEMAS = {name: spec["input_schema"] for name, spec in SPECS.items()}


def test_every_operation_is_offered_once_and_keeps_the_definition_that_judges_it():
    ops = [op for merge in merged.MERGED.values() for op, _ in merge.actions.values()]
    named = [op for op in ops if op != "unreal_editor"]
    assert len(named) == len(set(named)) and set(ops) <= set(SPECS)
    assert {merged.offered(name) for name in SPECS} == set(OFFERED_NAMES)
    assert {name for name, spec in SPECS.items() if spec["approval"]} >= {"github_pr", "github_merge"}


def test_a_merged_definition_takes_each_field_of_its_actions_once_and_reads_only_where_all_do():
    definitions = {name: definition for name, (definition, _) in offered_tools(SPECS).items()}
    pull = definitions["github_pr"]
    assert pull["input_schema"]["properties"]["action"]["enum"] == ["open", "checks", "merge"]
    assert {"title", "body", "head"} <= set(pull["input_schema"]["properties"]) and not pull["read_only"]
    assert pull["approval"] is None, "each operation asks for itself"


@pytest.mark.parametrize(("name", "arguments", "operation"), [
    ("fal", {"action": "read", "endpoint": "a/b"}, ("fal_model", {"endpoint": "a/b"})),
    ("github_pr", {"title": "t", "body": "b"}, ("github_pr", {"title": "t", "body": "b"})),
    ("github_pr", {"action": "merge", "head": "abc"}, ("github_merge", {"head": "abc"})),
    ("unreal_editor", {"action": "close"}, ("unreal_editor", {"action": "close"})),
    ("memory", {"action": "forget", "id": "1"}, ("memory_forget", {"id": "1"})),
    # A call under an operation's own name, as a stored conversation or an older guide writes it
    ("fal_run", {"endpoint": "a/b"}, ("fal_run", {"endpoint": "a/b"})),
    ("github_merge", {"head": "abc"}, ("github_merge", {"head": "abc"})),
])
def test_a_call_is_its_operation_and_an_old_name_is_still_read(name: str, arguments: dict[str, Any], operation: tuple):
    assert merged.operation(name, arguments) == operation


@pytest.mark.parametrize(("name", "arguments", "said"), [
    ("fal", {"query": "upscale"}, "needs an action"),
    ("fal", {"action": "delete"}, "no action"),
    ("fal", {"action": "read", "endpoint": "a/b", "save_to": {}}, "takes no save_to"),
    ("memory", {"action": "forget"}, "id"),
])
def test_a_merged_call_is_held_to_its_actions_own_fields_before_anything_runs(name: str, arguments: dict, said: str):
    assert said in (merged.problem(name, arguments, SCHEMAS) or "")


def test_a_plan_names_calls_the_model_can_make():
    plan = {"preflight": {"tool": "fal_model", "arguments": {"endpoint": "a/b"}}, "next": [{"tool": "shot_dialogue"}]}
    assert merged.written(plan) == {
        "preflight": {"tool": "fal", "arguments": {"action": "read", "endpoint": "a/b"}}, "next": [{"tool": "shot.dialogue"}],
    }


@pytest.mark.parametrize(("role", "refused", "allowed"), [
    ("art-direction", [("fal", {"action": "run", "endpoint": "a/b", "input": {}})],
     [("fal", {"action": "search", "query": "upscale"})]),
    ("research", [("fal", {"action": "search", "query": "upscale"}), ("memory", {"action": "list"})], []),
])
def test_a_helper_gets_only_the_actions_of_a_merged_tool_that_its_role_had(studio, role, refused, allowed):
    agent = Agent.for_deployment(studio.sessions)
    turn = SimpleNamespace(acting=lambda agent_id: nullcontext(), actor=threading.local())
    agent.subagent_name = lambda turn, agent_id: role
    for name, arguments in refused:
        op = merged.operation(name, arguments)[0]
        assert agent.held(turn, op, "agent-1"), (role, op)
    for name, arguments in allowed:
        assert not agent.held(turn, merged.operation(name, arguments)[0], "agent-1")
    assert not agent.held(turn, "github_merge", None), "the agent itself is judged by the gate, not the role"


@pytest.mark.parametrize(("action", "asks"), [("merge", True), ("open", True), ("checks", False)])
def test_the_person_is_asked_before_the_same_actions_on_both_loops_as_before_the_tools_were_merged(moody, action, asks):
    arguments = {"merge": {"head": "abc"}, "open": {"title": "t", "body": "b"}, "checks": {}}[action]
    threads: list[threading.Thread] = []

    def scenario(loop: str, model: Any, film: dict[str, Any]) -> None:
        call = use("github_pr", action=action, **arguments)
        model.script(reply(call), reply(say("Done.")))
        if asks:
            threads.append(answering(moody, film["id"], "deny"))
        message(moody.client, film["id"], "Go")

    logs = played(moody, scenario, asks=True)
    for thread in threads:
        thread.join()
    for loop in (CLAUDE_SDK, MOODY):
        data = [event["data"] for event in logs[loop]]
        asked = [event for event in logs[loop] if event["kind"] == "approval"]
        assert len(asked) == int(asks), loop
        if asks:
            (start,) = [event["data"] for event in logs[loop] if event["kind"] == "tool_start"]
            assert start["tool"] == {"merge": "github_merge", "open": "github_pr"}[action], "the page reads the operation"
            assert any(one.get("decision") == "deny" for one in data)


def test_the_moody_loop_runs_a_call_written_under_an_operations_own_name(moody):
    film = new_project(moody.client)
    moody.provider.script(reply(use("engine_list")), reply(say("None open.")))
    message(moody.client, film["id"], "What is open?")
    ends = [event["data"] for event in events(moody.client, film["id"])["events"] if event["kind"] == "tool_end"]
    assert ends and ends[0]["ok"], ends
