# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The agent's `unreal_mcp` answering what the Unreal Editor can do from the catalog, with no machine.

A person asks what the editor's tools are: the catalog the Unreal skill carries
answers at once, in the shapes the editor's own answers have, and a machine is
asked only to run a tool.
"""

from __future__ import annotations

import json
from types import SimpleNamespace

import pytest

from agent import Agent, Refused
from agent_unreal import catalog_answer, unreal_mcp_catalog

CATALOG = {
    "captured_at": "2026-12-01T22:10:00Z",
    "engine": "5.9.0 (++UE5+Release-5.9)",
    "toolsets": [
        {
            "name": "EditorToolset.ActorToolset",
            "description": "Provides tools for inspecting and modifying actors.\nMore words.",
            "tools": [
                {"name": "EditorToolset.ActorToolset.GetActorTransform", "mode": "read", "description": "Returns the position.\nDetail.",
                 "input_schema": {"type": "object", "properties": {"actor": {"type": "object"}}}},
                {"name": "EditorToolset.ActorToolset.SetActorTransform", "mode": "write", "description": "Updates the position.",
                 "input_schema": {"type": "object"}},
            ],
        },
        {
            "name": "SequencerScripting.MovieSceneSectionExtensions",
            "description": "Reads and edits section channels, keys, ranges.",
            "tools": [{"name": "SequencerScripting.MovieSceneSectionExtensions.GetKeys", "mode": "read", "description": "Keys.",
                       "input_schema": {}}],
        },
    ],
}


def test_toolsets_are_listed_and_found_by_words_with_where_the_list_came_from():
    every = catalog_answer(CATALOG, "toolsets", None, None)
    assert every["count"] == every["of"] == 2 and every["tools"] == 3
    assert every["toolsets"][0] == "EditorToolset.ActorToolset: Provides tools for inspecting and modifying actors."
    assert (every["source"], every["engine"], every["captured_at"]) == ("catalog", CATALOG["engine"], CATALOG["captured_at"])
    found = catalog_answer(CATALOG, "toolsets", "KEYS ranges", None)
    assert [line.split(":")[0] for line in found["toolsets"]] == ["SequencerScripting.MovieSceneSectionExtensions"]


def test_a_toolset_is_described_one_line_per_tool_and_a_near_miss_names_the_closest():
    described = catalog_answer(CATALOG, "describe", None, ["EditorToolset.ActorToolset", "EditorToolset.ActorToolsets"])
    assert described["toolsets"]["EditorToolset.ActorToolset"]["tools"] == [
        "GetActorTransform (read): Returns the position.", "SetActorTransform (write): Updates the position.",
    ]
    assert described["not_found"] == {"EditorToolset.ActorToolsets": ["EditorToolset.ActorToolset"]}, "no second call to find it"


def test_a_tools_schema_comes_whole_and_a_request_without_names_says_what_it_needs():
    (tool,) = catalog_answer(CATALOG, "schema", None, ["EditorToolset.ActorToolset.GetActorTransform"])["tools"]
    assert tool["input_schema"]["properties"]["actor"] == {"type": "object"} and tool["description"].endswith("Detail.")
    with pytest.raises(Refused) as refused:
        catalog_answer(CATALOG, "schema", None, [])
    assert refused.value.status == 400
    with pytest.raises(Refused) as missing:
        catalog_answer({}, "toolsets", None, None)
    assert missing.value.status == 503


def test_the_tool_reads_the_catalog_without_an_engine_and_never_asks_a_machine(monkeypatch):
    monkeypatch.setattr("agent_unreal.unreal_mcp_catalog", lambda skills=None: CATALOG)
    no_machine = SimpleNamespace(sessions=SimpleNamespace(running_unreal=lambda *_: pytest.fail("a machine was asked")),
                                 unreal_catalog_result=Agent.unreal_catalog_result)
    result = Agent.tool_unreal_mcp(no_machine, SimpleNamespace(), action="toolsets", match="actors")
    answer = json.loads(result.content)
    assert answer["source"] == "catalog" and answer["count"] == 1 and result.summary == "1 Unreal Editor toolsets for “actors”"
    with pytest.raises(Refused) as call:
        Agent.tool_unreal_mcp(no_machine, SimpleNamespace(), action="call", tool="EditorToolset.ActorToolset.GetActorTransform")
    assert call.value.status == 400 and "engine_id" in call.value.message


def test_the_catalog_the_unreal_skill_carries_holds_every_toolset_with_tools_and_inputs():
    unreal_mcp_catalog.cache_clear()
    shipped = unreal_mcp_catalog()
    assert shipped.get("engine") and shipped.get("captured_at"), "the catalog says which editor it came from, and when"
    assert len(shipped["toolsets"]) >= 100, "every toolset of the editor, not a sample"
    tools = [tool for entry in shipped["toolsets"] for tool in entry["tools"]]
    assert len(tools) >= len(shipped["toolsets"]) and all(tool["name"].count(".") >= 2 for tool in tools)
    assert sum(1 for tool in tools if tool.get("input_schema")) >= len(tools) // 2, "inputs are carried, so schema needs no editor"
