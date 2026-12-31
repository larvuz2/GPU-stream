# This Source Code Form is subject to the terms of the Mozilla Public
# License, v. 2.0. If a copy of the MPL was not distributed with this
# file, You can obtain one at https://mozilla.org/MPL/2.0/.
"""The agent's turns on the real loop, with only the model scripted.

Every turn here runs the Claude Agent SDK as it ships: its client, the
`claude` program it bundles as a child process, the in-process server Moody's
tools are served from, the loop's own hooks and permission callback, and its
session store over the in-memory database of `test_api.py`. The one stand-in
is the Anthropic API (`scripted_api.py`), which the program is pointed at.
So what is held here is what `test_api.py` cannot hold with its stand-in for
the whole SDK: that the real program does with Moody's configuration what the
agent counts on.

- Moody's tools run, and the program's own file and shell tools are not
  offered to the model at all.
- The program's process has the Anthropic key and the turn's directories in
  its environment and nothing else of the process that started it.
- A subagent's steps reach the conversation, each marked as its own.
- A session resumes in a process that has nothing of the first but the
  database's rows.
- A question ends the turn and leaves no process behind.
- A step the person approves waits for their answer, and for no longer than
  configured.
- A step that spends runs without asking.
- Stopping a turn interrupts the program while it is answering.
- A skill is loaded when it is opened, with its reference file, and nothing
  else of the machine can be read.
- A deploy that changes the prompt or a tool reaches the next turn of a
  session that began before it.
- The pictures a tool hands over reach the model as pictures, a result of
  several megabytes of them included, and the turn goes on.
- A turn stops at its person's own limit of steps or of spending, and says
  which. The program is told no money: the turn holds the cap itself, and
  past it asks the model nothing more, whether the step's calls ran, failed,
  or were refused, a message sent in that step starting the next turn; a
  resumed turn's cap counts only what it spends itself.
- A project that was asked its kind begins its first turn knowing it.
- A message the person sends while the turn works reaches the model in the
  same turn: after the results of the call in flight, or at once, cutting
  that call short, by the priority the loop hands the program with it; one
  sent once the turn has answered starts the next turn.
- A long session is summarized by the program once a request reads near the
  configured bound, and the next turn resumes from the summary.
- An agent that works on without a word is reminded, by the hook after a
  tool, to say where it is.

The tests are skipped, with the reason, where the bundled program is not
there or does not start (an install of the SDK for another platform). Run as
a program, this file is one turn of the test that resumes a session in a
fresh process.
"""

from __future__ import annotations

import base64
import json
import os
import pickle
import re
import subprocess
import sys
import threading
import time
from pathlib import Path
from types import SimpleNamespace
from typing import Any

import anyio
import pytest
from fastapi.testclient import TestClient

from agent import SPECS, Agent
from agent_tools import OFFERED_NAMES
from api import create_app
from controls import CORE_TOOLS, DIALS_BY_KEY
from definitions import (
    agents_directory,
    operators,
    read_agents,
    read_skills,
    skills_directory,
)
from loop import PREFIX, LoopClient, bundled_cli, sdk_loop
from scripted_api import ScriptedAPI, system_text
from scripted_loop import Reply
from service import Sessions
from proving import PLUGIN_NOTE
import toolbox
from turn import ACT_NOTE, ANSWER_FIRST, CALLS_AT_ONCE, CREDITS_STOPPED, GUIDE_OPEN, LOWERED_EFFORT, MODEL_REFUSED, QUIET_NOTE
from test_models import NEWER, NEWER_USD, with_a_newer_claude
from test_own_loop_chain import CAST, PICTURE, SlowFal, face, of, story_card, style
from test_api import (
    all_at_once,
    ALICE,
    CATALOG,
    FakeFal,
    FakeGitHub,
    FakeLauncher,
    FakeStore,
    InlineJobs,
    answering,
    auth,
    config,
    events,
    jpeg_size,
    kinds,
    looks,
    message,
    new_project,
    queue_on,
    reply,
    say,
    start_engine,
    tools_shown,
    use,
    with_config,
    write_definitions,
)

# How many silent steps the agent takes before it is reminded, as shipped
QUIET_STEPS = DIALS_BY_KEY["quiet_steps"].value
# What a request's system prompt contains, by whose it is
AGENT, RESEARCH, OPERATOR = (
    "You are the Moody agent",
    "RESEARCH-PROMPT",
    "OPERATOR-PROMPT",
)
# The program's own tools the agent keeps, as the Messages API is given them
KEPT = ["Agent", "Read", "Skill", "WebFetch", "WebSearch"]


def program() -> str | None:
    """Why the loop's program cannot run here, or nothing where it can."""
    try:
        path = bundled_cli()
        ran = subprocess.run(
            [path, "--version"],
            env={"PATH": os.defpath, "HOME": "/nonexistent"},
            capture_output=True,
            text=True,
            timeout=60,
        )
    except (RuntimeError, OSError, subprocess.TimeoutExpired) as error:
        return f"the Claude Agent SDK's bundled program does not start here: {error}"
    return (
        None
        if ran.returncode == 0
        else f"the Claude Agent SDK's bundled program exits with {ran.returncode}: {ran.stderr[:200]}"
    )


UNRUNNABLE = program()
pytestmark = [
    pytest.mark.skipif(UNRUNNABLE is not None, reason=UNRUNNABLE or ""),
    # pytest resets the filter `loop` installs for the warning its module explains
    pytest.mark.filterwarnings("ignore::claude_agent_sdk.CanUseToolShadowedWarning"),
]


def backend(
    folder: Path,
    api_url: str,
    store: FakeStore | None = None,
    loop_root: Path | None = None,
    key: str = "sk-ant-scripted",
    model: str = "",
    definitions: tuple[Path, Path] | None = None,
) -> SimpleNamespace:
    """The Studio's backend on the real loop: the stand-ins of `test_api.py` for everything but the SDK.

    `api_url` is where the loop's program reaches the Messages API, empty for
    Anthropic's own, which `key` is then a real key for (`trial.py`). `model`
    is the agent's model, the deployment's default where it is left empty.
    `definitions` are the folders of the skills and of the subagents to run
    with, in place of the few this suite writes for itself.
    """
    skills_folder, agents_folder = definitions or write_definitions(folder)
    store, launcher, jobs, github, fal = (
        store or FakeStore(),
        FakeLauncher(),
        InlineJobs(),
        FakeGitHub(),
        FakeFal(),
    )
    settings = config(
        anthropic_key=key,
        anthropic_base_url=api_url,
        fal_key="fal-test",
        loop_root=str(loop_root or folder / "loop"),
        approval_seconds=20,
        turn_budget_usd=5.0,
        turn_limit=30,
        agent_model=model,
    )
    sessions = Sessions(settings, CATALOG, store, launcher, jobs, github)
    jobs.sessions = sessions
    skills, agents = read_skills(skills_folder), read_agents(agents_folder)
    derived = operators(agents_folder, CATALOG, skills)
    agent = Agent(sessions, sdk_loop, fal, skills, agents, derived)
    agent.heartbeat_seconds = 0.2
    agent.approval_poll_seconds = 0.05
    # The tools' own tests make videos straight away; the take that comes first has tests of its own (`test_takes.py`)
    agent.takes_first = agent.takes_in_full = False
    jobs.agent = agent
    app = create_app(sessions, settings, CATALOG, skills, agents, derived)
    return SimpleNamespace(
        app=app,
        sessions=sessions,
        store=store,
        launcher=launcher,
        jobs=jobs,
        github=github,
        fal=fal,
        agent=agent,
        tmp=folder,
    )


@pytest.fixture
def studio(tmp_path: Path) -> SimpleNamespace:
    """The backend with the real loop, and the scripted API its program asks."""
    api = ScriptedAPI()
    made = backend(tmp_path, api.url)
    with TestClient(made.app) as client:
        made.client, made.model = client, api
        yield made
    api.close()
    assert not api.ran_dry, "a turn asked the model for more than the test scripted"
    assert api.others == [], "the program asked the API for something beside messages"
    assert not children(), "a turn left a process behind"


def children() -> list[int]:
    """The processes this one has started that are still running: the loop's program, while a turn runs."""
    found = []
    for entry in os.listdir("/proc"):
        if not entry.isdigit():
            continue
        try:
            fields = Path(f"/proc/{entry}/stat").read_text().rsplit(")", 1)[1].split()
        except (OSError, IndexError):
            continue
        if int(fields[1]) == os.getpid() and fields[0] != "Z":
            found.append(int(entry))
    return found


def environment(pid: int) -> dict[str, str]:
    """The environment a process was started with."""
    raw = Path(f"/proc/{pid}/environ").read_bytes().split(b"\0")
    return dict(item.decode().split("=", 1) for item in raw if item)


def results(body: dict[str, Any]) -> dict[str, dict[str, Any]]:
    """The tool results the newest user message of a request carries, by call, each with its text as one string."""
    user = next(
        m
        for m in reversed(body["messages"])
        if m["role"] == "user" and isinstance(m["content"], list)
    )
    found = {}
    for block in user["content"]:
        if block["type"] == "tool_result":
            content = block["content"]
            text = (
                content
                if isinstance(content, str)
                else "".join(part.get("text", "") for part in content)
            )
            found[block["tool_use_id"]] = {**block, "text": text}
    return found


def spoken(body: dict[str, Any]) -> str:
    """Everything a request's conversation says, as one text."""
    return json.dumps(body["messages"])


def messages(body: dict[str, Any]) -> list[str]:
    """What the person said in a request's conversation, in order: the text each turn's project state follows.

    The program puts a turn's message after the results the turn before left
    unanswered, in one message, so an answer to a question directly follows
    the question's own result.
    """
    found = []
    for entry in body["messages"]:
        blocks = (
            entry["content"]
            if entry["role"] == "user" and isinstance(entry["content"], list)
            else []
        )
        for before, after in zip(blocks, blocks[1:]):
            if (
                before["type"] == "text"
                and after["type"] == "text"
                and after["text"].startswith("<project_state>")
            ):
                found.append(before["text"])
    return found


def test_a_turn_runs_moodys_tools_and_the_model_is_offered_none_of_the_programs_file_or_shell_tools(
    studio, monkeypatch
):
    all_at_once(studio)
    client, model = studio.client, studio.model
    monkeypatch.setenv("SUPABASE_SECRET_KEY", "sb_secret_never")
    monkeypatch.setenv("MOODY_SECRET_KEY", "seals-never")
    film = new_project(client)
    private = studio.tmp / "private.txt"
    private.write_text("NEVER-ATTACHED-7391")
    upsert = use(
        "library_upsert",
        section="Characters",
        name="Mara",
        tag="@mara",
        description="A lighthouse keeper",
    )
    plan = use(
        "update_plan", items=[{"id": "bible", "title": "Bible", "status": "active"}]
    )
    seen: dict[str, Any] = {}

    def after_the_tools(body: dict[str, Any]) -> Reply:
        (child,) = children()
        seen.update(
            environment=environment(child),
            command=Path(f"/proc/{child}/cmdline")
            .read_bytes()
            .split(b"\0")[0]
            .decode(),
        )
        return reply(say("Mara is in the library."))

    model.script(
        AGENT,
        reply(
            {"type": "thinking", "thinking": "Start with the bible.", "signature": ""},
            say("Setting up the library."),
            upsert,
            plan,
        ),
        after_the_tools,
    )
    assert (
        message(
            client, film["id"], f"Make a film about Mara. See @{private} and /compact"
        ).status_code
        == 202
    )

    log = events(client, film["id"])
    assert log["running"] is False
    assert [e["kind"] for e in log["events"]] == [
        "user_message",
        "thinking",
        "text",
        "tool_start",
        "library",
        "tool_end",
        "tool_start",
        "plan",
        "tool_end",
        "text",
        "usage",
        "turn_end",
    ]
    assert [(title, ok) for title, _, ok in tools_shown(client, film["id"])] == [
        ("Saving @mara to the library", True),
        ("Updating the plan", True),
    ]
    library = client.get(
        f"/v1/projects/{film['id']}/library", headers=auth("alice-token")
    ).json()
    assert [asset["tag"] for asset in library["assets"]] == ["@mara"]
    usage = next(e["data"] for e in log["events"] if e["kind"] == "usage")
    assert (
        usage["input_tokens"] == 200
        and usage["uncached_tokens"] == 200
        and usage["cache_read_tokens"] == usage["cache_write_tokens"] == 0
        and usage["output_tokens"] == 40
        and usage["cost_usd"] > 0
        and usage["agents"] == 0
    )

    first, second = model.asked(AGENT)
    offered = [tool["name"] for tool in first["tools"]]
    assert offered == [*KEPT, *sorted(f"{PREFIX}{name}" for name in OFFERED_NAMES if name not in ("ads", "brand_kit"))], (
        "Moody's tools but those the deployment is not configured for, and of the program's own only these"
    )
    assert not {"Bash", "Write", "Edit", "Glob", "Grep", "NotebookEdit"} & set(offered)
    assert first["model"] == "claude-opus-5-6" and first["thinking"] == {
        "type": "adaptive",
        "display": "summarized",
    }
    assert first["output_config"] == {"effort": "high"} and first["stream"] is True
    served = {tool["name"]: tool for tool in first["tools"]}
    assert (
        "Start an engine for this project"
        in served[f"{PREFIX}engine_start"]["description"]
    )
    assert served[f"{PREFIX}engine_start"]["input_schema"]["required"] == ["app"], "no tier named starts the app's default"
    words, state = first["messages"][0]["content"]
    assert words["text"] == f"Make a film about Mara. See @{private} and /compact", (
        "the person's words are sent as they wrote them"
    )
    assert state["text"].startswith(
        "<project_state>\nThe project's state at the start of this turn:"
    )
    assert "NEVER-ATTACHED-7391" not in spoken(first) + spoken(second), (
        "a path in a message is not a file the program attaches"
    )
    assert "Moody agent" in system_text(
        first
    ) and "FILMCRAFT-SKILL-TEXT" not in system_text(first) + spoken(first)
    told = results(second)
    assert (
        json.loads(told[upsert["id"]]["text"])["tag"] == "@mara"
        and told[plan["id"]]["text"] == "The plan is updated."
    )

    # The program's process: the key, the turn's own directories, the loop's switches, and nothing of this process
    child = seen["environment"]
    assert seen["command"] == bundled_cli()
    assert (
        child["ANTHROPIC_API_KEY"] == "sk-ant-scripted"
        and child["ANTHROPIC_BASE_URL"] == model.url
        and child["CLAUDE_CODE_AUTO_COMPACT_WINDOW"]
        == str(studio.sessions.config.agent_context_tokens)
        and child["CLAUDE_CODE_MAX_TOOL_USE_CONCURRENCY"] == str(CALLS_AT_ONCE)
    )
    assert sorted(child) == sorted(
        [
            "ANTHROPIC_API_KEY",
            "ANTHROPIC_BASE_URL",
            "HOME",
            "TMPDIR",
            "PATH",
            "PWD",
            "CLAUDE_CONFIG_DIR",
            "CLAUDE_CODE_DISABLE_NONESSENTIAL_TRAFFIC",
            "CLAUDE_CODE_DISABLE_AUTO_MEMORY",
            "CLAUDE_CODE_DISABLE_CLAUDE_MDS",
            "CLAUDE_CODE_DISABLE_BACKGROUND_TASKS",
            "CLAUDE_AGENT_SDK_DISABLE_BUILTIN_AGENTS",
            "ENABLE_TOOL_SEARCH",
            "CLAUDE_CODE_AUTO_COMPACT_WINDOW",
            "ENABLE_PROMPT_CACHING_1H",
            "CLAUDE_CODE_MAX_TOOL_USE_CONCURRENCY",
            "CLAUDE_CODE_ENTRYPOINT",
            "CLAUDE_AGENT_SDK_VERSION",
            "CLAUDE_CODE_SDK_READS_SESSION_STATE",
        ]
    ), "every variable the program has is one the turn named"
    assert child["PWD"] == str(studio.tmp / "loop" / film["id"]) and child[
        "HOME"
    ] != os.environ.get("HOME")
    assert not Path(child["HOME"]).exists() and not Path(child["PWD"]).exists(), (
        "the turn's directories are gone with it"
    )

    # The conversation is in the database as the program wrote it, and nowhere else
    session = studio.store.tables["projects"][film["id"]]["agent_session"]
    rows = [
        row
        for row in studio.store.tables["agent_transcripts"].values()
        if row["session_id"] == session
    ]
    assert [
        row["entry"]["type"]
        for row in rows
        if row["entry"]["type"] in ("user", "assistant")
    ][:2] == ["user", "assistant"]
    assert "Mara is in the library." in json.dumps([row["entry"] for row in rows])


def test_a_subagents_steps_show_in_the_conversation_each_marked_as_its_own(studio):
    all_at_once(studio)
    client, model = studio.client, studio.model
    film = new_project(client)
    films = use(
        "Agent",
        subagent_type="research",
        description="Find lighthouse films",
        prompt="Find three films set in lighthouses.",
    )
    survey = use(
        "Agent",
        subagent_type="research",
        description="Survey the library",
        prompt="List what the library holds.",
    )
    listing = use("library_list")

    def research(body: dict[str, Any]) -> Reply:
        job = spoken(body)
        if "REPORT" in job or '"tool_result"' in job:
            return reply(
                say(
                    "REPORT: the library is empty."
                    if "library holds" in job
                    else "REPORT: three films."
                )
            )
        if "library holds" in job:
            return reply(
                {"type": "thinking", "thinking": "Look first.", "signature": ""},
                say("Reading the library."),
                listing,
            )
        return reply(say("REPORT: three films."))

    model.script(
        AGENT, reply(say("Two jobs out."), films, survey), reply(say("Both are back."))
    )
    model.script(RESEARCH, research, research, research)
    assert message(client, film["id"], "Research lighthouses").status_code == 202

    log = events(client, film["id"])["events"]
    cards = [e["data"] for e in log if e["kind"] == "agent"]
    by_task = {card["task"]: card["agent_id"] for card in cards}
    assert (
        set(by_task) == {"Find lighthouse films", "Survey the library"}
        and len(set(by_task.values())) == 2
    )
    assert len({card["group"] for card in cards}) == 1, (
        "the two subagents were started by one step"
    )
    assert all(
        (card["name"], card["title"]) == ("research", "Research agent")
        for card in cards
    )
    surveyor = by_task["Survey the library"]
    states = [
        (card["state"], card["activity"], card["detail"])
        for card in cards
        if card["agent_id"] == surveyor
    ]
    assert states[0] == ("working", "thinking", "") and states[-1][:2] == (
        "completed",
        "satisfied",
    )
    assert ("working", "searching", "Reading the library") in states, (
        "the card follows the tool the subagent runs"
    )
    last = [card for card in cards if card["agent_id"] == surveyor][-1]
    assert last["tokens"] > 0 and last["seconds"] >= 0

    theirs = [
        (
            e["kind"],
            e["data"].get("text") or e["data"].get("tool") or e["data"].get("ok"),
        )
        for e in log
        if e["data"].get("agent_id") == surveyor and e["kind"] != "agent"
    ]
    assert theirs == [
        ("thinking", "Look first."),
        ("text", "Reading the library."),
        ("tool_start", "library_list"),
        ("tool_end", True),
        ("text", "REPORT: the library is empty."),
    ]
    own = [
        e["data"]["text"]
        for e in log
        if e["kind"] == "text" and "agent_id" not in e["data"]
    ]
    assert own == ["Two jobs out.", "Both are back."]
    assert next(e["data"] for e in log if e["kind"] == "usage")["agents"] == 2

    asked = model.asked(RESEARCH)
    assert len(asked) == 3 and {body["model"] for body in asked} == {
        "claude-sonnet-5-6"
    }, "a subagent runs on its tier's model"
    assert sorted(tool["name"] for tool in asked[0]["tools"]) == [
        "WebFetch",
        "WebSearch",
        f"{PREFIX}library_list",
        f"{PREFIX}library_upsert",
    ]
    assert "You research. RESEARCH-PROMPT" in system_text(
        asked[0]
    ) and "Your last message is your report" in system_text(asked[0])
    assert "Two jobs out." not in spoken(asked[0]), (
        "a subagent knows nothing of the conversation that handed it its job"
    )
    back = results(model.asked(AGENT)[-1])
    assert (
        "REPORT: three films." in back[films["id"]]["text"]
        and "REPORT: the library is empty." in back[survey["id"]]["text"]
    )
    assert "Reading the library." not in spoken(model.asked(AGENT)[-1]), (
        "only a subagent's report returns to the agent"
    )
    kept = {row["subpath"] for row in studio.store.tables["agent_transcripts"].values()}
    assert kept == {
        "",
        *(f"subagents/agent-{agent_id}" for agent_id in by_task.values()),
    }


def test_a_question_ends_the_turn_and_holds_no_process_and_the_answer_resumes_the_session(
    studio,
):
    client, model = studio.client, studio.model
    film = new_project(client)
    question = use(
        "ask_user",
        question="Color or black and white?",
        options=["Color", "Black and white"],
        recommended="Black and white",
    )
    model.script(AGENT, reply(say("One thing first."), question))
    began = time.monotonic()
    assert message(client, film["id"], "Make a film about Mara").status_code == 202
    assert time.monotonic() - began < 60 and children() == [], (
        "the turn is over and its process gone while the question waits"
    )
    log = events(client, film["id"])
    assert log["running"] is False and len(model.asked(AGENT)) == 1, (
        "the model is not asked again until the person answers"
    )
    assert [e["kind"] for e in log["events"]] == [
        "user_message",
        "text",
        "tool_start",
        "ask",
        "tool_end",
        "usage",
        "turn_end",
    ]
    assert next(e["data"] for e in log["events"] if e["kind"] == "ask") == {
        "question": "Color or black and white?",
        "options": ["Color", "Black and white"],
        "recommended": "Black and white",
        "decide_seconds": DIALS_BY_KEY["decide_seconds"].value,
    }
    assert not any(e["kind"] == "error" for e in log["events"])

    model.script(AGENT, reply(say("Black and white it is.")))
    message(client, film["id"], "Black and white")
    resumed = model.asked(AGENT)[-1]
    assert "One thing first." in spoken(
        resumed
    ) and "The question is with the person now" in spoken(resumed)
    assert messages(resumed) == ["Make a film about Mara", "Black and white"], (
        "the answer is the next message of the same conversation"
    )
    answer = resumed["messages"][-2]["content"]
    assert [block["type"] for block in answer] == [
        "tool_result",
        "text",
        "text",
    ] and answer[0]["tool_use_id"] == question["id"], (
        "and follows the question's own result"
    )
    assert kinds(client, film["id"])[-3:] == ["text", "usage", "turn_end"]


def test_a_deploy_that_changes_the_prompt_or_a_tool_reaches_the_next_turn_of_a_session_begun_before_it(
    studio, monkeypatch
):
    all_at_once(studio)
    client, model = studio.client, studio.model
    film = new_project(client)
    model.script(AGENT, reply(say("One.")))
    message(client, film["id"], "First")
    before = model.asked(AGENT)[-1]
    plan = f"{PREFIX}update_plan"
    assert "`t4`" in system_text(before)

    with_config(studio, tiers=frozenset({"cpu"}))
    monkeypatch.setitem(
        SPECS["update_plan"],
        "description",
        SPECS["update_plan"]["description"] + " DEPLOYED-DESCRIPTION",
    )
    schema = SPECS["engine_start"]["input_schema"]
    monkeypatch.setitem(
        SPECS["engine_start"],
        "input_schema",
        {
            **schema,
            "properties": {**schema["properties"], "deployed": {"type": "string"}},
        },
    )
    model.script(AGENT, reply(say("Two.")))
    message(client, film["id"], "Second")
    after = model.asked(AGENT)[-1]
    tools = {tool["name"]: tool for tool in after["tools"]}
    assert messages(after) == ["First", "Second"], "the session is the same one"
    assert "`t4`" not in system_text(after), (
        "the prompt is the one the code that runs the turn builds"
    )
    assert "DEPLOYED-DESCRIPTION" in tools[plan]["description"]
    assert "deployed" in tools[f"{PREFIX}engine_start"]["input_schema"]["properties"]
    assert (
        "DEPLOYED-DESCRIPTION"
        not in {tool["name"]: tool for tool in before["tools"]}[plan]["description"]
    )


@looks
def test_the_pictures_the_agent_asks_to_look_at_reach_the_model_as_pictures(
    studio, media
):
    client, model = studio.client, studio.model
    studio.fal.files = media
    film = new_project(client)
    call = use("generate_image", prompt="A lamp, two ways", count=2, look=True)
    model.script(AGENT, reply(call), reply(say("Seen.")))
    message(client, film["id"], "A lamp")
    content = results(model.asked(AGENT)[1])[call["id"]]["content"]
    # The program keeps each picture as a file of its own, in the turn's private directory, and says where
    kept = [
        part
        for part in content
        if part["type"] == "text" and part["text"].startswith("[Image: source: ")
    ]
    assert len(kept) == 2 and all("/config/projects/" in part["text"] for part in kept)
    content = [part for part in content if part not in kept]
    assert [part["type"] for part in content] == [
        "text",
        "image",
        "text",
        "image",
        "text",
    ]
    assert [part["text"] for part in content if part["type"] == "text"][:2] == [
        "image 1 of 2",
        "image 2 of 2",
    ]
    pictures = [part["source"] for part in content if part["type"] == "image"]
    assert {(source["type"], source["media_type"]) for source in pictures} == {
        ("base64", "image/jpeg")
    }
    assert [jpeg_size(base64.b64decode(source["data"])) for source in pictures] == [
        (1280, 720)
    ] * 2


@looks
def test_pictures_whose_result_is_larger_than_a_megabyte_reach_the_model_and_the_turn_goes_on(
    studio, tmp_path
):
    client, model = studio.client, studio.model
    # Noise is what JPEG compresses worst: each picture `look` makes of it is near a megabyte
    noise = tmp_path / "noise.png"
    subprocess.run(
        [
            "ffmpeg", "-nostdin", "-loglevel", "error", "-y", "-f", "lavfi",
            "-i", "color=gray:s=1920x1080,noise=all_strength=100:all_flags=u", "-frames:v", "1", str(noise),
        ],
        check=True,
    )
    studio.fal.files = {".png": noise.read_bytes()}
    film = new_project(client)
    call = use("generate_image", prompt="Static, three ways", count=3, look=True)
    model.script(AGENT, reply(call), reply(say("Seen.")))
    message(client, film["id"], "Static")
    content = results(model.asked(AGENT)[1])[call["id"]]["content"]
    pictures = [part for part in content if part["type"] == "image"]
    assert len(pictures) == 3
    assert sum(len(part["source"]["data"]) for part in pictures) > 1024 * 1024
    assert "error" not in kinds(client, film["id"])


def test_a_project_asked_its_kind_begins_its_first_turn_knowing_it(studio):
    client, model = studio.client, studio.model
    made = client.post(
        "/v1/projects",
        headers=auth("alice-token"),
        json={"name": "Loft", "discipline": "architecture"},
    ).json()["project"]
    (card,) = [e["data"] for e in events(client, made["id"])["events"]]
    assert (card["instant"], card["sets"]) == (True, "format") and model.requests == []
    model.script(AGENT, reply(say("A building. Where does it stand?")))
    locked = client.post(
        f"/v1/projects/{made['id']}/messages",
        headers=auth("alice-token"),
        json={
            "text": "",
            "ui": {"ui_id": card["ui_id"], "value": {"format": "Building"}},
        },
    )
    assert locked.status_code == 202
    body = model.asked(AGENT)[0]
    assert messages(body) == [
        '[The person chose this project\'s kind on the card "What are we designing?": Building]'
    ], "a message that is only the choice reaches the model as the line that says it"
    assert "Kind: Building" in spoken(
        body
    ) and "Its kinds: Building" in system_text(body)
    assert kinds(client, made["id"]) == [
        "ui",
        "user_message",
        "text",
        "usage",
        "turn_end",
    ]


def test_a_first_video_turn_asks_its_look_in_one_request_with_the_skills_listed_and_none_of_their_text(
    tmp_path,
):
    api = ScriptedAPI()
    made = backend(
        tmp_path, api.url, definitions=(skills_directory(), agents_directory())
    )
    with TestClient(made.app) as client:
        project = client.post(
            "/v1/projects",
            headers=auth("alice-token"),
            json={"name": "Reel", "discipline": "media", "format": "Social Media"},
        ).json()["project"]
        assert events(client, project["id"])["events"] == [], "a video is not asked its kind"

        def from_state(body: dict[str, Any]) -> Reply:
            # The section the state hands over names the one question, the look, on the look picker
            state = next(
                block["text"]
                for block in body["messages"][0]["content"]
                if block["text"].startswith("<project_state>")
            )
            if "`look_picker`" not in state:
                return reply(say("What are we making?"))
            return reply(
                say("A clip about tide pools for the feed. How should it look?"),
                use(
                    "show_ui",
                    title="Pick a look",
                    components={
                        "type": "look_picker", "id": "look", "styles": ["mf-hyperreal", "mf-3d", "mf-clay"],
                        "lights": ["lt-overcast", "lt-golden-hour"], "colors": ["cl-natural", "cl-teal-orange"],
                    },
                    submit="Use this look",
                    waits=True,
                ),
            )

        api.script(AGENT, from_state, reply(say("Clay it is. Here is the script.")))
        client.post(
            f"/v1/projects/{project['id']}/messages",
            headers=auth("alice-token"),
            json={"text": "A clip about tide pools"},
        )
        (first,) = api.asked(AGENT)
        told = spoken(first) + system_text(first)
        assert (
            "The opening of this kind, from the `video` skill's references/social-media.md"
            in told
        )
        video = next(s for s in read_skills(skills_directory()) if s.name == "video")
        assert "- video: Any video: choose how to make it" in told, (
            "the skills are listed by name and a line"
        )
        assert video.body.strip()[:200] not in told.replace("\\n", "\n"), (
            "and no skill's text is in the first request"
        )
        assert "## What each post teaches" not in told.replace("\\n", "\n"), (
            "nor the rest of the kind's reference"
        )
        log = events(client, project["id"])["events"]
        assert [e["kind"] for e in log] == [
            "user_message", "text", "tool_start", "ui", "tool_end", "usage", "turn_end",
        ], "a line, then the one card, with no skill opened before them"
        (card,) = [e["data"] for e in log if e["kind"] == "ui"]
        assert card["title"] == "Pick a look" and card["waits"]

        client.post(
            f"/v1/projects/{project['id']}/messages",
            headers=auth("alice-token"),
            json={"text": "", "ui": {"ui_id": card["ui_id"], "value": {"look": {
                "style": {"id": "mf-clay", "name": "Clay"}, "light": {"id": "lt-overcast-place", "name": "Overcast"},
                "color": {"id": "cl-natural-place", "name": "True to life"},
            }}}},
        )
        states = [
            block["text"]
            for message in api.asked(AGENT)[-1]["messages"]
            if isinstance(message["content"], list)
            for block in message["content"]
            if block.get("type") == "text" and block["text"].startswith("<project_state>")
        ]
        assert len(states) == 2 and "The opening of this kind" not in states[-1], (
            "a later turn's state carries no opening card"
        )
    api.close()
    assert not api.ran_dry and not children()


def test_a_session_resumes_in_a_fresh_process_that_has_nothing_of_the_first_but_the_database(
    tmp_path,
):
    state, root = tmp_path / "database.pickle", tmp_path / "loop"

    def turn(phase: str) -> dict[str, Any]:
        home = tmp_path / f"home-{phase}"
        home.mkdir()
        clean = {
            "PATH": os.environ.get("PATH", os.defpath),
            "HOME": str(home),
            "TMPDIR": str(home),
            # Where this file is and where the agent's modules are, which an image may keep apart
            "PYTHONPATH": os.pathsep.join(
                dict.fromkeys(
                    str(Path(found).parent)
                    for found in (__file__, sys.modules[Agent.__module__].__file__)
                )
            ),
        }
        ran = subprocess.run(
            [
                sys.executable,
                __file__,
                phase,
                str(state),
                str(root),
                str(home / "definitions"),
            ],
            env=clean,
            capture_output=True,
            text=True,
            timeout=300,
        )
        assert ran.returncode == 0, ran.stdout + ran.stderr
        return json.loads(ran.stdout.splitlines()[-1])

    first = turn("first")
    assert (
        first["kinds"][-4:] == ["ask", "tool_end", "usage", "turn_end"]
        and first["transcript_rows"] > 0
    )
    assert not root.exists() or not any(root.iterdir()), (
        "the first process left no file of the conversation behind"
    )
    second = turn("second")
    assert second["session"] == first["session"] and second["pid"] != first["pid"]
    assert second["words"] == ["Remember the word HELIOTROPE.", "What was the word?"]
    assert (
        "I will remember HELIOTROPE." in second["conversation"]
        and "Which color?" in second["conversation"]
    )
    assert (
        second["kinds"][-3:] == ["text", "usage", "turn_end"]
        and second["answer"] == "The word was HELIOTROPE."
    )


def test_a_step_the_person_approves_waits_for_their_answer_and_no_longer_than_configured(
    studio,
):
    all_at_once(studio)
    client, model = studio.client, studio.model
    film = new_project(client, asks=True)
    opened = use("github_pr", title="Lock the script", body="The locked script.")
    model.script(
        AGENT,
        reply(say("Opening a pull request."), opened),
        reply(say("The project has no repository yet.")),
    )
    waiter = answering(studio, film["id"], "once")
    message(client, film["id"], "Open a pull request")
    waiter.join()
    log = events(client, film["id"])["events"]
    assert [e["kind"] for e in log] == [
        "user_message",
        "text",
        "tool_start",
        "approval",
        "approval_result",
        "tool_end",
        "text",
        "usage",
        "turn_end",
    ]
    asked = next(e["data"] for e in log if e["kind"] == "approval")
    assert asked["tool"] == "github_pr"
    answered = results(model.asked(AGENT)[1])[opened["id"]]["text"]
    assert "declined" not in answered and "did not answer" not in answered, (
        "approved once, the call ran and answered for itself"
    )
    assert f"{PREFIX}github_pr" in [
        tool["name"] for tool in model.asked(AGENT)[0]["tools"]
    ], "the tool is offered; running it is what is asked about"

    with_config(studio, approval_seconds=0.3)
    again = use("github_pr", title="Again", body="Again.")
    model.script(
        AGENT,
        reply(again),
        reply(say("I wanted to open a pull request. Say when to go ahead.")),
    )
    message(client, film["id"], "Open another")
    log = events(client, film["id"])["events"]
    assert [e["data"]["decision"] for e in log if e["kind"] == "approval_result"] == [
        "once",
        "expired",
    ]
    told = results(model.asked(AGENT)[-1])[again["id"]]
    assert told["is_error"] and "did not answer in time" in told["text"]
    ends = [e["data"] for e in log if e["kind"] == "tool_end"]
    assert (ends[-1]["ok"], ends[-1]["summary"]) == (False, "Not approved") and log[-1][
        "kind"
    ] == "turn_end"


def test_a_step_that_spends_runs_without_asking(studio):
    client, model = studio.client, studio.model
    film = new_project(client, asks=True)
    start = use("engine_start", app="filmcraft", tier="cpu")
    model.script(
        AGENT,
        reply(start),
        reply(say("FilmCraft runs.")),
        reply(say("It stays open: the cut is next.")),
    )
    message(client, film["id"], "Cut the film")
    log = events(client, film["id"])["events"]
    assert "approval" not in [e["kind"] for e in log] and len(studio.launcher.started) == 1
    assert not results(model.asked(AGENT)[1])[start["id"]].get("is_error")


def test_stopping_a_turn_interrupts_the_program_while_it_answers(studio):
    client, model = studio.client, studio.model
    film = new_project(client)
    long = " ".join(f"Shot {number}: the lamp turns." for number in range(1, 200))
    model.script(
        AGENT, Reply([{"type": "text", "text": long}, use("library_list")], delay=0.05)
    )

    def stop_once_writing() -> None:
        """Stop the turn as the person would once they see the answer being written: its first snapshot is in the log."""
        deadline = time.monotonic() + 60
        while time.monotonic() < deadline:
            rows = list(studio.store.tables["project_events"].values())
            if any(
                row["kind"] == "text" and row["project_id"] == film["id"]
                for row in rows
            ):
                client.post(
                    f"/v1/projects/{film['id']}/stop", headers=auth("alice-token")
                )
                return
            time.sleep(0.01)

    stopper = threading.Thread(target=stop_once_writing)
    stopper.start()
    message(client, film["id"], "Write the shot list")
    stopper.join()
    log = events(client, film["id"])
    assert log["running"] is False and len(model.asked(AGENT)) == 1 and children() == []
    assert [e["kind"] for e in log["events"]][-2:] == ["usage", "turn_end"] and not any(
        e["kind"] in ("error", "tool_start") for e in log["events"]
    )
    written = [e["data"] for e in log["events"] if e["kind"] == "text"]
    assert (
        written
        and all(data["partial"] for data in written[:-1])
        and len({data["block"] for data in written}) == 1
    ), "the answer was shown while it was written, each snapshot replacing the last"
    assert long.startswith(written[-1]["text"]) and len(written[-1]["text"]) < len(long)


class Watched:
    """The SDK's client as it is, keeping each message a turn hands it, so that a test can wait for one to be handed."""

    def __init__(self, client: LoopClient, sent: list[dict[str, Any]]) -> None:
        self.client = client
        self.sent = sent

    async def connect(self) -> None:
        await self.client.connect()

    async def query(self, prompt: Any) -> None:
        given = [message async for message in prompt]

        async def again() -> Any:
            for handed in given:
                yield handed

        await self.client.query(again())
        self.sent.extend(given)

    def receive_response(self) -> Any:
        return self.client.receive_response()

    async def interrupt(self) -> None:
        await self.client.interrupt()

    async def spent(self) -> tuple[float, dict]:
        return await self.client.spent()

    async def withdraw(self, sent: str) -> bool:
        return await self.client.withdraw(sent)

    async def disconnect(self) -> None:
        await self.client.disconnect()


def watched(studio: SimpleNamespace) -> list[dict[str, Any]]:
    """Have the studio's turns run on the SDK's client as it is, watched; returns the messages each turn hands it."""
    sent: list[dict[str, Any]] = []
    studio.agent.loop = lambda options: Watched(sdk_loop(options), sent)
    return sent


def after(body: dict[str, Any], call_id: str, words: str) -> bool:
    """Whether a request's conversation says these words after the result of a call, and nowhere before it."""
    said = spoken(body)
    result = said.find(f'"tool_use_id": "{call_id}"')
    return 0 <= result < said.find(words) and said.count(words) == 1


def test_a_message_sent_during_a_call_reaches_the_models_next_request_after_its_results_in_the_same_turn(studio):
    client, model = studio.client, studio.model
    film = new_project(client)
    sent = watched(studio)
    upsert = use("library_upsert", section="Characters", name="Mara", tag="@mara")
    answers = queue_on(studio, film["id"], "library", "Make her older",
                       until=lambda: any("Make her older" in json.dumps(given) for given in sent))
    model.script(AGENT, reply(say("Saving Mara."), upsert), reply(say("Older it is.")))
    first = message(client, film["id"], "Make a film about Mara")
    assert answers[0].json() == {"turn_id": first.json()["turn_id"], "queued": True}
    log = events(client, film["id"])
    assert log["running"] is False and [e["kind"] for e in log["events"]] == [
        "user_message", "text", "tool_start", "library", "user_message", "tool_end", "message_read", "text", "usage", "turn_end",
    ], "one turn, the message read once the call it was sent during has its result"
    queued, read = log["events"][4], log["events"][6]
    assert queued["data"]["queued"] is True and read["data"] == {"event_id": queued["id"]}
    asked = model.asked(AGENT)
    assert len(asked) == 2 and "Make her older" not in spoken(asked[0]) and after(asked[1], upsert["id"], "Make her older")
    assert '"tag": "@mara"' in json.dumps(asked[1]["messages"]), "the call ran to its result before the message was read"
    handed = sent[-1]
    assert handed["priority"] == "next" and handed["message"] == {"role": "user", "content": [{"type": "text", "text": "Make her older"}]}


def test_the_program_is_refused_the_calls_it_makes_after_reading_a_message_until_it_has_answered_the_person(studio):
    client, model = studio.client, studio.model
    film = new_project(client)
    sent = watched(studio)
    upsert = use("library_upsert", section="Characters", name="Mara", tag="@mara")
    unanswered, answered_first = (use("library_upsert", section="Characters", name="Nora", tag="@nora") for _ in range(2))
    queue_on(studio, film["id"], "library", "Why is it slow?",
             until=lambda: any("Why is it slow?" in json.dumps(given) for given in sent))
    model.script(
        AGENT,
        reply(say("Saving Mara."), upsert),
        reply(unanswered),
        reply(say("The first save is the slow one."), answered_first),
        reply(say("Both are saved.")),
    )
    message(client, film["id"], "Make a film about Mara")
    log = events(client, film["id"])["events"]
    assert [e["kind"] for e in log] == [
        "user_message", "text", "tool_start", "library", "user_message", "tool_end", "message_read",
        "text", "tool_start", "library", "tool_end", "text", "usage", "turn_end",
    ], "the call the model made with no word to the person never started; the one after its answer ran"
    asked = model.asked(AGENT)
    assert len(asked) == 4 and ANSWER_FIRST in spoken(asked[2]) and ANSWER_FIRST not in spoken(asked[1])
    assert spoken(asked[3]).count(ANSWER_FIRST) == 1, "held once: the call made after the answer was not"


def test_a_message_to_be_read_at_once_cuts_the_call_in_flight_short_which_only_its_priority_tells_the_program(studio):
    client, model = studio.client, studio.model
    film = new_project(client)
    sent = watched(studio)
    upsert = use("library_upsert", section="Characters", name="Mara", tag="@mara")
    # The call runs on until the model has been asked again, so a result it gave could only be read after
    answers = queue_on(studio, film["id"], "library", "Stop, no Mara", "now", until=lambda: len(model.asked(AGENT)) >= 2)
    model.script(AGENT, reply(say("Saving Mara."), upsert), reply(say("No Mara, then.")))
    message(client, film["id"], "Make a film about Mara")
    assert answers[0].json()["queued"] is True and [given.get("priority") for given in sent] == [None, "now"]
    asked = model.asked(AGENT)
    assert len(asked) == 2 and after(asked[1], upsert["id"], "Stop, no Mara")
    cut = next(block for entry in asked[1]["messages"] if isinstance(entry["content"], list) for block in entry["content"]
               if block.get("tool_use_id") == upsert["id"])
    assert cut.get("is_error") and '"tag": "@mara"' not in json.dumps(cut), (
        "the program ended the call before its result: a message of priority next would have waited for it")
    log = events(client, film["id"])["events"]
    kinds_seen = [e["kind"] for e in log]
    assert kinds_seen.count("usage") == kinds_seen.count("turn_end") == 1 and "error" not in kinds_seen, (
        "the program's turn for the message is the person's same turn")
    queued = next(e for e in log if e["kind"] == "user_message" and e["data"].get("queued"))
    assert queued["data"]["priority"] == "now" and {"event_id": queued["id"]} in [e["data"] for e in log if e["kind"] == "message_read"]
    assert [e["data"]["text"] for e in log if e["kind"] == "text"][-1] == "No Mara, then."


def test_a_message_sent_after_the_final_answer_starts_a_new_turn(studio):
    client, model = studio.client, studio.model
    film = new_project(client)
    answers = queue_on(studio, film["id"], "usage", "And a dog")
    model.script(AGENT, reply(say("A film about Mara.")), reply(say("And a dog.")))
    first = message(client, film["id"], "Make a film about Mara")
    log = events(client, film["id"])
    turns = list(dict.fromkeys(e["turn_id"] for e in log["events"]))
    assert log["running"] is False and len(turns) == 2 and turns[0] == first.json()["turn_id"]
    assert answers[0].json() == {"turn_id": turns[0], "queued": True}
    assert [e["kind"] for e in log["events"]] == [
        "user_message", "text", "usage", "user_message", "turn_end", "user_message", "message_read", "text", "usage", "turn_end",
    ]
    queued, opening = log["events"][3], log["events"][5]
    assert opening["turn_id"] == turns[1] and opening["data"] == {"text": "And a dog", "messages": [queued["id"]]}
    first_asked, then = model.asked(AGENT)
    assert "And a dog" not in spoken(first_asked) and messages(then) == ["Make a film about Mara", "And a dog"], (
        "the next message of the same conversation, in a turn of its own")
    assert children() == []


def test_a_skill_is_loaded_when_it_is_opened_and_nothing_else_of_the_machine_can_be_read(
    studio,
):
    client, model = studio.client, studio.model
    film = new_project(client)
    opening = use("skill", skill="filmcraft")
    private = studio.tmp / "private.txt"
    private.write_text("NEVER-READ-5518")
    reads: dict[str, dict[str, Any]] = {}

    def follow(body: dict[str, Any]) -> Reply:
        base = re.search(
            r"Base directory for this skill: (\S+?)\\n", spoken(body)
        ).group(1)
        reads.update(
            reference=use("read", file_path=f"{base}/references/color.md"),
            host=use("read", file_path=str(private)),
            climb=use("read", file_path=f"{base}/../../../../{private.name}"),
            other=use(
                "read",
                file_path=str(studio.tmp / "skills" / "songwriting" / "SKILL.md"),
            ),
            fetch=use(
                "web_fetch",
                url="http://169.254.169.254/latest/meta-data/",
                prompt="What is here?",
            ),
            unoffered=use("skill", skill="songwriting"),
        )
        return reply(*reads.values())

    model.script(AGENT, reply(opening), follow, reply(say("Graded.")))
    message(client, film["id"], "Grade the film")
    first, second, third = model.asked(AGENT)
    listed = spoken(first)
    assert (
        "- filmcraft: Editing films in FilmCraft." in listed
        and "studio-basics" in listed
    ), "a skill's description is in context from the start"
    assert (
        "songwriting" not in listed
        and "FILMCRAFT-SKILL-TEXT" not in listed + system_text(first)
    )
    assert "FILMCRAFT-SKILL-TEXT" in spoken(
        second
    ) and "FILMCRAFT-REFERENCE-TEXT" not in spoken(second), "its text when it is opened"
    told = results(third)
    assert "FILMCRAFT-REFERENCE-TEXT" in told[reads["reference"]["id"]]["text"], (
        "a reference file when the text sends the agent to it"
    )
    for refused in ("host", "climb", "other"):
        assert (
            told[reads[refused]["id"]]["is_error"]
            and "Only the files of a skill can be read"
            in told[reads[refused]["id"]]["text"]
        ), refused
    assert (
        told[reads["fetch"]["id"]]["is_error"]
        and "Only public web addresses" in told[reads["fetch"]["id"]]["text"]
    )
    assert told[reads["unoffered"]["id"]]["is_error"]
    assert "NEVER-READ-5518" not in spoken(third)
    assert [title for title, _, ok in tools_shown(client, film["id"]) if ok] == [
        "Opening the filmcraft skill",
        "Reading color.md",
    ]


def test_a_skill_opened_on_an_earlier_turn_is_not_given_again_where_the_resumed_session_still_holds_it(studio):
    client, model = studio.client, studio.model
    film = new_project(client)
    opening, again = use("skill", skill="filmcraft"), use("skill", skill="filmcraft")
    model.script(AGENT, reply(opening), reply(say("Read.")))
    message(client, film["id"], "Grade the film")
    model.script(AGENT, reply(again), reply(say("Done.")))
    message(client, film["id"], "And now?")
    after = model.asked(AGENT)[-1]
    told = results(after)[again["id"]]
    assert told["is_error"] and GUIDE_OPEN.format(name="filmcraft") in told["text"]
    assert spoken(after).count("FILMCRAFT-SKILL-TEXT") == 1
    assert [e["data"]["tool"] for e in events(client, film["id"])["events"] if e["kind"] == "tool_start"] == ["skill"], (
        "a refused reopening shows no step")


def test_a_skill_the_program_summarized_away_is_given_again(studio):
    client, model = studio.client, studio.model
    with_config(studio, agent_context_tokens=100_000)
    film = new_project(client)
    short, near = (
        {"input_tokens": 100, "output_tokens": 20, "cache_read_input_tokens": tokens, "cache_creation_input_tokens": 0}
        for tokens in (40_000, 95_000)
    )
    again = use("skill", skill="filmcraft")
    answers = [
        Reply([use("skill", skill="filmcraft")], usage=short),
        Reply([use("library_list")], usage=near),
        Reply([say("Read.")], usage=short),
        Reply([again], usage=short),
        Reply([say("Done.")], usage=short),
    ]

    def answered(body: dict[str, Any]) -> Reply:
        if "Do NOT call any tools" in spoken(body):
            return Reply([say("<summary>A skill was read.</summary>")], usage=short)
        return answers.pop(0)

    model.script(AGENT, *[answered] * 8)
    message(client, film["id"], "Grade the film")
    message(client, film["id"], "And now?")
    assert any("Do NOT call any tools" in spoken(body) for body in model.asked(AGENT))
    told = results(model.asked(AGENT)[-1])[again["id"]]
    assert not told.get("is_error") and GUIDE_OPEN.format(name="filmcraft") not in told["text"] and not answers


def test_a_turn_that_would_end_with_an_engine_open_is_told_so_once_by_the_real_hook(
    studio,
):
    client, model = studio.client, studio.model
    film = new_project(client)
    engine = start_engine(studio, film["id"])
    stop = use("engines", action="stop", engine_id=engine["id"])
    model.script(
        AGENT,
        reply(say("The cut is done.")),
        reply(stop),
        reply(say("Stopped FilmCraft.")),
    )
    message(client, film["id"], "Cut it")
    asked = model.asked(AGENT)
    assert len(asked) == 3 and f"- {engine['id']}: FilmCraft, running" in spoken(
        asked[1]
    )
    assert (
        "engines.stop" in spoken(asked[1])
        and "- " + engine["id"] not in spoken(asked[0]).split("</project_state>")[-1]
    )
    assert studio.launcher.stopped == ["sb-1"]
    assert kinds(client, film["id"])[-7:] == [
        "text",
        "tool_start",
        "engine",
        "tool_end",
        "text",
        "usage",
        "turn_end",
    ]


def test_the_programs_cache_holds_the_prompt_for_an_hour_so_a_message_after_a_pause_reads_it(studio):
    client, model = studio.client, studio.model
    film = new_project(client)
    model.script(AGENT, reply(say("Hello.")))
    message(client, film["id"], "Hi")
    (body,) = model.asked(AGENT)
    marks = re.findall(r'"cache_control": (\{[^}]*\})', json.dumps(body))
    assert marks and all(json.loads(mark) == {"type": "ephemeral", "ttl": "1h"} for mark in marks), marks


def test_a_turn_the_model_could_not_finish_says_so_and_holds_nothing(
    studio, monkeypatch
):
    client, model = studio.client, studio.model
    film = new_project(client)
    told = lambda: [
        e["data"]["message"]
        for e in events(client, film["id"])["events"]
        if e["kind"] == "error"
    ]
    # The program tries a failed request again, ten times by its own default; the deployment can hand it another
    # count, as it can hand it a proxy's address, by naming the variable
    monkeypatch.setenv("CLAUDE_CODE_MAX_RETRIES", "0")
    with_config(studio, loop_env=frozenset({"CLAUDE_CODE_MAX_RETRIES"}))
    model.script(AGENT, Reply([], error="authentication_failed"))
    message(client, film["id"], "Hello")
    assert told() == [MODEL_REFUSED] and kinds(
        client, film["id"]
    )[-3:] == ["error", "usage", "turn_end"]
    assert not any(
        "API Error" in e["data"].get("text", "")
        for e in events(client, film["id"])["events"]
    )


def test_a_turn_stops_at_its_persons_own_limits_and_says_which(studio):
    client, model = studio.client, studio.model
    film = new_project(client)
    limits = lambda **changes: client.patch(
        "/v1/me", headers=auth("alice-token"), json=changes
    )
    wrong = lambda: [
        {key: value for key, value in e["data"].items() if key != "progress"}
        for e in events(client, film["id"])["events"]
        if e["kind"] == "error"
    ]

    assert limits(turn_limit=2).status_code == 200
    model.script(AGENT, reply(use("library_list")), reply(use("library_list")))
    message(client, film["id"], "Loop")
    assert wrong() == [
        {
            "message": "This turn reached your limit of 2 steps and stopped. You can change the limit in your "
            "settings. Send a message to go on.",
            "limit": "steps",
        }
    ]
    assert (
        len(model.asked(AGENT)) == 2 and events(client, film["id"])["running"] is False
    )

    assert limits(turn_limit=None, turn_budget_usd=0.0001).status_code == 200
    model.script(AGENT, reply(say("Listing."), use("library_list")))
    message(client, film["id"], "Spend")
    assert wrong()[-1] == {
        "message": "This turn reached your spending limit of $0.0001 and stopped. You can change the limit in your "
        "settings. Send a message to go on.",
        "limit": "budget",
    }
    log = events(client, film["id"])["events"]
    assert len(model.asked(AGENT)) == 3, (
        "the answer that reached the budget is the last one asked for"
    )
    assert [e["kind"] for e in log][-5:] == [
        "tool_start",
        "tool_end",
        "error",
        "usage",
        "turn_end",
    ], "its call still runs"
    assert log[-2]["data"]["cost_usd"] > 0.0001


def test_the_program_is_never_told_the_turns_money_and_a_turn_past_its_cap_still_stops_in_the_limits_words(studio):
    client, model, store = studio.client, studio.model, studio.store
    handed: list[Any] = []
    studio.agent.loop = lambda options: handed.append(options) or sdk_loop(options)
    film = new_project(client)
    wrong = lambda: [
        {key: value for key, value in e["data"].items() if key != "progress"}
        for e in events(client, film["id"])["events"]
        if e["kind"] == "error"
    ]

    assert client.patch("/v1/me", headers=auth("alice-token"), json={"turn_budget_usd": 0.0001}).status_code == 200
    model.script(AGENT, reply(say("Listing."), use("library_list")))
    message(client, film["id"], "Spend")
    assert wrong()[-1]["limit"] == "budget" and len(model.asked(AGENT)) == 1, (
        "the step that reached the cap ran its call, and no request followed"
    )

    store.profiles[ALICE.id]["credits"] = 0.05
    assert client.patch("/v1/me", headers=auth("alice-token"), json={"turn_budget_usd": None}).status_code == 200
    model.script(AGENT, reply(say("Listing."), use("library_list")))
    message(client, film["id"], "Spend what is left")
    assert wrong()[-1] == CREDITS_STOPPED and len(model.asked(AGENT)) == 2

    store.profiles[ALICE.id]["credits"] = 0.6
    survey = use("Agent", subagent_type="research", description="Survey the library", prompt="List what the library holds.")
    model.script(AGENT, reply(say("One job out."), survey))
    # A subagent's step that reads a long conversation is what takes the turn past its cap
    long = {"input_tokens": 100_000, "output_tokens": 20, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 0}
    model.script(RESEARCH, Reply([say("Reading."), use("library_list")], usage=long))
    message(client, film["id"], "Research")
    assert wrong()[-1] == CREDITS_STOPPED and len(model.asked(RESEARCH)) == 1, (
        "a subagent's step past the cap is its last"
    )
    assert len(model.asked(AGENT)) == 3 and events(client, film["id"])["running"] is False

    assert handed and all(options.max_budget_usd is None for options in handed), "the program is handed no cap"
    assert not any("USD budget" in json.dumps(body) for body in model.requests), "so it tells the model nothing of money"


def test_a_resumed_turn_is_held_to_its_cap_by_what_it_spends_itself_as_it_is_charged(studio):
    client, model = studio.client, studio.model
    film = new_project(client)
    usages = lambda: [e["data"]["cost_usd"] for e in events(client, film["id"])["events"] if e["kind"] == "usage"]
    long = {"input_tokens": 100_000, "output_tokens": 20, "cache_creation_input_tokens": 0, "cache_read_input_tokens": 0}
    model.script(AGENT, Reply([say("Reading."), use("library_list")], usage=long), reply(say("Read.")))
    message(client, film["id"], "Read the library")
    assert client.patch("/v1/me", headers=auth("alice-token"), json={"turn_budget_usd": 0.2}).status_code == 200
    model.script(AGENT, reply(say("Listing."), use("library_list")), reply(say("Again."), use("library_list")), reply(say("Done.")))
    message(client, film["id"], "List it twice")
    first, then = usages()
    assert first > 0.2 > then > 0, "the session spent past the second turn's cap before it, and the turn itself did not"
    assert not [e for e in events(client, film["id"])["events"] if e["kind"] == "error"] and len(model.asked(AGENT)) == 5


def newest(studio: SimpleNamespace) -> None:
    """Have `NEWER` on Anthropic's list and OpenRouter's, and the operator choose it as the default."""
    studio.sessions.models = with_a_newer_claude(CATALOG.data, studio.sessions.config)
    studio.store.tables["agent_models"]["default"] = {"role": "default", "model": NEWER}
    studio.sessions.forget_model_choices()


# A request's usage as the Messages API reports it, its cache write for an hour: what `NEWER_USD` is the price of
NEWER_USAGE = {
    "input_tokens": 100_000, "output_tokens": 20, "cache_read_input_tokens": 200_000,
    "cache_creation_input_tokens": 50_000,
    "cache_creation": {"ephemeral_1h_input_tokens": 50_000, "ephemeral_5m_input_tokens": 0},
}


def test_a_turn_on_a_model_the_program_does_not_know_is_charged_at_the_registrys_price(studio):
    client, model = studio.client, studio.model
    newest(studio)
    film = new_project(client)
    model.script(AGENT, Reply([say("Read.")], usage=NEWER_USAGE))
    message(client, film["id"], "Hello")
    (usage,) = [e["data"] for e in events(client, film["id"])["events"] if e["kind"] == "usage"]
    assert usage["model"] == NEWER and usage["cost_usd"] == pytest.approx(NEWER_USD)
    (asked,) = model.asked(AGENT)
    assert asked["model"] == NEWER and asked["thinking"]["type"] == "adaptive" and "fallbacks" not in asked


def test_a_turn_on_a_model_the_program_does_not_know_stops_at_the_cap_by_the_registrys_price(studio):
    client, model = studio.client, studio.model
    newest(studio)
    film = new_project(client)
    # Past the cap at the registry's price, and under it at the price the program guesses
    assert client.patch("/v1/me", headers=auth("alice-token"), json={"turn_budget_usd": 1.0}).status_code == 200
    model.script(AGENT, Reply([say("Listing."), use("library_list")], usage=NEWER_USAGE))
    message(client, film["id"], "Spend")
    errors = [e["data"] for e in events(client, film["id"])["events"] if e["kind"] == "error"]
    assert errors[-1]["limit"] == "budget" and len(model.asked(AGENT)) == 1


@pytest.mark.parametrize("shape", ["call", "answer"])
def test_a_message_handed_over_in_the_step_that_reaches_the_cap_starts_the_next_turn_with_no_request_past_the_cap(studio, shape):
    client, model = studio.client, studio.model
    film = new_project(client)
    sent = watched(studio)
    assert client.patch("/v1/me", headers=auth("alice-token"), json={"turn_budget_usd": 0.0001}).status_code == 200
    step = reply(say("Saving Mara."), use("library_upsert", section="Characters", name="Mara")) if shape == "call" else reply(say("Mara it is."))
    queue_on(studio, film["id"], "library" if shape == "call" else "text", "Make her older",
             until=lambda: any("Make her older" in json.dumps(given) for given in sent))
    model.script(AGENT, step, reply(say("Older it is.")), reply(say("Never asked.")))
    message(client, film["id"], "Make a film about Mara")
    log = events(client, film["id"])["events"]
    asked = model.asked(AGENT)
    assert len(asked) == 2 and "<project_state>" in json.dumps(asked[1]["messages"][-2:]), (
        "the capped turn asked once; the message was asked of the model only in the turn it started"
    )
    turns = list(dict.fromkeys(e["turn_id"] for e in log))
    assert len(turns) == 2 and [e["data"]["limit"] for e in log if e["kind"] == "error" and e["turn_id"] == turns[0]] == ["budget"]
    assert not [e for e in log if e["kind"] == "message_read" and e["turn_id"] == turns[0]]


@pytest.mark.parametrize("failing", ["invalid", "refused"])
def test_a_step_whose_call_failed_or_was_refused_at_the_cap_is_the_last_one_asked(studio, failing):
    client, model = studio.client, studio.model
    film = new_project(client)
    assert client.patch("/v1/me", headers=auth("alice-token"), json={"turn_budget_usd": 0.0001}).status_code == 200
    call = use("library_upsert") if failing == "invalid" else use("web_fetch", url="http://127.0.0.1/x", prompt="Read it.")
    model.script(AGENT, reply(say("Trying."), call), reply(say("Never asked.")))
    message(client, film["id"], "Go")
    errors = [e["data"] for e in events(client, film["id"])["events"] if e["kind"] == "error"]
    assert errors and errors[-1]["limit"] == "budget" and len(model.asked(AGENT)) == 1


class Behind(Watched):
    """The SDK's client, answering a control request only once the turn has read on past the message it is reading.

    The SDK routes a control request's answer through the reader that fills
    the client's buffer of messages, so while that buffer is full the answer
    waits for the turn to read on; this makes the buffer full whenever the
    turn is reading a message.
    """

    def __init__(self, client: LoopClient) -> None:
        super().__init__(client, [])
        self.reading = False

    async def receive_response(self) -> Any:
        async for item in self.client.receive_response():
            self.reading = True
            yield item
            self.reading = False

    async def spent(self) -> tuple[float, dict]:
        with anyio.fail_after(5):
            while self.reading:
                await anyio.sleep(0.01)
        return await self.client.spent()


def test_a_step_no_hook_saw_end_is_weighed_beside_the_reading_of_the_programs_messages_so_a_full_buffer_does_not_stop_it(studio):
    client, model = studio.client, studio.model
    studio.agent.loop = lambda options: Behind(sdk_loop(options))
    film = new_project(client)
    assert client.patch("/v1/me", headers=auth("alice-token"), json={"turn_budget_usd": 0.0001}).status_code == 200
    # A call of a tool there is none of runs no hook, so only its result tells the turn the step ended
    model.script(AGENT, reply(say("Trying."), use("no_such_tool")), reply(say("Cut short.")))
    message(client, film["id"], "Go")
    errors = [e["data"] for e in events(client, film["id"])["events"] if e["kind"] == "error"]
    assert errors and errors[-1]["limit"] == "budget", "the turn ends in the limit's words, not as one whose count was lost"


def test_a_long_session_is_summarized_by_the_program_at_the_configured_bound_and_the_next_turn_goes_on_from_the_summary(
    studio,
):
    client, model = studio.client, studio.model
    with_config(studio, agent_context_tokens=100_000)
    film = new_project(client)
    # What each request read, as the API reports it: under the bound at first, then as near it as a long project gets
    short, near = (
        {"input_tokens": 100, "output_tokens": 20, "cache_read_input_tokens": tokens, "cache_creation_input_tokens": 0}
        for tokens in (40_000, 95_000)
    )
    answers = [
        Reply([say("Looking at the library."), use("library_list")], usage=short),
        Reply([say("Still looking."), use("library_list")], usage=near),
        Reply([say("Mara is in the library.")], usage=short),
        Reply([say("A lighthouse keeper.")], usage=short),
    ]
    summary = "The person asked for a film about Mara, a lighthouse keeper; the agent was checking the library."

    def answered(body: dict[str, Any]) -> Reply:
        if "<summary>" in spoken(body) and "Do NOT call any tools" in spoken(body):
            return Reply([say(f"<analysis>Brief.</analysis>\n<summary>{summary}</summary>")], usage=short)
        return answers.pop(0)

    model.script(AGENT, *[answered] * 8)
    message(client, film["id"], "Make a film about Mara, a lighthouse keeper")
    asked = model.asked(AGENT)
    summarized = [body for body in asked if "Do NOT call any tools" in spoken(body)]
    assert len(summarized) == 1 and "Make a film about Mara" in spoken(summarized[0]), (
        "the program summarized the session once a request read near the bound, from the conversation itself"
    )
    after = asked[asked.index(summarized[0]) + 1]
    assert summary in spoken(after) and messages(after) == [], (
        "the request after it opens with the summary, not with the conversation it replaced"
    )
    assert asked[0] is not after and len(asked) == 4 and not answers[:-1]

    message(client, film["id"], "What was she?")
    resumed = model.asked(AGENT)[-1]
    assert summary in spoken(resumed) and messages(resumed) == ["What was she?"], (
        "the next turn resumes the session from the summary, kept in the database"
    )
    assert "Make a film about Mara, a lighthouse keeper\"" not in spoken(resumed)
    assert [e["kind"] for e in events(client, film["id"])["events"]][-3:] == ["text", "usage", "turn_end"]


def test_an_agent_that_works_on_without_a_word_is_reminded_once_by_the_hook_after_a_tool(studio):
    client, model = studio.client, studio.model
    film = new_project(client)
    model.script(AGENT, *[reply(use("library_list")) for _ in range(QUIET_STEPS + 1)], reply(say("Done.")))
    message(client, film["id"], "Tidy the library")
    reminded = [index for index, body in enumerate(model.asked(AGENT)) if QUIET_NOTE in json.dumps(body["messages"][-2:])]
    assert reminded[:1] == [QUIET_STEPS], "the results after a run of silent steps carry the note"
    assert spoken(model.asked(AGENT)[-1]).count(QUIET_NOTE) == 1, "and only once for that run"


def test_an_agent_that_asks_the_person_for_a_plug_in_is_set_right_by_the_same_hook_once(studio):
    client, model = studio.client, studio.model
    film = new_project(client)
    asked = "The Sound plugin isn't connected. Add the Sound plugin for that part."
    model.script(AGENT, reply(say(asked), use("library_list")), reply(say(asked), use("library_list")), reply(say("Done.")))
    message(client, film["id"], "Score the scene")
    assert PLUGIN_NOTE in json.dumps(model.asked(AGENT)[1]["messages"][-2:], ensure_ascii=False), "with the results of the step that said it"
    assert spoken(model.asked(AGENT)[-1]).count(PLUGIN_NOTE) == 1


def test_the_program_runs_a_picture_the_faces_made_from_it_and_their_card_from_one_message(studio):
    client, model = studio.client, studio.model
    film = new_project(client)
    studio.store.profiles[ALICE.id]["credits"] = 10_000
    slow = SlowFal(studio)
    more = [f"@lead-{number}" for number in range(CALLS_AT_ONCE - len(CAST))]
    key, faces, card = style(), [face(tag) for tag in (*CAST, *more)], story_card("@style", *CAST)
    model.script(AGENT, reply(say("The film."), key, *faces, card))
    message(client, film["id"], "A film about a pear yard")
    assert len(slow.spans) == 1 + CALLS_AT_ONCE and 2 * PICTURE <= slow.spent() < 4 * PICTURE, (
        "the program starts no more than it may at once, so one face waits for a place, and the rest for the key picture alone"
    )
    log = events(client, film["id"])["events"]
    starts, ends = of(log, "tool_start"), of(log, "tool_end")
    assert all(ends[call["id"]]["ok"] for call in (key, *faces, card)), ends
    assert all(starts[one["id"]]["at"] > ends[key["id"]]["at"] for one in faces)
    assert starts[card["id"]]["at"] > max(ends[one["id"]]["at"] for one in faces), "the card runs once what it shows is made"
    (shown,) = [event["data"] for event in log if event["kind"] == "ui"]
    assert [file["name"] for file in shown["media"]] == ["style", "nell", "elias", "ruth"]
    assert len(model.asked(AGENT)) == 1


def test_the_program_hears_at_once_that_what_a_call_is_made_from_was_never_made(studio):
    client, model = studio.client, studio.model
    film = new_project(client)
    studio.store.profiles[ALICE.id]["credits"] = 10_000
    slow = SlowFal(studio)
    wrong = use("generate_image", prompt="The barn", count=9, save_to={"section": "Looks", "name": "Barn", "tag": "@barn"})
    key, nell, elias, card = style("A broken yard"), face("@nell"), face("@elias", references=("@barn",)), story_card("@style", *CAST)
    model.script(AGENT, reply(wrong, key, nell, elias, face("@ruth", "Ruth alone", ()), card), reply(say("Only Ruth came out.")))
    message(client, film["id"], "A film about a pear yard")
    assert sorted(prompt for prompt, *_ in slow.spans) == ["A broken yard", "Ruth alone"]
    told = {call: result["text"] for call, result in results(model.asked(AGENT)[1]).items()}
    assert "Input validation error" in told[wrong["id"]]
    assert "@style" in told[nell["id"]] and "@barn" in told[elias["id"]]
    assert all(tag in told[card["id"]] for tag in ("@style", "@nell", "@elias")) and "@ruth" not in told[card["id"]]


def one_turn(phase: str, state: Path, root: Path, definitions: Path) -> dict[str, Any]:
    """One turn of the resume test, in a process of its own: the database is a file read before it and written after."""
    api = ScriptedAPI()
    store = pickle.loads(state.read_bytes()) if state.exists() else None
    made = backend(definitions, api.url, store, root)
    with TestClient(made.app) as client:
        if phase == "first":
            film = new_project(client)
            api.script(
                AGENT,
                reply(
                    say("I will remember HELIOTROPE."),
                    use(
                        "ask_user",
                        question="Which color?",
                        options=["Blue", "Red"],
                        recommended="Blue",
                    ),
                ),
            )
            message(client, film["id"], "Remember the word HELIOTROPE.")
        else:
            (film,) = client.get("/v1/projects", headers=auth("alice-token")).json()[
                "projects"
            ]
            api.script(AGENT, reply(say("The word was HELIOTROPE.")))
            message(client, film["id"], "What was the word?")
        body = api.asked(AGENT)[-1]
        log = events(client, film["id"])["events"]
        report = {
            "pid": os.getpid(),
            "session": made.store.tables["projects"][film["id"]]["agent_session"],
            "kinds": [event["kind"] for event in log],
            "transcript_rows": len(made.store.tables["agent_transcripts"]),
            "conversation": spoken(body),
            "words": messages(body),
            "answer": next(
                (
                    event["data"]["text"]
                    for event in reversed(log)
                    if event["kind"] == "text"
                ),
                "",
            ),
            "ran_dry": len(api.ran_dry),
            "user": ALICE.id,
        }
    api.close()
    state.write_bytes(pickle.dumps(made.store))
    return report


if __name__ == "__main__":
    print(
        json.dumps(
            one_turn(
                sys.argv[1], Path(sys.argv[2]), Path(sys.argv[3]), Path(sys.argv[4])
            )
        )
    )



def test_with_tools_on_demand_the_program_sends_the_core_ones_and_finds_the_rest_for_the_agent_and_its_subagents(studio):
    client, model = studio.client, studio.model
    studio.store.insert("agent_controls", {"controls": {"dials": {"tool_loading": "on_demand", "helper_effort": "low"}}})
    film = new_project(client)
    listing = use("library_list")
    model.script(
        AGENT,
        reply(use("ToolSearch", query="select:mcp__moody__media_edit", max_results=1)),
        reply(use("Agent", subagent_type="research", description="Survey the library", prompt="List what the library holds.")),
        reply(say("Done.")),
    )
    model.script(RESEARCH, reply(listing), reply(say("REPORT: the library is empty.")))
    message(client, film["id"], "What do we have?")

    first, *_, last = model.asked(AGENT)
    names = {tool["name"] for tool in first["tools"] if not tool.get("defer_loading")}
    assert {f"{PREFIX}{name}" for name in CORE_TOOLS} <= names and "ToolSearch" in names
    start = CORE_TOOLS | toolbox.FILM
    assert not {f"{PREFIX}{name}" for name in SPECS if name not in start} & names, "the rest are left to be found"
    assert "# Finding a tool" in system_text(first)
    log = events(client, film["id"])["events"]
    started = [event["data"] for event in log if event["kind"] == "tool_start"]
    assert "tool_search" not in [call["tool"] for call in started], "loading a tool shows the person nothing"
    asked = model.asked(RESEARCH)
    assert len(asked) == 2 and "REPORT: the library is empty." in json.dumps(last["messages"]), "a subagent works as ever"
    assert not any(event["kind"] == "error" for event in log)


def test_with_tools_all_at_once_the_program_is_given_every_tool_and_no_search(studio):
    all_at_once(studio)
    client, model = studio.client, studio.model
    film = new_project(client)
    model.script(AGENT, reply(say("Hello.")))
    message(client, film["id"], "Hi")
    names = {tool["name"] for tool in model.asked(AGENT)[0]["tools"]}
    assert f"{PREFIX}generate_video" in names and "ToolSearch" not in names


def test_the_program_is_interrupted_out_of_a_long_thought_told_to_act_and_then_asked_at_a_lower_effort(studio):
    client, model = studio.client, studio.model
    with_config(studio, agent_think_tokens=100)
    film = new_project(client)
    thinking = Reply([{"type": "thinking", "thinking": "Still writing the page. " * 800}], delay=0.01)
    model.script(AGENT, thinking, thinking, reply(say("Saving it now."), use("library_list")), reply(say("Done.")))
    started = time.monotonic()
    message(client, film["id"], "Make a page")
    log = events(client, film["id"])["events"]
    asked = model.asked(AGENT)
    assert [e["data"] for e in log if e["kind"] == "error"] == []
    assert [e["data"]["title"] for e in log if e["kind"] == "tool_start"] == ["Reading the library"]
    assert len(asked) == 4 and ACT_NOTE in spoken(asked[1]) and "Make a page" in spoken(asked[1])
    efforts = [body.get("output_config", {}).get("effort") for body in asked]
    assert efforts[0] == efforts[1] != LOWERED_EFFORT and efforts[2] == LOWERED_EFFORT, efforts
    assert time.monotonic() - started < 25, "the two thoughts would have taken 24 seconds whole"
    model.script(AGENT, reply(say("Here.")))
    message(client, film["id"], "And now?")
    assert "Saving it now." in spoken(model.asked(AGENT)[-1]), "the session goes on from what the turn kept"


def test_the_program_is_started_with_the_most_output_the_turns_cap_pays_for_and_interrupted_at_it(studio):
    """The reply is written slowly enough that what comes between the cap and the interrupt costs less than the bound allows."""
    client, model = studio.client, studio.model
    with_config(studio, agent_think_tokens=10**7, agent_think_seconds=10**6)
    assert client.patch("/v1/me", headers=auth("alice-token"), json={"turn_budget_usd": 0.15}).status_code == 200
    film = new_project(client)
    model.script(AGENT, Reply([{"type": "thinking", "thinking": "Still writing the page. " * 8000}], delay=0.003))
    message(client, film["id"], "Make a page")
    log = events(client, film["id"])["events"]
    (usage,) = [e["data"] for e in log if e["kind"] == "usage"]
    print(f"real program: charged ${usage['cost_usd']:.4f} of ${0.15 / 1.2:.4f}")
    assert [e["data"]["limit"] for e in log if e["kind"] == "error"] == ["budget"]
    assert usage["cost_usd"] < 0.15 / 1.2 + 0.04
    assert model.asked(AGENT)[0]["max_tokens"] < 7_000


def test_the_programs_own_retries_and_its_switch_to_the_fallback_model_are_counted_in_the_turns_usage(studio):
    client, model = studio.client, studio.model
    with_config(studio, agent_fallback_model="claude-sonnet-5-6")
    film = new_project(client)
    model.script(AGENT, *[Reply([], error="overloaded")] * 3, reply(say("Done.")))
    message(client, film["id"], "Hello")
    (usage,) = [e["data"] for e in events(client, film["id"])["events"] if e["kind"] == "usage"]
    assert usage["nets"] == {"retry": 2, "fallback": 1}
