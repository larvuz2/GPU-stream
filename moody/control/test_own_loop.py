# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""Moody's own agent loop, over the service of `test_api.py`, with the model a scripted provider.

The turns here run the whole of the agent and the Moody loop (`own_loop.py`,
`history.py`, `turn.py`) on the in-memory database and stand-ins of
`test_api.py`; the one stand-in of this file is the provider
(`scripted_provider.ScriptedProvider`), which answers each request from a
script and records it.

Most of what a turn does is held to the SDK's loop itself: the same script
runs through both (`played`), and the page is shown events of the same kinds
in the same order, the same calls started and ended, the same limits named.
Where the Moody loop does more than the SDK path is tested on, or does it
differently (it runs reads at once, its web tools are the provider's, it
retries and falls back, compacts, prices a reply from the model's prices, and
keeps a transcript of its own), that is held here on its own.
"""

from __future__ import annotations

import base64
import gc
import json
from collections import Counter
from datetime import datetime
import threading
import time
from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
from typing import Any, Callable

import anyio
import pytest
from fastapi.testclient import TestClient

import own_loop
from agent import Agent, Result, deployed_providers, plan_token
from agent_tools import OFFERED_NAMES
from agent_unreal import reported_unreal
from api import create_app
from definitions import operators, read_agents, read_skills
from history import COMPACTION, PROJECT_KEY, SUMMARIZED, UNFINISHED, shaped
from models import CLAUDE_SDK, MOODY, Model, Models
from own_loop import CUT_OFF, NO_PICTURES, READ_REFUSED, SUMMARY_SYSTEM, located, still_open
from providers import Ended, ProviderError, Request, ToolResultPart, Usage
from provider_chatgpt import ChatGPTProvider
from provider_anthropic import FIRST_PARTY_HOST
from scripted_loop import REQUEST_COST, Reply, ScriptedLoop
from scripted_provider import REPLY_MARK, ScriptedProvider, failing
from scripted_provider import reply as scripted
from github_client import unseal
from service import Sessions
from service_chatgpt import CHATGPT_TOKENS
from test_models import NEWER, NEWER_USD, with_a_newer_claude
from test_api import (
    all_at_once,
    ALICE,
    BOB,
    CATALOG,
    FAL_KEY,
    OWN,
    SECRET,
    FakeChatGPT,
    FakeFal,
    FakeGitHub,
    FakeLauncher,
    FakeStore,
    InlineJobs,
    PNG,
    answering,
    attached,
    auth,
    bring_key,
    choose,
    config,
    connect_plan,
    events,
    given_to,
    jpeg_size,
    kinds,
    looks,
    message,
    new_project,
    picture_entry,
    probe,
    queue_on,
    reply,
    said,
    say,
    start_engine,
    tools_shown,
    use,
    waited,
    week_spent,
    with_config,
    write_definitions,
)
from admin import Reports
import agent as agent_module
import agent_base
import fal_queue
import outage
from controls import DIALS_BY_KEY
from generation import IMAGE_MODELS, Fal, GenerationStopped
from scripted_fal import ScriptedFal
from transcript import Transcript
import turn as turn_module
from turn import (
    ANSWER_FIRST,
    API_FAILURES,
    MODEL_REFUSED,
    CREDITS_NEEDED,
    CREDITS_STOPPED,
    GUIDE_OPEN,
    OWN_KEY_REFUSED,
    PICTURE_NOTE,
    PLAN_LIMITED,
    PLAN_REFUSED,
    QUIET_NOTE,
    TIME_REACHED,
    engines_note,
)

# When the agent is reminded to speak and to show its work, and how many times a turn, as shipped
QUIET_STEPS, QUIET_REMINDERS, PICTURE_REMINDERS = (
    DIALS_BY_KEY[key].value for key in ("quiet_steps", "quiet_reminders", "picture_reminders")
)
# Pieces of the system prompts a request is known by: the agent's, a subagent's, and a summary's
AGENT_PROMPT, RESEARCH, SUMMARY = "You are the Moody agent", "RESEARCH-PROMPT", SUMMARY_SYSTEM[:40]
# OpenRouter's list of models as `Models` reads it: one small model that calls tools and reads no pictures
LISTED = {
    "data": [
        {
            "id": "acme/tiny",
            "name": "Acme: Tiny",
            "supported_parameters": ["tools"],
            "pricing": {"prompt": "0.000001", "completion": "0.000002"},
            "context_length": 10_000,
            "architecture": {"input_modalities": ["text"]},
            "top_provider": {"max_completion_tokens": 1000},
        }
    ]
}
# What one request costs where the two loops are held to one cost: the SDK stand-in's figure
SDK_USAGE = Usage(input_tokens=100, output_tokens=20, cost_usd=REQUEST_COST)
Loop = ScriptedLoop | ScriptedProvider


def made_agent(studio: SimpleNamespace) -> Agent:
    """An agent over the studio's service whose turns reach the SDK's stand-in or the scripted provider.

    The key each turn's provider is made with, the person's own or none for
    the deployment's, is kept in order as `studio.provider_keys`, and the
    account each is made for as `studio.provider_accounts`.
    """
    studio.provider_keys = []
    studio.provider_accounts = []

    def provider(chosen: Model, own_key: str | None, account: str | None = None) -> ScriptedProvider:
        studio.provider_keys.append(own_key)
        studio.provider_accounts.append(account)
        return studio.provider

    agent = Agent(
        studio.sessions,
        studio.model,
        studio.fal,
        studio.skills,
        studio.agents,
        studio.derived,
        providers=provider,
    )
    # The heartbeat's thread stays quiet: the beats a turn makes at its start and before each tool are what a test drives
    agent.heartbeat_seconds = 3600
    agent.approval_poll_seconds = 0.01
    # The tools' own tests make videos straight away; the take that comes first has tests of its own (`test_takes.py`)
    agent.takes_first = agent.takes_in_full = False
    return agent


@pytest.fixture
def moody(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> SimpleNamespace:
    """The Studio's backend with both loops' stand-ins, the person's turns on the Moody loop until a test says not."""
    monkeypatch.setattr(own_loop, "BACKOFF_SECONDS", 0.0)
    skills_folder, agents_folder = write_definitions(tmp_path)
    store, launcher, jobs, github, fal = FakeStore(), FakeLauncher(), InlineJobs(), FakeGitHub(), FakeFal()
    model, provider = ScriptedLoop(), ScriptedProvider()
    # The hook at a turn's end is run by the tests of how a turn ends
    model.stop_hooks = False
    settings = config(anthropic_key="sk-ant-test", fal_key="fal-test", secret_key=SECRET, loop_root=str(tmp_path / "loop"),
                      loop_cli="/bin/true")
    sessions = Sessions(settings, CATALOG, store, launcher, jobs, github)
    jobs.sessions = sessions
    skills, agents = read_skills(skills_folder), read_agents(agents_folder)
    derived = operators(agents_folder, CATALOG, skills)
    with TestClient(create_app(sessions, settings, CATALOG, skills, agents, derived)) as client:
        studio = SimpleNamespace(client=client, sessions=sessions, store=store, launcher=launcher, jobs=jobs, github=github,
                                 fal=fal, model=model, provider=provider, skills=skills, agents=agents, derived=derived,
                                 tmp=tmp_path)
        studio.agent = jobs.agent = made_agent(studio)
        on(studio, MOODY)
        yield studio
    assert model.may_run_dry or not model.ran_dry, "a turn asked the SDK's stand-in for more than the test scripted"
    assert not provider.ran_dry, "a turn asked the provider for more than the test scripted"


def on(studio: SimpleNamespace, loop: str, **settings: Any) -> None:
    """Have the person's next turns run on a loop, with any other settings given."""
    response = studio.client.patch("/v1/me", headers=auth("alice-token"), json={"settings": {"agent_loop": loop, **settings}})
    assert response.status_code == 200, response.text


def stand_in(studio: SimpleNamespace, loop: str) -> Loop:
    """What a loop asks in place of the model: the SDK's stand-in, or the scripted provider."""
    return studio.model if loop == CLAUDE_SDK else studio.provider


def played(studio: SimpleNamespace, scenario: Callable[[str, Loop, dict[str, Any]], None], **project: Any) -> dict[str, list[dict[str, Any]]]:
    """Play one scenario on each loop, each in a project of its own, and give each project's events by its loop.

    Both stand-ins cost a request the same, so a turn's spending is the same
    on either loop. Each loop's project is kept as `studio.films`.
    """
    studio.provider.usage = SDK_USAGE
    studio.films = {}
    logs = {}
    for loop in (CLAUDE_SDK, MOODY):
        on(studio, loop)
        film = studio.films[loop] = new_project(studio.client, **project)
        scenario(loop, stand_in(studio, loop), film)
        logs[loop] = events(studio.client, film["id"])["events"]
    on(studio, MOODY)
    return logs


def kinds_of(log: list[dict[str, Any]]) -> list[str]:
    return [event["kind"] for event in log]


def kinds_in_flight(log: list[dict[str, Any]]) -> tuple[list[str], Counter[str], list[str]]:
    """A log's kinds with the stretch where calls in flight together end held as counts rather than an order.

    Calls released at once write their entries and their ends in the order
    their threads happen to run, on either loop, so that stretch (from the
    first call's end or entry to the last) is compared by how many of each
    kind it holds, and what comes before and after it by order.
    """
    kinds = kinds_of(log)
    ending = [at for at, kind in enumerate(kinds) if kind in ("tool_end", "library")]
    if not ending:
        return kinds, Counter(), []
    return kinds[: ending[0]], Counter(kinds[ending[0] : ending[-1] + 1]), kinds[ending[-1] + 1 :]


def answered(request: Request) -> dict[str, ToolResultPart]:
    """The results the newest of the person's messages of a request carries, by the call each answers."""
    last = next(kept for kept in reversed(request.messages) if kept["role"] == "user")
    return {part["id"]: part for part in last["parts"] if part["type"] == "tool_result"}


def text_of(part: ToolResultPart) -> str:
    return "".join(piece["text"] for piece in part["content"] if piece["type"] == "text")


def spoken(request: Request) -> tuple[str, str]:
    """The newest of the person's messages in a request: their words, and the project's state after them."""
    opened = [
        kept for kept in request.messages
        if kept["role"] == "user" and len(kept["parts"]) == 2 and kept["parts"][1].get("text", "").startswith("<project_state>")
    ]
    words, state = opened[-1]["parts"]
    return words["text"], state["text"]


def transcript(studio: SimpleNamespace, project_id: str, subpath: str = "") -> list[dict[str, Any]]:
    """The entries of a project's Moody transcript, in order."""
    return [
        row["entry"] for row in studio.store.tables["agent_transcripts"].values()
        if row["project_id"] == project_id and row["project_key"] == PROJECT_KEY and row["subpath"] == subpath
    ]


def test_an_answer_a_tool_a_tool_that_fails_and_one_there_is_none_of_show_the_same_on_both_loops(moody):
    all_at_once(moody)
    client = moody.client

    def scenario(loop: str, model: Loop, film: dict[str, Any]) -> None:
        model.script(reply(say("Hello.")))
        message(client, film["id"], "Hi")
        model.script(
            reply({"type": "thinking", "thinking": "The library first.", "signature": "sig"}, say("Listing."), use("library_list")),
            reply(use("library_upsert", name="No section")),
            reply(use("engine_stop", engine_id="not-an-engine")),
            reply(use("nonsense")),
            reply(say("Done.")),
        )
        message(client, film["id"], "Look around")

    logs = played(moody, scenario)
    assert kinds_of(logs[MOODY]) == kinds_of(logs[CLAUDE_SDK]) == [
        "user_message", "text", "usage", "turn_end",
        "user_message", "thinking", "text", "tool_start", "tool_end", "tool_start", "tool_end", "tool_start", "tool_end", "text",
        "usage", "turn_end",
    ]
    for log in logs.values():
        starts = [e["data"] for e in log if e["kind"] == "tool_start"]
        ends = [e["data"] for e in log if e["kind"] == "tool_end"]
        assert [start["tool"] for start in starts] == ["library_list", "library_upsert", "engine_stop"]
        assert [end["ok"] for end in ends] == [True, False, False] and "Input validation error" in ends[1]["summary"]
        assert [start["call_id"] for start in starts] == [end["call_id"] for end in ends]
        words = [(e["kind"], e["data"]["text"]) for e in log if e["kind"] in ("text", "thinking")]
        assert words == [("text", "Hello."), ("thinking", "The library first."), ("text", "Listing."), ("text", "Done.")]
        assert all(e["data"]["block"] and "partial" not in e["data"] for e in log if e["kind"] in ("text", "thinking"))
    usage = {loop: [e["data"] for e in log if e["kind"] == "usage"][-1] for loop, log in logs.items()}
    assert {loop: (line["loop"], line["model"]) for loop, line in usage.items()} == {
        CLAUDE_SDK: ("claude_sdk", "claude-opus-5-6"), MOODY: ("moody", "claude-opus-5-6")}, "each cost line names its loop and model"
    assert usage[MOODY]["cost_usd"] == usage[CLAUDE_SDK]["cost_usd"] and usage[MOODY]["agents"] == 0

    # The model was offered Moody's tools by their own names, and told so nowhere as the SDK's loop names them
    first = moody.provider.asked(AGENT_PROMPT)[0]
    assert [tool.name for tool in first.tools] == [*(name for name in OFFERED_NAMES if name not in ("ads", "brand_kit")), "Skill", "Read", "Agent"]
    assert first.server_tools == frozenset({"web_search", "web_fetch"}) and first.thinking and first.compact
    assert "mcp__moody__" not in first.system and "mcp__moody__<name>" in moody.model.requests[0]["system"][0]["text"]
    told = [answered(request) for request in moody.provider.asked(AGENT_PROMPT)[2:6]]
    assert "'section' is a required property" in text_of(next(iter(told[1].values())))
    assert text_of(next(iter(told[3].values()))) == "There is no tool nonsense." and all(
        next(iter(results.values()))["is_error"] for results in told[1:])


def test_a_call_says_how_long_it_usually_takes_from_its_start_the_same_on_both_loops(moody):
    client = moody.client
    moody.agent.generator = Fal(FAL_KEY, transport=ScriptedFal().transport)

    def scenario(loop: str, model: Loop, film: dict[str, Any]) -> None:
        picture_entry(moody, film["id"], "@mara", "Mara")
        model.script(
            reply(use("generate_video", prompt="@mara at the rail", references=["@mara"], duration_seconds=18, resolution="480p",
                      model="happy-wan")),
            reply(use("library_list")),
            reply(say("Made.")),
        )
        message(client, film["id"], "A take")

    logs = played(moody, scenario)
    starts = {loop: [e["data"] for e in log if e["kind"] == "tool_start"] for loop, log in logs.items()}
    assert [start.get("expected_seconds") for start in starts[MOODY]] == [start.get("expected_seconds") for start in starts[CLAUDE_SDK]]
    take, listed = starts[MOODY]
    assert take["tool"] == "generate_video" and 420 <= take["expected_seconds"] < 600 and "expected_seconds" not in listed


def test_reads_in_one_reply_show_the_same_calls_on_both_loops_each_start_before_its_end(moody):
    client = moody.client

    def scenario(loop: str, model: Loop, film: dict[str, Any]) -> None:
        model.script(reply(use("library_list"), use("engine_list"), use("library_list", section="Props")), reply(say("Nothing yet.")))
        message(client, film["id"], "What is there?")

    logs = played(moody, scenario)
    assert sorted(kinds_of(logs[MOODY])) == sorted(kinds_of(logs[CLAUDE_SDK]))
    for log in logs.values():
        places = {(e["kind"], e["data"]["call_id"]): index for index, e in enumerate(log) if e["kind"] in ("tool_start", "tool_end")}
        calls = {call_id for _, call_id in places}
        assert len(calls) == 3 and all(places[("tool_start", call)] < places[("tool_end", call)] for call in calls)
    assert all(ok for _, _, ok in tools_shown(client, moody.films[MOODY]["id"]))


def test_reads_in_one_reply_run_at_once_the_rest_alone_and_all_results_go_back_in_one_message_in_call_order(moody):
    client, agent = moody.client, moody.agent
    film = new_project(client)
    together = threading.Barrier(2, timeout=10)
    listing = agent.tool_library_list

    def listed_beside_the_other(turn: Any, section: str | None = None) -> Result:
        together.wait()
        return listing(turn, section)

    agent.tool_library_list = listed_beside_the_other
    calls = [use("library_list"), use("library_list", section="Props"),
             use("update_plan", items=[{"title": "Look", "status": "active"}]), use("engine_list")]
    moody.provider.script(reply(*calls), reply(say("Looked.")))
    message(client, film["id"], "Look")
    back = moody.provider.requests[-1]
    results = answered(back)
    assert list(results) == [call["id"] for call in calls], "one message, the calls' results in the calls' order"
    assert not any(result["is_error"] for result in results.values()), "the two reads ran at the same time, or neither would"
    assert back.messages[-1]["parts"] == list(results.values())
    log = events(client, film["id"])["events"]
    place = {(e["kind"], e["data"]["call_id"]): index for index, e in enumerate(log) if e["kind"] in ("tool_start", "tool_end")}
    plan, engines = calls[2]["id"], calls[3]["id"]
    assert max(place[("tool_end", calls[0]["id"])], place[("tool_end", calls[1]["id"])]) < place[("tool_start", plan)]
    assert place[("tool_end", plan)] < place[("tool_start", engines)], "a call that changes something runs alone, in its place"


def results_by_call(studio: SimpleNamespace, loop: str) -> dict[str, str]:
    """The text of each result the agent's newest request carried back, by the call it answers, on either loop."""
    if loop == MOODY:
        return {call: text_of(part) for call, part in answered(studio.provider.asked(AGENT_PROMPT)[-1]).items()}
    last = next(kept for kept in reversed(studio.model.requests[-1]["messages"]) if kept["role"] == "user")
    return {
        block["tool_use_id"]: "".join(piece.get("text", "") for piece in block["content"])
        for block in last["content"] if block.get("type") == "tool_result"
    }


def test_generations_of_one_step_run_at_once_on_both_loops_each_result_on_its_own_call_and_each_charged_once(moody):
    client, store, fal = moody.client, moody.store, moody.fal
    store.profiles[ALICE.id]["credits"] = 10_000
    shots = 6
    together = threading.Barrier(shots, timeout=10)
    flight = {"now": 0, "most": 0}
    counting = threading.Lock()
    answer = fal.result

    def run(model: str, arguments: dict[str, Any], alive: Callable[[], bool], limit_seconds: float) -> tuple[dict[str, Any], None]:
        with counting:
            flight["now"] += 1
            flight["most"] = max(flight["most"], flight["now"])
        try:
            # Every shot waits here for the others: run one after another, the first waits out the barrier and all fail
            together.wait()
            made = answer(model, arguments)
        finally:
            with counting:
                flight["now"] -= 1
        shot = int(arguments["prompt"].split()[-1])
        return {**made, "video": {"url": f"https://fal.example.test/files/shot-{shot}.mp4"}, "seed": shot}, None

    fal.run = run
    calls: dict[str, list[dict[str, Any]]] = {}

    def scenario(loop: str, model: Loop, film: dict[str, Any]) -> None:
        flight["most"] = 0
        calls[loop] = [
            use("generate_video", prompt=f"Shot {n}", duration_seconds=5, model="standard", save_to={"section": "Shots", "name": f"Shot {n}", "tag": f"@shot{n}"})
            for n in range(1, shots + 1)
        ]
        model.script(reply(say("Six shots."), *calls[loop]), reply(say("Made.")))
        message(client, film["id"], "Six shots")
        assert flight["most"] == shots, f"all six were in flight at once on {loop}"

    logs = played(moody, scenario)
    assert kinds_in_flight(logs[MOODY]) == kinds_in_flight(logs[CLAUDE_SDK])
    ledger = list(store.tables["credit_ledger"].values())
    for loop, log in logs.items():
        ends = {e["data"]["call_id"]: e["data"] for e in log if e["kind"] == "tool_end"}
        told = results_by_call(moody, loop)
        (turn_id,) = {e["turn_id"] for e in log if e["kind"] == "usage"}
        for n, call in enumerate(calls[loop], start=1):
            end = ends[call["id"]]
            assert end["ok"] and f"saved to @shot{n}" in end["summary"], "the page shows each shot on its own call"
            assert f'"seed": {n}' in told[call["id"]] and f'"saved_to": "@shot{n}"' in told[call["id"]], "the model too"
            charged = [row for row in ledger if row["reference"] == f"tool:{turn_id}:{call['id']}"]
            assert len(charged) == 1 and -charged[0]["delta"] == pytest.approx(end["credits"]), "each call charged once, as it says"
    for film in moody.films.values():
        entries = {row["tag"]: row for row in store.tables["assets"].values() if row["project_id"] == film["id"]}
        assert all(len(entries[f"@shot{n}"]["media"]) == 1 for n in range(1, shots + 1)), "each shot kept in its own entry"


def test_generations_of_one_step_that_save_to_one_new_entry_make_it_once_and_keep_every_result_on_both_loops(moody):
    client, store, fal = moody.client, moody.store, moody.fal
    store.profiles[ALICE.id]["credits"] = 10_000
    takes = 6
    together = threading.Barrier(takes, timeout=10)
    answer, rows = fal.result, store.rows

    def run(model: str, arguments: dict[str, Any], alive: Callable[[], bool], limit_seconds: float) -> tuple[dict[str, Any], None]:
        together.wait()
        return answer(model, arguments), None

    def slow_rows(table: str, **filters: Any) -> list[dict[str, Any]]:
        # A read of the library answers a moment after it was taken, as the database's does, so calls at once read the
        # same entry before any of them writes it
        found = rows(table, **filters)
        if table == "assets":
            time.sleep(0.05)
        return found

    fal.run, store.rows = run, slow_rows
    saved = {"section": "Characters", "name": "Mara", "tag": "@mara"}

    def scenario(loop: str, model: Loop, film: dict[str, Any]) -> None:
        model.script(reply(*(use("generate_image", prompt=f"Mara, take {n}", save_to=saved) for n in range(takes))), reply(say("Six.")))
        message(client, film["id"], "Six of Mara")

    logs = played(moody, scenario)
    for loop, film in moody.films.items():
        assert all(e["data"]["ok"] for e in logs[loop] if e["kind"] == "tool_end")
        (mara,) = [row for row in store.tables["assets"].values() if row["project_id"] == film["id"]]
        assert mara["tag"] == "@mara" and len(mara["media"]) == takes, f"one entry, every take kept, on {loop}"


def test_spending_calls_started_together_are_held_to_the_balance_as_if_they_ran_one_after_another_on_both_loops(moody):
    client, store, fal = moody.client, moody.store, moody.fal
    price = moody.sessions.price("images", fal.cost(IMAGE_MODELS["best"][0], {"image": 1}))
    answer = fal.result

    def run(model: str, arguments: dict[str, Any], alive: Callable[[], bool], limit_seconds: float) -> tuple[dict[str, Any], None]:
        # Long enough that every call of the step has started before the first is charged
        time.sleep(0.3)
        return answer(model, arguments), None

    fal.run = run
    made: dict[str, int] = {}

    def scenario(loop: str, model: Loop, film: dict[str, Any]) -> None:
        # Two and a half pictures' worth: one after another, the third takes the half that is left and the fourth is refused
        store.profiles[ALICE.id]["credits"] = 2.5 * price
        before = len(fal.calls)
        model.script(reply(*(use("generate_image", prompt=f"Lamp {n}") for n in range(4))), reply(say("Three.")))
        message(client, film["id"], "Four lamps")
        made[loop] = len(fal.calls) - before

    logs = played(moody, scenario)
    assert made == {CLAUDE_SDK: 3, MOODY: 3}, "the balance less what the calls in flight reserve admits three"
    for log in logs.values():
        ends = [e["data"] for e in log if e["kind"] == "tool_end"]
        assert sorted(end["ok"] for end in ends) == [False, True, True, True]
        assert [e["data"] for e in log if e["kind"] == "error"] == [CREDITS_NEEDED], "the limit is shown once"
    pictures = [row for row in store.tables["credit_ledger"].values() if row["reason"] == "images"]
    assert len(pictures) == 6 and -sum(row["delta"] for row in pictures) == pytest.approx(2 * 2.5 * price), "no more than was held"


def test_a_step_the_person_approves_is_asked_refused_and_approved_and_a_spend_is_not_asked_the_same_on_both_loops(moody):
    client = moody.client
    moody.store.moody_ensure_profile(ALICE.id, ALICE.email, 60)["max_sessions"] = 5
    moody.model.stop_hooks = True

    def scenario(loop: str, model: Loop, film: dict[str, Any]) -> None:
        model.script(reply(use("github_pr", title="Script", body="The script.")), reply(say("Then I will not.")))
        waiter = answering(moody, film["id"], "deny")
        message(client, film["id"], "Open a pull request")
        waiter.join()
        model.script(reply(say("Opening it."), use("github_pr", title="Script", body="The script.")), reply(say("No repository yet.")))
        waiter = answering(moody, film["id"], "once")
        message(client, film["id"], "Open it after all")
        waiter.join()
        model.script(reply(use("engine_start", app="filmcraft", tier="cpu")), reply(say("It runs.")),
                     reply(say("FilmCraft stays open: you are cutting in it.")))
        message(client, film["id"], "Open FilmCraft")

    logs = played(moody, scenario, asks=True)
    assert kinds_of(logs[MOODY]) == kinds_of(logs[CLAUDE_SDK]) == [
        "user_message", "tool_start", "approval", "approval_result", "tool_end", "text", "usage", "turn_end",
        "user_message", "text", "tool_start", "approval", "approval_result", "tool_end", "text", "usage", "turn_end",
        "user_message", "tool_start", "engine", "engine", "tool_end", "text", "text", "usage", "turn_end",
    ]
    for log in logs.values():
        ends = [(e["data"]["ok"], e["data"]["summary"]) for e in log if e["kind"] == "tool_end"]
        assert ends[0] == (False, "Not approved") and ends[1][1] != "Not approved" and ends[2][0]
    first = moody.provider.asked(AGENT_PROMPT)[1]
    refused = next(iter(answered(first).values()))
    assert refused["is_error"] and "The person declined" in text_of(refused)
    nudged = moody.provider.asked(AGENT_PROMPT)[-1].messages[-1]["parts"][0]["text"]
    opened = moody.agent.open_engines(SimpleNamespace(user=ALICE, project_id=moody.films[MOODY]["id"], stopping=set()))
    assert opened and nudged == engines_note(opened), "the engines left open are said in the SDK loop's words"


def test_stopping_a_turn_ends_what_it_left_open_the_same_on_both_loops(moody):
    client = moody.client

    def scenario(loop: str, model: Loop, film: dict[str, Any]) -> None:
        def stopped_meanwhile(request: Any) -> Any:
            assert client.post(f"/v1/projects/{film['id']}/stop", headers=auth("alice-token")).json() == {"stopped": True}
            return reply(say("Listing the library."), use("library_list"), use("library_upsert", section="Props", name="Lamp"))

        model.script(stopped_meanwhile, reply(say("This is never asked for.")))
        message(client, film["id"], "Look around")

    logs = played(moody, scenario)
    assert kinds_of(logs[MOODY]) == kinds_of(logs[CLAUDE_SDK]) == ["user_message", "text", "tool_start", "tool_end", "usage", "turn_end"]
    for log in logs.values():
        assert [(e["data"]["ok"], e["data"]["summary"]) for e in log if e["kind"] == "tool_end"] == [(False, "Stopped")]
    assert len(moody.provider.requests) == 1, "nothing was asked once the turn was stopped"
    film = moody.films[MOODY]
    assert client.get(f"/v1/projects/{film['id']}/library", headers=auth("alice-token")).json()["assets"] == []
    reply_kept, results_kept = transcript(moody, film["id"])[1:]
    assert [part["type"] for part in reply_kept["parts"]] == ["text", "tool_call", "tool_call"]
    first, second = results_kept["parts"]
    assert text_of(first) == "Stopped by the person." and text_of(second) == own_loop.NOT_RUN_STOPPED, (
        "the conversation keeps what each call came to, so the next request is one the provider takes")


def test_stopping_a_turn_while_its_answer_is_written_cuts_the_answer_where_it_got_to(moody):
    client, provider = moody.client, moody.provider
    film = new_project(client)
    moody.agent.heartbeat_seconds = 0.02
    written = " ".join(f"word{number}" for number in range(200))
    provider.script(scripted(say(written), delay=0.02))
    snapshots: list[dict[str, Any]] = []
    moody.store.watching.append(lambda row: snapshots.append(row["data"]) if row["data"].get("partial") else None)
    stopper = threading.Timer(1.5, lambda: client.post(f"/v1/projects/{film['id']}/stop", headers=auth("alice-token")))
    stopper.start()
    began = time.monotonic()
    message(client, film["id"], "Tell me everything")
    stopper.join()
    assert time.monotonic() - began < 10, "the reply was cut, not read to its end"
    log = events(client, film["id"])["events"]
    shown = [e["data"] for e in log if e["kind"] == "text"]
    assert len(shown) == 1 and shown[0].get("partial") is None
    assert written.startswith(shown[0]["text"]) and shown[0]["text"] != written
    assert snapshots, "it was shown while it was written"
    assert kinds_of(log)[-2:] == ["usage", "turn_end"] and "error" not in kinds_of(log)


def test_an_answer_is_seen_growing_from_its_first_words_and_the_log_keeps_it_once(moody):
    client, provider = moody.client, moody.provider
    film = new_project(client)
    written = " ".join(f"word{number}" for number in range(40))
    provider.script(scripted(say(written), delay=0.02))
    snapshots: list[str] = []
    moody.store.watching.append(lambda row: snapshots.append(row["data"]["text"]) if row["data"].get("partial") else None)
    message(client, film["id"], "Tell me a little")
    assert len(snapshots) >= 2 and len(snapshots[0].split()) < 10, "it shows from its first few words, and again as it grows"
    assert all(written.startswith(snapshot) for snapshot in snapshots)
    shown = [row["data"] for row in moody.store.tables["project_events"].values() if row["kind"] == "text"]
    assert shown == [{"text": written, "block": shown[0]["block"], "first_shown": shown[0]["first_shown"]}], "once whole, the block is in the log once"
    assert datetime.fromisoformat(shown[0]["first_shown"]), "with when its first words were on the page"


def test_a_message_sent_during_a_call_is_read_after_its_results_in_the_same_turn_on_both_loops(moody):
    client = moody.client
    upsert = use("library_upsert", section="Characters", name="Mara")

    def scenario(loop: str, model: Loop, film: dict[str, Any]) -> None:
        # The SDK's loop hands a message to its program as it arrives; the Moody loop reads the log before its next request
        until = given_to(moody.model, "Make her older") if loop == CLAUDE_SDK else None
        answers = queue_on(moody, film["id"], "library", "Make her older", until=until)
        model.script(reply(say("Saving Mara."), upsert), reply(say("Older it is.")))
        message(client, film["id"], "Make a film about Mara")
        assert answers[0].json()["queued"] is True

    logs = played(moody, scenario)
    assert kinds_of(logs[MOODY]) == kinds_of(logs[CLAUDE_SDK]) == [
        "user_message", "text", "tool_start", "library", "user_message", "tool_end", "message_read", "text", "usage", "turn_end"]
    for log in logs.values():
        assert log[6]["data"] == {"event_id": log[4]["id"]} and log[4]["data"]["queued"] is True
    back = moody.provider.requests[-1].messages[-1]["parts"]
    assert [part["type"] for part in back] == ["tool_result", "text"] and back[0]["id"] == upsert["id"]
    assert back[1]["text"] == "Make her older", "after the results, in the message that carries them"
    assert transcript(moody, moody.films[MOODY]["id"])[-2]["parts"] == back, "and kept so, as the request sent it"


def test_a_model_that_goes_back_to_work_after_reading_a_message_is_held_to_answering_it_first_on_both_loops(moody):
    client = moody.client
    upsert = use("library_upsert", section="Characters", name="Mara")
    unanswered, answered_first = (use("library_upsert", section="Characters", name="Nora") for _ in range(2))

    def scenario(loop: str, model: Loop, film: dict[str, Any]) -> None:
        until = given_to(moody.model, "Why is it slow?") if loop == CLAUDE_SDK else None
        queue_on(moody, film["id"], "library", "Why is it slow?", until=until)
        model.script(
            reply(say("Saving Mara."), upsert),
            reply(unanswered),
            reply(say("The first save is the slow one."), answered_first),
            reply(say("Both are saved.")),
        )
        message(client, film["id"], "Make a film about Mara")

    logs = played(moody, scenario)
    assert kinds_of(logs[MOODY]) == kinds_of(logs[CLAUDE_SDK]) == [
        "user_message", "text", "tool_start", "library", "user_message", "tool_end", "message_read",
        "text", "tool_start", "library", "tool_end", "text", "usage", "turn_end",
    ], "the call made with no word to the person did not run; it ran once they were answered"
    for log in logs.values():
        assert [e["data"]["text"] for e in log if e["kind"] == "text"][1] == "The first save is the slow one."
    held = moody.provider.requests[2].messages[-1]["parts"][0]
    assert held["id"] == unanswered["id"] and held["is_error"] and held["content"] == [{"type": "text", "text": ANSWER_FIRST}]


def test_the_person_is_told_at_once_that_a_message_sent_during_a_call_arrived_on_both_loops(moody):
    client = moody.client
    upsert = use("library_upsert", section="Characters", name="Mara")
    line = "Got it. I am saving Mara and will look at that right after."

    def scenario(loop: str, model: Loop, film: dict[str, Any]) -> None:
        moody.provider.script_agent(REPLY_MARK, reply(say(line)))
        # The call is held until the line is on the log, as a call of minutes would still be running
        told = lambda: any("reply_to" in row["data"] for row in moody.store.tables["project_events"].values()  # noqa: E731
                           if row["project_id"] == film["id"])
        queue_on(moody, film["id"], "library", "Make her older", until=told)
        model.script(reply(say("Saving Mara."), upsert), reply(say("Older it is.")))
        message(client, film["id"], "Make a film about Mara")

    logs = played(moody, scenario)
    assert kinds_of(logs[MOODY]) == kinds_of(logs[CLAUDE_SDK]) == [
        "user_message", "text", "tool_start", "library", "user_message", "text", "tool_end", "message_read",
        "text", "usage", "turn_end",
    ], "the line is written while the call still runs, before the agent reads the message"
    for log in logs.values():
        assert log[5]["data"] == {"text": line, "reply_to": log[4]["id"]} and log[8]["data"]["text"] == "Older it is."
    asked = moody.provider.asked(REPLY_MARK)
    assert len(asked) == 2 and all(
        request.model.id == moody.sessions.models.tier(moody.sessions.models.default(), "light").id for request in asked)
    read = asked[-1].messages[0]["parts"][0]["text"]
    assert "The person: Make a film about Mara\nYou: Saving Mara." in read and "<message>\nMake her older\n</message>" in read
    assert "(running for " in read.split("<running>")[1].split("</running>")[0], "it is told what is in flight"
    assert line not in json.dumps(moody.provider.requests[-1].messages), "the line is no part of the agent's conversation"


def test_a_message_to_be_read_at_once_keeps_the_calls_not_begun_from_running_on_both_loops(moody):
    client = moody.client
    upsert, plan = use("library_upsert", section="Characters", name="Mara"), use("update_plan", items=[{"title": "Cut", "status": "active"}])

    def scenario(loop: str, model: Loop, film: dict[str, Any]) -> None:
        until = given_to(moody.model, "Stop, no plan") if loop == CLAUDE_SDK else None
        queue_on(moody, film["id"], "library", "Stop, no plan", "now", until=until)
        model.script(reply(say("Mara, then the plan."), upsert, plan), reply(say("No plan, then.")))
        message(client, film["id"], "Make a film about Mara")

    logs = played(moody, scenario)
    assert kinds_of(logs[MOODY]) == kinds_of(logs[CLAUDE_SDK]) == [
        "user_message", "text", "tool_start", "library", "user_message", "tool_end", "message_read", "text", "usage", "turn_end"]
    for film in moody.films.values():
        assert moody.store.tables["projects"][film["id"]]["plan"] == [], "the plan's call never ran"
    back = moody.provider.requests[-1].messages[-1]["parts"]
    assert [part["type"] for part in back] == ["tool_result", "tool_result", "text"] and back[2]["text"] == "Stop, no plan"
    assert text_of(back[1]) == own_loop.NOT_RUN_ASKED and back[1]["is_error"]


def test_a_message_sent_as_the_turn_ends_starts_the_next_turn_with_it_on_both_loops(moody):
    client = moody.client

    def scenario(loop: str, model: Loop, film: dict[str, Any]) -> None:
        queue_on(moody, film["id"], "usage", "And a dog")
        model.script(reply(say("A film about Mara.")), reply(say("And a dog.")))
        message(client, film["id"], "Make a film about Mara")

    logs = played(moody, scenario)
    assert kinds_of(logs[MOODY]) == kinds_of(logs[CLAUDE_SDK]) == [
        "user_message", "text", "usage", "user_message", "turn_end", "user_message", "message_read", "text", "usage", "turn_end"]
    for log in logs.values():
        assert log[5]["data"] == {"text": "And a dog", "messages": [log[3]["id"]]} and log[5]["turn_id"] != log[3]["turn_id"]
    assert spoken(moody.provider.requests[-1])[0] == "And a dog" and len(moody.provider.requests[-1].messages) == 3, (
        "the next turn of the same conversation")


def test_a_message_waiting_when_the_agent_answers_without_a_call_goes_on_with_it_in_the_same_turn(moody):
    client, provider = moody.client, moody.provider
    film = new_project(client)

    def sent_meanwhile(request: Request) -> Any:
        assert message(client, film["id"], "Make it rain").json()["queued"] is True
        return reply(say("A sunny film."))

    provider.script(sent_meanwhile, reply(say("Rain it is.")))
    message(client, film["id"], "Make a film")
    log = events(client, film["id"])["events"]
    assert kinds_of(log) == ["user_message", "user_message", "text", "message_read", "text", "usage", "turn_end"]
    last = provider.requests[-1].messages
    assert [kept["role"] for kept in last[-2:]] == ["assistant", "user"] and last[-1]["parts"] == [{"type": "text", "text": "Make it rain"}]


def test_a_message_to_be_read_at_once_cuts_the_reply_being_written_where_it_got_to_and_the_turn_goes_on(moody):
    client, provider = moody.client, moody.provider
    film = new_project(client)
    written = " ".join(f"word{number}" for number in range(300))
    answers = queue_on(moody, film["id"], "text", "Stop, shorter", "now")
    provider.script(scripted(say(written), delay=0.02), reply(say("Shorter.")))
    began = time.monotonic()
    message(client, film["id"], "Tell me everything")
    assert answers[0].json()["queued"] is True and time.monotonic() - began < 6, "the reply was cut, not read to its end"
    log = events(client, film["id"])["events"]
    cut = [e["data"] for e in log if e["kind"] == "text" and not e["data"].get("partial")]
    assert [data["text"] for data in cut][-1] == "Shorter." and written.startswith(cut[0]["text"]) and cut[0]["text"] != written
    assert kinds_of(log)[-5:] == ["text", "message_read", "text", "usage", "turn_end"] and "error" not in kinds_of(log)
    kept, told = provider.requests[-1].messages[-2:]
    assert kept["role"] == "assistant" and kept["parts"] == [{"type": "text", "text": cut[0]["text"]}], "what it wrote is its reply"
    assert told["parts"] == [{"type": "text", "text": "Stop, shorter"}]
    assert usage_of(moody, film["id"])["cost_usd"] > 0 and len(provider.requests) == 2


def job_of(request: Any) -> tuple[str, int]:
    """A subagent's job, as either loop's request carries it, and how many replies it has made so far."""
    if isinstance(request, Request):
        return request.messages[0]["parts"][0]["text"], sum(kept["role"] == "assistant" for kept in request.messages)
    return request["messages"][0]["content"], sum(kept["role"] == "assistant" for kept in request["messages"])


def research(request: Any) -> Any:
    """The research subagent's script: films are searched for on the web, the library is listed."""
    job, replies = job_of(request)
    if "lighthouses" in job:
        if replies == 0:
            return reply({"type": "thinking", "thinking": "Where to look.", "signature": "s"}, say("Searching the web."),
                         use("web_search", query="lighthouse films"))
        return reply(say("REPORT: three films."))
    if replies == 0:
        return reply(use("library_list"), use("library_upsert", name="No section"), use("engine_start", app="filmcraft", tier="cpu"))
    return reply(say("REPORT: the library is empty."))


def test_a_subagents_card_and_steps_show_the_same_on_both_loops_and_only_its_report_comes_back(moody):
    client, provider, store = moody.client, moody.provider, moody.store

    def scenario(loop: str, model: Loop, film: dict[str, Any]) -> None:
        films = use("Agent", subagent_type="research", description="Find lighthouse films", prompt="Find three films set in lighthouses.")
        survey = use("Agent", subagent_type="research", description="Survey the library", prompt="List what the library holds.")
        model.script(reply(say("Two jobs out."), films, survey), reply(say("Both are back.")))
        model.script_agent("research" if loop == CLAUDE_SDK else RESEARCH, *[research] * 4)
        message(client, film["id"], "Research lighthouses")

    logs = played(moody, scenario)
    seen = {}
    for loop, log in logs.items():
        cards = [e["data"] for e in log if e["kind"] == "agent"]
        by_task = {card["task"]: card["agent_id"] for card in cards}
        assert len({card["group"] for card in cards}) == 1 and len(set(by_task.values())) == 2, "one step started both"
        assert [card["agent_id"] for card in cards[:2]] == list(dict.fromkeys(card["agent_id"] for card in cards)), (
            "both cards are there before either works")
        theirs = {
            task: [(e["kind"], e["data"].get("text") or e["data"].get("tool") or e["data"].get("ok")) for e in log
                   if e["data"].get("agent_id") == agent_id and e["kind"] != "agent"]
            for task, agent_id in by_task.items()
        }
        states = {
            task: list(dict.fromkeys((card["state"], card["activity"], card["detail"]) for card in cards if card["agent_id"] == agent_id))
            for task, agent_id in by_task.items()
        }
        last = [card for card in cards if card["agent_id"] == by_task["Find lighthouse films"]][-1]
        assert last["seconds"] >= 0 and last["tokens"] > 0
        own = [e["kind"] for e in log if "agent_id" not in e["data"] and e["kind"] != "agent"]
        seen[loop] = (theirs, states, own, [e["data"]["agents"] for e in log if e["kind"] == "usage"])
    assert seen[MOODY] == seen[CLAUDE_SDK]
    theirs, states, own, agents = seen[MOODY]
    assert theirs["Find lighthouse films"] == [("thinking", "Where to look."), ("text", "Searching the web."), ("tool_start", "web_search"),
                                               ("tool_end", True), ("text", "REPORT: three films.")]
    assert theirs["Survey the library"] == [("tool_start", "library_list"), ("tool_end", True), ("tool_start", "library_upsert"),
                                            ("tool_end", False), ("text", "REPORT: the library is empty.")]
    assert states["Find lighthouse films"][-1] == ("completed", "satisfied", "REPORT: three films.")
    assert ("working", "searching", "Searching the web for lighthouse films") in states["Find lighthouse films"]
    assert own == ["user_message", "text", "text", "usage", "turn_end"] and agents == [2]

    # Each subagent asked its tier's model, with its own prompt and tools and none to start one of its own
    asked = provider.asked(RESEARCH)
    assert {request.model.id for request in asked} == {"claude-sonnet-5-6"} and len(asked) == 4
    assert asked[0].system.startswith("You research. RESEARCH-PROMPT") and "mcp__moody__" not in asked[0].system
    assert [tool.name for tool in asked[0].tools] == ["library_list", "library_upsert"]
    assert asked[0].server_tools == frozenset({"web_search", "web_fetch"})
    back = answered(provider.asked(AGENT_PROMPT)[-1])
    assert sorted(text_of(result) for result in back.values()) == ["REPORT: the library is empty.", "REPORT: three films."]
    assert "Searching the web." not in str(provider.asked(AGENT_PROMPT)[-1].messages), "a subagent's work is not the agent's to read"
    rows = [row for row in store.tables["agent_transcripts"].values() if row["project_key"] == PROJECT_KEY]
    cards = {e["data"]["agent_id"] for e in logs[MOODY] if e["kind"] == "agent"}
    assert {row["subpath"] for row in rows} == {"", *(f"agents/{agent_id}" for agent_id in cards)}, (
        "each subagent's conversation is kept beside the session's")
    surveyed = transcript(moody, moody.films[MOODY]["id"], f"agents/{next(iter(cards))}")
    assert [entry["type"] for entry in surveyed][:2] == ["user", "assistant"]


def test_a_question_ends_the_turn_the_same_on_both_loops_and_its_answer_resumes_the_session_in_a_fresh_agent(moody):
    client, provider, store = moody.client, moody.provider, moody.store
    asked: dict[str, dict[str, Any]] = {}

    def scenario(loop: str, model: Loop, film: dict[str, Any]) -> None:
        asked[loop] = use("ask_user", question="Do you have a script?", options=["I have one", "Let's write one"], recommended="Let's write one")
        model.script(reply(say("Let's begin."), use("library_list"), asked[loop]), reply(say("This is never asked for.")))
        message(client, film["id"], "Hi")

    logs = played(moody, scenario)
    assert kinds_of(logs[MOODY]) == kinds_of(logs[CLAUDE_SDK]) == [
        "user_message", "text", "tool_start", "tool_end", "tool_start", "ask", "tool_end", "usage", "turn_end"]
    assert len(provider.requests) == 1, "the turn ended at the question"

    film = moody.films[MOODY]
    session = store.tables["projects"][film["id"]]["agent_session"]
    kept = transcript(moody, film["id"])
    assert [entry["type"] for entry in kept] == ["user", "assistant", "user"]
    moody.jobs.agent = made_agent(moody)
    provider.steps.clear()
    provider.script(reply(say("Then let's write it together.")))
    message(client, film["id"], "Let's write one")
    request = provider.requests[-1]
    assert store.tables["projects"][film["id"]]["agent_session"] == session, "the answer goes on in the same session"
    assert request.messages[:3] == [{key: entry[key] for key in entry if key not in ("uuid", "type")} for entry in kept]
    assert "The question is with the person now" in text_of(answered(SimpleNamespace(messages=request.messages[:3]))[asked[MOODY]["id"]])
    words, state = spoken(request)
    assert words == "Let's write one" and "What was said in this project before" not in state


def test_a_question_about_a_draft_only_thought_is_sent_back_until_the_draft_is_written_on_both_loops(moody):
    client = moody.client
    draft = "Heads up: short videos will be posted here. Reply with notes before anything goes public."
    pointing = use("ask_user", question="Should I post this message to your channel?", options=["Post it", "Not yet"])
    plain = use("ask_user", question="Which channel should it go to?", options=["Team", "Public"])

    def scenario(loop: str, model: Loop, film: dict[str, Any]) -> None:
        model.script(
            reply({"type": "thinking", "thinking": draft, "signature": "sig"}, pointing),
            reply(say(draft), use("ask_user", **pointing["input"])),
        )
        message(client, film["id"], "Write a short heads-up message for the channel")
        model.script(reply(plain))
        message(client, film["id"], "Before that, a question")

    logs = played(moody, scenario)
    assert kinds_of(logs[MOODY]) == kinds_of(logs[CLAUDE_SDK])
    for log in logs.values():
        first = log[: kinds_of(log).index("turn_end") + 1]
        assert kinds_of(first) == [
            "user_message", "thinking", "tool_start", "tool_end", "text", "tool_start", "ask", "tool_end", "usage", "turn_end"]
        refused = next(e["data"] for e in first if e["kind"] == "tool_end")
        assert refused["ok"] is False, "a question pointing at a draft the person never saw is sent back"
        assert [e["data"]["text"] for e in first if e["kind"] == "text"] == [draft], "the draft is on screen before the question"
        asked = [e["data"]["question"] for e in log if e["kind"] == "ask"]
        assert asked == ["Should I post this message to your channel?", "Which channel should it go to?"], \
            "a question that points at nothing needs nothing written before it"
    told = text_of(next(iter(answered(moody.provider.asked(AGENT_PROMPT)[1]).values())))
    assert "your thinking is never shown" in told and "then ask again" in told


def test_a_skill_is_opened_by_name_and_only_the_files_of_an_offered_skill_are_read(moody):
    client, provider = moody.client, moody.provider
    film = new_project(client)
    opening = use("skill", skill="filmcraft")
    reads = [
        use("read", file_path="/skills/filmcraft/references/color.md"),
        use("read", file_path="references/color.md"),
        use("read", file_path="/etc/hostname"),
        use("read", file_path="/skills/filmcraft/../../../../../../etc/hostname"),
        use("read", file_path=str(moody.tmp / "skills" / "filmcraft" / "SKILL.md")),
        use("read", file_path="/skills/songwriting/SKILL.md"),
        use("skill", skill="songwriting"),
        use("read", file_path="/skills/filmcraft/references/missing.md"),
    ]
    provider.script(reply(opening), reply(*reads), reply(say("Done.")))
    message(client, film["id"], "Grade the film")
    first = provider.requests[0]
    skill = next(tool for tool in first.tools if tool.name == "Skill")
    assert skill.input_schema["properties"]["skill"]["enum"] == ["filmcraft", "studio-basics"]
    assert "- filmcraft: Editing films in FilmCraft." in skill.description and "FILMCRAFT-SKILL-TEXT" not in first.system
    opened = text_of(answered(provider.requests[1])[opening["id"]])
    assert opened.startswith("Base directory for this skill: /skills/filmcraft\n") and "FILMCRAFT-SKILL-TEXT" in opened
    assert "FILMCRAFT-REFERENCE-TEXT" not in opened, "a reference is read when the text sends the agent to it"
    results = [answered(provider.requests[2])[call["id"]] for call in reads]
    assert [text_of(result) for result in results[:2]] == ["     1\tGrade last. FILMCRAFT-REFERENCE-TEXT"] * 2, (
        "by its path under the skill's base, or relative to the skill opened last")
    assert all(result["is_error"] and text_of(result) == READ_REFUSED for result in results[2:6]), "nothing outside an offered skill"
    assert results[6]["is_error"] and "Input validation error" in text_of(results[6]), "a skill the project is not offered is not opened"
    assert results[7]["is_error"] and text_of(results[7]) == "File does not exist."
    shown = sorted(title for title, _, _ in tools_shown(client, film["id"]))
    assert shown == ["Opening the filmcraft skill", "Opening the songwriting skill", "Reading color.md", "Reading color.md",
                     "Reading missing.md"], "a read that is refused never starts"
    starts = [e["data"] for e in events(client, film["id"])["events"] if e["kind"] == "tool_start"]
    assert (starts[0]["tool"], starts[0]["activity"]) == ("skill", "analyzing") and {"read"} <= {start["tool"] for start in starts}


def test_a_path_names_a_file_of_an_offered_skill_only_once_it_is_canonical(tmp_path):
    root = tmp_path / "skills"
    (root / "filmcraft" / "references").mkdir(parents=True)
    (root / "filmcraft" / "references" / "color.md").write_text("Grade last.")
    (root / "songwriting").mkdir()
    (root / "songwriting" / "SKILL.md").write_text("Songs.")
    (root / "filmcraft" / "escape").symlink_to("/etc")
    skills = {"filmcraft": root / "filmcraft"}
    color = (root / "filmcraft" / "references" / "color.md").resolve()
    assert located("/skills/filmcraft/references/color.md", skills, None) == color
    assert located("references/color.md", skills, "filmcraft") == color and located("filmcraft/references/color.md", skills, None) == color
    for outside in ("references/color.md", "/skills/filmcraft", "/skills/filmcraft/escape/hostname", "/skills/songwriting/SKILL.md",
                    "/skills/filmcraft/../songwriting/SKILL.md", "//skills/filmcraft/references/color.md", "/etc/passwd", ""):
        assert located(outside, skills, None) is None, outside


def test_a_turn_that_would_end_with_engines_open_is_told_so_once_in_the_sdk_loops_words(moody):
    client, provider = moody.client, moody.provider
    film = new_project(client)
    provider.script(reply(say("All done.")))
    message(client, film["id"], "Hello")
    assert len(provider.requests) == 1, "with no engine open a turn just ends"

    engine = start_engine(moody, film["id"])
    provider.script(reply(say("The cut is done.")), reply(say("FilmCraft stays open: you are still watching the cut.")))
    message(client, film["id"], "Cut it")
    nudge = provider.requests[-1].messages[-1]["parts"][0]["text"]
    assert nudge == engines_note([f"- {engine['id']}: FilmCraft, running"])
    assert len(provider.requests) == 3, "the model is told once, and then the turn ends whatever it answers"
    assert kinds(client, film["id"])[-4:] == ["text", "text", "usage", "turn_end"]


def test_a_turn_stops_at_its_persons_own_limits_the_same_on_both_loops_and_says_which(moody):
    client = moody.client
    errors: dict[str, list[dict[str, Any]]] = {}

    def change(**limits: Any) -> None:
        assert client.patch("/v1/me", headers=auth("alice-token"), json=limits).status_code == 200

    def scenario(loop: str, model: Loop, film: dict[str, Any]) -> None:
        change(turn_limit=2, turn_budget_usd=None)
        model.script(reply(use("library_list")), reply(use("library_list")), reply(say("never")))
        message(client, film["id"], "Loop")
        model.steps.clear()
        change(turn_limit=None, turn_budget_usd=0.0015)
        model.script(reply(use("library_list")), reply(use("library_list")), reply(say("never")))
        message(client, film["id"], "Spend")
        model.steps.clear()
        change(turn_budget_usd=None)

    logs = played(moody, scenario)
    assert kinds_of(logs[MOODY]) == kinds_of(logs[CLAUDE_SDK])
    for loop, log in logs.items():
        errors[loop] = [without_facts(e["data"]) for e in log if e["kind"] == "error"]
    assert errors[MOODY] == errors[CLAUDE_SDK] == [
        {"message": "This turn reached your limit of 2 steps and stopped. You can change the limit in your settings. Send a message to go on.",
         "limit": "steps"},
        {"message": "This turn reached your spending limit of $0.0015 and stopped. You can change the limit in your settings. Send a "
                    "message to go on.", "limit": "budget"},
    ]
    assert len(moody.provider.requests) == 4, "two requests each: the steps' limit counts them, the budget their cost"



def without_facts(problem: dict[str, Any]) -> dict[str, Any]:
    """An `error` event's data less the facts of the work it leaves."""
    return {key: value for key, value in problem.items() if key != "progress"}


def errors_of(studio: SimpleNamespace, project_id: str) -> list[dict[str, Any]]:
    """The `error` events of a project, in order."""
    return [e["data"] for e in events(studio.client, project_id)["events"] if e["kind"] == "error"]


def usage_of(studio: SimpleNamespace, project_id: str) -> dict[str, Any]:
    """The `usage` of a project's last turn."""
    return [e["data"] for e in events(studio.client, project_id)["events"] if e["kind"] == "usage"][-1]


def turn_charges(studio: SimpleNamespace) -> list[dict[str, Any]]:
    """The ledger's rows of turns' model costs, in order."""
    return [row for row in studio.store.tables["credit_ledger"].values() if (row["reference"] or "").startswith("turn:")]


def test_a_turn_on_moodys_key_is_charged_once_at_the_agents_margin_and_its_usage_says_in_credits_on_both_loops(moody):
    client, store = moody.client, moody.store
    store.profiles[ALICE.id]["credits"] = 100

    def scenario(loop: str, model: Loop, film: dict[str, Any]) -> None:
        model.script(reply(use("library_list")), reply(say("Done.")))
        message(client, film["id"], "List it")

    played(moody, scenario)
    charges = turn_charges(moody)
    assert len(charges) == 2, "one charge a turn"
    for loop, row in zip((CLAUDE_SDK, MOODY), charges):
        film = moody.films[loop]
        line = usage_of(moody, film["id"])
        (turn_id,) = {e["turn_id"] for e in events(client, film["id"])["events"] if e["kind"] == "usage"}
        assert (row["reason"], row["project_id"], row["reference"]) == ("agent", film["id"], f"turn:{turn_id}")
        assert row["cost_usd"] == pytest.approx(2 * REQUEST_COST) and line["credits"] == pytest.approx(2 * REQUEST_COST * 1.2 / 0.01)
        assert -row["delta"] == pytest.approx(line["credits"]), "the price shown is what was taken"
    assert store.profiles[ALICE.id]["credits"] == pytest.approx(100 - 2 * 0.24)


def default_price() -> dict[str, float]:
    """The registry's prices of the model a turn runs on where nobody chose one."""
    agent = CATALOG.data["agent"]
    return next(model["price"] for model in agent["models"] if model["id"] == agent["default_model"])


def test_a_turn_on_moodys_key_is_charged_the_web_searches_its_requests_ran_beside_their_tokens(moody):
    client, provider = moody.client, moody.provider
    moody.store.profiles[ALICE.id]["credits"] = 100
    film = new_project(client)
    provider.script(scripted(say("Found it."), usage=Usage(input_tokens=1000, output_tokens=500, fees_usd=0.02)))
    message(client, film["id"], "Look it up")
    price = default_price()
    (charge,) = turn_charges(moody)
    assert charge["cost_usd"] == pytest.approx((1000 * price["input"] + 500 * price["output"]) / 1_000_000 + 0.02, abs=1e-6)


def test_a_turn_on_the_persons_own_key_runs_at_no_credits_and_is_never_charged(moody):
    client, model, provider, store = moody.client, moody.model, moody.provider, moody.store
    bring_key(moody)
    store.profiles[ALICE.id]["credits"] = 0
    film = new_project(client)
    for loop, stand in ((CLAUDE_SDK, model), (MOODY, provider)):
        on(moody, loop)
        stand.script(reply(say("On your key.")))
        assert message(client, film["id"], "Hello").status_code == 202
        line = usage_of(moody, film["id"])
        assert line["own_key"] is True and "credits" not in line
    assert not turn_charges(moody) and store.profiles[ALICE.id]["credits"] == 0


def test_a_message_at_no_credits_is_refused_with_the_way_on_unless_it_runs_on_the_persons_own_key(moody):
    client, provider, store = moody.client, moody.provider, moody.store
    film = new_project(client)
    store.profiles[ALICE.id]["credits"] = 0
    refused = message(client, film["id"], "Hello")
    assert refused.status_code == 402 and refused.json()["detail"] == "You are out of credits. Choose a plan to keep going."
    store.profiles[ALICE.id].update(plan="plus", plan_status="active")
    week_spent(store, ALICE, "plus")
    refused = message(client, film["id"], "Hello")
    assert refused.status_code == 402 and refused.json()["detail"] == "You are out of credits. Top up to keep going."
    assert not provider.requests, "no turn began"

    bring_key(moody)
    provider.script(reply(say("On your key.")))
    assert message(client, film["id"], "Hello").status_code == 202 and usage_of(moody, film["id"])["own_key"] is True
    openrouter(moody)
    assert message(client, film["id"], "Hello").status_code == 402, "a model Moody pays for is refused whatever key is kept"


def test_a_turn_that_runs_out_its_time_ends_its_generation_and_tells_the_person_a_message_goes_on_the_same_on_both_loops(moody, monkeypatch):
    # A full collection late in the suite takes over a second, more than the whole time the turn below has
    gc.collect()
    client, fal = moody.client, moody.fal
    moody.store.profiles[ALICE.id]["credits"] = 100
    running = moody.agent.run
    # A turn with half a second of its own, as an hour's worker leaves one of an hour less its closing time
    monkeypatch.setattr(moody.agent, "run", lambda project_id, turn_id: running(project_id, turn_id, agent_base.TURN_CLOSING_SECONDS + 0.5))

    def run(model: str, arguments: dict[str, Any], alive: Callable[[], bool], limit_seconds: float) -> tuple[dict[str, Any], None]:
        deadline = time.monotonic() + 10
        while alive() and time.monotonic() < deadline:
            time.sleep(0.02)
        assert not alive(), "the call saw the turn's end"
        raise GenerationStopped("fal's request was canceled")

    fal.run = run

    def scenario(loop: str, model: Loop, film: dict[str, Any]) -> None:
        model.script(reply(use("generate_image", prompt="Lamp")), reply(say("never")))
        message(client, film["id"], "A lamp")
        model.steps.clear()

    logs = played(moody, scenario)
    assert kinds_of(logs[MOODY]) == kinds_of(logs[CLAUDE_SDK])
    for log in logs.values():
        assert [e["data"] for e in log if e["kind"] == "error"] == [TIME_REACHED], "the person is told why it ended"
        assert [e["data"]["ok"] for e in log if e["kind"] == "tool_end"] == [False]
    assert not [row for row in moody.store.tables["credit_ledger"].values() if row["reason"] == "images"], "nothing charged"
    (kept,) = transcript(moody, moody.films[MOODY]["id"])[2]["parts"]
    assert text_of(kept) == agent_module.TIME_STOPPED, "the conversation keeps that the time, not the person, stopped it"


def test_a_turn_out_of_time_that_had_reached_a_limit_of_the_persons_names_that_limit_and_any_other_reason_gives_way_to_the_time():
    timed_out = SimpleNamespace(turn=SimpleNamespace(timed_out=True))
    said = turn_module.BaseTurn.time_reached
    assert said(timed_out, dict(CREDITS_STOPPED)) == CREDITS_STOPPED, "a message alone would meet the credits again"
    assert said(timed_out, {"message": turn_module.BROKE}) == TIME_REACHED
    assert said(timed_out, None) == TIME_REACHED
    assert said(SimpleNamespace(turn=SimpleNamespace(timed_out=False)), None) is None


def test_a_turn_stops_where_the_balance_runs_out_and_says_so_on_both_loops_while_the_persons_limit_still_names_itself(moody):
    client, store = moody.client, moody.store

    def scenario(loop: str, model: Loop, film: dict[str, Any]) -> None:
        store.profiles[ALICE.id]["credits"] = 0.15
        model.script(reply(use("library_list")), reply(use("library_list")), reply(say("never")))
        message(client, film["id"], "Spend")
        model.steps.clear()

    logs = played(moody, scenario)
    assert kinds_of(logs[MOODY]) == kinds_of(logs[CLAUDE_SDK])
    for log in logs.values():
        assert [without_facts(e["data"]) for e in log if e["kind"] == "error"] == [CREDITS_STOPPED]
    assert len(moody.provider.requests) == 2, "0.15 credits pay for a little over one request at the agent's margin"
    assert store.profiles[ALICE.id]["credits"] == 0, "the turn's charge takes what is left and no more"

    store.profiles[ALICE.id]["credits"] = 100
    assert client.patch("/v1/me", headers=auth("alice-token"), json={"turn_budget_usd": 0.0015}).status_code == 200
    film = new_project(client)
    moody.provider.script(reply(use("library_list")), reply(use("library_list")), reply(say("never")))
    message(client, film["id"], "Spend")
    moody.provider.steps.clear()
    assert [without_facts(problem) for problem in errors_of(moody, film["id"])] == [
        {"message": "This turn reached your spending limit of $0.0015 and stopped. You can change the limit in your settings. Send a "
                    "message to go on.", "limit": "budget"}
    ]


def test_a_model_that_does_not_answer_is_tried_again_then_its_fallback_once_then_the_person_is_told(moody):
    client, provider = moody.client, moody.provider
    film = new_project(client)
    with_config(moody, agent_fallback_model="claude-sonnet-5-6")

    def asked(since: int) -> list[str]:
        return [request.model.id for request in provider.requests[since:]]

    provider.script(*[failing("overloaded", retry_after=0)] * 3, reply(use("library_list")), reply(say("Still the fallback.")))
    message(client, film["id"], "Hi")
    assert asked(0) == ["claude-opus-5-6"] * 3 + ["claude-sonnet-5-6"] * 2, "three tries, then the fallback, which the turn keeps"
    assert errors_of(moody, film["id"]) == [] and usage_of(moody, film["id"])["model"] == "claude-sonnet-5-6"

    # A wait longer than a turn should stand still for goes to the fallback at once; a reply cut off partway is tried again
    since = len(provider.requests)
    provider.script(failing("rate_limit", retry_after=3600), reply(say("Answered.")))
    message(client, film["id"], "Again")
    assert asked(since) == ["claude-opus-5-6", "claude-sonnet-5-6"] and errors_of(moody, film["id"]) == []
    since = len(provider.requests)
    provider.script(scripted(say("Half an"), say("answer."), error="network", after=1), reply(say("A whole answer.")))
    message(client, film["id"], "Once more")
    assert asked(since) == ["claude-opus-5-6", "claude-opus-5-6"] and errors_of(moody, film["id"]) == []
    shown = [e["data"]["text"] for e in events(client, film["id"])["events"] if e["kind"] == "text"]
    assert shown[-1] == "A whole answer."

    # Every try failing is the busy model's message; a failure that does not pass is told at once
    since = len(provider.requests)
    provider.script(*[failing("rate_limit", retry_after=0)] * 4)
    message(client, film["id"], "Busy?")
    assert asked(since) == ["claude-opus-5-6"] * 3 + ["claude-sonnet-5-6"]
    assert errors_of(moody, film["id"])[-1] == {"message": "The model is busy right now. Try again in a minute."}
    since = len(provider.requests)
    provider.script(failing("auth"))
    message(client, film["id"], "Locked out?")
    assert asked(since) == ["claude-opus-5-6"] and errors_of(moody, film["id"])[-1] == {"message": MODEL_REFUSED, "outage": "model"}
    assert kinds(client, film["id"])[-3:] == ["error", "usage", "turn_end"]

    # Without a fallback the tries are all there is
    with_config(moody, agent_fallback_model="")
    since = len(provider.requests)
    provider.script(*[failing("server", retry_after=0)] * 3)
    message(client, film["id"], "And now?")
    assert asked(since) == ["claude-opus-5-6"] * 3 and errors_of(moody, film["id"])[-1] == {"message": "The model could not be reached. Try again."}


def test_a_conversation_too_long_for_the_model_is_summarized_and_sent_again_and_later_turns_go_on_from_the_summary(moody):
    client, provider = moody.client, moody.provider
    film = new_project(client)
    provider.script(reply(say("Mara is in the library.")))
    message(client, film["id"], "Make a film about Mara")
    provider.script(failing("context"), reply(say("Picked up from the summary.")))
    provider.script_agent(SUMMARY, reply(say("SUMMARY: a film about Mara, a lighthouse keeper; she is in the library.")))
    message(client, film["id"], "Go on")
    first, summary, again = provider.requests[1:]
    assert summary.system == SUMMARY_SYSTEM and summary.tools == [] and not summary.server_tools and not summary.thinking
    asked = summary.messages[0]["parts"][0]["text"]
    assert "The person: Make a film about Mara" in asked and "The agent: Mara is in the library." in asked and "Go on" in asked
    told = again.messages[0]["parts"][0]["text"]
    assert len(again.messages) == 1 and told == SUMMARIZED + "SUMMARY: a film about Mara, a lighthouse keeper; she is in the library."
    assert [entry["type"] for entry in transcript(moody, film["id"])] == ["user", "assistant", "user", COMPACTION, "assistant"]
    assert errors_of(moody, film["id"]) == [] and usage_of(moody, film["id"])["input_tokens"] == 200, (
        "the summary counts toward the turn, and the request refused for its length used nothing")

    provider.script(reply(say("Shot one next.")))
    message(client, film["id"], "What next?")
    later = provider.requests[-1]
    assert later.messages[0] == again.messages[0], "the summary is the same message every request after it"
    assert [kept["role"] for kept in later.messages] == ["user", "assistant", "user"] and spoken(later)[0] == "What next?"

    # A conversation the provider still finds too long is not summarized twice
    provider.script(failing("context"), failing("context"))
    provider.script_agent(SUMMARY, reply(say("SUMMARY: shorter.")))
    message(client, film["id"], "Again")
    assert errors_of(moody, film["id"])[-1] == {"message": API_FAILURES["context"]}


def openrouter(studio: SimpleNamespace) -> None:
    """Give the deployment OpenRouter's key and its list of models (`LISTED`), and have the person choose its small model."""
    with_config(studio, openrouter_key="or-test")
    studio.sessions.models = Models(CATALOG.data, studio.sessions.config, fetch=lambda url: LISTED)
    on(studio, MOODY, agent_model="acme/tiny")


def test_a_conversation_that_fills_most_of_a_models_context_is_summarized_where_its_provider_does_not_compact(moody):
    client, provider = moody.client, moody.provider
    openrouter(moody)
    film = new_project(client)
    provider.script(scripted(use("library_list"), usage=Usage(input_tokens=8000, output_tokens=10)), reply(say("Done.")))
    provider.script_agent(SUMMARY, reply(say("SUMMARY: the library was listed.")))
    message(client, film["id"], "List it")
    first, summary, after = provider.requests
    assert first.model.id == "acme/tiny" and not first.compact and not first.thinking, "the model can neither"
    assert summary.system == SUMMARY_SYSTEM and summary.model.id == "acme/tiny"
    assert [kept["role"] for kept in after.messages] == ["user"] and after.messages[0]["parts"][0]["text"].startswith(SUMMARIZED)
    assert (usage_of(moody, film["id"])["loop"], usage_of(moody, film["id"])["model"]) == ("moody", "acme/tiny")


def test_a_turn_on_a_discovered_model_is_charged_at_the_registrys_price_on_the_moody_loop(moody):
    client, provider = moody.client, moody.provider
    moody.sessions.models = with_a_newer_claude(CATALOG.data, moody.sessions.config)
    moody.store.tables["agent_models"]["default"] = {"role": "default", "model": NEWER}
    moody.sessions.forget_model_choices()
    film = new_project(client)
    used = Usage(input_tokens=100_000, output_tokens=20, cache_read_tokens=200_000, cache_write_tokens=50_000)
    provider.script(scripted(say("Read."), usage=used))
    message(client, film["id"], "Hello")
    usage = usage_of(moody, film["id"])
    assert (usage["loop"], usage["model"]) == ("moody", NEWER) and usage["cost_usd"] == pytest.approx(NEWER_USD)


# The deployment's proxy, which holds Moody's key and must never see a person's
PROXY = "https://anthropic-proxy.example.test"


def proxied(studio: SimpleNamespace, monkeypatch: pytest.MonkeyPatch) -> None:
    """Put the deployment behind its proxy, both as its configuration and as a variable it passes to the loop's process."""
    monkeypatch.setenv("ANTHROPIC_BASE_URL", PROXY)
    with_config(studio, anthropic_base_url=PROXY, loop_env=frozenset({"ANTHROPIC_BASE_URL"}))


def test_a_turn_on_either_loop_sends_the_persons_own_key_to_anthropics_own_address_and_marks_its_usage(moody, monkeypatch, capfd):
    client, model, provider = moody.client, moody.model, moody.provider
    proxied(moody, monkeypatch)
    assert bring_key(moody)[0].status_code == 200
    film = new_project(client)

    on(moody, CLAUDE_SDK)
    model.script(reply(say("On your key.")))
    message(client, film["id"], "Hello")
    sent = model.options[-1].env
    assert sent["ANTHROPIC_API_KEY"] == OWN and "ANTHROPIC_BASE_URL" not in sent, "the proxy holds Moody's key, not theirs"
    assert usage_of(moody, film["id"])["own_key"] is True

    on(moody, MOODY)
    provider.script(reply(say("On your key.")))
    message(client, film["id"], "Hello again")
    assert moody.provider_keys == [OWN] and usage_of(moody, film["id"])["own_key"] is True
    claude = moody.sessions.models.default()
    own, deployments = deployed_providers(moody.sessions)(claude, OWN), deployed_providers(moody.sessions)(claude, None)
    assert (own.client.api_key, own.client.base_url.host) == (OWN, FIRST_PARTY_HOST)
    assert (deployments.client.api_key, str(deployments.client.base_url).rstrip("/")) == ("sk-ant-test", PROXY)
    for made in (own, deployments):
        anyio.run(made.aclose)

    log = json.dumps(events(client, film["id"]))
    printed = capfd.readouterr()
    assert OWN not in log and OWN not in printed.out and OWN not in printed.err, "the key is in no event and no log line"


def test_a_turn_on_another_providers_model_runs_on_moodys_key_for_it_while_the_person_keeps_their_own(moody):
    client, provider = moody.client, moody.provider
    bring_key(moody)
    openrouter(moody)
    film = new_project(client)
    provider.script(reply(say("On OpenRouter.")))
    message(client, film["id"], "Hello")
    assert moody.provider_keys == [None] and "own_key" not in usage_of(moody, film["id"])


def test_a_turn_whose_own_key_anthropic_refuses_says_so_and_never_goes_on_with_moodys_key(moody):
    client, model, provider = moody.client, moody.model, moody.provider
    bring_key(moody)
    film = new_project(client)

    on(moody, CLAUDE_SDK)
    model.script(Reply(content=[], error="authentication_failed"))
    message(client, film["id"], "Hello")
    assert errors_of(moody, film["id"])[-1] == {"message": OWN_KEY_REFUSED} and len(model.options) == 1

    on(moody, MOODY)
    provider.script(failing("billing"))
    message(client, film["id"], "Hello again")
    assert errors_of(moody, film["id"])[-1] == {"message": OWN_KEY_REFUSED}
    assert moody.provider_keys == [OWN] and len(provider.requests) == 1, "one request, on their key, and no other"
    assert usage_of(moody, film["id"])["own_key"] is True


def test_a_turn_of_a_person_whose_key_cannot_be_unsealed_runs_on_moodys_key_as_if_none_were_kept(moody, monkeypatch):
    client, model, provider = moody.client, moody.model, moody.provider
    proxied(moody, monkeypatch)
    bring_key(moody)
    with_config(moody, secret_key="a-secret-rotated-since")
    film = new_project(client)

    on(moody, CLAUDE_SDK)
    model.script(reply(say("On Moody's key.")))
    message(client, film["id"], "Hello")
    sent = model.options[-1].env
    assert (sent["ANTHROPIC_API_KEY"], sent["ANTHROPIC_BASE_URL"]) == ("sk-ant-test", PROXY)
    assert "own_key" not in usage_of(moody, film["id"])

    on(moody, MOODY)
    provider.script(reply(say("On Moody's key.")))
    message(client, film["id"], "Hello again")
    assert moody.provider_keys == [None] and "own_key" not in usage_of(moody, film["id"])
    model.script(Reply(content=[], error="authentication_failed"))
    on(moody, CLAUDE_SDK)
    message(client, film["id"], "And again")
    assert errors_of(moody, film["id"])[-1] == {"message": MODEL_REFUSED, "outage": "model"}, "Moody's key is Moody's to fix"


def test_a_long_conversation_is_summarized_once_a_request_reads_the_deployments_bound_and_the_next_carries_the_thread(moody):
    client, provider = moody.client, moody.provider
    with_config(moody, agent_context_tokens=120_000)
    film = new_project(client)
    provider.script(reply(say("Mara is in the library.")))
    message(client, film["id"], "Make a film about Mara")
    assert provider.requests[-1].compact == 120_000, "a provider that compacts on its own side is told the bound"

    # Where the loop summarizes itself, the bound holds below most of the model's context too
    openrouter(moody)
    moody.sessions.config = replace(moody.sessions.config, agent_context_tokens=5_000)
    film = new_project(client)
    provider.script(scripted(use("library_list"), usage=Usage(input_tokens=6_000, output_tokens=10)), reply(say("Listed.")))
    provider.script_agent(SUMMARY, reply(say("SUMMARY: the person wants a film about Mara; the library was listed.")))
    message(client, film["id"], "Make a film about Mara")
    first, summary, after = provider.requests[-3:]
    assert 6_000 < 0.7 * 10_000 and first.compact == 0, "the bound, not the model's context, called for the summary"
    assert summary.system == SUMMARY_SYSTEM and "The person: Make a film about Mara" in summary.messages[0]["parts"][0]["text"]
    assert after.messages[0]["parts"][0]["text"] == SUMMARIZED + "SUMMARY: the person wants a film about Mara; the library was listed."
    assert len(after.messages) == 1 and errors_of(moody, film["id"]) == []


def test_an_agent_that_works_on_without_a_word_is_reminded_to_say_where_it_is_a_few_times_a_turn(moody):
    client, provider = moody.client, moody.provider
    film = new_project(client)
    silent = QUIET_STEPS * (QUIET_REMINDERS + 1) + 1
    provider.script(*[reply(use("library_list")) for _ in range(silent)], reply(say("Done.")))
    message(client, film["id"], "Tidy the library")
    reminded = [index for index, request in enumerate(provider.requests) if QUIET_NOTE in json.dumps(request.messages[-1])]
    assert reminded == [QUIET_STEPS * (n + 1) for n in range(QUIET_REMINDERS)], (
        "after each run of silent steps, at most a few times a turn, in the results that follow the run"
    )

    provider.script(*[reply(say("Looking."), use("library_list")) for _ in range(QUIET_STEPS + 1)], reply(say("Done.")))
    since = len(provider.requests)
    message(client, film["id"], "Again, telling me as you go")
    assert not any(QUIET_NOTE in json.dumps(request.messages[-1]) for request in provider.requests[since:]), (
        "an agent that speaks is not"
    )


def test_work_in_an_engine_the_person_sees_no_picture_of_reminds_the_agent_to_show_it_a_few_times_a_turn(moody, monkeypatch):
    client, provider = moody.client, moody.provider
    film = new_project(client)
    eid = start_engine(moody, film["id"])["id"]
    # What the agent answers to being told at each turn's end that the engine is still open
    OPEN = "FilmCraft stays open while you watch."

    def reminded(since: int) -> list[int]:
        return [index for index, request in enumerate(provider.requests[since:]) if PICTURE_NOTE in json.dumps(request.messages[-1])]

    # Any time inside an engine's calls is due here, and none outside them
    monkeypatch.setitem(DIALS_BY_KEY, "picture_seconds", replace(DIALS_BY_KEY["picture_seconds"], value=1e-9))
    since = len(provider.requests)
    provider.script(*[reply(use("library_list")) for _ in range(2)], reply(say("Listed.")), reply(say(OPEN)))
    message(client, film["id"], "List the library")
    assert reminded(since) == [], "work that is no engine's is not"

    since = len(provider.requests)
    provider.script(*[reply(use("engine_exec", engine_id=eid, command="ls")) for _ in range(PICTURE_REMINDERS + 2)], reply(say("Done.")),
                    reply(say(OPEN)))
    message(client, film["id"], "Cut it")
    assert reminded(since) == [n + 1 for n in range(PICTURE_REMINDERS)], "after the engine's work, at most a few times a turn"

    since = len(provider.requests)
    moody.launcher.answers.append(probe("previews/frame.png", 240_000, PNG))
    provider.script(reply(use("engine_exec", engine_id=eid, command="ls"),
                          use("preview", engine_id=eid, path="previews/frame.png", caption="The cut so far", step=True)),
                    reply(say("Shown.")), reply(say(OPEN)))
    message(client, film["id"], "Show me")
    assert reminded(since) == [], "not once a picture was shown"

    monkeypatch.setitem(DIALS_BY_KEY, "picture_seconds", replace(DIALS_BY_KEY["picture_seconds"], value=3600))
    since = len(provider.requests)
    provider.script(reply(use("engine_exec", engine_id=eid, command="ls")), reply(say("Done.")), reply(say(OPEN)))
    message(client, film["id"], "Again")
    assert reminded(since) == [], "not before its time"


def test_a_call_whose_input_is_not_json_shows_failed_and_the_model_is_told_what_it_wrote(moody):
    client, provider, store = moody.client, moody.provider, moody.store
    film = new_project(client)
    broken = {**use("library_upsert"), "raw": '{"section": "Props", "name": '}
    provider.script(reply(broken), reply(say("Sorry.")))
    message(client, film["id"], "Add a lamp")
    told = answered(provider.requests[-1])[broken["id"]]
    assert told["is_error"] and "not a JSON object" in text_of(told) and '{"section": "Props", "name": ' in text_of(told)
    assert [e["kind"] for e in events(client, film["id"])["events"]] == ["user_message", "tool_start", "tool_end", "text", "usage", "turn_end"]
    assert [ok for _, _, ok in tools_shown(client, film["id"])] == [False]
    assert not [row for row in store.tables["assets"].values() if row["project_id"] == film["id"]], "it did not run"


def test_a_turns_cost_line_names_the_loop_and_the_model_and_prices_every_kind_of_token_at_the_models_prices(moody):
    client, provider = moody.client, moody.provider
    film = new_project(client)
    provider.script(scripted(say("Priced."), usage=Usage(input_tokens=1000, output_tokens=500, cache_read_tokens=2000, cache_write_tokens=100)))
    message(client, film["id"], "What does it cost?")
    line = usage_of(moody, film["id"])
    price = default_price()
    expected = (1000 * price["input"] + 500 * price["output"] + 2000 * price["cache_read"] + 100 * price["cache_write"]) / 1_000_000
    assert line == {"input_tokens": 3100, "uncached_tokens": 1000, "cache_read_tokens": 2000, "cache_write_tokens": 100,
                    "output_tokens": 500, "cost_usd": round(expected, 4), "seconds": line["seconds"], **waited(line), "agents": 0,
                    "loop": "moody", "model": "claude-opus-5-6", "credits": round(expected * 1.2 / 0.01, 3)}

    # The provider's own figure is the cost where it gives one, and a reply its provider's fallback wrote is that model's
    def answered_by_another(request: Request) -> Any:
        return scripted(say("Haiku here."), usage=Usage(input_tokens=1000, output_tokens=1000))

    provider.script(answered_by_another)
    real_stream = provider.stream

    async def written_by_haiku(request: Request) -> Any:
        async for step in real_stream(request):
            if isinstance(step, Ended):
                step = Ended({**step.message, "model": "claude-haiku-5-5"}, step.stop, step.usage)
            yield step

    provider.stream = written_by_haiku
    message(client, film["id"], "And now?")
    haiku = next(one["price"] for one in CATALOG.data["agent"]["models"] if one["id"] == "claude-haiku-5-5")
    line = usage_of(moody, film["id"])
    assert line["model"] == "claude-haiku-5-5" and line["cost_usd"] == round((1000 * haiku["input"] + 1000 * haiku["output"]) / 1_000_000, 4)
    provider.stream = real_stream
    provider.script(scripted(say("Billed."), usage=Usage(input_tokens=10, output_tokens=10, cost_usd=0.25)))
    message(client, film["id"], "And billed?")
    assert usage_of(moody, film["id"])["cost_usd"] == 0.25


def test_switching_the_persons_loop_between_turns_begins_a_new_session_told_what_was_said_both_ways(moody):
    client, provider, model, store = moody.client, moody.provider, moody.model, moody.store
    film = new_project(client)
    sessions: list[str] = []

    def session() -> str:
        sessions.append(store.tables["projects"][film["id"]]["agent_session"])
        return sessions[-1]

    on(moody, CLAUDE_SDK)
    model.script(reply(say("A film about Mara.")))
    message(client, film["id"], "Make a film about Mara")
    session()
    on(moody, MOODY)
    provider.script(reply(say("Shot one next.")))
    message(client, film["id"], "What next?")
    assert session() != sessions[0] and len(provider.requests[-1].messages) == 1, "a new session, not the SDK's"
    words, state = spoken(provider.requests[-1])
    assert words == "What next?" and "The person: Make a film about Mara\nYou: A film about Mara." in state

    on(moody, CLAUDE_SDK)
    model.script(reply(say("Back on Claude Code.")))
    message(client, film["id"], "And now?")
    assert session() not in sessions[:2] and (model.options[-1].session_id, model.options[-1].resume) == (sessions[-1], None)
    words, state = said(model.requests[-1])
    assert words == "And now?" and "The person: What next?\nYou: Shot one next." in state, "the SDK's loop is told what the Moody loop said"

    on(moody, MOODY)
    provider.script(reply(say("And back again.")))
    message(client, film["id"], "Once more")
    assert session() not in sessions[:3] and "You: Back on Claude Code." in spoken(provider.requests[-1])[1]
    provider.script(reply(say("Same session.")))
    message(client, film["id"], "Still here?")
    assert session() == sessions[-2] and "What was said in this project before" not in spoken(provider.requests[-1])[1], (
        "staying on a loop resumes its session")


def test_a_picture_a_tool_hands_over_reaches_the_model_as_a_picture_and_one_that_reads_none_is_told_it_was_left_out(moody):
    client, provider, agent = moody.client, moody.provider, moody.agent
    film = new_project(client)
    picture = b"\xff\xd8not-much-of-a-jpeg"

    def looked(turn: Any, section: str | None = None) -> Result:
        return Result([Agent.picture_block(picture), {"type": "text", "text": "The library's one picture."}], "Looked")

    agent.tool_library_list = looked
    listing = use("library_list")
    provider.script(reply(listing), reply(say("Seen.")))
    message(client, film["id"], "Look")
    told = answered(provider.requests[-1])[listing["id"]]
    assert told["content"] == [{"type": "image", "media_type": "image/jpeg", "data": base64.b64encode(picture).decode()},
                               {"type": "text", "text": "The library's one picture."}]

    openrouter(moody)
    listing = use("library_list")
    provider.script(reply(listing), reply(say("Seen.")))
    message(client, film["id"], "Look again")
    told = answered(provider.requests[-1])[listing["id"]]
    assert told["content"] == [{"type": "text", "text": NO_PICTURES}, {"type": "text", "text": "The library's one picture."}]
    kept = transcript(moody, film["id"])
    assert any(piece["type"] == "image" for entry in kept for part in entry.get("parts", []) if part["type"] == "tool_result"
               for piece in part["content"]), "the conversation keeps the picture for a model that reads one"


@looks
def test_the_pictures_a_message_attaches_reach_the_model_as_pictures_and_one_that_reads_none_gets_the_list_and_a_note(moody, media):
    client, provider = moody.client, moody.provider
    film = new_project(client)
    board, notes = attached(client, film["id"], [("Board.png", media[".png"], "image/png"), ("Notes.txt", b"notes", "text/plain")])
    send = {"text": "Here", "attachments": [board["id"], notes["id"]]}
    provider.script(reply(say("Seen.")))
    assert client.post(f"/v1/projects/{film['id']}/messages", headers=auth("alice-token"), json=send).status_code == 202
    opening = provider.requests[-1].messages[-1]
    assert [part["type"] for part in opening["parts"]] == ["text", "text", "image", "text"]
    listed, label, picture, state = opening["parts"]
    assert "- @board: Board.png (an image, " in listed["text"] and "Its picture follows." in listed["text"]
    assert "- @notes: Notes.txt (a text file, " in listed["text"] and "Its text follows." in listed["text"]
    assert '<attached_text file="@notes: Notes.txt">\nnotes\n</attached_text>' in listed["text"], "on this loop too"
    assert label["text"] == "@board: Board.png" and picture["media_type"] == "image/jpeg"
    assert jpeg_size(base64.b64decode(picture["data"])) == (1280, 720) and state["text"].startswith("<project_state>")
    assert transcript(moody, film["id"])[0]["parts"][2]["type"] == "image", "the conversation keeps the picture"

    openrouter(moody)
    provider.script(reply(say("Listed.")))
    assert client.post(f"/v1/projects/{film['id']}/messages", headers=auth("alice-token"), json=send).status_code == 202
    told = provider.requests[-1].messages[-1]["parts"]
    assert [part["type"] for part in told] == ["text"] * 4 and told[2]["text"] == NO_PICTURES, (
        "a model that reads no pictures is sent the list, and a note where the picture was")
    assert "@board: Board.png" in told[0]["text"] and told[1]["text"] == "@board: Board.png"


@looks
def test_files_queued_while_the_agent_works_follow_the_results_as_pictures_and_a_model_that_reads_none_gets_a_note(moody, media):
    client, provider = moody.client, moody.provider
    film = new_project(client)
    (board,) = attached(client, film["id"], [("Board.png", media[".png"], "image/png")])
    upsert = use("library_upsert", section="Characters", name="Mara")
    queue_on(moody, film["id"], "library", "Like this", attachments=[board["id"]])
    provider.script(reply(say("Saving Mara."), upsert), reply(say("Like the board.")))
    message(client, film["id"], "Make a film about Mara")
    back = provider.requests[-1].messages[-1]["parts"]
    assert [part["type"] for part in back] == ["tool_result", "text", "text", "image"] and back[0]["id"] == upsert["id"], (
        "after the call's result: the words and the listing, then the picture after the line that names it")
    assert back[1]["text"].startswith("Like this\n\nThe person attached 1 file to this message") and "- @board: Board.png" in back[1]["text"]
    assert back[2]["text"] == "@board: Board.png" and jpeg_size(base64.b64decode(back[3]["data"])) == (1280, 720)
    log = events(client, film["id"])["events"]
    queued = next(e for e in log if e["data"].get("queued"))
    assert queued["data"]["attachments"] == [board["id"]] and {"event_id": queued["id"]} in [e["data"] for e in log if e["kind"] == "message_read"]

    openrouter(moody)
    again = use("library_upsert", section="Characters", name="Mara")
    queue_on(moody, film["id"], "library", "And again", attachments=[board["id"]])
    provider.script(reply(say("Saving Mara again."), again), reply(say("Listed.")))
    message(client, film["id"], "Once more")
    told = provider.requests[-1].messages[-1]["parts"]
    assert [part["type"] for part in told] == ["tool_result", "text", "text", "text"]
    assert "- @board: Board.png" in told[1]["text"] and [part["text"] for part in told[2:]] == ["@board: Board.png", NO_PICTURES], (
        "a model that reads no pictures is sent the listing, and a note where the picture was")
    assert any(part["type"] == "image" for entry in transcript(moody, film["id"])[-3:] for part in entry["parts"]), (
        "while the conversation keeps the picture for a model that reads one")


def test_a_reply_whose_results_were_never_kept_is_answered_when_its_conversation_is_read_back(moody):
    client, provider, store = moody.client, moody.provider, moody.store
    film = new_project(client)
    session = "a-session-whose-worker-died"
    store.tables["projects"][film["id"]]["agent_session"] = session
    lost = {"type": "tool_call", "id": "call_lost", "name": "library_list", "arguments": {}}
    entries = [
        {"id": "user_1", "role": "user", "parts": [{"type": "text", "text": "List the library"}]},
        {"id": "msg_lost", "role": "assistant", "parts": [lost], "model": "claude-fable-5-2"},
    ]
    key = {"project_key": PROJECT_KEY, "session_id": session, "subpath": ""}
    anyio.run(Transcript(store, film["id"]).append, key, [{**entry, "uuid": entry["id"], "type": entry["role"]} for entry in entries])
    provider.script(reply(say("Picking up where we were.")))
    message(client, film["id"], "Hello again")
    request = provider.requests[-1]
    assert [kept["id"] for kept in request.messages[:2]] == ["user_1", "msg_lost"], "the session is resumed"
    repaired = request.messages[2]
    assert repaired["role"] == "user" and repaired["parts"] == [
        {"type": "tool_result", "id": "call_lost", "content": [{"type": "text", "text": UNFINISHED}], "is_error": True}]
    assert spoken(request)[0] == "Hello again" and "What was said in this project before" not in spoken(request)[1]
    assert [entry["type"] for entry in transcript(moody, film["id"])] == ["user", "assistant", "user", "user", "assistant"], (
        "the answer is kept, so every later request finds the conversation as this one sent it")


def test_a_reply_cut_off_is_told_to_go_on_a_paused_one_is_sent_again_and_a_refused_one_ends_the_turn(moody):
    client, provider = moody.client, moody.provider
    film = new_project(client)
    provider.script(reply(say("Cut sh"), stop="max_tokens"), reply(say("Searching."), stop="pause_turn"),
                    reply(say("I can't help with that."), stop="refusal"))
    message(client, film["id"], "Something")
    cut, paused, refused = provider.requests
    assert paused.messages[-1]["parts"] == [{"type": "text", "text": CUT_OFF}]
    assert refused.messages[-1]["role"] == "assistant" and refused.messages[-1]["parts"] == [{"type": "text", "text": "Searching."}]
    assert errors_of(moody, film["id"]) == [{"message": "The model declined to go on with this. Try asking another way."}]
    assert kinds(client, film["id"])[-3:] == ["error", "usage", "turn_end"]


def test_the_unreal_projects_a_moody_session_was_told_of_are_read_from_its_results_as_from_the_sdks():
    call = {"type": "tool_call", "id": "call_1", "name": "unreal_projects", "arguments": {"engine_id": "e"}}
    other = {"type": "tool_call", "id": "call_2", "name": "library_list", "arguments": {}}
    found = '{"projects": [{"path": "game/Game.uproject"}]}'
    history = [
        {"id": "u1", "role": "user", "parts": [{"type": "text", "text": "Hi"}]},
        {"id": "a1", "role": "assistant", "parts": [call, other]},
        {"id": "u2", "role": "user", "parts": [
            {"type": "tool_result", "id": "call_1", "content": [{"type": "text", "text": found}], "is_error": False},
            {"type": "tool_result", "id": "call_2", "content": [{"type": "text", "text": '{"projects": [{"path": "not/It.uproject"}]}'}],
             "is_error": False},
        ]},
    ]
    assert reported_unreal(shaped(history)) == {"game/Game.uproject"}, "a call by Moody's own name is read as the SDK's prefixed one"


# A turn on the person's own ChatGPT plan (`test_api.py`'s `FakeChatGPT` for OpenAI's side of the sign-in)
PLAN_MODEL = "chatgpt:gpt-5.5"


def on_plan(studio: SimpleNamespace) -> None:
    """Put Alice's address on the team, connect her ChatGPT plan, and have her turns run on one of its models."""
    with_config(studio, team_emails=frozenset({ALICE.email}))
    studio.chatgpt = studio.sessions.chatgpt = FakeChatGPT()
    assert connect_plan(studio).status_code == 200
    assert choose(studio, PLAN_MODEL).status_code == 200


def test_a_turn_on_the_persons_plan_is_asked_on_their_own_account_and_charged_no_credits(moody):
    client, provider, store = moody.client, moody.provider, moody.store
    on_plan(moody)
    store.profiles[ALICE.id]["credits"] = 0
    film = new_project(client)
    provider.script(reply(say("On your plan.")))
    assert message(client, film["id"], "Hello").status_code == 202, "taken at a balance of nothing"
    assert [request.model.id for request in provider.requests] == [PLAN_MODEL]
    assert moody.provider_keys == [None] and moody.provider_accounts == [ALICE.id]
    line = usage_of(moody, film["id"])
    assert line["own_key"] is True and line["model"] == PLAN_MODEL and "credits" not in line
    assert not turn_charges(moody) and store.profiles[ALICE.id]["credits"] == 0


def test_the_plans_provider_asks_for_the_accounts_own_token_and_says_what_failed_in_the_loops_kinds(moody):
    on_plan(moody)
    model = moody.sessions.plan_models(ALICE.id)[PLAN_MODEL]
    made = deployed_providers(moody.sessions)(model, None, ALICE.id)
    assert isinstance(made, ChatGPTProvider)
    anyio.run(made.aclose)
    with pytest.raises(ValueError):
        deployed_providers(moody.sessions)(model, None)
    stored = json.loads(unseal(SECRET, moody.store.tables["chatgpt_connections"][ALICE.id]["credentials_encrypted"], CHATGPT_TOKENS))
    assert plan_token(moody.sessions, ALICE.id)() == stored["access"]
    with pytest.raises(ProviderError) as unconnected:
        plan_token(moody.sessions, BOB.id)()
    assert unconnected.value.kind == "auth", "an account with no plan of its own never borrows another's"
    expires = datetime.fromisoformat(moody.store.tables["chatgpt_connections"][ALICE.id]["access_expires_at"]).timestamp()
    moody.sessions.chatgpt_clock = lambda: expires - 60
    moody.chatgpt.reachable = False
    with pytest.raises(ProviderError) as unreachable:
        plan_token(moody.sessions, ALICE.id)()
    assert unreachable.value.kind == "network" and stored["access"] not in str(unreachable.value)
    moody.chatgpt.reachable = True
    moody.chatgpt.live.clear()
    with pytest.raises(ProviderError) as dead:
        plan_token(moody.sessions, ALICE.id)()
    assert dead.value.kind == "auth" and stored["refresh"] not in str(dead.value)


def test_a_plan_turn_openai_refuses_or_limits_says_so_and_never_goes_on_with_moodys_key(moody):
    client, provider = moody.client, moody.provider
    on_plan(moody)
    with_config(moody, agent_fallback_model="claude-sonnet-5-6")
    film = new_project(client)
    provider.script(failing("auth"))
    message(client, film["id"], "Hello")
    assert errors_of(moody, film["id"])[-1] == {"message": PLAN_REFUSED}
    provider.script(failing("billing"))
    message(client, film["id"], "Hello again")
    assert errors_of(moody, film["id"])[-1] == PLAN_LIMITED and PLAN_LIMITED["limit"] == "chatgpt_plan"
    assert [request.model.id for request in provider.requests] == [PLAN_MODEL] * 2, "neither is tried again"

    provider.script(*[failing("overloaded", retry_after=0)] * 3)
    message(client, film["id"], "Once more")
    assert [request.model.id for request in provider.requests[2:]] == [PLAN_MODEL] * 3, "no fallback on Moody's key"
    assert errors_of(moody, film["id"])[-1] == {"message": API_FAILURES["overloaded"]}
    assert usage_of(moody, film["id"])["own_key"] is True and not turn_charges(moody)


def test_a_conversations_cache_key_holds_across_its_requests_and_turns_and_each_helper_has_its_own(moody):
    client, provider = moody.client, moody.provider
    film, other = new_project(client), new_project(client)
    provider.script(reply(use("library_list")), reply(use("Agent", subagent_type="research", description="look", prompt="look")),
                    reply(say("Done.")))
    provider.script_agent(RESEARCH, reply(use("library_list")), reply(say("Found.")))
    message(client, film["id"], "Look it up")
    provider.script(reply(say("Still.")))
    message(client, film["id"], "And now?")
    provider.script(reply(say("Hello.")))
    message(client, other["id"], "Hi")
    mains = [request.cache_key for request in provider.requests if RESEARCH not in request.system]
    helpers = {request.cache_key for request in provider.requests if RESEARCH in request.system}
    assert len(set(mains[:-1])) == 1 and mains[-1] != mains[0], "one key a conversation"
    assert len(helpers) == 1 and not helpers & set(mains) and "" not in mains
    assert film["id"] not in mains[0] and len(mains[0]) == 32


def test_a_guide_the_conversation_still_holds_is_not_given_again_and_another_page_of_it_is(moody):
    client, provider = moody.client, moody.provider
    film = new_project(client)
    first = [use("skill", skill="filmcraft"), use("read", file_path="/skills/filmcraft/references/color.md")]
    again = [use("skill", skill="filmcraft"), use("read", file_path="references/color.md")]
    other = use("read", file_path="references/color.md", offset=2)
    provider.script(reply(*first), reply(*again, other), reply(say("Done.")))
    message(client, film["id"], "Grade the film")
    results = answered(provider.requests[2])
    assert [text_of(results[call["id"]]) for call in again] == [
        GUIDE_OPEN.format(name="filmcraft"), GUIDE_OPEN.format(name="references/color.md")]
    assert text_of(results[other["id"]]) != GUIDE_OPEN.format(name="references/color.md"), "another page is not a reopening"
    later = use("skill", skill="filmcraft")
    provider.script(reply(later), reply(say("Done.")))
    message(client, film["id"], "Again")
    assert text_of(answered(provider.requests[-1])[later["id"]]) == GUIDE_OPEN.format(name="filmcraft"), "nor on a later turn"


def test_a_guide_is_given_again_where_the_conversation_no_longer_holds_it() -> None:
    said = "The guide."
    call = {"id": "m-1", "role": "assistant", "parts": [{"type": "tool_call", "id": "c", "name": "Skill", "arguments": {"skill": "a"}}]}
    answer = {"id": "m-2", "role": "user", "parts": [
        {"type": "tool_result", "id": "c", "content": [{"type": "text", "text": said}], "is_error": False}]}
    compacted = {"id": "m-3", "role": "assistant", "parts": [{"type": "provider", "provider": "anthropic", "model": "m",
                                                             "data": {"type": "compaction"}}]}
    same = lambda given: given.get("skill") == "a"
    assert still_open([call, answer], said, "Skill", same)
    assert not still_open([], said, "Skill", same), "a helper's own conversation, or a summary's"
    assert not still_open([call, answer, compacted], said, "Skill", same)
    assert not still_open([call, answer], said + " More.", "Skill", same), "a guide that changed"
    assert not still_open([call, answer], said, "Skill", lambda given: False)


def test_tools_loaded_before_a_summary_stay_loaded_in_their_order_on_the_turns_after(moody):
    client, provider = moody.client, moody.provider
    openrouter(moody)
    film = new_project(client)
    provider.script(reply(use("ToolSearch", query="select:media_edit")),
                    scripted(use("ToolSearch", query="select:audio_stems"), usage=Usage(input_tokens=8000, output_tokens=10)),
                    reply(say("Done.")))
    provider.script_agent(SUMMARY, reply(say("SUMMARY: two tools were loaded.")))
    message(client, film["id"], "Load them")
    last = provider.requests[-1]
    assert last.messages[0]["parts"][0]["text"].startswith(SUMMARIZED) and len(last.messages) == 1
    provider.script(reply(say("Still here.")))
    message(client, film["id"], "And now?")
    resumed = provider.requests[-1]

    def loaded(request: Request) -> list[str]:
        return [tool.name for tool in sorted(request.tools, key=lambda tool: (tool.late, tool.name)) if tool.late]

    assert loaded(last) == loaded(resumed) == ["media_edit", "audio_stems"]


def test_a_refusal_of_moodys_own_accounts_is_logged_once_told_plainly_and_shown_to_the_operator_until_it_works_again(
    moody, caplog
):
    client, provider = moody.client, moody.provider
    outage._said.clear()
    film = new_project(client)

    def overview() -> list[dict[str, Any]]:
        return Reports(moody.sessions.store, CATALOG).overview(7)["outages"]

    calls = [use("generate_image", prompt="a red kite"), use("generate_image", prompt="a blue kite")]
    moody.fal.failures = [fal_queue.rejected(403, None, "submit"), fal_queue.rejected(403, None, "submit")]

    def charged_for_work() -> list[dict[str, Any]]:
        return [row for row in moody.store.tables.get("credit_ledger", {}).values() if not (row["reference"] or "").startswith("turn:")]

    before = charged_for_work()
    provider.script(*[reply(call) for call in calls], reply(say("It cannot be made now.")))
    with caplog.at_level("ERROR", logger="moody.outage"):
        message(client, film["id"], "A kite, please")
        provider.script(failing("auth"))
        message(client, film["id"], "Hello?")
    told = text_of(answered(provider.requests[1])[calls[0]["id"]])
    assert fal_queue.REFUSED in told and "fal" not in fal_queue.REFUSED.split()
    assert errors_of(moody, film["id"])[-1] == {"message": MODEL_REFUSED, "outage": "model"}
    lines = [record.getMessage() for record in caplog.records if record.name == "moody.outage"]
    assert [line.split(" refused")[0] for line in lines] == ["MOODY OUTAGE: fal", "MOODY OUTAGE: the agent's model"], "paced"
    assert all("kite" not in line and film["id"] not in line for line in lines)
    assert [(found["service"], found["refusals"]) for found in overview()] == [("generation", 2), ("model", 1)]
    assert charged_for_work() == before, "a refused request costs nothing"

    moody.fal.failures = []
    provider.script(reply(use("generate_image", prompt="a green kite")), reply(say("Made.")))
    message(client, film["id"], "Again")
    assert overview() == []
